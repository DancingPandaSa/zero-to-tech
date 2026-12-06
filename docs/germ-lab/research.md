# Germ Lab — Research

> **Historical (GERM LAB! redesign proposals, 2026-12-05, written in Chinese; content kept as written).** The redesign is implemented and the project is now English-only; current docs: [../germ-detective/README.md](../germ-detective/README.md).

> 狀態：第一輪研究（2026-12-05）。尚未修改任何正式程式碼。
> 本專案為個人學習作品，不是臨床診斷工具，也不代表任何醫療機構。

本文件回答三個問題：

1. 現有專案實際長什麼樣子？（§1）
2. 有哪些開源工具可以直接用，避免重複造輪子？（§2–§4）
3. 哪些研究依據可以支撐 Symptom Lab 與 Germ Radar？（§5）

技術選型的結論在 §6。設計參考研究放在 [design-system.md](design-system.md)。

---

## 1. 現有專案分析

### 1.1 目錄與執行方式

```
zero-to-tech/
├── backend/                 FastAPI（單一 main.py）
│   ├── main.py              GET /api/infections、POST /api/chat、GET /
│   ├── data/mockInfections.json   ⚠ 0 bytes（空檔）
│   ├── handmade.py          練習檔：http.server
│   ├── practice2.py         練習檔：FastAPI
│   └── requirements.txt     pip freeze 輸出（含 google-genai、sentry-sdk 等未使用套件）
├── frontend/                Next.js 16 + React 19，output: "export"（靜態輸出）
│   ├── app/                 / → redirect /dashboard；/dashboard；/map
│   ├── components/          BIDashboard、InfectionTrends（原生 SVG）、AnimatedNumber（Anime.js）…
│   ├── lib/                 api.js、infectionStatistics.js、permissions.js
│   ├── data/                mockInfections.json（1,623 筆）、mockHospitalMap.json
│   ├── scripts/             generate-mock-infections.js（固定 seed）
│   ├── tests/               node --test
│   └── css/                 每個元件一份 CSS
└── .venv/                   Python 3.14.2
```

### 1.2 資料流程（現況）

```
frontend/scripts/generate-mock-infections.js ──► frontend/data/mockInfections.json
                                                         │  (import JSON, build time)
                                                         ▼
                                lib/infectionStatistics.js ──► BIDashboard / InfectionTrends

backend/main.py  ── 硬編碼 120 / 85 / 45 ──► GET /api/infections   （前端沒有呼叫）
                 ── echo ──────────────────► POST /api/chat        （前端沒有呼叫）
```

**重點：前端目前完全沒有呼叫後端。** `lib/api.js` 已寫好，但沒有任何元件 import 它。

### 1.3 發現的問題（本輪只記錄，不修改）

| # | 位置 | 問題 | 影響 | 建議處理時機 |
|---|---|---|---|---|
| 1 | `frontend/lib/api.js` | 未被任何元件 import | 前後端實際上沒有串接 | Phase 0 |
| 2 | `components/AIChat.jsx` | 在前端直接 echo，沒有呼叫 `sendChatMessage` | `POST /api/chat` 沒有被使用 | Phase 0 |
| 3 | `lib/api.js` `getInfectionMap()` | 呼叫 `/api/infections/map`，後端沒有這個端點 | 呼叫會 404 | Phase 0 |
| 4 | `backend/main.py` | `/api/infections` 回傳硬編碼數字，和 mock 資料不一致 | 兩邊數字矛盾 | Phase 0 |
| 5 | `backend/data/mockInfections.json` | 0 bytes | 讀取會失敗 | Phase 0 |
| 6 | `frontend/.env.local` | 0 bytes；沒有 `.env.example` | `NEXT_PUBLIC_API_URL` 為 undefined，fetch 會打到 `undefined/api/...` | Phase 0 |
| 7 | `data/mockHospitalMap.json` `meta.description` | 寫著「以皇家墨尔本医院为主题灵感」 | 和「不代表任何醫療機構」的定位衝突 | Phase 0（需確認） |
| 8 | `data/mockHospitalMap.json` | 症狀是簡體中文字串（`发烧`）；時區是 Australia/Melbourne，lab 資料是 UTC+08:00 | 兩份資料的語言和時區不一致，無法直接合併分析 | Phase 1 前決定 |
| 9 | `lib/permissions.js` | 未被使用；角色（director、nurse…）是醫院系統風格 | 和 Germ Lab 定位不符 | 待確認是否保留 |
| 10 | `frontend/next`、`frontend/zero-to-tech@1.0.0`、根目錄 `package.json` | 0 bytes 且已被 git 追蹤 | 看起來是誤執行 npm 指令產生的檔案 | 待確認後刪除 |
| 11 | `backend/requirements.txt` | 是 `pip freeze` 結果，混入未使用套件 | 依賴不清楚，難以重現環境 | Phase 0 |
| 12 | `.venv` Python 3.14 | 部分 NLP 套件尚無 3.14 wheel（見 §3） | Phase 3 安裝可能失敗 | Phase 3 前 |
| 13 | `frontend/README.MD` | 前半段仍描述舊的 HTML + ES Modules 架構 | 文件和程式不一致 | Phase 0 |
| 14 | `backend/` | 沒有測試；CORS origins 硬編碼 | 修改無法驗證 | Phase 0 |
| 15 | 標題、metadata | 仍是 "Hospital Infection Dashboard" | 和 Germ Lab 定位不符 | Phase 0 |

