"""Turn knowledge-file entries into localized, sourced API items.

Test information is general and shown in a fixed order. Choosing tests for a
particular person would be a clinical rule; none is defined, so none is applied.
"""

from repositories.knowledge_repository import MedicalKnowledge
from schemas.symptoms import PreventionTip, DiagnosticTestInfo


def _wording_and_sources(knowledge: MedicalKnowledge, entry):
    wording = [item.text for item in entry.source_wording]
    sources = knowledge.source_refs(item.source_id for item in entry.source_wording)
    return wording, sources


def list_tests(knowledge: MedicalKnowledge, locale: str) -> list[DiagnosticTestInfo]:
    items = []
    for entry in knowledge.tests:
        wording, sources = _wording_and_sources(knowledge, entry)
        items.append(DiagnosticTestInfo(
            id=entry.id, icon=entry.icon, title=entry.title.get(locale), purpose=entry.purpose.get(locale),
            timing=entry.timing.get(locale), limitations=entry.limitations.get(locale),
            source_wording=wording, sources=sources))
    return items


def list_prevention(knowledge: MedicalKnowledge, locale: str) -> list[PreventionTip]:
    items = []
    for entry in knowledge.prevention:
        wording, sources = _wording_and_sources(knowledge, entry)
        items.append(PreventionTip(id=entry.id, icon=entry.icon, title=entry.title.get(locale),
                                   text=entry.text.get(locale), source_wording=wording, sources=sources))
    return items
