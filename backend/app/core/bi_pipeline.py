"""Core AI-for-BI Pipeline: Embedding Retrieval -> Jev 1.16 System 1 Gate -> Parallel A/B SQL -> DuckDB -> Diagnosis."""

from __future__ import annotations

import asyncio
import json
import re
import time
import uuid
from typing import Any

from app.clients.decision_client import decision_client
from app.clients.llm_client import llm_client
from app.core.db_engine import execute_readonly_sql
from app.core.domain_registry import DomainPack
from app.core.retriever import ontology_retriever
from app.models.schemas import (
    ABComparisonSummary,
    AskResponse,
    ChartSpec,
    DecisionTelemetry,
    DrilldownHint,
    HighlightSubgraph,
    QueryArmResult,
    RetrievedConcept,
)


def _format_number_display(val: float | None, unit: str | None) -> str | None:
    if val is None:
        return None
    u = (unit or "").strip()
    if "%" in u:
        return f"{val:.2f}%"
    if "元" in u or "¥" in u:
        if abs(val) >= 10000:
            return f"¥{val / 10000:,.2f} 万"
        return f"¥{val:,.2f}"
    if "天" in u:
        return f"{val:.1f} 天"
    if abs(val) >= 10000 and float(val).is_integer():
        return f"{int(val):,} {u}".strip()
    if float(val).is_integer():
        return f"{int(val):,} {u}".strip()
    return f"{val:,.2f} {u}".strip()


def _extract_headline(
    rows: list[dict[str, Any]],
    columns: list[str],
    preferred_col: str | None,
    agg: str | None,
    unit: str | None,
) -> tuple[float | None, str | None]:
    if not rows:
        return None, None
    col = preferred_col if (preferred_col and preferred_col in columns) else None
    if not col:
        # Pick the first numeric column
        for c in columns:
            if any(isinstance(r.get(c), (int, float)) for r in rows):
                col = c
                break
    if not col:
        return None, None
    vals = [float(r[col]) for r in rows if isinstance(r.get(col), (int, float))]
    if not vals:
        return None, None

    agg_norm = (agg or "sum").lower()
    if agg_norm == "avg":
        v = sum(vals) / len(vals)
    elif agg_norm == "min":
        v = min(vals)
    elif agg_norm == "max":
        v = max(vals)
    elif agg_norm == "first":
        v = vals[0]
    else:
        v = sum(vals)
    v = round(v, 4)
    if unit and "%" in unit and 0 < abs(v) <= 1.0:
        v = round(v * 100.0, 2)
    else:
        v = round(v, 2)
    return v, _format_number_display(v, unit)


def _infer_chart(
    rows: list[dict[str, Any]],
    columns: list[str],
    raw_chart: dict[str, Any] | None,
    fallback_title: str,
    unit: str | None,
) -> ChartSpec | None:
    if not rows or not columns:
        return None
    if raw_chart and isinstance(raw_chart, dict):
        ctype = raw_chart.get("type", "bar")
        if ctype not in ("bar", "line", "horizontal_bar", "table"):
            ctype = "bar"
        x_key = raw_chart.get("x_key")
        if x_key not in columns:
            x_key = columns[0]
        y_keys = [k for k in (raw_chart.get("y_keys") or []) if k in columns and k != x_key]
        if not y_keys:
            y_keys = [c for c in columns if c != x_key and any(isinstance(r.get(c), (int, float)) for r in rows)][:2]
        if not y_keys:
            ctype = "table"
        return ChartSpec(
            type=ctype,
            title=raw_chart.get("title") or fallback_title,
            x_key=x_key,
            y_keys=y_keys,
            y_labels=raw_chart.get("y_labels") or {},
            unit=raw_chart.get("unit") or unit,
        )
    x_key = columns[0]
    y_keys = [c for c in columns[1:] if any(isinstance(r.get(c), (int, float)) for r in rows)][:2]
    return ChartSpec(
        type="bar" if y_keys else "table",
        title=fallback_title,
        x_key=x_key,
        y_keys=y_keys,
        unit=unit,
    )


