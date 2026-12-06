# Germ Detective — Implementation Plan

> **Historical (v1–v3, written in Chinese; content kept as written).** The project is now English-only; current state: [README.md](README.md).

> 狀態：提案，等你確認。每個 Phase 開始前會先確認範圍；不自動 commit 或 push；安裝任何套件前都會先詢問。

相關文件：[research.md](research.md) · [architecture.md](architecture.md)

---

## 開始前需要你決定的事

| # | 決策 | 建議 |
|---|---|---|
| G1 | v1 的 `predictions` 全部回傳 Not Available | ✅ 同意。目前沒有模型符合你自己訂的標準（research §5） |
| G2 | 保留 `POST /api/chat`，新增 `POST /api/symptoms/analyze` | ✅ 保留，標示 deprecated，之後再移除 |
| G3 | `AIChat.jsx` → `GermDetective.jsx`，刪除舊檔；`ai.css` → `germ-detective.css` | ✅ |
| G4 | 症狀擷取用自寫的中英文規則，不使用 LLM 或 medspaCy | ✅ v1 |
| G5 | 安裝 `pytest`（後端測試）| 需要，Phase 1 |
| G6 | Phase 3 安裝 `lightgbm`、`scikit-learn`、`pandas`，以及 macOS 的 `libomp` | Phase 3 前再確認 |
| G7 | 緊急電話顯示哪些地區 | 建議同時列出 119 / 911 / 000，並寫「當地緊急電話」 |
| G8 | architecture §5 的三個待確認醫療規則 | 請確認或修改建議做法 |
| G9 | Germ Lab 的 D2（換成 Python 3.13） | Germ Detective v1 不需要；Phase 3 用 LightGBM 時 3.14 也可以 |

---

## Phase 1 — 後端骨架與規則引擎（約 1 週）　✅ 2026-12-05 完成

**實際結果：**
- `pytest`：104 個測試通過。
- 既有端點：重構前後的回應逐一比對完全相同，包含 `/api/chat` 的 422 格式與 CORS header。
- 評估集（120 句，中英各半）：present precision 1.000、recall 0.994、否定 1.000（38/38）、不確定 1.000（10/10）、持續時間 0.964（27/28）、**紅旗 recall 1.000（35/35）**。
- 刻意保留、沒有為它們調整規則的失敗案例：錯字 "feaver"；"Mild fever yesterday" 沒有「since / 開始」這類發病詞，所以抓不到持續時間。
- ⚠ 評估集是和規則一起撰寫的開發集，不是獨立測試集。實際使用時的準確度會比較低。

**和原計畫不同的地方：**
- 呼吸急促改為 emergency，因為 CDC 原文是這樣寫的（見 architecture §5）。
- 紅旗從 4 個擴充到 13 個，逐條對應 CDC 的成人清單。
- 比對用詞放在 `symptom_lexicon.py`，知識檔只放醫學陳述和來源。
- `POST /api/risk/predict` 延到 Phase 3，因為目前沒有任何可以呼叫的模型。
- 知識檔先完成紅旗部分；檢驗與預防資訊照原計畫在 Phase 2 撰寫。

**目標：** `POST /api/symptoms/analyze` 可以擷取中英文症狀、判斷否定與持續時間、產生追問並檢查緊急警訊。`predictions` 一律回傳 Not Available。

| 步驟 | 檔案 | 完成標準 |
|---|---|---|
| 1. 建立 `routers/`，把既有兩個端點移過去（行為不變）；`main.py` 只保留組裝 | `main.py` ✎、`routers/infections.py` ★、`routers/chat.py` ★ | 測試確認兩個端點的回應和修改前完全相同 |
| 2. request-id middleware、CORS 設定 | `middleware.py` ★、`config.py` ★ | response header 有 `X-Request-ID` |
| 3. Schemas | `schemas/common.py`、`schemas/symptoms.py` ★ | — |
| 4. 詞典與擷取器 | `services/symptom_lexicon.py`、`symptom_extractor.py` ★ | 評估集 precision / recall 達到 ≥ 0.9（以實際結果為準，未達標就如實記錄） |
| 5. 評估集（約 120 句，中英各半） | `tests/fixtures/symptom_eval.jsonl` ★ | 涵蓋否定、轉折、不確定、時間、體溫、錯字 |
| 6. 緊急警訊規則 | `services/triage_rules.py` ★ | 每一個紅旗在中英文都能觸發；**紅旗的 recall 必須是 100%** |
| 7. 追問 | `services/follow_up.py` ★ | 每輪最多 3 題；紅旗問題優先 |
| 8. 預測服務（Not Available 版本） | `services/prediction_service.py`、`model_adapters/base.py` ★、`models/registry.json` ★（空陣列） | 「沒有 approved 模型時，value 一定是 null」的測試 |
| 9. Orchestrator 與 router | `services/analysis_service.py`、`routers/symptoms.py` ★ | API 契約測試 |
| 10. 開發依賴 | `requirements-dev.txt` ★（pytest，**需要 G5**） | `pytest` 全部通過 |

