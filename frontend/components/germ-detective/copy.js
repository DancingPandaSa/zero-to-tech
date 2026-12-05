// Interface text for Germ Detective (English / Traditional Chinese).
// Medical statements come from the backend knowledge file with their sources, not from here.

export const SYMPTOM_CARDS = [
    { id: "fever", icon: "🌡️", en: "Fever", zh: "發燒" },
    { id: "cough", icon: "😮‍💨", en: "Cough", zh: "咳嗽" },
    { id: "sore_throat", icon: "🫢", en: "Sore throat", zh: "喉嚨痛" },
    { id: "fatigue", icon: "😴", en: "Fatigue", zh: "疲勞" },
    { id: "runny_nose", icon: "🤧", en: "Runny nose", zh: "流鼻水" },
    { id: "muscle_pain", icon: "💪", en: "Muscle pain", zh: "肌肉痠痛" },
    { id: "headache", icon: "🤕", en: "Headache", zh: "頭痛" },
    { id: "shortness_of_breath", icon: "🫁", en: "Short of breath", zh: "呼吸急促" }
];

export const VIRUSES = [
    { id: "covid_19", mascot: "covy", en: "COVID-19", zh: "COVID-19", nickname: "Covy" },
    { id: "influenza_a", mascot: "fluffyA", en: "Influenza A", zh: "A 型流感", nickname: "Fluffy A" },
    { id: "influenza_b", mascot: "fluffyB", en: "Influenza B", zh: "B 型流感", nickname: "Fluffy B" }
];

export const TEST_ICONS = { antigen: "🧪", rapid: "⏱️", pcr: "🧬", multiplex: "🔬" };
export const PREVENTION_ICONS = {
    vaccine: "💉", soap: "🧼", tissue: "🤧", sponge: "🧽", window: "🪟", home: "🏠", mask: "😷"
};

