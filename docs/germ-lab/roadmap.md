# Germ Lab — Roadmap

> **Historical (GERM LAB! redesign proposals, 2026-12-05, written in Chinese; content kept as written).** The redesign is implemented and the project is now English-only; current docs: [../germ-detective/README.md](../germ-detective/README.md).

> 狀態：提案。每個 Phase 結束時都要能 demo、測試都通過，並更新 README。
> 每個 Phase 開始前，先和你確認範圍；不自動 commit 或 push。

相關文件：[research.md](research.md) · [design-system.md](design-system.md) · [architecture.md](architecture.md)

---

## 開始前需要你決定的事

| # | 決策 | 建議 | 文件位置 |
|---|---|---|---|
| D1 | 設計方向 | **B（Petri Pop）骨架 + A 的角色 + C 的註解** | design-system §3 |
| D2 | Python 版本 | 固定 **3.13**，重建 `.venv` | research §3 |
| D3 | `mockHospitalMap.json` 提到真實醫院名稱 | 移除該描述，改成完全虛構 | research §1.3 #7 |
| D4 | 0 bytes 的追蹤檔（`frontend/next`、`frontend/zero-to-tech@1.0.0`、根目錄 `package.json`） | 刪除 | research §1.3 #10 |
| D5 | `backend/data/mockInfections.json`（空檔）的處理 | 後端直接讀取 frontend 產生器的輸出路徑（單一資料來源），刪除空檔 | architecture §2.1 |
| D6 | AIChat 是否從 dashboard 移到 `/ask` | 移到 `/ask`，dashboard 只放資料 | architecture §2.2 |
| D7 | `permissions.js`（醫院角色，未被使用） | 暫時保留，不擴充 | research §1.3 #9 |
| D8 | 產生器語言 | Python（`backend/scripts/`），因為分析都在後端 | architecture §6.1 |
| D9 | Rubber Hose UI | 只試用 `hose-progress`（溫度計），放在 Germ Radar 的載入狀態 | design-system §2.1 |
| D10 | 中文 NLP | 不做；Phase 3 只處理英文 `chiefComplaint` | architecture §6.1 |

---

## Phase 0 — 地基整理（約 1 週）

**目標：** 前後端真正串接起來，修正 research §1.3 列出的問題，建立設計 token。

| 工作 | 檔案 |
|---|---|
| 後端拆出 routers（路徑與回應格式不變）、config、middleware、logging | `backend/main.py` ✎、`config.py` ★、`middleware.py` ★、`logging_config.py` ★、`routers/infections.py` ★、`routers/chat.py` ★ |
| `GET /api/health` | `routers/health.py` ★ |
| 整理依賴 | `requirements.txt` ✎、`requirements-dev.txt` ★、`.python-version` ★ |
| 後端測試基礎 | `backend/tests/test_infections.py` ★、`test_chat.py` ★ |
| `lib/api.js` 抽出 `request()`、`ApiError`；處理 `getInfectionMap` | `frontend/lib/api.js` ✎ |
| AIChat 改為真正呼叫 `POST /api/chat` | `components/AIChat.jsx` ✎ |
| `.env.example` | `frontend/.env.example` ★ |
| Design tokens + 字體 + 頁尾聲明 + Germ Lab 標題 | `css/tokens.css` ★、`app/layout.jsx` ✎、`data/siteData.js` ✎ |
| 基礎 UI 元件 | `components/ui/Card.jsx`、`Button.jsx`、`SyntheticBadge.jsx`、`EmptyState.jsx`、`ErrorState.jsx` ★ |
| reduced-motion hook | `lib/motion.js` ★ |
| README 改寫成目前的架構 | `frontend/README.MD` ✎、`README.MD` ✎ |

**完成標準：** `npm test`、`npm run build`、`pytest` 都通過；在瀏覽器中 AIChat 的回覆來自後端；`/dashboard` 和 `/map` 行為不變。

---

## Phase 1 — Rule-based 症狀分類 + Symptom Lab v1（約 2 週）

**目標：** 合成症狀資料、ILI / SARI 規則、Symptom Lab 的 ①②③⑤ 區塊、第一批角色。

| 工作 | 檔案 |
|---|---|
| 症狀資料產生器（固定 seed、三值症狀、injected scenario） | `backend/scripts/generate_mock_symptoms.py` ★、`backend/data/mockSymptomEncounters.json` ★ |
| Schema 與 repository | `schemas/common.py`、`schemas/symptoms.py`、`repositories/json_repository.py` ★ |
| ILI / SARI 規則（真值表測試） | `services/syndrome_rules.py` ★、`tests/test_syndrome_rules.py` ★ |
| 分布、共現、病原比較 | `services/symptom_stats.py` ★、`tests/test_symptom_stats.py` ★ |
| API | `routers/symptoms.py` ★：catalog、summary、classify、cooccurrence、by-pathogen |
| 頁面 | `app/symptoms/page.jsx` ★ |
| 區塊元件 | `components/surveillance/SymptomGrid.jsx`、`SyndromeSplit.jsx`、`CooccurrenceMatrix.jsx`、`PathogenSymptomCompare.jsx` ★ |
| 圖表基礎 | `components/charts/ChartFrame.jsx`、`BarSeries.jsx`、`Heatmap.jsx`、`DataTableFallback.jsx` ★ |
| 角色 | `components/mascots/MascotBase.jsx`、`Covy.jsx`、`Fluffy.jsx`、`SymptomDetective.jsx` ★ |
| 資料載入 hook | `hooks/useApi.js` ★ |

**學習重點：** Pydantic、FastAPI dependency injection、三值邏輯與缺值處理、SVG heatmap。

---

