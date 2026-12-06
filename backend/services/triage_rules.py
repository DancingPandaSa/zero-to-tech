"""Emergency warning-sign check.

Input:   symptom statuses, knowledge file.
Process: any red flag that is "present" or "uncertain" triggers the emergency level.
         "Uncertain" triggers too: missing a real emergency costs more than an
         unnecessary reminder. "Absent" (negated) does not trigger, but the general
         advice is returned on every response.
         Experiencer and temporality are deliberately NOT used: a family member's or a past
         warning sign still triggers. Changing that is a medical decision (medical-safety.md §4).
Output:  Triage.
"""

from repositories.knowledge_repository import MedicalKnowledge
from schemas.symptoms import Triage, TriageSign

TRIGGERING_STATUSES = ("present", "uncertain")


def evaluate(statuses: dict[str, str], knowledge: MedicalKnowledge) -> Triage:
    matched = [flag for flag in knowledge.red_flags if statuses.get(flag.id) in TRIGGERING_STATUSES]
    general_advice = knowledge.triage.general_advice.en
    general_sources = knowledge.source_refs(knowledge.triage.source_ids)
    if not matched:
        return Triage(level="none", general_advice=general_advice, sources=general_sources)

    signs = [TriageSign(id=flag.id, label=flag.label.en,
                        source_wording=[wording.text for wording in flag.source_wording])
             for flag in matched]
    cited = [wording.source_id for flag in matched for wording in flag.source_wording]
    return Triage(
        level="emergency",
        message=knowledge.triage.emergency_message.en,
        matched_signs=signs,
        general_advice=general_advice,
        sources=knowledge.source_refs(cited + knowledge.triage.source_ids),
    )
