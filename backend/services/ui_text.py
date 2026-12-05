"""User-facing text in English and Traditional Chinese.

Medical statements live in data/medical_knowledge.json with their sources;
this module holds only interface wording.
"""

QUESTIONS = {
    "trouble_breathing": {"en": "Are you having any trouble breathing?",
                          "zh-TW": "你現在有呼吸困難的情況嗎？"},
    "fever": {"en": "Do you have a fever?", "zh-TW": "你有發燒嗎？"},
    "cough": {"en": "Do you have a cough?", "zh-TW": "你有咳嗽嗎？"},
    "sore_throat": {"en": "Do you have a sore throat?", "zh-TW": "你有喉嚨痛嗎？"},
    "duration_days": {"en": "How many days have you had these symptoms?",
                      "zh-TW": "這些症狀持續幾天了？"},
}

LIMITATIONS = {
    "en": [
        "Germ Detective is an educational project. It does not diagnose illness or replace a medical provider.",
        "Symptoms are read by simple word rules, which can make mistakes. Check the clues and correct them if needed.",
        "Symptoms alone cannot reliably tell COVID-19 and influenza apart.",
        "No model in this project has been validated well enough to estimate your chance of infection, "
        "so no percentages are shown.",
    ],
    "zh-TW": [
        "Germ Detective 是教育用途的專案，不能診斷疾病，也不能取代醫療人員。",
        "症狀是用簡單的文字規則判讀，可能會出錯。請檢查擷取到的線索，必要時更正。",
        "光靠症狀無法可靠地區分 COVID-19 和流感。",
        "本專案目前沒有任何模型經過足夠的驗證，可以估計你的感染機率，所以不顯示百分比。",
    ],
}

DISCLAIMER = {
    "en": "Educational project. Not a diagnosis and not medical advice.",
    "zh-TW": "教育用途專案，不是診斷，也不是醫療建議。",
}


def localized(table: dict[str, str], locale: str) -> str:
    return table.get(locale, table["en"])
