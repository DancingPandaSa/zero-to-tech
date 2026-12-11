# 研究紀錄：自寫規則與 medspaCy 的比較

> **Historical (v1–v3, written in Chinese; content kept as written).** The project is now English-only; the decision still stands. The medspacy marker is now `python_version == "3.12"`, see [dependencies.md](dependencies.md).

**決策（2026-12-06）：** 保留自己用 Python 寫的規則式症狀擷取器。medspaCy **不加入**正式執行環境，只放在獨立的 Python 3.12 研究環境。我們借用的是它的**概念**（ConText 的 experiencer 和 temporality），不是套件本身。

## 1. 為什麼要評估 medspaCy

- 症狀擷取最難的不是找到症狀詞，而是判斷**這個症狀是不是真的存在**：有沒有被否定、說法是否不確定、是誰的症狀、是不是過去的事。
- medspaCy 是臨床 NLP 常用的開源套件，內建 ConText 演算法（Chapman 等人提出，原始版本叫 NegEx），專門處理這幾件事。
- 我們自己的規則是從零開始寫的。如果現成的套件比較好，就不應該重複造輪子；如果比較差，也要有證據支持「自己寫」的決定。

## 2. 如何進行公平的比較

| 會影響公平性的因素 | 處理方式 |
|---|---|
| **找症狀詞的能力不同** | 兩邊用**同一份英文詞彙**：medspaCy 的 TargetMatcher 直接讀 `symptom_lexicon.py`（v2 時 175 條、v3 時 176 條）。這樣差異只來自 ConText 和我們的否定、不確定規則 |
| **語言** | medspaCy 只支援英文，所以只比較英文句子 |
| **調整程度不同** | medspaCy 使用**預設的** ConText 規則，完全沒有調整。我們的規則則在開發集、挑戰集上調整過，所以在這兩份資料上比較**對我們有利**。為了公平，另外在**雙方都沒調整過**的盲測集上比較（見第 3.2 節） |
| **任務範圍** | 時長、體溫數字不是 ConText 的工作，所以拿掉時長，體溫造成的錯誤另外列出 |
| **評分方式** | 兩邊用同一個評分程式（`scripts/evaluate_extractor.evaluate`），只有傳入的擷取函式不同 |
| **欄位對應** | medspaCy 的 `is_negated` 對應 absent；`is_uncertain` 或 `is_hypothetical` 對應 uncertain；`is_family` 對應 family；`is_historical` 對應 past。medspaCy 沒有「其他人」和「已經好了」這兩個類別，所以遇到時一律算錯 |
| **檢查我們的對應有沒有寫錯** | medspaCy 在不確定的句子上是 0 分，所以特別檢查過：它的預設不確定詞是 possible、might be、may be ruled out 這些病歷用語，本來就沒有 maybe、possibly、not sure。確認是**套件本身的特性**，不是比較程式寫錯 |

程式：`backend/scripts/compare_medspacy.py`。在 `backend/` 用 `../.venv-research/bin/python -m scripts.compare_medspacy` 執行。

## 3. 結果

### 3.1 第一次比較：規則 v2，開發集和挑戰集（英文）

原始輸出：[benchmarks/medspacy-vs-rules-v2-raw.txt](benchmarks/medspacy-vs-rules-v2-raw.txt)

| 資料集 · 系統 | 句子完全正確 | Present P | Present R | 否定正確率 | 不確定正確率 | 緊急警訊 recall |
|---|---|---|---|---|---|---|
| 開發集 · 規則 | 59/60 | 1.000 | 0.988 | 18/18 | 4/4 | 18/18 |
| 開發集 · medspaCy | 42/60 | 0.956 | 0.812 | 18/18 | 0/4 | 12/18 |
| 挑戰集 · 規則 | 28/30 | 1.000 | 0.919 | 7/7 | 2/2 | 10/10 |
| 挑戰集 · medspaCy | 18/30 | 0.903 | 0.757 | 5/7 | 0/2 | 8/10 |

