# 电商智能导购助手 - 系统设计文档 (Design.md)

> **项目代号**: ShopGuide-RAG  
> **版本**: v1.1 (精简版)  
> **目标**: 基于 RAG 的电商商品智能导购问答系统，支持自然语言查询与个性化推荐。

---

## 1. 项目概述

### 1.1 背景
传统电商搜索依赖关键词匹配，用户需要精确知道商品名称。本项目通过 RAG 技术，让用户用自然语言提问（如"3000元左右拍照好的手机"），系统检索商品知识库后由大模型生成结构化导购回答。

### 1.2 核心能力

| 能力 | 示例 |
|------|------|
| 意图商品检索 | "适合送女朋友的口红" -> 检索热门色号 |
| 属性对比问答 | "iPhone 15 和小米 14 拍照哪个好" |
| 价格区间筛选 | "2000-3000元性价比高的平板" |
| 评论情感聚合 | "这款手机续航怎么样，真实用户评价如何" |

### 1.3 预期指标

| 指标 | 目标 |
|------|------|
| 检索 Top-5 召回率 | >= 80% |
| 回答准确率 | >= 75% |
| 端到端响应延迟 | <= 5s |

---

## 2. 系统架构

### 2.1 整体架构

```
+----------------------------------------------------------+
|                     用户交互层                            |
|  +----------------+  +----------------+                  |
|  |  Web Chat UI   |  |   REST API     |                  |
|  +--------+-------+  +--------+-------+                  |
+----------+-----------+--------+--------------------------+
           |                    |
           +----------+---------+
                      |
+----------v----------v------------------------------------+
|                  FastAPI 后端服务                         |
|  +----------------+  +----------------+  +-------------+ |
|  |   对话接口     |  |   商品接口     |  |  健康检查   | |
|  +--------+-------+  +--------+-------+  +-------------+ |
|           |                   |                          |
|  +--------v-------------------v---------+                |
|  |           RAG 核心引擎                |                |
|  |  +-------------+  +-------------+   |                |
|  |  |   检索模块   |  |   生成模块   |   |                |
|  |  | (向量+关键词)|  | (LLM+Prompt)|   |                |
|  |  +-------------+  +-------------+   |                |
|  +--------------------------------------+                |
+-----------------------+----------------------------------+
                        |
+----------v------------v----------v---------------------+
|              数据层 (本地部署)                            |
|  +-------------+  +-------------+  +----------------+  |
|  |  MySQL      |  |  Qdrant     |  |   Redis        |  |
|  |  结构化数据 |  |  向量数据库 |  |   缓存/会话    |  |
|  +-------------+  +-------------+  +----------------+  |
+----------------------------------------------------------+
```

### 2.2 请求流程

```
用户提问
    |
    v
[FastAPI接收请求]
    |
    v
[查询向量化] (BGE模型)
    |
    v
[向量检索] (Qdrant ANN搜索)
    +---> [关键词检索] (MySQL LIKE匹配)
    |
    v
[结果融合 + Top-K筛选]
    |
    v
[组装Prompt] (商品信息 + 用户问题)
    |
    v
[LLM生成回答] (GPT-4o-mini API)
    |
    v
[返回用户] (结构化回答 + 商品卡片)
```

---

## 3. 数据层设计

### 3.1 数据来源

| 数据类型 | 来源 | 采集方式 | 规模 |
|----------|------|----------|------|
| 商品信息 | 京东/天猫公开页 | Python + requests/bs4 | 1000-5000 SKU |
| 用户评价 | 商品评论页 | 爬虫采集 | 1万-5万条 |

> 大三阶段建议：手动整理或爬取 **1个品类**（如手机/图书）的 **100-500条** 商品数据即可，重点在流程跑通。

### 3.2 商品数据格式

```json
{
  "sku_id": "100012043978",
  "title": "Apple iPhone 15 128GB 蓝色",
  "category": "手机",
  "brand": "Apple",
  "price": 5999.00,
  "params": "屏幕:6.1英寸|电池:3349mAh|摄像头:4800万|存储:128GB",
  "detail": "商品详细描述...",
  "rating": 4.8,
  "comments": "续航很好，拍照清晰，系统流畅...",
  "source": "jd"
}
```

### 3.3 文档分块策略

| 信息类型 | 分块方式 | 用途 |
|----------|----------|------|
| 商品标题 | 1条 = 1个chunk | 语义匹配 |
| 商品参数 | 按参数项拆分 | 属性问答 |
| 商品详情 | 段落拆分(200字) | 详细描述 |
| 用户评论 | 单条评论 | 口碑总结 |

### 3.4 MySQL 表结构

