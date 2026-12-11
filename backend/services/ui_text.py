"""User-facing interface text (English only).

Medical statements live in data/medical_knowledge.json with their sources;
this module holds only interface wording. Safety rules: docs/germ-detective/medical-safety.md.
Never add wording that reassures ("you are safe", "no emergency"): docs/germ-detective/forbidden-copy.json.
"""

QUESTIONS = {
    "trouble_breathing": "Are you having any trouble breathing?",
    "fever": "Do you have a fever?",
    "cough": "Do you have a cough?",
    "sore_throat": "Do you have a sore throat?",
    "duration_days": "How many days have you had these symptoms?",
}

# The first four are the safety notice: always shown, never collapsed (medical-safety.md §2).
# frontend/components/germ-detective/copy.js holds the same four lines for the page
# before the first analysis; tests on both sides check the key phrases.
SAFETY_NOTICE = [
    "This tool can miss important symptoms, including emergency warning signs.",
    "It cannot reliably tell how urgent your situation is.",
    "Seeing no warning here does not rule out a serious condition. "
    "If you feel very unwell or are worried, contact a medical provider.",
    "It is for education and research only. It does not diagnose illness or replace a medical provider.",
]

LIMITATIONS = SAFETY_NOTICE + [
    "Symptoms are read by simple English word rules, which can make mistakes. "
    "Check the detected symptoms and correct them if needed.",
    "Symptoms alone cannot reliably tell COVID-19 and influenza apart.",
    "No model in this project has been validated well enough to estimate your chance of infection, "
    "so no percentages are shown.",
]

DISCLAIMER = "Educational project. Not a diagnosis and not medical advice."

# Shown when the message contains letters from another writing system (for example Chinese).
# The extractor reads English only, so those words were not checked for warning signs.
UNSUPPORTED_LANGUAGE_NOTICE = (
    "Germ Detective reads English only. Part of your message is in another language, so it was "
    "not checked for symptoms or warning signs. Please describe your symptoms in English, "
    "or use the symptom cards."
)
