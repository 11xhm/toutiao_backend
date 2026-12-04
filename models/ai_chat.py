from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from models.users import User


class Base(DeclarativeBase):
    pass


class AIChat(Base):
    """AI 聊天记录表 ORM 模型（对应数据库里的 ai_chat 表）"""

    __tablename__ = 'ai_chat'
    __table_args__ = (
        Index('fk_ai_chat_user_idx', 'user_id'),
        Index('idx_created_at', 'created_at'),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True, comment="聊天记录ID")
    # 必须用 ForeignKey(User.id) 这种「对象引用」写法，不能用 ForeignKey('user.id') 字符串。
    # 原因：本项目每个 models 文件各自定义了独立的 Base(metadata)，字符串引用只会在
    # 当前 metadata 里查找 'user' 表，找不到就抛 NoReferencedTableError；
    # 而对象引用直接指向已定义的列对象，可以跨 metadata 解析。
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey(User.id, ondelete='CASCADE'), nullable=False, comment="用户ID"
    )
    message: Mapped[str] = mapped_column(Text, nullable=False, comment="用户消息")
    response: Mapped[str] = mapped_column(Text, nullable=False, comment="AI 回复")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, comment="创建时间")

    def __repr__(self):
        return f"<AIChat(id={self.id}, user_id={self.user_id})>"
