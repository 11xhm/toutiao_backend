from datetime import datetime

from sqlalchemy import ForeignKey, Index, TIMESTAMP, func
from sqlalchemy.dialects.mysql import INTEGER
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from models.news import News
from models.users import User


class Base(DeclarativeBase):
    pass


class History(Base):
    """每次浏览对应一条记录，与 database.sql 的 history 表保持一致。"""

    __tablename__ = "history"

    id: Mapped[int] = mapped_column(INTEGER(unsigned=True), primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        INTEGER(unsigned=True),
        ForeignKey(User.id, ondelete="CASCADE", onupdate="CASCADE"),
        nullable=False,
    )
    news_id: Mapped[int] = mapped_column(
        INTEGER(unsigned=True),
        ForeignKey(News.id, ondelete="CASCADE", onupdate="CASCADE"),
        nullable=False,
    )
    view_time: Mapped[datetime] = mapped_column(
        TIMESTAMP, server_default=func.current_timestamp(), nullable=False,
    )

    __table_args__ = (
        Index("fk_history_user_idx", user_id),
        Index("fk_history_news_idx", news_id),
        Index("idx_view_time", view_time.desc()),
    )