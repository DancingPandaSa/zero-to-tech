"""Text helpers shared by the extractor modules.

Input:   raw user text, or vocabulary terms from services/symptom_lexicon.py.
Process: normalise; turn terms into regular expressions; split text into clauses.
Output:  normalised strings, compiled patterns, clause spans.
"""

import re
import unicodedata

from services import symptom_lexicon as lex

_GAPS = {  # gap marker in the lexicon → how many words it may skip
    lex.GAP.strip(): r"(?:\W+[\w']+){0,3}?\W+",
    lex.LONG_GAP.strip(): r"(?:\W+[\w']+){0,6}?\W+",
}
_GAP_SPLIT = re.compile(r"\s+(" + "|".join(re.escape(marker) for marker in _GAPS) + r")\s+")
_CLAUSE_SPLIT = re.compile(lex.CLAUSE_SEPARATORS)
# "cant" → "can't", "im" → "i'm": people often skip the apostrophe, and the cues need it.
_BARE_CONTRACTION = re.compile(r"\b(can|don|won|haven|hasn|doesn|didn|isn|aren|wasn|weren|wouldn|couldn)t\b")
_BARE_PRONOUN = re.compile(r"\b(i)(m|ve)\b")
# Latin letters (with accents) end at U+024F; letters beyond that are another writing system.
_LAST_LATIN_LETTER = "ɏ"


def normalize(text: str) -> str:
    """NFKC turns full-width characters into ASCII; curly apostrophes become straight;
    apostrophe-less contractions get their apostrophe back."""
    text = unicodedata.normalize("NFKC", text).lower()
    text = text.replace("’", "'").replace("‘", "'")
    text = _BARE_CONTRACTION.sub(r"\1't", text)
    return _BARE_PRONOUN.sub(r"\1'\2", text)


def has_unsupported_letters(text: str) -> bool:
    """True when the text contains letters the English rules cannot read (Chinese, Cyrillic, ...)."""
    return any(ch > _LAST_LATIN_LETTER and ch.isalpha() for ch in text)


def term_pattern(term: str) -> re.Pattern:
    """A vocabulary term as a regex with word boundaries ("no" must not match "nose").

    Gap markers become named groups gap0, gap1, ... so callers can inspect what was skipped.
    A term starting with an apostrophe ("'s gone") may follow a letter directly.
    A space in a term also matches a hyphen or several spaces ("stuffed up" = "stuffed-up").
    """
    pieces = _GAP_SPLIT.split(term)          # [part, marker, part, marker, part, ...]
    body = _words(pieces[0])
    for i in range(1, len(pieces), 2):
        body += f"(?P<gap{i // 2}>{_GAPS[pieces[i]]}){_words(pieces[i + 1])}"
    start = "" if term.startswith("'") else r"(?<![a-z'])"
    return re.compile(rf"{start}{body}(?![a-z])")


def _words(piece: str) -> str:
    return r"[\s-]+".join(re.escape(word) for word in piece.split(" "))


def compile_cues(cues: list[str]) -> list[re.Pattern]:
    return [term_pattern(cue) for cue in cues]


def any_match(patterns: list[re.Pattern], text: str) -> bool:
    return any(pattern.search(text) for pattern in patterns)


def mask(text: str, phrases: list[re.Pattern]) -> str:
    """Blank out phrases (same length, so offsets stay valid) before looking for cues inside them."""
    for pattern in phrases:
        text = pattern.sub(lambda match: " " * len(match.group()), text)
    return text


def anchor_spans(match: re.Match) -> list[tuple[int, int]]:
    """The matched term minus its gaps."""
    spans, position = [], match.start()
    gaps = sorted(match.span(name) for name, text in match.groupdict().items() if text)
    for gap_start, gap_end in gaps:
        spans.append((position, gap_start))
        position = gap_end
    spans.append((position, match.end()))
    return [(a, b) for a, b in spans if b > a]


def gap_text(match: re.Match) -> str:
    return "".join(part for part in match.groupdict().values() if part)


def clause_spans(text: str) -> list[tuple[int, int]]:
    spans, start = [], 0
    for separator in _CLAUSE_SPLIT.finditer(text):
        spans.append((start, separator.start()))
        start = separator.end()
    spans.append((start, len(text)))
    return spans


def clause_of(spans: list[tuple[int, int]], position: int) -> int:
    return next((i for i, (start, end) in enumerate(spans) if start <= position <= end), len(spans) - 1)
