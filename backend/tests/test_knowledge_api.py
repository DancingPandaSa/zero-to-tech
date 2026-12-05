import pytest

EXPECTED_TESTS = ["covid_antigen", "flu_rapid", "pcr_naat", "multiplex_pcr"]


def test_tests_endpoint_lists_the_four_tests_with_sources(client):
    data = client.get("/api/knowledge/tests").json()
    assert [item["id"] for item in data["items"]] == EXPECTED_TESTS
    for item in data["items"]:
        assert item["title"] and item["purpose"] and item["timing"] and item["limitations"]
        assert item["source_wording"]
        assert all(source["url"].startswith("https://") for source in item["sources"])
    assert data["reviewed_at"] and data["translation_note"]


def test_prevention_endpoint_has_sources(client):
    items = client.get("/api/knowledge/prevention").json()["items"]
    assert {item["id"] for item in items} >= {"immunizations", "wash_hands", "cleaner_air", "when_sick"}
    assert all(item["sources"] and item["source_wording"] for item in items)


@pytest.mark.parametrize("path", ["/api/knowledge/tests", "/api/knowledge/prevention"])
def test_locale_switches_language(client, path):
    english = client.get(path).json()["items"][0]["title"]
    chinese = client.get(path, params={"locale": "zh-TW"}).json()["items"][0]["title"]
    assert english != chinese
    assert any("一" <= ch <= "鿿" for ch in chinese)


def test_invalid_locale_uses_new_error_format(client):
    response = client.get("/api/knowledge/tests", params={"locale": "fr"})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_REQUEST"


def test_analyze_includes_test_and_prevention_information(client):
    data = client.post("/api/symptoms/analyze", json={"message": "fever and cough"}).json()
    assert [item["id"] for item in data["test_information"]] == EXPECTED_TESTS
    assert data["prevention_information"]
