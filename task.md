# 电商智能导购 RAG 系统 - 开发任务列表 (task.md)

> 基于 design.md (v1.1 精简版) 拆解  
> 适用对象：大三学生  
> 预估总工期：4-5 周（每天 2-3 小时）

---

## 任务总览

| 阶段 | 任务数 | 目标产出 |
|------|--------|----------|
| Phase 0: 环境准备 | 3 | 开发环境就绪 |
| Phase 1: 数据层 | 6 | MySQL 数据 + Qdrant 向量索引 |
| Phase 2: 核心模块 | 8 | 检索/生成/会话模块可独立运行 |
| Phase 3: API 层 | 3 | FastAPI 服务可对外提供接口 |
| Phase 4: 部署与前端 | 3 | Docker 一键启动 + 可演示界面 |
| Phase 5: 评估与文档 | 3 | 测试报告 + README + 简历素材 |

---

## Phase 0: 环境准备

### Task 0.1: 初始化项目目录结构

**目标**: 创建完整的项目目录骨架，建立 Git 仓库。

**输入**: 无  
**输出**: 空的项目目录结构

**步骤**:
1. 创建根目录 `shopguide-rag/`
2. 创建子目录：`backend/`, `backend/api/`, `backend/core/`, `backend/models/`, `backend/utils/`, `crawler/`, `data_pipeline/`, `evaluation/`, `frontend/`
3. 初始化 Git 仓库，添加 `.gitignore`（忽略 `__pycache__/`、`.env`、`data/` 等）
4. 创建空文件占位：`backend/main.py`, `backend/config.py`, `requirements.txt`, `docker-compose.yml`

**验收标准**:
- [ ] 目录结构与 design.md 一致
- [ ] `git status` 显示干净的工作区

---

### Task 0.2: 配置 Python 虚拟环境与依赖

**目标**: 安装所有项目依赖，确保版本兼容。

**输入**: 无  
**输出**: `requirements.txt` + 可运行的虚拟环境

**步骤**:
1. 创建虚拟环境：`python -m venv venv`
2. 安装核心依赖：
   ```
   fastapi==0.110.0
   uvicorn[standard]==0.29.0
   sentence-transformers==2.6.0
   qdrant-client==1.8.0
   pymysql==1.1.0
   redis==5.0.0
   openai==1.20.0
   beautifulsoup4==4.12.0
   requests==2.31.0
   python-dotenv==1.0.0
   pydantic==2.6.0
   ```
3. 测试导入：`python -c "import fastapi, qdrant_client, sentence_transformers"`
4. 将依赖写入 `requirements.txt`

**验收标准**:
- [ ] 所有包导入无报错
- [ ] `pip list` 显示上述包已安装

---

### Task 0.3: 配置环境变量与配置文件

**目标**: 统一管理数据库连接、API Key 等敏感配置。

**输入**: 无  
**输出**: `.env` + `backend/config.py`

**步骤**:
1. 创建 `.env` 文件（加入 `.gitignore`）：
   ```
   MYSQL_HOST=localhost
   MYSQL_PORT=3306
   MYSQL_USER=root
   MYSQL_PASSWORD=your_password
   MYSQL_DB=shopguide
   QDRANT_HOST=localhost
   QDRANT_PORT=6333
   REDIS_HOST=localhost
   REDIS_PORT=6379
   OPENAI_API_KEY=sk-xxx
   ```
2. 创建 `backend/config.py`，使用 `pydantic-settings` 或 `python-dotenv` 加载 `.env`
3. 提供配置类 `Settings`，包含上述所有字段
4. 测试：运行 `python backend/config.py`，打印配置值验证正确

**验收标准**:
- [ ] `config.py` 能正确读取 `.env` 中所有变量
- [ ] `.env` 不会被 Git 追踪

---

## Phase 1: 数据层

### Task 1.1: 编写 MySQL 建表脚本

**目标**: 创建商品表、分块表、会话表。

**输入**: design.md 中的表结构  
**输出**: `data_pipeline/init_mysql.sql`

**步骤**:
1. 编写 SQL 脚本，包含 `products`、`product_chunks`、`chat_sessions` 三张表
2. 确保字符集为 `utf8mb4`
3. 在本地 MySQL 中执行：`mysql -u root -p < data_pipeline/init_mysql.sql`
4. 验证：`SHOW TABLES;` 显示三张表

