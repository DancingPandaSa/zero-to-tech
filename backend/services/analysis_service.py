"""Orchestrate one symptom analysis. Holds no rules of its own.

Order: extract → merge the user's answers → emergency check → follow-up
questions → predictions → test and prevention information → assemble the response.
Everything is in English; request.locale is accepted for compatibility and ignored.
"""

import logging

from repositories.knowledge_repository import MedicalKnowledge
from schemas.symptoms import AnalyzeRequest, AnalyzeResponse, SymptomFinding
from services import follow_up, knowledge_service, symptom_extractor, triage_rules, ui_text
from services.prediction_service import PredictionService, overall_status
from services.symptom_lexicon import ALL_SYMPTOMS, CORE_SYMPTOMS

logger = logging.getLogger("germ_detective.analyze")

ANSWER_TO_STATUS = {"yes": "present", "no": "absent", "not_sure": "uncertain"}


class AnalysisService:
    def __init__(self, knowledge: MedicalKnowledge, prediction_service: PredictionService):
        self._knowledge = knowledge
        self._predictions = prediction_service

    def analyze(self, request: AnalyzeRequest, request_id: str) -> AnalyzeResponse:
        extraction = symptom_extractor.extract(request.message)
        symptoms = _merge_symptoms(extraction, request)
        duration = (request.context.duration_days if request.context.duration_days is not None
                    else extraction.duration_days)
        temperature = (request.context.measured_temp_c if request.context.measured_temp_c is not None
                       else extraction.measured_temp_c)
        statuses = {symptom_id: finding.status for symptom_id, finding in symptoms.items()}

        triage = triage_rules.evaluate(statuses, self._knowledge)
        questions = follow_up.next_questions(statuses, duration, triage.level)
        predictions = self._predictions.predict(_features(statuses, request))
        model_status = overall_status(predictions)

        logger.info(
            "stage=analyze status=ok request_id=%s present=%d triage=%s questions=%d model_status=%s unsupported_text=%s",
            request_id, sum(s == "present" for s in statuses.values()), triage.level, len(questions), model_status,
            extraction.unsupported_text,
        )
        return AnalyzeResponse(
            request_id=request_id,
            symptoms=_with_red_flag_labels(_visible(symptoms), self._knowledge),
            duration_days=duration,
            measured_temp_c=temperature,
            follow_up_questions=questions,
            predictions=predictions,
            test_information=knowledge_service.list_tests(self._knowledge),
            prevention_information=knowledge_service.list_prevention(self._knowledge),
            triage=triage,
            model_status=model_status,
            model_version=next((p.model_id for p in predictions.values() if p.status == "ok"), None),
            limitations=ui_text.LIMITATIONS,
            sources=triage.sources,
            disclaimer=ui_text.DISCLAIMER,
            input_notice=ui_text.UNSUPPORTED_LANGUAGE_NOTICE if extraction.unsupported_text else None,
        )


def _merge_symptoms(extraction, request: AnalyzeRequest) -> dict[str, SymptomFinding]:
    """Start from "unknown", apply the text, then the user's explicit answers (which win)."""
    symptoms = {symptom_id: SymptomFinding(status="unknown") for symptom_id in ALL_SYMPTOMS}
    for symptom_id, finding in extraction.findings.items():
        symptoms[symptom_id] = SymptomFinding(status=finding.status, source="text", evidence=finding.evidence,
                                              experiencer=finding.experiencer, temporality=finding.temporality)

    temp = request.context.measured_temp_c
    if temp is not None and temp >= symptom_extractor.FEVER_THRESHOLD_C and "fever" not in request.answers:
        symptoms["fever"] = SymptomFinding(status="present", source="answer", evidence=f"{temp}°C")

    for symptom_id, answer in request.answers.items():
        symptoms[symptom_id] = SymptomFinding(status=ANSWER_TO_STATUS[answer], source="answer")
    return symptoms


def _visible(symptoms: dict[str, SymptomFinding]) -> dict[str, SymptomFinding]:
    """All core symptoms, plus any red flag that was mentioned or answered."""
    return {symptom_id: finding for symptom_id, finding in symptoms.items()
            if symptom_id in CORE_SYMPTOMS or finding.status != "unknown"}


def _with_red_flag_labels(symptoms: dict[str, SymptomFinding],
                          knowledge: MedicalKnowledge) -> dict[str, SymptomFinding]:
    """Red flags have no card label in the UI, so name them from the knowledge file."""
    labels = {flag.id: flag.label.en for flag in knowledge.red_flags}
    return {symptom_id: finding.model_copy(update={"label": labels[symptom_id]}) if symptom_id in labels else finding
            for symptom_id, finding in symptoms.items()}


def _features(statuses: dict[str, str], request: AnalyzeRequest) -> dict[str, object]:
    context = request.context
    return {**statuses,
            "age_60_plus": context.age_60_plus,
            "sex": context.sex,
            "contact_with_confirmed": context.contact_with_confirmed}
