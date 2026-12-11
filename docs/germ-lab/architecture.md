# Germ Lab — Architecture

> **Historical (GERM LAB! redesign proposals, 2026-12-05, written in Chinese; content kept as written).** The redesign is implemented and the project is now English-only; current architecture: [../germ-detective/architecture-v4.md](../germ-detective/architecture-v4.md).

> 狀態：提案。原則是**漸進式調整，不強制重構**：既有的 `/dashboard`、`/map`、`GET /api/infections`、`POST /api/chat` 全部保留。

---

## 1. 整體架構

```
┌──────────────────────── Frontend (Next.js static export) ────────────────────────┐
│ app/<route>/page.jsx        只負責組合頁面                                         │
│   └─ components/surveillance/*   頁面區塊（SymptomGrid、RadarPanel…）              │
│        ├─ components/charts/*    純展示用 SVG 圖表（只吃 props）                   │
│        ├─ components/ui/*        Card、Button、Badge、Tooltip、EmptyState…        │
│        └─ components/mascots/*   角色（aria-hidden 裝飾）                          │
│   hooks/useApi.js           loading / error / data 狀態                           │
│   lib/api.js                唯一的 fetch 出口，讀取 NEXT_PUBLIC_API_URL              │
└──────────────────────────────────────┬───────────────────────────────────────────┘
                                       │ HTTP / JSON（X-Request-ID）
┌──────────────────────────────────────▼───────────── Backend (FastAPI) ───────────┐
│ main.py              建立 app、CORS、middleware、include_router（不含業務邏輯）       │
│ routers/*            HTTP 層：解析參數、呼叫 service、回傳 schema                    │
│ schemas/*            Pydantic request / response 契約                              │
│ services/*           純計算：classification、aggregation、anomaly、lead_lag、nlp     │
│ repositories/*       資料來源：目前讀 JSON，未來可以換成 PostgreSQL                    │
│ data/*.json          合成資料（產生器輸出）                                         │
│ scripts/*            資料產生器（固定 seed）                                        │
│ tests/*              pytest                                                       │
└──────────────────────────────────────────────────────────────────────────────────┘
```

**依賴方向：** router → service → repository。Service 不 import FastAPI，可以單獨測試；repository 透過 FastAPI `Depends` 注入，測試時可以換成假資料（Dependency Inversion）。

**不建立的東西（YAGNI）：** 資料庫、ORM、message queue、微服務、auth（`permissions.js` 先保留，不擴充）。

---

## 2. 目錄規劃

`★` = 新增，`✎` = 修改，其他維持不變。

### 2.1 Backend

```
backend/
├── main.py                       ✎ 只保留 app 組裝；既有兩個端點移到 routers/，路徑不變
├── config.py                     ★ CORS origins、資料路徑（從環境變數讀取）
├── logging_config.py             ★ 結構化 log + request id
├── middleware.py                 ★ X-Request-ID 產生 / 傳遞
├── routers/
│   ├── infections.py             ★ GET /api/infections（行為不變）
│   ├── chat.py                   ★ POST /api/chat（行為不變）
│   ├── symptoms.py               ★ Symptom Lab
│   └── radar.py                  ★ Germ Radar
├── schemas/
│   ├── common.py                 ★ ResponseMeta、ErrorResponse、DateRangeQuery
│   ├── symptoms.py               ★
│   └── radar.py                  ★
├── services/
│   ├── syndrome_rules.py         ★ ILI / SARI 規則（Phase 1）
│   ├── symptom_stats.py          ★ 分布、共現、相關（Phase 1 / 4）
│   ├── timeseries.py             ★ 日彙總、移動平均、比例（Phase 2）
│   ├── anomaly.py                ★ 包裝 pynssp + 教學版 EWMA（Phase 2）
│   ├── lead_lag.py               ★ cross-correlation（Phase 4）
│   └── symptom_extraction.py     ★ NLP（Phase 3）
├── repositories/
│   └── json_repository.py        ★ 載入並驗證 JSON，啟動時快取
├── scripts/
│   └── generate_mock_symptoms.py ★ 固定 seed
├── data/
│   ├── mockSymptomEncounters.json ★ 產生器輸出
│   └── mockInfections.json       ✎ 目前是空檔：改由 frontend 產生器輸出一份副本，或改為讀取 frontend 的檔案（需確認）
├── tests/                        ★ pytest
├── requirements.txt              ✎ 只列出直接依賴
├── requirements-dev.txt          ★ pytest
└── .python-version               ★ 3.13（見 research.md §3）
```