**验收标准**:
- [ ] 三张表成功创建
- [ ] `DESCRIBE products;` 显示所有字段正确

---

### Task 1.2: 采集商品数据（爬虫）

**目标**: 获取 100-500 条商品原始数据，保存为 JSON/CSV。

**输入**: 目标品类（如"手机"）  
**输出**: `data_pipeline/raw_products.json`

**步骤**:
1. 编写 `crawler/spider.py`，使用 `requests + BeautifulSoup`
2. 选择一个电商平台（建议京东，结构相对规范），爬取一个品类下的商品列表页
3. 提取字段：sku_id, title, category, brand, price, params, detail, rating, comments
4. 将结果保存为 JSON 数组
5. 控制频率，避免被封（加 `time.sleep(1)`，使用随机 User-Agent）

**验收标准**:
- [ ] JSON 文件中包含 >= 100 条商品记录
- [ ] 每条记录包含 design.md 中定义的所有字段
- [ ] 数据无乱码，编码为 UTF-8

> 如果爬虫搞不定，可以手动整理 50-100 条数据到 JSON 文件中，重点是把流程跑通。

---

### Task 1.3: 商品数据写入 MySQL

**目标**: 将原始商品数据导入 MySQL。

**输入**: `raw_products.json`  
**输出**: MySQL `products` 表中有数据

**步骤**:
1. 编写 `data_pipeline/load_to_mysql.py`
2. 读取 JSON 文件，使用 `pymysql` 批量插入 `products` 表
3. 处理异常：重复 sku_id 时更新而非插入（`INSERT ... ON DUPLICATE KEY UPDATE`）
4. 验证：`SELECT COUNT(*) FROM products;` >= 100

**验收标准**:
- [ ] MySQL 中商品数量与 JSON 文件一致
- [ ] 随机抽查 3 条记录，字段内容正确

---

### Task 1.4: 文档分块

**目标**: 将商品数据拆分为语义 Chunk，为向量化做准备。

**输入**: `products` 表数据  
**输出**: `data_pipeline/chunks.json`（分块后的数据）

**步骤**:
1. 编写 `data_pipeline/chunking.py`
2. 实现四种分块策略：
   - **title**: 商品标题 → 1 个 chunk
   - **param**: 商品参数 → 每个参数项 1 个 chunk（如"屏幕:6.1英寸"）
   - **detail**: 商品详情 → 按 200 字段落拆分
   - **comment**: 用户评价 → 单条评论 1 个 chunk
3. 每个 chunk 包含：chunk_id, sku_id, chunk_type, content
4. 保存为 JSON 文件

**验收标准**:
- [ ] 每个商品至少生成 3 个 chunk（title + param + detail）
- [ ] chunk 内容完整，无截断导致的语义丢失
- [ ] chunk 总数 >= 300

---

### Task 1.5: 文本向量化并写入 Qdrant

**目标**: 使用 BGE 模型将 chunk 编码为向量，存入 Qdrant。

**输入**: `chunks.json`  
**输出**: Qdrant `product_kb` 集合中有向量数据

**步骤**:
1. 编写 `data_pipeline/embed_and_index.py`
2. 加载 `BAAI/bge-large-zh-v1.5` 模型（首次会自动下载到本地缓存）
3. 对每个 chunk 的 `content` 进行编码（使用 `normalize_embeddings=True`）
4. 连接本地 Qdrant（`QdrantClient(host="localhost", port=6333)`）
5. 创建集合 `product_kb`，向量维度 1024，距离度量 COSINE
6. 批量插入点（points），payload 包含：sku_id, chunk_type, content, price, brand
7. 验证：Qdrant 集合中的点数与 chunk 总数一致

**验收标准**:
- [ ] Qdrant 集合 `product_kb` 存在且点数正确
- [ ] 随机抽查一个点，payload 中的 sku_id 与 content 匹配
- [ ] 向量维度为 1024

---



---

## Phase 2: 核心模块

### Task 2.1: Embedding 模型封装

**目标**: 封装 BGE 模型，提供统一的向量化接口。

