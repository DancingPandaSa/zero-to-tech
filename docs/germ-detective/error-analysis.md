# Germ Detective 症狀擷取：錯誤分析

> **Historical (v1–v3, written in Chinese; content kept as written).** The project is now English-only; current extractor and its error analysis: [symptom-extractor-v4.md](symptom-extractor-v4.md), [benchmark-v4.md](benchmark-v4.md).

## 為什麼需要第二份評估集

`backend/tests/fixtures/symptom_eval.jsonl`（120 句）是**開發集**：句子和規則一起寫出來，規則也照它調整過，所以 118/120 的成績不代表實際表現。

`backend/tests/fixtures/symptom_challenge.jsonl`（60 句，中英文各 30）是**挑戰集**：在規則固定之後才寫，**寫完、存檔後才第一次執行**。它刻意收錄比較難的說法：
- 打錯字、口語和俚語；
- 描述別人的症狀（「我兒子…」）；
- 「Neither…nor」和「X 沒有」這類後置否定；
- 中英夾雜、簡體中文、中文數字；
- 疑問句、與時間有關的描述；
- 罕見說法的緊急警訊。

**限制：** 挑戰集和規則是同一位作者（Claude）寫的，所以它不是真正獨立的測試集。最可信的做法是請沒看過規則的人另外寫句子。

標註慣例沿用開發集：
- 提到最近有過的症狀算 present，明確否認算 absent，含糊的說法算 uncertain。
- 只有說清楚起始時間或「持續 N 天」時才標 duration。有兩個時長的句子不標。
- 「鼻塞」標為 runny_nose，因為 CDC 把 runny or stuffy nose 列為同一項。

## 第一次執行（v1，規則未修改，2026-12-05）

```
python -m scripts.evaluate_extractor tests/fixtures/symptom_challenge.jsonl
```

| 指標 | 開發集 | **挑戰集 v1** |
|---|---|---|
| 句子完全正確 | 118/120 | **35/60** |
| Present precision | 1.000 | 0.898 |
| Present recall | 0.994 | 0.716 |
| 否定（absent）正確率 | 1.000 (38/38) | **0.643 (9/14)** |
| Uncertain 正確率 | 1.000 (10/10) | 0.500 (2/4) |
| 時長正確率 | 0.964 (27/28) | 1.000 (5/5) |
| **緊急警訊 recall** | 1.000 (35/35) | **0.600 (12/20)** |

**結論：** 開發集的成績明顯高估了實際表現。最嚴重的是緊急警訊漏抓了 8 個，還有 4 句因為否定判斷錯誤，把「沒有」變成「有」。

### 錯誤分類

| 類別 | 案例 | 風險 |
|---|---|---|
| **A. 緊急警訊的說法不在詞彙表中** | 「gasping for air」、「上氣不接下氣」、「hasn't peed」、「elephant sitting on my chest」、「胸口像被大石頭壓住」、「嘴唇看起來有點紫紫的」、「pain in my stomach won't go away」、「好了兩天之後咳嗽又回來」 | **高**：漏掉緊急警告 |
| **B. 後置否定和 neither/nor** | 「Headache yes, fever no.」、「頭痛有，發燒沒有。」、「Neither fever nor chills」 | **高**：否認的症狀被當成有 |
| **C. 否定範圍延伸太遠** | 「no fever no cough just a headache」：頭痛被誤判為沒有 | 中 |
| **D. 含糊的否認** | 「I don't think I have a fever」、「应该没有发烧」（應為 uncertain）、「I wouldn't say I'm short of breath」、「我不覺得喘」（應為 absent） | 中 |
| **E. 一般症狀的說法缺漏** | 「throat is killing me」、「nose won't stop running」、「run down」、「stuffy nose」、「鼻塞」、「sniffle」、「muscles sore」、「肌肉痠」 | 低：可以用症狀卡補上 |
| **F. 打錯字** | 「Fevr and coff」 | 低：**不修**，模糊比對容易造成誤判 |
| **G. 時間轉折** | 「No headache today, but yesterday it was bad」、「今天沒有頭痛，但昨天痛得很厲害」 | 低：**不修**，「昨天有、今天沒有」該算哪一種本身就有爭議 |

