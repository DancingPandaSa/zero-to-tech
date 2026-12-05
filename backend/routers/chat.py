from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(tags=["chat"])


# 定義前端提交的資料格式
class ChatRequest(BaseModel):
    message: str


# POST：接收使用者的問題
@router.post("/api/chat")
def chat(request: ChatRequest):
    """Deprecated: Germ Detective uses POST /api/symptoms/analyze.

    Kept unchanged so the existing contract is not broken; remove once nothing calls it.
    """
    return {
        "answer": "Your question is: " + request.message
    }
