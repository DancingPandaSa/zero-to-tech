"""The routers refactor must not change existing contracts (values captured before the refactor)."""


def test_get_infections_unchanged(client):
    response = client.get("/api/infections")
    assert response.status_code == 200
    assert response.json() == [
        {"id": 1, "title": "COVID-19", "count": 120},
        {"id": 2, "title": "Influenza A", "count": 85},
        {"id": 3, "title": "Influenza B", "count": 45},
    ]


def test_chat_unchanged(client):
    response = client.post("/api/chat", json={"message": "hi"})
    assert response.status_code == 200
    assert response.json() == {"answer": "Your question is: hi"}


def test_chat_validation_error_keeps_fastapi_default_format(client):
    response = client.post("/api/chat", json={})
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "message"]
    assert "error" not in response.json()


def test_root_unchanged(client):
    assert client.get("/").json() == {"message": "Hospital Infection API is running"}


def test_cors_allows_frontend_origin(client):
    response = client.options("/api/infections", headers={
        "Origin": "http://localhost:3000", "Access-Control-Request-Method": "GET"})
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"
