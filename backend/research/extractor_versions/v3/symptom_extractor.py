"""Rule-based extraction of symptoms, negation, duration and temperature.

Input:   free text in English and/or Chinese.
Process: normalise → split into clauses → match vocabulary (longest term first)
         → decide present / absent / uncertain from cues around the term
         → decide who has it (experiencer) and when (temporality).
Output:  ExtractionResult. Symptoms that are never mentioned are not included;
         callers treat them as "unknown", never as "absent".

The four attributes are independent, as in medspaCy ConText: status is what the sentence
says ("present" even for a past fever), experiencer and temporality say whose and when.
Annotation rules: docs/germ-detective/annotation-guidelines.md.
"""

import re
import unicodedata
from dataclasses import dataclass, field

from services import symptom_lexicon as lex

# Bump when rules or vocabulary change; benchmark reports record it with file hashes.
RULES_VERSION = "v3"

FEVER_THRESHOLD_C = 38.0          # WHO ILI case definition uses measured fever ≥ 38 °C
PLAUSIBLE_TEMP_C = (34.0, 43.0)   # outside this range the number is not a body temperature
MAX_DURATION_DAYS = 365

# Priority when one symptom is mentioned more than once with different statuses.
_STATUS_PRIORITY = {"present": 3, "uncertain": 2, "absent": 1}


def _priority(finding: "Finding") -> tuple[int, bool, bool]:
    """Status first; with equal status, the user's own current symptom is the most useful one."""
    return _STATUS_PRIORITY[finding.status], finding.experiencer == "self", finding.temporality == "current"


@dataclass(frozen=True)
class Finding:
    status: str                   # "present" | "absent" | "uncertain"
    evidence: str                 # the matched words, so the UI can show why
    experiencer: str = "self"     # "self" | "family" | "other"
    temporality: str = "current"  # "current" | "past" | "resolved"


@dataclass(frozen=True)
class _Mention:
    symptom: str
    status: str
    evidence: str
    position: int    # offset in the normalised text
    clause: int      # index into the clause spans


@dataclass
class ExtractionResult:
    findings: dict[str, Finding] = field(default_factory=dict)
    duration_days: int | None = None
    measured_temp_c: float | None = None


def normalize(text: str) -> str:
    """NFKC turns full-width characters into ASCII; curly apostrophes become straight."""
    text = unicodedata.normalize("NFKC", text).lower()
    return text.replace("’", "'").replace("‘", "'")


def _has_cjk(term: str) -> bool:
    return any("一" <= ch <= "鿿" for ch in term)


_GAPS = {  # (english, chinese) gap patterns per marker in the lexicon
    lex.GAP.strip(): (r"(?:\W+[\w']+){0,3}?\W+", r".{0,2}?"),        # up to 3 words / 2 characters
    lex.LONG_GAP.strip(): (r"(?:\W+[\w']+){0,6}?\W+", r".{0,6}?"),   # up to 6 words / 6 characters
}
_GAP_SPLIT = re.compile(r"\s+(" + "|".join(re.escape(marker) for marker in _GAPS) + r")\s+")


def _term_pattern(term: str) -> re.Pattern:
    # English terms need word boundaries ("no" must not match "nose");
    # Chinese has no spaces, so a plain substring is the only option.
    is_cjk = _has_cjk(term)
    pieces = _GAP_SPLIT.split(term)          # [part, marker, part, marker, part, ...]
    body = re.escape(pieces[0])
    for i in range(1, len(pieces), 2):
        gap = _GAPS[pieces[i]][1 if is_cjk else 0]
        body += f"(?P<gap{i // 2}>{gap}){re.escape(pieces[i + 1])}"
    return re.compile(body if is_cjk else rf"(?<![a-z']){body}(?![a-z])")


def _compile_terms() -> list[tuple[re.Pattern, str]]:
    pairs = [(term, symptom) for symptom, terms in lex.SYMPTOM_TERMS.items() for term in terms]
    pairs.sort(key=lambda pair: len(pair[0]), reverse=True)  # longest first: "chest pain" before "pain"
    return [(_term_pattern(term), symptom) for term, symptom in pairs]


def _compile_cues(cues: dict[str, list[str]]) -> list[re.Pattern]:
    return [_term_pattern(cue) for language in cues.values() for cue in language]


