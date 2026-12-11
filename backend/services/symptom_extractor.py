"""Rule-based extraction of symptoms from English text. The only public entry point.

Input:   free text (English).
Process: normalise → split into clauses → match vocabulary (longest term first)
         → status of each mention (services/nlp/status.py)
         → who and when (services/nlp/context.py)
         → duration and temperature (services/nlp/measurements.py)
         → merge repeated mentions of one symptom.
Output:  ExtractionResult. Symptoms that are never mentioned are not included;
         callers treat them as "unknown", never as "absent".

The attributes are independent, as in medspaCy ConText: status is what the sentence says
("present" even for a past fever); experiencer and temporality say whose and when.
Annotation rules: docs/germ-detective/annotation-guidelines-v4.md.
Earlier versions (bilingual v2, v3) are archived in research/extractor_versions/.
"""

from dataclasses import dataclass, field, replace

from services import symptom_lexicon as lex
from services.nlp import context, measurements, status, text
from services.nlp.measurements import FEVER_THRESHOLD_C  # noqa: F401  (part of the public API)

# Bump when rules or vocabulary change; benchmark reports record it with file hashes.
RULES_VERSION = "v4"

# Priority when one symptom is mentioned more than once with different statuses.
_STATUS_PRIORITY = {"present": 3, "uncertain": 2, "absent": 1}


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
    end: int         # offset just after the matched words
    clause: int      # index into the clause spans


@dataclass
class ExtractionResult:
    findings: dict[str, Finding] = field(default_factory=dict)
    duration_days: int | None = None
    measured_temp_c: float | None = None
    unsupported_text: bool = False   # letters from another writing system were not read


def _priority(finding: Finding) -> tuple[int, bool, bool]:
    """Status first; with equal status, the user's own current symptom is the most useful one."""
    return _STATUS_PRIORITY[finding.status], finding.experiencer == "self", finding.temporality == "current"


def _compile_terms():
    pairs = [(term, symptom) for symptom, terms in lex.SYMPTOM_TERMS.items() for term in terms]
    pairs.sort(key=lambda pair: len(pair[0]), reverse=True)  # longest first: "chest pain" before "pain"
    return [(text.term_pattern(term), symptom) for term, symptom in pairs]


_TERMS = _compile_terms()
_NOT_SYMPTOMS = text.compile_cues(lex.NOT_SYMPTOMS)


def _find_mentions(normalized: str, spans: list[tuple[int, int]]) -> list[_Mention]:
    mentions: list[_Mention] = []
    for index, (clause_start, clause_end) in enumerate(spans):
        clause = normalized[clause_start:clause_end]
        searchable = text.mask(clause, _NOT_SYMPTOMS)   # "temperature of 37.2" is not "a temperature"
        consumed: list[tuple[int, int]] = []
        for pattern, symptom in _TERMS:
            for match in pattern.finditer(searchable):
                start, end = match.span()
                anchors = text.anchor_spans(match)
                if any(a_start < used_end and a_end > used_start
                       for a_start, a_end in anchors for used_start, used_end in consumed):
                    continue  # part of a longer term already matched
                # Only the term's own words are used up: a symptom inside a gap still counts.
                consumed.extend(anchors)
                mention_status = status.status_for(clause[:start], text.gap_text(match), clause[end:])
                mentions.append(_Mention(symptom, mention_status, clause[start:end],
                                         clause_start + start, clause_start + end, index))
    return sorted(mentions, key=lambda mention: mention.position)


def _apply_answers(normalized: str, spans: list[tuple[int, int]], mentions: list[_Mention]) -> list[_Mention]:
    """A clause that is only "nah" after a question, or only "maybe", changes the clause before it."""
    changes: dict[int, str] = {}
    for i in range(1, len(spans)):
        separator = normalized[spans[i - 1][1]:spans[i][0]]
        answer = status.answer_status(normalized[spans[i][0]:spans[i][1]], "?" in separator)
        if answer:
            changes[i - 1] = answer
    return [replace(m, status=changes[m.clause]) if m.clause in changes and m.status == "present" else m
            for m in mentions]


def _merge(findings: dict[str, Finding], symptom: str, finding: Finding) -> None:
    current = findings.get(symptom)
    if current is None or _priority(finding) > _priority(current):
        findings[symptom] = finding


def extract(raw_text: str) -> ExtractionResult:
    normalized = text.normalize(raw_text)
    spans = text.clause_spans(normalized)
    mentions = _apply_answers(normalized, spans, _find_mentions(normalized, spans))
    temperature, evidence, position = measurements.extract_temperature(normalized)
    # A measured temperature at or above the WHO threshold is fever even if the word is absent.
    # A lower reading does not prove "no fever", so it never sets "absent".
    # It is merged after the words, so the word stays the evidence when both are there.
    if temperature is not None and temperature >= FEVER_THRESHOLD_C:
        mentions.append(_Mention("fever", "present", evidence, position, position + len(evidence),
                                 text.clause_of(spans, position)))

    times = context.clause_times(normalized, spans, [(m.clause, m.symptom) for m in mentions])
    timeline = context.experiencer_timeline(normalized)
    findings: dict[str, Finding] = {}
    for mention in mentions:
        _merge(findings, mention.symptom, Finding(mention.status, mention.evidence,
                                                  context.experiencer_at(timeline, mention.end),
                                                  times[mention.clause]))
    return ExtractionResult(findings, measurements.extract_duration(normalized), temperature,
                            text.has_unsupported_letters(normalized))
