from fastapi import APIRouter

router = APIRouter(tags=["infections"])

# ==============================
# BI dashboard data (behaviour unchanged since the move to routers/).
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


# GET: infection statistics.
@router.get("/api/infections")
def get_infections():
    return infection_data
