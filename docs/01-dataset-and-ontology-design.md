# 医药供应链 Ontology 原型：仿真数据集与本体设计文档（已确认版）

- **文档版本**：v1.0（已定稿）
- **适用范围**：`ontology-prototype` V1 原型（医药供应链客户演示 + 跨行业通用验证）
- **视觉定位**：浅色现代数据工作台风格（Palantir Foundry / Blueprint Light 风格）

---

## 一、已确认的关键业务决策

1. **医药供应链全链路覆盖（三段一体）**：
   - **上游产供段**：原料药（API）供应商、API 采购到货批次、成品生产批号与 QA 质检放行。
   - **中游冷链与 GSP 合规段**：承运商资质与履约、干线/城配冷链运单、IoT 温湿度超限告警与 GSP 处置。
   - **下游商业分销与库存效期段**：批号级库存快照（在库/锁定/可用）、医院纯销与商业调拨流向单据、集采（VBP）与两票制标识。
2. **核心指标与规则口径（已定稿）**：
   - **医院纯销额（不含税）**：仅统计 `order_type = 'DIRECT_HOSPITAL'` 且 `status = 'COMPLETED'` 的 `amt_net`，并扣减同维度 `RETURN` 退货额。
   - **商业调拨占比**：`DISTRIBUTOR_TRANSFER` 金额 /（`DIRECT_HOSPITAL` + `DISTRIBUTOR_TRANSFER`）金额，用于识别渠道压货与串货风险。
   - **有效可售库存**：`wms_batch_inventory.qty_available`，且关联生产批号满足 `qa_status = 'RELEASED'` 与 `exp_date > CURRENT_DATE`。
   - **差异化近效期预警规则**：生物制剂（`BIOLOGIC`）与疫苗（`VACCINE`）距失效 ≤ 180 天（6 个月）；化药（`CHEMICAL`）距失效 ≤ 365 天（12 个月）。
   - **冷链准时足量率（OTIF）**：温控品运单同时满足 `delivered_date <= promised_date`、`delivered_qty = ordered_qty`、`temp_excursion_flag = FALSE`。
   - **断货风险判定规则**：区域仓 `有效可售库存 / avg_daily_demand < 10 天` 或 `有效可售库存 < safety_stock_qty`。
3. **跨行业通用性验证包（已定稿）**：
   - 第二套轻量行业包定为 **「新零售全渠道（`retail-omnichannel`）」**，包含 3 张核心物理表与独立 YAML 本体包，与医药供应链形成鲜明反差，在前端一键热切换以证明底层 Ontology 引擎完全通用。
4. **界面风格（已定稿）**：
   - **浅色现代数据工作台风格（Palantir Light Workbench）**：冷静的浅灰白画布、1px 细边框、高信息密度排版、语义色标（靛蓝/深钴/翠绿/琥珀/绯红）、左侧本体拓扑图 + 中央 AI 问数与 A/B 对比 + 右侧溯源与 Action 推演抽屉。

---

## 二、全链路核心故事线（2026-07 至 2026-12，6 个月跨度）

为保证 Demo 具备强业务冲击力，仿真数据内置 **3 条贯穿产-运-销的真实业务剧情**：

### 剧情 A：核心冷链生物制剂“华东断货风险 + 华北近效期积压”（主线压轴剧情）
- **下游表象（销/库存）**：明星单品 `MAB-001`（重组人源抗 PD-1 单抗注射液，2–8°C 冷链，不含税单价 ¥3,200/支）在**华东区域冷链仓（上海）**有效可售库存仅剩 180 支，按日均 30 支消耗仅能覆盖 **6 天**（远低于 10 天安全红线）；与此同时，**华北区域冷链仓（北京）**积压着 720 支同品可用库存，其中批号 `LOT-202604-02`（500 支）距失效仅剩 **4 个月**，面临 ¥160 万效期损耗风险。
- **上游与中游根因（产 + 运）**：
  1. **产供侧根因**：核心 API 供应商「苏源生物原料」批次 `API-202611-03` 到货延误 **9 天**，导致最新生产批次 `LOT-202611-01`（800 支）目前仍处于 QA 检疫待放行状态（`QUARANTINE`），预计还需 5 天才能放行。
  2. **冷链侧根因**：原定补给华东仓的干线运单 `SHP-202612-088`（承运商「捷冷物流」，600 支，批号 `LOT-202609-05`）在途发生 **3.5 小时 11.4°C 超温事件**（事件 `EVT-CC-041`），触发 GSP 合规冻结（`FROZEN`），600 支虽在库（`qty_on_hand`）但已被锁定不可售（`qty_available = 0`）。