`handmade.py`、`practice2.py` 是練習檔，**不刪除**，建議之後移到 `backend/playground/`（需確認）。

### 2.2 Frontend

```
frontend/
├── app/
│   ├── layout.jsx                ✎ 字體、metadata、Germ Lab 標題、頁尾聲明
│   ├── page.jsx                  ✎ 從 redirect 改為 Home 頁面（/dashboard 保留）
│   ├── dashboard/page.jsx        保留（導覽名稱改為 Virus Tracker）
│   ├── map/page.jsx              保留
│   ├── symptoms/page.jsx         ★ Symptom Lab
│   ├── radar/page.jsx            ★ Germ Radar
│   ├── ask/page.jsx              ★ Ask Professor（AIChat 移過來；dashboard 是否保留需確認）
│   └── about/page.jsx            ★ About the Lab
├── components/
│   ├── ui/                       ★ Card、Button、Badge、SyntheticBadge、Tooltip、EmptyState、ErrorState、LoadingDetective
│   ├── mascots/                  ★ 見 design-system.md §7.1
│   ├── charts/                   ★ ChartFrame、Axes、LineSeries、BarSeries、Heatmap、DataTableFallback
│   ├── surveillance/             ★ SymptomGrid、CooccurrenceMatrix、SyndromeTrend、RadarPanel、AlertList、LeadLagChart
│   └── （既有元件維持原位，之後逐步改用 ui/ 與 charts/）
├── hooks/
│   └── useApi.js                 ★
├── lib/
│   ├── api.js                    ✎ 新增函式；拿掉不存在的 getInfectionMap 或補上後端端點
│   └── motion.js                 ★ usePrefersReducedMotion
├── css/
│   └── tokens.css                ★ design token（顏色、陰影、圓角、字級）
├── data/siteData.js              ✎ 新導覽
├── .env.example                  ★ NEXT_PUBLIC_API_URL=http://localhost:8000
└── tests/                        ★ 新元件的純函式測試
```

**既有元件（BIDashboard、InfectionTrends…）本輪不重構。** 等 `ui/`、`charts/` 穩定後，再個別評估是否遷移。

---

## 3. 頁面與導覽

| 導覽名稱 | Route | 狀態 | 內容 |
|---|---|---|---|
| Home | `/` | ✎ 原本是 redirect | 角色介紹、三個入口卡片、專案聲明 |
| Virus Tracker | `/dashboard` | 保留路徑 | 既有 BI Dashboard |
| Symptom Lab | `/symptoms` | ★ | §4 |
| Germ Radar | `/radar` | ★ | §5 |
| Germ Map | `/map` | 保留路徑 | 既有地圖（建議從 "Infection Map" 改名，需確認） |
| Ask Professor | `/ask` | ★ | 既有 AIChat |
| About the Lab | `/about` | ★ | 方法、資料、限制、技術架構、參考文獻 |

保留 `/dashboard` 路徑而不改成 `/tracker`，避免破壞既有連結；只改導覽上的顯示名稱。

---

## 4. Symptom Lab 頁面規劃