const TEXT = {
    en: {
        title: "Germ Detective",
        tagline: "Every symptom is a clue!",
        badge: "Educational · Not a diagnosis",
        languageLabel: "Language",
        inputHeading: "Tell me your clues",
        inputLabel: "Describe how you feel",
        inputPlaceholder: "e.g. I have a fever and cough for two days.",
        examplesLabel: "Try an example:",
        examples: ["I have a fever, cough and headache.", "I have a sore throat but no fever.",
            "我最近兩天有發燒、咳嗽和肌肉痠痛。"],
        cardsLabel: "Or tap the symptom cards (tap again to change):",
        cardState: { yes: "Yes", no: "No", not_sure: "Not sure", unset: "—" },
        investigate: "Investigate!",
        investigating: "Searching for clues…",
        startOver: "Start over",
        questionsHeading: "The detective has a few questions",
        answers: { yes: "Yes", no: "No", not_sure: "Not sure" },
        daysLabel: "Number of days",
        continue: "Continue investigating",
        skip: "Skip and show results",
        cluesHeading: "Clues found",
        cluesHint: "Tap a clue if the detective got it wrong, then investigate again.",
        noClues: "No clues found yet. Try describing your symptoms or tapping the cards.",
        status: { present: "Yes", absent: "No", uncertain: "Not sure", unknown: "Not mentioned" },
        readFrom: "read from",
        fromAnswer: "from your answer",
        duration: (days) => `Duration: ${days} day${days === 1 ? "" : "s"}`,
        temperature: (c) => `Measured temperature: ${c} °C`,
        update: "Update investigation",
        suspectsHeading: "Suspects lineup",
        notAvailable: "Not available",
        reasons: {
            no_validated_model: "No validated model for this virus yet.",
            missing_features: "Need more clues to run the model.",
            insufficient_data: "Need more clues to run the model."
        },
        whyNoPercent: "Why is there no percentage?",
        whyNoPercentBody: [
            "We looked for open-source models that predict COVID-19 or influenza from symptoms. None met our bar: matching today's population, independent validation, a calibration check and a licence that allows use.",
            "So Germ Detective shows no percentage rather than a made-up one. An empty value means \"no result\", not \"zero chance\"."
        ],
        modelEstimate: "Model estimate",
        triageHeading: "Get medical help now",
        triageSigns: "Warning signs you described:",
        whenToGetHelp: "When to get help right away",
        testsHeading: "Test Explorer",
        testsIntro: "Tests you could talk about with a clinician. Tap a card to learn more.",
        purpose: "What it does",
        timing: "When it is used",
        limitations: "Keep in mind",
        preventionHeading: "Germ-fighting tips",
        sources: "Sources",
        sourceQuote: "Source wording",
        limitationsHeading: "Limitations",
        loadingKnowledge: "Loading information…",
        knowledgeError: "This information could not be loaded.",
        errorHeading: "Oops! The detective tripped over a beaker.",
        errorCode: "Error code",
        requestId: "Request ID",
        retry: "Try again",
        announceResult: (count) => `Investigation complete. ${count} clue${count === 1 ? "" : "s"} found.`,
        announceQuestions: (count) => `The detective has ${count} question${count === 1 ? "" : "s"}.`,
        translationNote: null
    },
    "zh-TW": {
        title: "Germ Detective 病菌偵探",
        tagline: "每個症狀都是線索！",
        badge: "教育用途 · 不是診斷",
        languageLabel: "語言",
        inputHeading: "告訴我你的線索",
        inputLabel: "描述你的感覺",
        inputPlaceholder: "例如：我最近兩天有發燒和咳嗽。",
        examplesLabel: "試試範例：",
        examples: ["我最近兩天有發燒、咳嗽和肌肉痠痛。", "喉嚨痛，但是沒有發燒。", "I have a fever, cough and headache."],
        cardsLabel: "或點選症狀卡片（再點一次可以切換）：",
        cardState: { yes: "有", no: "沒有", not_sure: "不確定", unset: "—" },
        investigate: "開始調查！",
        investigating: "正在尋找線索…",
        startOver: "重新開始",
        questionsHeading: "偵探還有幾個問題",
        answers: { yes: "有", no: "沒有", not_sure: "不確定" },
        daysLabel: "天數",
        continue: "繼續調查",
        skip: "略過，直接看結果",
        cluesHeading: "找到的線索",
        cluesHint: "如果偵探讀錯了，點一下線索更正，再重新調查。",
        noClues: "還沒有找到線索。試著描述你的症狀，或點選症狀卡片。",
        status: { present: "有", absent: "沒有", uncertain: "不確定", unknown: "沒有提到" },
        readFrom: "讀自",
        fromAnswer: "來自你的回答",
        duration: (days) => `持續時間：${days} 天`,
        temperature: (c) => `量測體溫：${c} °C`,
        update: "更新調查",
        suspectsHeading: "嫌疑犯列隊",
        notAvailable: "無法提供",
        reasons: {
            no_validated_model: "這個病毒目前沒有經過驗證的模型。",
            missing_features: "需要更多線索才能執行模型。",
            insufficient_data: "需要更多線索才能執行模型。"
        },
        whyNoPercent: "為什麼沒有百分比？",
        whyNoPercentBody: [
            "我們搜尋了用症狀預測 COVID-19 或流感的開源模型，沒有一個符合我們的標準：適用現在的族群、有獨立驗證、有校準評估，而且授權允許使用。",
            "所以 Germ Detective 不顯示百分比，而不是編一個數字給你。空白代表「沒有結果」，不代表「機率為零」。"
        ],
        modelEstimate: "模型估計",
        triageHeading: "請立即就醫",
        triageSigns: "你描述的警訊：",
        whenToGetHelp: "什麼時候應該立即就醫",
        testsHeading: "檢驗探索",
        testsIntro: "可以和醫療人員討論的檢驗。點卡片看更多。",
        purpose: "用途",
        timing: "使用時機",
        limitations: "注意事項",
        preventionHeading: "對抗病菌小撇步",
        sources: "資料來源",
        sourceQuote: "原文",
        limitationsHeading: "限制",
        loadingKnowledge: "載入資訊中…",
        knowledgeError: "無法載入這些資訊。",
        errorHeading: "糟糕！偵探被燒杯絆倒了。",
        errorCode: "錯誤代碼",
        requestId: "請求編號",
        retry: "再試一次",
        announceResult: (count) => `調查完成，找到 ${count} 條線索。`,
        announceQuestions: (count) => `偵探有 ${count} 個問題。`,
        translationNote: "中文內容是本專案的翻譯，不是 CDC 官方翻譯；「原文」是來源頁面的英文原句。"
    }
};

export function textFor(locale) {
    return TEXT[locale] ?? TEXT.en;
}

export function symptomLabel(card, locale) {
    return locale === "zh-TW" ? card.zh : card.en;
}
