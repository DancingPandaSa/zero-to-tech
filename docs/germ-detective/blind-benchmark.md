# 症狀擷取器：獨立盲測（Blind set v1）

> **Historical (v1–v3, written in Chinese; content kept as written).** The project is now English-only; blind v1 was blind for v3 only; current results: [benchmark-v4.md](benchmark-v4.md).

## 為什麼需要盲測集

前兩份評估集都已經被用來調整規則，所以它們的成績不能代表實際表現：
- 開發集（`symptom_eval.jsonl`）：規則是照著它寫的。
- 挑戰集（`symptom_challenge.jsonl`）：v1 第一次執行之後，規則就照它修改過了。詳見 [error-analysis.md](error-analysis.md)。

盲測集的目的是在規則**凍結之後**，用從來沒有影響過規則的句子，得到一個比較誠實的估計。

## 流程與可追溯性

1. **先訂規範。** [annotation-guidelines.md](annotation-guidelines.md) 定義了四個欄位（status、experiencer、temporality、未提及＝unknown）和盲測集的寫法。
2. **實作 v3。** 只用開發資料調整規則：新的 `symptom_context_dev.jsonl` 40 句，加上原本的兩份評估集和單元測試。
3. **凍結規則**（2026-12-06 09:07 +08:00），記錄 SHA-256：
   - `services/symptom_extractor.py`：`91680add…2029eca`
   - `services/symptom_lexicon.py`：`cd6f3ed3…40930d0`
4. **寫盲測集**（09:09）：`backend/tests/fixtures/blind/symptom_blind_v1.jsonl`，中英文各 50 句，SHA-256 `178842d5…3efa96`。
5. **每個規則版本只執行一次。** 結果原封不動存在 [benchmarks/blind-v1-raw.txt](benchmarks/blind-v1-raw.txt)。
6. **防止事後修改。** `backend/tests/test_blind_set.py` 會比對 hash，盲測集被改動就會失敗。這個測試**刻意不設分數門檻**，以免有人為了讓測試通過而調整規則。

所有 hash 都記錄在 `backend/tests/fixtures/blind/MANIFEST.json`。

**基準線（v2）：** 加入 experiencer 和 temporality 之前的規則副本（hash 也記錄在 MANIFEST）。它沒有這兩個欄位，所以評估時一律視為預設值 self / current，相當於「永遠猜預設值」的基準。

> 執行紀錄：v2 第一次執行時，因為匯入路徑設定錯誤，程式還沒開始評估就失敗了，沒有產生任何分數。修正路徑後執行一次，這是 v2 唯一的一次結果。

## 結果

```
cd backend && python -m scripts.evaluate_extractor tests/fixtures/blind/symptom_blind_v1.jsonl
```

| 指標 | v2（基準） | **v3（凍結版）** | v3 英文 | v3 中文 |
|---|---|---|---|---|
| 句子完全正確（含 who / when） | 33/100 | **56/100** | 28/50 | 28/50 |
| 句子完全正確（只看 status） | 63/100 | 63/100 | 32/50 | 31/50 |
| Present precision | 0.895 | 0.895 | 0.907 | 0.884 |
| Present recall | 0.740 | 0.740 | 0.750 | 0.731 |
| **Present F1** | 0.811 | **0.811** | 0.821 | 0.800 |
| 否定（absent）正確率 | 0.583 (14/24) | 0.583 (14/24) | 7/12 | 7/12 |
| 不確定（uncertain）正確率 | 0.667 (8/12) | 0.667 (8/12) | 4/6 | 4/6 |
| Experiencer 正確率（有找到的症狀） | 0.802 (85/106) | **0.981 (104/106)** | 53/54 | 51/52 |
| … 家人或其他人的 recall | 0 / 28 | **19 / 28** | 10/14 | 9/14 |
| Temporality 正確率（有找到的症狀） | 0.849 (90/106) | **0.943 (100/106)** | 50/54 | 50/52 |
| … 過去或已好的 recall | 0 / 20 | **10 / 20** | 4/10 | 6/10 |
| **緊急警訊 recall** | 0.367 (11/30) | **0.367 (11/30)** | 6/15 | 5/15 |

指標的定義：
- **Present P/R/F1：** 以「每句 × 每個症狀」為單位，只計算 present。
- **Experiencer、Temporality 正確率：** 只計算擷取器**有找到**的症狀（n＝106）。沒找到的 34 個已經算在 recall 裡，不重複扣分。
- **「家人或其他人」、「過去或已好」的 recall：** 只看非預設值的部分。因為大多數症狀本來就是 self / current，只看整體正確率會被預設值灌高。

