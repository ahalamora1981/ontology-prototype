"""Live end-to-end verification script for all 6 golden scenarios, root-cause, and action simulation."""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.action_simulator import simulate_action
from app.core.bi_pipeline import run_bi_ask
from app.core.domain_registry import domain_registry
from app.core.root_cause_engine import run_root_cause


async def main() -> None:
    pharma = domain_registry.get("pharma-supply-chain")
    retail = domain_registry.get("retail-omnichannel")

    cases = [
        (pharma, "Q1 [Pharma A/B口径]", "上季度华东区各重点药品的医院纯销额是多少？商业调拨占比高不高？", True),
        (pharma, "Q2 [Pharma A/B规则]", "当前全国各区域仓有哪些近效期高风险库存？涉及多少货值？", True),
        (pharma, "Q3 [Pharma 断货+下钻]", "目前哪些核心冷链药品存在断货风险？帮我排查原因并给出应对方案。", True),
        (pharma, "Q4 [Pharma 冷链OTIF]", "近半年各冷链承运商的 OTIF 表现如何？哪些线路温控超限最严重？", True),
        (pharma, "Q5 [Pharma 诚实拒答]", "上个月我们在学术推广会议上的广告 ROI 是多少？", False),
        (retail, "Q6 [Retail 跨行业切换]", "上月各区域门店剔除退款与测试单后的净销售额和会员复购率是多少？", True),
    ]

    failures = []
    for pack, label, q, ab in cases:
        print(f"\n==================== {label} ====================")
        res = await run_bi_ask(pack, q, ab_mode=ab, session_id=f"e2e-{label[:2]}")
        print(
            f"status={res.status} | total={res.total_latency_ms}ms | "
            f"jev=({res.telemetry.latency_ms}ms, in_scope={res.telemetry.in_scope_prob}, "
            f"route={res.telemetry.intent_route}:{res.telemetry.intent_confidence}, trap={res.telemetry.trap_risk_prob})"
        )
        if res.status == "refused":
            print("Refusal:", res.refusal_reason)
            print("Alternatives:", [a["metric_label"] for a in res.alternative_suggestions])
            if "拒答" not in label:
                failures.append(f"{label}: unexpectedly refused")
        else:
            if "拒答" in label:
                failures.append(f"{label}: expected refusal but got answered")
            oa = res.ontology_arm
            assert oa is not None
            print(f"B(Ontology): err={oa.error} rows={oa.row_count} headline={oa.headline_metric_label}={oa.headline_metric_display} repaired={oa.repaired}")
            print(f"  Highlight entities={res.highlight.entity_ids} metrics={res.highlight.metric_ids} rules={res.highlight.rule_ids}")
            if oa.error or oa.row_count == 0:
                failures.append(f"{label}: Ontology arm failed or empty (err={oa.error}, rows={oa.row_count})")
            if res.bare_arm:
                ba = res.bare_arm
                print(f"A(Bare):     err={ba.error} rows={ba.row_count} headline={ba.headline_metric_label}={ba.headline_metric_display}")
            if res.ab_comparison:
                print(f"A/B Verdict: {res.ab_comparison.verdict_badge} | {res.ab_comparison.diagnosis}")
            if res.drilldown:
                print(f"Drilldown:   available={res.drilldown.available} target={res.drilldown.entity_id}@{res.drilldown.location_id}")

    print("\n==================== ROOT CAUSE (MAB-001 @ LOC-CDC-EC) ====================")
    rc = await run_root_cause(pharma, "DrugProduct", "MAB-001", "LOC-CDC-EC")
    print(f"Target={rc['target']['product_name']} cover={rc['target']['cover_days']}d | branches={len(rc['branches'])}")
    print(f"Jev Decision: {rc['jev_decision']}")
    for br in rc["branches"]:
        print(f"  - [{br['severity']}] {br['title']}")
    if len(rc["branches"]) < 3:
        failures.append(f"Root cause expected 3 branches, got {len(rc['branches'])}")

    print("\n==================== ACTION SIMULATION ====================")
    sim = simulate_action(pharma, "cross_warehouse_transfer", {"transfer_qty": 450, "carrier_id": "CAR-01"}, commit_mock=True)
    print("Summary:", sim["summary"])
    print("Receipt:", sim["receipt"]["order_no"])

    if failures:
        print("\nFAILURES:")
        for f in failures:
            print("  *", f)
        sys.exit(1)
    print("\nALL_6_GOLDEN_SCENARIOS_PASSED")


if __name__ == "__main__":
    asyncio.run(main())
