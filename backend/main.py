from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()


class AnalyzeRequest(BaseModel):
    text: str


@app.post("/analyze")
def analyze(body: AnalyzeRequest):
    return {
        "text": body.text,
        "character_count": len(body.text)
    }