```
┌ Symptom Detective：「先看看大家都有哪些症狀」          [🧪 模擬資料] ┐
│ 日期範圍篩選（沿用 DateRangeFilter）   年齡層 ▾   就診類型 ▾          │
├──────────────────────────────────────────────────────────────────────┤
│ ① Symptom Distribution — 8 張症狀卡片（可切換選取）                     │
│    🌡 Fever 38%  🤧 Cough 52%  …    每張：圖示 + 百分比 + n/N           │
├──────────────────────────────────────────────────────────────────────┤
│ ② Syndrome Split — ILI / SARI / 不符合 / 資料不足 的堆疊長條             │
│    手寫註解：「資料不足 = 沒有量體溫，不等於沒發燒」                       │
├───────────────────────────────┬──────────────────────────────────────┤
│ ③ Co-occurrence Heatmap 8×8    │ ④ Symptom Trend：選取的症狀，7 日 MA   │
│   格子 = 同時出現人數；可切換     │   + 可展開的資料表                     │
│   phi 係數（Phase 4）            │                                      │
├───────────────────────────────┴──────────────────────────────────────┤
│ ⑤ COVID vs Influenza 症狀比較（僅限有檢驗結果的模擬就診）                 │
│   並排長條 + Covy / Fluffy；警示框：「這是產生器的示範參數，不是醫學證據」     │
├──────────────────────────────────────────────────────────────────────┤
│ ⑥ Pattern Explorer：勾選症狀組合 → 符合的人數與趨勢（例如發燒 + 咳嗽 + 肌肉痛）│
└──────────────────────────────────────────────────────────────────────┘
```

| 區塊 | API | Phase |
|---|---|---|
| ① ② | `GET /api/symptoms/summary` | 1 |
| ③ | `GET /api/symptoms/cooccurrence` | 1（人數）/ 4（phi） |
| ④ | `GET /api/symptoms/trends` | 2 |
| ⑤ | `GET /api/symptoms/by-pathogen` | 1 |
| ⑥ | `GET /api/symptoms/patterns` | 4 |

---

## 5. Germ Radar 頁面規劃

```
┌ 雷達（SVG 圓形掃描動畫）＋ Symptom Detective           [🧪 模擬資料] ┐
│ 今日狀態卡：「ILI 比例 6.2%，高於 baseline（EWMA 警示）」               │
│   每個狀態都是 文字 + ◆ 圖示 + 顏色；並附「這代表什麼？」連結              │
├──────────────────────────────────────────────────────────────────────┤
│ ① 每日 ILI / SARI 人數與比例（柱 = 人數，線 = 比例）                      │
├──────────────────────────────────────────────────────────────────────┤
│ ② Baseline vs Observed：觀察值、7 日 MA、EWMA、baseline 帶狀區間         │
│    警示日標上 ◆ + 文字；方法下拉選單：EWMA ▾ / Regression / Poisson     │
├──────────────────────────────────────────────────────────────────────┤
│ ③ Alert List：日期、指標、方法、觀察值、預期值、p-value / 分數、說明       │
├──────────────────────────────────────────────────────────────────────┤
│ ④ Lead-Lag：ILI 比例 vs Flu 陽性率雙軸圖 + 各 lag 的 cross-correlation  │
│    結論卡：「最大相關出現在 ILI 領先 6 天（r = 0.71）」＋ 限制說明          │
├──────────────────────────────────────────────────────────────────────┤
│ 手寫註解區：「異常訊號 ≠ 確診 ≠ 疫情」「合成資料的 lead 是刻意設定的」       │
└──────────────────────────────────────────────────────────────────────┘
```

雷達掃描動畫只是裝飾。實際的警示清單一定以 ③ 的表格呈現，鍵盤與螢幕閱讀器都可以使用。

---

## 6. Mock Data Schema

### 6.1 `mockSymptomEncounters.json`

**粒度：一筆 = 一次模擬就診（encounter）。** 和 `mockInfections.json` 相同的期間（2026-06-01 至 2026-11-30）與時區（UTC+08:00），方便做 lead-lag 分析。

