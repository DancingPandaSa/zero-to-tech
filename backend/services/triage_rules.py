"""Emergency warning-sign check.

Input:   symptom statuses, knowledge file, locale.
Process: any red flag that is "present" or "uncertain" triggers the emergency level.
         "Uncertain" triggers too: missing a real emergency costs more than an
         unnecessary reminder. "Absent" (negated) does not trigger, but the general
         advice is returned on every response.
Output:  Triage.
"""

from repositories.knowledge_repository import MedicalKnowledge
from schemas.symptoms import Triage, TriageSign

TRIGGERING_STATUSES = ("present", "uncertain")


def evaluate(statuses: dict[str, str], knowledge: MedicalKnowledge, locale: str) -> Triage:
    matched = [flag for flag in knowledge.red_flags if statuses.get(flag.id) in TRIGGERING_STATUSES]
    general_advice = knowledge.triage.general_advice.get(locale)
    general_sources = knowledge.source_refs(knowledge.triage.source_ids)
    if not matched:
        return Triage(level="none", general_advice=general_advice, sources=general_sources)

    signs = [TriageSign(id=flag.id, label=flag.label.get(locale),
                        source_wording=[wording.text for wording in flag.source_wording])
             for flag in matched]
    cited = [wording.source_id for flag in matched for wording in flag.source_wording]
    return Triage(
        level="emergency",
        message=knowledge.triage.emergency_message.get(locale),
        matched_signs=signs,
        general_advice=general_advice,
        sources=knowledge.source_refs(cited + knowledge.triage.source_ids),
    )
