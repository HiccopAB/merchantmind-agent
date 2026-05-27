# MerchantMind Agent 操作说明

本文档面向项目使用者、面试演示者和评审老师，说明如何启动、如何操作、每个页面做什么。

## 1. 启动项目

### 启动后端

```powershell
cd D:\learn\develop\Agent\MerchantMind\merchantmind-agent\backend
python -m uvicorn main:app --host 127.0.0.1 --port 8010
```

检查：

```text
http://127.0.0.1:8010/health
```

后端启动时会加载数据并预热分析缓存。如果使用 Olist 数据集，首次启动可能需要几十秒。预热完成后，页面切换会明显变快。

### 启动前端

```powershell
cd D:\learn\develop\Agent\MerchantMind\merchantmind-agent\frontend
npm run dev -- --hostname 127.0.0.1 --port 3010
```

打开：

```text
http://127.0.0.1:3010/dashboard
```

## 2. 数据源

项目优先读取：

```text
backend/data/olist/
```

如果 Olist CSV 缺失，自动读取：

```text
backend/data/demo/
```

查看数据源状态：

```powershell
Invoke-RestMethod http://127.0.0.1:8010/api/dataset/status
```

手动切换：

```powershell
Invoke-RestMethod "http://127.0.0.1:8010/api/dataset/load?source=olist" -Method Post
Invoke-RestMethod "http://127.0.0.1:8010/api/dataset/load?source=demo" -Method Post
```

也可以在前端右上角点击“使用 Olist 数据”或“使用 Demo 数据”。

## 3. 页面说明

### Dashboard

地址：

```text
http://127.0.0.1:3010/dashboard
```

用途：

- 看全局经营健康度。
- 快速发现差评、配送延迟和高风险商品。
- 作为演示的第一页。

后端接口：

```text
GET /api/dashboard
```

### Business Search

地址：

```text
http://127.0.0.1:3010/search
```

用途：

- 用自然语言查询经营问题。
- 展示 intent、answer、evidence、suggested actions。

可试问题：

```text
找出销量高但评分低的商品
差评主要原因是什么
物流延迟严重的地区
适合下周推广的商品
本周经营摘要
```

后端接口：

```text
POST /api/search
```

### Voice Agent

地址：

```text
http://127.0.0.1:3010/voice
```

用途：

- 像语音助手一样问经营问题。
- 支持浏览器语音识别。
- 支持手动输入。
- 支持播放回答。

当前实现：

- 前端使用浏览器 Web Speech API。
- 后端使用 `/api/voice/query`。
- 回答基于当前数据集和 Agent evidence。
- 不做开放闲聊。

可试问题：

```text
现在店铺经营情况怎么样
找出高风险商品
差评主要原因是什么
下周适合推广什么商品
我现在最优先该做什么
```

后续接入真实语音 API 后，可以替换为：

```text
音频上传 -> 服务端语音识别 -> Voice Agent -> 语音合成
```

### Product Diagnosis

地址：

```text
http://127.0.0.1:3010/products
```

用途：

- 查看商品销售额、订单数、评分、差评率。
- 识别 High / Medium / Low 风险商品。
- 查看建议动作和 evidence。

后端接口：

```text
GET /api/products/diagnosis
```

### Review Center

地址：

```text
http://127.0.0.1:3010/reviews
```

用途：

- 分析 1-2 星差评。
- 识别配送延迟、商品不符、包装破损、质量问题、服务问题、价格问题等原因。
- 输出客服回复模板。

后端接口：

```text
GET /api/reviews/analysis
```

### Customer Segments

地址：

```text
http://127.0.0.1:3010/customers
```

用途：

- 查看简化 RFM 用户分层。
- 输出高价值用户、沉睡用户、新用户、价格敏感用户。
- 给出运营建议。

后端接口：

```text
GET /api/customers/segments
```

### Recommendations

地址：

```text
http://127.0.0.1:3010/recommendations
```

用途：

- 查看主动经营推荐。
- 推荐类型包括推广、优化、召回、捆绑销售、内容生产。

后端接口：

```text
GET /api/recommendations
```

### Image Insight

地址：

```text
http://127.0.0.1:3010/images
```

用途：

- 上传商品图片。
- 检测模糊、过暗、低对比度、重复图。
- 输出质量分和建议动作。

后端接口：

```text
POST /api/upload/images
GET /api/images/analysis
```

说明：Olist 不包含商品图片，所以图片模块使用上传图片或 Demo 图片。

### Action Center

地址：

```text
http://127.0.0.1:3010/actions
```

用途：

- 查看系统生成的经营任务。
- 接受任务。
- 忽略任务。
- 生成执行文案。

后端接口：

```text
GET /api/actions
POST /api/actions/{action_id}/accept
POST /api/actions/{action_id}/ignore
POST /api/actions/{action_id}/generate-copy
```

### Report

地址：

```text
http://127.0.0.1:3010/report
```

用途：

- 生成 Markdown 经营报告。
- 复制 Markdown。
- 导出 `.md` 文件。

后端接口：

```text
POST /api/report/generate
```

### Agent 设置

地址：

```text
http://127.0.0.1:3010/settings
```

用途：

- 配置 LLM Provider、Model、Base URL、API Key。
- 运行 LangGraph Agent 图。
- 查看节点轨迹。

后端接口：

```text
GET /api/settings/llm
POST /api/settings/llm
GET /api/agent/workflow/status
POST /api/agent/workflow/run
```

API Key 保存位置：

```text
backend/config/llm_settings.json
```

该文件已加入 `.gitignore`。

## 4. 常见问题

### 为什么页面显示 Mock Fallback？

说明前端请求后端失败。检查：

```powershell
Invoke-RestMethod http://127.0.0.1:8010/health
```

### 为什么首页很卡？

如果使用 Olist，后端启动会预热缓存。启动阶段可能慢，但完成后接口通常是毫秒级返回。

查看缓存：

```text
http://127.0.0.1:8010/api/cache/status
```

### 为什么 Olist 商品名像中文别名？

Olist 原始数据没有真实商品名，只有匿名 `product_id` 和类目。项目为了中文演示，生成了中文商品别名。

### 为什么 Olist 没有图片？

Olist 不包含商品图片。图片分析模块使用上传图片或 Demo 图片演示算法。

### 这个项目是不是聊天机器人？

不是。Business Search 和 Voice Agent 是经营查询入口，核心仍然是结构化经营分析、推荐和行动任务。