```jsonc
{
  "meta": {
    "isSynthetic": true,
    "description": "Synthetic respiratory-symptom encounters for learning. Not real patient data.",
    "generator": "backend/scripts/generate_mock_symptoms.py",
    "seed": 20261205,
    "periodStart": "2026-06-01",
    "periodEnd": "2026-11-30",
    "utcOffset": "+08:00",
    "schemaVersion": "1.0.0",
    "parameterNote": "Symptom probabilities are illustrative generator parameters, not epidemiological estimates.",
    "injectedScenarios": [
      { "id": "MOCK-SCN-ILI-LEAD", "description": "ILI rise starts 6 days before influenza positivity rise", "leadDays": 6 }
    ]
  },
  "symptoms": [
    { "id": "fever", "label": "Fever", "labelZh": "發燒" },
    { "id": "cough", "label": "Cough", "labelZh": "咳嗽" },
    { "id": "sore_throat", "label": "Sore throat", "labelZh": "喉嚨痛" },
    { "id": "fatigue", "label": "Fatigue", "labelZh": "疲勞" },
    { "id": "runny_nose", "label": "Runny nose", "labelZh": "流鼻水" },
    { "id": "muscle_pain", "label": "Muscle pain", "labelZh": "肌肉痛" },
    { "id": "headache", "label": "Headache", "labelZh": "頭痛" },
    { "id": "shortness_of_breath", "label": "Shortness of breath", "labelZh": "呼吸急促" }
  ],
  "encounters": [
    {
      "encounterId": "MOCK-E000001",
      "personId": "MOCK-S00042",            // 合成 ID，不與 mockInfections 的 patientId 共用
      "visitDate": "2026-06-01",
      "ageGroup": "18-49",                 // 只存年齡層，不存精確年齡
      "visitType": "outpatient",           // outpatient | emergency | inpatient
      "symptoms": {                        // true | false | null（null = 未記錄）
        "fever": true, "cough": true, "sore_throat": false, "fatigue": true,
        "runny_nose": null, "muscle_pain": false, "headache": true, "shortness_of_breath": false
      },
      "measuredTempC": 38.4,               // null = 未量測
      "feverHistory": true,                // 主訴曾發燒；null = 未記錄
      "onsetDaysBeforeVisit": 2,           // null = 未記錄
      "hospitalized": false,
      "chiefComplaint": "Fever and dry cough for 2 days, no shortness of breath.",  // 合成英文文字，Phase 3 NLP 用
      "labResult": {                        // 選填：不是每次就診都有檢驗
        "pathogenId": "FLU_A",              // COVID19 | FLU_A | FLU_B | null
        "result": "Positive"                // Positive | Negative
      }
    }
  ]
}
```

**設計決策：**

| 決策 | 理由 |
|---|---|
| 症狀是 `true / false / null` 三值 | 真實資料常有缺漏。「未記錄」不能當成「沒有」，ILI 規則才能正確回傳 `insufficient_data` |
| 分開存 `measuredTempC` 與 `feverHistory` | ILI 需要 measured fever，SARI 接受 history of fever，兩者規則不同 |
| 不存 `syndrome` 欄位 | ILI / SARI 是**衍生值**，由 service 計算，保留原始資料（可追溯、規則改了可以重新計算） |
| `ageGroup` 而不是 `age` | 練習最小化資料原則 |
| 不和 `mockInfections.json` 共用 ID | 兩份資料的粒度不同（就診 vs 檢驗項目），硬接會產生錯誤的 join；lead-lag 只在**日層級彙總後**比較 |
| `chiefComplaint` 用英文 | medspaCy 以英文為主。中文 NLP 是另一個題目，列為待確認 |
| `injectedScenarios` 寫在 meta | 已知答案測試：明確記錄刻意放入的訊號，讓測試和 About 頁面都能引用 |

**資料量估計：** 183 天 × 平均約 40 次就診 ≈ 7,000 筆，JSON 約 3–4 MB，對於啟動時一次載入到記憶體沒有問題。

### 6.2 既有資料的處理