### 1.4 值得保留的既有成果

- `lib/infectionStatistics.js`：日期驗證、first-positive 定義、包含零病例日的日序列。邏輯清楚，也有測試。
- `InfectionTrends.jsx`：原生 SVG、無額外套件、遇到缺少分母會斷線、可用鍵盤操作的日期 slider。這是很好的 a11y 基礎，**新圖表應沿用同樣做法**，不要換成大型圖表庫。
- `generate-mock-infections.js`：固定 seed、所有 ID 以 `MOCK-` 開頭、有測試確認檔案和產生器一致。新的症狀資料產生器應沿用這些慣例。
- `next.config.mjs` 的 `output: "export"`：所有頁面都是靜態 HTML，資料只能在瀏覽器端向 FastAPI 取得。**新功能必須相容這個限制**（不能使用 Next.js server actions、route handlers 或動態 SSR）。

---

## 2. 開源工具評估表

資料來源：GitHub API 與 PyPI JSON API（2026-12-05 查詢）。「最後更新」是 repository 最後一次 push 的時間。

### 2.1 分析工具（Python / R）

| 工具 | Repository / 文件 | License | 最後更新 | Python 相容性 | 安裝 | 需要訓練資料？ | 預訓練模型 | 驗證證據 | 適合本專案？ | FastAPI 整合 | 已知限制 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **pynssp** 0.2.0 | [CDCgov/pynssp](https://github.com/CDCgov/pynssp) · [docs](https://cdcgov.github.io/pynssp) | Apache-2.0 | 2026-11 | 3.10–3.15（PyPI classifier） | `pip install pynssp` | 否（統計偵測器） | 不適用 | CDC NSSP / ESSENCE 使用的方法實作 | ✅ **Phase 2 首選** | `services/anomaly.py` 包裝 `alert_ewma` 等函式，輸入 pandas DataFrame | 主要用途是串接 ESSENCE API（需要帳號），本專案只用 `detectors/`；函式參數需在 Phase 2 spike 時對照文件確認 |
| **Rnssp** | [CDCgov/Rnssp](https://github.com/CDCgov/Rnssp) | Apache-2.0 | 2026-12 | R，不適用 | — | 否 | — | 同上，文件和 vignette 比 pynssp 完整 | 📖 只當方法學參考 | 不整合 | R 套件，不引入第二種語言執行環境 |
| **scikit-learn** 1.9 | [scikit-learn](https://github.com/scikit-learn/scikit-learn) · [docs](https://scikit-learn.org) | BSD-3 | 2026-12 | ≥3.11，支援 3.14 | `pip install scikit-learn` | **是** | 無 | 業界標準 | ✅ Phase 5 | `services/model.py` 訓練後用 `joblib` 存檔，API 只做推論 | 合成資料訓練出來的模型只能學到產生器的規則（見 §5.4） |
| **statsmodels** 0.15 | [statsmodels](https://github.com/statsmodels/statsmodels) | BSD-3 | 2026-12 | ≥3.10，支援 3.14 | `pip install statsmodels` | 否 | — | 學術標準 | ✅ Phase 4（`ccf`、Granger test、STL） | 同上 | Granger 因果檢定只代表「預測上有幫助」，不代表真正的因果關係 |
| **pandas** 3.1 | [pandas](https://github.com/pandas-dev/pandas) | BSD-3 | 2026-12 | ≥3.11 | `pip install pandas` | 否 | — | — | ✅ Phase 1 起 | services 內部使用，API 輸出前轉成 Pydantic | pandas 3 有 Copy-on-Write 等行為改變，網路上的舊範例可能不適用 |
| **medspaCy** 1.3.1 | [medspacy/medspacy](https://github.com/medspacy/medspacy) | MIT | 2026-06 | 宣告 ≥3.8，**但依賴 PyRuSH 沒有 cp314 wheel**（只到 cp313） | `pip install medspacy` | 否（rule-based 的 ConText、TargetMatcher） | 無臨床模型，使用 spaCy pipeline | 有發表論文，VA 等單位使用 | ⚠️ Phase 3，需要 Python 3.12 或 3.13 | `services/nlp.py`，啟動時載入 pipeline 一次 | 以英文為主；在 3.14 上可能需要從原始碼編譯；不能處理現有的簡體中文症狀字串 |
| **ruptures** 1.1.10 | [deepcharles/ruptures](https://github.com/deepcharles/ruptures) | BSD-2 | 2026-10 | **`<3.14`** | — | 否 | — | 有論文 | ⏸ 選用（change-point） | — | 和目前的 3.14 venv 不相容 |
| **Prophet** 1.5 | [meta/prophet](https://github.com/facebook/prophet) | MIT | 2026-12 | ≥3.10 | 需要 cmdstan，較重 | 是（歷史序列） | — | — | ⏸ 不建議 | — | 6 個月的資料太短，無法學到年度季節性；安裝也較重 |
| **statsforecast / darts** | [Nixtla/statsforecast](https://github.com/Nixtla/statsforecast)、[unit8co/darts](https://github.com/unit8co/darts) | Apache-2.0 | 2026-11/12 | — | — | 是 | — | — | ⏸ Phase 5 以後再考慮 | — | 對學習目標來說太多抽象層 |

### 2.2 既有模型與研究型專案

| 專案 | License | 狀態 | 結論 |
|---|---|---|---|
| [ynaveena/COVID-19-vs-Influenza](https://github.com/ynaveena/COVID-19-vs-Influenza) | **沒有 LICENSE 檔** | 最後更新 2021-03，Python 3.8 | ❌ **不可重用程式碼或模型。** 沒有授權，預設保留所有權利。模型是 `.pkl` 格式，載入 pickle 會執行任意程式碼，有安全風險，而且跨 sklearn 版本通常無法載入。輸入是生命徵象（體溫、心率、血氧、BMI），不是症狀。**只當文獻參考**，可在 About the Lab 引用論文。 |
| [OHDSI/PatientLevelPrediction](https://github.com/OHDSI/PatientLevelPrediction) | Apache-2.0（DESCRIPTION 檔） | 活躍 | ❌ R 套件，需要 OMOP CDM 資料庫。可以學它的**模型驗證框架**（外部驗證、calibration、train/test 切分報告），但不要引入專案。 |

### 2.3 前端相關

| 工具 | License | 最後更新 | 評估 |
|---|---|---|---|
| [Rubber Hose UI](https://github.com/finktheartist/rubber-hose-ui) | MIT（© 2026 Justin Finkelman） | 2026-11 | 詳見 [design-system.md §2.1](design-system.md)。是 Web Components（custom elements），每個檔案 95–210 KB，透過 `window.RubberHose` 共用 core。**可行但要包裝**：只能在 client 端載入（`next/script` + `"use client"`），React 19 已支援 custom elements 的屬性和事件。建議最多引入 1–2 個元件（例如 progress、toast），不要全部引入。 |
| [Rough.js](https://github.com/rough-stuff/rough) | MIT | 2024-07 | 手繪風 SVG 筆觸，約 9 KB。**只用於裝飾**（卡片外框、底線），**不用於資料標記**，因為手繪抖動會讓讀者誤判數值。 |
| [roughViz](https://github.com/jwilber/roughViz) | MIT | 2024-04 | ❌ 不建議。整張圖都是手繪，數值不精確，而且無法沿用既有的 a11y slider。 |
| [Wired Elements](https://github.com/rough-stuff/wired-elements) | MIT | 2023-10 | ❌ 2023 年後沒有更新，風格偏向 wireframe。 |
| Recharts / visx | MIT | 活躍 | ⏸ 暫不需要。既有的原生 SVG 做法已經可用，Phase 4 的 heatmap 如果太複雜再評估 visx（只引入需要的子套件）。 |
| Anime.js v4 | MIT | 已安裝 | ✅ 繼續使用，統一所有動畫。 |

---

## 3. Python 版本決策（需要你確認）

目前 `.venv` 是 **Python 3.14.2**：

- Phase 1–2（pandas、pynssp、statsmodels、scikit-learn）：3.14 可以使用。
- Phase 3（medspaCy）：PyRuSH 只有 cp39–cp313 的 wheel，在 3.14 上要從原始碼編譯 Cython，很可能失敗。

**建議：** 現在就把 backend 固定在 **Python 3.13**（新增 `.python-version`），一次解決。不要等到 Phase 3 才換。
替代方案：維持 3.14，Phase 3 時在 Docker 或另一個 venv 跑 NLP。這個做法比較複雜，不建議。

---

## 4. 重複造輪子 vs 自己寫

| 功能 | 決策 | 理由 |
|---|---|---|
| ILI / SARI 分類 | **自己寫**（約 30 行） | 規則很簡單，自己寫可以學到資料品質處理（缺值要回傳 `unknown`，不能當成 `False`） |
| 7 日移動平均、比例 | **自己寫**（pandas `rolling`） | 一行就能完成 |
| EWMA / regression / Poisson 異常偵測 | **用 pynssp** | ESSENCE 的實作細節（baseline 長度、guard band、雙平滑參數）不容易寫對；可以自己寫一個簡化版 EWMA 當教學對照 |
| Lead-lag（cross-correlation） | **statsmodels `ccf`** + 自寫包裝 | 統計方法交給套件，本專案只負責資料對齊與呈現 |
| 症狀擷取（NLP） | Phase 3a 自寫關鍵字 + 否定詞規則 → Phase 3b 換成 medspaCy ConText | 先理解問題，再引入工具，並用同一組測試比較兩者 |
| 共現矩陣 / phi 係數 | **自己寫**（numpy） | 二元變數相關係數公式簡單，適合教學 |

---

## 5. 研究依據

### 5.1 WHO ILI / SARI 定義

來源：[WHO — Case definitions for ILI and SARI](https://www.who.int/teams/global-influenza-programme/surveillance-and-monitoring/case-definitions-for-ili-and-sari)（頁面標示 As of January 2014）

| 定義 | 發燒 | 咳嗽 | 發病時間 | 住院 |
|---|---|---|---|---|
| **ILI** | **measured** fever ≥ 38 °C | 必要 | 10 天內 | 不需要 |
| **SARI** | history of fever **或** measured fever ≥ 38 °C | 必要 | 10 天內 | **需要** |

WHO 頁面原文的重要提醒：

> "The case definitions for ILI and SARI are not necessarily intended to capture all cases but to describe trends over time."
> "Influenza infection causes a clinical syndrome not easily distinguished from other respiratory infections."

**對本專案的意義：**

- ILI / SARI 是**監測用的趨勢指標**，不是診斷。UI 文字一律寫「符合 ILI 監測定義」，不寫「疑似流感」。
- 喉嚨痛、疲勞、流鼻水等症狀**不在**定義中，只在 Symptom Lab 探索，不參與 ILI / SARI 判斷。
- 待確認：WHO 另有 [Revision of clinical case definitions (PMC5791775)](https://apps.who.int/iris/bitstream/handle/10665/272206/PMC5791775.pdf) 與 [Global epidemiological surveillance standards for influenza (2013)](https://www.who.int/publications/i/item/9789241506601)，實作前應閱讀原文，確認門檻沒有更新。程式中的定義版本要記錄在 `definitionVersion` 欄位。

### 5.2 Syndromic surveillance 與異常偵測

- CDC NSSP / ESSENCE 是美國症候群監測的主要平台，pynssp 實作了其中的偵測演算法（`pynssp/detectors/`：`ewma`、`regression`、`switch`、`nbinom`、`serfling`、`farrington`）。
- 常見設定是 baseline 期間加上 guard band：最近幾天不納入 baseline，避免正在上升的訊號拉高 baseline。**實際參數預設值在 Phase 2 spike 時從 pynssp 原始碼確認，不要憑記憶寫死。**
- Rnssp 的 vignette 對方法有完整說明，適合當學習材料。

### 5.3 症狀型 COVID / 流感模型文獻

| 來源 | 重點 | 對本專案的意義 |
|---|---|---|
| [npj Digital Medicine（WVU）PMC8178379](https://pmc.ncbi.nlm.nih.gov/articles/PMC8178379) | 3,883 名病人，生命徵象 + 人口學資料，XGBoost；Flu vs COVID 內部 AUC 98.8%、外部 92.8% | 生命徵象比主觀症狀更有區分力；外部驗證的 AUC 會下降，這是 Phase 5 要展示的觀念 |
| [PLOS Global Public Health 2022](https://doaj.org/article/5f6fe82eefc642be8f2e0880daa1c348) | 年齡、性別 + 10 個症狀，logistic regression，cross-validated AROC 約 90% | 作者自己提到模型太複雜，需要電腦輔助才能在臨床使用 |
| [Symptom-based ML for COVID-19 — narrative review (arXiv 2312.06832)](https://arxiv.org/pdf/2312.06832) | 症狀型模型的整理與限制 | About the Lab 的延伸閱讀 |

### 5.4 合成資料的根本限制（重要）

本專案的症狀資料是**自己用程式產生的**。因此：

1. **「COVID vs 流感症狀比較」顯示的是產生器的參數，不是醫學證據。** 例如設定 COVID 個案有 60% 機率出現咳嗽，圖表就會顯示接近 60%。UI 必須寫明這一點。
2. **Lead-lag 分析會找到我們故意放進去的延遲。** 這不是缺點，而是**已知答案測試（known-answer test）**：故意讓 ILI 比流感陽性早 N 天上升，再驗證演算法能不能找回 N。這是驗證分析流程是否正確的好方法，也應該在 About the Lab 誠實說明。
3. **Phase 5 用合成資料訓練的分類模型，只會學到產生器的規則。** 模型的分數不代表任何真實世界的準確度。
4. **不自行編造疾病機率。** 產生器的參數一律標示為「示範用參數（illustrative）」，不宣稱是盛行率。若要使用文獻數值，必須附上來源，並且仍標示為模擬資料。

### 5.5 可考慮的授權公開資料（Phase 2 之後再評估，本輪不下載）

- 國家級 ILI 週資料（例如美國 CDC FluView ILINet、台灣疾管署開放資料）：通常是彙總資料，沒有個資，但仍需逐一確認授權條款與引用要求。
- 以上都是**週層級的彙總資料**，不能用來做個案層級的症狀分析，只適合放在 Germ Radar 的「真實世界對照」區塊。

---

## 6. 技術選型結論

| 層 | 選擇 | 新增依賴 |
|---|---|---|
| 前端框架 | 維持 Next.js 16 static export + React 19 | — |
| 圖表 | 延續原生 SVG 元件，抽出共用的 `charts/` 基礎元件 | 無 |
| 動畫 | Anime.js v4（已安裝），統一支援 `prefers-reduced-motion` | 無 |
| 手繪裝飾 | Rough.js（選用，只用於裝飾） | `roughjs`（Phase 1 視設計方向決定） |
| 卡通 UI 元件 | Rubber Hose UI 的 1–2 個元件（選用） | 直接複製檔案，不經過 npm |
| 字體 | Google Fonts（OFL）透過 `next/font`，build 時自架，相容 static export | 無 |
| 後端 | FastAPI + Pydantic v2，拆分 routers / services / schemas | — |
| 資料處理 | pandas | `pandas` |
| 異常偵測 | pynssp detectors（+ 自寫教學版 EWMA） | `pynssp` |
| 統計 | statsmodels（ccf、Granger） | `statsmodels`（Phase 4） |
| NLP | 自寫規則 → medspaCy | `medspacy`（Phase 3，需要 Python ≤3.13） |
| ML | scikit-learn（logistic regression、random forest） | `scikit-learn`（Phase 5） |
| 後端測試 | pytest + FastAPI `TestClient` | `pytest`、`httpx`（已安裝） |
| 前端測試 | 維持 `node --test` | — |

**所有套件在你確認 roadmap 之前都不安裝。**

---

## Sources

- [CDCgov/pynssp](https://github.com/CDCgov/pynssp) · [CDCgov/Rnssp](https://github.com/CDCgov/Rnssp)
- [medspacy/medspacy](https://github.com/medspacy/medspacy) · [scikit-learn](https://github.com/scikit-learn/scikit-learn) · [statsmodels](https://github.com/statsmodels/statsmodels)
- [ynaveena/COVID-19-vs-Influenza](https://github.com/ynaveena/COVID-19-vs-Influenza) · [PMC8178379](https://pmc.ncbi.nlm.nih.gov/articles/PMC8178379)
- [OHDSI/PatientLevelPrediction](https://github.com/OHDSI/PatientLevelPrediction)
- [WHO ILI / SARI case definitions](https://www.who.int/teams/global-influenza-programme/surveillance-and-monitoring/case-definitions-for-ili-and-sari)
- [PLOS Global Public Health 2022](https://doaj.org/article/5f6fe82eefc642be8f2e0880daa1c348) · [arXiv 2312.06832](https://arxiv.org/pdf/2312.06832)
- [Rubber Hose UI](https://github.com/finktheartist/rubber-hose-ui) · [Rough.js](https://github.com/rough-stuff/rough) · [roughViz](https://github.com/jwilber/roughViz) · [Wired Elements](https://github.com/rough-stuff/wired-elements)
- PyPI JSON API（版本與 Python 相容性）
