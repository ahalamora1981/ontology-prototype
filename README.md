# OntoBI Studio — 企业级 Ontology + AI for BI 原型（V1）

一套面向**医药全链路供应链（产-运-销）**演示且具备**跨行业热切换通用底座**的 Ontology 智能问数与决策推演原型，采用 Palantir Light 浅色现代数据工作台风格，融合三模型协同架构：

- **Qwen3-Embedding-8B (`opencode-go/qwen3-embedding-8b`)**：本体实体/指标/规则离线向量预热（512 维磁盘缓存）与混合语义召回。
- **Jev 1.16 (`opencode-go/jev-1.16`)**：TypeSafe System One 亚秒级决策模型（~240ms），负责本体覆盖门控（诚实拒答）、工作流路由、口径陷阱预警与根因风险定级。
- **DeepSeek V4.1 Flash (`opencode-go/deepseek-v4.1-flash`)**：并行执行 **A 组（裸库 DDL 直连）** 与 **B 组（Ontology 本体认证增强）** DuckDB SQL 推理与偏差诊断。

---

## 目录结构

```text
ontology-prototype/
├── .env                                    # LLM / Decision / Embedding 模型配置
├── docs/
│   ├── 01-dataset-and-ontology-design.md   # 仿真数据集与三段剧情设计文档
│   └── 02-v1-spec.md                       # V1 产品与技术规格说明书
├── domains/                                # 可插拔行业本体包（新增行业仅需加目录）
│   ├── pharma-supply-chain/                # 主演示包：医药全链路供应链（10张表）
│   └── retail-omnichannel/                 # 通用验证包：新零售全渠道（3张表）
├── backend/                                # FastAPI + DuckDB + 三模型协同引擎
└── frontend/                               # React + TypeScript + Tailwind + React Flow + Recharts
```

---

## 快速启动

### 1. 生成 / 重置仿真 DuckDB 数仓（确定性 seed=2026）
```bash
backend/.venv/bin/python domains/pharma-supply-chain/generator.py
backend/.venv/bin/python domains/retail-omnichannel/generator.py
```

### 2. 启动后端服务（默认同时托管构建好的前端静态包）
```bash
cd backend
.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
```
访问 `http://localhost:8000` 即可进入 **OntoBI Studio** 工作台（如需前端热更新开发模式，可在 `frontend/` 下运行 `npm run dev`，通过 `http://localhost:5173` 访问）。

### 3. 运行 6 大黄金演示场景端到端自动化验证
```bash
backend/.venv/bin/python backend/tests/test_golden_scenarios.py
```

---

## 客户演示推荐脚本（5 分钟完整闭环）

1. **A/B 口径对比（破冰）**：点击第 1 题 *“上季度华东区各重点药品的医院纯销额是多少？商业调拨占比高不高？”*
   - 展示裸库 AI（A 组）把商业调拨、红字退货、取消单与含税额混算导致虚高，而本体组（B 组）严格执行两票制认证口径，并实时高亮左侧本体子图。
2. **差异化业务规则（进阶）**：点击第 2 题 *“当前全国各区域仓有哪些近效期高风险库存？涉及多少货值？”*
   - 展示生物制剂/疫苗（≤180 天）与化药（≤365 天）差异化规则如何精准识别 ¥456 万近效期库存。
3. **压轴主戏：全链路根因下钻 + Action 推演**：点击第 3 题 *“目前哪些核心冷链药品存在断货风险？帮我排查原因并给出应对方案。”*
   - 揭露 `MAB-001` 华东仓名义在库 780 支实则 600 支被 GSP 冻结、仅剩 6 天覆盖的陷阱；
   - 点击 **「沿本体图谱根因下钻 & Action 推演」**，左侧图谱瞬间切换绯红因果路径，右侧抽屉穿透展示「冷链超温冻结 + 上游 API 延误 9 天 + 华北近效期盈余 500 支」；
   - 拖动调拨数量滑块（如 450 支），实时查看华东覆盖从 6 天升至 21 天、净挽回效期损耗 ¥142.2 万，点击模拟下发生成工单回执。
4. **冷链 GSP 合规 OTIF**：点击第 4 题，展示捷冷物流表面准时率 96%、加入 GSP 温控零偏离后骤降至 76.85% 的合规洞察。
5. **System 1 诚实拒答**：点击第 5 题 *“上个月我们在学术推广会议上的广告 ROI 是多少？”*，展示 Jev 1.16 240ms 内拦截并推荐本体可查替代指标。
6. **跨行业通用性证明**：顶部下拉切换至 **「新零售全渠道」**，点击示例题，证明底座引擎与前端工作台零行业硬编码。
