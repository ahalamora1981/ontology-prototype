# Ontology Prototype V1 产品与技术规格说明书（SPEC）

- **项目目录**：`ontology-prototype/`
- **文档版本**：v1.0
- **关联文档**：[01-dataset-and-ontology-design.md](./01-dataset-and-ontology-design.md)
- **核心定位**：面向医药供应链业务方/客户演示的**跨行业通用 Ontology + AI for BI 交互原型**，融合 **Embedding 语义检索 + System 1 决策模型（Jev 1.16）+ System 2 推理模型（DeepSeek V4.1 Flash）** 三模型协同架构。

---

## 1. 产品目标与版本边界

### 1.1 V1 核心目标（本次交付）
1. **跨行业通用底座**：三层解耦（元本体内核 / 行业本体包 YAML / DuckDB 物理映射），内置「医药供应链（三段全链路）」作为主演示包，内置「新零售全渠道」作为跨行业热切换对照包。
2. **A/B 对比 + 本体子图高亮**：同一业务问题并行运行「Bare Schema（裸表 DDL）」与「Ontology-Grounded（本体增强）」，直观呈现口径偏差与踩坑原因，并在浅色工作台图谱中实时高亮本次命中的实体、关系路径、认证指标与业务规则。
3. **沿本体图谱根因下钻 + Action 推演**：从智能问数发现的异常指标（如核心冷链单品断货预警）一键沿本体拓扑跨「销 → 运 → 产」溯源定位根因，并输出带定量财务/库存测算的可交互 Action 推演方案（如跨仓效期优化调拨、GSP 超温批次合规处置）。
4. **三模型协同与诚实拒答**：利用 `qwen3-embedding-8b` 做本体语义召回、`jev-1.16` 做亚秒级范围门控与意图/风险决策、`deepseek-v4.1-flash` 做 SQL 生成与业务综合研判；对本体未覆盖概念（如学术会议广告 ROI）实现确定性拒答与替代指标推荐。

### 1.2 V2 演进预留（不在 V1 实现，但架构预留扩展点）
- **对话中演化本体（Conversational Ontology Evolution）**：在问数纠偏中自动生成本体规则 Patch Diff，人工点击 Certify 后热更新 YAML 版本。
- **确定性语义查询计划编译器（Deterministic Semantic Plan → SQL Compiler）**：先生成结构化 Query IR 并由规则引擎确定性编译 SQL，消除 LLM 写 SQL 的概率波动。
- **标准 MCP Server 完整暴露**：将本体的概念查询、SQL 执行、Action 推演暴露为独立 MCP 工具供外部 Agent 调用（V1 先在后端抽象出 Service 层，V2 直接封装 MCP 协议层）。

---

## 2. 三模型协同架构（Embedding + System 1 + System 2）

### 2.1 已验证模型配置与接入规范（基于 `.env` 实测）

| 角色 | 环境变量 | 已验证模型 ID | 接入端点与协议 | 实测关键约束 |
| :--- | :--- | :--- | :--- | :--- |
| **语义检索层（Embedding）** | `OPENCODE_GO_EMBEDDING_MODEL` | `opencode-go/qwen3-embedding-8b` | `POST {OPENCODE_GO_BASE_URL}/embeddings`（OpenAI Embeddings 协议） | 支持 `dimensions=512` 紧凑向量（完整为 4096 维），无需 session header；用于本体对象离线预嵌入与提问实时召回 |
| **System 1 决策层（Decision）** | `OPENCODE_GO_DECISION_MODEL` | `opencode-go/jev-1.16` | `POST https://opencode.ai/inference/systemone/v1/systemone`（TypeSafe System One 协议，可由 Base URL 自动推导） | 实测延迟 **~240ms**；单次请求并行评估多个 `noul`/`choice`/`score` 问题，返回**已校准概率（0~1）与确定枚举**，零文本解析失败风险，无需 session header |
| **System 2 推理层（LLM）** | `OPENCODE_GO_LLM_MODEL` | `opencode-go/deepseek-v4.1-flash` | `POST {OPENCODE_GO_BASE_URL}/chat/completions`（OpenAI Chat 协议） | **必须携带** `x-opencode-session`（按会话生成稳定 ID）与自定义 `User-Agent`；为思考型模型，`max_tokens` 含 `reasoning_tokens`，生产调用须设为 `>= 2048` 防止输出截断 |

