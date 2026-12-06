"""Numbers in the text: how long the symptoms have lasted and a measured temperature.

Input:   normalised text.
Process: duration — "for two days", "a week", "since yesterday"; the longest span wins
         (closest to onset). Temperature — "38.5", "101F", "temp 39"; Fahrenheit converted;
         readings outside the plausible body range are ignored.
Output:  duration in days or None; (°C, matched words, offset) or (None, None, None).
"""

import re

from services import symptom_lexicon as lex

FEVER_THRESHOLD_C = 38.0          # WHO ILI case definition uses measured fever ≥ 38 °C
PLAUSIBLE_TEMP_C = (34.0, 43.0)   # outside this range the number is not a body temperature
MAX_DURATION_DAYS = 365

_NUMBER = "|".join(sorted((re.escape(word) for word in lex.NUMBER_WORDS), key=len, reverse=True))
_DURATION = re.compile(rf"(?<![a-z])(\d+|{_NUMBER})\s+(day|days|week|weeks)(?![a-z])")
# Relative days count only with an onset word: in "today my temp is 37.5", "today" dates the
# measurement, not the start of the illness.
_RELATIVE_DAYS = [
    (re.compile(r"(?:since|started|began) (?:the day before yesterday)"), 2),
    (re.compile(r"(?:since|started|began) (?:yesterday|last night)"), 1),
    (re.compile(r"(?:since|started|began) (?:this morning|today|tonight)"), 0),
]

_TEMPERATURE = re.compile(r"(\d{2,3}(?:\.\d{1,2})?)\s*(°\s*[cf]|degrees?\s*[cf]?)")
_TEMPERATURE_AFTER_LABEL = re.compile(r"(?:temperature|temp)\D{0,12}?(\d{2,3}(?:\.\d{1,2})?)")


def extract_duration(text: str) -> int | None:
    candidates: list[int] = []
    for match in _DURATION.finditer(text):
        token, unit = match.groups()
        number = int(token) if token.isdigit() else lex.NUMBER_WORDS[token]
        candidates.append(number * (7 if unit.startswith("week") else 1))
    if not candidates:
        for pattern, days in _RELATIVE_DAYS:
            if pattern.search(text):
                candidates.append(days)
                break
    valid = [days for days in candidates if 0 <= days <= MAX_DURATION_DAYS]
    return max(valid) if valid else None


def _to_celsius(value: float, unit: str) -> float:
    if "f" in unit:
        is_fahrenheit = True
    elif "c" in unit:
        is_fahrenheit = False
    else:                       # "101 degrees" or a bare number after "temperature"
        is_fahrenheit = value > 50
    return round((value - 32) * 5 / 9, 1) if is_fahrenheit else value


def extract_temperature(text: str) -> tuple[float | None, str | None, int | None]:
    """(°C, matched words, offset) of the highest plausible reading."""
    readings = [(_to_celsius(float(m.group(1)), m.group(2)), m.group(0), m.start()) for m in _TEMPERATURE.finditer(text)]
    readings += [(_to_celsius(float(m.group(1)), ""), m.group(0), m.start())
                 for m in _TEMPERATURE_AFTER_LABEL.finditer(text)]
    plausible = [r for r in readings if PLAUSIBLE_TEMP_C[0] <= r[0] <= PLAUSIBLE_TEMP_C[1]]
    return max(plausible) if plausible else (None, None, None)
