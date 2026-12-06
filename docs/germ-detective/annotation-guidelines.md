# 症狀標註規範（v3）

> **Historical (v1–v3, written in Chinese; content kept as written).** The project is now English-only; current guidelines: [annotation-guidelines-v4.md](annotation-guidelines-v4.md).

這份規範定義每個症狀要標註哪些欄位，適用於：
- 擷取器 v3 的開發資料 `backend/tests/fixtures/symptom_context_dev.jsonl`；
- 獨立的盲測集 `backend/tests/fixtures/blind/`。

規範在寫程式**之前**完成，之後不能為了讓測試通過而修改。如果真的需要修改，要在文末的「修訂紀錄」寫明原因，而且所有評估集都要重新標註。

## 1. 每個症狀的四個欄位

參考 medspaCy ConText 的分法（negated、uncertain、family、historical），每個被提到的症狀有四個彼此獨立的欄位：

| 欄位 | 可能的值 | 預設值 | 意思 |
|---|---|---|---|
| `status` | present / absent / uncertain | — | 句子對這個症狀的說法是「有」、「沒有」還是「不確定」 |
| `experiencer` | self / family / other | self | 誰有這個症狀 |
| `temporality` | current / past / resolved | current | 症狀發生在什麼時候 |

另外，沒有被提到的症狀是 `unknown`，**永遠不能當成 absent**。

### 1.1 status：看句子的說法，不看時間

沿用 v1、v2 的慣例：
- 句子說「有」就標 `present`，即使是別人的症狀或過去的症狀。例如「Mild fever yesterday, now gone」的發燒標 `present`，時間另外標 `resolved`。
- 句子說「沒有」就標 `absent`。例如「Not coughing anymore」的咳嗽標 `absent`，時間標 `resolved`。
- 含糊的說法標 `uncertain`。例如 maybe、可能、不確定。

所以 status 只看說法是肯定還是否定，時間交給 temporality。這樣舊的開發集、挑戰集不需要重新標註。

### 1.2 experiencer：誰有這個症狀

| 值 | 什麼時候用 | 例子 |
|---|---|---|
| `self` | 使用者本人，包含「我們」 | I, me, my, we；我、我們、自己 |
| `family` | 家人和伴侶。沒有所有格的 kid、baby 也算，因為通常是在說自己的孩子 | my son, my wife, our baby, kid；兒子、女兒、小孩、寶寶、媽媽、老公 |
| `other` | 朋友、同事、鄰居等非家人，或身分不明的 he、she | my friend, coworker, she；朋友、同事、他、她 |

規則：
- 症狀屬於**它前面最近提到的人**。如果前面沒有提到任何人，就是 `self`。
- 代名詞（he、she、他、她）指向前面最近提到的家人或其他人。前面沒有的話，就標 `other`。

### 1.3 temporality：症狀發生在什麼時候

| 值 | 什麼時候用 | 例子 |
|---|---|---|
| `current` | 這次生病期間的症狀，包含還沒好的、剛開始的，以及最近幾天才發生的 | since yesterday, an hour ago, started a week ago, since last week；昨天開始、從上禮拜開始 |
| `past` | **以前**某一次的症狀，跟這次生病無關 | last month, two years ago, as a child, used to, history of；去年、上個月、小時候、以前、曾經 |
| `resolved` | 這次生病期間有過，但已經說好了、沒了 | gone, went away, no longer, anymore, cleared up；好了、退燒了、已經不咳了、沒了 |

規則：
- 時間詞前面如果有 since、started、began，或後面接開始、起，代表症狀從那時候開始、**到現在還在**，標 `current`。例如「since last week」、「上禮拜開始」。
- 症狀又回來了（symptoms_return），一律標 `current`。
- 只寫了時間、沒提到症狀的片段，套用到相鄰的症狀：
  - 「好了、沒了」這類說法通常放在症狀**後面**，所以套用到前一段。例如「Mild fever yesterday, now gone」。
  - 「去年、last year」這類說法通常放在症狀**前面**，所以套用到後一段。例如「Last year, I had pneumonia」。
- 相鄰的片段如果已經有自己的時間詞，就不套用。例如「I had a headache last month, but it is gone now」的頭痛標 past。
- 明確說「現在」的片段，例如 now、still、currently、現在、目前、還是，是 `current`，前一段的「去年」不會套用到它。例如「去年得過肺炎，現在只是咳嗽」的咳嗽標 current。
- 「上禮拜」這種 7 天以上、而且不是發病起點的時間，標 `past`。這是主觀的分界，在這裡固定下來，以免標註時前後不一致。

### 1.4 同一個症狀提到不只一次

- status 依照 present > uncertain > absent 的優先順序決定，這是 v2 原本的合併規則。
- experiencer 和 temporality 跟著**勝出的那一次**。
- 如果 status 相同，優先取「本人（self）而且是現在（current）」的那一次，因為那是對使用者最有用的資訊。例如「我以前有氣喘，現在會喘」標 current。如果還是一樣，用**第一次**提到的。

### 1.5 不在這次範圍內的情況

以下情況不標註，或者沿用 v2 的規則：
- 打錯字；
- 反諷；
- 跨好幾句的複雜指代，例如「My son and my wife are sick. She has a fever」。

## 2. 緊急警訊的處理（待確認的醫療業務規則）

目前的行為：只要緊急警訊是 present 或 uncertain，不論是誰、什麼時候發生，都會觸發緊急提示。

- **family / other：** 照樣觸發。其他人也可能需要立刻就醫。
- **past / resolved：** 目前**也照樣觸發**，這是偏保守的做法。例如「以前抽搐過」要不要觸發緊急提示，屬於醫療判斷，**還要請醫療專業人員確認**，程式不自行決定。

所以評估指標的「緊急警訊 recall」是計算所有 present 或 uncertain 的緊急警訊，不分人和時間。

## 3. 盲測集的寫法（先寫規範，再寫句子）

- **順序：** 先完成擷取器 v3，把規則檔的 SHA-256 記錄下來作為凍結版本，然後才寫盲測集，寫完存檔後**只執行一次**。
- **份量：** 中文、英文各 50 句。涵蓋的類型如下，數量是大約的目標：

| 類型 | 每種語言大約幾句 |
|---|---|
| 一般的有症狀描述 | 10 |
| 否定，包含範圍、後置否定、雙重否定 | 8 |
| 不確定 | 6 |
| 家人的症狀 | 6 |
| 其他人的症狀 | 4 |
| 過去的症狀 | 5 |
| 已經好了的症狀 | 5 |
| 緊急警訊，包含少見的說法 | 10（可以和上面的類型重疊） |
| 沒有症狀、閒聊 | 2 |

- **限制：** 擷取器和盲測集都是同一位作者（Claude）寫的，作者知道規則的內容。所以盲測集只能防止「看了結果再改規則」，不能防止寫句子時下意識避開難的說法。最可靠的做法是請**沒看過規則的人**另外寫一組。
- **不能拿來調整規則：** 如果之後根據盲測集的錯誤修改規則，這份盲測集就要改稱為開發資料，並且另外寫一份新的盲測集。

## 修訂紀錄

- 2026-12-06：初版。在寫盲測集之前，於實作時補上兩條規則：status 相同時優先取 self 和 current（1.4），以及明確的「現在」會阻擋相鄰片段的時間詞（1.3）。
