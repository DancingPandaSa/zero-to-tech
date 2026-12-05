"""Choose which questions to ask when information is missing.

Only "unknown" items are asked. "Uncertain" (including a "Not sure" answer) is
never asked again, so the conversation always ends.
"""

from schemas.symptoms import FollowUpQuestion
from services import ui_text

MAX_QUESTIONS_PER_ROUND = 3
DURATION_ID = "duration_days"

# (id, reason) in priority order. The red-flag question comes first.
FOLLOW_UP_ORDER = (
    ("trouble_breathing", "red_flag"),
    ("fever", "core_symptom"),
    ("cough", "core_symptom"),
    (DURATION_ID, "duration"),
    ("sore_throat", "core_symptom"),
)

# Asked only once the user has described at least one symptom.
_NEEDS_A_SYMPTOM = {"trouble_breathing", DURATION_ID}


def next_questions(statuses: dict[str, str], duration_days: int | None,
                   triage_level: str, locale: str) -> list[FollowUpQuestion]:
    if triage_level == "emergency":
        return []  # the user should seek care, not answer more questions
    has_symptom = any(status == "present" for status in statuses.values())

    questions: list[FollowUpQuestion] = []
    for item_id, reason in FOLLOW_UP_ORDER:
        if item_id in _NEEDS_A_SYMPTOM and not has_symptom:
            continue
        is_missing = duration_days is None if item_id == DURATION_ID else statuses.get(item_id) == "unknown"
        if not is_missing:
            continue
        is_number = item_id == DURATION_ID
        questions.append(FollowUpQuestion(
            id=item_id,
            kind="number" if is_number else "yes_no_unsure",
            text=ui_text.localized(ui_text.QUESTIONS[item_id], locale),
            options=[] if is_number else ["yes", "no", "not_sure"],
            reason=reason,
        ))
        if len(questions) == MAX_QUESTIONS_PER_ROUND:
            break
    return questions