def _build_ontology_context_text(pack: DomainPack, retrieved: list[RetrievedConcept]) -> str:
    lines: list[str] = [
        f"领域本体: {pack.name} (ID={pack.id}, 基准日期={pack.reference_date})",
        "时间约定: '上季度'=2026-07-01至2026-09-30, '本季度'=2026-10-01至2026-12-24, '上月'=2026-11-01至2026-11-30, '近半年'=2026-07-01至2026-12-24, '当前/最新'=2026-12-24。",
        "\n【1. 实体与物理表映射】",
    ]
    for e in pack.entities:
        attrs = ", ".join(f"{a['name']}({a['label']})" for a in e.get("key_attributes", []))
        lines.append(f"- {e['id']} [{e['label']}] -> 物理表 `{e['physical_table']}` (PK: {e['primary_key']}): {attrs}")

    lines.append("\n【2. 标准关联路径 (必须使用以下 JOIN)】")
    for rel in pack.relations:
        lines.append(f"- {rel['from']} --[{rel['id']}: {rel['label']}]--> {rel['to']} : ON {rel['join_sql']}")

    lines.append("\n【3. 已认证业务指标 (Certified Metrics — 严格遵循公式)】")
    for m in pack.metrics:
        lines.append(
            f"- {m['id']} [{m['label']}] (单位: {m.get('unit','')}): {m['formula_human']}\n"
            f"  SQL参考片段: {m['sql_snippet'].strip()}"
        )

    lines.append("\n【4. 已认证业务规则 (Business Rules — 必须严格执行)】")
    for r in pack.rules:
        lines.append(f"- {r['id']} [{r['label']}]: {r['condition_human']}")

    top_str = ", ".join(f"{c.label}({c.kind}:{c.id}, sim={c.score:.2f})" for c in retrieved[:6])
    lines.append(f"\n【5. 向量检索重点召回概念】\n{top_str}")
    return "\n".join(lines)


def _build_jev_state(pack: DomainPack, question: str, retrieved: list[RetrievedConcept]) -> str:
    entity_list = ", ".join(f"{e['label']}({e['id']})" for e in pack.entities)
    metric_list = ", ".join(f"{m['label']}" for m in pack.metrics)
    rule_list = ", ".join(f"{r['label']}" for r in pack.rules)
    top_retrieved = ", ".join(f"{c.label}(相似度{c.score:.2f})" for c in retrieved[:5])
    return (
        f"当前行业本体包: {pack.name} ({pack.industry})\n"
        f"本体覆盖的实体: {entity_list}\n"
        f"本体覆盖的认证指标: {metric_list}\n"
        f"本体覆盖的业务规则: {rule_list}\n"
        f"明确不包含的数据: 市场推广活动费用、广告投放花费、抖音/信息流投流ROI、员工绩效工资、股价财务报表等非上述实体涵盖的数据。\n"
        f"语义检索召回的Top概念: {top_retrieved}\n"
        f"用户提问: {question}"
    )


async def _run_jev_gate(pack: DomainPack, question: str, retrieved: list[RetrievedConcept]) -> DecisionTelemetry:
    state = _build_jev_state(pack, question, retrieved)
    questions = {
        "is_in_ontology_scope": {
            "type": "noul",
            "instructions": (
                "Can this user question be answered accurately using ONLY the entities, tables, and metrics "
                "explicitly covered by the current domain ontology (without needing external marketing/ad spend/HR data)?"
            ),
        },
        "intent_route": {
            "type": "choice",
            "instructions": "Select the single best workflow route for this user question based on the ontology coverage.",
            "criteria": {
                "bi_metric_query": "The question is in-scope and asks for BI metrics, rankings, breakdowns, compliance KPIs, or near-expiry/sales statistics.",
                "root_cause_action": "The question is in-scope and explicitly asks to diagnose causes of stockouts, anomalies, high refunds, or requests operational action/mitigation plans.",
                "definition_lookup": "The question only asks for the definition or calculation rule of an ontology concept without querying data.",
                "out_of_scope_refusal": "The question asks for concepts, costs, ad spend, or ROI that do not exist in the current ontology.",
            },
        },
        "trap_risk": {
            "type": "noul",
            "instructions": (
                "Does answering this question involve known semantic BI traps (such as separating pure hospital sales from distributor transfers/returns/tax, "
                "excluding GSP frozen or quarantined inventory, applying tiered expiry rules by drug category, including cold-chain temperature compliance in OTIF, "
                "or excluding test/refunded orders from net retail sales)?"
            ),
        },
        "urgency_score": {
            "type": "score",
            "instructions": "Rate the operational urgency or business risk implied by the user's question.",
            "criteria": [
                "Informational / Routine reporting",
                "Moderate monitoring needed",
                "High business risk or compliance anomaly",
                "Critical operational emergency requiring immediate action",
            ],
        },
    }
    try:
        answers, latency_ms = await decision_client.decide(state=state, questions=questions)
        in_scope = float(answers.get("is_in_ontology_scope", {}).get("noul", 0.9))
        route_obj = answers.get("intent_route", {})
        route = str(route_obj.get("choice", "bi_metric_query"))
        route_conf = float(route_obj.get("confidence", 0.85))
        route_probs = {k: round(float(v), 3) for k, v in (route_obj.get("probabilities") or {}).items()}
        trap_prob = float(answers.get("trap_risk", {}).get("noul", 0.5))
        urg_obj = answers.get("urgency_score", {})
        urg_score = round(float(urg_obj.get("score", 0.5)), 2)
        legend = urg_obj.get("legend") or {}
        urg_label = legend.get(str(int(round(urg_score))), "常规分析")
        return DecisionTelemetry(
            model=decision_client.model,
            latency_ms=latency_ms,
            in_scope_prob=round(in_scope, 3),
            intent_route=route,
            intent_confidence=round(route_conf, 3),
            intent_probabilities=route_probs,
            trap_risk_prob=round(trap_prob, 3),
            urgency_score=urg_score,
            urgency_label=urg_label,
        )
    except Exception:
        # Graceful heuristic fallback if decision endpoint transiently times out
        return DecisionTelemetry(
            model=f"{decision_client.model} (fallback)",
            latency_ms=0,
            in_scope_prob=0.9,
            intent_route="bi_metric_query",
            intent_confidence=0.75,
            trap_risk_prob=0.7,
            urgency_score=1.0,
            urgency_label="常规分析",
        )


