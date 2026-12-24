"""Deterministic synthetic DuckDB generator for the Pharma Supply Chain domain pack.

Creates 10 tables covering all 3 pharmaceutical supply chain stages:
  1. Upstream Production & QA: erp_api_suppliers, erp_api_po_lots, mes_prod_batches
  2. Midstream Cold-Chain & GSP: tms_carriers, tms_shipments, iot_coldchain_logs
  3. Downstream Commercial & Expiry: mdm_products, mdm_locations, wms_batch_inventory, erp_sales_orders

Embedded demo storylines (seed=2026, reference date=2026-12-24):
  - Storyline A: MAB-001 East China stockout (6.0d coverage, 600 GSP-frozen via CAR-03 excursion,
    800 QA-quarantined via SUP-01 9d API delay) + North China near-expiry surplus (500 units expiring in ~4m).
  - Storyline B: Two-Invoice System sales traps (DISTRIBUTOR_TRANSFER, positive-stored RETURN,
    SAMPLE, CANCELLED, amt_with_tax vs amt_net).
  - Storyline C: Tiered near-expiry policy (BIOLOGIC/VACCINE <= 180d vs CHEMICAL <= 365d) and
    GSP-aware Cold-Chain OTIF differentiation across 4 carriers.
"""

from __future__ import annotations

import os
import random
from datetime import date, timedelta
from pathlib import Path

import duckdb

REF_DATE = date(2026, 12, 24)
START_DATE = date(2026, 7, 1)


