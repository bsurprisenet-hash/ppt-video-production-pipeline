---
name: ppt-video-production-pipeline
description: 把 PowerPoint／簡報重製成旁白宣傳影片的端到端流程：逐頁 B-roll（即夢 Seedance／HeyGen）、文字圖層與統一玻璃卡片、逐頁 ffmpeg 合成、全片串接與響度標準化、繁體字幕與旁白稿、AI 背景音樂生成與低電平混音、CDN 交付及 Google Drive 素材庫歸檔與英文命名。當用戶要求「PPT／簡報轉影片」、「加旁白／配音」、「加字幕」、「加背景音樂」、「改善 B-roll 重複感」、「素材庫命名／歸檔」時使用。
---

# 簡報轉旁白影片製作流程（PPT → Narrated Video）

## 適用場景

- 把 10–20 頁簡報（PPT／PDF）重製成 3–10 分鐘旁白影片：每頁一張 AI B-roll 背景 + 逐項淡入文字 + 旁白 + 字幕 + 輕背景音樂。
- 需要「路演／Keynote 版面感」：左側文字欄 + 統一玻璃卡片 + 右側保留 B-roll 動態。
- 交付：完整 MP4（CDN 連結）、繁體字幕（SRT）、字幕清單、旁白文字版、Google Drive 素材庫歸檔。

## 不可跳過的批准閘門（每個專案必須逐項取得用戶明確批准）

1. **腳本／Storyboard**：完整寫出即夢生成腳本與分鏡，經批准才可消耗 credits。
2. **配音**：任何新配音必須先給用戶試聽（或沿用已批准 voice ID）。
3. **B-roll 生成**：列明每頁 credits（Seedance 2.0 mini 720p ≈ 90 credits／頁），批准後才提交。
4. **設計示範**：任何版面／遮罩／卡片改動，先出一頁 UI 效果圖或對比圖，批准後才全片重出。
5. **背景音樂**：先交試聽檔（MP3），批准後才混入成片。
6. **每次交付**：完成後必須發 CDN 連結 + 更新 Google Drive，並清楚標示版本。

## 交付物清單（每專案）

| 檔案 | 說明 |
|---|---|
| `<PROJECT>_完整版_v<N>.mp4` | 1920×1080、30fps、H.264、AAC 192k、−16 LUFS／TP −0.8 dBTP |
| `<PROJECT>_字幕_繁體_完整版.srt` | 繁體、TVB 劇集風格單行、無重疊、最短 0.8s |
| `<PROJECT>_字幕清單_繁體_完整版.md` | 逐條字幕對照 |
| `<PROJECT>_旁白文字版本_繁體_完整版.md` | 按頁分段旁白稿 |
| `<PROJECT>_背景音樂_試聽_v<N>.mp3` | 音樂試聽（−17 LUFS） |
| `deck.pptx` / `deck.pdf` | 原始簡報存檔 |
| 素材庫歸檔 | 依「素材庫結構」章節上載並更新索引 |

## 全流程

### Phase 0 — 立項與素材盤點
- 收集：原始簡報、用戶自製樣片（如有）、既有配音 ID、品牌色／Logo、授權範圍（可否生成虛擬人物）。
- 若用戶已有合格樣片（例如 WhatsApp 自製首兩頁），沿用該段為片頭，只重製其餘頁，最後串接。

### Phase 1 — 逐頁文字與旁白稿
- 由簡報抽每頁：眉標、主標題、2–6 個要點（編號 01/02/03）、註腳。
- 旁白逐頁對應，取得每頁旁白時長（切點時間表）。
- 產出「頁面—旁白—B-roll—文字動畫對照表」，列明每頁 B-roll 內容與文字逐項淡入時間。

### Phase 2 — 旁白配音
- 用 HeyGen（voice ID 由用戶提供）生成每頁旁白；逐頁切段（`pages/pX_n.wav`）並 loudnorm 至 I=−15.5／TP=−1.0。
- 片頭樣片音軌做 loudnorm + 0.6s fade in。試聽閘門 → 批准後才繼續。

### Phase 3 — B-roll 生成（即夢 Seedance）
- 每頁 1 張圖 + 1 條 15 秒片段（Seedance 2.0 mini、720p、60fps 源）。
- 提交前必須有完整腳本＋Storyboard 批准；下載後存 `jimeng/img/`、`jimeng/vid/`。
- 命名：`<PROJECT>_p<NN>_broll_seedance2mini_v01.mp4`。

### Phase 4 — 文字圖層設計
- 1920×1080 PNG（透明底），逐項一張圖層：`p<NN>_head.png`、`p<NN>_b1..bN.png`。
- 版式：左邊距 130px；眉標（例：`LPC ／ HKGBCA　AS & TD COMPANY PI`）；主標題 NotoSerifCJK-Bold；正文 NotoSansCJK；金色 #D6B26A；白字 #FFF；頁碼右下 `NN / 12`。
- 字級自適應：內容過長自動縮至 0.78–1.0 級；文字加柔和陰影（offset 2–3px、alpha 150–175）。