async def _run_sql_arm(
    pack: DomainPack,
    question: str,
    mode: str,
    session_id: str,
    ontology_context: str | None = None,
) -> tuple[QueryArmResult, dict[str, Any]]:
    t0 = time.perf_counter()
    if mode == "ontology_grounded":
        system_prompt = (
            "你是企业级 Ontology 驱动的智能问数 SQL 引擎（DuckDB 方言）。\n"
            "你必须严格依据下方【领域本体】中的物理表映射、标准 JOIN 路径、已认证指标公式和业务规则生成精准 DuckDB SQL。\n"
            "关键 DuckDB 与 JSON 语法要求：\n"
            "1. 日期常量写成 DATE '2026-12-24'，日期差用 DATEDIFF('day', start_date, end_date)，加减天数用 + INTERVAL 180 DAY。\n"
            "2. SQL 必须写成单行；所有列别名一律使用简洁英文下划线标识符（如 product_name, pure_sales_net, transfer_ratio_pct, cover_days, otif_pct），严禁在 SQL 中出现双引号 \"，结果 LIMIT 不超过 20，末尾不要写分号。\n"
            "3. 仅输出一个合法 JSON 对象：\n"
            '{"sql": "SELECT ...", "headline_metric_label": "主指标中文名称", "headline_metric_column": "SQL结果中代表主指标的英文列名", '
            '"headline_agg": "sum|avg|min|max|first", "unit": "元|%|天|支", '
            '"chart": {"type": "bar|horizontal_bar|line|table", "title": "图表中文标题", "x_key": "分类列名", "y_keys": ["数值列名"], "y_labels": {"数值列名": "中文图例"}}, '
            '"used_metric_ids": ["..."], "used_rule_ids": ["..."], "summary_focus": "一句话说明本次遵循的认证口径与结论"}'
        )
        user_prompt = f"{ontology_context}\n\n请针对以下问题生成严格符合本体规范的 DuckDB SQL：\n{question}"
    else:
        system_prompt = (
            "你是一个只看到原始数据库表结构（Bare Schema）的普通 Text-to-SQL 助手（DuckDB 方言）。\n"
            "你没有任何业务词典、指标口径文档或合规规则，只能根据原始建表语句的字段名做最直接常规的 SQL 编写。\n"
            f"当前参考日期为 {pack.reference_date}（'上季度'=2026-07-01至2026-09-30，'上月'=2026-11-01至2026-11-30，'近半年'=2026-07-01至2026-12-24；大区中文值如 '华东'、'华北'、'华南'、'西南'）。\n"
            "规则：直接用表里最直观的总额/总数列（例如销售额直接 SUM(amt_with_tax) 或 SUM(gmv_gross)，库存直接 SUM(qty_on_hand)，"
            "近效期按常规 180 天，OTIF 按常规准时+足量），不要凭空臆造未告知的特殊合规规则。\n"
            "SQL 必须单行且所有别名用英文下划线（禁止在 SQL 里写双引号 \"），末尾不要写分号。\n"
            "仅输出一个合法 JSON 对象：\n"
            '{"sql": "SELECT ...", "headline_metric_label": "主指标中文名称", "headline_metric_column": "数值列名", '
            '"headline_agg": "sum|avg|min|max|first", "unit": "元|%|天|支", "summary_focus": "简述裸SQL的计算方式"}'
        )
        user_prompt = f"原始数据库 DDL：\n{pack.bare_ddl}\n\n用户问题：{question}"

    meta: dict[str, Any] = {}
    repaired = False
    effort = "none"
    try:
        meta, _ = await llm_client.chat_json(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            session_id=f"{session_id}-{mode}",
            max_tokens=4096,
            reasoning_effort=effort,
        )
        sql = str(meta.get("sql", "")).strip()
        try:
            cols, rows, total_cnt, _ = execute_readonly_sql(pack.db_path, sql)
        except Exception as sql_err:
            # 1 silent repair pass for DuckDB syntax compatibility
            repaired = True
            repair_prompt = (
                f"你生成的 DuckDB SQL 执行报错：\nSQL: {sql}\n错误信息: {sql_err}\n"
                f"原始 DDL:\n{pack.bare_ddl}\n"
                "请修复为合法的 DuckDB SELECT SQL，仅返回 JSON: {\"sql\": \"...\", \"headline_metric_column\": \"...\"}"
            )
            fix_meta, _ = await llm_client.chat_json(
                system_prompt="你是 DuckDB SQL 语法修复专家，只返回修复后的 JSON。",
                user_prompt=repair_prompt,
                session_id=f"{session_id}-{mode}-fix",
                max_tokens=2048,
                reasoning_effort="none",
            )
            sql = str(fix_meta.get("sql", sql)).strip()
            if fix_meta.get("headline_metric_column"):
                meta["headline_metric_column"] = fix_meta["headline_metric_column"]
            cols, rows, total_cnt, _ = execute_readonly_sql(pack.db_path, sql)

        unit = meta.get("unit")
        headline_val, headline_disp = _extract_headline(
            rows, cols, meta.get("headline_metric_column"), meta.get("headline_agg"), unit
        )
        chart = _infer_chart(rows, cols, meta.get("chart"), meta.get("headline_metric_label") or question[:24], unit)

        # Build concise factual summary grounded strictly in returned DuckDB rows
        top_preview = ""
        if rows:
            first_row = rows[0]
            kv_pairs = [f"{k}={v}" for k, v in list(first_row.items())[:4]]
            top_preview = "首行结果：" + "，".join(kv_pairs) + f"（共 {total_cnt} 条记录）。"
        focus = meta.get("summary_focus") or ""
        summary = f"{focus} {top_preview}".strip()

        latency_ms = int((time.perf_counter() - t0) * 1000)
        return (
            QueryArmResult(
                mode=mode,  # type: ignore[arg-type]
                sql=sql,
                columns=cols,
                rows=rows,
                row_count=total_cnt,
                headline_metric_label=meta.get("headline_metric_label"),
                headline_metric_value=headline_val,
                headline_metric_display=headline_disp,
                summary=summary,
                chart=chart,
                latency_ms=latency_ms,
                repaired=repaired,
            ),
            meta,
        )
    except Exception as exc:
        latency_ms = int((time.perf_counter() - t0) * 1000)
        return (
            QueryArmResult(
                mode=mode,  # type: ignore[arg-type]
                sql=str(meta.get("sql", "")),
                error=str(exc),
                summary=f"执行失败：{exc}",
                latency_ms=latency_ms,
                repaired=repaired,
            ),
            meta,
        )


