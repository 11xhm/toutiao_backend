"""缓存读写工具：Cache-Aside（旁路缓存）模式的通用封装。

设计要点：
1. Redis 出现任何异常都只记日志、返回 None，让请求降级去查数据库，
   绝不能让缓存故障拖垮整个接口。
2. 写入前用 jsonable_encoder 处理 ORM 对象和 datetime，
   否则 json.dumps 会把 ORM 对象变成 __repr__ 字符串。
"""

import json
import logging
from typing import Any

from fastapi.encoders import jsonable_encoder
from redis.asyncio import Redis

logger = logging.getLogger(__name__)


async def cache_get(redis: Redis, key: str) -> Any | None:
    """读缓存；未命中或出错都返回 None。"""
    try:
        raw = await redis.get(key)
        return json.loads(raw) if raw else None
    except Exception:
        logger.warning("读取缓存失败: %s", key, exc_info=True)
        return None


async def cache_set(redis: Redis, key: str, value: Any, expire: int) -> None:
    """写缓存并设置过期时间。"""
    try:
        payload = json.dumps(jsonable_encoder(value), ensure_ascii=False)
        await redis.set(key, payload, ex=expire)
    except Exception:
        logger.warning("写入缓存失败: %s", key, exc_info=True)


async def cache_delete(redis: Redis, *keys: str) -> None:
    """删除指定 key（数据变更后主动失效用）。"""
    try:
        if keys:
            await redis.delete(*keys)
    except Exception:
        logger.warning("删除缓存失败: %s", keys, exc_info=True)


async def cache_delete_pattern(redis: Redis, pattern: str) -> int:
    """按模式批量删除。

    用 scan_iter 而不是 KEYS：KEYS 会遍历整个库并阻塞 Redis，生产环境是事故。
    """
    deleted = 0
    try:
        async for key in redis.scan_iter(match=pattern, count=100):
            await redis.delete(key)
            deleted += 1
    except Exception:
        logger.warning("批量删除缓存失败: %s", pattern, exc_info=True)
    return deleted
