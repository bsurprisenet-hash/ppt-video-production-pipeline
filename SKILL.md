---
name: ppt-video-production-pipeline
description: 把 PowerPoint／簡報重製成旁白宣傳影片的端到端流程：逐頁 B-roll（即夢 Seedance／HeyGen 或 AI 生成靜態圖）、電影級逐幀運鏡（推拉搖移升降弧）、統一玻璃卡片文字圖層、旁白靜音切點對齊、逐頁編碼與串接、響度標準化、繁體字幕、AI 背景音樂與混音、CDN 交付及 Google Drive 素材庫歸檔。當用戶要求「PPT／簡報轉影片」、「加旁白／配音」、「加字幕」、「加背景音樂」、「B-roll 要有動態／電影感運鏡」、「改善 B-roll 重複感／無動態」、「素材庫命名／歸檔」時使用。
---

# 簡報轉旁白影片製作流程（PPT → Narrated Video）

## 適用場景

- 把 10–20 頁簡報（PPT／PDF）重製成 3–10 分鐘旁白影片：每頁一張 B-roll 背景（影片或靜態圖）＋逐項淡入文字＋旁白（＋字幕＋輕背景音樂）。
- 需要「路演／Keynote 版面感」：左側文字欄 + 統一玻璃卡片 + 右側保留 B-roll 動態。
- 交付：完整 MP4（CDN 連結）、可選繁體字幕（SRT）、旁白文字版、Google Drive 素材庫歸檔。

## 兩條合成路線（先選路線再開工）

| 路線 | 適用 | 工具 | 動態強度 |
|---|---|---|---|
| **A. ffmpeg filter-graph** | B-roll 是**影片**（Seedance 片段），需循環延展、交叉淡化 | `references/ffmpeg-recipes.md` | 中（取決於素材） |
| **B. 逐幀渲染引擎** | B-roll 是**靜態圖**（AI 生成圖），需要明顯電影運鏡 | `scripts/render_engine.py` | 強（完全可控） |

**用戶投訴過「成段片無曬動態效果」的教訓**：靜態圖＋固定 zoompan／crop 濾鏡一定被退貨。靜態圖必須走路線 B（逐幀 Pillow 合成），詳見 `references/cinematic-camera-moves.md`。

## 不可跳過的批准閘門（每個專案必須逐項取得用戶明確批准）

1. **腳本／Storyboard**：完整寫出即夢生成腳本與分鏡，經批准才可消耗 credits。
2. **配音**：任何新配音必須先給用戶試聽（或沿用已批准 voice ID）。
3. **B-roll 生成**：列明每頁 credits（Seedance 2.0 mini 720p ≈ 90 credits／頁），批准後才提交。
4. **設計示範**：任何版面／遮罩／卡片／運鏡改動，先出一頁 UI 效果圖或動態示範片，批准後才全片重出。
5. **背景音樂**：先交試聽檔（MP3），批准後才混入成片。
6. **每次交付**：完成後必須發連結 + 更新 Google Drive，並清楚標示版本。

## 交付物清單（每專案）

| 檔案 | 說明 |
|---|---|
| `<PROJECT>_完整版_v<N>.mp4` | 1920×1080、30fps、H.264、AAC 192k、−16 LUFS／TP −0.8 dBTP |
| `<PROJECT>_無字幕版_v<N>.mp4` | 用戶指定「不需要字幕」時交付（多數香港客戶預設要無字幕母片） |
| `<PROJECT>_字幕_繁體_完整版.srt` | 繁體、TVB 劇集風格單行、無重疊、最短 0.8s（按需） |
| `<PROJECT>_旁白文字版本_繁體_完整版.md` | 按頁分段旁白稿 |
| `camera_moves_map.jpg` | 運鏡一覽圖（每頁縮圖＋箭頭＋變焦數字，交付時解釋用） |
| `contact_*.jpg` | 頁面／時間點聯繫表（QA 證據） |
| 素材庫歸檔 | 依「素材庫結構」章節上載並更新索引 |

## 全流程

### Phase 0 — 立項與素材盤點
- 收集：原始簡報、用戶自製樣片（如有）、既有配音 ID、品牌色／Logo、授權範圍（可否生成虛擬人物）。
- 若用戶已有合格樣片，沿用該段為片頭，只重製其餘頁，最後串接。

### Phase 1 — 逐頁文字與旁白稿
- 由簡報抽每頁：眉標、主標題、2–6 個要點（編號 01/02/03）、註腳。
- 旁白逐頁對應，取得每頁旁白時長（切點時間表）。
- 產出「頁面—旁白—B-roll—文字動畫對照表」。