_TERM_PATTERNS = _compile_terms()
_NEGATION_PATTERNS = _compile_cues(lex.NEGATION_CUES)
_UNCERTAINTY_PATTERNS = _compile_cues(lex.UNCERTAINTY_CUES)
_RESET_PATTERNS = _compile_cues(lex.SCOPE_RESET_CUES)
_CLAUSE_SPLIT = re.compile(lex.CLAUSE_SEPARATORS)


def _is_negated(prefix: str) -> bool:
    if prefix.rstrip().endswith(lex.ADJACENT_ONLY_NEGATION_ZH):
        return True
    cue_ends = [m.end() for pattern in _NEGATION_PATTERNS for m in pattern.finditer(prefix)]
    if not cue_ends:
        return False
    last_cue_end = max(cue_ends)
    reset_after_cue = any(m.start() >= last_cue_end
                          for pattern in _RESET_PATTERNS for m in pattern.finditer(prefix))
    return not reset_after_cue


def _is_negated_gap(gap: str) -> bool:
    """A negation between the parts of a gapped term: "lips are not blue", "喉嚨不痛"."""
    return bool(gap) and (lex.ADJACENT_ONLY_NEGATION_ZH in gap
                          or any(pattern.search(gap) for pattern in _NEGATION_PATTERNS))


def _is_negated_after(suffix: str) -> bool:
    """ "fever no" / "發燒沒有": the rest of the clause is only a negation word."""
    return suffix.strip(" \t'\"") in lex.POSTPOSED_NEGATIONS


def _status_for(prefix: str, gap: str = "", suffix: str = "") -> str:
    if any(pattern.search(prefix) or pattern.search(gap) for pattern in _UNCERTAINTY_PATTERNS):
        return "uncertain"
    negated = _is_negated(prefix) or _is_negated_gap(gap) or _is_negated_after(suffix)
    return "absent" if negated else "present"


def _merge(findings: dict[str, Finding], symptom: str, finding: Finding) -> None:
    current = findings.get(symptom)
    if current is None or _priority(finding) > _priority(current):
        findings[symptom] = finding


def _anchor_spans(match: re.Match) -> list[tuple[int, int]]:
    """The matched term minus its gaps."""
    spans, position = [], match.start()
    gaps = sorted(match.span(name) for name, text in match.groupdict().items() if text)
    for gap_start, gap_end in gaps:
        spans.append((position, gap_start))
        position = gap_end
    spans.append((position, match.end()))
    return [(a, b) for a, b in spans if b > a]


def _clause_spans(text: str) -> list[tuple[int, int]]:
    spans, start = [], 0
    for separator in _CLAUSE_SPLIT.finditer(text):
        spans.append((start, separator.start()))
        start = separator.end()
    spans.append((start, len(text)))
    return spans


def _clause_of(spans: list[tuple[int, int]], position: int) -> int:
    return next((i for i, (start, end) in enumerate(spans) if start <= position <= end), len(spans) - 1)


def _find_mentions(text: str, spans: list[tuple[int, int]]) -> list[_Mention]:
    mentions: list[_Mention] = []
    for index, (clause_start, clause_end) in enumerate(spans):
        clause = text[clause_start:clause_end]
        consumed: list[tuple[int, int]] = []
        for pattern, symptom in _TERM_PATTERNS:
            for match in pattern.finditer(clause):
                start, end = match.span()
                anchors = _anchor_spans(match)
                if any(a_start < used_end and a_end > used_start
                       for a_start, a_end in anchors for used_start, used_end in consumed):
                    continue  # part of a longer term already matched
                # Only the term's own words are used up: a symptom inside a gap still counts
                # ("好了兩天之後咳嗽又回來" → cough and symptoms_return).
                consumed.extend(anchors)
                gap = "".join(part for part in match.groupdict().values() if part)
                status = _status_for(clause[:start], gap, clause[end:])
                mentions.append(_Mention(symptom, status, match.group(), clause_start + start, index))
    return sorted(mentions, key=lambda mention: mention.position)


# ----- experiencer: who has the symptom ------------------------------------

def _compile_people() -> list[tuple[re.Pattern, str]]:
    pairs = [(cue, role) for role, languages in lex.EXPERIENCER_CUES.items()
             for cues in languages.values() for cue in cues]
    pairs += [(cue, "pronoun") for cues in lex.PRONOUNS.values() for cue in cues]
    pairs.sort(key=lambda pair: len(pair[0]), reverse=True)  # "my son" before "my"
    return [(_term_pattern(cue), role) for cue, role in pairs]


_PEOPLE_PATTERNS = _compile_people()


