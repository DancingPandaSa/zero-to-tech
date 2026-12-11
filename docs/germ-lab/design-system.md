# Germ Lab — Design System

> **Historical (GERM LAB! redesign proposals, 2026-12-05, written in Chinese; content kept as written).** The redesign is implemented and the project is now English-only; the design tokens in use are in `frontend/css/tokens.css`; see [frontend/README.MD](../../frontend/README.MD).

> **Little Germs, Big Data.**
> 狀態：提案，等待你選擇設計方向（§3）。

---

## 1. 設計原則

1. **資料先於裝飾。** 角色、動畫、手繪筆觸都不能改變數值的閱讀方式。圖表的資料標記（線、柱、點）一律用精確幾何繪製。
2. **可愛但誠實。** 每個角色說的話都必須符合資料的實際意義。例如 Germ Radar 的偵探可以說「這週 ILI 比 baseline 高」，不能說「流感要爆發了」。
3. **不只靠顏色傳達資訊。** 每個系列都有顏色 + 形狀 + 線型 + 直接標籤；警示都有文字說明。
4. **動畫是回饋，不是表演。** 只在使用者操作、資料載入完成或狀態改變時播放；`prefers-reduced-motion` 時全部改為靜態。
5. **自己的視覺識別。** 參考 rubber-hose 卡通、neo-brutalism、手繪風格這三種**風格類型**，不複製任何單一網站或知名角色。

---

## 2. 參考研究

### 2.1 Rubber Hose UI（[repo](https://github.com/finktheartist/rubber-hose-ui) · [live](https://rubber-hose-ui.vercel.app/)）

**是什麼：** 11 個 UI 控制元件，每個都畫成 1930 年代橡皮管動畫風格的角色（按鈕是被打扁的圓頂、slider 是長號、progress 是會流汗的溫度計）。底層都是真正的表單控制元件，支援鍵盤和螢幕閱讀器。MIT 授權。

**值得學的：**
- 「每個控制元件都是一個角色，而且會對操作做出反應」這個概念。
- 墨線粗細不均、平塗色加水彩質感、四指白手套。
- 所有角色跟著**同一個節拍**彈跳（共用 clock），讓整個畫面像同一部卡通。
- 角色會「說話」（`el.line` / `hose:line` event），可以接到 `aria-live`。
- 無障礙：畫在真正的 `<input>` 上，不是用 div 假裝。

**整合評估：**

| 項目 | 評估 |
|---|---|
| 技術形式 | Web Components（custom elements），沒有其他依賴，也不需要 build |
| 檔案大小 | 每個 95–210 KB，其中 core 約 80 KB，由第一個載入的元件設定 `window.RubberHose` 後共用 |
| SSR / static export | 會用到 `window`，必須只在 client 端載入：`"use client"` + `next/script strategy="lazyOnload"`，或在 `useEffect` 中動態載入 |
| React 19 | 支援 custom elements 的屬性與事件，可以用一層薄的 React wrapper 包起來 |
| 安裝方式 | `npx shadcn add finktheartist/rubber-hose-ui/<name>`，會把檔案放進 `public/rubber-hose-ui/`；也可以手動複製檔案。**兩種都會改專案，需先確認** |
| 風險 | 視覺風格非常強烈，全部引入會變成「別人的作品集」；每個元件都會增加 100 KB 以上 |

**建議：** 只挑最符合主題的 1–2 個（`hose-progress` 溫度計很適合「發燒」主題，`hose-toast` 可用於通知），放在非關鍵位置。**角色本身由 Germ Lab 自己設計**，只學它的手法，不使用它的角色。

### 2.2 RicoUI（[ricoui.com](https://ricoui.com/)）