### 2.2 端到端数据流与模型分工

```mermaid
flowchart TD
    U["用户自然语言提问"] --> E["1. Embedding 检索层<br/>qwen3-embedding-8b (dim=512)"]
    E -->|"Top-K 候选实体/指标/规则/动作 + 相似度"| J["2. System 1 快速决策门控<br/>jev-1.16 (~240ms 并行判定)"]

    J -->|"is_in_ontology_scope < 0.35"| R["确定性诚实拒答<br/>返回缺失概念说明 + 本体可查替代指标"]
    J -->|"in_scope: bi_query / root_cause_action"| S2["3. System 2 推理与执行<br/>deepseek-v4.1-flash"]

    S2 --> B["B 组：Ontology-Grounded<br/>注入命中子图 + 认证指标 + 业务规则 → DuckDB SQL"]
    S2 --> A["A 组（A/B 模式开启时）：Bare Schema<br/>仅注入原始表 DDL → 裸写 DuckDB SQL"]

    B --> EXEC["DuckDB 查询执行与结果校验"]
    A --> EXEC

    EXEC --> UI1["工作台呈现：图表 + A/B 偏差对比 + 本体图谱高亮 + Jev 决策遥测"]
    EXEC -->|"检测到风险异常 / 用户点击下钻"| RC["4. 沿本体图谱多跳根因下钻"]
    RC --> J2["jev-1.16 风险紧迫度评分 & 推荐 Action 类型选择"]
    J2 --> ACT["Action 推演引擎（定量测算 + 参数滑块模拟）"]
```

### 2.3 Jev 1.16（Decision Model）在原型中的 4 个高价值落点

Jev 1.16 并非用来“写长文”，而是作为**亚秒级、可审计、输出校准概率的确定性控制面（Control Plane）**：

1. **Gate 1 — 本体覆盖范围判定（`noul`）**：
   - 判定用户问题所需的业务概念是否落在当前行业本体内。若概率 `< 0.35`（如问“学术会议广告 ROI”实测仅 `0.02`），直接走诚实拒答分支，彻底杜绝 LLM 强行凑表幻觉。
2. **Gate 2 — 意图与工作流路由（`choice`）**：
   - 在 `bi_metric_query`（指标问数）、`root_cause_action`（异常排查与行动推演）、`definition_lookup`（口径/血缘查询）、`out_of_scope_refusal`（超范围拒答）中并行做出高置信度路由。
3. **Gate 3 — 语义口径陷阱预警（`noul` + `choice`）**：
   - 判断当前提问是否踩中行业高频语义陷阱（如医药的“纯销 vs 调拨”、“可用库存 vs 冻结库存”、“生物制剂 vs 化药差异化近效期”、“OTIF 冷链温控合规”），前端据此点亮 **Trap Guard 警示徽章**并提示用户开启 A/B 对比。
4. **Gate 4 — 根因下钻风险定级与 Action 选择（`score` + `choice`）**：
   - 将多跳图谱查出的实时业务事实 JSON（覆盖天数、超温时长、冻结数量、跨仓近效期盈余）送入 Jev 1.16，并行输出 `risk_urgency`（0–3 分连续校准分值）及最优 `recommended_action_type`（如 `cross_warehouse_transfer` / `gsp_deviation_review` / `carrier_reallocation`），前端直接渲染为 Palantir 风格的置信度进度条与决策优先级标签。

### 2.4 Qwen3-Embedding-8B（Embedding Model）在原型中的 3 个落点

