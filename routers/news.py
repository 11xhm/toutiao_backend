from fastapi import APIRouter, Depends, HTTPException, Query
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from config.cache_conf import (
    CACHE_EXPIRE_CATEGORIES,
    CACHE_EXPIRE_NEWS_DETAIL,
    CACHE_EXPIRE_NEWS_LIST,
    get_redis,
)
from config.db_config import get_db
from crud import news
from utils.cache import cache_get, cache_set

# 创建API实例
# prefix 路由前缀（API 接口规范文档）
# tags 分组 标签
router = APIRouter(prefix="/api/news", tags=["news"])


# 接口实现流程
# 1. 模块化路由 -> API接口规范文档
# 2. 定义模型类 -> 数据库表（数据库设计文档）
# 3. 在crud文件夹里创建文件，封装操作数据库的方法
# 4. 在路由处理函数里面调用crud封装好的方法，响应结果
#
# 缓存策略：Cache-Aside（旁路缓存）
#   读：先查 Redis → 命中直接返回 → 未命中查数据库 → 回写 Redis（带 TTL）
#   写：本项目新闻数据不通过接口修改，因此靠 TTL 自然过期即可


@router.get("/categories")
async def get_categories(
        skip: int = 0,
        limit: int = 100,
        db: AsyncSession = Depends(get_db),
        redis: Redis = Depends(get_redis),
):
    # 缓存 key 必须包含所有影响结果的参数，否则不同分页会互相覆盖
    cache_key = f"news:categories:{skip}:{limit}"

    cached = await cache_get(redis, cache_key)
    if cached is not None:
        return cached

    # 先获取数据库里面的新闻分类 -> 先定义模型类 -> 封装查询数据的方法
    categories = await news.get_categories(db, skip, limit)
    result = {
        "code": 200,
        "message": "success",
        "data": categories,
    }

    await cache_set(redis, cache_key, result, CACHE_EXPIRE_CATEGORIES)
    return result


# 1.处理分页需求，2.查询新闻列表，3.计算总量，4.查询是否还有更多
@router.get("/list")
async def get_news_list(
        category_id: int = Query(..., alias="categoryId"),
        page: int = 1,
        page_size: int = Query(10, alias="pageSize", le=100),
        db: AsyncSession = Depends(get_db),
        redis: Redis = Depends(get_redis),
):
    cache_key = f"news:list:{category_id}:{page}:{page_size}"

    cached = await cache_get(redis, cache_key)
    if cached is not None:
        return cached

    offset = (page - 1) * page_size
    news_list = await news.get_news_list(db, category_id, offset, page_size)
    total = await news.get_news_count(db, category_id)
    # （跳过的 + 当前列表） < 总量
    has_more = (offset + len(news_list)) < total

    result = {
        "code": 200,
        "message": "获取新闻列表成功",
        "data": {
            "list": news_list,
            "total": total,
            "hasMore": has_more,
        },
    }

    await cache_set(redis, cache_key, result, CACHE_EXPIRE_NEWS_LIST)
    return result


@router.get("/detail")
async def get_news_detail(
        news_id: int = Query(..., alias="id"),
        db: AsyncSession = Depends(get_db),
        redis: Redis = Depends(get_redis),
):
    # 详情缓存时间短（60 秒），否则浏览量会长时间不更新
    cache_key = f"news:detail:{news_id}"

    cached = await cache_get(redis, cache_key)
    if cached is not None:
        return cached

    # 获取新闻详情，浏览量加 1，并带出相关新闻
    news_detail = await news.get_news_detail(db, news_id)
    if not news_detail:
        raise HTTPException(status_code=404, detail="新闻不存在")

    views_res = await news.increase_news_views(db, news_detail.id)
    if not views_res:
        raise HTTPException(status_code=404, detail="新闻不存在")

    related_news = await news.get_related_news(db, news_detail.id, news_detail.category_id)
    if not related_news:
        raise HTTPException(status_code=404)

    result = {
        "code": 200,
        "message": "success",
        "data": {
            "id": news_detail.id,
            "title": news_detail.title,
            "content": news_detail.content,
            "image": news_detail.image,
            "author": news_detail.author,
            "publishTime": news_detail.publish_time,
            "categoryId": news_detail.category_id,
            "views": news_detail.views,
            "relatedNews": related_news,
        },
    }

    await cache_set(redis, cache_key, result, CACHE_EXPIRE_NEWS_DETAIL)
    return result
