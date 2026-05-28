# 语音助手 RAG 说明

## 目标

语音助手不再只根据 Dashboard 或少量静态指标回答，而是先对当前商品数据建立商品知识库，再基于检索证据回答经营问题。

当前流程：

```mermaid
flowchart LR
    A["Olist / Demo 商品数据"] --> B["商品文档构建"]
    B --> C["向量化"]
    C --> D["Milvus 向量库"]
    D --> E["Top-K 商品检索"]
    E --> F["BGE-Reranker 重排"]
    F --> G["Voice Agent 组织证据"]
    G --> H["LLM 总结 / Mock 总结"]
    H --> I["前端语音回答"]
```

## 已实现能力

- `POST /api/rag/products/rebuild`：重建商品知识库。
- `GET /api/rag/products/status`：查看当前商品知识库状态。
- `POST /api/rag/products/search`：按经营问题检索相关商品。
- `POST /api/voice/query`：语音助手问答，会自动附带 `rag_context` 商品检索结果。

## 向量数据库

项目支持使用 Milvus。默认情况下，如果你没有配置 Milvus URI，系统会使用本地 hash vector fallback，方便直接运行；如果配置了 Milvus，则写入 Milvus：

- Python 依赖：`pymilvus==2.5.4`
- 本地 Milvus Lite 文件：`backend/data/rag/merchantmind_milvus_<pid>.db`
- 默认 collection：`merchantmind_products`

如果本机没有安装 `pymilvus`，或者 Milvus 初始化失败，系统会自动回退到本地 hash vector 索引，保证项目仍可运行。

安装依赖：

```powershell
cd D:\learn\develop\Agent\MerchantMind\merchantmind-agent\backend
pip install -r requirements.txt
```

启用本地 Milvus Lite：

```powershell
$env:MERCHANTMIND_RAG_BACKEND="milvus"
```

启用独立 Milvus 服务：

```powershell
$env:MERCHANTMIND_MILVUS_URI="http://127.0.0.1:19530"
```

## BGE-Reranker

重排器优先读取这些环境变量：

```powershell
$env:MERCHANTMIND_RERANKER_BASE_URL="https://你的模型服务地址"
$env:MERCHANTMIND_RERANKER_API_KEY="你的 API Key"
$env:MERCHANTMIND_RERANKER_MODEL="bge-reranker-v2-m3"
```

如果没有单独配置 Reranker，后端会复用 `/settings` 页面保存的 OpenAI-compatible Base URL 和 API Key，并默认使用 `bge-reranker-v2-m3` 作为 reranker model。

注意：不要把 API Key 写进代码、README 或 GitHub。`backend/config/llm_settings.json` 已经被 `.gitignore` 忽略。

## 前端使用

打开：

```text
http://127.0.0.1:3010/voice
```

页面右侧会显示：

- 当前数据集
- 商品文档数
- 向量库后端
- 重排器状态

可以点击“重建商品知识库”，然后问：

```text
找出高销量但评分低的商品
下周适合推广什么商品？
我现在最优先应该做什么？
```

页面底部会展示商品 RAG 检索结果，包括商品名、类目、销售额、订单数、评分和检索分。
