"""Status of one symptom mention: present, absent or uncertain.

Input:   the clause text before the term (prefix), inside its gaps (gap) and after it (suffix);
         for answers, the text of a following clause.
Process: pseudo-cues are blanked out first ("no relief", "as if"); uncertainty cues win over
         negation (a hedge never becomes "present" or "absent"); a negation cue holds until the
         end of the clause unless an affirmation resets it. A clause that is only an answer or a
         hedge ("Cough? Nah." / "..., maybe.") changes the clause before it.
Output:  "present" | "absent" | "uncertain".
"""

from services import symptom_lexicon as lex
from services.nlp.text import any_match, compile_cues, mask

_NEGATION = compile_cues(lex.NEGATION_CUES)
_GAP_NEGATION = _NEGATION + compile_cues(lex.GAP_ONLY_NEGATION_CUES)
_PSEUDO_NEGATION = compile_cues(lex.PSEUDO_NEGATIONS)
_UNCERTAINTY = compile_cues(lex.UNCERTAINTY_CUES)
_PSEUDO_UNCERTAINTY = compile_cues(lex.PSEUDO_UNCERTAINTY)
_RESET = compile_cues(lex.SCOPE_RESET_CUES)
_STRIP = " \t'\""


def _is_negated(prefix: str) -> bool:
    cue_ends = [m.end() for pattern in _NEGATION for m in pattern.finditer(prefix)]
    if not cue_ends:
        return False
    last_cue_end = max(cue_ends)
    return not any(m.start() >= last_cue_end for pattern in _RESET for m in pattern.finditer(prefix))


def _is_negated_after(suffix: str) -> bool:
    """ "fever no": the rest of the clause is only a negation word."""
    return suffix.strip(_STRIP) in lex.POSTPOSED_NEGATIONS


def status_for(prefix: str, gap: str = "", suffix: str = "") -> str:
    if any_match(_UNCERTAINTY, mask(prefix, _PSEUDO_UNCERTAINTY)) or any_match(_UNCERTAINTY, gap):
        return "uncertain"
    # A negation inside a gapped term counts: "lips are not blue", "nose isn't running".
    negated = (_is_negated(mask(prefix, _PSEUDO_NEGATION)) or any_match(_GAP_NEGATION, gap)
               or _is_negated_after(suffix))
    return "absent" if negated else "present"


def answer_status(clause: str, after_question: bool) -> str | None:
    """The status a short answer or hedge gives to the clause before it, or None.

    "Cough? Nah." → "absent" (only right after a question mark);
    "My throat is sore, maybe." → "uncertain".
    """
    words = clause.strip(_STRIP)
    if after_question and words in lex.NEGATIVE_ANSWERS:
        return "absent"
    if words in lex.HEDGE_TAILS:
        return "uncertain"
    return None