def _inside_non_pronoun_word(text: str, match: re.Match) -> bool:
    """他 in 其他 ("other") is not a person."""
    for word in lex.NOT_PRONOUN_ZH:
        offset = word.find(match.group())
        start = match.start() - offset
        if offset >= 0 and start >= 0 and text.startswith(word, start):
            return True
    return False


def _experiencer_timeline(text: str) -> list[tuple[int, str]]:
    """Every person mentioned, in reading order, with he/she resolved to whom they point back to."""
    found: list[tuple[int, str]] = []
    used: list[tuple[int, int]] = []
    for pattern, role in _PEOPLE_PATTERNS:
        for match in pattern.finditer(text):
            if any(match.start() < end and match.end() > start for start, end in used):
                continue
            if role == "pronoun" and _inside_non_pronoun_word(text, match):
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


def _experiencer_at(timeline: list[tuple[int, str]], position: int) -> str:
    """The closest person mentioned before the symptom; nobody → the user."""
    role = "self"
    for start, person in timeline:
        if start >= position:
            break
        role = person
    return role


# ----- temporality: when ---------------------------------------------------

_RESOLVED_PATTERNS = _compile_cues(lex.RESOLVED_CUES)
_CURRENT_PATTERNS = _compile_cues(lex.CURRENT_CUES)
_PAST_PATTERNS = _compile_cues(lex.PAST_CUES)
_ONSET_BEFORE_EN = re.compile(r"(?<![a-z])(?:" + "|".join(lex.ONSET_BEFORE["en"]) + r")(?:\s+[\w']+)?\s+$")
_ONSET_BEFORE_ZH = re.compile("(?:" + "|".join(lex.ONSET_BEFORE["zh"]) + ")$")


def _is_onset(clause: str, match: re.Match) -> bool:
    """ "since last week" / "上禮拜開始": the symptom started then and is still going on."""
    before = clause[:match.start()]
    after = clause[match.end():match.end() + 3]
    return bool(_ONSET_BEFORE_EN.search(before) or _ONSET_BEFORE_ZH.search(before.rstrip())
                or any(cue in after for cue in lex.ONSET_AFTER_ZH))


def _time_cue(clause: str) -> str | None:
    for phrase in lex.NOT_RESOLVED_ZH:
        clause = clause.replace(phrase, " " * len(phrase))
    if any(pattern.search(clause) for pattern in _RESOLVED_PATTERNS):
        return "resolved"
    if any(not _is_onset(clause, match) for pattern in _PAST_PATTERNS for match in pattern.finditer(clause)):
        return "past"
    if any(pattern.search(clause) for pattern in _CURRENT_PATTERNS):
        return "current"
    return None


def _clause_times(text: str, spans: list[tuple[int, int]], mentions: list[_Mention]) -> list[str]:
    cues = [_time_cue(text[start:end]) for start, end in spans]
    has_mention = [False] * len(spans)
    has_return = [False] * len(spans)
    for mention in mentions:
        has_mention[mention.clause] = True
        has_return[mention.clause] |= mention.symptom == "symptoms_return"
    times = [cue if cue and has_mention[i] else "current" for i, cue in enumerate(cues)]
    # (an explicit "current" cue only matters as a blocker below)
    # A clause that only says when applies to its neighbour: "fever yesterday, now gone" (back),
    # "last year, I had ..." (forward).
    for i, cue in enumerate(cues):
        if cue in ("resolved", "past") and not has_mention[i]:
            j = i - 1 if cue == "resolved" else i + 1
            if 0 <= j < len(spans) and has_mention[j] and cues[j] is None:
                times[j] = cue
    # Symptoms that came back are current, even next to "好了" / "felt better".
    return ["current" if has_return[i] else time for i, time in enumerate(times)]


# ----- duration -------------------------------------------------------------

_EN_NUMBER = "|".join(sorted((re.escape(word) for word in lex.NUMBER_WORDS_EN), key=len, reverse=True))
_EN_DURATION = re.compile(rf"(?<![a-z])(\d+|{_EN_NUMBER})\s+(day|days|week|weeks)(?![a-z])")
_ZH_DURATION = re.compile(r"(\d+|[一二兩两三四五六七八九十]+)\s*(?:天|日|個?星期|个?星期|個?禮拜|个?礼拜|週|周)")
_ZH_WEEK_UNITS = ("星期", "禮拜", "礼拜", "週", "周")
# Relative days count only with an onset word ("since", "started", 開始):
# in "今天體溫37.5", 今天 dates the measurement, not the start of the illness.
_RELATIVE_DAYS = [
    (re.compile(r"(?:since|started|began) (?:the day before yesterday)"), 2),
    (re.compile(r"(?:since|started|began) (?:yesterday|last night)"), 1),
    (re.compile(r"(?:since|started|began) (?:this morning|today|tonight)"), 0),
    (re.compile(r"前天(?:開始|开始|起)"), 2),
    (re.compile(r"(?:昨天|昨晚)(?:開始|开始|起)"), 1),
    (re.compile(r"(?:今天早上|今天|今早)(?:開始|开始|起)"), 0),
]


