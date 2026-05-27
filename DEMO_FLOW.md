# MerchantMind Agent 演示流程

本文档用于面试、答辩、项目展示或录屏演示。

## 演示前准备

启动后端：

```powershell
cd D:\learn\develop\Agent\MerchantMind\merchantmind-agent\backend
python -m uvicorn main:app --host 127.0.0.1 --port 8010
```

启动前端：

```powershell
cd D:\learn\develop\Agent\MerchantMind\merchantmind-agent\frontend
npm run dev -- --hostname 127.0.0.1 --port 3010
```

打开：

```text
http://127.0.0.1:3010
```

后端启动时会预热 Olist / Demo 数据分析缓存。启动阶段可能稍慢，但缓存完成后切换页面会很快。

## 1. 数据源说明

先打开 Dashboard，看右上角当前数据集：

- `Olist 中文化数据`：使用 Kaggle Olist CSV。
- `Demo CSV`：使用内置小型演示数据。
- 如果 Olist 缺失，系统自动 fallback 到 Demo。

演示话术：

> 这个项目第一版不接真实店铺平台，不需要登录授权。它优先使用本地 Olist 数据集，如果没有 Olist，就自动使用内置 Demo CSV，保证项目可以离线运行。

## 2. Dashboard 经营总览

页面：

```text
http://127.0.0.1:3010/dashboard
```

展示内容：

- 总销售额
- 总订单数
- 平均客单价
- 平均评分
- 差评率
- 延迟配送率
- 高风险商品
- 待处理行动
- 销售趋势
- 高风险类目销售额
- AI 经营摘要

演示重点：

> Dashboard 不是静态 mock 页面，数据来自后端 `/api/dashboard`。后端先聚合订单、评价、物流字段，再返回结构化指标。

## 3. Business Search 经营搜索

页面：

```text
http://127.0.0.1:3010/search
```

输入：

```text
找出销量高但评分低的商品
```

展示重点：

- Search Agent 识别 intent。
- 返回 Agent Answer。
- 返回 Evidence 表格。
- 返回 Suggested Actions。
- 不把全量原始 CSV 直接交给 LLM。

演示话术：

> 这里不是普通聊天，它是经营搜索。系统先判断问题意图，再调用商品诊断、差评分析等结构化结果，最后只基于 evidence 总结答案。

## 4. Voice Agent 语音助手

页面：

```text
http://127.0.0.1:3010/voice
```

可测试问题：

```text
现在店铺经营情况怎么样
找出高风险商品
差评主要原因是什么
下周适合推广什么商品
我现在最优先该做什么
```

演示重点：

- 浏览器支持时可以点击“语音输入”。
- 不支持语音识别时可以手动输入文字。
- 回答来自当前经营数据和 Agent evidence。
- 支持播放回答。
- 页面展示语音助手系统提示词。

演示话术：

> 语音助手像豆包一样可以对话，但它的知识库不是开放闲聊，而是当前店铺经营数据、指标和 Agent evidence。后续可以替换为真实语音识别 API。

## 5. Product Diagnosis 商品诊断

页面：

```text
http://127.0.0.1:3010/products
```

展示重点：

- 商品 / 类目
- 销售额
- 订单数
- 平均评分
- 差评率
- 风险等级
- 建议动作
- 证据

演示话术：

> Sales Analyst Agent 会识别高销量低评分商品，也会找出适合继续推广的高评分商品。每条结论都有订单数、评价数、差评数等 evidence。

## 6. Review Center 差评分析

页面：

```text
http://127.0.0.1:3010/reviews
```

展示重点：

- 差评原因占比
- 差评关键词
- 典型评论
- Agent 归因
- 客服回复模板

演示话术：

> Review Agent 只分析 1-2 星低分评价，通过关键词规则识别配送延迟、商品不符、包装破损、质量问题、服务问题和价格问题。

## 7. Customers 用户分层

页面：

```text
http://127.0.0.1:3010/customers
```

展示重点：

- 高价值用户
- 沉睡用户
- 新用户
- 价格敏感用户
- 每类用户的运营建议

演示话术：

> Customer Agent 使用简化 RFM，把订单时间、购买频次和订单金额转成用户分层，不返回全量用户明细，只返回分层统计。

## 8. Recommendations 推荐中心

页面：

```text
http://127.0.0.1:3010/recommendations
```

展示重点：

- 商品推广推荐
- 商品优化推荐
- 用户召回推荐
- 捆绑销售推荐
- 内容生产推荐

演示话术：

> Recommendation Agent 把销售、评价、用户和类目共现结果组合起来，主动生成经营建议，而不是等待用户问问题。

## 9. Image Insight 图片分析

页面：

```text
http://127.0.0.1:3010/images
```

操作：

1. 点击上传商品图片。
2. 选择本地图片。
3. 查看质量分、问题标签和算法证据。

演示重点：

- OpenCV 清晰度检测
- 灰度亮度检测
- 对比度检测
- imagehash 重复图片检测
- 图片缩略图展示

说明：

> Olist 本身没有商品图片，所以图片模块使用上传图片或 Demo 图片演示算法。

## 10. Action Center 行动中心

页面：

```text
http://127.0.0.1:3010/actions
```

操作：

- Accept
- Ignore
- Generate Copy

演示话术：

> Action Center 是项目闭环的重点。前面的 Agent 不只是分析，还会把问题转成可执行任务，并保留来源 Agent 和原因。

## 11. Report 经营报告

页面：

```text
http://127.0.0.1:3010/report
```

操作：

1. 点击生成报告。
2. 查看 Markdown 预览。
3. 复制 Markdown。
4. 导出 `.md`。

演示话术：

> Report Agent 汇总 Dashboard、商品诊断、差评归因、用户分层、推荐策略、图片问题和行动计划，生成可以交付的经营报告。

## 12. Agent 设置与 LangGraph

页面：

```text
http://127.0.0.1:3010/settings
```

展示重点：

- 设置 LLM Provider、Model、Base URL、API Key。
- API Key 存在后端本地配置文件，不完整回显。
- 运行 LangGraph Agent 图。
- 查看节点轨迹。

演示话术：

> 当前项目使用 LangGraph 把 Data Cleaner、Sales、Review、Customer、Image、Recommendation、Decision、Report 串成工作流。即使没有 API Key，也可以使用 Mock 模式完整运行。

## 推荐演示顺序

1. Dashboard：先看全局经营指标。
2. Business Search：展示自然语言经营搜索。
3. Voice Agent：展示语音经营助手。
4. Products：解释高风险商品是怎么计算的。
5. Reviews：展示差评归因 evidence。
6. Recommendations：展示主动推荐。
7. Image Insight：展示图像算法。
8. Action Center：展示分析到执行闭环。
9. Report：展示可交付经营报告。
10. Settings：展示 LangGraph 与 LLM 配置能力。

## 一句话总结

MerchantMind Agent 的价值不是聊天，而是把电商经营数据转成可信指标、可解释 evidence、可执行任务和可交付报告。