---

## Phase 2 — 知識檔與前端（約 1–2 週）　✅ 2026-12-05 完成

**目標：** 完整的 Germ Detective UI，取代 AIChat。

| 步驟 | 檔案 | 完成標準 |
|---|---|---|
| 1. 撰寫知識檔：紅旗、4 種檢驗、預防資訊（中英文） | `data/medical_knowledge.json` ★ | 每一筆都有 https 來源與擷取日期；逐條對照 CDC 原文；確認 research §7 的 R5 |
| 2. Knowledge repository + 啟動時驗證 | `repositories/knowledge_repository.py` ★ | 缺少來源就啟動失敗（測試） |
| 3. 檢驗資訊選擇 | `services/test_recommender.py` ★、`routers/knowledge.py` ★ | — |
| 4. `lib/api.js`：`request()`、`ApiError`、新函式 | `lib/api.js` ✎ | 既有函式的簽章不變 |
| 5. `.env.example` | ★ | — |
| 6. 狀態 reducer（純函式，可以單獨測試） | `components/germ-detective/state.js` ★、`tests/germDetectiveState.test.js` ★ | `npm test` 通過 |
| 7. UI 元件與角色 SVG | `components/GermDetective.jsx`、`components/germ-detective/*` ★ | 鍵盤可以完成整個流程 |
| 8. 樣式 | `css/germ-detective.css`（由 `ai.css` 改名） | 手機 360px 與桌面版都正常 |
| 9. 替換 dashboard 中的元件 | `app/dashboard/page.jsx` ✎；刪除 `AIChat.jsx`（**需要 G3**） | BI Dashboard 行為不變 |
| 10. 動畫與 reduced motion | 使用 Anime.js | 開啟 reduced motion 時沒有任何移動 |
| 11. README | `frontend/README.MD` ✎ | — |

**完成標準：** `pytest`、`npm test`、`npm run build` 都通過；在瀏覽器中完成 3 個情境：英文完整描述、中文描述加上追問、觸發緊急警訊。

**實際結果（2026-12-05）：** `pytest` 113 passed；`npm test` 23 passed；`npm run build` 成功。以 headless Chrome 跑完的情境：
- 英文追問（兩輪）→ 略過 → 結果，三種病毒都顯示 Not available
- 更正線索
- 中文緊急警訊：警訊在最上方、附 CDC 原文，而且不再追問
- 網路錯誤：顯示錯誤碼與 Request ID，重試後恢復
- 375px 手機寬度沒有橫向捲動
- reduced motion 時動畫關閉
- 鍵盤 Enter 可以切換症狀卡

**與計畫不同的地方：**
- 步驟 3 沒有做 `test_recommender.py`，改成 `services/knowledge_service.py`：檢驗資訊依固定順序全部列出、不依症狀個人化。依症狀挑選檢驗屬於臨床判斷，需要先確認規則。
- 沒有收錄「何時可以恢復日常活動」：兩個 CDC 指引網址都回傳 404，沒有憑記憶補上。
- 尚未加入台灣疾管署連結（翻譯說明已標示中文為自譯，以英文原文為準）。
- `SymptomFinding` 新增 `label`（只有紅旗會有值，依語系取自知識檔），因為被否定或已回答的紅旗不會出現在 triage 裡，UI 需要它的名稱。

---

## Phase 3 — Research Mode：重現 covidpred（約 1–2 週，選做）

