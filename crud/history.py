from datetime import datetime

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from models.history import History
from models.news import News


async def add_news_history(db: AsyncSession, user_id: int, news_id: int) -> History:
    records = (await db.execute(
        select(History)
        .where(History.user_id == user_id, History.news_id == news_id)
        .order_by(History.view_time.desc(), History.id.desc())
    )).scalars().all()

    if not records:
        record = History(user_id=user_id, news_id=news_id)
        db.add(record)
    else:
        # 保留最新记录，再次浏览只刷新时间；同时清理历史重复数据。
        record = records[0]
        record.view_time = datetime.utcnow()
        for duplicate in records[1:]:
            await db.delete(duplicate)
    await db.commit()
    await db.refresh(record)
    return record


async def get_history_list(
    db: AsyncSession, user_id: int, page: int = 1, page_size: int = 10,
):
    count_query = select(func.count(History.id)).where(History.user_id == user_id)
    total = (await db.execute(count_query)).scalar_one()
    query = (
        select(News, History.view_time, History.id)
        .join(History, History.news_id == News.id)
        .where(History.user_id == user_id)
        .order_by(History.view_time.desc(), History.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return (await db.execute(query)).all(), total


async def delete_news_history(db: AsyncSession, user_id: int, history_id: int) -> bool:
    query = delete(History).where(History.news_id == history_id, History.user_id == user_id)
    result = await db.execute(query)
    await db.commit()
    return bool(getattr(result, "rowcount", 0))


async def remove_all_history(db: AsyncSession, user_id: int) -> int:
    result = await db.execute(delete(History).where(History.user_id == user_id))
    await db.commit()
    return bool(getattr(result, "rowcount", 0))