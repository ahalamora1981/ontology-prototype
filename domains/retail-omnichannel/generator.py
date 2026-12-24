"""Deterministic synthetic DuckDB generator for the Retail Omnichannel comparison pack.

Creates 3 tables (retail_stores, retail_skus, retail_orders) with realistic BI semantic traps:
  - Mixed order_status: PAID, REFUNDED, CANCELLED, TEST_ORDER (internal QA load-test orders)
  - gmv_gross (list price before promo) vs net_sales (actual net paid amount)
  - Elevated refund rate in ONLINE Apparel/Footwear SKUs for root-cause + Action demo
"""

from __future__ import annotations

import random
from datetime import date, timedelta
from pathlib import Path

import duckdb

REF_DATE = date(2026, 12, 24)
START_DATE = date(2026, 10, 1)


def generate_retail_db(db_path: str | Path) -> dict[str, int]:
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()

    rng = random.Random(202602)
    con = duckdb.connect(str(db_path))

    con.execute("""
    CREATE TABLE retail_stores (
        store_id VARCHAR PRIMARY KEY,
        store_name VARCHAR,
        region VARCHAR,
        channel VARCHAR,      -- OFFLINE | ONLINE | MINI_PROGRAM
        city_tier VARCHAR
    );

    CREATE TABLE retail_skus (
        sku_id VARCHAR PRIMARY KEY,
        sku_name VARCHAR,
        category VARCHAR,
        unit_price DOUBLE,
        cost_price DOUBLE,
        is_hero_sku BOOLEAN
    );

    CREATE TABLE retail_orders (
        order_id VARCHAR PRIMARY KEY,
        order_date DATE,
        store_id VARCHAR,
        sku_id VARCHAR,
        member_id VARCHAR,
        qty INTEGER,
        gmv_gross DOUBLE,
        net_sales DOUBLE,
        order_status VARCHAR  -- PAID | REFUNDED | CANCELLED | TEST_ORDER
    );
    """)

    stores = [
        ("ST-EC-01", "上海静安旗舰店", "华东", "OFFLINE", "T1"),
        ("ST-EC-02", "杭州万象城店", "华东", "OFFLINE", "T1"),
        ("ST-EC-03", "华东天猫官方旗舰店", "华东", "ONLINE", "T1"),
        ("ST-EC-04", "华东小程序云仓", "华东", "MINI_PROGRAM", "T1"),
        ("ST-EC-05", "南京德基直营店", "华东", "OFFLINE", "T2"),
        ("ST-NC-01", "北京三里屯旗舰店", "华北", "OFFLINE", "T1"),
        ("ST-NC-02", "北京国贸精选店", "华北", "OFFLINE", "T1"),
        ("ST-NC-03", "华北京东官方旗舰店", "华北", "ONLINE", "T1"),
        ("ST-NC-04", "华北小程序云仓", "华北", "MINI_PROGRAM", "T1"),
        ("ST-NC-05", "天津万象城店", "华北", "OFFLINE", "T2"),
        ("ST-SC-01", "深圳万象天地店", "华南", "OFFLINE", "T1"),
        ("ST-SC-02", "广州天环广场店", "华南", "OFFLINE", "T1"),
        ("ST-SC-03", "华南抖音官方旗舰店", "华南", "ONLINE", "T1"),
        ("ST-SC-04", "华南小程序云仓", "华南", "MINI_PROGRAM", "T1"),
        ("ST-SC-05", "厦门万象城店", "华南", "OFFLINE", "T2"),
        ("ST-SW-01", "成都太古里旗舰店", "西南", "OFFLINE", "T1"),
        ("ST-SW-02", "重庆来福士店", "西南", "OFFLINE", "T2"),
        ("ST-SW-03", "西南综合电商仓", "西南", "ONLINE", "T2"),
        ("ST-SW-04", "西南小程序云仓", "西南", "MINI_PROGRAM", "T2"),
        ("ST-SW-05", "昆明恒隆直营店", "西南", "OFFLINE", "T2"),
    ]
    con.executemany("INSERT INTO retail_stores VALUES (?,?,?,?,?)", stores)

    skus = [
        ("SKU-01", "极地防风三合一冲锋衣", "户外服饰", 1299.0, 480.0, True),
        ("SKU-02", "轻量化鹅绒羽绒服", "户外服饰", 1699.0, 620.0, True),
        ("SKU-03", "全天候越野跑鞋 Pro", "运动鞋履", 899.0, 310.0, True),
        ("SKU-04", "缓震马拉松碳板跑鞋", "运动鞋履", 1199.0, 420.0, True),
        ("SKU-05", "速干透气运动T恤", "基础服饰", 249.0, 72.0, False),
        ("SKU-06", "机能防泼水休闲裤", "基础服饰", 499.0, 165.0, False),
        ("SKU-07", "轻量徒步双肩包 28L", "装备配件", 599.0, 190.0, True),
        ("SKU-08", "钛合金保温运动水壶", "装备配件", 299.0, 88.0, False),
        ("SKU-09", "美利奴羊毛保暖打底衫", "户外服饰", 599.0, 210.0, False),
        ("SKU-10", "城市通勤防水乐福鞋", "运动鞋履", 799.0, 280.0, False),
        ("SKU-11", "防晒冰丝皮肤衣", "基础服饰", 359.0, 110.0, False),
        ("SKU-12", "专业登山杖（碳纤维）", "装备配件", 459.0, 150.0, False),
    ]
    con.executemany("INSERT INTO retail_skus VALUES (?,?,?,?,?,?)", skus)

    # Create a pool of 260 members so realistic repurchase rates (~38%-48%) emerge
    members = [f"MEM-{m:04d}" for m in range(1, 261)]
    orders = []

    for i in range(1, 1401):
        ord_d = START_DATE + timedelta(days=rng.randint(0, (REF_DATE - START_DATE).days))
        st = rng.choice(stores)
        sku = rng.choice(skus)
        channel = st[3]
        cat = sku[2]

        # Elevated refund rate on ONLINE Apparel/Footwear for storyline
        if channel == "ONLINE" and cat in ("户外服饰", "运动鞋履"):
            ostatus = rng.choices(["PAID", "REFUNDED", "CANCELLED", "TEST_ORDER"], weights=[64, 22, 6, 8], k=1)[0]
        elif channel == "ONLINE":
            ostatus = rng.choices(["PAID", "REFUNDED", "CANCELLED", "TEST_ORDER"], weights=[71, 15, 6, 8], k=1)[0]
        elif channel == "MINI_PROGRAM":
            ostatus = rng.choices(["PAID", "REFUNDED", "CANCELLED", "TEST_ORDER"], weights=[74, 12, 6, 8], k=1)[0]
        else:
            ostatus = rng.choices(["PAID", "REFUNDED", "CANCELLED", "TEST_ORDER"], weights=[84, 5, 4, 7], k=1)[0]

        member_id = None if (ostatus == "TEST_ORDER" or rng.random() < 0.12) else rng.choice(members)
        qty = rng.choices([1, 2, 3], weights=[72, 22, 6], k=1)[0]
        gmv = round(qty * sku[3], 2)
        discount = rng.uniform(0.76, 0.90) if channel == "ONLINE" else rng.uniform(0.84, 0.96)
        net = round(gmv * discount, 2)

        orders.append((f"RET-2026-{i:05d}", ord_d, st[0], sku[0], member_id, qty, gmv, net, ostatus))

    con.executemany("INSERT INTO retail_orders VALUES (?,?,?,?,?,?,?,?,?)", orders)

    counts = {
        "retail_stores": con.execute("SELECT COUNT(*) FROM retail_stores").fetchone()[0],
        "retail_skus": con.execute("SELECT COUNT(*) FROM retail_skus").fetchone()[0],
        "retail_orders": con.execute("SELECT COUNT(*) FROM retail_orders").fetchone()[0],
    }
    con.close()
    return counts


if __name__ == "__main__":
    out = Path(__file__).resolve().parents[2] / "backend" / "data" / "retail.duckdb"
    res = generate_retail_db(out)
    print(f"Generated {out}:")
    for k, v in res.items():
        print(f"  {k}: {v}")
