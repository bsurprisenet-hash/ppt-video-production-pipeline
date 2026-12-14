# 素材庫結構、命名規範與索引

## 1. 命名規範

統一格式（全英文、底線分隔、可排序）：

```
<PROJECT>_p<NN>_<TYPE>_<TOOL>_v<NN>.<ext>
<PROJECT>_<GLOBAL_TYPE>_<VARIANT>_v<NN>.<ext>
```

| 欄位 | 說明 | 例子 |
|---|---|---|
| PROJECT | 專案代號（大寫） | `HKGBCA`、`SEMIWORK` |
| p<NN> | 頁碼（兩位，0 補位）；全片通用素材可省略 | `p08` |
| TYPE | 素材類型 | `broll`、`brollimg`、`text`、`card`、`narration`、`music`、`subtitle`、`render`、`deck` |
| TOOL | 生成工具／來源 | `seedance2mini`、`heygen`、`ffmpeg`、`ai-music` |
| VARIANT | 版本／變體 | `upbeat`、`soft`、`v01` |
| v<NN> | 版本號（兩位）；每次重出＋1，永不覆蓋舊檔 | `v01`、`v02` |

範例：
```
HKGBCA_p08_broll_seedance2mini_v01.mp4
HKGBCA_p08_brollimg_seedance2mini_v01.png
HKGBCA_p08_text_head_v02.png
HKGBCA_p03_card_bg_v01.png
HKGBCA_p08_narration_heygen_v01.wav
HKGBCA_music_bed_upbeat_v02.mp3
HKGBCA_subtitle_traditional_v05.srt
HKGBCA_render_full_v05.mp4
HKGBCA_deck_source_v01.pptx
```

禁忌：`final.mp4`、`test2.png`、`a1.mp4`、`新建文件夾` 等無語意命名；同檔名覆蓋舊版本。

## 2. 素材庫結構（單一專案）

```
<PROJECT>_Asset_Library/
├── 00_Asset_Index.md          素材索引（見下）
├── 01_Source_Deck/            原始簡報 pptx/pdf
├── 02_Narration/              逐頁配音 wav + 全片音軌
├── 03_Broll_Clips/            B-roll 影片 mp4
├── 04_Broll_Images/           B-roll 圖片 png
├── 05_Design_Layers/          文字圖層、卡片底圖 png
├── 06_Subtitles/              SRT、字幕清單、旁白文字版
├── 07_Music/                  背景音樂 mp3（含試聽版本）
├── 08_Renders/                成片 mp4（最新版放最上層）
└── 09_Archive/                歷史版本（v01、v02…）
```

跨專案共用素材（可重用 B-roll、音樂、字體）另建：
```
Shared_Assets/
├── Broll_Library/             可重用 B-roll（依場景分類）
├── Music_Library/             可重用音樂床（依情緒／BPM 分類）
└── Brand/                     Logo、字體、色票
```

## 3. 素材索引 00_Asset_Index.md 格式

每次新增素材都要更新，方便日後搜尋重用：

```markdown
| 檔案 | 類型 | 頁碼 | 內容描述 | 色調／鏡頭 | 工具 | 版本 | 日期 |
|---|---|---|---|---|---|---|---|
| HKGBCA_p08_broll_seedance2mini_v01.mp4 | B-roll | 08 | 黃昏貨櫃碼頭起重機，鏡頭緩慢推近 | 暖橙／推近 | Seedance 2.0 mini | v01 | 2026-11-30 |
```

搜尋提示：以 `grep` 檢索關鍵詞（場景、色調、鏡頭運動）即可找到可重用素材。

## 4. 重用策略（節省 credits）

1. **B-roll 優先重用**：新專案先搜尋 `Shared_Assets/Broll_Library` 與索引表；相同場景（城市天際、寫字樓、碼頭、會議室）直接重用，只重出真正缺的畫面。
2. **同一條 B-roll 多種運鏡**：靠 Phase 6 的相位／推拉／速度變化，一條 15 秒素材可產生 4–5 個「不同鏡頭」。
3. **音樂床重用**：音樂檔按 BPM／情緒命名，其他影片可用同一首＋不同混音電平；需要新長度時以 crossfade 延展，毋須重新生成。
4. **圖層模板化**：文字圖層尺寸、字體、顏色固定，換文字即可重用；卡片底圖與遮罩可跨專案共用。
5. **版本管理**：重出時舊版移入 `09_Archive/`，成片保留 `v<N>` 遞增，方便回退與對比。
6. **定期整理**：每完成一個專案，把高質素 B-roll／音樂複製到 `Shared_Assets/` 並更新索引。
