import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config.cache_conf import redis_client
from routers import ai, favorite, history, news, users
from utils.exception_handlers import register_exception_handlers


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期：进程退出时释放 Redis 连接池。"""
    yield
    await redis_client.aclose()


app = FastAPI(title="AI掘金头条新闻 API", version="1.0.0", lifespan=lifespan)

# 注册异常处理器
register_exception_handlers(app)

# 允许的前端来源，多个用逗号分隔；默认 * 表示开发阶段允许所有源
_cors_origins = os.getenv("CORS_ORIGINS", "*")
allow_origins = (
    ["*"] if _cors_origins.strip() == "*"
    else [origin.strip() for origin in _cors_origins.split(",") if origin.strip()]
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,   # 允许的源，生产环境建议指定具体域名
    allow_credentials=False,       # 前端用 Authorization 头传 token，不依赖 Cookie
    allow_methods=["*"],           # 允许的请求方法
    allow_headers=["*"],           # 允许的请求头
)


@app.get("/", tags=["health"])
async def root():
    """健康检查接口，部署平台通常用它探测服务是否存活"""
    return {"message": "AI掘金头条新闻 API is running"}


# 挂载路由
app.include_router(news.router)
app.include_router(users.router)
app.include_router(favorite.router)
app.include_router(history.router)
app.include_router(ai.router)
