<p align="center">
  <img src="docs/assets/merchantmind-icon.svg" width="96" alt="MerchantMind Agent logo" />
</p>

# MerchantMind Agent｜商家智能经营决策助手

MerchantMind Agent 是一个面向中小电商商家的 AI 经营分析系统。项目基于本地 Demo 数据和 Kaggle Olist 电商数据集，把订单、商品、评价、客户、广告、库存、物流和图片等数据转化为销售诊断、差评归因、用户分层、推荐策略、智能搜索、语音问答、自动化任务流和行动中心闭环。

它不是普通聊天机器人。系统先由后端计算结构化指标和 evidence，再由 LangGraph 多 Agent 工作流、Agentic RAG、预测型 Agent、Decision Agent 和可选 LLM 生成经营建议，避免模型凭空编造数据。

## 核心能力

- Dashboard：经营总览、收入、订单、评分、差评率、延迟率和高风险商品。
- Intelligence Center：经营知识图谱、预测型 Agent、自动化任务流、Decision Agent 策略排序。
- Business Search：自然语言经营搜索，返回 intent、answer、evidence 和 suggested actions。
- Voice Agent：语音/文字经营问答，结合商品 RAG 和当前经营证据回答问题。
- Product Diagnosis：识别高销量低评分商品、风险等级和优化动作。
- Review Center：分析 1-2 星差评原因、关键词、典型评论和客服回复模板。
- Customer Segments：基于简化 RFM 输出高价值、沉睡、新客和价格敏感用户。
- Recommendation Center：生成推广、优化、召回、捆绑销售和内容生产建议。
- Image Insight：使用 OpenCV、Pillow、imagehash 分析清晰度、亮度、对比度和重复图片。
- Action Center：把 Agent 结论转成可接受、忽略、生成文案的任务。
- Report：生成 Markdown 经营报告。
- Settings：配置 LLM、RAG、BGE-Reranker、Milvus 和 LangGraph 工作流。

## 技术栈

前端：

- Next.js
- TypeScript
- Tailwind CSS
- shadcn/ui 风格组件
- Recharts
- lucide-react
- Web Speech API

后端：

- FastAPI
- pandas
- Pydantic
- LangGraph
- LangChain Core
- 本地 CSV 数据源
- 内存分析缓存

AI / Agent：

- Agentic RAG
- 商品级经营知识库
- Voice Agent
- Predictive Agent
- Decision Agent
- 自动化任务流
- 可配置 OpenAI-compatible LLM 接口

算法：

- OpenCV Laplacian variance 清晰度检测
- Pillow 图片处理
- imagehash/phash 重复图片检测
- 规则化销量预测、差评预警、库存风险和 ROI 评估

## 架构

```mermaid
flowchart LR
    A["Demo / Olist CSV"] --> B["Data Loader"]
    B --> C["pandas 指标聚合"]
    C --> D["Analysis Cache"]
    D --> E["LangGraph Workflow"]
    E --> F["Sales Agent"]
    E --> G["Review Agent"]
    E --> H["Customer Agent"]
    E --> I["Image Agent"]
    F --> J["Recommendation Agent"]
    G --> J
    H --> J
    I --> J
    J --> K["Decision Agent"]
    K --> L["Action Center"]
    K --> M["Report Agent"]
    C --> N["Agentic RAG / Product Knowledge Base"]
    N --> O["Business Search / Voice Agent"]
    C --> P["Predictive Agent"]
    P --> K
```

## 简历描述

MerchantMind - 商家智能经营决策助手 / AI Agent 全栈开发  
LangGraph   Agentic RAG   Predictive Agent   Voice Agent   Decision Agent   Multimodal AI  
作品地址：github.com/HiccopAB/merchantmind-agent

面向中小电商商家的 AI 经营分析系统，实现销售诊断、差评归因、用户分层、推荐策略与行动中心闭环：

- 构建电商经营知识图谱与 Agentic RAG，打通商品、评价、广告、用户画像的跨表检索与证据链归因。
- 设计预测型 Agent，融合订单时序、评价情绪和库存特征，实现销量预测、差评预警、缺货风险与 ROI 评估。
- 实现语音经营助手与自动化任务流，支持语音查询、策略生成、行动拆解、任务派发与执行状态追踪。
- 构建 Decision Agent 决策层，基于转化率、利润、库存和用户反馈，优化推荐、优惠券和广告投放策略。

## 本地运行

### 1. 克隆项目

```bash
git clone https://github.com/HiccopAB/merchantmind-agent.git
cd merchantmind-agent
```

### 2. 启动后端