- **Action 推演闭环**：
  - **动作 1（紧急跨仓效期优化调拨）**：建议从华北冷链仓调拨 450 支近效期批次 `LOT-202604-02` 至华东冷链仓（选高 OTIF 承运商「国药冷链」，在途 2 天），可立刻将华东仓覆盖天数由 6 天提升至 **21 天**，同时挽回近效期报废损失约 **¥144 万**（冷链调拨成本仅 ¥1.8 万）。
  - **动作 2（GSP 偏差评审与承运商份额切换）**：对超温批次 `LOT-202609-05` 发起 QA 稳定性偏差评估工单，并建议将华东冷链干线运力从「捷冷物流」切至「国药冷链 / 顺丰医药」。

### 剧情 B：“两票制”商业调拨与含税口径陷阱（A/B 对比核心戏）
- **数据埋点**：化药大单品 `CHM-102`（阿托伐他汀钙片，集采品种）及多款重点药品在 `erp_sales_orders` 中同时包含：
  - `DIRECT_HOSPITAL`（医院纯销）
  - `DISTRIBUTOR_TRANSFER`（商业公司间调拨，占华东区出库单约 32%）
  - `RETURN`（红字退货单）
  - `SAMPLE`（学术推广样品）
  - `CANCELLED`（已取消订单）
  - 且同表并存 `amt_with_tax`（含税）与 `amt_net`（不含税）。
- **A/B 对比效果**：裸 Schema AI 直接 `SUM(amt_with_tax)` 或漏过滤 `DISTRIBUTOR_TRANSFER`/`CANCELLED`/`RETURN`，算出的华东区销售额虚高 **42%+**；Ontology AI 命中认证指标 `hospital_pure_sales_net`，一键呈现精准纯销额与商业调拨占比。

### 剧情 C：差异化近效期规则 & 冷链承运商 OTIF 分化
- **规则差异**：同为距失效 8 个月的库存，生物制剂 `MAB-001`（≤ 6 个月）尚未预警但华北仓 4 个月批次已高亮预警；化药 `CHM-105`（≤ 12 个月）距失效 9 个月即触发近效期预警。裸 AI 通常一刀切写 90 天或 180 天导致漏报或误报。
- **承运商分化**：4 家承运商中，「捷冷物流」温控超限率 18%、OTIF 仅 79%，显著低于「国药冷链」（97.2%）和「顺丰医药」（96.5%）；若裸 AI 计算 OTIF 时漏掉 `temp_excursion_flag = FALSE`，会把「捷冷物流」的准时率高估到 91%，掩盖 GSP 重大合规隐患。

---

## 三、物理仿真数据库表结构（DuckDB）

### A. 医药供应链领域库（10 张表）

