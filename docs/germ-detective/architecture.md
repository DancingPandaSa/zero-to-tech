# Germ Detective — Architecture

> **Historical (v1–v3, written in Chinese; content kept as written).** The project is now English-only; current architecture: [architecture-v4.md](architecture-v4.md).

> **Every symptom is a clue!**
> 狀態：提案。不新增頁面；Germ Detective 取代 `/dashboard` 中的 AI Question & Answer 區塊。

---

## 1. 設計原則

1. **規則與知識檔優先，模型其次。** 症狀擷取、追問、緊急警訊、檢驗與衛教資訊都用可測試的規則和有來源的知識檔完成。
2. **機率要由程式強制把關。** 只有模型登錄檔（registry）中標示 `approvedForPrediction: true` 的模型才能輸出數值，不能靠「記得不要回傳」。v1 沒有任何模型符合這個條件。
3. **Unknown ≠ Absent。** 症狀有四種狀態：`present`、`absent`、`uncertain`、`unknown`。模型需要的特徵只要是 `unknown` 或 `uncertain`，就不推論。
4. **緊急警訊最先檢查。** 擷取完症狀後立即檢查，結果放在回應最上方，UI 也最先顯示。
5. **無狀態、不保存。** 後端不儲存使用者輸入，log 不記錄訊息內容，也不呼叫外部 AI 服務。
6. **既有契約不變。** `POST /api/chat` 保留，`GET /api/infections` 不受影響。

---

## 2. 資料流程

```
┌─ Frontend ─────────────────────────────────────────────────────────────┐
│ GermDetective.jsx（狀態機：idle → investigating → follow_up → result）    │
│   ├ 文字輸入 + 症狀卡片選擇                                               │
│   └ lib/api.js analyzeSymptoms({ message, answers, context, locale })    │
└───────────────┬────────────────────────────────────────────────────────┘
                │ POST /api/symptoms/analyze   X-Request-ID
┌───────────────▼─ Backend ──────────────────────────────────────────────┐
│ routers/symptoms.py         驗證輸入 → 呼叫 orchestrator → 回傳 schema     │
│ services/analysis_service.py（orchestrator，只負責串流程）                  │
│   1. symptom_extractor.extract(message, locale)    → 症狀 + 證據 + 時間     │
│   2. merge_answers(extracted, answers)             → 使用者回答優先         │
│   3. triage_rules.evaluate(state)                  → 緊急警訊（最先）        │
│   4. follow_up.next_questions(state)               → 最多 3 題             │
│   5. prediction_service.predict(state)             → 依 registry 把關       │
│   6. test_recommender.select(state)                → 檢驗資訊（含來源）      │
│   7. knowledge.prevention(locale)                  → 衛教資訊（含來源）      │
│   8. 組裝 response                                                       │
│ repositories/knowledge_repository.py  讀取 data/medical_knowledge.json     │
│ models/registry.json                  模型清單與驗證狀態                     │
└────────────────────────────────────────────────────────────────────────┘
```

**追問流程是無狀態的：** 前端每一輪都把原始 `message` 加上目前累積的 `answers` 一起送出，後端重新計算。後端不需要 session，也不保存任何資料。

```
第 1 輪：{ message: "I have a cough" }
       → follow_up_questions: [fever?, trouble_breathing?, duration?]
第 2 輪：{ message: "I have a cough", answers: { fever: "yes", trouble_breathing: "no", duration_days: 2 } }
       → follow_up_questions: []，回傳完整結果
```

**使用者回答優先於文字擷取**，因為回答是明確的。

---

## 3. API 設計

### 3.1 端點決策

| 端點 | 決策 | 理由 |
|---|---|---|
| `POST /api/chat` | **保留，行為不變**，在 docstring 註明 deprecated | 「不破壞既有前後端 API 架構」；前端改用新端點後，chat 就沒有呼叫者了，之後確認再移除 |
| `POST /api/symptoms/analyze` | **新增**（主要端點） | 語意清楚；負責整個分析流程 |
| `POST /api/risk/predict` | **新增**（只接受結構化特徵） | 把「模型推論」和「NLP」分開，方便單獨測試，也方便 Research Mode 直接呼叫 |
| `GET /api/knowledge/tests`、`GET /api/knowledge/prevention` | **新增** | Test Explorer 和 Prevention Tips 不需要先分析症狀也可以瀏覽 |
| `GET /api/models` | **新增** | 列出 registry，讓 UI 和 About 頁面可以顯示模型的狀態與限制 |

