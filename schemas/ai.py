from pydantic import BaseModel, ConfigDict, Field


class ChatMessage(BaseModel):
    """一条对话消息，role 取 user / assistant / system"""

    role: str = Field(..., description="角色：user 或 assistant")
    content: str = Field(..., description="消息内容")


class ChatRequest(BaseModel):
    """AI 问答请求体。

    前端原本直接请求阿里云时会带上 model / stream 等字段，
    这里用 extra="ignore" 让多余字段被忽略，前端不需要做兼容处理。
    """

    model_config = ConfigDict(extra="ignore")

    messages: list[ChatMessage] = Field(..., min_length=1, description="对话历史，最后一条是用户最新提问")
