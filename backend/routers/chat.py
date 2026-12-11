from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(tags=["chat"])


# Request body sent by the frontend.
class ChatRequest(BaseModel):
    message: str


# POST: receive the user's question.
@router.post("/api/chat")
def chat(request: ChatRequest):
    """Deprecated: Germ Detective uses POST /api/symptoms/analyze.

    Kept unchanged so the existing contract is not broken; remove once nothing calls it.
    """
    return {
        "answer": "Your question is: " + request.message
    }
