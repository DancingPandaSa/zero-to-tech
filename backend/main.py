
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI()

# 允許前端連接後端
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:3005"
    ],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


# ==============================
# 1. BI Dashboard 資料
# ==============================

infection_data = [
    {
        "id": 1,
        "title": "COVID-19",
        "count": 120
    },
    {
        "id": 2,
        "title": "Influenza A",
        "count": 85
    },
    {
        "id": 3,
        "title": "Influenza B",
        "count": 45
    }
]


# GET：取得感染統計資料
@app.get("/api/infections")
def get_infections():
    return infection_data


# ==============================
# 2. AI Chat
# ==============================

# 定義前端提交的資料格式
class ChatRequest(BaseModel):
    message: str


# POST：接收使用者的問題
@app.post("/api/chat")
def chat(request: ChatRequest):
    return {
        "answer": "Your question is: " + request.message
    }

@app.get("/")
def root():
    return {
        "message": "Hospital Infection API is running"
    }