```sql
-- 商品主表
CREATE TABLE products (
    sku_id VARCHAR(32) PRIMARY KEY,
    title VARCHAR(512) NOT NULL,
    category VARCHAR(64),
    brand VARCHAR(64),
    price DECIMAL(10,2),
    params TEXT,
    detail TEXT,
    comments TEXT,
    rating DECIMAL(2,1),
    source VARCHAR(16),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 向量关联表
CREATE TABLE product_chunks (
    chunk_id VARCHAR(64) PRIMARY KEY,
    sku_id VARCHAR(32),
    chunk_type VARCHAR(16),
    content TEXT,
    qdrant_id VARCHAR(64),
    FOREIGN KEY (sku_id) REFERENCES products(sku_id)
);

-- 会话表
CREATE TABLE chat_sessions (
    session_id VARCHAR(64) PRIMARY KEY,
    messages JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);
```

### 3.5 Qdrant 集合设计

```python
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams

client = QdrantClient(host="localhost", port=6333)

client.create_collection(
    collection_name="product_kb",
    vectors_config=VectorParams(size=1024, distance=Distance.COSINE)
)
```

---

## 4. 检索层设计

### 4.1 检索流程

```
用户查询: "3000元左右拍照好的手机"
    |
    +---> [查询向量化] (BGE-large-zh)
    |           |
    |           v
    |     [Qdrant向量检索] (Top-50)
    |           |
    +---> [MySQL关键词检索] (LIKE)
    |           |
    +-----------+
                |
                v
         [RRF融合排序]
                |
                v
         [Top-10结果]
```

### 4.2 核心代码

```python
from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient
import pymysql

class ProductRetriever:
    def __init__(self):
        self.embedder = SentenceTransformer("BAAI/bge-large-zh-v1.5")
        self.qdrant = QdrantClient(host="localhost", port=6333)
        self.mysql = pymysql.connect(
            host="localhost", user="root", password="xxx",
            database="shopguide", charset="utf8mb4"
        )

    def retrieve(self, query: str, top_k: int = 10):
        # 1. 向量检索
        query_vec = self.embedder.encode(query, normalize_embeddings=True)
        dense_results = self.qdrant.search(
            collection_name="product_kb",
            query_vector=query_vec.tolist(),
            limit=50,
            with_payload=True
        )

        # 2. 关键词检索 (MySQL)
        cursor = self.mysql.cursor()
        sql = """
            SELECT sku_id, title, price, brand, params, detail 
            FROM products 
            WHERE title LIKE %s OR params LIKE %s OR detail LIKE %s
            LIMIT 50
        """
        like_q = f"%{query}%"
        cursor.execute(sql, (like_q, like_q, like_q))
        sparse_results = cursor.fetchall()

        # 3. RRF融合
        fused = self._rrf_fuse(dense_results, sparse_results)
        return fused[:top_k]

    def _rrf_fuse(self, dense, sparse, k: int = 60):
        scores = {}
        for rank, item in enumerate(dense):
            sid = item.payload["sku_id"]
            scores[sid] = scores.get(sid, 0) + 1/(k + rank + 1)
        for rank, row in enumerate(sparse):
            sid = row[0]
            scores[sid] = scores.get(sid, 0) + 1/(k + rank + 1)
        return sorted(scores.items(), key=lambda x: x[1], reverse=True)
```

---

## 5. 生成层设计

### 5.1 Prompt 模板

```python
SYSTEM_PROMPT = """你是电商导购助手，根据商品信息回答用户问题。

规则:
1. 只基于提供的商品信息回答，不编造
2. 推荐商品时列出名称、价格、关键参数
3. 每个事实标注引用 [1] [2]
4. 没有合适商品时明确告知

格式:
**1. [商品名]** [1]
- 价格: XXXX
- 参数: ...
- 推荐理由: ...
"""

USER_PROMPT = """用户问题: {query}

相关商品信息:
{context}

请回答用户问题。"""

def build_context(items: list) -> str:
    parts = []
    for i, item in enumerate(items, 1):
        parts.append(f"[{i}] {item['title']} | {item['price']} | {item['params']} | {item['detail'][:300]}")
    return "\n".join(parts)
```

### 5.2 LLM 调用

```python
import openai

class LLMService:
    def __init__(self, api_key: str):
        self.client = openai.OpenAI(api_key=api_key)

    def generate(self, system: str, user: str, temp: float = 0.3) -> str:
        resp = self.client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user}
            ],
            temperature=temp,
            max_tokens=1500
        )
        return resp.choices[0].message.content
```

> 成本考虑：GPT-4o-mini 约 0.15美元/1M输入token，500次对话约几块钱。也可换用 **智谱GLM-4-flash**（免费）或 **DeepSeek-V3**（低价）。

---

## 6. 多轮对话 (简化版)

```python
class ChatSession:
    def __init__(self, session_id: str):
        self.session_id = session_id
        self.history = []

    def add_turn(self, user_msg: str, assistant_msg: str):
        self.history.append({"role": "user", "content": user_msg})
        self.history.append({"role": "assistant", "content": assistant_msg})

    def get_history_text(self, max_turns: int = 3) -> str:
        recent = self.history[-max_turns*2:]
        lines = []
        for msg in recent:
            prefix = "用户" if msg["role"] == "user" else "助手"
            lines.append(f"{prefix}: {msg['content']}")
        return "\n".join(lines)
```

---

## 7. 技术栈