**進度（2026-12-05）：完成。Step 5–6 依使用者決定改為「只展示研究結果」。**
- Step 0：見 research §7.1。
- Step 1：只安裝 `lightgbm==4.7.0`、`scikit-learn==1.9.1`，沒有安裝 pandas，寫在 `backend/requirements-research.txt`。libomp 原本就已安裝。
- Step 2–3：`backend/research/`，結果在 `backend/models/covidpred-repro-v1/`，研究程式有 16 個測試。資料不進 repo（`.gitignore`）。
- Step 4：`model-card.md`。
- 主要發現：
  1. 原始模型檔重新評分後，AUROC 和兩個操作點都和論文一致。
  2. 重新訓練的結果很依賴 seed：20 個 seed 的 AUROC 介於 0.758 和 0.902 之間，中位數 0.892。
  3. 校準嚴重偏差：低分高估約 3 倍，高分低估約 3–4.5 倍。
  4. 2020 年 5–11 月的資料上 AUROC 降到約 0.80。
- Step 5（改）：不做 covidpred adapter，也不計算個人分數。新增 `GET /api/research/covidpred`，只回傳整體研究結果、不接受任何輸入，由 `routers/research.py`、`services/research_summary.py`、`repositories/research_repository.py` 處理。如果沒有 metrics.json，就回傳 404 `RESEARCH_NOT_AVAILABLE`。
- Step 6（改）：`components/germ-detective/ResearchNotes.jsx`「⑦ 研究筆記：為什麼沒有百分比？」，預設收合，第一次打開時才載入。內容包括：AUROC 對照、校準 dumbbell 圖（附表格）、20 個 seed 的分布、結論。圖表顏色用 dataviz validator 檢查過。
- 原因：重現後發現分數校準嚴重偏差，而需求寫明「不使用未經驗證的模型提供個人化臨床判斷」。
- 驗證：`pytest` 134 passed、`npm test` 27 passed、`npm run build` 成功；以 headless Chrome 檢查英文、中文、375px、滑鼠與鍵盤 tooltip、404 狀態，並確認打開前不發出請求。
- 待辦：使用者提供 data.gov.il 的 `COVID-19.PDF`、`DISCLAIMER.PDF` 後補讀。

**目標：** 展示「重現一篇已發表的模型，並補上校準評估」的研究能力。**結果只放在 Research Mode，不放進 `predictions`。**

| 步驟 | 內容 | 完成標準 |
|---|---|---|
| 0. Spike（半天） | 在 scratch 資料夾測試 LightGBM 4.x 能否載入原始模型檔；確認 data.gov.il 的使用條款（R1、R2） | 結論寫回 research.md；**條款不允許就停在這一步** |
| 1. 安裝套件（**需要 G6**） | `lightgbm`、`scikit-learn`、`pandas` 寫入 `requirements-research.txt`，和 API 執行時需要的依賴分開 | — |
| 2. 重現訓練 | `backend/research/covidpred_reproduction.py`：與論文相同的時間切分與超參數 | 和論文的 AUROC 0.90（0.892–0.905）比較，**如實記錄差異** |
| 3. 評估 | AUROC、AUPRC、sensitivity / specificity（多個閾值）、**Brier score**、**calibration curve**、bootstrap 95% CI；all features 與 balanced features 兩個版本 | 輸出 `models/covidpred-repro-v1/metrics.json` |
| 4. 模型卡 | `models/covidpred-repro-v1/model-card.md`：用途、**不可以用來做什麼**、資料、年代、偏差、指標 | — |
| 5. Adapter | `services/model_adapters/covidpred.py`：特徵對應；缺少任何特徵就回傳 `insufficient_data` | 測試 |
| 6. UI | `ResearchMode.jsx`：分數、校準圖、限制 | 文案通過 §「文案檢查」 |

**選做：FluScore 教學卡。** 顯示分數與 2012 年論文的分層，標題寫「2012 年的流感臨床規則（建立於 COVID 出現前）」，不顯示百分比。需要先完成 research §7 的 R3。

---

## Phase 4 — 打磨（持續進行）