## 這些數字代表什麼

1. **之前的分數嚴重高估。** 開發集 98% 的句子完全正確，挑戰集 v1 是 58%，盲測集（只看 status）是 63%。
2. **緊急警訊只抓到 37%，這是最重要的發現。** 挑戰集 v1 也只有 60%。少見的說法幾乎都抓不到，例如「cannot catch my breath」、「吸不到空氣」、「天旋地轉」、「叫也叫不太醒」。所以安全性**不能**依賴擷取器，必須靠 UI 的保護：主動追問呼吸困難、每次都顯示的症狀卡，以及一般就醫建議。
3. **v3 的 who / when 有效，但只在擷取器找到症狀之後。**
   - 有找到的症狀中，experiencer 98%、temporality 94% 正確。
   - 但「過去或已好」只抓到一半，因為很多時間說法不在詞彙表裡。
4. **v3 沒有改變 status 的判斷。** v2 和 v3 的 status 指標完全相同，符合「保持 API 相容、不破壞既有行為」的要求。

## 錯誤分析（只記錄，不用來調整規則）

v3 共 51 個錯誤（以「句子 × 欄位」計算）：

| 類別 | 數量 | 例子 | 影響 |
|---|---|---|---|
| **A. 詞彙缺漏**（症狀沒找到） | 34 | 「wiped out」、「tummy hurts」、「chest feels tight」、「migraines」、「cannot catch my breath」、「needed to pee」、「room is spinning」、「卡卡的」、「没精神」、「意識很混亂」、「吸不到空氣」、「沒有小便」、「虛弱到下不了床」、「體溫三十八度五」（中文數字）、「退燒了」 | recall 下降；其中 19 個是緊急警訊；有 7 個是 absent 或 uncertain，因為沒找到所以也拉低了否定和不確定的正確率 |
| **B. 否定判斷錯誤** | 6 | 問句加答句：「Fever? Nope.」、「發燒？沒有。」（問號把句子切開，否定詞落在另一段）。否定說法本身：「wouldn't call it a sore throat」、「說不上是喉嚨痛」。對比句：「It isn't my throat that hurts」、「不是喉嚨痛，是頭痛」 | **把沒有說成有**，precision 下降 |
| **C. 不確定判斷錯誤** | 1 | 「Could be a sore throat starting, maybe.」：could be 不在詞彙表，maybe 又在逗號後面 | 不確定被當成有 |
| **D. 標註邊界不清** | 2 | 「呼吸很急很喘」只標了 trouble_breathing，但「喘」也算 shortness_of_breath；「肌肉痛到幾乎沒辦法走路」只標了 severe，但「肌肉痛」也被抓到 | 規範沒有寫清楚「嚴重版本」和「一般版本」能不能同時標，**這是規範的問題，不完全是擷取器的錯** |
| **E. 人物詞缺漏** | 2 | 「My little boy」（little 把 my boy 隔開）、「我家老二」（排行的稱呼） | experiencer 錯誤 |
| **F. 時間詞缺漏** | 6 | 「before, back in 2019」、「when he was a baby」、「國中的時候」、「當嬰兒的時候」，以及縮寫「Cough's gone」、「completely gone」 | temporality 錯誤 |

## 限制

- **同一位作者。** 規則、規範、盲測集都是同一位作者（Claude）寫的，寫句子的時候知道規則的內容。盲測集只能防止「看了結果再改規則」，不能防止寫句子時下意識的偏向。不過盲測的成績比挑戰集還差，至少沒有明顯「寫得太容易」。
- **份量小。** 每種語言只有 50 句，緊急警訊只有 30 個，指標的信賴區間很寬。例如 11/30 的 95% 區間大約是 0.22–0.55。
- **句子是寫出來的，不是真實使用者的輸入。** 沒有包含打錯字、很長的敘述和多輪對話。

## 下一步（建議，尚未執行）

1. **不要拿盲測集 v1 修規則。** 如果要改善上面的錯誤類別，要另外寫新的開發句子（不能抄盲測的句子），做成規則 v4。
2. v4 凍結之後，要有**新的**盲測集 v2，最好請沒看過規則的人來寫。盲測集 v1 之後只能當作 v4 的開發參考，並在 MANIFEST 註明「已用於調整」。
3. 請醫療專業人員確認：過去或已經好了的緊急警訊，要不要觸發緊急提示（見 annotation-guidelines §2）。
4. 在規範中寫清楚：「嚴重版本」和「一般版本」能不能同時標註（錯誤類別 D）。
