"""Who has a symptom (experiencer) and when (temporality).

Both are independent of status, as in medspaCy ConText: "I had a fever last month" is
status present, temporality past. Definitions: docs/germ-detective/annotation-guidelines-v4.md.

Experiencer
  Input:   normalised text.
  Process: list every person mentioned in reading order (time phrases such as "as a toddler"
           are not people); he/she point back to the last family member or other person.
           A symptom belongs to the closest person before the END of its phrase, so a person
           inside the phrase counts ("we can't wake her" → her).
  Output:  "self" | "family" | "other" per text position.

Temporality
  Input:   normalised text, clause spans, which clauses mention which symptoms.
  Process: phrases that only look like cues are blanked ("hasn't stopped", "gone purple");
           a time cue in the clause decides (resolved > past > explicit current); a clause
           that only says when applies to its neighbour; returning symptoms are current.
  Output:  "current" | "past" | "resolved" per clause.
"""

import re

from services import symptom_lexicon as lex
from services.nlp.text import any_match, compile_cues, mask, term_pattern

# ----- experiencer ------------------------------------------------------------


def _compile_people() -> list[tuple[re.Pattern, str]]:
    pairs = [(cue, role) for role, cues in lex.EXPERIENCER_CUES.items() for cue in cues]
    pairs += [(cue, "pronoun") for cue in lex.PRONOUNS]
    pairs.sort(key=lambda pair: len(pair[0]), reverse=True)  # "my son" before "my"
    return [(term_pattern(cue), role) for cue, role in pairs]


_PEOPLE = _compile_people()
_PAST = compile_cues(lex.PAST_CUES)
_PAST_YEAR = re.compile(lex.PAST_YEAR)


def experiencer_timeline(text: str) -> list[tuple[int, str]]:
    """Every person mentioned, in reading order, with he/she resolved to whom they point back to."""
    text = mask(text, _PAST)    # "as a toddler" is a time, not a person
    found: list[tuple[int, str]] = []
    used: list[tuple[int, int]] = []
    for pattern, role in _PEOPLE:
        for match in pattern.finditer(text):
            if any(match.start() < end and match.end() > start for start, end in used):
                continue
            used.append(match.span())
            found.append((match.start(), role))
    timeline, last_person = [], None
    for start, role in sorted(found):
        if role == "pronoun":
            role = last_person or "other"
        elif role != "self":
            last_person = role
        timeline.append((start, role))
    return timeline


def experiencer_at(timeline: list[tuple[int, str]], end: int) -> str:
    """The closest person mentioned before the end of the symptom phrase; nobody → the user."""
    role = "self"
    for start, person in timeline:
        if start >= end:
            break
        role = person
    return role


# ----- temporality ------------------------------------------------------------

_RESOLVED = compile_cues(lex.RESOLVED_CUES)
_NOT_RESOLVED = compile_cues(lex.NOT_RESOLVED)
_CURRENT = compile_cues(lex.CURRENT_CUES)
_ONSET_BEFORE = re.compile(r"(?<![a-z])(?:" + "|".join(lex.ONSET_BEFORE) + r")(?:\s+[\w']+)?\s+$")


def _is_onset(clause: str, match: re.Match) -> bool:
    """ "since last week": the symptom started then and is still going on."""
    return bool(_ONSET_BEFORE.search(clause[:match.start()]))


def time_cue(clause: str) -> str | None:
    if any_match(_RESOLVED, mask(clause, _NOT_RESOLVED)):
        return "resolved"
    if any(not _is_onset(clause, match) for pattern in [*_PAST, _PAST_YEAR] for match in pattern.finditer(clause)):
        return "past"
    if any_match(_CURRENT, clause):
        return "current"
    return None


def clause_times(text: str, spans: list[tuple[int, int]], mentions: list[tuple[int, str]]) -> list[str]:
    """`mentions` is (clause index, symptom id) for every symptom found."""
    cues = [time_cue(text[start:end]) for start, end in spans]
    has_mention = [False] * len(spans)
    has_return = [False] * len(spans)
    for clause, symptom in mentions:
        has_mention[clause] = True
        has_return[clause] |= symptom == "symptoms_return"
    times = [cue if cue and has_mention[i] else "current" for i, cue in enumerate(cues)]
    # (an explicit "current" cue only matters as a blocker below)
    # A clause that only says when applies to its neighbour: "fever yesterday, now gone" (back),
    # "last year, I had ..." (forward).
    for i, cue in enumerate(cues):
        if cue in ("resolved", "past") and not has_mention[i]:
            j = i - 1 if cue == "resolved" else i + 1
            if 0 <= j < len(spans) and has_mention[j] and cues[j] is None:
                times[j] = cue
    # Symptoms that came back are current, even next to "felt better".
    return ["current" if has_return[i] else time for i, time in enumerate(times)]
