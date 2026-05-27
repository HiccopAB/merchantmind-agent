# MerchantMind Agent｜商家智能经营决策助手

MerchantMind Agent 是一个面向中小电商商家的多 Agent 经营分析系统。项目不依赖淘宝、Shopify、Gmail、浏览器插件等第三方平台，第一版使用本地 Demo 数据和 Kaggle Olist 数据集完成销售诊断、差评分析、用户分层、推荐策略、图片质量分析、行动中心任务和经营报告。

它不是普通聊天机器人，而是一个 SaaS 风格的经营后台：后端先用 pandas 和规则计算结构化指标与 evidence，再通过 LangGraph 多 Agent 工作流和可选 LLM 总结生成经营建议。

## 当前能力

- Dashboard 经营总览：总销售额、订单数、客单价、评分、差评率、延迟配送率、高风险商品和待处理任务。
- Business Search 经营搜索：自然语言查询经营问题，返回 intent、answer、evidence 和 suggested actions。
- Voice Agent 语音助手：浏览器语音识别或文字输入，基于当前经营数据回答问题，并支持语音播报。
- Product Diagnosis 商品诊断：识别高销量低评分商品、商品风险等级和建议动作。
- Review Center 差评分析：分析 1-2 星差评，输出原因占比、关键词、典型评论和客服回复模板。
- Customer Segments 用户分层：基于简化 RFM 输出高价值用户、沉睡用户、新用户和价格敏感用户。
- Recommendation Center 推荐中心：生成商品推广、商品优化、用户召回、捆绑销售和内容生产建议。
- Image Insight 图片分析：使用 OpenCV、Pillow、imagehash 检测清晰度、亮度、对比度和重复图。
- Action Center 行动中心：将多个 Agent 的结论转成可接受、忽略、生成文案的执行任务。
- Report 经营报告：生成 Markdown 经营报告，支持复制和导出。
- Agent 设置：配置 OpenAI / DeepSeek / Gemini / OpenAI-compatible API Key，运行 LangGraph 工作流。

## 技术栈

前端：

- Next.js
- TypeScript
- Tailwind CSS
- shadcn/ui 风格组件
- Recharts
- lucide-react
- Web Speech API，用于浏览器端语音识别和语音播报

后端：

- FastAPI
- pandas
- Pydantic
- LangGraph
- LangChain Core
- 本地 CSV 数据源
- 内存分析缓存，用于 Olist 大数据集加速

图像算法：

- OpenCV Laplacian variance 清晰度检测
- Pillow 图片处理
- imagehash/phash 重复图片检测

LLM 接口：

- `backend/llm_client.py`
- `backend/llm_settings.py`
- 支持 Mock、OpenAI、DeepSeek、Gemini、OpenAI-compatible 配置
- 没有 API Key 时自动使用 Mock 文本，保证项目离线可跑

## 架构

```mermaid
flowchart LR
    A["Demo / Olist CSV"] --> B["Data Loader<br/>字段标准化"]
    B --> C["Analysis Cache<br/>pandas 聚合缓存"]
    C --> D["LangGraph StateGraph"]
    D --> E["Data Cleaner Agent"]
    E --> F["Sales Analyst Agent"]
    F --> G["Review Analyst Agent"]
    G --> H["Customer Agent"]
    H --> I["Image Insight Agent"]
    I --> J["Recommendation Agent"]
    J --> K["Decision Agent"]
    K --> L["Report Agent"]
    K --> M["Action Center"]
    L --> N["Report"]
```

核心原则：

- 指标先由后端确定性计算。
- LLM 只能基于结构化指标和 evidence 总结。
- 不把全量原始数据直接塞给 LLM。
- 大数据集只返回聚合结果和 Top-K 数据。

## 数据集

项目支持两类数据源：

1. 小型 Demo CSV：保留在 `backend/data/demo/`，用于开箱即跑和 fallback。
2. Kaggle Olist Brazilian E-Commerce Public Dataset：放入 `backend/data/olist/` 后优先使用。

Olist 原始数据来自巴西电商，商品没有真实商品名和图片。本项目做了中文化演示增强：

- 使用 `product_alias.csv` 或规则生成中文商品别名。
- 类目显示为中文。
- 金额展示为人民币口径，使用离线演示汇率换算。
- Olist 不包含商品图片，Image Insight 使用上传图片或 Demo 图片进行图像算法演示。

### Olist 文件要求

将以下文件放到 `backend/data/olist/`：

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

### Kaggle API 下载

```powershell
cd D:\learn\develop\Agent\MerchantMind\merchantmind-agent
pip install kaggle
kaggle datasets download -d olistbr/brazilian-ecommerce -p backend/data/olist --unzip
```

### 手动下载

从 Kaggle 下载 **Brazilian E-Commerce Public Dataset by Olist**，解压后把 CSV 文件放入：

```text
backend/data/olist/
```