`routers/symptoms.py` 這個名稱和 Germ Lab 規劃中的 Symptom Lab GET 端點相同。兩者都放在 `/api/symptoms/*` 底下，語意一致，不會衝突。

### 3.2 `POST /api/symptoms/analyze`

**Request**

```jsonc
{
  "message": "我最近兩天有發燒、咳嗽和肌肉痠痛",   // 1–1000 字，可以是空字串（只用卡片選擇時）
  "locale": "zh-TW",                           // "en" | "zh-TW"，決定回覆的語言
  "answers": {                                 // 選填：症狀卡片或追問的回答
    "headache": "no",                          // "yes" | "no" | "not_sure"
    "trouble_breathing": "no"
  },
  "context": {                                 // 選填，只有 Research Mode 需要
    "age_60_plus": null,                       // true | false | null
    "sex": null,                               // "male" | "female" | null
    "contact_with_confirmed": null,
    "measured_temp_c": null
  },
  "include_research_mode": false
}
```

**Response**

```jsonc
{
  "request_id": "7f3c…",
  "symptoms": {
    "fever":        { "status": "present", "source": "text",   "evidence": "發燒" },
    "cough":        { "status": "present", "source": "text",   "evidence": "咳嗽" },
    "muscle_pain":  { "status": "present", "source": "text",   "evidence": "肌肉痠痛" },
    "headache":     { "status": "absent",  "source": "answer", "evidence": null },
    "sore_throat":  { "status": "unknown", "source": null,     "evidence": null }
    // … 共 8 個核心症狀 + 2 個警訊項目
  },
  "duration_days": 2,
  "measured_temp_c": null,
  "follow_up_questions": [
    {
      "id": "sore_throat",
      "text": "你有喉嚨痛嗎？",
      "options": ["yes", "no", "not_sure"],
      "reason": "covidpred_feature"            // 為什麼要問：red_flag | duration | covidpred_feature
    }
  ],
  "predictions": {
    "covid_19":    { "value": null, "status": "not_available", "reason": "no_validated_model" },
    "influenza_a": { "value": null, "status": "not_available", "reason": "no_validated_model" },
    "influenza_b": { "value": null, "status": "not_available", "reason": "no_validated_model" }
  },
  "research_mode": null,                       // include_research_mode=true 時才會有內容，見 §3.4
  "test_information": [
    { "id": "covid_antigen", "title": "…", "purpose": "…", "when": "…", "limitations": "…",
      "source": { "org": "CDC", "url": "…", "retrieved": "2026-12-05" } }
  ],
  "prevention_information": [ { "id": "…", "text": "…", "source": { … } } ],
  "triage": {
    "level": "none",                           // "none" | "emergency"
    "message": null,
    "matched_signs": [],
    "sources": []
  },
  "model_status": "no_validated_model",        // "no_validated_model" | "insufficient_data" | "ok"
  "model_version": null,
  "limitations": [ "Germ Detective is an educational project and does not diagnose illness.", "…" ],
  "sources": [ { "org": "WHO", "url": "…" } ],
  "disclaimer": "…"
}
```

**和你提供的範例的差異：**

| 你的範例 | 調整 | 理由 |
|---|---|---|
| `"fever": "present"` | `{ status, source, evidence }` | 讓 UI 可以標出「我們是從哪幾個字判斷的」，使用者也能更正（可追溯） |
| `"covid_19": null` | `{ value: null, status, reason }` | 只有 `null` 的話，無法分辨「沒有模型」「資料不足」「不支援這個疾病」，UI 必須能說出原因 |
| `triage_message` | `triage { level, message, matched_signs, sources }` | 需要分級，警訊也要有來源 |
| — | 新增 `uncertain` 狀態 | 「好像有點發燒」不等於有發燒 |
| — | 新增 `request_id`、`disclaimer` | 可追溯性與安全聲明 |