def _zh_number(token: str) -> int | None:
    if token.isdigit():
        return int(token)
    if token == "十":
        return 10
    if token.startswith("十"):                       # 十四 → 14
        return 10 + lex.NUMBER_CHARS_ZH.get(token[1:], 0)
    if len(token) == 1:
        return lex.NUMBER_CHARS_ZH.get(token)
    if len(token) == 2 and token.endswith("十"):     # 二十 → 20
        return lex.NUMBER_CHARS_ZH[token[0]] * 10
    return None


def _extract_duration(text: str) -> int | None:
    candidates: list[int] = []
    for match in _EN_DURATION.finditer(text):
        token, unit = match.groups()
        number = int(token) if token.isdigit() else lex.NUMBER_WORDS_EN[token]
        candidates.append(number * (7 if unit.startswith("week") else 1))
    for match in _ZH_DURATION.finditer(text):
        number = _zh_number(match.group(1))
        if number is not None:
            is_week = any(unit in match.group(0) for unit in _ZH_WEEK_UNITS)
            candidates.append(number * (7 if is_week else 1))
    if not candidates:
        for pattern, days in _RELATIVE_DAYS:
            if pattern.search(text):
                candidates.append(days)
                break
    valid = [days for days in candidates if 0 <= days <= MAX_DURATION_DAYS]
    return max(valid) if valid else None  # the longest span is closest to symptom onset


# ----- temperature ----------------------------------------------------------

_TEMPERATURE = re.compile(r"(\d{2,3}(?:\.\d{1,2})?)\s*(°\s*[cf]|℃|℉|degrees?\s*[cf]?|度)")
_TEMPERATURE_AFTER_LABEL = re.compile(r"(?:temperature|temp|體溫|体温)\D{0,12}?(\d{2,3}(?:\.\d{1,2})?)")


def _to_celsius(value: float, unit: str) -> float:
    if "f" in unit or "℉" in unit:
        is_fahrenheit = True
    elif "c" in unit or "℃" in unit or "度" in unit:
        is_fahrenheit = False
    else:                       # "101 degrees" or a bare number after "temperature"
        is_fahrenheit = value > 50
    return round((value - 32) * 5 / 9, 1) if is_fahrenheit else value


def _extract_temperature(text: str) -> tuple[float | None, str | None, int | None]:
    """(°C, matched words, offset) of the highest plausible reading."""
    readings = [(_to_celsius(float(m.group(1)), m.group(2)), m.group(0), m.start()) for m in _TEMPERATURE.finditer(text)]
    readings += [(_to_celsius(float(m.group(1)), ""), m.group(0), m.start())
                 for m in _TEMPERATURE_AFTER_LABEL.finditer(text)]
    plausible = [r for r in readings if PLAUSIBLE_TEMP_C[0] <= r[0] <= PLAUSIBLE_TEMP_C[1]]
    return max(plausible) if plausible else (None, None, None)


# ----- public API -----------------------------------------------------------

def extract(text: str) -> ExtractionResult:
    normalized = normalize(text)
    spans = _clause_spans(normalized)
    mentions = _find_mentions(normalized, spans)
    temperature, evidence, position = _extract_temperature(normalized)
    # A measured temperature at or above the WHO threshold is fever even if the word is absent.
    # A lower reading does not prove "no fever", so it never sets "absent".
    # It is merged after the words, so the word stays the evidence when both are there.
    if temperature is not None and temperature >= FEVER_THRESHOLD_C:
        mentions.append(_Mention("fever", "present", evidence, position, _clause_of(spans, position)))

    times = _clause_times(normalized, spans, mentions)
    timeline = _experiencer_timeline(normalized)
    findings: dict[str, Finding] = {}
    for mention in mentions:
        _merge(findings, mention.symptom, Finding(mention.status, mention.evidence,
                                                  _experiencer_at(timeline, mention.position),
                                                  times[mention.clause]))
    return ExtractionResult(findings, _extract_duration(normalized), temperature)