1. **本体语义索引与混合召回**：行业包加载时，将每个 Entity、Relation、Metric、Rule、Action 的名称、中文业务别名（synonyms）、定义与业务示例拼接为文档块，调用 `qwen3-embedding-8b`（`dimensions=512`）生成向量并持久化缓存至 `backend/.cache/embeddings_<domain_id>.json`（仅在 YAML 内容哈希变化时重算）。提问时采用 `0.75 * Cosine + 0.25 * Keyword/Alias Match` 混合排序，即使用户说口语（如“快过期的救命药”“渠道压货”），也能精准召回对应本体概念。
2. **相似概念推荐（拒答场景）**：当 Jev 1.16 判定概念超出本体范围时，利用 Embedding 向量检索返回距离最近的 2～3 个已认证指标作为“替代分析建议”。
3. **物理字段到行业本体的半自动映射预演（Ontology Studio 展示用）**：在本体映射视图中展示表字段描述与本体属性之间的语义匹配度得分，体现“跨行业快速冷启动”能力。

---

## 3. 项目目录结构与通用行业包规范

### 3.1 Monorepo 目录结构

```text
ontology-prototype/
├── .env                                # 用户本地 LLM/Decision/Embedding 配置（不入库）
├── .gitignore
├── README.md                           # 启动与演示手册
├── docs/
│   ├── 01-dataset-and-ontology-design.md
│   └── 02-v1-spec.md
├── domains/                            # 可插拔行业本体包目录（新增行业只需增一个子目录）
│   ├── pharma-supply-chain/
│   │   ├── ontology.yaml               # 医药供应链三段本体定义（实体/关系/指标/规则/动作/示例题）
│   │   └── generator.py                # 确定性仿真数据生成器（seed=2026，写入 DuckDB）
│   └── retail-omnichannel/
│       ├── ontology.yaml               # 新零售全渠道对照本体包
│       └── generator.py                # 新零售仿真数据生成器
├── backend/                            # Python FastAPI 后端
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py                     # FastAPI 入口与静态文件/CORS 配置
│   │   ├── config.py                   # 读取 .env（支持 OPENCODE_GO_* 自动映射）
│   │   ├── models/                     # Pydantic 请求/响应与本体元模型 Schema
│   │   ├── clients/
│   │   │   ├── llm_client.py           # DeepSeek V4.1 Flash（自动注入 x-opencode-session）
│   │   │   ├── decision_client.py      # Jev 1.16 System One 客户端
│   │   │   └── embedding_client.py     # Qwen3-Embedding-8B 客户端 + 本地磁盘向量缓存
│   │   ├── core/
│   │   │   ├── domain_registry.py      # 行业包热加载、校验、物理库挂载
│   │   │   ├── retriever.py            # 向量 + 别名混合本体子图召回器
│   │   │   ├── db_engine.py            # DuckDB 只读安全执行器（防写 SQL 注入 + 超时保护）
│   │   │   ├── bi_pipeline.py          # 主问数管线（Embedding → Jev → LLM → DuckDB → 图表规范）
│   │   │   ├── ab_evaluator.py         # A/B 并行对比引擎（Bare Schema vs Ontology + 偏差分析）
│   │   │   ├── root_cause_engine.py    # 沿本体图谱的多跳因果下钻引擎
│   │   │   └── action_simulator.py     # Action 参数化定量推演与模拟工单执行
│   │   └── api/
│   │       └── routes.py               # REST API 路由
│   ├── data/                           # 生成的 DuckDB 数据库文件（pharma.duckdb, retail.duckdb）
│   └── .cache/                         # Embedding 向量缓存
└── frontend/                           # React + TypeScript + Vite + Tailwind 前端工作台
    ├── package.json
    ├── index.html
    └── src/
        ├── App.tsx                     # Palantir 浅色工作台主框架
        ├── api/client.ts               # 后端 API 封装
        ├── components/
        │   ├── TopBar.tsx              # 顶部导航：行业包热切换、模式切换、模型健康指示灯
        │   ├── OntologyGraphPane.tsx   # React Flow 交互式本体图谱（支持子图高亮与节点详情）
        │   ├── ChatBIWorkbench.tsx     # 智能问数对话流、快捷黄金题、图表/表格渲染
        │   ├── ABComparePanel.tsx      # A/B 对比并排卡片（偏差高亮 + SQL Diff + 踩坑诊断）
        │   ├── DecisionTelemetryBar.tsx# Jev 1.16 System 1 概率/置信度/耗时遥测条
        │   ├── RootCauseDrawer.tsx     # 右侧抽屉：沿图谱因果溯源链路树
        │   └── ActionSimulatorCard.tsx # 可交互调参的 Action 推演卡（含滑块与财务测算）
        └── types/ontology.ts
```

