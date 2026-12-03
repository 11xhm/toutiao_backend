from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from models.ai_chat import AIChat


async def add_chat_record(
        db: AsyncSession,
        user_id: int,
        message: str,
        response: str
):
    """保存一条 AI 对话记录"""
    record = AIChat(user_id=user_id, message=message, response=response)
    db.add(record)
    await db.commit()
    await db.refresh(record)
    return record


async def get_chat_list(
        db: AsyncSession,
        user_id: int,
        page: int = 1,
        page_size: int = 10
):
    """分页查询当前用户的 AI 对话记录（按时间倒序）"""
    count_query = select(func.count()).where(AIChat.user_id == user_id)
    count_result = await db.execute(count_query)
    total = count_result.scalar_one()

    skip = (page - 1) * page_size
    query = (
        select(AIChat)
        .where(AIChat.user_id == user_id)
        .order_by(AIChat.created_at.desc(), AIChat.id.desc())
        .offset(skip)
        .limit(page_size)
    )
    result = await db.execute(query)
    return result.scalars().all(), total


async def clear_chat_list(db: AsyncSession, user_id: int):
    """清空当前用户的 AI 对话记录，返回删除条数"""
    stmt = delete(AIChat).where(AIChat.user_id == user_id)
    result = await db.execute(stmt)
    await db.commit()
    return result.rowcount or 0