## Phase 2 — 時間序列與異常偵測 + Germ Radar v1（約 2 週）

**目標：** 日彙總、移動平均、baseline、EWMA，以及 Germ Radar 的 ①②③。

| 工作 | 檔案 |
|---|---|
| **Spike（半天）：** 安裝 `pandas`、`pynssp`，閱讀 `alert_ewma` 等函式的原始碼與預設參數，把結論補進 research.md | 文件 ✎ |
| 日彙總、7 日 MA、比例 | `services/timeseries.py` ★、測試 ★ |
| 教學版 EWMA + pynssp 包裝 + 對照測試 | `services/anomaly.py` ★、`tests/test_anomaly.py` ★ |
| API | `routers/radar.py` ★：syndromes/daily、alerts；`routers/symptoms.py` ✎：trends |
| 頁面 | `app/radar/page.jsx` ★ |
| 元件 | `surveillance/SyndromeTrend.jsx`、`RadarPanel.jsx`、`AlertList.jsx` ★；`charts/LineSeries.jsx`、`BaselineBand.jsx` ★ |
| Symptom Lab ④ 症狀趨勢 | `surveillance/SymptomTrend.jsx` ★ |
| 載入動畫（選用 `hose-progress`） | `components/ui/LoadingDetective.jsx` ★ |

**學習重點：** pandas 時間序列、baseline 與 guard band、為什麼異常不等於疫情。

---

## Phase 3 — Clinical NLP（約 2 週）

**前提：** D2 已完成（Python ≤ 3.13）。

| 工作 | 檔案 |
|---|---|
| 3a：自寫關鍵字 + 否定詞規則（"no fever"、"denies cough"） | `services/symptom_extraction.py` ★ |
| 建立人工標註的評估集（約 100 句合成主訴，含否定、同義詞、錯字） | `backend/tests/fixtures/chief_complaints.jsonl` ★ |
| 3b：medspaCy TargetMatcher + ConText，同一份評估集比較 precision / recall | `services/symptom_extraction.py` ✎ |
| API + 互動 demo：輸入一句話，標出症狀與否定 | `routers/nlp.py` ★、`surveillance/NlpPlayground.jsx` ★ |
| 比較 NLP 擷取結果和結構化欄位的一致性 | 測試 ★ |

**學習重點：** 規則型 NLP、否定偵測、評估指標、為什麼先寫簡單版本再引入工具。

---

## Phase 4 — 症狀相關與 Lead-Lag（約 1–2 週）

| 工作 | 檔案 |
|---|---|
| phi 係數 | `services/symptom_stats.py` ✎ |
| Pattern explorer | `routers/symptoms.py` ✎、`surveillance/PatternExplorer.jsx` ★ |
| Cross-correlation（statsmodels）+ 已知答案測試（平移 k 天） | `services/lead_lag.py` ★、`tests/test_lead_lag.py` ★ |
| API 與圖表 | `routers/radar.py` ✎、`surveillance/LeadLagChart.jsx` ★ |
| 選用：Granger causality（附上「不等於因果」的說明） | `services/lead_lag.py` ✎ |

**學習重點：** 自相關會讓相關係數看起來比實際更強、差分 / 去趨勢、相關不等於因果。

---

## Phase 5 — 機器學習研究與模型驗證（約 2–3 週）

**定位：方法學展示，不是可用的分類器。**

| 工作 | 說明 |
|---|---|
| 研究筆記本 | `backend/research/phase5_model.ipynb`：logistic regression（可解釋）與 random forest 比較 |
| 驗證框架（參考 OHDSI PLP） | 依時間切分（前 4 個月訓練、後 2 個月測試，不隨機切）、AUC、calibration plot、confusion matrix |
| 合成資料的限制實驗 | 刻意展示：模型學到的特徵重要性 ≈ 產生器參數 → 說明合成資料訓練的模型沒有臨床意義 |
| 模型卡（Model Card） | `docs/germ-lab/model-card.md`：用途、不可用途、資料、指標、限制 |
| 是否做 API | **預設不做預測 API**，只在 About 頁面呈現研究結果；若之後要做，需另外討論 |

---

## Phase 6 — 打磨與作品集化（持續進行）

- Home、About the Lab、Ask Professor 頁面完成
- Professor Germ 角色、錯誤與空狀態插畫
- 既有 BIDashboard / InfectionTrends 逐步改用 `ui/`、`charts/`（每次一個元件）
- 響應式與無障礙檢查（鍵盤、螢幕閱讀器、200% 縮放、reduced motion）
- 選用：公開 ILI 彙總資料作為真實世界對照（需先確認授權）
- 選用：Docker、GitHub Actions CI（pytest + npm test + build）

---

## 風險與尚未解決的問題

| 風險 / 問題 | 影響 | 處理 |
|---|---|---|
| WHO 定義是否有比 2014 版更新的修訂 | 規則可能過時 | Phase 1 前閱讀 WHO 原文 PDF，並在程式中記錄 `definitionVersion` |
| pynssp 函式的參數與預設值本輪尚未逐一確認 | 整合方式可能需要調整 | Phase 2 spike |
| medspaCy 在 3.13 上是否能順利安裝 | Phase 3 可能延後 | D2 後實際測試 |
| 合成資料的症狀比例是自己設定的參數 | 可能被誤解為醫學事實 | UI 文案規則（design-system §9）+ meta.parameterNote |
| Rubber Hose UI 的風格太強 | 容易像模仿 | 只用 1 個元件，角色自己設計 |
| 中文字體檔案很大 | 首次載入變慢 | subset、限制字重、只對標題使用特殊字體 |
| 本輪沒有執行任何程式碼或測試 | — | 只做了靜態閱讀與資料 shape 檢查 |
