# 新闻资讯系统 · 后端

基于 **FastAPI + 异步 SQLAlchemy + MySQL + Redis** 构建的新闻资讯后端服务，提供用户、新闻、收藏、浏览历史与 AI 问答能力。

> 🚧 正在演进为「能检索自己数据库」的 Agent（RAG + 工具调用 + 长期记忆），详见 [Agent 规划](#-agent-规划进行中)

---

## 功能特性

### ✅ 已实现

| 模块 | 能力 |
|---|---|
| **用户** | 注册、登录、令牌鉴权（7 天有效期）、信息查询与修改、改密码 |
| **新闻** | 分类列表、分页列表、详情、浏览量统计、相关推荐 |
| **收藏** | 检查状态、添加、取消、分页列表、清空 |
| **浏览历史** | 添加记录、分页列表、删除单条、清空 |
| **Redis 缓存** | 分类/列表/详情热点缓存 + 故障降级 |
| **AI 问答** | SSE 流式返回、服务端代理大模型（Key 不出后端）、对话记录入库 |

### 🚧 规划中

- Agent 工具调用（Function Calling + ReAct 双模式）
- RAG 语义检索（新闻库向量化 + 相似度召回 + 引用标注）
- 长期记忆（用户偏好抽取与召回）

---

## 技术栈

| 层 | 选型 |
|---|---|
| Web 框架 | FastAPI 0.165 |
| ORM | SQLAlchemy 2.x（异步） |
| 数据库驱动 | aiomysql / PyMySQL |
| 数据库 | MySQL 8.0 |
| 缓存 | Redis 8（redis-py asyncio） |
| 密码加密 | passlib + bcrypt |
| 大模型 | OpenAI 兼容接口（阿里云百炼 / DeepSeek / 本地 Ollama 均可） |

---

## 架构

```
                    ┌──────────────────────────────┐
   Vue3 前端 ──────▶│  FastAPI                     │
                    │                              │
                    │  routers/  ← 路由与参数校验   │
                    │      │                       │
                    │  crud/     ← 数据库操作封装   │
                    │      │                       │
                    │  models/   ← ORM 模型         │
                    └──────┬───────────────┬───────┘
                           │               │
                    ┌──────▼─────┐   ┌─────▼──────┐
                    │  MySQL 8   │   │  Redis 8   │
                    │  业务数据   │   │  热点缓存   │
                    └────────────┘   └────────────┘
                           │
                    ┌──────▼────────────────┐
                    │ 大模型（OpenAI 兼容）  │
                    └───────────────────────┘
```

**分层约定**：`routers`（协议与校验）→ `crud`（数据访问）→ `models`（表结构），
`schemas` 负责出参/入参模型，`utils` 放鉴权、缓存、响应、异常等横切能力。

---

## 目录结构

```
toutiao_backend/
├── config/
│   ├── db_config.py        # 数据库引擎与会话
│   ├── cache_conf.py       # Redis 客户端与 TTL
│   └── ai_config.py        # 大模型配置（全部读环境变量）
├── models/                 # SQLAlchemy ORM 模型
├── crud/                   # 数据访问层
├── routers/                # 路由层
├── schemas/                # Pydantic 模型
├── utils/
│   ├── auth.py             # 令牌鉴权（必需 / 可选两种）
│   ├── security.py         # 密码哈希
│   ├── cache.py            # 缓存读写与降级
│   ├── response.py         # 统一响应格式
│   └── exception*.py       # 全局异常处理
├── docs/
│   ├── database.sql        # 建表 + 种子数据
│   ├── API接口规范文档.md
│   └── 项目后端设计说明文档.md
├── main.py                 # 应用入口
└── requirements.txt
```

---

## 快速开始

### 1. 环境要求

- Python 3.10+
- MySQL 8.0
- Redis 6+（可选，不装也能跑，缓存会自动降级）

### 2. 安装依赖

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 3. 初始化数据库

```bash
mysql -u root -p < docs/database.sql
```

### 4. 配置环境变量

复制 `.env.example` 为 `.env`，或直接导出环境变量：

```bash
export DATABASE_URL="mysql+aiomysql://root:123456@localhost:3306/news_app?charset=utf8mb4"
export REDIS_URL="redis://localhost:6379/0"
export AI_API_KEY="sk-xxxxxx"                    # 不配也能启动，只是 AI 问答返回 503
export AI_BASE_URL="https://dashscope.aliyuncs.com/compatible-mode/v1"
export AI_MODEL="qwen-plus"
```

| 变量 | 必填 | 默认值 | 说明 |
|---|---|---|---|
| `DATABASE_URL` | 否 | 本地 news_app | 数据库连接串 |
| `DB_ECHO` | 否 | `false` | 是否打印 SQL |
| `REDIS_URL` | 否 | `redis://localhost:6379/0` | Redis 连接串 |
| `AI_API_KEY` | 否 | 空 | 缺失时 `/api/ai/chat` 返回 503 |
| `AI_BASE_URL` | 否 | 阿里云百炼 | 任何 OpenAI 兼容地址 |
| `AI_MODEL` | 否 | `qwen-plus` | 模型名 |
| `CORS_ORIGINS` | 否 | `*` | 允许的前端来源，逗号分隔 |

### 5. 启动

```bash
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

- 接口文档（Swagger）：http://localhost:8000/docs
- 健康检查：http://localhost:8000/

---

## 接口一览

统一响应格式：

```json
{ "code": 200, "message": "success", "data": {} }
```

| 方法 | 路径 | 鉴权 | 说明 |
|---|---|---|---|
| POST | `/api/user/register` | - | 注册 |
| POST | `/api/user/login` | - | 登录，返回 token |
| GET | `/api/user/info` | ✅ | 获取用户信息 |
| PUT | `/api/user/update` | ✅ | 更新资料 |
| PUT | `/api/user/password` | ✅ | 修改密码 |
| GET | `/api/news/categories` | - | 分类列表（缓存 2h）|
| GET | `/api/news/list` | - | 新闻分页列表（缓存 30min）|
| GET | `/api/news/detail` | - | 新闻详情（缓存 60s）|
| GET | `/api/favorite/check` | ✅ | 收藏状态 |
| POST | `/api/favorite/add` | ✅ | 添加收藏 |
| DELETE | `/api/favorite/remove` | ✅ | 取消收藏 |
| GET | `/api/favorite/list` | ✅ | 收藏列表 |
| DELETE | `/api/favorite/clear` | ✅ | 清空收藏 |
| POST | `/api/history/add` | ✅ | 添加浏览记录 |
| GET | `/api/history/list` | ✅ | 浏览历史 |
| DELETE | `/api/history/delete/{id}` | ✅ | 删除单条 |
| DELETE | `/api/history/clear` | ✅ | 清空历史 |
| POST | `/api/ai/chat` | 可选 | AI 问答（SSE 流式）|
| GET | `/api/ai/history` | ✅ | AI 问答记录 |
| DELETE | `/api/ai/history` | ✅ | 清空问答记录 |

鉴权方式：请求头 `Authorization: <token>`（兼容 `Bearer <token>`）。

---

## Redis 缓存设计

采用 **Cache-Aside（旁路缓存）**：

```
读请求 → 查 Redis → 命中则直接返回
                 → 未命中查 MySQL → 回写 Redis（带 TTL）
```

| 数据 | Key | TTL |
|---|---|---|
| 分类 | `news:categories:{skip}:{limit}` | 2 小时 |
| 列表 | `news:list:{categoryId}:{page}:{pageSize}` | 30 分钟 |
| 详情 | `news:detail:{id}` | 60 秒 |

实现要点：

1. **序列化**：先用 `jsonable_encoder` 处理 ORM 对象和 `datetime`，再 `json.dumps`，
   否则 ORM 对象会被序列化成 `__repr__` 字符串。
2. **故障降级**：所有缓存操作 `try/except` 吞异常，Redis 不可用时自动回退查库，
   接口可用性不受影响。
3. **超时保护**：`socket_timeout=3`，避免 Redis 卡死拖垮请求。
4. **批量删除**用 `scan_iter` 而非 `KEYS`（`KEYS` 会阻塞整个 Redis）。

**实测效果**（403 条新闻数据）：

```
1 次冷请求（未命中）      → 3 条 SQL
100 次热请求（命中缓存）   → ~0 条 SQL
热请求响应 1.1–1.4 ms，冷请求 3.4–24 ms
Redis 停机后接口仍返回 200（降级查库，9 ms）
```

> 详情接口 TTL 只有 60 秒，因为该接口会做 `views + 1`，缓存太久浏览量会不更新。

---

## 🤖 Agent 规划（进行中）

目标：把当前"纯转发"的 `/api/ai/chat` 升级为**能检索新闻库、能记住用户**的 Agent。

### 分层记忆

| 层 | 内容 | 存储 |
|---|---|---|
| 上下文窗口 | 最近 3 轮对话 + 本轮检索片段 | 请求时临时拼装 |
| 长期记忆 | 用户偏好、关注主题 | 新表 `user_memory` |
| 对话档案 | 历史问答原文 | 已有 `ai_chat` 表 |

**RAG 检索公共知识**（新闻库），**记忆检索私有信息**（用户偏好）——两者职责不同。

上下文超限时：滑动窗口保留最近 3 轮 → 被挤出的对话用 LLM 摘要压缩 → 检索片段只保留标题与摘要。

### RAG 流水线

```
离线：
  news(403) → 切分（标题+摘要为导语块；正文 400 字/块，重叠 80）
            → Embedding（text-embedding-v3 / bge-small-zh）
            → 存 news_chunk + 内存 numpy 矩阵

在线：
  问题 → 查询改写 → 向量化 → 余弦相似度 Top-5
       → （可选）关键词混合检索 + Rerank
       → 编号片段拼入 prompt → LLM 生成 → 强制标注 [1][2]
```

**关于向量库**：MySQL 8 不是向量数据库，但本项目切分后约 1500 个 chunk，
内存矩阵仅约 6 MB，numpy 暴力检索耗时 1 ms 级——**不引入向量库属于有意取舍**。
代码中会抽象 `VectorStore` 接口，未来数据量增长后可平滑替换为 Qdrant / pgvector。

### 工具集

```python
search_news(query, category=None, top_k=5)   # 向量 + 关键词混合检索
get_news_detail(news_id)                     # 取全文
get_hot_news(category=None, limit=5)         # 按浏览量取热门
get_my_history(limit=10)                     # 用户阅读记录（需登录）
get_my_favorites(limit=10)                   # 用户收藏（需登录）
```

### 编排双模式

- **Function Calling**：使用 OpenAI 兼容的 `tools` 参数，生产推荐
- **ReAct 文本协议**：prompt 约束 + 正则解析 `Action:`，透明可调试

两者通过配置切换，便于对比效果。

### 分阶段实施

| 阶段 | 内容 |
|---|---|
| P1 | 工具调用（检索先用关键词 SQL），即可称为 Agent |
| P2 | 接入 Embedding 与向量检索（真 RAG） |
| P3 | 长期记忆 + 引用标注 |
| P4 | 构建 30 条问答评测集，统计召回率@5 与引用准确率 |

---

## 已知问题与后续优化

- [ ] 统一 DB 连接与异常日志的 trace id
- [ ] 收藏/历史上限与分页游标化
- [ ] 接口层补充自动化测试（pytest + httpx）
- [ ] Docker Compose 一键起 MySQL + Redis + 应用
- [ ] 管理端新闻增删改（当前新闻数据靠 SQL 种子导入）

---

## License

MIT
