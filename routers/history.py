from fastapi import APIRouter, Depends, HTTPException, Path, Query
from sqlalchemy.ext.asyncio import AsyncSession

from config.db_config import get_db
from crud import history, news
from models.users import User
from schemas.history import HistoryAddRequest, HistoryAddResponse, HistoryListResponse
from utils.auth import get_current_user
from utils.response import success_response


router = APIRouter(prefix="/api/history", tags=["history"])


@router.post("/add")
async def add_history(
    data: HistoryAddRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if await news.get_news_detail(db, data.news_id) is None:
        raise HTTPException(status_code=404, detail="新闻不存在")
    record = await history.add_news_history(db, user.id, data.news_id)
    return success_response(message="添加成功", data=HistoryAddResponse.model_validate(record))


@router.get("/list")
async def get_history_list(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100, alias="pageSize"),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    rows, total = await history.get_history_list(db, user.id, page, page_size)
    items = [
        {
            "id": item.id,
            "title": item.title,
            "description": item.description,
            "image": item.image,
            "author": item.author,
            "category_id": item.category_id,
            "views": item.views,
            "publish_time": item.publish_time,
            "view_time": view_time,
            "historyId": history_id,
        }
        for item, view_time, history_id in rows
    ]
    data = HistoryListResponse(list=items, total=total, has_more=total > page * page_size)
    return success_response(data=data)


@router.delete("/delete/{history_id}")
async def delete_history(
    history_id: int = Path(..., gt=0),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not await history.delete_news_history(db, user.id, history_id):
        raise HTTPException(status_code=404, detail="浏览历史记录不存在")
    return success_response(message="删除成功")


@router.delete("/clear")
async def clear_history(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await history.remove_all_history(db, user.id)
    return success_response(message="清空成功")