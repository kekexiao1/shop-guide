# ShopGuide-RAG

## 项目状态

开发中。`design.md` 是架构规范，`task.md` 是实施路线图。

## 架构概览

电商 RAG 问答系统，技术栈：Python + FastAPI + Qdrant + MySQL + Redis + BGE-large-zh + minimax-2.7。

```
用户 → FastAPI → [向量检索(Qdrant) + 关键词检索(MySQL)] → RRF融合 → LLM生成 → 回答
```

核心模块（planned）：`backend/`（FastAPI 入口/API/检索/生成/会话/模型封装），`crawler/`，`data_pipeline/`（分块/向量化/建表），`evaluation/`。

## 关键命令

```bash
# 启动依赖服务
docker-compose up -d

# 数据流水线（按序执行）
python data_pipeline/chunking.py       # 文档分块
python data_pipeline/embed_and_index.py # 向量化+写入Qdrant

# 启动后端
uvicorn backend.main:app --reload

# 终端 2：启动前端
npx serve frontend

# 一键初始化（Phase 4 Task 4.3）
python scripts/init_all.py
```

## 约定

- Embedding 模型固定 `BAAI/bge-large-zh-v1.5`，维度 1024，COSINE 距离，`normalize_embeddings=True`
- Qdrant 集合名 `product_kb`，RRF 融合常数 k=60
- 向量检索 Top-50 + 关键词检索 Top-50 → RRF → Top-10
- LLM 默认 `minimax-2.7`，temperature=0.3，max_tokens=1500
- 会话默认保留最近 3 轮，Redis 不可用时降级为内存字典
- 开发命令顺序：数据流水线 → 后端启动


## 来源

- 架构设计：`design.md`
- 任务拆分：`task.md`（含详细验收标准）