medspaCy 有 28 個錯誤是規則沒有犯的：
- **10 個：症狀詞本身含有否定字。** 例如「can't breathe」、「won't go away」被 ConText 當成否定。這是我們的詞彙和 ConText 搭配的問題，可以用設定修正。
- **6 個：否定範圍延伸太遠。** 預設規則沒有 just、only、positive for 這類會結束否定範圍的詞。
- **6 個：日常用語的不確定說法。** 例如 maybe、possibly、not sure 都不在預設規則裡。
- **6 個：其他。** 4 個是體溫數字，2 個是後置否定（例如「fever no」）。

### 3.2 第二次比較：規則 v3（凍結版），加入盲測集

原始輸出：[benchmarks/medspacy-vs-rules-v3-raw.txt](benchmarks/medspacy-vs-rules-v3-raw.txt)。開發集和挑戰集的數字和 3.1 相同（v3 沒有改變 status 判斷），這裡只列盲測集：

| 盲測集 v1（英文 50 句） | 規則 v3 | medspaCy |
|---|---|---|
| 句子完全正確（只看 status） | **32/50** | 25/50 |
| Present precision / recall / **F1** | 0.907 / 0.750 / **0.821** | 0.892 / 0.635 / 0.742 |
| 否定正確率 | 0.583 (7/12) | **0.750 (9/12)** |
| 不確定正確率 | **0.667 (4/6)** | 0.167 (1/6) |
| 緊急警訊 recall | **0.400 (6/15)** | 0.333 (5/15) |
| Experiencer 正確率；家人或其他人的 recall | **0.981；10/14** | 0.887；5/14 |
| Temporality 正確率；過去或已好的 recall | **0.926；4/10** | 0.849；0/10 |

**medspaCy 在否定上比較好**，原因是兩句否定說法本身的句子：
- 「I wouldn't call it a sore throat」；
- 「It isn't my throat that hurts, it's my head」。

我們的規則在這兩句把「沒有」判成了「有」。這是值得借鑑的地方：ConText 的否定詞範圍是雙向的，而且有比較完整的否定說法清單。

在雙方都沒調整過的資料上，規則 v3 的 F1、不確定、緊急警訊、experiencer、temporality 都比較好。不過**兩邊的緊急警訊 recall 都很低**（40% 和 33%），這是兩者共同的弱點：詞彙表無法涵蓋所有說法。

## 4. 測試資料的限制

- **作者相同。** 規則、開發集、挑戰集、盲測集都是同一位作者（Claude）寫的，所以不是真正獨立的測試。
- **調整過的資料。** 開發集和挑戰集都曾用來調整我們的規則，在這兩份資料上的比較**偏向我們的規則**。
- **份量小。** 盲測集英文只有 50 句、緊急警訊 15 個，信賴區間很寬。否定 9/12 和 7/12 只差 2 句，**不能下「medspaCy 否定比較好」的統計結論**，只能說「值得注意」。
- **句子是寫出來的，不是真實輸入。** 沒有真實使用者的打錯字、長篇敘述和多輪對話。
- **沒有調整 medspaCy。** 調整過的 medspaCy 可能明顯更好，但調整它的工作量和寫我們自己的規則差不多（見第 6 節）。

## 5. 為什麼目前選擇自己的 Python 規則

1. **成績：** 在雙方都沒調整過的盲測集上，F1、不確定、緊急警訊和兩個新欄位都比較好。
2. **語言：** 使用者用中文和英文輸入，medspaCy 不支援中文，中文的部分仍然需要自己的規則。如果兩套並用，維護成本會加倍，而且中英文的行為會不一致。
3. **依賴和環境：**
   - medspaCy 需要 spaCy 和大約 35 個套件，研究環境總共 69 個套件。
   - 它的編譯依賴（PyRuSH、quicksectx、pysimstring）沒有 Python 3.14 的預編譯版本。
   - 正式環境的 API 目前只依賴 fastapi、pydantic、uvicorn。
4. **可解釋、可追溯：** 每條規則都是 `symptom_lexicon.py` 裡的一行資料，錯誤可以直接追到是哪一條規則造成的，UI 也會顯示判斷的依據。
5. **工作量：** 要讓 medspaCy 達到同樣的水準，需要補上 just、only、maybe 等規則，並處理症狀詞裡的否定字。這些工作和維護自己的規則差不多。

## 6. 借鑑了什麼