- ✅ 擴充評估集並記錄錯誤案例（2026-12-06）：新增 60 句挑戰集，先寫好並固定，之後才執行。v1 成績是 35/60，緊急警訊 recall 0.60；修正後 57/60、recall 1.00，詳見 [error-analysis.md](error-analysis.md)。
- ⏸ 選做：英文部分用 medspaCy ConText 做對照。需要 Python ≤ 3.13 的另一個 venv 並安裝套件，**等使用者決定**。
- ✅ 視覺打磨：檢驗卡打開時會翻面（Anime.js，reduced motion 時不播放）。空狀態和錯誤狀態原本就有。
- ✅ 無障礙檢查（headless Chrome）：
  - 文字對比、按鈕與欄位名稱、heading 順序、SVG 標籤都沒有問題。
  - 四種色覺模擬下，狀態都能從符號、文字和虛線框分辨，不只靠顏色。
  - 320px 和 640px（相當於 200% 縮放）寬度下，Germ Detective 本身沒有橫向捲動。
  - 修正：未選擇的症狀卡原本讀作「—」，改為讀「not chosen／未選擇」；研究筆記標題不再讀出「▾」；來源連結的點擊高度加大到 24px 以上。
  - 發現但**沒有修改**：dashboard 上 BI 區塊的 `.trend-panel` 寬 634px、`.daily-table` 寬 488px，在 640px 以下會造成整頁橫向捲動。這和 Germ Detective 無關，留給使用者決定。
- ✅ 文案規則自動檢查：[`forbidden-copy.json`](forbidden-copy.json) 列出禁止的說法，例如「X% chance」、「你可能得了流感」、「建議你做 PCR」。前端 `tests/copyRules.test.js` 和後端 `tests/test_copy_rules.py` 都會讀取這份清單並掃描文案。

---

## 驗證方式

### 擷取器

| 指標 | 方法 |
|---|---|
| 每個症狀的 precision / recall | 評估集 |
| 否定正確率 | 評估集中的否定子集合（"no fever"、"沒有發燒"、"sore throat but no fever"） |
| 持續時間正確率 | 數字、英文數字、中文數字、相對時間（"since yesterday"、"昨天開始"） |
| 回歸測試 | 每修正一個錯誤，就把那一句加入評估集 |

### 安全規則（硬性測試）

| 測試 | 預期 |
|---|---|
| registry 沒有 approved 模型 | 三個 prediction 的 `value` 都是 `null` |
| 模型需要的特徵為 `unknown` 或 `uncertain` | `status = insufficient_data`，不推論 |
| 每一個紅旗（中、英） | `triage.level = emergency` |
| 文字中完全沒有症狀（例如 "hello"） | 不推論、回傳追問、不報錯 |
| 知識檔任一筆缺少來源 | 啟動失敗 |
| `message` 超過 1000 字 | 422 + 錯誤代碼 |
| Log 內容 | 不包含訊息原文（用 caplog 檢查） |

### 模型（Phase 3）

| 指標 | 為什麼需要 |
|---|---|
| AUROC + 95% CI | 鑑別力；與論文比較 |
| Sensitivity / Specificity（多個閾值） | 臨床意義比 AUROC 更直觀 |
| **Brier score** | 機率的整體準確度 |
| **Calibration curve** | 分數 0.3 是否真的對應約 30% 的陽性率；論文沒有報告 |
| Balanced vs all features | 量化症狀回報偏差的影響 |
| Prevalence shift 說明 | 2020 年受檢者陽性率約 9%，不能套用到其他族群 |

### 文案檢查（每次 UI 修改都要檢查）

| ❌ 禁止 | ✅ 使用 |
|---|---|
| 「你有 23% 機率感染 COVID」 | 「2020 年以色列受檢者的研究模型給出的分數」 |
| 「你可能得了流感」 | 「你描述的症狀包括發燒和咳嗽」 |
| 「建議你做 PCR」 | 「可以和醫師討論的檢驗」 |
| 空的機率條（0%） | Not Available + 原因 |

---

## 模型限制摘要（會放進 UI 與 About）

1. 光靠症狀很難區分 COVID-19 和流感，WHO 也說明流感的臨床表現不容易和其他呼吸道感染區分。
2. 現有的公開模型都是在特定年代、地區和受檢族群上訓練的，疫苗、變異株和檢測政策改變後就不一定適用。
3. 文獻中的模型大多只做了內部驗證，很少報告校準。
4. 模型分數反映的是訓練族群的盛行率，不是你個人的機率。
5. Influenza A 和 B 目前沒有可以分開預測的開源模型。
6. 規則式擷取可能誤判。所以結果頁會顯示「我們讀到的線索」，讓你可以更正。