### Phase 2 — 旁白配音
- 用 HeyGen（voice ID 由用戶提供）或 TTS 生成旁白；粵語專案必須「純正廣東話」並先試聽。
- 整段旁白（單一 wav）＋**分段轉錄**（每 55s 一段）取得逐句時間戳；長音檔直轉會有時間軸壓縮，必須分段校正。

### Phase 3 — B-roll 生成
- 影片路線：Seedance 2.0 mini、720p；下載後存 `jimeng/img/`、`jimeng/vid/`。
- 靜態圖路線：AI 生成 2816×1584 級圖片（每頁 1 張），無人物；命名 `<PROJECT>_p<NN>_broll_v01.jpg`。
- 提交前必須有完整腳本＋Storyboard 批准。

### Phase 4 — 文字圖層設計
- 版式：左邊距 130px；眉標；主標題 NotoSerif/NotoSansCJK-Bold；正文 NotoSansCJK；金色 #D6B26A；白字 #FFF；頁碼右下 `NN / 12`。
- 字級自適應；文字加柔和陰影（offset 2–3px、alpha 150–175）。
- 逐幀引擎可直接在程式內繪製（見 `scripts/render_engine.py` 的 `draw_reveal`），無需預先出 PNG 圖層。

### Phase 5 — 遮罩／玻璃卡片（統一尺寸）
- **統一卡片**：`x 76–1420`、`y 46–1002`、圓角 28、填色 rgba(4,10,20,166)（約 65% 不透明）、金邊 rgba(214,178,106,100) 2px。
- 卡片必須覆蓋**全部文字**；頁碼留在卡外。
- 逐幀引擎的靜態層＝暗角＋左側漸暗遮罩（0→1600px、alpha 210→0）＋銀色光影帶（150px 寬、透明度 25、360px/s 掃動、GaussianBlur 24）。
- 用 `scripts/make_glass_card.py` 生成卡片底圖（路線 A 用）。

### Phase 6 — 逐頁合成（二選一）

**路線 B（靜態圖＋電影運鏡，推薦）** — `scripts/render_engine.py`
1. 先做**頁面邊界**：見下節「頁面切換＝旁白靜音中心」，寫入 `<out>/boundaries.json`（各頁 frames，總和＝總時長×fps）。
2. 每頁在 `cfg.json` 指定一個運鏡（10 式鏡頭庫：`push_arc / truck_lr / diag_push / pull_drift / crane_up / push_tilt / arc_orbit / two_phase / pedestal_dn / pull_rise`）。
3. 執行：`python3 render_engine.py --config cfg.json --page 2`（測試）→ `--all`（全片＋串接混音）。
4. 每頁 9–10 fps（1920×1080），6300 幀約 12–15 分鐘；用 `nohup` 背景執行＋監控任務。

**路線 A（影片 B-roll）** — `references/ffmpeg-recipes.md`
- `-stream_loop` 循環延展、每段不同相位（99 frames）＋不同 crop 推拉＋不同速度 → `xfade`。
- **記憶體警告**：避免 `loop` 濾鏡（食 8GB+）；不要同時跑兩個 ffmpeg。

### Phase 7 — 全片串接與響度
- `ffmpeg -f concat -safe 0 -i concat.txt -c copy video_only.mp4` → 併入 loudnorm 音軌（`I=-16:TP=-0.8:LRA=7`、AAC 192k 48kHz）＋ `-movflags +faststart`。
- 驗證：`ffprobe` 時長／解析度；`-count_frames` 總幀數＝時長×fps；`volumedetect` mean ≈ −16dB、max ≤ −0.8dB。

### Phase 8 — 字幕（按需）
- 逐句轉錄 JSON＋靜音吸附、最短 0.8s、防重疊，opencc s2hk 轉繁體；TVB 劇集風格單行。
- 用戶要求「無字幕版」時，**只交付無燒入版本**，SRT 另附不燒入。

### Phase 9 — 背景音樂
- `generate_music` 分 3 段生成（每段 ≤184s），鎖定 BPM、調性、配器；情緒／結構分段遞進。
- 串接：`acrossfade=d=2`；混音：`volume=-12dB` → 實測約 −28.8 LUFS；片頭 `afade in`、片尾 `afade out`；`amix=inputs=2:normalize=0:duration=first`。
- 性格選擇：柔和版 72 BPM／D 大調／無鼓；積極版 96 BPM／A 大調／輕 shaker + 輕 kick。

### Phase 10 — 交付與歸檔
- 上載 CDN：`manus-upload-file`；發連結給用戶（含運鏡一覽圖＋聯繫表）。
- Google Drive：依「素材庫結構」更新，舊版本移入 `歷史版本/`。
- 更新專案 `STATE.md`（參數、版本、CDN 連結、Drive 位置）。

## 頁面切換＝旁白靜音中心（路線 B 關鍵步驟）

