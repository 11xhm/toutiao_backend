"""AI 问答接口（大模型代理 + SSE 流式返回）。

改造要点：
1. API Key 只存在于后端环境变量，前端再也拿不到；
2. 后端以 SSE 把大模型的增量内容原样转发给前端（保持 OpenAI 的
   choices[0].delta.content 结构），所以前端解析逻辑几乎不用改；
3. 登录用户的对话会写入 ai_chat 表，可在「AI 问答」记录里查看。
"""

import json
import logging

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from openai import AsyncOpenAI
from sqlalchemy.ext.asyncio import AsyncSession

from config.ai_config import AI_API_KEY, AI_BASE_URL, AI_MAX_TOKENS, AI_MODEL, AI_SAVE_HISTORY
from config.db_config import AsyncSessionLocal, get_db
from crud import ai_chat
from models.users import User
from schemas.ai import ChatRequest
from utils.auth import get_current_user, get_current_user_optional
from utils.response import success_response

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/ai", tags=["ai"])

SYSTEM_PROMPT = """你是「AI掘金头条新闻」App 内置的新闻资讯助手，用中文回答用户问题。

要求：
1. 回答简洁，控制在 300 字以内，重点突出；
2. 使用 Markdown 组织内容（列表、加粗），方便手机端阅读；
3. 问题与新闻资讯无关时，也尽量给出有帮助的回答；
4. 不要编造具体的新闻事实、数据或来源，不确定时明确说明。"""

# 关闭 Nginx 等反向代理的缓冲，保证流式输出不被攒着一次性返回
SSE_HEADERS = {
    "Cache-Control": "no-cache",
    "Connection": "keep-alive",
    "X-Accel-Buffering": "no",
}


def get_ai_client() -> AsyncOpenAI:
    """构造大模型客户端；未配置 Key 时给出明确错误。"""
    if not AI_API_KEY:
        raise HTTPException(
            status_code=503,
            detail="服务端未配置 AI_API_KEY，AI 问答功能不可用",
        )
    return AsyncOpenAI(api_key=AI_API_KEY, base_url=AI_BASE_URL)


@router.post("/chat", summary="AI 问答（SSE 流式）")
async def chat(
        data: ChatRequest,
        user: User | None = Depends(get_current_user_optional),
):
    client = get_ai_client()

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages += [{"role": m.role, "content": m.content} for m in data.messages]
    question = data.messages[-1].content

    async def event_stream():
        collected: list[str] = []
        try:
            stream = await client.chat.completions.create(
                model=AI_MODEL,
                messages=messages,
                stream=True,
                max_tokens=AI_MAX_TOKENS,
            )
            async for chunk in stream:
                delta = chunk.choices[0].delta.content if chunk.choices else None
                if not delta:
                    continue
                collected.append(delta)
                # 保持 OpenAI 的返回结构，前端现有解析逻辑可直接复用
                payload = {"choices": [{"delta": {"content": delta}}]}
                yield f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"
        except Exception as e:
            logger.exception("调用大模型失败")
            yield f"data: {json.dumps({'error': f'调用大模型失败: {e}'}, ensure_ascii=False)}\n\n"

        # 登录用户的对话入库（用独立 session，避免依赖注入生命周期问题）
        if AI_SAVE_HISTORY and user is not None and collected:
            try:
                async with AsyncSessionLocal() as session:
                    await ai_chat.add_chat_record(session, user.id, question, "".join(collected))
            except Exception:
                logger.exception("保存 AI 对话记录失败")

        yield "data: [DONE]\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream", headers=SSE_HEADERS)


@router.get("/history", summary="获取我的 AI 问答记录")
async def get_history(
        page: int = Query(1, ge=1),
        page_size: int = Query(10, ge=1, le=100, alias="pageSize"),
        user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
):
    rows, total = await ai_chat.get_chat_list(db, user.id, page, page_size)
    chat_list = [
        {
            "id": row.id,
            "message": row.message,
            "response": row.response,
            "createdAt": row.created_at,
        }
        for row in rows
    ]
    has_more = total > page * page_size
    return success_response(
        message="获取 AI 问答记录成功",
        data={"list": chat_list, "total": total, "hasMore": has_more},
    )


@router.delete("/history", summary="清空我的 AI 问答记录")
async def clear_history(
        user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
):
    count = await ai_chat.clear_chat_list(db, user.id)
    return success_response(message=f"已清空{count}条记录")