**已經在 v3 實作的部分**（只借用概念，沒有引入套件）：
- 把一個症狀拆成**彼此獨立的欄位**，例如「過去有發燒」是 status present 加上 temporality past，而不是改成 absent。這是 ConText 的核心概念。
- **experiencer（FAMILY）：** 我們分得更細，有 self、family、other，並且讓代名詞指回前面提到的人。
- **temporality（HISTORICAL）：** 我們另外加了 resolved（「已經好了」），而且「since last week」這種表示發病起點的時間算 current。

**未來可以借鑑的部分：**
- **雙向的否定範圍和更完整的否定說法**：例如「wouldn't call it」、「it isn't X, it's Y」、「說不上是」。盲測時 medspaCy 在這裡比較好。
- **用「方向 + 範圍上限」描述每個提示詞**：例如往前或往後、最多幾個詞，取代目前用逗號、句點切片段的作法。這樣可以處理問句後面接答句的情況，例如「Fever? Nope.」。
- **Pseudo-negation（偽否定）**：例如「not only」、「no increase」，明確列出「看起來像否定、但其實不是」的說法。
- **Section detection（段落偵測）**：如果將來要處理比較長的病史敘述，可以先分段，例如「過去病史」和「目前症狀」。

## 7. 技術決策與取捨

| 決策 | 選擇 | 放棄了什麼 | 理由 |
|---|---|---|---|
| 正式環境的擷取器 | 自己寫的規則 | 成熟套件的社群維護、現成的臨床規則 | 支援中文、成績比較好、依賴少、可解釋 |
| medspaCy 的位置 | 獨立的 Python 3.12 研究環境 | 和主環境共用 | 主環境是 3.14，medspaCy 裝不上；研究工具也不應影響正式環境 |
| 新欄位如何加入 API | 新增可省略的欄位 `experiencer`、`temporality` | 直接改 status 的意思（例如過去的症狀改成 absent） | 舊的 UI 和測試不會受影響；資訊沒有遺失，可以之後再決定怎麼用 |
| 緊急提示要不要看新欄位 | 暫時**不看**：家人的、過去的緊急警訊照樣觸發 | 減少不必要的提示 | 漏掉緊急情況的代價比較高；這是醫療規則，**要等專業人員確認** |
| 研究依賴的版本管理 | 一個 `requirements-research.txt`，用 `python_version < "3.14"` 限定 medspacy；完整版本清單另外存檔 | 另外建一個 medspaCy 專用的 requirements 檔 | 檔案少、用途清楚；兩個環境都實測可以解析 |

## 8. 環境與重現方式

- 研究環境：uv 管理的 CPython 3.12.14，`.venv-research/`（不放進 git），medspacy 1.3.1、spacy 3.8.18、numpy 2.5.5。完整清單：[benchmarks/medspacy-env-py312.txt](benchmarks/medspacy-env-py312.txt)。
- 重建方式見 `backend/requirements-research.txt` 開頭的註解，或 `backend/README.md` 的「Research: medspaCy comparison」。
- 為什麼要另外建環境：那三個套件沒有 3.14 的預編譯版本，只能從原始碼編譯，但這台 Mac 編譯不了 C++。
  - 原因：Command Line Tools 留下了一個舊的 `usr/include/c++/v1` 資料夾，裡面只剩 3 個檔案。clang++ 看到這個資料夾存在，就不會改用 SDK 裡完整的標準標頭檔。
  - 這是開發機器的問題，跟專案無關。暫時的解法是 `CPLUS_INCLUDE_PATH="$(xcrun --show-sdk-path)/usr/include/c++/v1"`。

## 原始輸出

| 檔案 | 內容 |
|---|---|
| [benchmarks/medspacy-vs-rules-v2-raw.txt](benchmarks/medspacy-vs-rules-v2-raw.txt) | 第一次比較：規則 v2、開發集和挑戰集，以及每一句的差異 |
| [benchmarks/medspacy-vs-rules-v3-raw.txt](benchmarks/medspacy-vs-rules-v3-raw.txt) | 第二次比較：規則 v3，加入盲測集和 FAMILY、HISTORICAL 欄位 |
| [benchmarks/blind-v1-raw.txt](benchmarks/blind-v1-raw.txt) | 盲測集：v3 和 v2 各一次的完整輸出 |
| [benchmarks/medspacy-env-py312.txt](benchmarks/medspacy-env-py312.txt) | 研究環境的套件版本 |
