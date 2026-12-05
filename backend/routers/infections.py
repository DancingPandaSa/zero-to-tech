from fastapi import APIRouter

router = APIRouter(tags=["infections"])

# ==============================
# BI Dashboard 資料（行為與搬移前相同）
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
@router.get("/api/infections")
def get_infections():
    return infection_data