### 3.3 `POST /api/risk/predict`

```jsonc
// Request：只接受結構化特徵
{ "features": { "cough": "present", "fever": "present", "sore_throat": "unknown", … }, "model_ids": ["covidpred-repro-v1"] }

// Response
{ "results": [ { "model_id": "covidpred-repro-v1", "status": "insufficient_data",
                 "missing_features": ["sore_throat", "age_60_plus"], "value": null } ] }
```

### 3.4 Research Mode（Phase 3 之後才有內容）

```jsonc
"research_mode": {
  "model_id": "covidpred-repro-v1",
  "label": "Historical research model (Israel, Mar–Apr 2020)",
  "score": 0.23,                               // 模型分數，不是感染機率
  "interpretation": "Among people tested in Israel in April 2020 with this symptom pattern, …",
  "approved_for_prediction": false,
  "metrics": { "auroc": 0.90, "brier": "…", "calibration_plot": "/models/covidpred-repro-v1/calibration.json" },
  "limitations": [ "Pre-vaccine, pre-Omicron population", "Symptom reporting bias", "No loss of smell / taste" ]
}
```

### 3.5 錯誤格式

```json
{ "error": { "code": "MESSAGE_TOO_LONG", "message": "…", "stage": "symptoms.analyze", "request_id": "…" } }
```

---

## 4. Backend 模組

| 模組 | Input | Process | Output |
|---|---|---|---|
| `schemas/symptoms.py` | — | Pydantic models：`AnalyzeRequest`、`AnalyzeResponse`、`SymptomFinding`、`FollowUpQuestion`、`PredictionResult`、`Triage`、`SourceRef` | 契約 |
| `services/symptom_lexicon.py` | — | 中英文同義詞、否定詞、不確定詞、轉折詞、數字對照（**資料，不含邏輯**） | 常數 |
| `services/symptom_extractor.py` | `message, locale` | 正規化 → 分句 → 比對詞典 → 判斷否定 / 不確定範圍 → 解析時間與體溫 | `ExtractionResult` |
| `services/follow_up.py` | 症狀狀態 | 依優先順序選出 unknown 的項目：紅旗 → 發燒 / 咳嗽 → 持續時間 → 模型特徵；每輪最多 3 題 | `FollowUpQuestion[]` |
| `services/triage_rules.py` | 症狀狀態 + 原始文字 | 比對紅旗清單（門檻與用詞來自知識檔） | `Triage` |
| `services/prediction_service.py` | 結構化特徵 | 讀取 registry → 檢查 `approvedForPrediction` 與特徵完整度 → 呼叫 adapter | `PredictionResult` per disease |
| `services/model_adapters/` | 特徵 | 每個模型一個 adapter，統一提供 `predict_proba(features) -> float`（Liskov：可以互相替換） | 分數 |
| `services/test_recommender.py` | 症狀狀態 | 依知識檔的規則排序檢驗資訊，並附上「為什麼顯示這張卡」（**資訊，不是醫囑**） | `TestInfo[]` |
| `services/analysis_service.py` | `AnalyzeRequest` | 依 §2 的順序呼叫上述模組 | `AnalyzeResponse` |
| `repositories/knowledge_repository.py` | JSON 路徑 | 啟動時載入並驗證；如果有任何一筆缺少來源就啟動失敗 | 知識物件 |
| `routers/symptoms.py` | HTTP | 參數驗證、錯誤轉換 | JSON |

`main.py` 只負責建立 app、CORS、request-id middleware 和 `include_router`。

### 4.1 `models/registry.json`

```jsonc
[
  {
    "id": "covidpred-repro-v1",
    "target": "covid_19",
    "file": "covidpred-repro-v1.lgbm.txt",      // LightGBM 文字格式，不使用 pickle
    "features": ["cough","fever","sore_throat","shortness_of_breath","headache","age_60_plus","male","contact_with_confirmed"],
    "trainingData": { "source": "Israeli MoH via data.gov.il", "period": "2020-03-22/2020-03-31", "population": "PCR-tested residents of Israel" },
    "validation": { "type": "temporal", "period": "2020-04-01/2020-04-07", "auroc": null, "brier": null, "calibration": null },
    "license": "to-be-confirmed",
    "approvedForPrediction": false,              // v1 一律 false
    "researchModeOnly": true
  }
]
```

