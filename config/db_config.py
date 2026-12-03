import os

from sqlalchemy.ext.asyncio import AsyncSession,async_sessionmaker,create_async_engine

# 数据库URL：优先读环境变量，方便本地开发与云端部署切换
# 本地默认值保持原样，不影响现有开发环境
ASYNC_DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "mysql+aiomysql://root:123456@localhost:3306/news_app?charset=utf8mb4",
)

# 是否打印 SQL 日志：默认关闭，排查问题时设置环境变量 DB_ECHO=true
DB_ECHO = os.getenv("DB_ECHO", "false").lower() in ("1", "true", "yes")

# 创建异步引擎
async_engine = create_async_engine(
    ASYNC_DATABASE_URL,
    echo=DB_ECHO,  # 可选：输出SQL⽇志
    pool_size = 10,  # 设置连接池中保持的持久连接数
    max_overflow = 20  # 设置连接池允许创建的额外连接数
)

# 创建异步会话⼯⼚
AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    expire_on_commit=False
)

# 依赖项，⽤于获取数据库会话


async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