**输入**: 无  
**输出**: `backend/models/embedding.py`

**步骤**:
1. 创建 `EmbeddingModel` 类
2. 初始化时加载 `BAAI/bge-large-zh-v1.5`
3. 提供方法 `encode(text: str) -> list[float]`，返回归一化后的向量
4. 提供方法 `encode_batch(texts: list[str]) -> list[list[float]]`，支持批量编码
5. 写一个简单的 `if __name__ == "__main__"` 测试：编码两个句子，计算余弦相似度

**验收标准**:
- [ ] "苹果手机" 和 "iPhone" 的相似度 > 0.7
- [ ] "苹果手机" 和 "洗发水" 的相似度 < 0.3
- [ ] 批量编码 10 条文本，耗时 < 5 秒

---

### Task 2.2: Qdrant 客户端封装

**目标**: 封装 Qdrant 的增删查操作。

**输入**: 无  
**输出**: `backend/models/vector_store.py`

**步骤**:
1. 创建 `VectorStore` 类
2. 初始化时连接 Qdrant，确认集合 `product_kb` 存在
3. 提供方法 `search(query_vector: list, top_k: int) -> list[dict]`
4. 返回结果包含：sku_id, chunk_type, content, score, payload 中的 price/brand
5. 测试：用 Task 2.1 的 encode 生成向量，调用 search，验证能返回结果

**验收标准**:
- [ ] 搜索 "拍照好的手机" 能返回相关商品的 chunk
- [ ] 返回结果包含 score 和 payload
- [ ] top_k 参数生效

---

### Task 2.3: MySQL 数据访问封装

**目标**: 封装商品数据的查询操作。

**输入**: 无  
**输出**: `backend/models/database.py`

**步骤**:
1. 创建 `ProductDB` 类
2. 初始化时通过 `pymysql` 连接 MySQL（使用 `config.py` 中的配置）
3. 提供方法：
   - `get_product(sku_id: str) -> dict`：查询单个商品详情
   - `search_by_keyword(query: str, limit: int) -> list[dict]`：用 LIKE 模糊搜索 title/params/detail
   - `get_products_by_skus(sku_ids: list) -> list[dict]`：批量查询商品
4. 测试：分别调用三个方法，验证返回数据格式正确

**验收标准**:
- [ ] `get_product("存在的sku")` 返回完整商品信息
- [ ] `search_by_keyword("小米")` 返回所有 title 含"小米"的商品
- [ ] `get_products_by_skus(["id1", "id2"])` 返回对应商品

---

### Task 2.4: 检索模块（Retriever）

**目标**: 实现向量检索 + 关键词检索 + RRF 融合的完整检索流程。

**输入**: Task 2.1, 2.2, 2.3 的输出  
**输出**: `backend/core/retriever.py`

**步骤**:
1. 创建 `ProductRetriever` 类，组合 EmbeddingModel、VectorStore、ProductDB
2. 实现 `retrieve(query: str, top_k: int = 10)` 方法：
   - Step 1: 用 EmbeddingModel 编码 query
   - Step 2: 用 VectorStore 做向量检索，取 Top-50
   - Step 3: 用 ProductDB 做关键词检索（LIKE），取 Top-50
   - Step 4: RRF 融合两种结果（k=60）
   - Step 5: 取 Top-K，用 `get_products_by_skus` 补齐完整商品信息
3. 返回格式：`list[dict]`，每个 dict 包含 sku_id, title, price, brand, params, detail, match_score
4. 测试：输入 "3000元左右拍照好的手机"，检查返回结果的相关性

**验收标准**:
- [ ] 返回结果数量 <= top_k
- [ ] 返回结果包含完整的商品字段
- [ ] 结果按 match_score 降序排列
- [ ] 手动检查 Top-3 结果与查询语义相关

---

### Task 2.5: LLM 服务封装

**目标**: 封装 OpenAI API 调用，支持切换模型。

**输入**: 无  
**输出**: `backend/models/llm.py`

**步骤**:
1. 创建 `LLMService` 类
2. 初始化时读取 `OPENAI_API_KEY`（从 `config.py`）
3. 提供方法 `generate(system: str, user: str, temperature: float = 0.3, max_tokens: int = 1500) -> str`
4. 支持通过环境变量切换模型（默认 `gpt-4o-mini`，可切到 `deepseek-chat` 等）
5. 添加异常处理：API 超时、额度不足等
6. 测试：发送一个简单的 system + user 对话，验证能返回文本