### 4.2 `data/medical_knowledge.json`（Phase 1 已實作紅旗部分）

```jsonc
{
  "schemaVersion": "1.0.0",
  "reviewedAt": "2026-12-05",
  "sources": {                                   // 每個來源只寫一次，其他地方用 id 引用
    "cdc_covid_symptoms": { "org": "US CDC", "title": "Symptoms of COVID-19",
      "url": "https://www.cdc.gov/covid/signs-symptoms/index.html", "shown_date": "2025-03-10", "retrieved": "2026-12-05" }
  },
  "triage": { "emergencyMessage": { "en": "…", "zh-TW": "…" }, "generalAdvice": { … }, "sourceIds": [ … ] },
  "redFlags": [
    { "id": "trouble_breathing",
      "label": { "en": "Trouble breathing", "zh-TW": "呼吸困難" },
      "sourceWording": [ { "sourceId": "cdc_covid_symptoms", "text": "Trouble breathing" } ] }   // 逐字引用原文
  ],
  "tests": [],          // Phase 2
  "prevention": []      // Phase 2
}
```

**比對用的詞彙**（中英文同義詞）放在 `services/symptom_lexicon.py`，知識檔只放醫學陳述和來源。這樣比對邏輯和醫學內容可以分開維護。

**驗證規則（啟動時與測試中）：** 每個來源必須是 https；每個紅旗至少要有一段逐字引用；所有引用的 `sourceId` 都必須存在；紅旗 id 必須在詞典中；`en` 與 `zh-TW` 都要有內容。任何一項不符合，後端就拒絕啟動。

---

## 5. 症狀模型

| ID | 英文 | 中文 | covidpred 特徵 | 紅旗 |
|---|---|---|---|---|
| `fever` | Fever | 發燒 | ✅ | — |
| `cough` | Cough | 咳嗽 | ✅ | — |
| `sore_throat` | Sore throat | 喉嚨痛 | ✅ | — |
| `fatigue` | Fatigue | 疲勞 | — | — |
| `runny_nose` | Runny nose | 流鼻水 | — | — |
| `muscle_pain` | Muscle pain | 肌肉痠痛 | — | — |
| `headache` | Headache | 頭痛 | ✅ | — |
| `shortness_of_breath` | Shortness of breath | 呼吸急促 | ✅ | ✅ emergency（CDC 流感成人清單） |
| `trouble_breathing` | Trouble breathing | 呼吸困難 | — | ✅ emergency |
| `chest_pain` | Persistent chest pain / pressure | 持續胸痛 / 胸悶 | — | ✅ emergency |
| `abdominal_pain` | Persistent abdominal pain | 持續腹痛 | — | ✅ emergency |
| `confusion` | Confusion | 意識混亂 | — | ✅ emergency |
| `dizziness` | Persistent dizziness | 持續頭暈 | — | ✅ emergency |
| `hard_to_wake` | Unable to wake or stay awake | 叫不醒 | — | ✅ emergency |
| `bluish_lips` | Pale, gray or blue lips / skin | 嘴唇或皮膚發紫、發灰 | — | ✅ emergency |
| `seizure` | Seizures | 抽搐 | — | ✅ emergency |
| `not_urinating` | Not urinating | 無法排尿 | — | ✅ emergency |
| `severe_muscle_pain` | Severe muscle pain | 嚴重肌肉痠痛 | — | ✅ emergency |
| `severe_weakness` | Severe weakness or unsteadiness | 嚴重虛弱或站不穩 | — | ✅ emergency |
| `symptoms_return` | Fever / cough improved then returned or worsened | 好轉後又惡化 | — | ✅ emergency |

