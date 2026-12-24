"""Parameterized Action Simulation & Mock Dispatch Engine."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.core.domain_registry import DomainPack

_MOCK_DISPATCH_LOG: list[dict[str, Any]] = []


def simulate_action(
    pack: DomainPack,
    action_id: str,
    params: dict[str, Any],
    commit_mock: bool = False,
) -> dict[str, Any]:
    if pack.id == "pharma-supply-chain" and action_id == "cross_warehouse_transfer":
        qty = max(50, min(500, int(params.get("transfer_qty", 450))))
        carrier_id = str(params.get("carrier_id", "CAR-01"))
        carrier_meta = {
            "CAR-01": {"name": "国药冷链物流", "unit_freight": 40.0, "transit_days": 2.0, "otif": 96.05},
            "CAR-02": {"name": "顺丰医药冷运", "unit_freight": 48.0, "transit_days": 1.5, "otif": 94.16},
        }.get(carrier_id, {"name": "国药冷链物流", "unit_freight": 40.0, "transit_days": 2.0, "otif": 96.05})

        # Baseline from Storyline A (MAB-001 East China = 180 avail / 30/day, North China = 720 avail / 12/day, price=3200)
        ec_avail_before = 180
        ec_daily = 30.0
        nc_avail_before = 720
        nc_daily = 12.0
        unit_price = 3200.0

        ec_cover_before = round(ec_avail_before / ec_daily, 1)
        ec_cover_after = round((ec_avail_before + qty) / ec_daily, 1)
        nc_cover_after = round((nc_avail_before - qty) / nc_daily, 1)
        saved_expiry_value = round(qty * unit_price, 2)
        freight_cost = round(qty * carrier_meta["unit_freight"], 2)
        net_benefit = round(saved_expiry_value - freight_cost, 2)

        kpis = [
            {
                "label": "华东仓覆盖天数",
                "before": f"{ec_cover_before} 天",
                "after": f"{ec_cover_after} 天",
                "delta": f"+{round(ec_cover_after - ec_cover_before, 1)} 天",
                "positive": ec_cover_after >= 10.0,
            },
            {
                "label": "挽回近效期报废货值",
                "before": "¥0 万",
                "after": f"¥{saved_expiry_value / 10000:,.2f} 万",
                "delta": f"释放 LOT-202604-02 ({qty} 支)",
                "positive": True,
            },
            {
                "label": "预计冷链调拨运费",
                "before": "—",
                "after": f"¥{freight_cost / 10000:,.2f} 万",
                "delta": f"在途 {carrier_meta['transit_days']} 天 · OTIF {carrier_meta['otif']}%",
                "positive": True,
            },
            {
                "label": "净经济效益 / 华北剩余覆盖",
                "before": "华北 60.0 天",
                "after": f"净省 ¥{net_benefit / 10000:,.2f} 万",
                "delta": f"华北仍余 {nc_cover_after} 天（安全）",
                "positive": nc_cover_after >= 15.0,
            },
        ]
        summary = (
            f"从【华北冷链仓（北京）】调出近效期可用批号 LOT-202604-02 共 {qty} 支，"
            f"由【{carrier_meta['name']}】2–8°C 专车干线发往【华东冷链仓（上海）】，"
            f"华东仓覆盖天数由 {ec_cover_before} 天跃升至 {ec_cover_after} 天，净挽回效期损失约 ¥{net_benefit / 10000:,.2f} 万。"
        )
    elif pack.id == "pharma-supply-chain" and action_id == "gsp_deviation_and_carrier_switch":
        re_pct = max(30, min(100, int(params.get("reallocation_pct", 80))))
        qa_priority = str(params.get("qa_priority", "P0_24H"))
        otif_before = 76.85
        otif_after = round(otif_before + (96.05 - otif_before) * (re_pct / 100.0), 2)
        avoided_excursions = round(23 * (re_pct / 100.0))
        kpis = [
            {
                "label": "华东冷链干线综合 OTIF",
                "before": f"{otif_before}%",
                "after": f"{otif_after}%",
                "delta": f"+{round(otif_after - otif_before, 2)} pp",
                "positive": True,
            },
            {
                "label": "预计压降半年度超温告警",
                "before": "23 次（捷冷物流）",
                "after": f"{23 - avoided_excursions} 次",
                "delta": f"减少 {avoided_excursions} 次 GSP 违规",
                "positive": True,
            },
            {
                "label": "超温批次 LOT-202609-05 QA 响应",
                "before": "冻结待处理（600 支）",
                "after": "24h 稳定性评审" if qa_priority == "P0_24H" else "72h 常规偏差评审",
                "delta": "同步通知 QA 与 GSP 质量负责人",
                "positive": True,
            },
        ]
        summary = (
            f"对冻结批号 LOT-202609-05 发起 {'P0 24小时加急' if qa_priority == 'P0_24H' else 'P1 72小时标准'} GSP 偏差评审，"
            f"并将捷冷物流 {re_pct}% 华东/华南冷链干线运力切换至国药冷链，预计冷链综合 OTIF 提升至 {otif_after}%。"
        )
    else:
        cap = max(5, min(25, int(params.get("discount_cap_pct", 10))))
        ch = str(params.get("target_channel", "ONLINE"))
        refund_before = 19.5 if ch == "ONLINE" else 12.1
        refund_after = round(max(6.5, refund_before - (25 - cap) * 0.35), 1)
        margin_lift = round((25 - cap) * 0.22, 1)
        kpis = [
            {
                "label": f"{ch} 渠道退款率预估",
                "before": f"{refund_before}%",
                "after": f"{refund_after}%",
                "delta": f"-{round(refund_before - refund_after, 1)} pp",
                "positive": True,
            },
            {
                "label": "毛利率提升预估",
                "before": "基准线",
                "after": f"+{margin_lift} pp",
                "delta": f"促销折扣上限收紧至 {cap}%",
                "positive": True,
            },
        ]
        summary = f"针对 {ch} 渠道实施尺码详情校准并将大促折扣上限收紧至 {cap}%，预计退款率降至 {refund_after}%，毛利率提升 +{margin_lift} pp。"

    receipt = None
    if commit_mock:
        seq = len(_MOCK_DISPATCH_LOG) + 1
        receipt = {
            "order_no": f"ACT-20261224-{seq:03d}",
            "domain_id": pack.id,
            "action_id": action_id,
            "params": params,
            "status": "DISPATCHED_MOCK",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "summary": summary,
        }
        _MOCK_DISPATCH_LOG.insert(0, receipt)

    return {
        "domain_id": pack.id,
        "action_id": action_id,
        "params": params,
        "kpis": kpis,
        "summary": summary,
        "receipt": receipt,
        "recent_dispatches": _MOCK_DISPATCH_LOG[:10],
    }


def list_mock_dispatches() -> list[dict[str, Any]]:
    return _MOCK_DISPATCH_LOG[:20]
