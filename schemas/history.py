from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from schemas.base import NewsItemBase


class HistoryAddRequest(BaseModel):
    news_id: int = Field(..., alias="newsId", gt=0)


class HistoryAddResponse(BaseModel):
    id: int
    user_id: int = Field(alias="userId")
    news_id: int = Field(alias="newsId")
    view_time: datetime = Field(alias="viewTime")

    model_config = ConfigDict(populate_by_name=True, from_attributes=True)


class HistoryNewsItemResponse(NewsItemBase):
    # id 仍是新闻 ID；删除历史时使用 historyId。
    history_id: int = Field(alias="historyId")
    view_time: datetime = Field(alias="viewTime")
    publish_time: datetime | None = Field(None, alias="publishTime")


class HistoryListResponse(BaseModel):
    list: list[HistoryNewsItemResponse]
    total: int
    has_more: bool = Field(alias="hasMore")

    model_config = ConfigDict(populate_by_name=True)