1. `ffmpeg silencedetect`（`-30dB:d=0.35`）取得全部停頓，存 `qa/silences_raw.txt`。
2. 分段轉錄（每 55s 一段）修正長音檔時間軸壓縮，逐句時間戳加回段起點。
3. 句子→頁面配對；每頁邊界＝「上頁最後一句結束」與「下頁第一句開始」之間靜音段的**中心點**。
4. 幀界＝`round(邊界秒 × fps)`；最後一頁補齊；assert 總和＝總幀數。
5. 轉場：頁尾淡出 0.35s＋頁首淡入 0.30s，令轉場完全落在停頓內（停頓普遍只有 0.55–1.0s，**不要**用更長的淡變，否則蓋住旁白）。
6. 第 1 頁不淡入；片尾即最後一頁的頁尾淡出。

## 動態 B-roll 電影運鏡（核心賣點）

完整規格、10 式鏡頭庫、插值數學、效能與常見錯誤：`references/cinematic-camera-moves.md`。要點：

- **逐幀 Pillow 合成**（不用 zoompan）；每幀 `crop().resize(BICUBIC)` 後疊加圖層。
- 每頁不同運鏡（10 式不重複），以**關鍵影格＋C1 Hermite 插值**定義 `s / xf / yf`，加 3–4px 微手持漂移（0.07–0.13Hz）令畫面「有人味」。
- 橫移可用範圍（最終畫素）＝ `W·(s−1)`；想要大橫移就要 `s≈1.22–1.28`。
- 文字揭示只在前 4.3s 逐幀畫，之後貼快取 overlay；靜態層每次渲染只建一次。
- 全片 QA 必做：模擬裁切窗 vs 實際幀 NCC ≥ 0.99、每頁運動量 mean|diff| > 1.2、三時點聯繫表、運鏡一覽圖。

## 素材庫結構與英文命名

詳見 `references/asset-naming-and-library.md`。核心規則：

```
<PROJECT>_Asset_Library/
├── 01_Source_Deck/        原始簡報（pptx/pdf）
├── 02_Narration/          配音 wav/mp3
├── 03_Broll_Clips/        B-roll 影片（mp4）
├── 04_Broll_Images/       B-roll 圖片（jpg/png）
├── 05_Design_Layers/      文字圖層、卡片底圖（png）
├── 06_Subtitles/          SRT、字幕清單、旁白稿
├── 07_Music/              背景音樂（mp3）
├── 08_Renders/            成片（mp4）
├── 09_Archive/            歷史版本
└── 00_Asset_Index.md      素材索引（每次新增都要更新）
```

命名：`<PROJECT>_p<NN>_<TYPE>_<TOOL>_v<NN>.<ext>`
例：`HKGBCA_p08_broll_seedance2mini_v01.mp4`、`HKHC_p08_broll_v01.jpg`、`HKHC_music_bed_upbeat_v01.mp3`。

## 用戶反饋 → 參數對照

| 反饋 | 調整 |
|---|---|
| 文字唔夠明顯 | 加深左側遮罩（alpha +20~30）／加卡片（65–91% 不透明） |
| 襯底長短不一 | 全部卡片固定同一尺寸（x 76–1420、y 46–1002） |
| 唔想要襯底，只壓暗背景 | 移除卡片，遮罩 plateau 760／alpha 232／+30 |
| **成段片無曬動態效果** | 靜態圖改用 `render_engine.py` 逐幀運鏡；確認每頁運動量 > 1.2 |
| **B-roll 要電影級機位變化** | 每頁分配不同運鏡（10 式），加微手持漂移；勿全片同一推近 |
| B-roll 重複感明顯（影片素材） | 每段不同相位（99 frames）＋不同 crop 推拉＋不同速度 |
| 轉場位蓋住旁白 | 切點改靜音中心；淡出 0.35s＋淡入 0.30s |
| 音樂太柔和 | BPM +24（72→96）、轉明亮大調、加輕節奏組 |
| 音樂搶旁白 | 混音電平降至 −28~−30 LUFS、檢查 TP ≤ −13 dBTP |

## 資源

- `references/cinematic-camera-moves.md` — 電影運鏡：鏡頭庫、C1 Hermite 插值、頁面靜音切點、驗證方法、效能與常見錯誤。
- `references/ffmpeg-recipes.md` — ffmpeg filter graph（影片 B-roll 循環變化、卡片、字幕、混音）。
- `references/asset-naming-and-library.md` — 命名規範、素材庫結構、索引表格式。
- `scripts/render_engine.py` — 逐幀電影運鏡渲染引擎（config.json＋boundaries.json；單頁測試／全片／串接混音）。
- `scripts/make_glass_card.py` — 生成統一玻璃卡片底圖（路線 A 用）。