## 修正（v2，2026-12-05）

修正後，挑戰集已經被用來調整規則，**不能再當作獨立測試**；v1 的數字才是比較誠實的估計。

| 類別 | 修正方式 | 檔案 |
|---|---|---|
| A | 補上詞彙：gasping for air、上氣不接下氣、hasn't peed、sitting on my chest、pain in my stomach … won't go away 等。新增**長間隔**語法 `" ~ "`（英文最多 6 個字、中文最多 6 個字），只用在兩端都很明確的詞，例如「嘴唇 ~ 紫」、「胸口 ~ 壓」、「好了 ~ 又回來」 | `symptom_lexicon.py` |
| A（附帶） | 長間隔中間如果有其他症狀，仍然要抓到：只有詞彙本身會被標記為已比對，間隔部分不算。原本「好了兩天之後咳嗽又回來」的咳嗽會被吞掉 | `symptom_extractor.py` `_anchor_spans` |
| B | 如果子句裡症狀後面只剩一個否定詞，就判為 absent，例如「fever no」、「發燒沒有」。另外把 neither、nor 加入否定詞 | `POSTPOSED_NEGATIONS`、`NEGATION_CUES` |
| C | just、only、就是、只有、只是 會結束否定範圍；「not just a cough」仍然判為 present | `SCOPE_RESET_CUES` |
| D | 「don't think」、「應該」視為 uncertain。「wouldn't say I'm」、「don't feel」、「不覺得」視為否定；英文否定詞本身包含代名詞，所以後面的「I'm」不會結束否定範圍 | `UNCERTAINTY_CUES`、`NEGATION_CUES` |
| E | 補上 stuffy nose、鼻塞、sniffle、run down、muscles … sore、肌肉痠、throat … killing 等 | `symptom_lexicon.py` |

另外新增防止誤判的測試，例如「came back from school」、「他又回來了」都不能觸發 symptoms_return。

| 指標 | 開發集 v2 | 挑戰集 v2（已用於調整，僅供參考） |
|---|---|---|
| 句子完全正確 | 118/120（不變） | 57/60 |
| Present precision / recall | 1.000 / 0.994 | 1.000 / 0.946 |
| 否定正確率 | 1.000 (38/38) | 1.000 (14/14) |
| 緊急警訊 recall | 1.000 (35/35) | 1.000 (20/20) |

刻意不修的剩下 3 句：「Fevr and coff」（類別 F），以及中英文各一句「今天沒有、昨天有」的頭痛（類別 G）。

## 與 medspaCy 的比較（2026-12-06）

完整的方法、結果、限制和決策都整理在 [medspacy-benchmark.md](medspacy-benchmark.md)，原始輸出在 `benchmarks/`。

## 獨立盲測（2026-12-06）

規則 v3 凍結之後，用新寫的盲測集（共 100 句，中英文各 50 句）執行一次：
- 只看 status 時，63/100 句完全正確。
- **緊急警訊 recall 只有 0.367（11/30）。**

詳見 [blind-benchmark.md](blind-benchmark.md)。這證實了上面「開發集的成績明顯高估實際表現」的結論，而且高估的程度比挑戰集顯示的更嚴重。

## 下一步

- **最重要：** 請沒看過規則的人寫 50–100 句新的描述，作為下一份盲測集（v2）。盲測集 v1 由同一位作者撰寫，見 [blind-benchmark.md](blind-benchmark.md) 的限制。不要先看結果再改標註。
- 每次修改規則都要同時執行兩個評估集，確認開發集沒有退步。
- 漏掉緊急警訊的風險無法靠詞彙表完全消除。UI 會在有症狀時主動追問「呼吸困難」，而症狀卡和一般就醫建議會出現在每一次回應裡，這兩者是額外的保護。