Windows PowerShell：

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
python -m uvicorn main:app --host 127.0.0.1 --port 8010
```

macOS / Linux：

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m uvicorn main:app --host 127.0.0.1 --port 8010
```

后端地址：

```text
http://127.0.0.1:8010
```

健康检查：

```bash
curl http://127.0.0.1:8010/health
```

### 3. 启动前端

新开一个终端：

```bash
cd frontend
npm install
npm run dev -- --hostname 127.0.0.1 --port 3010
```

前端地址：

```text
http://127.0.0.1:3010
```

## 数据集

项目自带小型 Demo 数据，可直接运行。真实大数据集使用 Kaggle Olist Brazilian E-Commerce Public Dataset。

Olist 原始数据不会提交到 GitHub。仓库已在 `.gitignore` 中忽略：

```text
backend/data/olist/*.csv
backend/data/olist/*.zip
```

### 方式一：Kaggle API 下载

先完成 Kaggle API 配置，然后在项目根目录执行：

```bash
pip install kaggle
kaggle datasets download -d olistbr/brazilian-ecommerce -p backend/data/olist --unzip
```

### 方式二：手动下载

从 Kaggle 下载 Brazilian E-Commerce Public Dataset by Olist，解压后把 CSV 放到：

```text
backend/data/olist/
```

需要包含：

```text
olist_orders_dataset.csv
olist_order_items_dataset.csv
olist_products_dataset.csv
olist_customers_dataset.csv
olist_order_reviews_dataset.csv
olist_order_payments_dataset.csv
olist_sellers_dataset.csv
product_category_name_translation.csv
```

系统启动时优先读取 `backend/data/olist/`，如果 Olist 文件缺失，会自动回退到 `backend/data/demo/`。

## LLM / RAG 配置

打开：

```text
http://127.0.0.1:3010/settings
```

可以配置：

- LLM Provider
- Model
- Base URL
- API Key
- RAG backend
- Milvus URI
- BGE-Reranker Base URL
- Reranker model
- Reranker API Key

配置文件保存在本地：

```text
backend/config/llm_settings.json
backend/config/rag_settings.json
```

这两个文件已加入 `.gitignore`，不要提交到 GitHub。

## API 列表

数据源：

- `GET /health`
- `GET /api/dataset/status`
- `POST /api/dataset/load?source=olist`
- `POST /api/dataset/load?source=demo`
- `GET /api/cache/status`

经营分析：

- `GET /api/dashboard`
- `GET /api/intelligence/center`
- `GET /api/products/diagnosis`
- `GET /api/reviews/analysis`
- `GET /api/customers/segments`
- `GET /api/recommendations`

搜索与语音：

- `POST /api/search`
- `POST /api/voice/query`
- `GET /api/rag/products/status`
- `POST /api/rag/products/rebuild`
- `POST /api/rag/products/search`

图片：

- `POST /api/upload/images`
- `GET /api/images/analysis`

行动中心：

- `GET /api/actions`
- `POST /api/actions/{action_id}/accept`
- `POST /api/actions/{action_id}/ignore`
- `POST /api/actions/{action_id}/generate-copy`

报告与设置：

- `POST /api/report/generate`
- `GET /api/settings/llm`
- `POST /api/settings/llm`
- `GET /api/settings/rag`
- `POST /api/settings/rag`
- `GET /api/agent/workflow/status`
- `POST /api/agent/workflow/run`

## 推荐演示流程

1. 打开 `http://127.0.0.1:3010/dashboard` 查看经营总览。
2. 打开 `Intelligence Center` 查看 Agentic RAG、预测型 Agent、自动化任务流和 Decision Agent。
3. 在 Business Search 搜索“找出高销量但评分低的商品”。
4. 在 Voice Agent 中用语音或文字问“今天最优先应该做什么？”。
5. 查看 Product Diagnosis、Review Center、Customer Segments。
6. 查看 Recommendations 和 Image Insight。
7. 在 Action Center 接受任务或生成文案。
8. 在 Report 页面生成经营报告。

## 项目截图

建议截图放在：

```text
docs/screenshots/
```

建议截图：

- `dashboard.png`
- `intelligence-center.png`
- `business-search.png`
- `voice-agent.png`
- `product-diagnosis.png`
- `review-center.png`
- `recommendation-center.png`
- `image-insight.png`
- `action-center.png`
- `report.png`
- `settings.png`

## 相关文档

- [演示流程](DEMO_FLOW.md)
- [操作说明](docs/USER_GUIDE.md)
- [Voice Agent RAG 说明](docs/VOICE_RAG.md)
- [GitHub 发布说明](docs/GITHUB_PUBLISH.md)
