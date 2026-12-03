from sqlalchemy import select, delete, func
from sqlalchemy.ext.asyncio import AsyncSession

from models.favorite import Favorite
from models.news import News
from models.users import User


#检查收藏状态，当前用户是否收藏了该条新闻
async def is_news_favorite(
        db: AsyncSession,
        user_id: int,
        news_id: int
):
    stmt = select(Favorite).where(Favorite.user_id == user_id,Favorite.news_id == news_id)
    result = await db.execute(stmt)
    #要的是是否有收藏记录
    return result.scalar_one_or_none() is not None

async def add_news_favorite(
        db: AsyncSession,
        user_id: int,
        news_id: int
):
    favorite = Favorite(user_id=user_id,news_id=news_id)
    db.add(favorite)
    await db.commit()
    await db.refresh(favorite)
    return favorite

async def delete_news_favorite(
        db: AsyncSession,
        user_id: int,
        news_id: int
):
    stmt = delete(Favorite).where(Favorite.user_id == user_id,Favorite.news_id == news_id)
    result = await db.execute(stmt)
    await db.commit()
    return result.rowcount > 0


async def get_favorite_list(
        db: AsyncSession,
        user_id: int,
        page: int = 1,
        page_size: int = 10
):
    #收藏总量 + 收藏的新闻列表
    count_qurey = select(func.count()).where(Favorite.user_id == user_id)
    count_result = await db.execute(count_qurey)
    total = count_result.scalar_one()

    #获取新闻列表 - 连表查询join（） +收藏时间排序+ 分页
    #别名：Favorite.created_at.label("favorite_time")
    skip = (page - 1)* page_size
    #[
    #  (新闻对象，收藏时间，收藏id
    #]
    query = (select(News,Favorite.created_at.label("favorite_time"),Favorite.id.label("favorite_id")).
             join(Favorite,Favorite.news_id == News.id).
             where(User.id == user_id).
             order_by(Favorite.created_at.desc()).
             offset(skip).limit(page_size)
             )
    result = await db.execute(query)
    rows = result.all()
    return rows,total

#清空收藏列表：当前用户的收藏列表
async def remove_all_favorite(
        db: AsyncSession,
        user_id: int
):
    stmt = delete(Favorite).where(Favorite.user_id == user_id)
    result = await db.execute(stmt)
    await db.commit()

    #返回删除的数量
    return result.rowcount or 0



