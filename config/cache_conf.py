"""Redis 缓存配置。

连接串优先读环境变量 REDIS_URL，便于本地与云端切换：
    本地: redis://localhost:6379/0
    云端: redis://xxx.upstash.io:6379 或 rediss://...（带 TLS）
"""

import os

from redis.asyncio import Redis

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

# 各类热数据的过期时间（秒）
CACHE_EXPIRE_CATEGORIES = 2 * 60 * 60      # 分类：2 小时（几乎不变）
CACHE_EXPIRE_NEWS_LIST = 30 * 60           # 新闻列表：30 分钟
CACHE_EXPIRE_NEWS_DETAIL = 60              # 新闻详情：60 秒（浏览量需较快刷新）

# 全局客户端：内部自带连接池，不要每次请求都新建
redis_client = Redis.from_url(
    REDIS_URL,
    encoding="utf-8",
    decode_responses=True,      # 读出来直接是 str，省去 decode
    socket_timeout=3,           # Redis 卡住时不要拖死整个接口
    socket_connect_timeout=3,
)


def get_redis() -> Redis:
    """FastAPI 依赖注入用：返回全局 Redis 客户端。"""
    return redis_client