**是什麼：** 設計師 Rico 的個人部落格與作品集，不是元件庫。內容包含設計風格指南（Neo-Brutalism、Brutalism、Retro / Vintage、Retro-futurism）、shadcn/ui 元件庫整理、Vibe Coding 指南，以及開源專案（[github.com/ricocc](https://github.com/ricocc)，例如 MIT 授權的 [uiineed-todo-list](https://github.com/ricocc/uiineed-todo-list)）。

**值得學的：**
- 《設計風格指南：新粗野主義》：粗黑框、硬陰影、高飽和色塊、不對稱排版。
- 個人作品集的呈現方式：用一種強烈風格貫穿全站，讓人一眼記住。
- uiineed-todo-list：手繪感外框 + 實心偏移陰影的小型 UI，和本專案方向接近。

**限制：** 本輪沒有找到可以直接引入的元件；首頁也沒有看到手繪風格的內容。只當**靈感與方法參考**。

### 2.3 其他方向

| 方向 | 特徵 | 對 Germ Lab 的用途 |
|---|---|---|
| Playful Neo-Brutalism | 3px 黑框、`6px 6px 0` 硬陰影、平塗色、大字標題 | 版面骨架：清楚、對比高、容易實作 |
| Hand-drawn UI | 抖動筆觸、紙張紋理、手寫字 | 裝飾層：標題底線、便利貼、空狀態插畫 |
| Retro Science Lab | 燒杯、顯微鏡、培養皿、示波器 | 場景與圖示語言，對應「Lab」這個名字 |
| Cartoon Infographics | 用角色帶出數字、對話框註解 | 圖表註解與 onboarding |

---

## 3. 三種設計方向

### Direction A — **Rubber Hose Lab**（1930 年代卡通實驗室）

> 黑白片時代的卡通科學家，在冒泡的燒杯旁做實驗。

| 元素 | 規格 |
|---|---|
| 氣氛 | 舊膠卷、紙張顆粒、略帶晃動的畫面；角色有白手套和橡皮管手腳 |
| 配色 | 底色 `#F6EBD0`（老紙）、墨色 `#1F1B16`、紅 `#C8402E`、芥末黃 `#E2B33C`、褪色青 `#5E8C83`；整體飽和度低、偏暖 |
| 字體 | 標題 **Chango** 或 **Bagel Fat One**（圓胖復古）；內文 **Atkinson Hyperlegible**；中文 **LXGW WenKai TC**（霞鶩文楷） |
| 卡片 | 像卡通片頭的標題卡：雙層墨框，四角有裝飾，標題放在橫幅緞帶上 |
| 圖表 | 墨線網格、粗線條、資料點是小圓臉；圖例做成劇院節目單 |
| 角色 | 完整的橡皮管風格：彎曲手腳、派餅形眼睛、白手套；待機時跟著節拍彈跳 |
| 互動 | 按鈕被按時會壓扁再彈回；頁面切換用「虹膜收縮」轉場；載入時偵探拿放大鏡走過去 |
| 優點 | 辨識度最高，作品集效果最強 |
| 缺點 | 製作成本最高（角色要分層繪製）；和 Rubber Hose UI 太像，容易被看成模仿；低飽和配色會讓圖表系列不好區分 |

### Direction B — **Petri Pop**（Playful Neo-Brutalism）

> 培養皿裡的貼紙派對：粗框、硬陰影、糖果色塊。

| 元素 | 規格 |
|---|---|
| 氣氛 | 乾淨、大膽、像貼滿貼紙的筆記本封面 |
| 配色 | 使用你提案的配色（奶油、墨黑、奶油黃、抹茶、蜜桃、薰衣草、珊瑚），詳見 §4 |
| 字體 | 標題 **Bricolage Grotesque**（800，可變字重）；內文 **Atkinson Hyperlegible**；數字 **Space Mono**（等寬，對齊表格）；中文 **Noto Sans TC** |
| 卡片 | `border: 3px solid ink`、`border-radius: 16px`、`box-shadow: 6px 6px 0 ink`；hover 時往左上移 2px、陰影變 8px |
| 圖表 | 粗線（3px）、實心色塊、黑框柱狀圖；直接在線尾標示系列名稱 |
| 角色 | 幾何化的扁平角色（圓、星、軟糖形），粗黑框，表情簡單 |
| 互動 | 卡片彈性進場（Anime.js spring）、按鈕按下時陰影縮成 0、數字滾動 |
| 優點 | 最容易做到 a11y 與 responsive；CSS 為主，實作成本最低；圖表最清楚 |
| 缺點 | Neo-brutalism 近年很常見，只用它會不夠有個人特色 |

### Direction C — **Germ Field Notebook**（手繪研究筆記本）

> 一本研究員的田野筆記：方格紙、膠帶、手寫註解和塗鴉。

| 元素 | 規格 |
|---|---|
| 氣氛 | 溫暖、像私人日記；每頁是一頁筆記 |
| 配色 | 底色方格紙 `#FBF7EE` + 淡藍格線；鉛筆灰 `#3A3A3A`；螢光筆黃、綠、粉作為重點色 |
| 字體 | 標題與註解 **Shantell Sans**（有 informal 可變軸，手寫感但可讀）；內文 **Atkinson Hyperlegible**；中文 **LXGW WenKai TC** |
| 卡片 | Rough.js 畫的抖動外框、紙膠帶貼角、輕微旋轉（±1°） |
| 圖表 | 資料用精確 SVG 繪製；只有標註（箭頭、圈選、手寫說明）是手繪 |
| 角色 | 鉛筆線稿塗鴉，像畫在筆記邊緣 |
| 互動 | 線條像被「畫出來」（stroke-dashoffset）；螢光筆劃過重點；翻頁轉場 |
| 優點 | 最貼近「研究、探索」的定位；手寫註解很適合解釋統計結果 |
| 缺點 | 容易顯得雜亂；Rough.js 外框在大量卡片時有效能成本；旋轉和抖動會降低可讀性 |

### 推薦：**B 為骨架 + A 的角色與互動 + C 的註解手法**

- **B（Petri Pop）作為版面與元件系統：** 最容易維持 a11y、responsive 和圖表清晰度，而且全部可用 CSS 完成。
- **A 的橡皮管角色作為個性層：** 只出現在角色、空狀態、載入、錯誤這些地方，不進入資料區。
- **C 的手寫註解作為解釋層：** 用來說明「這個高峰是什麼意思」「這不代表確診」。

這樣可以避免 B 太普通、A 太像 Rubber Hose UI、C 太亂的問題。以下 §4–§8 依照這個推薦撰寫；如果你選擇其他方向，我會再改寫這些章節。

---

## 4. 色彩系統（推薦方向）

### 4.1 Token

| Token | 值 | 用途 |
|---|---|---|
| `--gl-cream` | `#FFF5DF` | 頁面背景 |
| `--gl-paper` | `#FFFDF7` | 卡片底色（比背景略亮） |
| `--gl-ink` | `#292722` | 文字、框線、硬陰影 |
| `--gl-ink-muted` | `#6B6458` | 次要文字 |
| `--gl-butter` | `#FFDA78` | 重點色塊、Professor Germ |
| `--gl-matcha` | `#B7D9A1` | COVID（Covy）填色 |
| `--gl-peach` | `#FFC28C` | Flu A（Fluffy A）填色 |
| `--gl-lavender` | `#DCD0F5` | Flu B（Fluffy B）填色 |
| `--gl-coral` | `#F4A090` | 警示區塊底色 |
| `--gl-covy-deep` | `#2F6B3A` | COVID 線條、文字 |
| `--gl-flua-deep` | `#B4501A` | Flu A 線條、文字 |
| `--gl-flub-deep` | `#5B3FA0` | Flu B 線條、文字 |
| `--gl-alert` | `#B3261E` | 異常訊號文字、圖示 |

### 4.2 對比驗證（WCAG 2.x，實際計算）

| 組合 | 對比 | 結論 |
|---|---|---|
| ink on cream | 13.77 : 1 | ✅ AAA |
| ink-muted on cream | 5.40 : 1 | ✅ AA 一般文字 |
| ink on butter / matcha / peach / lavender / coral | 11.05 / 9.56 / 9.48 / 10.22 / 7.30 | ✅ 粉彩色塊上的文字一律用 ink |
| **粉彩色 on cream**（作為線條或文字） | 1.25 – 1.89 | ❌ **不可作為線條、圖示或文字**，只能當填色，而且要加 ink 外框 |
| covy-deep / flua-deep / flub-deep on cream | 5.90 / 4.72 / 7.28 | ✅ 可作為圖表線條（≥3:1）與文字（≥4.5:1） |
| alert on cream | 6.03 : 1 | ✅ |
| 既有 `#0D9488` / `#EA580C` on cream | 3.46 / 3.28 | ⚠ 只能用於圖形，不能用於文字，建議改用 deep 色 |

**你的提案配色可以保留**，但必須補上 deep 色作為線條和文字使用。粉彩色只能做背景和填色。

### 4.3 色覺辨識

綠色和橘色在紅綠色盲（deuteranopia）下可能難以區分，所以每個系列都要有三重編碼：

| 系列 | 顏色 | 線型 | 標記形狀 | 角色 |
|---|---|---|---|---|
| COVID-19 | covy-deep | 實線 | ● 圓 | Covy |
| Influenza A | flua-deep | 長虛線 | ▲ 三角 | Fluffy A |
| Influenza B | flub-deep | 點線 | ■ 方 | Fluffy B |
| ILI 症候群 | ink | 實線加粗 | ◆ 菱形 | Symptom Detective |
| Baseline | ink-muted | 細虛線 | 無 | — |

---

## 5. 字體

| 角色 | 字體 | 授權 | 說明 |
|---|---|---|---|
| Display | Bricolage Grotesque 800 | OFL | 有個性的 grotesque，可變字重 |
| 註解 / 角色台詞 | Shantell Sans | OFL | 手寫感，但辨識度高 |
| Body | Atkinson Hyperlegible | OFL | 為低視力讀者設計，字形容易區分 |
| 數字 / 表格 | Space Mono | OFL | 等寬，數字滾動動畫時不會跳動 |
| 中文 | Noto Sans TC（內文）、LXGW WenKai TC（註解，選用） | OFL | 中文字體很大，要用 `next/font` subset 並限制字重 |

全部透過 `next/font/google` 載入：build 時下載並自架字體，相容 `output: "export"`，執行時不會向 Google 送出請求。

字級：`clamp()` 響應式，body 最小 16px；行高 1.6；數字使用 `font-variant-numeric: tabular-nums`（既有程式已經這樣做）。

---

## 6. 元件語言

### 6.1 卡片

```css
.gl-card {
  background: var(--gl-paper);
  border: 3px solid var(--gl-ink);
  border-radius: 16px;
  box-shadow: 6px 6px 0 var(--gl-ink);
  padding: clamp(16px, 3vw, 28px);
}
.gl-card--covy { background: var(--gl-matcha); }   /* 色塊卡片 */
```

| 變體 | 用途 |
|---|---|
| `stat` | 大數字 + 角色頭像 + 一句說明 |
| `symptom` | 症狀卡片：圖示、名稱、百分比、可切換 |
| `alert` | 珊瑚底色、⚠ 圖示、**文字標題**（例如「高於 baseline」）、方法說明連結 |
| `note` | 手寫註解，用來解釋統計概念 |
| `synthetic-badge` | 「🧪 模擬資料」徽章，出現在每一張含有資料的卡片右上角 |

### 6.2 按鈕

- 3px 框 + 4px 硬陰影；`:active` 時往右下移 4px、陰影變 0（按下去的感覺）。
- `:focus-visible`：4px butter outline + 2px ink offset，任何底色上都看得到。

### 6.3 圖表

- 沿用 `InfectionTrends.jsx` 的模式：原生 SVG、`viewBox` 響應式、缺少分母時斷線、鍵盤 slider 顯示精確數值。
- 新增：每張圖下方有可展開的 `<table>` 版本（螢幕閱讀器與想看精確數字的使用者都需要）。
- 卡通元素只用在：圖例中的角色頭像、對話框形式的 tooltip、手寫的註解箭頭。
- 異常點：◆ 標記 + 垂直虛線 + 文字標籤「異常訊號」，**不只靠紅色**。

---

## 7. 角色系統

所有角色都是原創，用**幾何基本形狀**組成，方便以 SVG 繪製和製作動畫。只借用橡皮管卡通這個**風格類型**（白手套、彎曲手腳、派餅眼），不參考任何具體的既有角色。

| 角色 | 代表 | 形狀 | 顏色 | 個性 | 出現位置 |
|---|---|---|---|---|---|
| **Covy** | COVID-19 | 圓球 + 短棒狀突起（像皇冠的小圓點） | matcha / covy-deep | 活潑、愛熱鬧 | COVID 系列、圖例 |
| **Fluffy A** | Influenza A | 毛茸茸的蒲公英形，邊緣是鋸齒短毛 | peach / flua-deep | 急躁、跑很快 | Flu A 系列 |
| **Fluffy B** | Influenza B | 同 Fluffy A 但較小、較圓，是弟弟 | lavender / flub-deep | 安靜、慢半拍 | Flu B 系列 |
| **Professor Germ** | AI 助手 | 戴圓眼鏡的燒杯，頭頂冒泡泡 | butter | 博學、愛說「讓我們看看數據」 | Ask Professor、About |
| **Symptom Detective** | 症狀監測 | 戴獵鹿帽的放大鏡 | ink + cream | 謹慎、說話有保留 | Symptom Lab、Germ Radar、載入中 |

**台詞原則：** 病毒角色只說事實，例如「我這週在檢驗中出現 42 次」；偵探總是附上提醒，例如「這是訊號，不是結論」。

### 7.1 元件架構

```
components/mascots/
├── MascotBase.jsx        共用：SVG viewBox、尺寸、表情狀態、reduced-motion
├── parts/                Glove、HoseLimb、Eyes（共用部件）
├── Covy.jsx
├── FluffyA.jsx / FluffyB.jsx   共用 Fluffy 形狀，用 props 區分
├── ProfessorGerm.jsx
└── SymptomDetective.jsx
```

`<Covy mood="happy|worried|sleepy" size={64} animate />`：`mood` 控制表情，`animate` 預設為 true，偵測到 reduced-motion 時忽略。

角色**一律加上 `aria-hidden="true"`**，因為是裝飾。需要傳達的資訊一定要另外用文字呈現。

---

## 8. 互動與動畫

| 互動 | 實作 | Reduced motion |
|---|---|---|
| 卡片彈性進場 | Anime.js `stagger` + spring easing | 直接顯示 |
| 數字滾動 | 既有 `AnimatedNumber.jsx` | 直接顯示最終值 |
| 角色待機彈跳 | 共用一個 Anime.js timeline（同一個節拍，學 Rubber Hose UI） | 靜止 |
| 按鈕按壓 | CSS transform + shadow | 保留（只是位移，不算大幅動態） |
| 偵探載入動畫 | 放大鏡左右搜尋 + 「調查中…」文字 | 只顯示文字 |
| 卡通 tooltip | 對話框 + 小尾巴，用 focus 或 hover 觸發 | 保留，無動畫 |
| 異常警示 | 雷達掃描線經過時點亮 ◆ | 靜態 ◆ + 文字 |
| 空狀態 | 角色睡覺 + 「這段期間沒有資料」 | 靜態 |
| 錯誤訊息 | Professor Germ 打翻燒杯 + 具體原因 + 重試按鈕 | 靜態 |

統一做法：在 `lib/motion.js` 提供 `usePrefersReducedMotion()` hook，所有動畫元件都從這裡判斷，不要各自實作。

動畫時間：微互動 120–200ms，進場 400–600ms，任何動畫都不超過 1 秒，也不會無限閃爍。

---

## 9. 文案與資料標示規則

| 情境 | ✅ 這樣寫 | ❌ 不要這樣寫 |
|---|---|---|
| ILI 分類 | 「符合 WHO ILI 監測定義」 | 「疑似流感」「流感患者」 |
| 異常偵測 | 「高於 baseline 的異常訊號（EWMA）」 | 「疫情爆發」「流感來了」 |
| 症狀比較 | 「模擬資料中的症狀比例（示範參數）」 | 「COVID 比流感更常咳嗽」 |
| Lead-lag | 「在這份模擬資料中，ILI 領先陽性趨勢 N 天」 | 「症狀可以提早 N 天預測疫情」 |
| 頁尾 | 「Germ Lab 是個人學習專案。所有資料皆為模擬。非醫療建議。」 | — |
