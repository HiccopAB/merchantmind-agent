# MerchantMind Agent 架构说明：从自研 Agent 到 LangGraph 工作流

本文档说明 MerchantMind Agent 的底层实现、为什么要先做结构化 evidence，以及当前如何改造成 LangGraph 多 Agent 工作流。

## 1. 项目定位

MerchantMind Agent 是一个电商经营分析系统，不是普通聊天机器人。它的目标是把订单、商品、评价、客户、物流、图片等数据转成：

- 经营指标
- 商品风险诊断
- 差评归因
- 用户分层
- 推荐策略
- 图片质量问题
- 行动中心任务
- 经营报告
- 语音经营问答

核心约束是：LLM 不能凭空编数据，所有结论必须来自后端算出的结构化指标和 evidence。

## 2. 数据流

```mermaid
flowchart TB
    A["Demo / Olist CSV"] --> B["data_loader.py<br/>字段标准化"]
    B --> C["DataStore<br/>统一内部数据结构"]
    C --> D["metrics.py<br/>基础指标"]
    C --> E["Agent 模块<br/>pandas + rules"]
    E --> F["Analysis Cache<br/>缓存聚合结果"]
    F --> G["FastAPI 接口"]
    G --> H["Next.js 前端"]
```

`DataStore` 是后端统一数据合同。无论数据来自 Demo 还是 Olist，Agent 都只依赖统一字段：

```text
orders
order_items
products
customers
reviews
payments
inventory
ads
sellers
```

## 3. Agent 模块

当前后端 Agent 位于：

```text
backend/agents/
```

主要 Agent：

- `sales_analyst_agent.py`：商品销售额、订单数、评分、差评率、风险等级。
- `review_analyst_agent.py`：差评关键词归因、典型评论、客服回复模板。
- `customer_agent.py`：简化 RFM 用户分层。
- `logistics_agent.py`：配送延迟地区分析。
- `search_agent.py`：经营搜索 intent 识别与证据查询。
- `recommendation_agent.py`：经营推荐生成。
- `image_insight_agent.py`：图片质量分析。
- `decision_agent.py`：行动任务生成。
- `report_agent.py`：Markdown 经营报告。
- `voice_agent.py`：语音经营助手问答。
- `langgraph_workflow.py`：LangGraph 多 Agent 工作流。

每个 Agent 的输出都尽量包含：

```json
{
  "answer": "...",
  "evidence": [],
  "suggested_actions": []
}
```

## 4. LangGraph 工作流

当前已经接入 LangGraph。工作流节点如下：

```mermaid
flowchart LR
    A["Data Cleaner Agent"] --> B["Sales Analyst Agent"]
    B --> C["Review Analyst Agent"]
    C --> D["Customer Agent"]
    D --> E["Image Insight Agent"]
    E --> F["Recommendation Agent"]
    F --> G["Decision Agent"]
    G --> H["Report Agent"]
```

对应文件：

```text
backend/agents/langgraph_workflow.py
```

后端接口：

```text
GET /api/agent/workflow/status
POST /api/agent/workflow/run
```

前端页面：

```text
http://127.0.0.1:3010/settings
```

LangGraph 的作用不是替代 pandas，而是编排多个确定性 Agent：

1. Data Cleaner Agent 读取数据集状态。
2. Sales Analyst Agent 读取缓存中的销售和商品诊断结果。
3. Review Analyst Agent 读取差评归因结果。
4. Customer Agent 读取用户分层结果。
5. Image Insight Agent 读取图片分析结果。
6. Recommendation Agent 生成推荐。
7. Decision Agent 生成行动任务。
8. Report Agent 汇总结果，并可调用 LLM 做自然语言总结。

## 5. 为什么仍然保留 pandas 和规则

LangGraph 负责工作流编排，pandas 和规则负责事实计算。

这样设计有三个好处：

- 可解释：每个结论都有指标和 evidence。
- 可控：不会让 LLM 直接编造销售额、评分、订单数。
- 可演示：没有 API Key 时仍然可以完整运行。

## 6. LLM 设置

LLM 配置页面：

```text
http://127.0.0.1:3010/settings
```

支持：

- Mock
- OpenAI
- DeepSeek
- Gemini
- OpenAI Compatible

配置保存位置：

```text
backend/config/llm_settings.json
```

该文件已加入 `.gitignore`，不会提交到 GitHub。

当前调用约束：

- 没有 API Key 时走 Mock。
- 有 API Key 时，OpenAI / DeepSeek / OpenAI-compatible 走 `/chat/completions` 风格接口。
- LLM 只接收后端 evidence，不接收全量原始 CSV。

## 7. 语音助手设计

语音助手页面：

```text
http://127.0.0.1:3010/voice
```

后端接口：

```text
POST /api/voice/query
```

当前语音输入：

- 浏览器 Web Speech API。
- 不支持时可以手动输入。
- 支持浏览器语音播报回答。

Voice Agent 提示词核心要求：

- 你是经营分析助手，不是闲聊机器人。
- 只基于后端结构化 evidence 回答。
- 先给结论，再给证据，最后给下一步动作。
- 如果问题超出经营分析范围，引导回销售、商品、差评、用户、图片、推荐和行动任务。

后续可以接入真实语音 API：

```text
麦克风音频
 -> 后端语音识别 API
 -> Voice Agent
 -> 语音合成 API
 -> 前端播放
```

## 8. 缓存设计

Olist 数据量较大，如果每次切换页面都重新跑 pandas 会很慢。因此新增：

```text
backend/analysis_cache.py
```

后端启动时预热：

- Dashboard
- Products
- Reviews
- Customers
- Recommendations
- Images
- Actions

查看缓存：

```text
GET /api/cache/status
```

以下操作会清理相关缓存：

- 切换数据集
- 上传图片
- 接受 / 忽略任务
- 生成任务文案

## 9. 前端结构

核心页面：

```text
frontend/app/dashboard/page.tsx
frontend/app/search/page.tsx
frontend/app/voice/page.tsx
frontend/app/products/page.tsx
frontend/app/reviews/page.tsx
frontend/app/customers/page.tsx
frontend/app/recommendations/page.tsx
frontend/app/images/page.tsx
frontend/app/actions/page.tsx
frontend/app/report/page.tsx
frontend/app/settings/page.tsx
```

统一 API 封装：

```text
frontend/lib/api.ts
```

通用布局组件：

```text
frontend/components/Sidebar.tsx
frontend/components/Header.tsx
frontend/components/AppShell.tsx
```

## 10. 面试讲法

可以这样介绍：

> 这个项目不是 LLM-first 聊天机器人，而是数据驱动的 Agentic Analytics 系统。后端先用 pandas 计算可信指标，再通过 LangGraph 把 Sales、Review、Customer、Image、Recommendation、Decision、Report 等 Agent 串成工作流。LLM 和语音助手只负责基于 evidence 做表达和交互，不负责凭空生成经营数据。