### Phase 5 — 遮罩／玻璃卡片（統一尺寸）
- **統一卡片**：`x 76–1420`、`y 46–1002`、圓角 28、填色 rgba(4,10,20,158)（約 62% 不透明）、金邊 rgba(214,178,106,42) 2px、整體高斯模糊 2px、邊框模糊 1.2px。
- **輕遮罩**（卡外背景用）：左側 plateau 520px、alpha 96、衰減至 1500px、全畫面 +12、底部 y820 起 +46。
- 卡片必須覆蓋**全部文字**（含最長一行）；頁碼留在卡外。
- 純壓暗（不用卡片）方案：plateau 760、alpha 232、+30、指數 0.9、底部 +68。
- 用 `scripts/make_glass_card.py` 生成每頁底圖 `p<NN>_bg_card.png`。

### Phase 6 — 逐頁合成（ffmpeg）
重點（完整 filter graph 見 `references/ffmpeg-recipes.md`）：
- B-roll 循環延展：`-stream_loop 5 -i pX.mp4` → `setpts=1.1*PTS,fps=30,scale=1920:1080` → `split=n` → 每段不同起始相位（相隔 99 frames）＋不同 crop 推拉＋不同速度（1.0/1.16/0.94/1.08/1.0）→ `xfade=1.6s`。
- 圖層淡入：`fade=t=in:st=T:d=0.7:alpha=1` + 20px 上移 easing。
- 編碼：`-c:v libx264 -preset slow -crf 19 -maxrate 18M -r 30 -c:a aac -b:a 192k`。
- **記憶體警告**：避免 `loop` 濾鏡（會快取整段片，食 8GB+）；不要同時跑兩個 ffmpeg（會被 OOM 殺）。

### Phase 7 — 全片串接與響度
- `ffmpeg -f concat -safe 0 -i concat.txt -c copy <PROJECT>_完整版_vN.mp4`
- 驗證：`ffprobe` 時長／解析度；`loudnorm` 量度目標 −16 LUFS／TP −0.8 dBTP；抽 4–6 個時間點核對畫面。

### Phase 8 — 字幕與旁白稿
- 用逐句轉錄 JSON + 字元位置↔時間映射，做靜音吸附、最短 0.8s、防重疊，再 opencc s2hk 轉繁體。
- 格式：TVB 劇集風格單行、每句一條、無多行重疊。

### Phase 9 — 背景音樂
- 用 `generate_music`（無 vocals 參數）分 3 段生成（每段 ≤184s），鎖定 BPM、調性、配器、製作質素；情緒／結構分段遞進。
- 串接：`acrossfade=d=2`（段間）＋必要時插入 34–36s 過渡段；總長對齊影片。
- 混音：`volume=-12dB` → 實測約 −28.8 LUFS（目標 −28 至 −30）；片頭 `afade=t=in:st=0:d=3`；片尾 `afade=t=out:st=<dur-4.2>:d=4.2`；`amix=inputs=2:normalize=0:duration=first`。
- 性格選擇：柔和版 72 BPM／D 大調／無鼓；積極版 96 BPM／A 大調／輕 shaker + 輕 kick。

### Phase 10 — 交付與歸檔
- 上載 CDN：`manus-upload-file`；發連結給用戶。
- Google Drive：依「素材庫結構」更新，舊版本移入 `歷史版本/`。
- 更新專案 `STATE.md`（參數、版本、CDN 連結、Drive 位置）。

## 素材庫結構與英文命名

詳見 `references/asset-naming-and-library.md`。核心規則：

```
<PROJECT>_Asset_Library/
├── 01_Source_Deck/        原始簡報（pptx/pdf）
├── 02_Narration/          配音 wav/mp3（逐頁）
├── 03_Broll_Clips/        B-roll 影片（mp4）
├── 04_Broll_Images/       B-roll 圖片（png）
├── 05_Design_Layers/      文字圖層、卡片底圖（png）
├── 06_Subtitles/          SRT、字幕清單、旁白稿
├── 07_Music/              背景音樂（mp3）
├── 08_Renders/            成片（mp4）
├── 09_Archive/            歷史版本
└── 00_Asset_Index.md      素材索引（每次新增都要更新）
```

命名：`<PROJECT>_p<NN>_<TYPE>_<TOOL>_v<NN>.<ext>`
例：`HKGBCA_p08_broll_seedance2mini_v01.mp4`、`HKGBCA_p08_text_head_v02.png`、`HKGBCA_music_bed_upbeat_v01.mp3`。

## 用戶反饋 → 參數對照

| 反饋 | 調整 |
|---|---|
| 文字唔夠明顯 | 加深左側遮罩（alpha +20~30）／加卡片（62–91% 不透明） |
| 襯底長短不一 | 全部卡片固定同一尺寸（x 76–1420、y 46–1002） |
| 唔想要襯底，只壓暗背景 | 移除卡片，遮罩 plateau 760／alpha 232／+30 |
| B-roll 重複感明顯 | 每段不同相位（99 frames）＋不同 crop 推拉＋不同速度 |
| 音樂太柔和 | BPM +24（72→96）、轉明亮大調、加輕節奏組 |
| 音樂搶旁白 | 混音電平降至 −28~−30 LUFS、檢查 TP ≤ −13 dBTP |

## 資源

- `references/ffmpeg-recipes.md` — 完整 ffmpeg filter graph（B-roll 變化、卡片、字幕、混音）。
- `references/asset-naming-and-library.md` — 命名規範、素材庫結構、索引表格式。
- `scripts/make_glass_card.py` — 生成統一玻璃卡片底圖（每頁）。