def generate_pharma_db(db_path: str | Path) -> dict[str, int]:
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()

    rng = random.Random(2026)
    con = duckdb.connect(str(db_path))

    # ------------------------------------------------------------------
    # 1. DDL
    # ------------------------------------------------------------------
    con.execute("""
    CREATE TABLE mdm_products (
        product_id VARCHAR PRIMARY KEY,
        generic_name VARCHAR,
        brand_name VARCHAR,
        category VARCHAR,            -- BIOLOGIC | CHEMICAL | VACCINE
        storage_temp VARCHAR,        -- 2-8C | AMBIENT
        unit_price_net DOUBLE,
        tax_rate DOUBLE,
        shelf_life_months INTEGER,
        is_vbp BOOLEAN
    );

    CREATE TABLE mdm_locations (
        location_id VARCHAR PRIMARY KEY,
        loc_name VARCHAR,
        loc_type VARCHAR,            -- PLANT | RDC | CDC | DISTRIBUTOR | HOSPITAL
        region VARCHAR,              -- 华东 | 华北 | 华南 | 西南
        city VARCHAR,
        cold_chain_certified BOOLEAN
    );

    CREATE TABLE erp_api_suppliers (
        supplier_id VARCHAR PRIMARY KEY,
        supplier_name VARCHAR,
        api_material VARCHAR,
        gmp_status VARCHAR,          -- VALID | WARNING
        lead_time_std_days INTEGER,
        risk_tier VARCHAR            -- LOW | MEDIUM | HIGH
    );

    CREATE TABLE erp_api_po_lots (
        api_lot_id VARCHAR PRIMARY KEY,
        supplier_id VARCHAR,
        po_date DATE,
        planned_arrival DATE,
        actual_arrival DATE,
        delay_days INTEGER,
        qc_pass_flag BOOLEAN
    );

    CREATE TABLE mes_prod_batches (
        batch_no VARCHAR PRIMARY KEY,
        product_id VARCHAR,
        api_lot_id VARCHAR,
        plant_id VARCHAR,
        mfg_date DATE,
        exp_date DATE,
        batch_qty INTEGER,
        qa_status VARCHAR            -- RELEASED | QUARANTINE | FROZEN | REJECTED
    );

    CREATE TABLE tms_carriers (
        carrier_id VARCHAR PRIMARY KEY,
        carrier_name VARCHAR,
        gsp_grade VARCHAR,           -- A | B | C
        cold_chain_capable BOOLEAN
    );

    CREATE TABLE tms_shipments (
        shipment_id VARCHAR PRIMARY KEY,
        batch_no VARCHAR,
        carrier_id VARCHAR,
        from_loc_id VARCHAR,
        to_loc_id VARCHAR,
        route_name VARCHAR,
        ship_date DATE,
        promised_date DATE,
        delivered_date DATE,
        ordered_qty INTEGER,
        delivered_qty INTEGER,
        temp_excursion_flag BOOLEAN,
        shipment_status VARCHAR      -- DELIVERED | IN_TRANSIT | EXCEPTION
    );

    CREATE TABLE iot_coldchain_logs (
        event_id VARCHAR PRIMARY KEY,
        shipment_id VARCHAR,
        batch_no VARCHAR,
        sensor_id VARCHAR,
        event_date DATE,
        max_temp_c DOUBLE,
        min_temp_c DOUBLE,
        duration_mins INTEGER,
        severity VARCHAR,            -- MINOR | CRITICAL
        gsp_disposition VARCHAR      -- FROZEN | RELEASED_WITH_DEVIATION | SCRAPPED
    );

    CREATE TABLE wms_batch_inventory (
        inventory_id VARCHAR PRIMARY KEY,
        snapshot_date DATE,
        location_id VARCHAR,
        batch_no VARCHAR,
        product_id VARCHAR,
        qty_on_hand INTEGER,
        qty_locked INTEGER,
        qty_available INTEGER,
        safety_stock_qty INTEGER,
        avg_daily_demand DOUBLE,
        lot_status VARCHAR           -- AVAILABLE | GSP_FROZEN | QA_QUARANTINE | EXPIRED
    );

    CREATE TABLE erp_sales_orders (
        order_id VARCHAR PRIMARY KEY,
        order_date DATE,
        product_id VARCHAR,
        batch_no VARCHAR,
        from_loc_id VARCHAR,
        customer_loc_id VARCHAR,
        order_type VARCHAR,          -- DIRECT_HOSPITAL | DISTRIBUTOR_TRANSFER | RETURN | SAMPLE
        qty INTEGER,
        amt_with_tax DOUBLE,
        amt_net DOUBLE,
        status VARCHAR               -- COMPLETED | CANCELLED | IN_TRANSIT
    );
    """)

    # ------------------------------------------------------------------
    # 2. Master Data: Products (15) & Locations (35)
    # ------------------------------------------------------------------
    products = [
        ("MAB-001", "重组人源抗PD-1单抗注射液", "安瑞妥", "BIOLOGIC", "2-8C", 3200.0, 0.13, 24, False),
        ("MAB-002", "贝伐珠单抗注射液", "安维宁", "BIOLOGIC", "2-8C", 1850.0, 0.13, 24, False),
        ("MAB-003", "阿达木单抗注射液", "修美康", "BIOLOGIC", "2-8C", 1280.0, 0.13, 24, False),
        ("MAB-004", "曲妥珠单抗注射液", "赫赛安", "BIOLOGIC", "2-8C", 2450.0, 0.13, 24, False),
        ("INS-005", "德谷胰岛素注射液", "诺和舒", "BIOLOGIC", "2-8C", 168.0, 0.13, 30, True),
        ("VAC-201", "重组带状疱疹疫苗", "欣安护", "VACCINE", "2-8C", 1350.0, 0.13, 24, False),
        ("VAC-202", "九价人乳头瘤病毒疫苗", "佳达护", "VACCINE", "2-8C", 1298.0, 0.13, 24, False),
        ("VAC-203", "四价流感病毒裂解疫苗", "安尔流", "VACCINE", "2-8C", 128.0, 0.13, 12, False),
        ("CHM-101", "恩格列净片", "欧唐静", "CHEMICAL", "AMBIENT", 68.0, 0.13, 36, True),
        ("CHM-102", "阿托伐他汀钙片", "立普康", "CHEMICAL", "AMBIENT", 42.0, 0.13, 36, True),
        ("CHM-103", "瑞舒伐他汀钙片", "可定安", "CHEMICAL", "AMBIENT", 48.0, 0.13, 36, True),
        ("CHM-104", "奥希替尼片", "泰瑞安", "CHEMICAL", "AMBIENT", 5580.0, 0.13, 36, False),
        ("CHM-105", "利伐沙班片", "拜瑞舒", "CHEMICAL", "AMBIENT", 96.0, 0.13, 36, True),
        ("CHM-106", "美罗培南注射用粉针", "美平康", "CHEMICAL", "AMBIENT", 135.0, 0.13, 24, True),
        ("CHM-107", "沙库巴曲缬沙坦钠片", "诺欣安", "CHEMICAL", "AMBIENT", 86.0, 0.13, 36, False),
    ]
    con.executemany("INSERT INTO mdm_products VALUES (?,?,?,?,?,?,?,?,?)", products)
    prod_map = {p[0]: p for p in products}

    locations = [
        # Plants (2)
        ("LOC-PLT-01", "苏州生物制药基地", "PLANT", "华东", "苏州", True),
        ("LOC-PLT-02", "泰州化药制剂基地", "PLANT", "华东", "泰州", True),
        # Regional Cold-Chain Distribution Centers (5)
        ("LOC-RDC-01", "华东中心冷链总仓（昆山）", "RDC", "华东", "昆山", True),
        ("LOC-CDC-EC", "华东区域冷链仓（上海）", "CDC", "华东", "上海", True),
        ("LOC-CDC-NC", "华北区域冷链仓（北京）", "CDC", "华北", "北京", True),
        ("LOC-CDC-SC", "华南区域冷链仓（广州）", "CDC", "华南", "广州", True),
        ("LOC-CDC-SW", "西南区域冷链仓（成都）", "CDC", "西南", "成都", True),
        # Distributors (8)
        ("LOC-DST-EC1", "国药控股上海医药商业", "DISTRIBUTOR", "华东", "上海", True),
        ("LOC-DST-EC2", "上药控股华东分销中心", "DISTRIBUTOR", "华东", "杭州", True),
        ("LOC-DST-EC3", "华润医药江苏商业公司", "DISTRIBUTOR", "华东", "南京", True),
        ("LOC-DST-NC1", "国药控股北京华鸿医药", "DISTRIBUTOR", "华北", "北京", True),
        ("LOC-DST-NC2", "九州通华北医药商业", "DISTRIBUTOR", "华北", "天津", True),
        ("LOC-DST-SC1", "广州医药股份有限公司", "DISTRIBUTOR", "华南", "广州", True),
        ("LOC-DST-SC2", "国控深圳医药商业", "DISTRIBUTOR", "华南", "深圳", True),
        ("LOC-DST-SW1", "科伦医药西南商业公司", "DISTRIBUTOR", "西南", "成都", True),
        # Hospitals (20)
        ("LOC-HSP-EC1", "复旦大学附属中山医院", "HOSPITAL", "华东", "上海", True),
        ("LOC-HSP-EC2", "上海交通大学医学院附属瑞金医院", "HOSPITAL", "华东", "上海", True),
        ("LOC-HSP-EC3", "浙江大学医学院附属第一医院", "HOSPITAL", "华东", "杭州", True),
        ("LOC-HSP-EC4", "江苏省人民医院", "HOSPITAL", "华东", "南京", True),
        ("LOC-HSP-EC5", "复旦大学附属肿瘤医院", "HOSPITAL", "华东", "上海", True),
        ("LOC-HSP-EC6", "苏州大学附属第一医院", "HOSPITAL", "华东", "苏州", True),
        ("LOC-HSP-NC1", "北京协和医院", "HOSPITAL", "华北", "北京", True),
        ("LOC-HSP-NC2", "北京大学肿瘤医院", "HOSPITAL", "华北", "北京", True),
        ("LOC-HSP-NC3", "中国人民解放军总医院(301)", "HOSPITAL", "华北", "北京", True),
        ("LOC-HSP-NC4", "天津医科大学肿瘤医院", "HOSPITAL", "华北", "天津", True),
        ("LOC-HSP-NC5", "山东大学齐鲁医院", "HOSPITAL", "华北", "济南", True),
        ("LOC-HSP-SC1", "中山大学附属第一医院", "HOSPITAL", "华南", "广州", True),
        ("LOC-HSP-SC2", "中山大学肿瘤防治中心", "HOSPITAL", "华南", "广州", True),
        ("LOC-HSP-SC3", "广东省人民医院", "HOSPITAL", "华南", "广州", True),
        ("LOC-HSP-SC4", "深圳市人民医院", "HOSPITAL", "华南", "深圳", True),
        ("LOC-HSP-SC5", "南方医科大学南方医院", "HOSPITAL", "华南", "广州", True),
        ("LOC-HSP-SW1", "四川大学华西医院", "HOSPITAL", "西南", "成都", True),
        ("LOC-HSP-SW2", "重庆医科大学附属第一医院", "HOSPITAL", "西南", "重庆", True),
        ("LOC-HSP-SW3", "四川省肿瘤医院", "HOSPITAL", "西南", "成都", True),
        ("LOC-HSP-SW4", "昆明医科大学第一附属医院", "HOSPITAL", "西南", "昆明", True),
    ]
    con.executemany("INSERT INTO mdm_locations VALUES (?,?,?,?,?,?)", locations)
    region_to_cdc = {
        "华东": "LOC-CDC-EC",
        "华北": "LOC-CDC-NC",
        "华南": "LOC-CDC-SC",
        "西南": "LOC-CDC-SW",
    }
    hospitals_by_region: dict[str, list[str]] = {"华东": [], "华北": [], "华南": [], "西南": []}
    distributors_by_region: dict[str, list[str]] = {"华东": [], "华北": [], "华南": [], "西南": []}
    for loc_id, _, ltype, reg, _, _ in locations:
        if ltype == "HOSPITAL":
            hospitals_by_region[reg].append(loc_id)
        elif ltype == "DISTRIBUTOR":
            distributors_by_region[reg].append(loc_id)

    # ------------------------------------------------------------------
    # 3. Upstream Suppliers & API Lots
    # ------------------------------------------------------------------
    suppliers = [
        ("SUP-01", "苏源生物原料有限公司", "重组人源单抗细胞株培养基及原液", "WARNING", 14, "HIGH"),
        ("SUP-02", "华海药业原料药事业部", "他汀类高纯度化学原料药", "VALID", 10, "LOW"),
        ("SUP-03", "凯莱英生物CDMO原液中心", "单抗与重组蛋白原液", "VALID", 16, "LOW"),
        ("SUP-04", "药明生物原液供应基地", "疫苗抗原与佐剂原料", "VALID", 15, "MEDIUM"),
        ("SUP-05", "浙江医药合成原料厂", "替尼类靶向药中间体及API", "VALID", 12, "LOW"),
        ("SUP-06", "普洛药业抗感染API中心", "碳青霉烯类无菌原料药", "VALID", 11, "LOW"),
        ("SUP-07", "博腾生物佐剂原料公司", "带状疱疹疫苗重组糖蛋白原料", "WARNING", 18, "HIGH"),
        ("SUP-08", "海正药业原料药中心", "心血管口服固体制剂API", "VALID", 10, "LOW"),
    ]
    con.executemany("INSERT INTO erp_api_suppliers VALUES (?,?,?,?,?,?)", suppliers)

    api_lots = [
        # Storyline A exact delayed API lot!
        ("API-202611-03", "SUP-01", date(2026, 10, 15), date(2026, 11, 5), date(2026, 11, 14), 9, True),
        # Storyline A2 vaccine delayed API lot
        ("API-202611-09", "SUP-07", date(2026, 10, 20), date(2026, 11, 10), date(2026, 11, 17), 7, True),
    ]
    for i in range(1, 59):
        sup = suppliers[(i - 1) % len(suppliers)]
        po_d = START_DATE + timedelta(days=rng.randint(0, 150))
        plan_d = po_d + timedelta(days=sup[4])
        if sup[5] == "HIGH":
            delay = rng.choice([0, 2, 4, 6, 8])
        elif sup[5] == "MEDIUM":
            delay = rng.choice([0, 0, 1, 3])
        else:
            delay = rng.choice([0, 0, 0, 1])
        act_d = plan_d + timedelta(days=delay)
        qc_ok = False if (sup[5] == "HIGH" and i % 17 == 0) else True
        api_lots.append((f"API-2026-{i:03d}", sup[0], po_d, plan_d, act_d, delay, qc_ok))
    con.executemany("INSERT INTO erp_api_po_lots VALUES (?,?,?,?,?,?,?)", api_lots)

    # ------------------------------------------------------------------
    # 4. Production Batches (120 batches including anchored storyline batches)
    # ------------------------------------------------------------------
    anchored_batches = [
        # Storyline A: MAB-001
        ("LOT-202607-01", "MAB-001", "API-2026-001", "LOC-PLT-01", date(2026, 7, 5), date(2028, 7, 5), 1200, "RELEASED"),
        ("LOT-202609-05", "MAB-001", "API-2026-009", "LOC-PLT-01", date(2026, 9, 10), date(2028, 9, 10), 600, "FROZEN"),
        ("LOT-202611-01", "MAB-001", "API-202611-03", "LOC-PLT-01", date(2026, 11, 28), date(2028, 11, 28), 800, "QUARANTINE"),
        ("LOT-202604-02", "MAB-001", "API-2026-003", "LOC-PLT-01", date(2025, 4, 20), date(2027, 4, 20), 900, "RELEASED"),  # Near expiry (117d!)
        ("LOT-202608-04", "MAB-001", "API-2026-011", "LOC-PLT-01", date(2026, 8, 15), date(2028, 8, 15), 1000, "RELEASED"),
        # Storyline A2: VAC-201 South China watch + near expiry SW
        ("LOT-202608-12", "VAC-201", "API-2026-004", "LOC-PLT-01", date(2026, 8, 10), date(2028, 8, 10), 1000, "RELEASED"),
        ("LOT-202610-09", "VAC-201", "API-2026-012", "LOC-PLT-01", date(2026, 10, 12), date(2028, 10, 12), 300, "FROZEN"),
        ("LOT-202611-18", "VAC-201", "API-202611-09", "LOC-PLT-01", date(2026, 12, 1), date(2028, 12, 1), 600, "QUARANTINE"),
        ("LOT-202505-07", "VAC-201", "API-2026-004", "LOC-PLT-01", date(2025, 5, 25), date(2027, 5, 25), 700, "RELEASED"),  # Near expiry (152d!)
        # Storyline C: Tiered near-expiry contrast batches
        # Biologic expiring in 142d -> triggers <=180d
        ("LOT-202505-15", "MAB-002", "API-2026-003", "LOC-PLT-01", date(2025, 5, 15), date(2027, 5, 15), 600, "RELEASED"),
        # Biologic expiring in 270d -> does NOT trigger <=180d (proves biologic != 365d)
        ("LOT-202509-20", "MAB-003", "API-2026-003", "LOC-PLT-01", date(2025, 9, 20), date(2027, 9, 20), 800, "RELEASED"),
        # Chemical expiring in 270d -> DOES trigger <=365d (proves chemical = 365d!)
        ("LOT-202409-20", "CHM-102", "API-2026-002", "LOC-PLT-02", date(2024, 9, 20), date(2027, 9, 20), 15000, "RELEASED"),
        # Chemical expiring in 290d -> DOES trigger <=365d!
        ("LOT-202410-10", "CHM-105", "API-2026-008", "LOC-PLT-02", date(2024, 10, 10), date(2027, 10, 10), 10000, "RELEASED"),
        # Chemical high-value oncology drug expiring in 240d -> DOES trigger <=365d!
        ("LOT-202408-21", "CHM-104", "API-2026-005", "LOC-PLT-02", date(2024, 8, 21), date(2027, 8, 21), 500, "RELEASED"),
        # Already expired batch sitting locked in warehouse (trap for naive SQL)
        ("LOT-202411-99", "CHM-101", "API-2026-002", "LOC-PLT-02", date(2023, 11, 15), date(2026, 11, 15), 2000, "REJECTED"),
    ]

    batches = list(anchored_batches)
    prod_batches: dict[str, list[str]] = {p[0]: [] for p in products}
    for b in anchored_batches:
        if b[7] == "RELEASED":
            prod_batches[b[1]].append(b[0])

    for idx in range(1, 106):
        p = products[(idx - 1) % len(products)]
        pid, _, _, cat, _, _, _, shelf_m, _ = p
        plant = "LOC-PLT-01" if cat in ("BIOLOGIC", "VACCINE") else "LOC-PLT-02"
        api_lot = api_lots[2 + (idx % 50)][0]
        mfg_d = date(2026, 7, 1) + timedelta(days=rng.randint(0, 165))
        exp_d = mfg_d + timedelta(days=shelf_m * 30)
        qty = rng.randint(500, 1800) if cat in ("BIOLOGIC", "VACCINE") else rng.randint(3000, 15000)
        qa_st = "RELEASED"
        bno = f"LOT-2026-{idx:03d}"
        batches.append((bno, pid, api_lot, plant, mfg_d, exp_d, qty, qa_st))
        prod_batches[pid].append(bno)

    con.executemany("INSERT INTO mes_prod_batches VALUES (?,?,?,?,?,?,?,?)", batches)

    # ------------------------------------------------------------------
    # 5. Midstream Carriers, Shipments (600) & IoT Cold-Chain Logs (~45)
    # ------------------------------------------------------------------
    carriers = [
        ("CAR-01", "国药冷链物流", "A", True),
        ("CAR-02", "顺丰医药冷运", "A", True),
        ("CAR-03", "捷冷物流", "B", True),
        ("CAR-04", "华通普药快运", "B", False),
    ]
    con.executemany("INSERT INTO tms_carriers VALUES (?,?,?,?)", carriers)

    shipments = [
        # Storyline A exact GSP excursion shipment!
        (
            "SHP-202612-088", "LOT-202609-05", "CAR-03", "LOC-PLT-01", "LOC-CDC-EC",
            "苏州基地 → 华东上海冷链仓",
            date(2026, 12, 16), date(2026, 12, 18), date(2026, 12, 19),
            600, 600, True, "EXCEPTION",
        ),
        # Storyline A2 exact South China vaccine excursion!
        (
            "SHP-202612-091", "LOT-202610-09", "CAR-03", "LOC-PLT-01", "LOC-CDC-SC",
            "苏州基地 → 华南广州冷链仓",
            date(2026, 12, 14), date(2026, 12, 17), date(2026, 12, 17),
            300, 300, True, "EXCEPTION",
        ),
    ]
    cold_events = [
        (
            "EVT-CC-041", "SHP-202612-088", "LOT-202609-05", "IOT-EC-882",
            date(2026, 12, 18), 11.4, 3.1, 210, "CRITICAL", "FROZEN",
        ),
        (
            "EVT-CC-042", "SHP-202612-091", "LOT-202610-09", "IOT-SC-419",
            date(2026, 12, 16), 10.8, 2.9, 165, "CRITICAL", "FROZEN",
        ),
    ]

    cold_routes = [
        ("LOC-PLT-01", "LOC-CDC-EC", "苏州基地 → 华东上海冷链仓"),
        ("LOC-PLT-01", "LOC-CDC-NC", "苏州基地 → 华北北京冷链仓"),
        ("LOC-PLT-01", "LOC-CDC-SC", "苏州基地 → 华南广州冷链仓"),
        ("LOC-PLT-01", "LOC-CDC-SW", "苏州基地 → 西南成都冷链仓"),
        ("LOC-RDC-01", "LOC-CDC-EC", "昆山总仓 → 华东上海冷链仓"),
        ("LOC-RDC-01", "LOC-CDC-SC", "昆山总仓 → 华南广州冷链仓"),
    ]
    ambient_routes = [
        ("LOC-PLT-02", "LOC-CDC-EC", "泰州基地 → 华东上海仓"),
        ("LOC-PLT-02", "LOC-CDC-NC", "泰州基地 → 华北北京仓"),
        ("LOC-PLT-02", "LOC-CDC-SC", "泰州基地 → 华南广州仓"),
        ("LOC-PLT-02", "LOC-CDC-SW", "泰州基地 → 西南成都仓"),
    ]

    cold_prods = [p[0] for p in products if p[4] == "2-8C"]
    ambient_prods = [p[0] for p in products if p[4] == "AMBIENT"]

    evt_seq = 1
    for i in range(1, 599):
        is_cold = i <= 420
        if is_cold:
            pid = rng.choice(cold_prods)
            bno = rng.choice(prod_batches[pid])
            carrier_id = rng.choices(["CAR-01", "CAR-02", "CAR-03"], weights=[40, 35, 25], k=1)[0]
            if carrier_id == "CAR-03":
                # Concentrate CAR-03 on East/South China corridors for storyline clarity
                from_l, to_l, rname = rng.choice([cold_routes[0], cold_routes[2], cold_routes[4], cold_routes[5]])
            else:
                from_l, to_l, rname = rng.choice(cold_routes)
        else:
            pid = rng.choice(ambient_prods)
            bno = rng.choice(prod_batches[pid])
            carrier_id = rng.choices(["CAR-04", "CAR-01", "CAR-02"], weights=[60, 20, 20], k=1)[0]
            from_l, to_l, rname = rng.choice(ambient_routes)

        ship_d = START_DATE + timedelta(days=rng.randint(0, 170))
        transit_std = rng.choice([2, 3, 4])
        promised_d = ship_d + timedelta(days=transit_std)

        # Carrier-specific OTIF & GSP excursion probabilities
        if carrier_id == "CAR-01":
            late = rng.random() < 0.02
            short = rng.random() < 0.008
            excursion = is_cold and (rng.random() < 0.01)
        elif carrier_id == "CAR-02":
            late = rng.random() < 0.025
            short = rng.random() < 0.01
            excursion = is_cold and (rng.random() < 0.015)
        elif carrier_id == "CAR-03":
            # Intentional trap: on-time & in-full is ~92%, but cold excursion rate is ~18% -> real GSP OTIF ~76%!
            late = rng.random() < 0.06
            short = rng.random() < 0.025
            excursion = is_cold and (rng.random() < 0.19)
        else:
            late = rng.random() < 0.05
            short = rng.random() < 0.02
            excursion = False

        delivered_d = promised_d + timedelta(days=rng.randint(1, 3)) if late else promised_d - timedelta(days=rng.choice([0, 0, 1]))
        ord_qty = rng.randint(100, 800) if is_cold else rng.randint(500, 4000)
        del_qty = max(10, ord_qty - rng.randint(5, 40)) if short else ord_qty
        shp_status = "EXCEPTION" if excursion else "DELIVERED"
        shp_id = f"SHP-2026-{i:04d}"

        shipments.append((
            shp_id, bno, carrier_id, from_l, to_l, rname,
            ship_d, promised_d, delivered_d, ord_qty, del_qty, excursion, shp_status,
        ))

        if excursion:
            sev = "CRITICAL" if rng.random() < 0.45 else "MINOR"
            max_t = round(rng.uniform(9.5, 12.6), 1) if sev == "CRITICAL" else round(rng.uniform(8.3, 9.4), 1)
            dur = rng.randint(90, 240) if sev == "CRITICAL" else rng.randint(25, 75)
            disp = "FROZEN" if sev == "CRITICAL" else "RELEASED_WITH_DEVIATION"
            cold_events.append((
                f"EVT-CC-{evt_seq:03d}", shp_id, bno, f"IOT-{to_l[-2:]}-{rng.randint(100,999)}",
                delivered_d - timedelta(days=1), max_t, round(rng.uniform(2.2, 4.0), 1), dur, sev, disp,
            ))
            evt_seq += 1

    con.executemany("INSERT INTO tms_shipments VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", shipments)
    con.executemany("INSERT INTO iot_coldchain_logs VALUES (?,?,?,?,?,?,?,?,?,?)", cold_events)

    # ------------------------------------------------------------------
    # 6. Downstream Batch Inventory Snapshots (Latest = 2026-12-24 + 3 prior months)
    # ------------------------------------------------------------------
    inv_rows = []
    inv_seq = 1

    def add_inv(snap_d, loc_id, bno, pid, on_hand, locked, avail, safety, demand, status):
        nonlocal inv_seq
        inv_rows.append((
            f"INV-{inv_seq:05d}", snap_d, loc_id, bno, pid,
            on_hand, locked, avail, safety, demand, status,
        ))
        inv_seq += 1

    # --- Latest Snapshot (2026-12-24): Anchored Storyline A & C records ---
    # MAB-001 at East China CDC: 180 available (6.0d!) + 600 GSP_FROZEN (trap: on_hand=780!)
    add_inv(REF_DATE, "LOC-CDC-EC", "LOT-202607-01", "MAB-001", 180, 0, 180, 350, 30.0, "AVAILABLE")
    add_inv(REF_DATE, "LOC-CDC-EC", "LOT-202609-05", "MAB-001", 600, 600, 0, 350, 30.0, "GSP_FROZEN")
    # MAB-001 at Plant: 800 QA_QUARANTINE
    add_inv(REF_DATE, "LOC-PLT-01", "LOT-202611-01", "MAB-001", 800, 800, 0, 0, 0.0, "QA_QUARANTINE")
    # MAB-001 at North China CDC: 500 near-expiry (4m left) + 220 fresh = 720 available (60d surplus!)
    add_inv(REF_DATE, "LOC-CDC-NC", "LOT-202604-02", "MAB-001", 500, 0, 500, 200, 12.0, "AVAILABLE")
    add_inv(REF_DATE, "LOC-CDC-NC", "LOT-202608-04", "MAB-001", 220, 0, 220, 200, 12.0, "AVAILABLE")
    # MAB-001 at South China & Southwest CDC (healthy)
    add_inv(REF_DATE, "LOC-CDC-SC", "LOT-202608-04", "MAB-001", 340, 0, 340, 220, 15.0, "AVAILABLE")
    add_inv(REF_DATE, "LOC-CDC-SW", "LOT-202608-04", "MAB-001", 260, 0, 260, 150, 10.0, "AVAILABLE")

    # VAC-201 at South China CDC: 160 available (8.0d stockout risk!) + 300 GSP_FROZEN
    add_inv(REF_DATE, "LOC-CDC-SC", "LOT-202608-12", "VAC-201", 160, 0, 160, 250, 20.0, "AVAILABLE")
    add_inv(REF_DATE, "LOC-CDC-SC", "LOT-202610-09", "VAC-201", 300, 300, 0, 250, 20.0, "GSP_FROZEN")
    add_inv(REF_DATE, "LOC-PLT-01", "LOT-202611-18", "VAC-201", 600, 600, 0, 0, 0.0, "QA_QUARANTINE")
    # VAC-201 at Southwest CDC: 400 near-expiry (152d left)
    add_inv(REF_DATE, "LOC-CDC-SW", "LOT-202505-07", "VAC-201", 400, 0, 400, 160, 11.0, "AVAILABLE")
    add_inv(REF_DATE, "LOC-CDC-EC", "LOT-202608-12", "VAC-201", 420, 0, 420, 240, 18.0, "AVAILABLE")
    add_inv(REF_DATE, "LOC-CDC-NC", "LOT-202608-12", "VAC-201", 360, 0, 360, 200, 14.0, "AVAILABLE")

    # Storyline C: Near-expiry showcase batches (tiered rules!)
    add_inv(REF_DATE, "LOC-CDC-SC", "LOT-202505-15", "MAB-002", 300, 0, 300, 180, 12.0, "AVAILABLE")    # Biologic 142d -> RISK (¥55.5万)
    add_inv(REF_DATE, "LOC-CDC-EC", "LOT-202509-20", "MAB-003", 380, 0, 380, 160, 12.0, "AVAILABLE")    # Biologic 270d -> SAFE (>180d)
    add_inv(REF_DATE, "LOC-CDC-EC", "LOT-202409-20", "CHM-102", 8000, 0, 8000, 4000, 260.0, "AVAILABLE") # Chemical 270d -> RISK (<=365d, ¥33.6万)
    add_inv(REF_DATE, "LOC-CDC-NC", "LOT-202410-10", "CHM-105", 5500, 0, 5500, 2500, 160.0, "AVAILABLE") # Chemical 290d -> RISK (<=365d, ¥52.8万)
    add_inv(REF_DATE, "LOC-CDC-EC", "LOT-202408-21", "CHM-104", 180, 0, 180, 90, 5.5, "AVAILABLE")       # Chemical 240d -> RISK (<=365d, ¥100.44万)
    # Expired locked trap batch
    add_inv(REF_DATE, "LOC-CDC-SW", "LOT-202411-99", "CHM-101", 1200, 1200, 0, 1500, 90.0, "EXPIRED")

    # Fill remaining healthy products across the 4 CDCs + 1 RDC
    cdcs = ["LOC-CDC-EC", "LOC-CDC-NC", "LOC-CDC-SC", "LOC-CDC-SW", "LOC-RDC-01"]
    already_placed = {(r[2], r[4]) for r in inv_rows if r[1] == REF_DATE}
    for p in products:
        pid, _, _, cat, _, _, _, _, _ = p
        fresh_batches = [b for b in prod_batches[pid] if b.startswith("LOT-2026-")]
        if not fresh_batches:
            continue
        for loc in cdcs:
            if (loc, pid) in already_placed:
                continue
            bno = rng.choice(fresh_batches)
            if cat in ("BIOLOGIC", "VACCINE"):
                demand = round(rng.uniform(8.0, 22.0), 1)
                safety = int(demand * 12)
                avail = int(demand * rng.uniform(22.0, 42.0))
            else:
                demand = round(rng.uniform(80.0, 260.0), 1)
                safety = int(demand * 14)
                avail = int(demand * rng.uniform(25.0, 50.0))
            locked = rng.choice([0, 0, 0, int(avail * 0.05)])
            add_inv(REF_DATE, loc, bno, pid, avail + locked, locked, avail, safety, demand, "AVAILABLE")

    # Add 3 historical monthly snapshots so trend analysis works cleanly
    for hist_d in [date(2026, 9, 30), date(2026, 10, 31), date(2026, 11, 30)]:
        for p in products:
            pid, _, _, cat, _, _, _, _, _ = p
            fresh_batches = [b for b in prod_batches[pid] if b.startswith("LOT-2026-")]
            if not fresh_batches:
                continue
            for loc in cdcs[:4]:
                bno = rng.choice(fresh_batches)
                demand = round(rng.uniform(10.0, 25.0), 1) if cat in ("BIOLOGIC", "VACCINE") else round(rng.uniform(90.0, 240.0), 1)
                safety = int(demand * 12)
                avail = int(demand * rng.uniform(18.0, 38.0))
                add_inv(hist_d, loc, bno, pid, avail, 0, avail, safety, demand, "AVAILABLE")

    con.executemany("INSERT INTO wms_batch_inventory VALUES (?,?,?,?,?,?,?,?,?,?,?)", inv_rows)

    # ------------------------------------------------------------------
    # 7. Downstream Sales & Distribution Flow Orders (3,500 rows)
    # ------------------------------------------------------------------
    sales_rows = []
    # Emphasize key focus drugs for compelling charts
    focus_weights = {
        "MAB-001": 16, "MAB-002": 11, "MAB-003": 7, "MAB-004": 8, "INS-005": 6,
        "VAC-201": 9, "VAC-202": 7, "VAC-203": 4,
        "CHM-101": 7, "CHM-102": 14, "CHM-103": 6, "CHM-104": 10, "CHM-105": 6, "CHM-106": 4, "CHM-107": 5,
    }
    prod_ids = list(focus_weights.keys())
    p_weights = list(focus_weights.values())

    for i in range(1, 3501):
        ord_d = START_DATE + timedelta(days=rng.randint(0, (REF_DATE - START_DATE).days))
        reg = rng.choices(["华东", "华北", "华南", "西南"], weights=[38, 24, 23, 15], k=1)[0]
        pid = rng.choices(prod_ids, weights=p_weights, k=1)[0]
        _, _, _, cat, _, unit_net, tax_r, _, _ = prod_map[pid]
        bno = rng.choice(prod_batches[pid])
        from_cdc = region_to_cdc[reg]

        # Intentionally higher commercial transfer share in East China (~32%) to create strong Storyline B A/B contrast!
        if reg == "华东":
            otype = rng.choices(
                ["DIRECT_HOSPITAL", "DISTRIBUTOR_TRANSFER", "RETURN", "SAMPLE"],
                weights=[57, 33, 6, 4],
                k=1,
            )[0]
        else:
            otype = rng.choices(
                ["DIRECT_HOSPITAL", "DISTRIBUTOR_TRANSFER", "RETURN", "SAMPLE"],
                weights=[68, 22, 6, 4],
                k=1,
            )[0]

        if otype == "DISTRIBUTOR_TRANSFER":
            cust_loc = rng.choice(distributors_by_region[reg])
        else:
            cust_loc = rng.choice(hospitals_by_region[reg])

        # Status mix: ~6% CANCELLED, ~2% IN_TRANSIT
        if ord_d >= REF_DATE - timedelta(days=3) and rng.random() < 0.25:
            status = "IN_TRANSIT"
        elif rng.random() < 0.065:
            status = "CANCELLED"
        else:
            status = "COMPLETED"

        if cat in ("BIOLOGIC", "VACCINE"):
            base_qty = rng.randint(4, 28) if otype != "RETURN" else rng.randint(1, 8)
        elif pid == "CHM-104":
            base_qty = rng.randint(2, 12) if otype != "RETURN" else rng.randint(1, 4)
        else:
            base_qty = rng.randint(60, 420) if otype != "RETURN" else rng.randint(15, 90)

        if otype == "SAMPLE":
            base_qty = max(1, base_qty // 4)

        # Positive storage for RETURN too -> classic ERP trap when naive SQL sums without CASE!
        amt_net = round(base_qty * unit_net, 2)
        amt_tax = round(amt_net * (1.0 + tax_r), 2)

        sales_rows.append((
            f"ORD-2026-{i:05d}", ord_d, pid, bno, from_cdc, cust_loc,
            otype, base_qty, amt_tax, amt_net, status,
        ))

    con.executemany("INSERT INTO erp_sales_orders VALUES (?,?,?,?,?,?,?,?,?,?,?)", sales_rows)

    counts = {}
    for tbl in [
        "mdm_products", "mdm_locations", "erp_api_suppliers", "erp_api_po_lots",
        "mes_prod_batches", "tms_carriers", "tms_shipments", "iot_coldchain_logs",
        "wms_batch_inventory", "erp_sales_orders",
    ]:
        counts[tbl] = con.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]

    con.close()
    return counts


if __name__ == "__main__":
    out = Path(__file__).resolve().parents[2] / "backend" / "data" / "pharma.duckdb"
    res = generate_pharma_db(out)
    print(f"Generated {out}:")
    for k, v in res.items():
        print(f"  {k}: {v}")