| 分段 | 表名 | 业务含义 | 核心字段 | 规划行数 |
| :--- | :--- | :--- | :--- | :---: |
| 主数据 | `mdm_products` | 药品主数据 | `product_id`, `generic_name`, `brand_name`, `category` (`BIOLOGIC`/`CHEMICAL`/`VACCINE`), `storage_temp` (`2-8C`/`AMBIENT`), `unit_price_net`, `tax_rate`, `shelf_life_months`, `is_vbp` | 15 |
| 主数据 | `mdm_locations` | 工厂/仓库/商业/医院节点 | `location_id`, `loc_name`, `loc_type` (`PLANT`/`RDC`/`CDC`/`DISTRIBUTOR`/`HOSPITAL`), `region` (华东/华北/华南/西南), `city`, `cold_chain_certified` | 35 |
| 产供段 | `erp_api_suppliers` | 原料药 API 供应商 | `supplier_id`, `supplier_name`, `api_material`, `gmp_status`, `lead_time_std_days`, `risk_tier` | 8 |
| 产供段 | `erp_api_po_lots` | API 采购与到货批次 | `api_lot_id`, `supplier_id`, `po_date`, `planned_arrival`, `actual_arrival`, `delay_days`, `qc_pass_flag` | 60 |
| 产供段 | `mes_prod_batches` | 成品生产批号与 QA | `batch_no`, `product_id`, `api_lot_id`, `plant_id`, `mfg_date`, `exp_date`, `batch_qty`, `qa_status` (`RELEASED`/`QUARANTINE`/`FROZEN`/`REJECTED`) | 120 |
| 冷链段 | `tms_carriers` | 承运商主数据 | `carrier_id`, `carrier_name`, `gsp_grade` (`A`/`B`/`C`), `cold_chain_capable` | 4 |
| 冷链段 | `tms_shipments` | 干线与城配运单 | `shipment_id`, `batch_no`, `carrier_id`, `from_loc_id`, `to_loc_id`, `ship_date`, `promised_date`, `delivered_date`, `ordered_qty`, `delivered_qty`, `temp_excursion_flag`, `shipment_status` | 600 |
| 冷链段 | `iot_coldchain_logs` | 冷链温湿度告警事件 | `event_id`, `shipment_id`, `batch_no`, `sensor_id`, `max_temp_c`, `min_temp_c`, `duration_mins`, `severity` (`MINOR`/`CRITICAL`), `gsp_disposition` (`FROZEN`/`RELEASED_WITH_DEVIATION`/`SCRAPPED`) | 45 |
| 分销段 | `wms_batch_inventory` | 批号级库存快照 | `snapshot_date`, `location_id`, `batch_no`, `product_id`, `qty_on_hand`, `qty_locked`, `qty_available`, `safety_stock_qty`, `avg_daily_demand`, `lot_status` | 1,200 |
| 分销段 | `erp_sales_orders` | 出库与流向单据 | `order_id`, `order_date`, `product_id`, `batch_no`, `from_loc_id`, `customer_loc_id`, `order_type` (`DIRECT_HOSPITAL`/`DISTRIBUTOR_TRANSFER`/`RETURN`/`SAMPLE`), `qty`, `amt_with_tax`, `amt_net`, `status` (`COMPLETED`/`CANCELLED`/`IN_TRANSIT`) | 3,500 |

### B. 新零售全渠道对照库（3 张表）

| 表名 | 业务含义 | 核心字段与埋设陷阱 | 规划行数 |
| :--- | :--- | :--- | :---: |
| `retail_stores` | 门店与云仓节点 | `store_id`, `store_name`, `region`, `channel` (`OFFLINE`/`ONLINE`/`MINI_PROGRAM`), `city_tier` | 20 |
| `retail_skus` | 商品主数据 | `sku_id`, `sku_name`, `category`, `unit_price`, `cost_price`, `is_hero_sku` | 25 |
| `retail_orders` | 全渠道订单明细 | `order_id`, `order_date`, `store_id`, `sku_id`, `member_id`, `qty`, `gmv_gross`, `net_sales`, `order_status` (`PAID`/`REFUNDED`/`CANCELLED`/`TEST_ORDER`) (**陷阱**：含测试单、退款单与毛/净额差异) | 1,200 |

---

## 四、医药供应链本体模型拓扑

```mermaid
flowchart LR
    API["原料供应商 (APISupplier)"] -->|SUPPLIES| APILot["原料批次 (APILot)"]
    APILot -->|USED_IN_BATCH| Batch["生产批号 (ProductionBatch)"]
    Prod["药品主数据 (DrugProduct)"] -->|INSTANTIATED_AS| Batch
    Batch -->|TRANSPORTED_BY| Ship["冷链运单 (Shipment)"]
    Carrier["承运商 (Carrier)"] -->|EXECUTES| Ship
    Ship -->|TRIGGERED_ALERT| Alert["温控异常事件 (ColdChainEvent)"]
    Batch -->|STORED_AT| Inv["批号库存 (BatchInventory)"]
    Loc["仓库/商业/医院 (Location)"] -->|HOLDS| Inv
    Batch -->|FULFILLS_ORDER| Order["销售流向单 (SalesFlow)"]
    Loc -->|RECEIVES| Order
```

---

## 五、V1 黄金演示题库（6 道标杆题）

1. **【A/B 口径对比】** *“上季度华东区各重点药品的医院纯销额是多少？商业调拨占比高不高？”*
2. **【A/B 规则对比】** *“当前全国各区域仓有哪些近效期高风险库存？涉及多少货值？”*
3. **【全链路根因下钻 + Action 推演（压轴主戏）】** *“目前哪些核心冷链药品存在断货风险？帮我排查原因并给出应对方案。”*
4. **【冷链 GSP 合规】** *“近半年各冷链承运商的 OTIF 表现如何？哪些线路温控超限最严重？”*
5. **【概念缺失拒答】** *“上个月我们在学术推广会议上的广告 ROI 是多少？”*
6. **【跨行业热切换验证（新零售包）】** *“上月各区域门店剔除退款与测试单后的净销售额和会员复购率是多少？”*