- `mockInfections.json`：不改 schema。Lead-lag 使用它的 FLU_A + FLU_B 日陽性率。
- `mockHospitalMap.json`：不納入 Symptom Lab。它的 `symptoms` 是簡體中文字串，時區也不同，硬併會造成語意不一致。

---

## 7. API 設計

### 7.1 共通規則

- 前綴 `/api`；全部是 GET，只有 classify 和 chat 是 POST。
- 日期參數：`start`、`end`，格式 `YYYY-MM-DD`，包含頭尾，以 UTC+08:00 的就診日為準（和既有 BI 一致）。
- 每個 response 都有 `meta`：

```jsonc
{
  "data": { ... },
  "meta": {
    "requestId": "b1f3…",           // 來自 X-Request-ID，沒有就自動產生
    "isSynthetic": true,
    "source": "mockSymptomEncounters.json@1.0.0",
    "definitionVersion": "WHO-ILI-SARI-2014",   // 有用到定義時才出現
    "method": "ewma",                            // 有用到方法時才出現
    "range": { "start": "2026-11-01", "end": "2026-11-30" }
  },
  "disclaimer": "Synthetic data for learning. Not a diagnosis."
}
```

- 錯誤格式（FastAPI exception handler 統一處理）：

```json
{ "error": { "code": "INVALID_DATE_RANGE", "message": "start must be on or before end", "stage": "symptoms.summary", "requestId": "b1f3…" } }
```

- 既有的 `GET /api/infections` 和 `POST /api/chat` **維持原本的回應格式**，不包 envelope，避免破壞契約。

### 7.2 端點

| Method | Path | Query / Body | 回傳 `data` | Phase |
|---|---|---|---|---|
| GET | `/api/health` | — | `{ status, dataLoadedAt, encounterCount }` | 0 |
| GET | `/api/infections` | — | **不變** | 既有 |
| POST | `/api/chat` | `{ message }` | **不變** | 既有 |
| GET | `/api/symptoms/catalog` | — | 症狀清單（id、label、labelZh） | 1 |
| GET | `/api/symptoms/summary` | `start,end,ageGroup?,visitType?` | 每個症狀的 `present / absent / unknown / rate`；ILI、SARI、not_met、insufficient_data 的人數 | 1 |
| POST | `/api/syndromes/classify` | 單筆 encounter（不含 ID） | `{ ili: "met|not_met|insufficient_data", sari: …, reasons: [...] }` | 1 |
| GET | `/api/symptoms/cooccurrence` | `start,end` | 8×8 矩陣：`count`，Phase 4 加上 `phi` | 1 / 4 |
| GET | `/api/symptoms/by-pathogen` | `start,end` | 各病原陽性就診中的症狀比例 + `n` | 1 |
| GET | `/api/symptoms/trends` | `start,end,symptom,window=7` | 日序列：`date,count,total,rate,movingAvg` | 2 |
| GET | `/api/radar/syndromes/daily` | `start,end,definition=ILI|SARI` | 日序列：`count,total,proportion,ma7` | 2 |
| GET | `/api/radar/alerts` | `start,end,definition,method=ewma|regression|nbinom` | 日序列 + `expected,score,pValue,alertLevel(none|warning|alert)` | 2 |
| GET | `/api/radar/lead-lag` | `start,end,definition=ILI,pathogen=FLU,maxLag=14` | 每個 lag 的 `r`；`bestLag`；`n`；`caveats[]` | 4 |
| GET | `/api/symptoms/patterns` | `start,end,symptoms=fever,cough` | 符合組合的人數與日序列 | 4 |
| POST | `/api/nlp/extract` | `{ text }`（最多 500 字） | 擷取到的症狀、否定狀態、文字位置 | 3 |

**ILI / SARI 規則（`services/syndrome_rules.py`）：**