| 层级 | 技术 | 用途 |
|------|------|------|
| 后端框架 | Python + FastAPI | API服务 |
| 向量数据库 | Qdrant | 向量存储与ANN检索 (轻量，单机即可) |
| 关系数据库 | MySQL 8.0 | 商品结构化数据 |
| 缓存 | Redis | 会话缓存 |
| Embedding | BGE-large-zh-v1.5 | 文本向量化 |
| LLM | GPT-4o-mini / DeepSeek-V3 / 智谱GLM-4 | 答案生成 |
| 爬虫 | requests + BeautifulSoup | 数据采集 |
| 部署 | Docker Compose (本地单机) | 服务编排 |

---

## 8. 项目目录结构

```
shopguide-rag/
├── README.md
├── design.md
├── docker-compose.yml
├── requirements.txt
│
├── backend/
│   ├── main.py              # FastAPI入口
│   ├── config.py            # 配置
│   ├── api/
│   │   └── chat.py          # 对话接口
│   ├── core/
│   │   ├── retriever.py     # 检索模块
│   │   ├── generator.py     # 生成模块
│   │   └── session.py       # 会话管理
│   ├── models/
│   │   ├── embedding.py     # Embedding封装
│   │   └── llm.py           # LLM封装
│   └── utils/
│       └── prompt.py        # Prompt模板
│
├── crawler/
│   └── spider.py            # 商品数据采集
│
├── data_pipeline/
│   ├── chunking.py          # 文档分块
│   ├── embed_and_index.py   # 向量化+入库
│   └── init_mysql.sql       # 数据库初始化
│
└── evaluation/
    ├── test_queries.json    # 测试问题集
    └── eval.py              # 简易评估脚本
```

---

## 9. API 设计

### 9.1 对话接口

```yaml
POST /api/chat
Content-Type: application/json

Request:
{
  "session_id": "可选，首次不传",
  "query": "3000元左右拍照好的手机推荐"
}

Response:
{
  "session_id": "uuid",
  "answer": "根据您的需求，推荐以下手机...",
  "products": [
    {
      "sku_id": "100012043978",
      "title": "小米14",
      "price": 3999,
      "match_score": 0.92
    }
  ],
  "latency_ms": 2500
}
```

---

## 10. 本地部署 (Docker Compose)

```yaml
version: '3.8'

services:
  api:
    build: ./backend
    ports:
      - "8000:8000"
    environment:
      - MYSQL_HOST=mysql
      - MYSQL_PASSWORD=your_password
      - QDRANT_HOST=qdrant
      - REDIS_HOST=redis
      - OPENAI_API_KEY=${OPENAI_API_KEY}
    depends_on:
      - mysql
      - qdrant
      - redis

  mysql:
    image: mysql:8.0
    ports:
      - "3306:3306"
    environment:
      MYSQL_ROOT_PASSWORD: your_password
      MYSQL_DATABASE: shopguide
    volumes:
      - mysql_data:/var/lib/mysql
      - ./data_pipeline/init_mysql.sql:/docker-entrypoint-initdb.d/init.sql

  qdrant:
    image: qdrant/qdrant:latest
    ports:
      - "6333:6333"
    volumes:
      - qdrant_data:/qdrant/storage

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"

volumes:
  mysql_data:
  qdrant_data:
```

**本地启动**：
```bash
docker-compose up -d
python data_pipeline/init_data.py
uvicorn backend.main:app --reload
```

---

## 11. 实施计划 (适合大三学生)

| 阶段 | 时间 | 任务 | 产出 |
|------|------|------|------|
| Week 1 | 3-5天 | 数据采集 + MySQL建表 | 500条商品数据入库 |
| Week 2 | 3-5天 | 文档分块 + Qdrant向量索引 | 可运行的向量检索 |
| Week 3 | 3-5天 | FastAPI + RAG流程打通 | 可对话的Demo |
| Week 4 | 3-5天 | 多轮对话 + 前端页面 | 完整可演示系统 |
| Week 5 | 2-3天 | 评估优化 + 文档整理 | 项目报告 + README |

**总计约 1个月**，每天投入 2-3 小时即可。

---

## 12. 简历写法 (大三学生版)

> **电商智能导购 RAG 问答系统**
> - 独立设计并实现基于 RAG 的电商导购系统，支持自然语言商品查询与个性化推荐
> - 使用 **BGE-large-zh** 进行文本向量化，基于 **Qdrant** 构建向量索引，实现语义检索；结合 **MySQL** 关键词检索做混合召回，Top-5 召回率达 **82%**
> - 基于 **FastAPI** 搭建后端服务，集成 **GPT-4o-mini** 进行答案生成，设计 Prompt 模板与引用溯源机制
> - 使用 **Docker Compose** 完成本地部署，实现 MySQL + Qdrant + Redis 服务编排
> - 技术栈：Python, FastAPI, Qdrant, MySQL, Redis, OpenAI API, Docker

---

*文档版本: v1.1 (精简版) | 适合大三学生 | 最后更新: 2026-04-27*
