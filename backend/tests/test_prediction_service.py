import json

import pytest

from repositories.model_registry import ModelEntry, load_registry
from services.prediction_service import TARGETS, PredictionService, overall_status


class FakeAdapter:
    model_id = "fake-covid"

    def predict_proba(self, features):
        return 0.42


def entry(approved: bool, target="covid_19", model_id="fake-covid") -> ModelEntry:
    return ModelEntry(id=model_id, target=target, version="1", features=["fever", "cough"],
                      approvedForPrediction=approved)


def test_shipped_registry_has_no_approved_model():
    assert not any(model.approved_for_prediction for model in load_registry())


def test_without_approved_model_every_value_is_null():
    predictions = PredictionService([], {}).predict({"fever": "present", "cough": "present"})
    assert set(predictions) == set(TARGETS)
    for result in predictions.values():
        assert result.value is None
        assert result.status == "not_available"
        assert result.reason == "no_validated_model"
    assert overall_status(predictions) == "no_validated_model"


def test_unapproved_model_is_never_used():
    service = PredictionService([entry(approved=False)], {"fake-covid": FakeAdapter()})
    assert service.predict({"fever": "present", "cough": "present"})["covid_19"].value is None


@pytest.mark.parametrize("missing", ["unknown", "uncertain", None])
def test_unknown_features_stop_inference(missing):
    service = PredictionService([entry(approved=True)], {"fake-covid": FakeAdapter()})
    result = service.predict({"fever": "present", "cough": missing})["covid_19"]
    assert result.status == "insufficient_data"
    assert result.value is None
    assert result.missing_features == ["cough"]


def test_complete_features_use_the_approved_model_only_for_its_target():
    service = PredictionService([entry(approved=True)], {"fake-covid": FakeAdapter()})
    predictions = service.predict({"fever": "present", "cough": "absent"})
    assert predictions["covid_19"].value == 0.42
    assert predictions["influenza_a"].value is None
    assert overall_status(predictions) == "ok"


def test_approved_model_without_adapter_is_a_configuration_error():
    with pytest.raises(ValueError, match="no adapter"):
        PredictionService([entry(approved=True)], {})


def test_two_approved_models_for_one_target_is_a_configuration_error():
    with pytest.raises(ValueError, match="more than one"):
        PredictionService([entry(True), entry(True, model_id="other")],
                          {"fake-covid": FakeAdapter(), "other": FakeAdapter()})


def test_registry_file_is_parsed(tmp_path):
    path = tmp_path / "registry.json"
    path.write_text(json.dumps([{"id": "m", "target": "covid_19", "version": "1", "features": ["fever"]}]))
    [model] = load_registry(path)
    assert model.approved_for_prediction is False      # default is "not approved"
