"""Building blocks of the rule-based symptom extractor (pure Python, no third-party NLP).

text.py          normalise text, compile vocabulary patterns, split clauses, spot non-English text
status.py        present / absent / uncertain: negation, uncertainty, scope, question-and-answer
context.py       who has the symptom (experiencer) and when (temporality)
measurements.py  duration in days and measured temperature

services/symptom_extractor.py puts them together; it is the only public entry point.
"""