### 3.2 标准化 `ontology.yaml` 元模型 Schema（核心片段）

所有行业包严格遵循同一套元模型结构，保证引擎零行业硬编码：

```yaml
domain:
  id: pharma-supply-chain
  name: 医药全链路供应链（产-运-销）
  version: "1.0.0"
  description: 覆盖 API 原料产供、GSP 冷链履约与商业分销效期管理的语义本体层
  db_file: pharma.duckdb

entities:
  - id: DrugProduct
    label: 药品主数据
    stage: master # master | production | coldchain | distribution
    physical_table: mdm_products
    primary_key: product_id
    synonyms: ["药品", "SKU", "品种", "生物制剂", "化药", "疫苗"]
    key_attributes:
      - { name: generic_name, label: 通用名, type: string }
      - { name: category, label: 药品分类, enum: [BIOLOGIC, CHEMICAL, VACCINE] }
      - { name: storage_temp, label: 温控要求, enum: [2-8C, AMBIENT] }
      - { name: unit_price_net, label: 不含税单价, type: number }

relations:
  - id: INSTANTIATED_AS
    from: DrugProduct
    to: ProductionBatch
    label: 生产为批号
    join_sql: "mdm_products.product_id = mes_prod_batches.product_id"
    cardinality: "1:N"

metrics:
  - id: hospital_pure_sales_net
    label: 医院纯销额（不含税）
    certified: true
    owner: 商业数据治理部
    synonyms: ["纯销", "医院销售额", "终端销售额", "净销售收入"]
    related_entities: [SalesFlow, DrugProduct, Location]
    formula_human: "仅统计流向医院且已完成的订单不含税金额，并扣减同维度退货金额；严格剔除商业调拨、样品与取消单。"
    sql_snippet: >
      SUM(CASE
        WHEN o.order_type = 'DIRECT_HOSPITAL' AND o.status = 'COMPLETED' THEN o.amt_net
        WHEN o.order_type = 'RETURN' AND o.status = 'COMPLETED' THEN -ABS(o.amt_net)
        ELSE 0 END)
    trap_warning: "原始订单表混杂商业调拨单、红字退货单、样品单及含税列，直接 SUM 会导致销售额虚高 40%+"

rules:
  - id: near_expiry_tiered_policy
    label: 差异化近效期预警规则
    certified: true
    related_entities: [DrugProduct, ProductionBatch, BatchInventory]
    condition_human: "生物制剂与疫苗距失效 <= 180 天预警；化学药距失效 <= 365 天预警；仅针对已放行未冻结的在库可用库存。"
    sql_condition: >
      b.qa_status = 'RELEASED' AND i.qty_available > 0 AND (
        (p.category IN ('BIOLOGIC', 'VACCINE') AND b.exp_date <= CURRENT_DATE + INTERVAL 180 DAY) OR
        (p.category = 'CHEMICAL' AND b.exp_date <= CURRENT_DATE + INTERVAL 365 DAY)
      )

root_cause_playbooks:
  - id: stockout_root_cause
    label: 断货风险全链路溯源
    trigger_entities: [BatchInventory, DrugProduct]
    traversal_paths:
      - name: 冷链物流与 GSP 合规路径
        hops: [BatchInventory, ProductionBatch, Shipment, ColdChainEvent, Carrier]
      - name: 上游产供与 QA 放行路径
        hops: [BatchInventory, ProductionBatch, APILot, APISupplier]
      - name: 跨仓盈余与近效期寻源路径
        hops: [DrugProduct, BatchInventory, Location]

actions:
  - id: cross_warehouse_transfer
    label: 跨仓效期优化调拨
    category: INVENTORY_REBALANCE
    description: 将盈余区域仓的近效期合规库存调拨至断货预警仓，兼顾断货缓解与减少效期报废
    parameters:
      - { name: transfer_qty, label: 建议调拨数量（支）, type: integer, min: 50, max: 500, default: 450 }
      - { name: carrier_id, label: 冷链承运商, type: select, options: ["CAR-01 国药冷链", "CAR-02 顺丰医药"] }
```