**验收标准**:
- [ ] 能成功调用 API 并返回字符串
- [ ] temperature 和 max_tokens 参数生效
- [ ] API Key 错误时抛出清晰异常

---

### Task 2.6: Prompt 模板与上下文组装

**目标**: 实现 SYSTEM_PROMPT 和上下文构建逻辑。

**输入**: 无  
**输出**: `backend/utils/prompt.py`

**步骤**:
1. 定义 `SYSTEM_PROMPT` 字符串（参考 design.md）
2. 实现 `build_user_prompt(query: str, products: list, history: str = "") -> str`：
   - 将商品列表格式化为带编号的文本块
   - 每个商品包含：[编号] 名称 | 价格 | 参数 | 描述摘要
   - 如果有历史对话，拼接在开头
3. 返回完整的 user prompt 字符串
4. 测试：传入 3 个商品，检查输出格式是否符合预期

**验收标准**:
- [ ] 输出包含 "用户问题:" 和 "相关商品信息:" 两个部分
- [ ] 每个商品有 [1] [2] [3] 编号
- [ ] 历史对话非空时，出现在商品信息之前

---

### Task 2.7: 生成模块（Generator）

**目标**: 将检索结果 + Prompt 送入 LLM，生成结构化回答。

**输入**: Task 2.4, 2.5, 2.6 的输出  
**输出**: `backend/core/generator.py`

**步骤**:
1. 创建 `AnswerGenerator` 类，组合 LLMService 和 Prompt 模板
2. 实现 `generate(query: str, products: list, history: str = "") -> dict`：
   - 调用 `build_user_prompt` 组装 prompt
   - 调用 LLMService.generate 获取回答
   - 返回 `{"answer": str, "citations": list, "model": str}`
3. citations 从回答中提取 `[数字]` 格式的引用标记
4. 测试：用 "推荐一款拍照好的手机" + 3 个商品，检查生成的回答是否结构化

**验收标准**:
- [ ] 返回的 answer 是字符串，非空
- [ ] answer 中包含商品名称和价格
- [ ] citations 列表非空（如果回答中有引用标记）

---

### Task 2.8: 会话管理模块

**目标**: 实现多轮对话的会话存储与历史上下文获取。

**输入**: 无  
**输出**: `backend/core/session.py`

**步骤**:
1. 创建 `ChatSession` 类：
   - `__init__(session_id: str)`：初始化空历史
   - `add_turn(user_msg, assistant_msg)`：追加一轮对话
   - `get_history_text(max_turns=3)`：返回最近 N 轮对话的文本格式
2. 创建 `SessionManager` 类：
   - 使用 Redis 存储会话（key: `session:{session_id}`，value: JSON）
   - `get_or_create(session_id: str) -> ChatSession`
   - `save(session: ChatSession)`：将历史写入 Redis
3. 如果 Redis 未启动，降级为内存字典存储（方便本地开发）
4. 测试：创建会话 -> 添加两轮 -> 获取历史 -> 验证文本格式

**验收标准**:
- [ ] 会话能正确保存和读取
- [ ] `get_history_text(2)` 只返回最近 2 轮（4 条消息）
- [ ] Redis 不可用时，内存存储正常工作

---

## Phase 3: API 层

### Task 3.1: FastAPI 项目骨架与配置

**目标**: 搭建 FastAPI 应用，集成配置和中间件。

**输入**: 无  
**输出**: `backend/main.py` + `backend/api/chat.py`

**步骤**:
1. 在 `main.py` 中创建 FastAPI 实例
2. 添加 CORS 中间件（允许前端跨域）
3. 添加健康检查路由 `GET /health` -> `{"status": "ok"}`
4. 在 `api/chat.py` 中创建路由路由器 `router = APIRouter(prefix="/api")`
5. 在 `main.py` 中挂载路由：`app.include_router(chat_router)`
6. 测试：`uvicorn backend.main:app --reload`，浏览器访问 `http://localhost:8000/docs` 能看到 Swagger UI

