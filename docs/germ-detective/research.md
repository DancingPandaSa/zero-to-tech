# Germ Detective — Research

> **Historical (v1–v3, written in Chinese; content kept as written).** The project is now English-only; current docs: [README.md](README.md).

> 狀態：第一輪研究（2026-12-05）。沒有修改程式碼，也沒有安裝套件。
> Germ Detective 是個人學習專案中的教育功能，不是臨床診斷工具。

---

## 0. 結論先講

1. **沒有任何現成模型符合本專案的標準**：同時支援 COVID-19 與 Influenza A/B、提供機率輸出、有校準結果、有獨立驗證，並且有授權可以使用。
2. **唯一真正有模型權重的是 [nshomron/covidpred](https://github.com/nshomron/covidpred)**，但它只預測 COVID-19，資料是 2020 年 3–4 月的以色列，論文沒有報告校準結果，repo 也沒有授權檔。
3. **Influenza A 和 B 分開預測的開源模型完全不存在。** 最接近的研究（Xiang 2026）的模型對 Influenza A 的 sensitivity「接近零」，而且沒有提供權重。
4. 依照你在需求中訂的安全標準（只有經過適當驗證的疾病才能回傳機率），**v1 的 `predictions` 三個欄位應全部回傳 `null`，並附上原因。** 模型改放到明確標示為「研究模式」的區塊，以「歷史模型分數」呈現，不是你的感染機率。
5. 症狀擷取、否定詞、持續時間、追問、緊急警訊、檢驗與衛教資訊，**都可以用規則加上有來源的知識檔完成**，不需要 LLM，也不需要把症狀送到外部服務。

---

## 1. 現有程式分析

| 檔案 | 現況 | 對本功能的意義 |
|---|---|---|
| [backend/main.py](../../backend/main.py) `POST /api/chat` | `ChatRequest(message: str)` → `{"answer": "Your question is: " + message}` | 沒有業務邏輯，可以安全保留或標示為 deprecated |
| `frontend/components/AIChat.jsx` (deleted later) | 在前端直接 echo，**沒有呼叫後端** | 整個元件要重寫 |
| [frontend/lib/api.js](../../frontend/lib/api.js) | 有 `sendChatMessage()`，但沒有被任何元件 import；`API_URL` 未設定時會變成字串 `"undefined"` | 新增 `analyzeSymptoms()`，抽出共用 `request()` |
| `frontend/css/ai.css` (deleted later) | 56 行，傳統表單樣式 | 改寫成 Germ Detective 樣式 |
| [frontend/app/dashboard/page.jsx](../../frontend/app/dashboard/page.jsx) | 唯一 import `AIChat` 的地方 | 改名時只需要改這一個 import |
| `frontend/.env.local` | 0 bytes | 需要 `.env.example` |
| `.venv` | Python 3.14.2 | 見 §4 相容性 |

**和 Germ Lab 規劃的關係：** [Germ Lab roadmap](../germ-lab/roadmap.md) 的 D6 原本建議把 AIChat 移到 `/ask`。這次你明確要求不新增頁面，所以 **Germ Detective 留在 `/dashboard`**，D6 改為不採用。

---

## 2. 模型比較表

| | **covidpred**（Zoabi 2021） | **Xiang 2026**（多病原 MLP） | **Xie 2026**（ML + 中文 NLP） | **FluScore**（Ebell 2012） | **COVID-19-vs-Influenza**（WVU 2021） |
|---|---|---|---|---|---|
| Repository | [nshomron/covidpred](https://github.com/nshomron/covidpred) | [xiang-cy/…symptom-profiles](https://github.com/xiang-cy/Discriminating-common-respiratory-pathogens-through-machine-learning-of-symptom-profiles) | [ritaxie/ML-based-diagnostic-models_code](https://github.com/ritaxie/ML-based-diagnostic-models_code) | 無（論文中的計分表） | [ynaveena/COVID-19-vs-Influenza](https://github.com/ynaveena/COVID-19-vs-Influenza) |
| 論文 | [npj Digit Med 2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC7782717) | [PLOS Digit Health 2026](https://pmc.ncbi.nlm.nih.gov/articles/PMC13496429) | [Infect Dis Model 2026](https://pmc.ncbi.nlm.nih.gov/articles/PMC13196312) | [J Am Board Fam Med 2012;25:55](https://www.jabfm.org/content/jabfp/25/1/55.full-text.pdf) | [npj Digit Med 2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC8178379) |
| **有預訓練模型？** | ✅ LightGBM 文字檔 ×2 | ❌ 只有訓練腳本（Python + R） | ❌ 只有 `tune.Rmd` | ✅ 點數規則（可以依論文重新實作） | ✅ `.pkl` ×8 |
| 可本地執行 | ✅ | ❌ | ❌ | ✅ | ⚠ pickle 有安全風險，跨版本載入也常失敗 |
| 需要重新訓練 | 不需要（但建議重現，見 §5） | 需要，且要申請資料 | 需要，資料未公開 | 不需要 | — |
| COVID-19 | ✅ | ✅（併在 cluster 中） | ✅ | ❌ | ✅ |
| Influenza A / B 分開 | ❌ | 分開，但 Flu A 的 sensitivity「接近零」 | ❌ 合併成一類 | ❌ 合併成一類 | ❌ 合併 |
| 機率輸出 | 模型為 binary sigmoid，可以輸出分數；論文沒有把它當成機率報告 | 3 個 cluster 的機率 + 平分到各病原 | 每種病毒一個 binary 模型 | 風險分層（依流行季節變動） | 有 |
| 校準 | ❌ 未報告 | 有 calibration plot（補充資料），沒有 Brier | ❌ 未報告 | 未見 | — |
| 驗證 | 下一週的資料（論文稱 prospective）；AUROC 0.90（0.892–0.905）；無外部驗證 | 只有內部隨機切分；cluster AUC 0.80–0.92；pathogen top-1 accuracy 0.45–0.49 | 只有內部；AUC：SARS-CoV-2 0.856、Influenza 0.737 | 內部 split-sample；2021 系統性回顧指出 flu 規則的外部驗證有限 | 內部 98.8%、外部 92.8% |
| 輸入 | 8 個二元特徵：cough、fever、sore throat、shortness of breath、headache、age ≥60、male、contact with confirmed | 性別、年齡層、13 個症狀、兩週流行率 | 495 個候選變數 → 34 個（包含醫師診斷碼） | fever + cough、myalgia、發病 <48 小時、chills / sweats | **生命徵象**（體溫、心率、血氧、BMI） |
| 資料年代與地區 | 2020-03-22 至 04-07，以色列，PCR 受檢者 | 2024-01 至 09，中國 7 個城市，居家自購多病原檢測 | 2017–2020、2022–2024，中國湖州 2 家醫院 | 美國與瑞士成人門診（2012 年以前） | 美國 WVU |
| 中文輸入 | ❌ | 結構化資料 | ✅ 中文 NLP（jiebaR） | — | — |
| License | **沒有 LICENSE 檔**；論文 CC BY 4.0 | 沒有 LICENSE 檔 | 沒有 LICENSE 檔 | 論文版權屬期刊；規則本身是事實 | **沒有 LICENSE 檔** |
| 付費 API | 否 | 否 | 否 | 否 | 否 |
| **結論** | ⚠ 只能用在「研究模式」，見 §5 | 📖 文獻參考 | 📖 文獻參考（中文 NLP 做法值得學） | ⚠ 可以作為「流感相關臨床規則」的教學展示，不作為機率 | ❌ 不使用 |

### 2.1 covidpred 細節

- **模型檔：** `lgbm_model_all_features.txt`（8 個特徵）、`lgbm_model_balanced_features.txt`（只用回報平衡的症狀）。檔頭是 `objective=binary sigmoid:1`、`version=v3`、`feature_names=Cough Fever Sore_throat Shortness_of_breath Headache Age_60+ Male Contact_with_confirmed`。
- **載入方式：** `lightgbm.Booster(model_file=path)`，再呼叫 `booster.predict(X)` 取得 sigmoid 輸出。原文件寫的是 LightGBM 2.3.1 + Python 3.6；**能不能用 4.x 載入需要在 spike 中實測。** 它是純文字檔，不是 pickle，所以沒有執行任意程式碼的風險。
- **`predict_proba()`：** Booster 沒有這個方法。只有 sklearn wrapper（`LGBMClassifier`）才有。本專案會自己包成 `predict_proba` 介面。
- **已知偏差（論文作者自己提出）：** 以色列衛生部的資料中，陽性者的症狀紀錄比陰性者完整。headache、sore throat、shortness of breath 屬於回報有偏差的症狀，cough、fever 相對平衡。去掉有偏差的症狀後 AUROC 降到 0.862。也沒有紀錄嗅覺與味覺喪失。
- **適用範圍：** 2020 年初、還沒有疫苗、在 Omicron 之前、以色列的 PCR 受檢族群（多數人有受檢指徵），陽性率約 9%。**模型輸出反映的是當時那群受檢者的陽性比例，不能套用到 2026 年的一般使用者。**
- **授權：** repo 沒有 LICENSE。依照 GitHub 的規則，沒有授權等於保留所有權利，**不可以把模型檔複製進本專案的 repo。** 原始資料來自 [data.gov.il](https://data.gov.il/dataset/covid-19)，該平台的使用條款**尚未確認**。

### 2.2 FluScore 細節

- 計分：fever + cough 2 分、myalgia 2 分、發病 <48 小時 1 分、chills 或 sweats 1 分（共 0–6 分）。
- 論文的風險分層會**依流感季節的盛行率改變**（論文表格分別列出不同季節的情況），所以不能把一個百分比當作使用者的機率。
- 只做過內部 split-sample 驗證。根據 Ebell 2021 年的[系統性回顧](https://www.jabfm.org/content/jabfp/34/6/1123.full.pdf)，流感臨床規則只有一個做過前瞻性外部驗證，而且成效有限。
- 規則建立於 COVID 出現之前。現在 COVID 和流感症狀高度重疊，規則的 specificity 預期會更差。
- **用法：** 只顯示「分數與分層」，以及「這是 2012 年的流感臨床規則」；不顯示百分比。

---

## 3. Python Libraries 評估

| 套件 | 版本 | Python | License | 用途 | 結論 |
|---|---|---|---|---|---|
| **LightGBM** | 4.7.0 | ≥3.10，`py3` wheel | MIT | 載入 covidpred、重新訓練 | ✅ Phase 3。macOS 需要 `libomp`（`brew install libomp`），**安裝前需要你同意** |
| **scikit-learn** | 1.9.1 | 3.11–3.15（有 cp314） | BSD-3 | 指標：`roc_auc_score`、`brier_score_loss`、`calibration_curve`；`CalibratedClassifierCV` | ✅ Phase 3 |
| **pandas** | 3.1.2 | ≥3.11 | BSD-3 | 讀取以色列資料、切分 | ✅ Phase 3（只在研究腳本使用，API 執行時不需要） |
| **XGBoost** | 3.4.1 | ≥3.12 | Apache-2.0 | 和 LightGBM 比較 | ⏸ 不需要。目前沒有任何可用的模型用到它 |
| **PyMC** | 6.4.0 | 3.12–3.14 | Apache-2.0 | 貝氏模型 | ⏸ 不需要。學習成本高，而且沒有可以套用的先驗資料 |
| **medspaCy** | 1.3.1 | 依賴 PyRuSH，**沒有 cp314 wheel** | MIT | 英文 ConText 否定偵測 | ⏸ 不在 v1。只支援英文，不能處理中文 |
| **spaCy** | 3.8.18 | 有 cp314 | MIT | — | ⏸ 同上 |
| **jieba** | 0.42.1 | 純 Python | MIT | 中文斷詞 | ❌ 不需要。症狀詞典直接用子字串比對就夠了（Xie 2026 用斷詞，是因為處理的是長篇病歷） |

**v1 不需要任何新套件。** 症狀擷取與規則只用 Python 標準函式庫（`re`）+ Pydantic（已安裝）。

---

## 4. 中英文症狀擷取的選擇

| 方案 | 中文 | 英文 | 否定 | 依賴 | 隱私 | 結論 |
|---|---|---|---|---|---|---|
| **A. 自寫雙語詞典 + 否定規則** | ✅ | ✅ | ✅ 規則式 | 無 | 全部在本地 | ✅ **v1 採用** |
| B. medspaCy | ❌ | ✅ | ✅ ConText | spaCy、PyRuSH | 本地 | ⏸ v2 可作為英文的對照組 |
| C. 雲端 LLM（例如已安裝的 google-genai） | ✅ | ✅ | ✅ | API key | ❌ 症狀會送到外部 | ❌ 違反「不將症狀資料傳送至未經同意的外部服務」 |
| D. 本地 LLM | ✅ | ✅ | ✅ | 需要數 GB 模型 | 本地 | ❌ 對這個功能太重 |

方案 A 的範圍：

- **詞典：** 每個症狀有中英文同義詞，例如 fever：`fever, febrile, temperature, 發燒, 發熱, 燒`；muscle pain：`muscle pain, myalgia, body aches, 肌肉痠痛, 肌肉痛, 全身痠痛`。
- **否定：** 英文 `no, not, without, denies, never`；中文 `沒有, 沒, 無, 不, 未`。範圍規則：否定詞到下一個標點符號、`but / 但 / 可是` 之前為止。例如 "sore throat but no fever" → sore throat 有、fever 沒有。
- **不確定詞：** `maybe, might, not sure, 好像, 可能, 不確定` → `uncertain`，**不視為 present**。
- **持續時間：** `for two days`、`2 days`、`since yesterday`、`兩天`、`2天`、`三天前開始`、`昨天開始` → `duration_days`。中文數字支援一到十四。
- **其他資訊：** 測得體溫（`38.5`、`38.5°C`、`101°F` → 換算成攝氏）、接觸確診者（`contact`、`接觸`、`家人確診`）。

**驗證方式：** 建立約 120 句人工標註的評估集（中英各半，包含否定、轉折、錯字、同義詞），計算每個症狀的 precision 和 recall。這份評估集也是作品集的亮點。

---

## 5. 模型可用性決策

### 5.1 用你的標準逐項檢查 covidpred

| 你的要求 | covidpred | 符合？ |
|---|---|---|
| 真正的預訓練模型 | 有 | ✅ |
| 可本地執行 | 可以（需要實測 LightGBM 4.x 能否載入） | ⚠ |
| 支援 COVID-19 | 是 | ✅ |
| 支援 Influenza A / B | 否 | ❌ |
| 機率輸出 | 有 sigmoid 分數 | ⚠ |
| 機率校準 | 論文未報告 | ❌ |
| 獨立 / 外部驗證 | 只有下一週的時間切分 | ⚠ |
| 訓練年代適用 | 2020 年初，沒有疫苗，Omicron 之前 | ❌ |
| License | 沒有 | ❌ |
| 中文輸入 | 不需要（特徵是結構化的） | ✅ |

**結論：不符合「回傳感染機率」的標準。**

### 5.2 建議做法：重現研究，而不是直接搬模型

1. **Spike：** 在 repo 以外的資料夾下載 covidpred，確認 LightGBM 4.x 能不能載入，並確認 data.gov.il 原始資料的使用條款。
2. **如果資料條款允許：** 用 `backend/research/` 中的腳本，**從原始資料自己重新訓練**（使用論文的超參數和相同的時間切分：3/22–3/31 訓練、4/1–4/7 測試），目標是重現 AUROC ≈ 0.90。
3. **補上論文沒做的部分：** Brier score、calibration curve、不同閾值的 sensitivity / specificity、移除有偏差症狀後的比較。
4. **呈現方式：** 在 Germ Detective 的「🔬 Research Mode」折疊區塊顯示：「如果你是 2020 年 4 月以色列的 PCR 受檢者，這個重現模型給的分數是 0.23」，並附上校準圖和限制說明。**主要的 `predictions.covid_19` 仍然是 `null`。**
5. **如果資料條款不允許：** Research Mode 只顯示論文的方法和數字，不執行模型。

重新訓練的模型是我們自己的產物，可以放進 repo，用 LightGBM 的文字格式儲存（不使用 pickle）。

### 5.3 什麼情況下 `predictions` 才可以有數值？

以下條件**全部滿足**時：

1. 模型的訓練族群和使用情境相符（年代、地區、受檢族群）。
2. 有外部或時間驗證，並且報告了 AUROC、sensitivity、specificity。
3. 有校準評估，且 Brier score 和 calibration plot 可以接受。
4. 授權允許使用。
5. 使用者提供的特徵足以讓模型推論（缺少的特徵不能自動補成 0）。

目前沒有任何模型能做到。**這個結論本身就是 Germ Detective 很好的教育內容**，可以在 About 頁面說明「為什麼我們不給你一個百分比」。

---

## 6. 緊急警訊、檢驗與衛教的可靠來源

所有內容都放在 `backend/data/medical_knowledge.json`，**每一筆都附上來源 URL、機構與擷取日期**，不由程式或 LLM 產生。

### 6.1 緊急警訊（Triage）

| 警訊 | 來源 |
|---|---|
| 呼吸困難或喘不過氣 | [CDC — Symptoms of COVID-19](https://www.cdc.gov/covid/signs-symptoms/index.html)、[CDC — Flu: What To Do If You Get Sick](https://www.cdc.gov/flu/takingcare/index.html) |
| 持續胸痛或胸悶 | 同上 |
| 新出現的意識混亂 | 同上 |
| 叫不醒或無法保持清醒 | CDC COVID |
| 嘴唇、甲床、皮膚呈現蒼白、灰色或藍色（依膚色而異） | CDC COVID |
| 持續頭暈、無法排尿、嚴重肌肉痛、癲癇、症狀好轉後又發燒且咳嗽加劇 | CDC Flu（實作時逐條對照原文） |

CDC 也說明這份清單**不包含所有可能的症狀**，所以 UI 一定要加上「有其他嚴重或令你擔心的症狀，請聯絡醫療人員」。

**在地化（待確認）：** CDC 的緊急號碼是 911。台灣是 119，澳洲是 000（`mockHospitalMap` 使用墨爾本時間）。建議顯示「當地緊急電話」，並列出 119 / 911 / 000，而不是只寫一個號碼。

### 6.2 檢驗資訊（Test Explorer）

| 檢驗 | 重點 | 來源 |
|---|---|---|
| COVID-19 抗原快篩 | 速度快；陰性不能完全排除感染，可能需要重複檢測 | CDC COVID testing（**實作前需要補上確切 URL**） |
| 流感快速檢驗（RIDT） | 抗原檢驗，sensitivity 有限（CDC 舊頁面寫 50–70%；FDA 現在要求 ≥80%）；陰性不能排除流感 | [CDC — RIDT](https://www.cdc.gov/flu/hcp/testing-methods/clinician_guidance_ridt.html) |
| PCR / NAAT | 分子檢驗，sensitivity 比抗原檢驗高 | [CDC — Molecular assays](https://www.cdc.gov/flu/hcp/testing-methods/molecular-assays.html) |
| 多重呼吸道 PCR | 一次檢測流感 A/B、SARS-CoV-2、RSV 等 | [CDC — Multiplex tests](https://www.cdc.gov/flu/hcp/testing-methods/flu-covid19-detection.html) |

CDC 的 RIDT 頁面寫給醫療人員看，所以 UI 文字要改寫成一般人能懂的說法，並且保留來源連結。用詞一律是「可以和醫師討論的檢驗」，不寫「建議你做」。

### 6.3 預防資訊

| 內容 | 來源 |
|---|---|
| 核心策略：疫苗、衛生習慣、改善空氣品質；生病時留在家、及早治療 | [CDC — Preventing Respiratory Illnesses](https://cdc.gov/respiratory-viruses/prevention)、[CDC Respiratory Virus Guidance](https://www.cdc.gov/respiratory-viruses/guidance/respiratory-virus-guidance.html) |
| 改善空氣：開門窗或用排風扇引進外氣、盡量在戶外活動、考慮使用可攜式 HEPA 空氣清淨機（更正：原稿寫的「MERV-13」不在此 CDC 頁面上，已刪除） | [CDC — Cleaner Air](https://www.cdc.gov/respiratory-viruses/prevention/air-quality.html) |
| 中文版本 | 台灣疾管署（**這次搜尋沒有找到結果，實作前需要手動確認 URL**） |

---

## 7. 尚未解決的問題

| # | 問題 | 下一步 |
|---|---|---|
| R1 | data.gov.il COVID 資料的使用條款 | ✅ 大致確認，見 §7.1；資料集專屬的 DISCLAIMER.PDF 需要 Google 登入，未讀 |
| R2 | LightGBM 4.x 能否載入 v3 格式的模型檔 | ✅ 可以，見 §7.1：LightGBM 4.7.0 直接載入，輸出與自寫解析器完全相同（256 種組合差 0.0） |
| R3 | FluScore 各季節的分層數字 | 從原文 PDF 表格逐一抄錄並核對 |
| R4 | Xiang 2026 的 top-1 accuracy：摘要整理寫 0.83，全文寫 0.45 / 0.49 | 引用前核對全文（0.83 看起來是 top-3） |
| R5 | CDC COVID testing、台灣疾管署中文衛教的確切 URL | Phase 2 撰寫知識檔時確認 |
| R6 | 緊急電話要依哪個地區顯示 | 需要你決定 |

### 7.1 Phase 3 Spike 結果（2026-12-05）

**R1：資料授權。** 透過 data.gov.il 的 CKAN API（`package_show?id=covid-19`）查得資料集授權欄位為 `license_id: other-open`、`license_title: Other (Open)`，沒有附授權網址。網站的總授權在 [data.gov.il/he/terms-of-use](https://data.gov.il/he/terms-of-use)（最後更新 2025-08-30，只有希伯來文版；英文版網址回傳 404）。以下是由 web-fetch 工具翻譯的條文重點，非法律意見：
- 可以商業和非商業使用；可以複製、散布、公開、製作衍生作品。
- 使用時必須註明資料來源。
- 禁止侵害個人隱私的使用，包括與其他資料交叉比對；也不可以讓人誤以為你取得了可識別個人的資料。
- 資料以「現狀」提供，不保證正確，也不保證適合你的用途。
- 如果某個資料集附有不同的授權，以那個資料集的授權為準。這個資料集要求使用前先讀 `COVID-19.PDF` 和 `DISCLAIMER.PDF`，但現在下載需要 Google 登入，**這兩份尚未讀過**。

**結論：** 網站總授權允許用這份資料重新訓練模型並發表結果，但要註明來源。covidpred repo 本身仍然沒有 LICENSE，所以**模型檔與程式碼都不複製進本專案**；重現時從資料重新訓練。

**資料內容**（covidpred repo 附的副本，只下載到 repo 以外的暫存資料夾）：
- `ver_006`（論文使用的版本）：278,848 筆，2020-03-11 到 2020-04-30。
- `ver_0083`：2,742,596 筆，到 2020-11-12。
- 欄位只有：檢驗日期、5 個症狀（0/1）、檢驗結果、是否 60 歲以上、性別、受檢原因。沒有姓名、ID 或地點。
- 在 `ver_006` 中，「是否 60 歲以上」有 46% 是空值；陽性或陰性結果中，陽性占 5.36%。論文只用 3 月 22 日到 4 月 7 日的資料：訓練加驗證集 9.2%、測試集 7.65%，所以 §2.1 的「約 9%」指的是訓練加驗證集。
- 症狀只有 0/1，沒有「未知」：0 可能代表「沒有」，也可能代表「沒問到」。這正是論文所說的回報偏差。

**R2：模型檔。** 兩個檔案都是 `version=v3` 的純文字 LightGBM 模型。原作者使用 LightGBM 2.3.1，用 4.x 實測要等安裝套件後再做。我在暫存資料夾寫了一個小解析器，不安裝 LightGBM 就能計算輸出，有以下發現：
- `all_features` 模型**只有 4 棵樹**；超參數寫 603 輪，加上 early stopping 5，實際只訓練了 4 輪。`balanced_features` 有 21 棵樹。
- `all_features` 對 256 種 0/1 組合的輸出只落在 **0.136–0.320**；「全部都沒有」得到 0.136，但資料中「5 個症狀都是 0」的實際陽性比例是 **2.3%**（n=225,931）。
- 資料中「與確診者接觸」的人實際陽性比例是 69.8%，但模型的最高輸出只有 0.32。
- **結論：** 這些輸出可以用來排序，但**不能當成機率**，校準嚴重偏差，論文也沒有報告校準。這支持「分數只放在 Research Mode，而且不以百分比顯示」的設計。後來已用 LightGBM 4.7.0 對照，兩者輸出完全相同。完整的重現與校準結果見 [`backend/models/covidpred-repro-v1/model-card.md`](../../backend/models/covidpred-repro-v1/model-card.md)。

---

## Sources

- [nshomron/covidpred](https://github.com/nshomron/covidpred) · [Zoabi et al. 2021 (PMC7782717)](https://pmc.ncbi.nlm.nih.gov/articles/PMC7782717)
- [xiang-cy repo](https://github.com/xiang-cy/Discriminating-common-respiratory-pathogens-through-machine-learning-of-symptom-profiles) · [Xiang et al. 2026 (PMC13496429)](https://pmc.ncbi.nlm.nih.gov/articles/PMC13496429)
- [ritaxie/ML-based-diagnostic-models_code](https://github.com/ritaxie/ML-based-diagnostic-models_code) · [Xie et al. 2026 (PMC13196312)](https://pmc.ncbi.nlm.nih.gov/articles/PMC13196312)
- [Ebell 2012 FluScore](https://www.jabfm.org/content/jabfp/25/1/55.full-text.pdf) · [Ebell 2021 systematic review](https://www.jabfm.org/content/jabfp/34/6/1123.full.pdf)
- [ynaveena/COVID-19-vs-Influenza](https://github.com/ynaveena/COVID-19-vs-Influenza) · [PMC8178379](https://pmc.ncbi.nlm.nih.gov/articles/PMC8178379)
- [CDC COVID symptoms](https://www.cdc.gov/covid/signs-symptoms/index.html) · [CDC Flu: what to do if sick](https://www.cdc.gov/flu/takingcare/index.html)
- [CDC RIDT](https://www.cdc.gov/flu/hcp/testing-methods/clinician_guidance_ridt.html) · [CDC molecular assays](https://www.cdc.gov/flu/hcp/testing-methods/molecular-assays.html) · [CDC multiplex tests](https://www.cdc.gov/flu/hcp/testing-methods/flu-covid19-detection.html)
- [CDC prevention](https://cdc.gov/respiratory-viruses/prevention) · [CDC respiratory virus guidance](https://www.cdc.gov/respiratory-viruses/guidance/respiratory-virus-guidance.html) · [CDC cleaner air](https://www.cdc.gov/respiratory-viruses/prevention/air-quality.html)
- PyPI JSON API、GitHub API（2026-12-05 查詢）