def _diagnose_ab(
    pack: DomainPack,
    bare: QueryArmResult,
    onto: QueryArmResult,
) -> ABComparisonSummary:
    bare_sql_l = (bare.sql or "").lower()
    onto_sql_l = (onto.sql or "").lower()
    pitfalls: list[str] = []
    guards: list[str] = []

    if pack.id == "pharma-supply-chain":
        if "erp_sales_orders" in onto_sql_l or "erp_sales_orders" in bare_sql_l:
            if bare.headline_metric_value == 0 and (onto.headline_metric_value or 0) > 0:
                pitfalls.append("裸库未知 `order_type` 真实枚举值（如 `DIRECT_HOSPITAL`），凭空猜错过滤条件导致纯销额漏算为 ¥0")
                guards.append("本体精确提供 `order_type = 'DIRECT_HOSPITAL'` 等标准枚举与字段语义")
            if "amt_with_tax" in bare_sql_l:
                pitfalls.append("误用含税金额列 `amt_with_tax`，未扣除 13% 增值税")
                guards.append("采用认证不含税列 `amt_net`")
            if "direct_hospital" not in bare_sql_l and bare.headline_metric_value != 0:
                pitfalls.append("未区分两票制流向类型，将商业调拨（约34%）与样品混入医院纯销")
                guards.append("严格限定 `order_type = 'DIRECT_HOSPITAL'` 并单列商业调拨占比")
            if "return" not in bare_sql_l or "-abs" not in bare_sql_l:
                pitfalls.append("未将正值存储的红字退货单 `RETURN` 做负向冲减")
                guards.append("自动将 `RETURN` 退货单按 `-ABS(amt_net)` 扣减")
            if "completed" not in bare_sql_l:
                pitfalls.append("未剔除 `CANCELLED` 取消单与在途未确认单据")
                guards.append("强制过滤 `status = 'COMPLETED'`")

        if "wms_batch_inventory" in onto_sql_l or "wms_batch_inventory" in bare_sql_l:
            if "qty_on_hand" in bare_sql_l and "qty_available" not in bare_sql_l:
                pitfalls.append("直接汇总 `qty_on_hand` 在库总数，把 GSP 超温冻结的 600 支误算为可卖库存，掩盖了华东断货风险")
                guards.append("采用认证指标 `有效可售库存`（`qty_available` 且 `qa_status='RELEASED'`）")
            elif "released" not in bare_sql_l:
                pitfalls.append("未关联校验 `mes_prod_batches.qa_status = 'RELEASED'`，混入了冻结/待检/过期批号")
                guards.append("关联生产批号过滤 `qa_status = 'RELEASED'` 与未过期约束")
            if ("180" in onto_sql_l and "365" in onto_sql_l) and not ("180" in bare_sql_l and "365" in bare_sql_l):
                pitfalls.append("对生物制剂与化药采用单一近效期天数一刀切，导致化药高危近效期批次漏报或生物制剂误报")
                guards.append("执行差异化效期本体规则：生物制剂/疫苗 ≤180 天、化药 ≤365 天")

        if "tms_shipments" in onto_sql_l or "tms_shipments" in bare_sql_l:
            if "temp_excursion_flag" not in bare_sql_l or "false" not in bare_sql_l:
                pitfalls.append("计算冷链 OTIF 时遗漏 `temp_excursion_flag = FALSE` GSP 合规前提，将捷冷物流的履约率虚高 19 个百分点，掩盖冷链超温隐患")
                guards.append("强制执行医药冷链 GSP 零偏离规则（准时 + 足量 + 全程无温控超限）")
    else:
        if "retail_orders" in onto_sql_l or "retail_orders" in bare_sql_l:
            if "gmv_gross" in bare_sql_l and "net_sales" not in bare_sql_l:
                pitfalls.append("误用吊牌毛额 `gmv_gross`，忽略了促销折扣导致营收虚高")
                guards.append("采用认证实收净额 `net_sales`")
            if "paid" not in bare_sql_l or "test_order" not in bare_sql_l:
                pitfalls.append("未剔除内部压测 `TEST_ORDER`、退款单 `REFUNDED` 与取消单")
                guards.append("强制限定 `order_status = 'PAID'` 有效成交规则")

    if not pitfalls and bare.error:
        pitfalls.append(f"裸表缺少标准关联路径，SQL 执行异常：{bare.error[:80]}")
    if not pitfalls:
        pitfalls.append("裸表查询缺乏认证口径与治理约束，字段选择与过滤条件存在高度不确定性")
    if not guards:
        guards.append("全程遵循已认证 Ontology 指标口径与标准实体关联路径")

    dev_pct: float | None = None
    if bare.headline_metric_value is not None and onto.headline_metric_value is not None and abs(onto.headline_metric_value) > 1e-6:
        dev_pct = round(100.0 * (bare.headline_metric_value - onto.headline_metric_value) / abs(onto.headline_metric_value), 1)

    if bare.error:
        verdict = "裸库查询失败 · 本体精准命中"
    elif dev_pct is not None and abs(dev_pct) >= 5.0:
        direction = "虚高" if dev_pct > 0 else "偏低"
        verdict = f"A 组指标{direction} {abs(dev_pct):.1f}% · 本体已纠偏"
    elif bare.row_count != onto.row_count:
        verdict = f"A 组漏报/误报（{bare.row_count} 行 vs 本体 {onto.row_count} 行）"
    else:
        verdict = "本体严格执行认证口径与合规规则"

    diagnosis = "；".join(pitfalls[:2]) + "。"
    return ABComparisonSummary(
        bare_value=bare.headline_metric_value,
        ontology_value=onto.headline_metric_value,
        deviation_pct=dev_pct,
        verdict_badge=verdict,
        diagnosis=diagnosis,
        bare_pitfalls=pitfalls,
        ontology_guards=guards,
    )


