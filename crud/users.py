import uuid
from datetime import timedelta, datetime

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from starlette import status

from models.users import User, UserToken
from schemas.users import UserRequest, UserUpdateResponse
from utils import security

#根据用户名查询用户
async def get_user_by_username(db: AsyncSession, username: str):
    stmt = select(User).where(User.username == username)
    result = await db.execute(stmt)
    return result.scalar_one_or_none()

#创建用户
async def create_user(db: AsyncSession, user_data : UserRequest):
   #先密码加密处理，再add
   hashed_password = security.get_password_hash(user_data.password)
   user = User(username=user_data.username, password=hashed_password)
   db.add(user)
   await db.commit()
   await db.refresh(user)#从数据库读回最新的user
   return user

async def create_token(db: AsyncSession,user_id ):
    #生成token，设置过期时间->查询数据库当前用户是否有token->有：更新，没有：添加
    token = str(uuid.uuid4())
    # days,hours,minutes,seconds
    expires_at = datetime.now() + timedelta(days=7)
    stmt = select(UserToken).where(UserToken.user_id == user_id)
    result = await db.execute(stmt)
    user_token = result.scalar_one_or_none()

    if user_token:
       user_token.token = token
       user_token.expires_at = expires_at
    else:
       user_token = UserToken(user_id=user_id, token=token, expires_at=expires_at)
       db.add(user_token)

    await db.commit()
    return token

async def authenticate_user(db: AsyncSession, username: str, password: str):
   user = await get_user_by_username(db, username)
   if not user:
       return None
   if not security.verify_password(password, user.password):
       return None

   return user

#根据token查询用户 ：验证token -> 查询用户
async def get_user_by_token(db: AsyncSession, token: str):
    stmt = select(UserToken).where(UserToken.token == token)
    result = await db.execute(stmt)
    db_token = result.scalar_one_or_none()
    if not db_token or db_token.expires_at < datetime.now():
        return None

    query = select(User).where(User.id == db_token.user_id)
    result = await db.execute(query)
    return result.scalar_one_or_none()

#更新用户信息: update更新 -> 检查是否命中 -> 获取更新的用户信息
async def update_user(db: AsyncSession, user_data: UserUpdateResponse,username: str):
    #没有设置值的不更新
     stmt = update(User).where(User.username == username).values(**user_data.model_dump(
         exclude_unset=True,
         exclude_none=True
     ))
     result = await db.execute(stmt)
     await db.commit()
     if result.rowcount == 0:
       raise HTTPException(status_code=404, detail="未找到用户")

     #获取更新后的用户信息
     updated_user = await get_user_by_username(db, username)
     return  updated_user

#修改密码：输入旧密码 -> 新密码加密 -> 修改密码
async def change_password(db: AsyncSession,user:User,old_password: str, new_password: str):
    if not security.verify_password(old_password, user.password):
        return False
    hashed_newpassword = security.get_password_hash(new_password)
    #if user.password ==  hashed_newpassword:
        #raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,detail="新密码不能与旧密码相同")
    user.password = hashed_newpassword
    # 更新 ： 由SQLAlchemy真正接管这个User对象，确保可以commit
    #规避session过期或者关闭导致不能提交的问题
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return True