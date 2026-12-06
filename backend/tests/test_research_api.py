"""GET /api/research/covidpred: population-level research figures, no personal scores."""

import json

import pytest

import dependencies
from repositories.research_repository import DEFAULT_METRICS_PATH, ResearchResultsMissing, load_covidpred_metrics
from services.research_summary import summarize

URL = "/api/research/covidpred"


def test_summary_from_committed_metrics(client):
    response = client.get(URL)
    assert response.status_code == 200
    data = response.json()
    assert data["auroc"]["paper"] == 0.90
    assert data["test"]["n"] == 47401 and data["test"]["positives"] == 3624
    assert len(data["calibration"]) >= 2
    assert data["reproduction_seed_spread"]["seeds"] == len(data["reproduction_seed_spread"]["aurocs"])
    assert all(source["url"].startswith("https://") for source in data["sources"])


def test_endpoint_takes_no_symptoms(client):
    # Research notes are about the population; there is no way to send personal input.
    assert client.post(URL, json={"message": "fever"}).status_code == 405


def test_missing_results_are_a_clean_404(client, monkeypatch):
    def missing():
        raise ResearchResultsMissing("not generated")

    dependencies._covidpred_summary.cache_clear()
    monkeypatch.setattr(dependencies, "load_covidpred_metrics", missing)
    response = client.get(URL)
    dependencies._covidpred_summary.cache_clear()
    assert response.status_code == 404
    body = response.json()["error"]
    assert body["code"] == "RESEARCH_NOT_AVAILABLE"
    assert body["request_id"] == response.headers["X-Request-ID"]


def test_repository_rejects_missing_file_and_missing_published_results(tmp_path):
    with pytest.raises(ResearchResultsMissing):
        load_covidpred_metrics(tmp_path / "metrics.json")
    partial = tmp_path / "partial.json"
    partial.write_text(json.dumps({"generated": "2026-12-05", "published_models": {}}))
    with pytest.raises(ResearchResultsMissing, match="published-model-dir"):
        load_covidpred_metrics(partial)


def test_summary_pairs_paper_and_rescored_operating_points():
    summary = summarize(json.loads(DEFAULT_METRICS_PATH.read_text()))
    first = summary.operating_points[0]
    assert (first.paper_sensitivity, first.paper_specificity) == (0.8730, 0.7198)
    assert abs(first.rescored_specificity - first.paper_specificity) < 0.001
    assert summary.reproduction_seed_spread.aurocs == sorted(summary.reproduction_seed_spread.aurocs)
