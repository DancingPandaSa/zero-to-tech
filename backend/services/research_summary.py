"""Pick the figures the Research notes panel shows from the full metrics.json.

Input:   metrics dict written by research/covidpred_reproduction.py.
Process: choose the published all-features model (what a developer would download),
         its test-week calibration, its later-period AUROC, and the reproduction's seed spread.
Output:  CovidpredResearchSummary. No user input, no individual scores.
"""

from schemas.common import SourceRef
from schemas.research import CovidpredResearchSummary

RETRIEVED = "2026-12-05"
SOURCES = [
    SourceRef(org="Zoabi, Deri-Rozov & Shomron, npj Digital Medicine (2021)",
              title="Machine learning-based prediction of COVID-19 diagnosis based on symptoms",
              url="https://pmc.ncbi.nlm.nih.gov/articles/PMC7782717/", retrieved=RETRIEVED),
    SourceRef(org="Israeli Ministry of Health (data.gov.il)", title="COVID-19 tested individuals",
              url="https://data.gov.il/dataset/covid-19", retrieved=RETRIEVED),
]


def summarize(metrics: dict) -> CovidpredResearchSummary:
    paper = metrics["paper_reported"]["all_features"]
    published = metrics["published_models"]["all_features"]
    seeds = metrics["reproduction"]["all_features"]["seed_sensitivity"]
    return CovidpredResearchSummary(
        generated=metrics["generated"],
        model_label="covidpred published model, all 8 features",
        test=metrics["data"]["test"],
        later_period=metrics["data"]["later_period"],
        auroc={"paper": paper["auroc"], "paper_ci95": paper["auroc_ci95"],
               "rescored": published["test"]["auroc"]["value"], "rescored_ci95": published["test"]["auroc"]["ci95"],
               "later_period": published["later_period"]["auroc"]["value"]},
        operating_points=[
            {"paper_sensitivity": reported["sensitivity"], "paper_specificity": reported["specificity"],
             "rescored_sensitivity": ours["sensitivity"], "rescored_specificity": ours["specificity"]}
            for reported, ours in zip(paper["operating_points"], published["test"]["paper_operating_points"])],
        calibration=published["test"]["calibration"],
        reproduction_seed_spread={
            "seeds": len(seeds["runs"]), "min": seeds["test_auroc_min"], "median": seeds["test_auroc_median"],
            "max": seeds["test_auroc_max"], "aurocs": sorted(run["test_auroc"] for run in seeds["runs"])},
        sources=SOURCES,
    )