注意：Olist 原始 CSV 不要提交到 GitHub。项目 `.gitignore` 已忽略：

```text
backend/data/olist/*.csv
```

## 本地运行

### 1. 后端

```powershell
cd D:\learn\develop\Agent\MerchantMind\merchantmind-agent\backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m uvicorn main:app --host 127.0.0.1 --port 8010
```

后端地址：

```text
http://127.0.0.1:8010
```

检查健康状态：

```powershell
Invoke-RestMethod http://127.0.0.1:8010/health
```

### 2. 前端

```powershell
cd D:\learn\develop\Agent\MerchantMind\merchantmind-agent\frontend
npm install
npm run dev -- --hostname 127.0.0.1 --port 3010
```

前端地址：

```text
http://127.0.0.1:3010
```

### 3. 常用页面

```text
http://127.0.0.1:3010/dashboard
http://127.0.0.1:3010/search
http://127.0.0.1:3010/voice
http://127.0.0.1:3010/products
http://127.0.0.1:3010/reviews
http://127.0.0.1:3010/customers
http://127.0.0.1:3010/recommendations
http://127.0.0.1:3010/images
http://127.0.0.1:3010/actions
http://127.0.0.1:3010/report
http://127.0.0.1:3010/settings
```

## LLM 与 API Key 设置

打开：

```text
http://127.0.0.1:3010/settings
```

可以配置：

- Provider
- Model
- Base URL
- API Key
- Temperature

后端保存位置：

```text
backend/config/llm_settings.json
```

该文件已加入 `.gitignore`，不会提交到 GitHub。前端不会完整回显 API Key，只显示脱敏后的 key。

如果不配置 API Key，系统使用 Mock 模式，所有页面仍可运行。

## API 列表

数据源：

- `GET /health`
- `GET /api/dataset/status`
- `POST /api/dataset/load?source=olist`
- `POST /api/dataset/load?source=demo`
- `GET /api/cache/status`

经营分析：

- `GET /api/dashboard`
- `GET /api/products/diagnosis`
- `GET /api/reviews/analysis`
- `GET /api/customers/segments`
- `GET /api/recommendations`

搜索、语音和工作流：

- `POST /api/search`
- `POST /api/voice/query`
- `GET /api/agent/workflow/status`
- `POST /api/agent/workflow/run`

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

## 项目截图

截图建议放在：

```text
docs/screenshots/
```

建议截图：

- `dashboard.png`
- `business-search.png`
- `voice-agent.png`
- `product-diagnosis.png`
- `review-center.png`
- `recommendation-center.png`
- `image-insight.png`
- `action-center.png`
- `report.png`
- `settings.png`

## 简历描述

中文：

- 设计并实现 MerchantMind Agent 多 Agent 电商经营分析系统，支持本地 Demo 数据与 Kaggle Olist 数据集，完成销售诊断、差评归因、RFM 用户分层、推荐策略、图像质量分析、语音经营助手和行动中心闭环。
- 使用 FastAPI、pandas、LangGraph 构建后端分析与 Agent 编排能力，将 Sales、Review、Customer、Image、Recommendation、Decision、Report 等 Agent 串联为可追溯的经营决策流程。
- 使用 Next.js、TypeScript、Tailwind CSS 搭建 SaaS 风格经营后台，实现 Dashboard、Business Search、Voice Agent、Image Insight、Action Center、Markdown Report 和 LLM 设置页。

English:

- Built MerchantMind Agent, a multi-agent ecommerce operations assistant supporting demo CSV data and the Kaggle Olist dataset for sales diagnosis, review analysis, RFM segmentation, recommendations, image insights, voice-based business queries, and action workflows.
- Implemented a FastAPI + pandas + LangGraph backend that orchestrates Sales, Review, Customer, Image, Recommendation, Decision, and Report agents with evidence-grounded outputs.
- Developed a SaaS-style Next.js + TypeScript dashboard with Tailwind CSS, Recharts, voice interaction, image upload analysis, actionable task management, Markdown report export, and configurable LLM settings.

## 后续优化方向

- 接入真实电商平台数据，例如 Shopify、淘宝、Amazon 店铺数据或广告平台数据。
- 将 Action Center 状态持久化到 SQLite。
- 接入稳定的服务端语音识别和语音合成 API。
- 增加广告 ROI 预测、预算分配建议和异常投放检测。
- 引入更复杂的推荐算法，例如协同过滤、序列推荐、利润约束推荐。
- 使用多模态模型增强商品图理解，支持 OCR、主体识别、图文一致性分析。
- 增加权限、团队协作、任务负责人和截止时间。

## 相关文档

- [演示流程](DEMO_FLOW.md)
- [操作说明](docs/USER_GUIDE.md)
- [Agent 与 LangGraph 架构说明](docs/AGENT_DESIGN_WITHOUT_LANGCHAIN.md)
- [GitHub 发布说明](docs/GITHUB_PUBLISH.md)