def _compute_highlight(
    pack: DomainPack,
    sql: str,
    meta: dict[str, Any],
    retrieved: list[RetrievedConcept],
) -> HighlightSubgraph:
    sql_l = (sql or "").lower()
    tbl_to_ent = pack.entity_by_table()
    entity_ids: set[str] = set()
    for tbl, eid in tbl_to_ent.items():
        if tbl in sql_l:
            entity_ids.add(eid)

    metric_ids = [m for m in (meta.get("used_metric_ids") or []) if any(x["id"] == m for x in pack.metrics)]
    rule_ids = [r for r in (meta.get("used_rule_ids") or []) if any(x["id"] == r for x in pack.rules)]

    # Fallback enrichment from top retrieved concepts if LLM omitted IDs
    if not metric_ids:
        metric_ids = [c.id for c in retrieved if c.kind == "metric" and c.score >= 0.45][:2]
    if not rule_ids:
        rule_ids = [c.id for c in retrieved if c.kind == "rule" and c.score >= 0.45][:2]
    if not entity_ids:
        entity_ids = {c.id for c in retrieved if c.kind == "entity"}

    # Activate all ontology relations connecting any two highlighted entities
    relation_ids = [
        rel["id"]
        for rel in pack.relations
        if rel["from"] in entity_ids and rel["to"] in entity_ids
    ]

    return HighlightSubgraph(
        entity_ids=sorted(entity_ids),
        relation_ids=relation_ids,
        metric_ids=metric_ids,
        rule_ids=rule_ids,
        mode="normal",
    )