---

## 4. V1 核心功能与交互规范

### 4.1 视觉设计语言（Palantir Light Workbench）
- **整体基调**：冷静、克制、高密度的浅色企业级数据工作台（参考 Palantir Foundry / Blueprint UI Light）。
- **核心色板**：
  - 画布背景：`#F4F6F9`（极浅冷灰，凸显卡片层次）
  - 表面卡片：`#FFFFFF`，统一 `1px solid #DFE4EC` 细边框，`6px–8px` 克制圆角，极轻微阴影
  - 主文本：`#0F172A` / 次文本：`#475569` / 辅助标签：`#64748B`
  - 品牌主色（Palantir 钴蓝）：`#1D4ED8` / 悬浮 `#1E40AF` / 浅底 `#EFF6FF`
  - 语义状态色：
    - 已认证 / 健康 / 本体组胜出：翠绿 `#059669`（浅底 `#ECFDF5`）
    - 警告 / 近效期 / 口径陷阱：琥珀 `#D97706`（浅底 `#FFFBEB`）
    - 危急 / 断货 / GSP 冻结 / 裸 AI 严重偏差：绯红 `#DC2626`（浅底 `#FEF2F2`）
    - System 1 决策遥测 / 图谱高亮连线：靛蓝 `#4F46E5`
- **字体排版**：中文无衬线（`Inter`, `PingFang SC`, `Noto Sans SC`），所有数字指标强制开启 `tabular-nums` 等宽对齐；SQL、批号（`LOT-202609-05`）、概率值使用 `JetBrains Mono` / 等宽字体。

### 4.2 工作台三栏布局与视图模式

1. **顶部全局导航栏（48px 高度）**：
   - 左侧：产品标识 `OntoBI Studio` + **行业包热切换下拉框**（`医药全链路供应链 v1.0` ↔ `新零售全渠道 v1.0`）。
   - 中间：工作模式切换 Tab：
     - `智能问数 & A/B 对比`（默认演示主视图）
     - `本体治理画布（Ontology Studio）`（全屏浏览实体、指标、规则、物理表映射与语义检索测试）
   - 右侧：三模型状态指示灯（`Qwen3-Emb · Jev-1.16 · DeepSeek-V4.1` 实时可用状态）+ `A/B 对比模式` 全局开关。

2. **左侧可折叠面板（36% 宽度）：实时联动本体拓扑图（Ontology Graph Pane）**
   - 基于 **React Flow** 渲染分层拓扑图（医药包按 `产供 → 冷链 → 分销` 从左到右或分泳道排布，浅色网格背景）。
   - **静态状态**：点击任意实体节点，下方属性抽屉展示其关联物理表、主键、已认证指标、关联规则与真实样例行数。
   - **提问联动高亮**：每完成一次 AI 问数，本次被激活的实体节点自动高亮钴蓝光晕并显示脉冲微标，经过的关系边呈流动虚线，未涉及节点自动淡化至 35% 透明度；在画布浮层清晰列出本次命中的「认证指标徽章」与「业务规则徽章」。

