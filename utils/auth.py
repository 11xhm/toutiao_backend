#整合 根据token查询用户，最终返回用户的功能
from fastapi import Header, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from config.db_config import get_db
from crud import users

async def get_current_user(
        authorization: str = Header(...,alias="Authorization"),
        db: AsyncSession = Depends(get_db)
):
    #token = authorization.split(" ")[1]
    token = authorization.replace("Bearer ","")
    user = await users.get_user_by_token(db, token)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail="无效的令牌或者过期的令牌")

    return user


async def get_current_user_optional(
        authorization: str | None = Header(None, alias="Authorization"),
        db: AsyncSession = Depends(get_db)
):
    """可选鉴权：带合法 token 时返回用户，没带或无效时返回 None（不抛 401）。

    用于 AI 问答这类「登录可用增强能力、未登录也能用」的接口。
    """
    if not authorization:
        return None
    token = authorization.replace("Bearer ", "")
    return await users.get_user_by_token(db, token)