# MerchantMind Agent 演示流程

本文档用于面试、答辩、录屏或项目展示。

## 演示前准备

后端：

```bash
cd backend
python -m uvicorn main:app --host 127.0.0.1 --port 8010
```

前端：

```bash
cd frontend
npm run dev -- --hostname 127.0.0.1 --port 3010
```

打开：

```text
http://127.0.0.1:3010
```

## 推荐演示顺序

### 1. Dashboard 经营总览

页面：

```text
http://127.0.0.1:3010/dashboard
```

讲法：

> 这里展示全店经营指标，数据来自后端 `/api/dashboard`，不是前端静态 mock。后端会聚合订单、评价、物流等数据，返回销售额、订单数、评分、差评率、延迟率和高风险商品。

### 2. Intelligence Center 智能决策中心

页面：

```text
http://127.0.0.1:3010/intelligence
```

讲法：

> 这是项目的核心增强页。它把简历里的四个高级能力放到一个页面：经营知识图谱与 Agentic RAG、预测型 Agent、语音与自动化任务流、Decision Agent 策略排序。

重点展示：

- 跨表经营实体与证据链。
- 销量预测、差评风险、库存风险、ROI 评估。
- 从 Agent 结论到行动任务流。
- 推荐、优惠券和广告投放策略排序。

### 3. Business Search 经营搜索

页面：

```text
http://127.0.0.1:3010/search
```

输入：

```text
找出销量高但评分低的商品
```

讲法：

> Search Agent 会先识别 intent，再调用商品诊断、差评分析、推荐等结构化结果，最后基于 evidence 生成回答，不把全量 CSV 直接塞给模型。

### 4. Voice Agent 语音助手

页面：

```text
http://127.0.0.1:3010/voice
```

可测试问题：

```text
现在店铺经营情况怎么样？
找出高风险商品
差评主要原因是什么？
下周适合推广什么商品？
我现在最优先应该做什么？
```

讲法：

> 语音助手不是闲聊机器人。它先检索商品知识库和经营指标，再基于 evidence 回答。浏览器支持时可以直接语音输入，也可以手动输入文字。

### 5. Product Diagnosis 商品诊断

页面：

```text
http://127.0.0.1:3010/products
```

讲法：

> Sales Agent 会识别高销量低评分商品、风险等级和建议动作。每条结论都有订单数、评价数、差评率等证据。

### 6. Review Center 差评分析

页面：

```text
http://127.0.0.1:3010/reviews
```

讲法：

> Review Agent 只分析 1-2 星低分评价，通过关键词规则归因配送延迟、商品不符、包装破损、质量问题、服务问题和价格问题。

### 7. Recommendations 推荐中心

页面：

```text
http://127.0.0.1:3010/recommendations
```

讲法：

> Recommendation Agent 会主动生成商品推广、商品优化、用户召回、捆绑销售和内容生产建议。

### 8. Image Insight 图片分析

页面：

```text
http://127.0.0.1:3010/images
```

讲法：

> 图片模块使用 OpenCV 和 imagehash 检测清晰度、亮度、对比度和重复图。它的业务价值是减少低质主图、图文不符和重复素材带来的转化损失与差评风险。

### 9. Action Center 行动中心

页面：

```text
http://127.0.0.1:3010/actions
```

操作：

- Accept
- Ignore
- Generate Copy

讲法：

> Action Center 是闭环重点。前面的 Agent 不只分析，还会把问题转成可执行任务，并保留来源 Agent、原因和执行状态。

### 10. Report 经营报告

页面：

```text
http://127.0.0.1:3010/report
```

讲法：

> Report Agent 汇总经营指标、商品诊断、差评归因、用户分层、推荐策略、图片问题和行动计划，生成可交付的 Markdown 报告。

### 11. Settings 配置页

页面：

```text
http://127.0.0.1:3010/settings
```

讲法：

> 这里可以配置 LLM、RAG、BGE-Reranker、Milvus 和 LangGraph 工作流。API Key 存在本地配置文件，已加入 `.gitignore`，不会提交到 GitHub。

## 一句话总结

MerchantMind Agent 的价值不是聊天，而是把电商经营数据转成可追溯证据、可预测风险、可执行任务和可交付报告。