3. **中央主工作区（64% 宽度，下钻时弹性收缩让位给右侧抽屉）：AI for BI 问数台**
   - **顶部快捷黄金题胶囊栏**：展示当前行业包的 5～6 道预置黄金演示题（带分类标：`A/B 口径`、`规则对比`、`根因+Action`、`冷链合规`、`诚实拒答`），点击即问，客户演示零打字翻车风险，同时完全支持自由输入任意自然语言问题。
   - **单轮回答卡片结构（信息层次清晰）**：
     1. **System 1 决策遥测条（`DecisionTelemetryBar`）**：展示 `Jev 1.16` 实测结果——本体覆盖概率（如 `99% In-Scope`）、路由意图、口径陷阱预警（`Trap Guard`）与毫秒级耗时，以及 `Qwen3-Embedding` 召回 Top 概念标签。
     2. **A/B 对比双栏视图（当 A/B 开关开启时）**：
        - **左栏（A 组 · Bare Schema 裸库直连）**：展示裸 AI 算出的数值、简要结论与生成的原始 SQL（标红指出漏过滤/错口径处）。
        - **右栏（B 组 · Ontology-Grounded 本体增强）**：展示认证口径数值、精准图表（柱状/折线/明细表，基于 Recharts）与可折叠 SQL。
        - **底部偏差诊断横幅**：自动计算 A/B 核心指标偏差幅度（如“A 组虚高 +43.8%”），用一句话向业务方点破原因（如“未剔除商业调拨单与红字退货，且误用含税列”）。
     3. **诚实拒答卡片（当 `is_in_ontology_scope < 0.35`）**：清晰提示本体未覆盖的概念（如“市场推广/广告费用”），展示 Jev 校准概率，并列出 Embedding 召回的 2～3 个可一键点击提问的替代指标。
     4. **「沿本体图谱根因下钻」触发按钮**：当查询结果包含风险指标（如断货预警、近效期高危、冷链超温）或 Jev 路由为 `root_cause_action` 时，高亮呈现行动按钮，一键打开右侧根因与 Action 推演抽屉。

4. **右侧滑出抽屉（420px–480px）：根因溯源 & Action 推演工作台**
   - **上半部：多跳因果溯源链路（Root-Cause Trace）**：
     - 展示按本体关系真实查出的跨段证据链（并同步在左侧本体图谱中把溯源路径切换为绯红/琥珀高亮！）：
       - 告警节点：`华东冷链仓 · MAB-001`（可用 180 支 / 覆盖 6 天 / 安全线 10 天）
       - 根因支路 ①（冷链段）：`LOT-202609-05` → 运单 `SHP-202612-088`（捷冷物流）→ 告警 `EVT-CC-041`（11.4°C 超温 3.5h）→ **GSP 冻结 600 支**
       - 根因支路 ②（产供段）：`LOT-202611-01`（800 支 QA 检疫待放行）→ 原料批次 `API-202611-03`（苏源生物原料）→ **交期延误 9 天**
       - 寻源支路 ③（全网库存）：`华北冷链仓` 可用 720 支，其中 `LOT-202604-02`（500 支）**距失效仅 4 个月（近效期）**
   - **下半部：Jev 风险评分 + 可交互 Action 推演卡（Action Simulator）**：
     - 展示 Jev 1.16 对该现场证据打出的 **Urgency Score（如 `2.86 / 3.0` 极高优先级）** 与首选动作置信度。
     - **方案 1：跨仓效期优化调拨**（可拖动滑块调整调拨数量 `100 ~ 500 支`，下拉切换承运商 `国药冷链` / `顺丰医药`）：
       - 实时重算 KPI 对比：`华东仓覆盖天数 6天 → 21天`、`华北仓挽回近效期损耗 ¥144.0 万`、`预计冷链运费 ¥1.8 万`、`在途时长 2 天`。
     - **方案 2：GSP 超温批次偏差评审 & 运力切换**：展示受影响批次锁定清单与替代承运商 OTIF 对比。
     - 点击 **「模拟下发执行指令（Simulate Dispatch）」**：生成带唯一编号的模拟工单回执（如 `ACT-20261224-001`），并记录到会话操作审计日志中（不破坏演示初始底库，支持一键重置）。

---

## 5. 后端 REST API 契约（FastAPI）