**验收标准**:
- [ ] `GET /health` 返回 200 和 JSON
- [ ] Swagger UI 正常显示
- [ ] 修改代码后热重载生效

---

### Task 3.2: 对话接口实现

**目标**: 实现 `/api/chat` 接口，串联检索 + 生成 + 会话管理。

**输入**: Task 2.4, 2.7, 2.8 的输出  
**输出**: 可对外提供服务的对话接口

**步骤**:
1. 定义请求模型 `ChatRequest`：
   ```python
   class ChatRequest(BaseModel):
       session_id: str | None = None
       query: str
   ```
2. 定义响应模型 `ChatResponse`：
   ```python
   class ChatResponse(BaseModel):
       session_id: str
       answer: str
       products: list[ProductItem]
       latency_ms: int
   ```
3. 实现 `POST /api/chat` 处理函数：
   - 如果 `session_id` 为空，生成新的 UUID
   - 从 SessionManager 获取会话历史
   - 调用 ProductRetriever.retrieve(query)
   - 调用 AnswerGenerator.generate(query, products, history)
   - 将本轮对话保存到会话
   - 计算耗时，组装响应
4. 测试：用 curl 或 Swagger UI 发送请求，验证返回结构正确

**验收标准**:
- [ ] 首次请求不传 session_id，返回新生成的 session_id
- [ ] 传入相同 session_id，能获取历史上下文
- [ ] 返回的 answer 非空，products 非空
- [ ] latency_ms 为整数，>= 0

---

### Task 3.3: 异常处理与日志

**目标**: 添加全局异常捕获和请求日志。

**输入**: 无  
**输出**: 健壮的 API 服务

**步骤**:
1. 在 `main.py` 中添加全局异常处理器：
   - 捕获 `HTTPException`，返回标准错误格式
   - 捕获其他异常，返回 500 并记录堆栈
2. 添加请求日志中间件：记录每个请求的方法、路径、耗时、状态码
3. 错误响应格式统一：
   ```json
   {"error": "错误描述", "detail": "可选的详细信息"}
   ```
4. 测试：故意传入空 query，验证返回 400 错误；停掉 Qdrant，验证返回 503 错误

**验收标准**:
- [ ] 空 query 返回 400，格式正确
- [ ] 服务依赖异常时返回 503，不暴露内部堆栈
- [ ] 每条请求都有日志输出

---

## Phase 4: 部署与前端
---

### Task 4.1: 编写前端聊天界面

**目标**: 提供一个可视化的聊天页面，用于演示。

**输入**: Task 3.2  
**输出**: `frontend/index.html`（或 Streamlit脚本）

**步骤**:
**方案 A（推荐，最简单）: Streamlit**
1. 安装 `streamlit`
2. 编写 `frontend/app.py`：
   - 页面标题：电商智能导购助手
   - 聊天输入框 + 发送按钮
   - 消息列表展示（用户右对齐，助手左对齐）
   - 调用 `requests.post("http://localhost:8000/api/chat", json={...})`
   - 维护 session_id（存在 st.session_state 中）
3. 运行：`streamlit run frontend/app.py`

---

### Task 4.2: 数据初始化脚本

**目标**: 新环境启动后，一键完成数据导入和向量索引构建。

**输入**: Task 1.2 - 1.5  
**输出**: `scripts/init_all.py`

**步骤**:
1. 编写 `scripts/init_all.py`，按顺序执行：
   - 检查 MySQL 连接，执行 `init_mysql.sql`
   - 检查 Qdrant 连接，创建集合
   - 如果 `products` 表为空，加载 `raw_products.json` 到 MySQL
   - 如果 Qdrant 集合为空，执行分块 + 向量化 + 入库
2. 添加命令行参数：`--force` 强制重新初始化
3. 在 `docker-compose.yml` 中，api 服务启动前自动执行（或用 `depends_on` + healthcheck）
4. 测试：删除所有容器和数据卷，重新 `docker-compose up -d`，验证系统能自动恢复到可用状态

**验收标准**:
- [ ] 全新环境 `docker-compose up -d` 后，等待 1-2 分钟，API 可正常对话
- [ ] `init_all.py` 幂等执行（重复执行不报错、不重复插入）

---

## Phase 5: 评估与文档