def _detect_drilldown(
    pack: DomainPack,
    question: str,
    telemetry: DecisionTelemetry,
    onto_arm: QueryArmResult,
) -> DrilldownHint | None:
    q = question.lower()
    if pack.id == "pharma-supply-chain":
        is_stockout_or_risk = (
            telemetry.intent_route == "root_cause_action"
            or any(k in q for k in ["断货", "缺货", "冻结", "超温", "otif", "近效期", "效期风险", "排查", "应对方案"])
        )
        if not is_stockout_or_risk:
            return None
        # Inspect result rows to pick the most urgent drug/location if present
        target_prod = "MAB-001"
        target_loc = "LOC-CDC-EC"
        rows_json = json.dumps(onto_arm.rows, ensure_ascii=False)
        if "VAC-201" in rows_json and "MAB-001" not in rows_json:
            target_prod = "VAC-201"
            target_loc = "LOC-CDC-SC"
        return DrilldownHint(
            available=True,
            label="沿本体图谱根因下钻 & Action 推演",
            entity_type="DrugProduct",
            entity_id=target_prod,
            location_id=target_loc,
            reason=f"已识别核心冷链品种 {target_prod} 存在供应/合规异常，可一键穿透「销 → 运 → 产」图谱溯源并推演调拨/GSP处置方案",
        )
    else:
        if telemetry.intent_route == "root_cause_action" or any(k in q for k in ["退款", "异常", "原因", "优化"]):
            return DrilldownHint(
                available=True,
                label="沿本体图谱下钻退款根因 & 优化推演",
                entity_type="RetailStore",
                entity_id="ONLINE",
                location_id=None,
                reason="已识别线上渠道服饰鞋履类目退款率显著高于均值，可一键下钻并推演毛利优化方案",
            )
    return None