```
ILI  = measuredTempC ≥ 38.0 AND cough AND onsetDays ≤ 10
SARI = (feverHistory OR measuredTempC ≥ 38.0) AND cough AND onsetDays ≤ 10 AND hospitalized

任一必要欄位為 null，且其他條件無法排除時 → insufficient_data（不回傳 not_met）
門檻（38.0、10）寫成具名常數，並附上 WHO 來源。
```

### 7.3 前端 `lib/api.js` 擴充方式

維持「一個函式對應一個端點」，並抽出共用的 `request(path, params)`：

- 組 URL、query string
- 帶上 `X-Request-ID`（`crypto.randomUUID()`）
- `!response.ok` 時拋出包含 `code`、`requestId` 的 `ApiError`，讓 ErrorState 元件顯示「錯誤代碼 + requestId」，方便對照後端 log

---

## 8. 錯誤處理與可觀測性

| 項目 | 做法 |
|---|---|
| Request ID | middleware 讀取或產生 `X-Request-ID`，寫入 log 與 response header |
| Log 格式 | `level, requestId, module, stage, message, durationMs, rowCount` |
| 資料載入 | 啟動時記錄：檔案、筆數、schemaVersion、驗證失敗筆數；驗證失敗就**啟動失敗**，不要帶著壞資料繼續執行 |
| 例外 | 不吞例外。Service 拋出具名例外（`InvalidDateRange`、`InsufficientBaseline`），router 轉成 4xx；未預期的錯誤回傳 500 + requestId |
| 不寫入 log | chat 訊息全文、NLP 輸入全文（只記錄長度） |

---

## 9. 安全性

| 風險 | 措施 |
|---|---|
| 真實個資 | 只使用合成資料；ID 一律 `MOCK-` 前綴；測試會檢查所有 ID 的前綴 |
| CORS | origins 從環境變數讀取；只開放 GET / POST |
| 輸入驗證 | Pydantic：日期格式、範圍上限（最多 366 天）、`maxLag ≤ 28`、NLP 文字 ≤ 500 字、列舉值白名單 |
| Pickle | 不載入任何外部 `.pkl`；自己訓練的模型只從專案內載入 |
| 祕密資訊 | `.env*` 已在 `.gitignore`；新增 `.env.example`（只放範例值） |
| 前端 XSS | 不使用 `dangerouslySetInnerHTML`；NLP 標示用 React 元素組成 |
| 依賴 | 只加入 §6 選定的套件，並固定版本 |
| AI chat | 若之後接 LLM：API key 只放在後端；system prompt 禁止提供個人醫療建議；需另外評估，**不在本 roadmap 內** |

---

## 10. 資料驗證方式

| 層 | 驗證 | 工具 |
|---|---|---|
| 產生器 | 固定 seed → 輸出完全相同（和既有 JS 產生器同樣的做法） | pytest |
| Schema | 每筆 encounter 都要通過 Pydantic model；列舉值、日期在期間內、溫度 34–43 °C 或 null | pytest + 啟動時驗證 |
| 業務規則 | ILI / SARI 真值表測試：每個欄位 true / false / null 的組合、邊界值 37.9 / 38.0、onset 10 / 11 天 | pytest |
| 統計 | 小型手算資料集對照：移動平均、比例、共現次數、phi | pytest |
| 異常偵測 | 已知答案測試：平坦序列加上一個 spike，必須在 spike 當天產生警示；自寫 EWMA 與 pynssp 在同一序列上比較 | pytest |
| Lead-lag | 已知答案測試：把序列平移 k 天，`bestLag` 必須等於 k；並在合成資料上找回 `injectedScenarios.leadDays` | pytest |
| API 契約 | `TestClient` 測每個端點：200、422（參數錯誤）、空範圍、meta 欄位存在 | pytest |
| 前端 | 純函式（格式化、比例計算）用 `node --test`；`npm run build` 必須成功（static export） | node --test |
| 無障礙 | 鍵盤巡覽、focus 可見、reduced-motion 手動檢查；axe DevTools 掃描 | 手動 |