### Task 5.1: 编写评估脚本

**目标**: 量化评估检索和生成的效果。

**输入**: 无  
**输出**: `evaluation/eval.py` + `evaluation/test_queries.json`

**步骤**:
1. 编写 `test_queries.json`，包含 10-20 条测试查询，例如：
   ```json
   [
     {"query": "2000元左右的手机推荐", "expected_keywords": ["手机", "2000"]},
     {"query": "拍照好的手机", "expected_brands": ["Apple", "华为", "小米"]}
   ]
   ```
2. 编写 `eval.py`：
   - 对每个测试查询调用 `ProductRetriever.retrieve()`
   - 检查返回结果是否包含预期的关键词/品牌
   - 统计：平均返回数量、相关结果占比、平均耗时
   - 输出评估报告（打印到控制台或保存为 markdown）
3. 运行评估，记录基线指标

**验收标准**:
- [ ] 评估脚本能正常运行
- [ ] 输出包含：总查询数、平均召回数、平均耗时
- [ ] 结果保存到 `evaluation/report.md`

---

### Task 5.2: 编写 README 文档

**目标**: 让其他人（或未来的你）能快速理解和运行项目。

**输入**: 全部代码  
**输出**: `README.md`

**步骤**:
1. README 包含以下章节：
   - 项目简介（1-2 句话）
   - 技术栈列表
   - 系统架构图（引用 design.md 中的 ASCII 图或截图）
   - 快速开始（克隆 -> 配置 .env -> docker-compose up -> 访问）
   - 项目结构说明
   - API 文档（/api/chat 的请求/响应示例）
   - 评估结果截图或数据
   - 待优化项（诚实列出）
2. 确保所有命令都能复制粘贴直接运行

**验收标准**:
- [ ] 按照 README 的步骤，能在全新机器上 10 分钟内跑通
- [ ] 包含至少一个 API 调用示例（curl 或 Python）

---

### Task 5.3: 整理简历素材

**目标**: 从项目中提炼出简历上的亮点描述。

**输入**: 项目全部成果  
**输出**: 简历项目描述（可直接复制使用）

**步骤**:
1. 根据实际完成的指标，填写以下模板：
   > **电商智能导购 RAG 问答系统**
   > - 独立设计并实现基于 RAG 的电商导购系统，支持自然语言商品查询与个性化推荐
   > - 使用 **BGE-large-zh** 进行文本向量化，基于 **Qdrant** 构建向量索引，实现语义检索；结合 **MySQL** 关键词检索做混合召回，Top-5 召回率达 **[填写实际数字]%**
   > - 基于 **FastAPI** 搭建后端服务，集成 **[填写模型名]** 进行答案生成，设计 Prompt 模板与引用溯源机制
   > - 使用 **Docker Compose** 完成本地部署，实现 MySQL + Qdrant + Redis 服务编排
   > - 技术栈：Python, FastAPI, Qdrant, MySQL, Redis, OpenAI API, Docker
2. 将这段文字保存到 `RESUME.md`
3. 截图保存前端界面和 Swagger UI，用于面试展示

**验收标准**:
- [ ] 简历描述中的每个技术点都能在代码中找到对应实现
- [ ] 指标数字真实（基于 Task 5.1 的评估结果）
- [ ] 至少有一张系统截图

---

## 附录：每日开发节奏建议

| 时间段 | 建议任务 |
|--------|----------|
| 第 1-2 天 | Task 0.1 - 0.3（环境） |
| 第 3-4 天 | Task 1.1 - 1.3（MySQL + 数据） |
| 第 5-7 天 | Task 1.4 - 1.6（分块 + 向量 + Docker） |
| 第 8-10 天 | Task 2.1 - 2.4（Embedding + 检索） |
| 第 11-13 天 | Task 2.5 - 2.8（LLM + 生成 + 会话） |
| 第 14-16 天 | Task 3.1 - 3.3（FastAPI 接口） |
| 第 17-19 天 | Task 4.1 - 4.3（Docker + 前端 + 初始化） |
| 第 20-23 天 | Task 5.1 - 5.3（评估 + README + 简历） |

---

*任务列表版本: v1.0 | 基于 design.md v1.1 | 最后更新: 2026-04-27*