紅旗清單逐條對應 [CDC COVID-19 symptoms](https://www.cdc.gov/covid/signs-symptoms/index.html)（頁面日期 2025-03-10）與 [CDC Flu signs and symptoms](https://www.cdc.gov/flu/signs-symptoms/index.html) 的成人清單（頁面日期 2024-08-26）。CDC 兒童清單中的特有項目（肋骨凹陷、12 週以下嬰兒發燒等）以及「慢性病惡化」**沒有納入**，屬於已知限制。

**醫療規則決策（2026-12-05 確認，Phase 1 實作）：**

1. **呼吸急促 → emergency。** 原本建議只提醒就醫（`seek_care`），但核對原文後發現 CDC 流感成人緊急警訊直接寫 "Difficulty breathing or shortness of breath"，所以依照原文改為 emergency。`triage.level` 目前只有 `none` 和 `emergency` 兩級。
2. **紅旗被否定時不觸發**，但每個回應都會附上 `general_advice`（一般性的「何時應立即就醫」說明與來源）。
3. **紅旗為「不確定」時也觸發**（例如「好像有點胸悶」）：漏掉真正的緊急狀況，代價比多一次提醒高。
4. **不加入高燒門檻。** CDC 成人清單沒有單一門檻。

---

## 6. Frontend 架構

### 6.1 元件

```
components/
├── GermDetective.jsx              ★ 取代 AIChat.jsx；只負責狀態機與組合區塊
└── germ-detective/
    ├── SymptomInput.jsx           ★ textarea + 範例句 + Investigate! 按鈕
    ├── SymptomPicker.jsx          ★ 8 張可選擇的症狀卡片（三態：有 / 沒有 / 不確定）
    ├── FollowUpQuestions.jsx      ★ 對話泡泡 + Yes / No / Not sure
    ├── DetectedSymptoms.jsx       ★ 擷取結果卡片，顯示證據文字，可以點擊更正
    ├── TriageBanner.jsx           ★ 緊急警訊（role="alert"），永遠在最上方
    ├── PredictionResults.jsx      ★ 3 個病毒角色卡 + Not Available 狀態
    ├── ResearchMode.jsx           ★（Phase 3）折疊區塊
    ├── TestExplorer.jsx           ★ 4 張檢驗卡片
    ├── PreventionTips.jsx         ★
    ├── SourceList.jsx             ★ 共用來源連結
    ├── DetectiveLoading.jsx       ★ 拿放大鏡的偵探
    └── mascots.jsx                ★ Detective、Covy、FluffyA、FluffyB（SVG；之後可以移到 Germ Lab 的 components/mascots/）
```

狀態由 `useReducer` 管理：

```
idle ─Investigate!→ investigating ─API→ ┬ follow_up ─回答→ investigating
                                        ├ result
                                        └ error ─重試→ investigating
任何狀態 ─Start over→ idle
```

### 6.2 `lib/api.js`

```js
// 新增：所有請求共用
async function request(path, { method = "GET", body } = {}) { … }   // 處理 base URL、X-Request-ID、ApiError

export function analyzeSymptoms({ message, answers, context, locale, includeResearchMode }) { … }
export function getTestInformation(locale) { … }
export function getPreventionInformation(locale) { … }
// 保留：getInfections、getInfectionMap、sendChatMessage（簽章不變）
```

`NEXT_PUBLIC_API_URL` 沒有設定時，拋出清楚的設定錯誤，而不是對 `undefined/api/...` 發出請求。

### 6.3 Static export 相容性

`output: "export"` 代表沒有伺服器端程式，所有 API 呼叫都在瀏覽器執行。Germ Detective 是 `"use client"` 元件，沒有相容性問題。

---

## 7. UI 設計方案

沿用 [Germ Lab design-system](../germ-lab/design-system.md) 的推薦方向：neo-brutalism 骨架 + 橡皮管風格角色 + 手寫註解。

### 7.1 版面（桌面；手機版改為單欄，順序相同）

```
┌──────────────────────────────────────────────────────────────────┐
│ 🔍 GERM DETECTIVE                      [🧪 Educational · Not a diagnosis] │
│ "Every symptom is a clue!"   （偵探角色站在標題旁邊，揮手）               │
├──────────────────────────────────────────────────────────────────┤
│ ⚠ TriageBanner（只在有警訊時出現，珊瑚底 + 粗框 + 文字 + 來源）            │
├──────────────────────────────────────────────────────────────────┤
│ ① Tell me your clues                                               │
│ ┌──────────────────────────────────────────────┐                   │
│ │ e.g. "I have a fever and cough for two days" │  [ Investigate! ]  │
│ └──────────────────────────────────────────────┘                   │
│  或直接點選卡片：                                                     │
│  [🌡 Fever] [😮‍💨 Cough] [🫢 Sore throat] [😴 Fatigue]                  │
│  [🤧 Runny nose] [💪 Muscle pain] [🤕 Headache] [🫁 Short of breath]   │
│  （每張卡片點擊循環：— → 有 → 沒有 → 不確定，並有文字標示目前狀態）         │
├──────────────────────────────────────────────────────────────────┤
│ ② Detective's questions（對話泡泡，偵探頭像）                         │
│   "Have you had any trouble breathing?"  [Yes] [No] [Not sure]      │
├──────────────────────────────────────────────────────────────────┤
│ ③ Clues found — 擷取到的症狀卡片                                      │
│   [✔ Fever · "fever"] [✔ Cough · "cough"] [✘ Headache] [? Sore throat]│
│   "Duration: 2 days"   （點卡片可以更正）                               │
├──────────────────────────────────────────────────────────────────┤
│ ④ Suspects lineup — 三個病毒角色並排                                   │
│   [Covy]          [Fluffy A]        [Fluffy B]                      │
│   Not Available   Not Available     Not Available                   │
│   "No validated   "No validated     "No validated                   │
│    model yet"      model yet"        model yet"                     │
│   手寫註解：「為什麼沒有百分比？」→ 展開說明                              │
│   ▸ 🔬 Research Mode（Phase 3）                                       │
├──────────────────────────────────────────────────────────────────┤
│ ⑤ Test Explorer — 4 張可翻面的檢驗卡（正面：名稱 + 圖示；背面：用途、限制、來源）│
├──────────────────────────────────────────────────────────────────┤
│ ⑥ Prevention Tips — 便利貼風格的小卡，每張都有來源連結                    │
├──────────────────────────────────────────────────────────────────┤
│ 頁尾：限制說明 · 來源清單 · [Start over]                                │
└──────────────────────────────────────────────────────────────────┘
```

### 7.2 角色

| 角色 | 造型 | 狀態 |
|---|---|---|
| **Detective** | 戴獵鹿帽的圓形放大鏡，有橡皮管手腳和白手套 | idle：揮手；investigating：左右搜尋；follow_up：托著下巴思考；result：豎起大拇指；error：抓頭 |
| **Covy** | 抹茶綠圓球 + 小圓點突起 | Not Available 時是「戴著問號面具」；不會表現出開心或得意 |
| **Fluffy A / B** | 蜜桃色 / 薰衣草色的毛球 | 同上 |

**病毒角色在結果中保持中性表情**，不使用「抓到你了」之類會暗示診斷的演出。

### 7.3 Probability Bar（只有在將來真的有驗證過的模型時才使用）

- 長條 + 數字（`AnimatedNumber`）+ 信賴區間的細線 + 文字「Model estimate, validated on …」。
- `value === null` 時**不顯示長條**，而是顯示虛線框 + 「Not Available」+ 原因。不能用空長條（0%）表示，因為會被誤讀成機率為零。

### 7.4 動畫（Anime.js）

| 時機 | 動畫 | Reduced motion |
|---|---|---|
| 點擊 Investigate! | 按鈕壓扁再彈回，偵探跳進畫面 | 直接切換 |
| 分析中 | 偵探拿放大鏡走來走去，「Searching for clues…」文字 | 只顯示文字 |
| 線索卡片出現 | stagger 彈性進場 | 直接顯示 |
| 追問 | 對話泡泡從偵探嘴邊彈出 | 直接顯示 |
| 檢驗卡片 | 3D 翻面（`rotateY`） | 改成展開 / 收合 |
| 緊急警訊 | **不使用動畫**，靜態顯示 | — |

### 7.5 無障礙

- 每個症狀卡片都是 `<button aria-pressed>`，或三態用 `role="radiogroup"`，狀態用文字表示，不只靠顏色。
- 追問使用真正的 `<fieldset>` + `<legend>` + radio。
- 結果區塊使用 `aria-live="polite"`，緊急警訊使用 `role="alert"`。
- 角色一律 `aria-hidden="true"`。
- 對比度沿用 Germ Lab 的計算結果：粉彩色只做底色，文字一律使用 ink。

### 7.6 CSS

`css/ai.css` → 改名為 `css/germ-detective.css`，所有樣式都放在 `.germ-detective` 底下，不影響 dashboard 其他卡片。如果 Germ Lab 的 `tokens.css` 還沒建立，先在這個檔案定義 `--gd-*` 變數，之後再合併。

---

## 8. 檔案清單

### 新增

| 檔案 | 用途 |
|---|---|
| `backend/routers/__init__.py`、`routers/symptoms.py`、`routers/knowledge.py`、`routers/risk.py` | API |
| `backend/schemas/__init__.py`、`schemas/symptoms.py`、`schemas/common.py` | 契約 |
| `backend/services/symptom_lexicon.py`、`symptom_extractor.py`、`follow_up.py`、`triage_rules.py`、`prediction_service.py`、`test_recommender.py`、`analysis_service.py` | 業務邏輯 |
| `backend/services/model_adapters/__init__.py`、`base.py`（Phase 3：`covidpred.py`） | 模型介面 |
| `backend/repositories/knowledge_repository.py` | 知識檔載入 |
| `backend/data/medical_knowledge.json` | 紅旗、檢驗、衛教（含來源） |
| `backend/models/registry.json`（Phase 3：模型檔、`model-card.md`） | 模型登錄 |
| `backend/middleware.py`、`backend/config.py` | request id、CORS 設定 |
| `backend/tests/…`、`tests/fixtures/symptom_eval.jsonl` | 測試與評估集 |
| `backend/research/covidpred_reproduction.py`（Phase 3） | 重現研究 |
| `backend/requirements-dev.txt` | pytest |
| `frontend/components/GermDetective.jsx`、`components/germ-detective/*` | UI |
| `frontend/css/germ-detective.css` | 樣式（由 ai.css 改名） |
| `frontend/.env.example` | `NEXT_PUBLIC_API_URL=http://localhost:8000` |
| `frontend/tests/germDetectiveState.test.js` | reducer 單元測試 |

### 修改

| 檔案 | 修改內容 |
|---|---|
| `backend/main.py` | 改成只組裝 app；`/api/infections`、`/api/chat` 保持原本的行為與格式 |
| `frontend/lib/api.js` | 新增 `request()`、`ApiError`、`analyzeSymptoms()` 等函式；既有函式的簽章不變 |
| `frontend/app/dashboard/page.jsx` | `AIChat` → `GermDetective`（只改 import 與一行 JSX） |
| `frontend/README.MD` | 新增 Germ Detective 說明 |

### 刪除（需要你確認）

| 檔案 | 理由 |
|---|---|
| `frontend/components/AIChat.jsx` | 被 GermDetective 取代，沒有其他地方引用 |
| `frontend/css/ai.css` | 改名為 germ-detective.css |

### 保留不動

`BIDashboard.jsx`、`InfectionTrends.jsx`、`PathogenSummary.jsx`、`DateRangeFilter.jsx`、`AnimatedNumber.jsx`（會重用，但不修改）、`InfectionMap.jsx`、`/map`、`lib/infectionStatistics.js`、所有 mock 資料與產生器、`GET /api/infections`、`POST /api/chat`。

---

## 9. 安全與隱私

| 項目 | 做法 |
|---|---|
| 輸入長度 | `message` ≤ 1000 字；`answers` 的 key 必須在白名單中 |
| Log | 只記錄 `request_id`、擷取到的症狀數量、耗時；**不記錄訊息全文與 context** |
| 保存 | 不寫入檔案或資料庫 |
| 外部服務 | 不呼叫任何外部 API。之後如果要接 LLM，只能用在「改寫說明文字」，不能產生機率，而且需要使用者另外同意，並另外設計 |
| API Key | 目前不需要；將來只能放在後端環境變數 |
| 模型檔 | 只載入 LightGBM 文字格式，不使用 pickle 或 joblib |
| 前端 | 不使用 `dangerouslySetInnerHTML`；外部連結加 `rel="noopener noreferrer"` |
| CORS | 從環境變數讀取 |
