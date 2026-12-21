# 電影級 B-roll 運鏡（Cinematic Camera Moves）

用戶最常投訴「成段片無曬動態效果」。靜態圖＋固定 zoompan 一定失敗；每個頁面必須有**持續、平滑、方向不同**的鏡頭運動。本文件是 2026-12 HKHC 專案 v04 最終規格，已通過驗收。

## 為何不用 ffmpeg zoompan／crop 濾鏡

- `zoompan` 是整數像素步進，慢速推近時會一格格跳，且表達力有限。
- 正確做法：**Pillow 逐幀合成**——每幀計算裁切窗 → `Image.crop().resize(BICUBIC)` → 疊加圖層 → 存 JPEG → ffmpeg 編碼。效能約 9–10 fps（1920×1080，單核 Python），全片 6300 幀約 12–15 分鐘，完全可接受。
- 逐幀模式同時讓文字揭示、光影掃動、轉場淡入淡出全部統一由 Python 控制，時間軸完全精確。

## 座標系統（先讀懂這三個量）

- 原圖先按 `cover × MAXSCALE` 預縮放一次（LANCZOS）。`MAXSCALE = 1.28` 表示最大放大 1.28×（`1.28×cover` 時剛好是原圖 1:1，不放大過取樣）。
- `s`＝對 cover 的放大倍率（1.0＝整張圖填滿畫面；1.28＝放大 1.28 倍）。裁切窗 `win = W·MAXSCALE/s`。
- **橫移可用範圍（最終畫素）＝ W·(s−1)**，直移＝ `H·(s−1)`。所以想要大幅橫移，必須提高 `s`（例如 s≈1.22–1.28 → 橫移 420–540px）；想要大範圍拉遠，用 s 由 1.26→1.08。
- `xf, yf ∈ [0,1]`＝裁切窗左上角在可用範圍內的比率。位移量 = `(PW − win_w)·Δxf`（pre-scaled px），換算回最終畫素要再乘 `W/win_w`。

## 運鏡以「關鍵影格＋C1 連續插值」定義

每個鏡頭＝三組關鍵影格 `s`、`xf`、`yf`（進度 p ∈ [0,1]）＋微手持漂移參數：

```python
SHOTS = {
  2: dict(name='水平滑軌・左至右', s=[(0,1.22),(1,1.28)],
          xf=[(0,0.05),(1,0.95)], yf=[(0,0.30),(1,0.38)],
          drift=(3.5,0.090,2.5,0.120,1.2)),
}

def sample(keys, p):
    """C1-continuous cubic Hermite (Catmull-Rom style) interpolation."""
    if len(keys) == 1: return keys[0][1]
    if p <= keys[0][0]: return keys[0][1]
    if p >= keys[-1][0]: return keys[-1][1]
    i = 0
    while i < len(keys)-2 and p > keys[i+1][0]: i += 1
    p0, v0 = keys[i]; p1, v1 = keys[i+1]
    pm, vm = keys[i-1] if i > 0 else keys[i]
    pp, vp = keys[i+2] if i+2 < len(keys) else keys[i+1]
    h = p1-p0
    m0 = (v1-vm)/(p1-pm) if p1 > pm else 0.0
    m1 = (vp-v0)/(pp-p0) if pp > p0 else 0.0
    t = (p-p0)/h; t2, t3 = t*t, t*t*t
    return ((2*t3-3*t2+1)*v0 + (t3-2*t2+t)*h*m0
            + (-2*t3+3*t2)*v1 + (t3-t2)*h*m1)
```

- 兩點關鍵影格 = smoothstep 加減速（起停自然）；三點以上 = Catmull-Rom 有限差分切線，中段不「死停」，弧線順滑。
- **微手持漂移**：`dx = ax·sin(2π·fx·t + φ)`、`dy = ay·sin(2π·fy·t + 1.7φ)`，振幅 3–4 pre-scaled px、頻率 0.07–0.13 Hz、每頁不同相位。這是「自然感」的來源——沒有它，畫面會像機械臂。裁剪前把 x/y 夾在 `[0, PW−win_w]` 內。
- 每頁最後 0.55s 平滑停止（smoothstep 自然達成），不要硬煞。

## 鏡頭庫（10 式，v04 已驗收）

| # | 名稱 | s | xf / yf | 感覺 |
|---|---|---|---|---|
| 1 | 慢推近・微弧線 | 1.09→1.26 | xf 0.30→0.62、yf 中段上浮 0.44 | 開場，優雅 |
| 2 | 水平滑軌（左至右） | 1.22→1.28 | xf 0.05→0.95 | 滑軌橫移，桌面／走廊 |
| 3 | 斜向推近（左上至右下） | 1.10→1.26 | xf 0.28→0.80、yf 0.26→0.64 | 對角推進 |
| 4 | 緩慢拉遠・微飄 | 1.27→1.09 | xf 0.62→0.42、yf 0.45→0.55 | 揭示全景 |
| 5 | 升降運鏡（由低升起） | 1.26→1.14 | yf 0.88→0.08 | 由低升起掃過場景 |
| 6 | 推近＋下移 | 1.10→1.28 | xf 0.56→0.47、yf 0.40→0.64 | 向深處推進 |
| 7 | 弧形運鏡（環繞） | 1.20→1.26 | xf 0.10→0.90、yf 中段 0.36 | 弧線環繞 |
| 8 | 二段式（橫移後推近） | 1.14→1.18→1.28 | xf 0.15→0.80→0.72 | 兩段節奏 |
| 9 | 直移（由上至下） | 1.22→1.28 | yf 0.15→0.85 | 腳架慢搖 |
| 10 | 拉遠＋上移（收尾） | 1.26→1.08 | xf 0.50→0.42、yf 0.65→0.30 | 穩定收尾 |

