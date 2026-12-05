from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

infection = [{
        "id": "covid",
        "title": "COVID-19",
       "count": 100
    },
    {
        "id": "flu",
        "title": "Influenza",
       "count": 50
    }]
class AnalyzeRequest(BaseModel):
    text: str

@app.get("/infection")
def get_infection():
    return infection

@app.post("/analyze")
def analyze(body: AnalyzeRequest):
    return [
         {
            "id": "bi",
            "label": "BI & AI",
            "path": "/dashboard"
        },
        {
            "id": "map",
            "label": "MAP",
            "path": "/map"
        }
    ]
