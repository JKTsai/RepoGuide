from fastapi import APIRouter

from backend.schemas.chat import ChatRequest, ChatResponse
from backend.services.chat import reply_to_message

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("")
async def chat_endpoint(request: ChatRequest) -> ChatResponse:
    reply = reply_to_message(request.message)
    return ChatResponse(reply=reply)