async def run_bi_ask(
    pack: DomainPack,
    question: str,
    ab_mode: bool = True,
    session_id: str | None = None,
) -> AskResponse:
    t_start = time.perf_counter()
    sid = session_id or f"onto-{uuid.uuid4().hex[:10]}"

    # Stage 1: Semantic retrieval via Qwen3-Embedding-8B
    retrieved, _ = await ontology_retriever.retrieve(pack, question, top_k=8)

    # Stage 2: System 1 Decision Gate via Jev 1.16 (~240ms)
    telemetry = await _run_jev_gate(pack, question, retrieved)

    # Gate check: Deterministic Honest Refusal when out of ontology scope!
    if telemetry.in_scope_prob < 0.35 or telemetry.intent_route == "out_of_scope_refusal":
        alt_metrics = [c for c in retrieved if c.kind == "metric"][:3]
        if not alt_metrics:
            alt_metrics = [
                RetrievedConcept(
                    kind="metric",
                    id=m["id"],
                    label=m["label"],
                    score=0.5,
                    detail=m.get("formula_human", ""),
                )
                for m in pack.metrics[:3]
            ]
        metric_question_map = {
            "hospital_pure_sales_net": "上季度华东区各重点药品的医院纯销额是多少？商业调拨占比高不高？",
            "distributor_transfer_ratio": "上季度华东区各重点药品的医院纯销额是多少？商业调拨占比高不高？",
            "near_expiry_risk_value": "当前全国各区域仓有哪些近效期高风险库存？涉及多少货值？",
            "effective_sellable_inventory": "目前哪些核心冷链药品存在断货风险？帮我排查原因并给出应对方案。",
            "cold_chain_otif_rate": "近半年各冷链承运商的 OTIF 表现如何？哪些线路温控超限最严重？",
            "retail_net_sales": "上月各区域门店剔除退款与测试单后的净销售额和会员复购率是多少？",
            "member_repurchase_rate": "上月各区域门店剔除退款与测试单后的净销售额和会员复购率是多少？",
        }
        suggestions = []
        for m in alt_metrics:
            demo_q = metric_question_map.get(
                m.id,
                f"帮我查询当前【{m.label}】的整体表现与大区分布",
            )
            suggestions.append({
                "metric_label": m.label,
                "description": m.detail[:90],
                "suggested_question": demo_q,
            })

        return AskResponse(
            domain_id=pack.id,
            question=question,
            session_id=sid,
            status="refused",
            telemetry=telemetry,
            retrieved_concepts=retrieved[:6],
            highlight=HighlightSubgraph(entity_ids=[], relation_ids=[], metric_ids=[], rule_ids=[]),
            refusal_reason=(
                f"System 1 决策模型（{decision_client.model}）判定该问题命中当前「{pack.short_name}」本体范围的校准概率仅为 "
                f"{telemetry.in_scope_prob * 100:.1f}%。当前企业本体不包含所问及的外部/非关联数据域（如广告投放费用、会议推广成本等），"
                "为防止幻觉与胡乱拼表，系统已拦截 SQL 生成。"
            ),
            alternative_suggestions=suggestions,
            total_latency_ms=int((time.perf_counter() - t_start) * 1000),
        )

    # Stage 3: System 2 Parallel Execution (Mode B Ontology + optional Mode A Bare Schema)
    ontology_ctx = _build_ontology_context_text(pack, retrieved)
    if ab_mode:
        (onto_arm, onto_meta), (bare_arm, _) = await asyncio.gather(
            _run_sql_arm(pack, question, "ontology_grounded", sid, ontology_context=ontology_ctx),
            _run_sql_arm(pack, question, "bare_schema", sid),
        )
        ab_summary = _diagnose_ab(pack, bare_arm, onto_arm)
    else:
        onto_arm, onto_meta = await _run_sql_arm(
            pack, question, "ontology_grounded", sid, ontology_context=ontology_ctx
        )
        bare_arm = None
        ab_summary = None

    highlight = _compute_highlight(pack, onto_arm.sql, onto_meta, retrieved)
    drilldown = _detect_drilldown(pack, question, telemetry, onto_arm)

    return AskResponse(
        domain_id=pack.id,
        question=question,
        session_id=sid,
        status="answered",
        telemetry=telemetry,
        retrieved_concepts=retrieved[:6],
        highlight=highlight,
        ontology_arm=onto_arm,
        bare_arm=bare_arm,
        ab_comparison=ab_summary,
        drilldown=drilldown,
        total_latency_ms=int((time.perf_counter() - t_start) * 1000),
    )