| 方法 | 路径 | 功能说明 |
| :--- | :--- | :--- |
| `GET` | `/api/health` | 返回服务状态及 3 个模型（Embedding / Jev / LLM）连通性与配置摘要 |
| `GET` | `/api/domains` | 列出所有已注册行业本体包（医药供应链、新零售全渠道） |
| `GET` | `/api/domains/{domain_id}/ontology` | 返回完整本体模型（Entities、Relations、Metrics、Rules、Actions、Demo 题库与表行数统计） |
| `POST` | `/api/domains/{domain_id}/ask` | 核心问数接口：入参 `{ question, ab_mode, session_id }`；执行 Embedding → Jev Gate → (A/B) LLM SQL → DuckDB → 返回图表数据、高亮子图 IDs、Jev 遥测、A/B 对比与诊断、下钻上下文 |
| `POST` | `/api/domains/{domain_id}/root-cause` | 沿本体图谱执行多跳因果下钻：入参 `{ entity_type, entity_id, context }`；返回因果证据树、高亮图谱路径、Jev 1.16 风险评分与推荐 Action 列表 |
| `POST` | `/api/domains/{domain_id}/actions/simulate` | Action 推演计算与模拟下发：入参 `{ action_id, params, commit_mock }`；返回实时测算指标与模拟工单回执 |
| `POST` | `/api/domains/{domain_id}/retrieve` | 本体语义检索调试接口（供 Ontology Studio 搜索本体术语与查看相似度） |

### SQL 安全与稳定性护栏
- DuckDB 连接在查询阶段强制以 **只读模式（`read_only=True`）** 执行，同时做正则/关键字拦截（禁止 `DROP/DELETE/UPDATE/INSERT/ALTER/COPY/ATTACH`）。
- 自动 SQL 修复重试：若 LLM 首轮生成的 DuckDB SQL 语法报错（如日期函数差异），后端自动将报错信息反馈给 DeepSeek V4.1 Flash 做 1 次静默修正（仅在 B 组启用或按配置记录修复日志），保障客户演示丝滑不中断。

---

## 6. 实施里程碑与验收标准

| 阶段 | 内容 | 验收标准 |
| :--- | :--- | :--- |
| **Phase 1：底座与仿真数仓** | 编写 `pharma-supply-chain` 与 `retail-omnichannel` 的 `ontology.yaml` 与确定性 `generator.py`，生成 `pharma.duckdb` 和 `retail.duckdb` | 脚本一键可重复生成；内置验证查询确认剧情 A（华东 6 天覆盖 + 冻结 600 支 + API 延误 9 天 + 华北 4 个月近效期 500 支）、剧情 B（A/B 销售额偏差 >40%）、剧情 C（OTIF 与差异化效期）全部精准命中 |
| **Phase 2：三模型客户端与核心引擎** | 实现 `llm_client`、`decision_client`、`embedding_client`（带向量缓存）、`bi_pipeline`、`ab_evaluator`、`root_cause_engine`、`action_simulator` | 6 道黄金演示题通过后端自动化端到端测试：拒答题由 Jev 精准拦截、A/B 题稳定展现口径差异、断货题完整输出 3 条跨段证据链与调拨测算 |
| **Phase 3：Palantir 浅色前端工作台** | 搭建 React + TypeScript + Tailwind + React Flow + Recharts 浅色工作台，串联全部 4 大模块与行业包热切换 | 浅色现代风格精致统一；提问后左侧图谱实时高亮；A/B 双栏清晰直观；右侧下钻抽屉与 Action 滑块推演流畅无报错 |
| **Phase 4：全链路联调与浏览器自测** | 启动前后端服务，用真实浏览器逐题演练 6 道黄金题与行业热切换，核查视觉细节与响应速度 | 6 道黄金题零报错，图表与中文排版无截断/重叠，客户演示流程顺滑 |

---

## 7. 关键技术风险与应对

1. **DeepSeek V4.1 Flash 思考 Token 占用 `max_tokens`**：已在实测中发现，统一设置 `max_tokens=3072` 并优先要求返回干净 JSON 块，避免截断。
2. **OpenCode Go 会话头要求**：`llm_client` 为每个前端会话自动生成并透传稳定 `x-opencode-session` 与 `User-Agent: ontology-prototype/1.0`。
3. **Embedding 首次冷启动耗时**：单个行业包约 30～40 个本体对象，支持批量单次 `input: [...]` 调用 `qwen3-embedding-8b` 并持久化到本地 `.cache/`，首次预热约 2～4 秒，后续重启毫秒级加载。
4. **Demo 现场网络抖动韧性**：所有模型调用设置合理超时与清晰前端加载进度态（分步展示：`1. 本体向量召回 → 2. Jev System 1 门控 → 3. SQL 生成与执行`），让等待过程本身成为展示技术架构的亮点。