**每頁不同運鏡**是用戶的核心要求（「隨機有電影級機位變化」）；10 頁不要重複同一式。分配時考慮構圖：主體偏右用左→右橫移帶出，房間／走廊用推近，抽象圖用弧線，開場推近、收尾拉遠。

## 逐幀渲染核心（每頁）

```python
DUR = frames / FPS
for n in range(frames):
    t = n / FPS; p = t / DUR
    s  = sample(shot['s'],  p)
    xf = clamp(sample(shot['xf'], p), 0, 1)
    yf = clamp(sample(shot['yf'], p), 0, 1)
    win_w = W*MAXSCALE/s; win_h = H*MAXSCALE/s
    dx = ax*sin(2*pi*fx*t + ph); dy = ay*sin(2*pi*fy*t + 1.7*ph)
    x = clamp((PW-win_w)*xf + dx, 0, PW-win_w)
    y = clamp((PH-win_h)*yf + dy, 0, PH-win_h)
    frame = pre.crop((int(x), int(y), int(x+win_w), int(y+win_h))).resize((W, H), BICUBIC)
    frame.alpha_composite(base)                     # 預合成：暗角＋左側遮罩
    frame.alpha_composite(sweep_band, dest=(sweep, 0))  # 銀色光影掃動 360px/s
    frame.alpha_composite(overlay if t >= 4.3 else draw_reveal(t))  # 文字揭示→快取
    if t < 0.30 and no > 1: dark_veil(fade_in)      # 頁首淡入 0.30s
    if t > DUR - 0.35:      dark_veil(fade_out)     # 頁尾淡出 0.35s
    frame.save(f'f{n:04d}.jpg', quality=90)
```

要點：
- 文字揭示動畫只在前 4.3s 逐幀畫；之後把最終狀態預先合成成一張 overlay 直接貼上（省 90% 時間）。
- 靜態層（暗角、左遮罩、光影帶）每次渲染只建一次，`alpha_composite` 共用。
- 每頁完成即編碼 `libx264 -crf 19 -preset medium`，逐頁存 segment，最後 concat + 混音。

## 頁面切換點＝旁白自然停頓的靜音中心

1. `ffmpeg silencedetect`（`-30dB:d=0.35`）取得全部停頓。
2. 長音檔轉錄有時間軸壓縮問題 → 用**分段轉錄**（每 55s 一段，重疊 0）修正，把相對時間加回段起點。
3. 句子→頁面配對後，每頁邊界＝「上頁最後一句結束」與「下頁第一句開始」之間靜音段的**中心點**。
4. 幀界＝`round(邊界秒數 × FPS)`；最後一頁補齊至總幀數（`總時長×FPS`），並 assert 總和。
5. 轉場：淡出 0.35s + 淡入 0.30s，令整段轉場（含變暗）落在停頓內，旁白不被遮蓋。停頓普遍只有 0.55–1.0s，所以**不要**用 0.55s+0.35s 的長淡變。
6. 頁首 0.35s 淡入只做在第 2 頁起（第 1 頁直接開始）；片尾淡出即最後一頁的頁尾淡出。

## 驗證（不可跳過）

- **運鏡數學驗證**：用同一條數學式在 Python 重算某頁 t 時刻的裁切窗，`Image.crop` 模擬出的畫面與實際渲染幀做 NCC；≥0.99 代表渲染完全按設計執行（JPEG 壓縮會損 0.005 左右）。曾用此方法發現「以為 render 錯、其實量測方法錯」的情況。
- **運動量測**：每頁抽相隔 1.5–2s 的兩幀，`mean(|Δ灰階|)` 應 > 1.2（v04 實測 2.5–7.0）。低於 1.2 表示該頁幾乎靜止，必須檢查。
- **聯繫表**：每頁抽 3 個時間點（起／中／尾）拼圖，肉眼確認 B-roll 有位移、文字揭示完整、轉場正常。
- **運鏡一覽圖**：在每頁 B-roll 縮圖上畫出鏡頭焦點移動箭頭＋變焦數字，交付時給用戶看，一圖解釋全部運鏡。
- 其他：`ffprobe` 解析度／fps／時長；總幀數 `-count_frames` 必須等於 `時長×fps`；音量 `volumedetect` 目標 mean ≈ −16dB、max ≤ −0.8dB。

## 效能與資源

- 逐幀渲染 1920×1080 約 9–10 fps（6 核 sandbox，單進程）；6300 幀 ≈ 12 分鐘 + 編碼。
- 每頁 JPEG 暫存約 250–350MB，編碼後即刪；磁碟需 ≥5GB 餘量。
- 背景執行：`nohup python3 render_engine.py --config cfg.json --all > render.log 2>&1 &`，用 `while kill -0 $PID; do sleep 25; done` 包成監控任務，完成後自動跑 QA。

## 常見錯誤

| 症狀 | 原因 | 修正 |
|---|---|---|
| 全片「無動態」 | 用固定 zoompan 或靜態圖 | 改用逐幀 Pillow＋持續運鏡 |
| 畫面跳格 | 整數像素步進、低 fps 插值 | BICUBIC resize、振幅足夠（>0.5px/幀） |
| 像機械臂 | 只有單一推近、無漂移 | 加微手持漂移＋每頁不同運鏡 |
| 轉場蓋住旁白 | 淡變太長 | 淡出 0.35s＋淡入 0.30s，切點取靜音中心 |
| 拉遠後露黑邊 | `s < 1.0` 或 pre-scale 不足 | 保持 `s ≥ 1.08`、`MAXSCALE = 1.28` |
| 渲染 OOM | 同時多進程、影像未釋放 | 單進程逐幀、每頁完成即清 frame 目錄 |
