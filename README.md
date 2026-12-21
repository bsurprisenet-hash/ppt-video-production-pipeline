# PPT Video Production Pipeline Skill

將 PowerPoint／PDF 簡報重製成旁白宣傳影片的端到端 AI 工作流程，涵蓋逐頁 B-roll、文字圖層、玻璃卡片、FFmpeg 合成、旁白、字幕、背景音樂、交付及素材庫歸檔。

## 安裝／試用

### 方式一：複製到本機 skills 目錄

```bash
git clone https://github.com/bsurprisenet-hash/ppt-video-production-pipeline.git
mkdir -p ~/.skills/ppt-video-production-pipeline
cp -R ppt-video-production-pipeline/SKILL.md \\
  ppt-video-production-pipeline/references \\
  ppt-video-production-pipeline/scripts \\
  ~/.skills/ppt-video-production-pipeline/
```

### 方式二：直接查看

- [SKILL.md](SKILL.md)
- [FFmpeg recipes](references/ffmpeg-recipes.md)
- [Cinematic camera moves](references/cinematic-camera-moves.md)
- [Asset naming and library](references/asset-naming-and-library.md)
- [Glass-card generator](scripts/make_glass_card.py)
- [Frame renderer](scripts/render_engine.py)

## 注意事項

這是一套以 Manus／AI 影片製作工具為背景的工作流程參考。使用即夢、Seedance、HeyGen、音樂生成或其他付費服務時，請先確認帳戶權限、credits、素材授權及每個項目的批准要求。技能內的路徑及工具名稱可能需要按使用者的 AI coding／agent 平台調整。

目前版本以繁體中文撰寫，適合香港粵語旁白影片及 1920×1080 交付規格。
