# ShopGuide-RAG — 电商智能导购问答系统

基于 RAG（检索增强生成）的电商导购助手。用户用自然语言描述需求（如"3000元左右拍照好的手机"），系统通过混合检索召回商品，再由大模型生成结构化导购回答。支持多轮对话、会话管理、意图识别（推荐/对比/属性/口碑）。

## 技术栈

| 层级 | 技术 | 用途 |
|------|------|------|
| 后端框架 | Python + FastAPI | API 服务 |
| 向量数据库 | Qdrant | 语义向量存储与 ANN 检索 |
| 关系数据库 | MySQL 8.0 | 商品结构化数据 + 会话持久化 |
| 缓存 | Redis | 会话缓存 |
| Embedding | BAAI/bge-large-zh-v1.5 | 文本向量化 (dim=1024, COSINE) |
| LLM | MiniMax-M2.7 | 答案生成 |
| 前端 | 纯 HTML + CSS + JS | 聊天界面（无框架依赖） |

## 系统架构

```
用户 → FastAPI → [向量检索(Qdrant) + 关键词检索(MySQL)] → RRF融合 → LLM生成 → 回答
```

详细流程：
```
用户提问
    |
    v
[FastAPI 接收请求]  ← 意图分类（推荐/对比/属性/口碑）
    |
    v
[查询向量化] (BGE-large-zh)
    |
    +---> [Qdrant 向量检索] (Top-50, COSINE)
    |
    +---> [MySQL 关键词检索] (分词匹配, Top-50)
    |
    v
[RRF 融合排序] (k=60) → Top-10
    |
    v
[选择 System Prompt] ← 根据意图选择对应模板
    |
    v
[组装 Prompt] (商品信息 + 用户问题 + 历史会话)
    |
    v
[LLM 流式生成回答] (MiniMax, temperature=0.3)
    |
    v
[返回] SSE 流 → 前端渲染 + 保存会话到 MySQL
```

## 快速开始

### 前置条件

- Python 3.10+
- Docker & Docker Compose
- MiniMax / OpenAI 兼容 API Key

### 1. 克隆项目

```bash
git clone https://github.com/your-username/shopguide-rag.git
cd shopguide-rag
```

### 2. 配置环境变量

```bash
cp .env.example .env
```

编辑 `.env`，填入 `LLM_API_KEY`。

### 3. 安装 Python 依赖

```bash
pip install -r requirements.txt
```

### 4. 一键初始化数据

```bash
python scripts/init_all.py
```

按序执行：建表 → 导入商品（300条合成数据）→ 分块 → BGE 向量化 → 写入 Qdrant。幂等可重复执行。

### 5. 启动服务

**终端 1 — 后端 API：**

```bash
uvicorn backend.main:app --reload
```

**终端 2 — 前端界面（任意静态服务器）：**

```bash
# Python 自带
python -m http.server 5500 -d frontend
# 或 npx
npx serve frontend
```

访问：
- API: http://localhost:8000
- Swagger UI: http://localhost:8000/docs
- 前端界面: http://localhost:5500（或 serve 提示的端口）

## 项目结构

```
shopguide-rag/
├── README.md
├── design.md                    # 架构设计文档
├── task.md                      # 任务分解
├── docker-compose.yml           # MySQL + Qdrant + Redis
├── requirements.txt
├── .env.example                 # 环境变量模板
│
├── backend/
│   ├── main.py                  # FastAPI 入口（CORS / 日志 / 异常处理）
│   ├── config.py                # 配置（pydantic-settings）
│   ├── api/
│   │   ├── chat.py              # POST /api/chat（对话）
│   │   └── sessions.py          # GET /api/sessions（会话列表）
│   ├── core/
│   │   ├── retriever.py         # 混合检索（向量+关键词+RRF）
│   │   ├── generator.py         # LLM 答案生成（支持流式）
│   │   └── session.py           # 会话管理（MySQL + Redis + 内存降级）
│   ├── models/
│   │   ├── embedding.py         # BGE 模型封装
│   │   ├── vector_store.py      # Qdrant 客户端封装
│   │   ├── database.py          # MySQL 数据访问
│   │   └── llm.py               # LLM API 封装
│   └── utils/
│       ├── prompt.py            # 4 套 System Prompt（推荐/对比/属性/口碑）
│       └── intent.py            # 意图分类器
│
├── data_pipeline/
│   ├── init_mysql.sql           # 建表脚本
│   ├── raw_products.json        # 原始商品数据（300条合成数据）
│   ├── load_to_mysql.py         # 商品数据导入 MySQL
│   ├── chunking.py              # 文档分块
│   ├── chunks.json              # 分块结果
│   └── embed_and_index.py       # 向量化 + 写入 Qdrant
│
├── frontend/
│   ├── index.html               # 聊天界面入口
│   ├── css/
│   │   └── style.css            # 样式
│   └── js/
│       ├── app.js               # 入口
│       ├── api.js               # 网络请求
│       ├── sessions.js          # 会话列表
│       └── chat.js              # 消息渲染与发送
│
├── scripts/
│   └── init_all.py              # 一键初始化脚本
│
├── evaluation/
│   ├── test_queries.json        # 测试查询集（15条）
│   ├── eval.py                  # 评估脚本
│   └── report.md                # 评估报告
│
└── crawler/
    └── spider.py                # 商品数据生成器（合成数据）
```

## API 文档

### 对话接口

```
POST /api/chat
```

**请求体：**
```json
{"session_id": null, "query": "3000元左右拍照好的手机推荐"}
```

**响应体：**
```json
{
  "session_id": "c516ca60-2613-43be-913b-a5ce8971aa33",
  "answer": "📸 **为您精选了 X 款符合要求的商品：**...",
  "products": [
    {"sku_id": "...", "title": "小米14 256GB 黑色", "price": 3999.0, "match_score": 0.9215}
  ],
  "latency_ms": 2500
}
```

### 流式对话接口

```
POST /api/chat/stream
```

SSE 事件流：
```
data: {"type": "session_id", "content": "uuid"}
data: {"type": "intent", "content": "compare"}
data: {"type": "products", "content": [...]}
data: {"type": "t", "content": "根据您的需求"}
...
data: {"type": "done"}
```

### 会话管理

```
GET  /api/sessions          # 会话列表
GET  /api/sessions/{id}     # 会话历史消息
DELETE /api/sessions/{id}   # 删除会话
```

### 健康检查

```
GET /health → {"status": "ok"}
```

**curl 示例：**
```bash
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"query": "3000元左右拍照好的手机推荐"}'
```

## 意图分类

系统自动识别用户意图，使用不同的回答模板：

| 意图 | 触发词 | 回答风格 |
|------|--------|---------|
| recommend | 推荐、预算、哪款 | 📸 推荐 3-5 款 + 对比表格 |
| compare | 对比、哪个好、vs | ⚖️ 两两对比 + 差异总结 |
| attribute | 续航、参数、屏幕多大 | 🔍 聚焦属性 + 白话解读 |
| review | 口碑、值得买、怎么样 | 🗣️ 优缺点总结 + 评分 |

## 评估结果

| 指标 | 数值 |
|------|------|
| 测试查询数 | 15 |
| 平均精确率 | 97.3% |
| 命中率 | 100% (15/15) |
| 平均检索延迟 | 0.13s |

## 可优化项

- **真实数据源** — 当前使用 300 条合成商品数据，可替换为真实爬取数据
- **LLM 首次调用慢** — MiniMax 首次加载模型约 3-5s，后续正常
- **测试覆盖** — 核心检索/生成逻辑缺少单元测试

## 许可

MIT
