# ffmpeg 配方（簡報轉影片）

## 1. B-roll 循環延展（每頁不同鏡頭）

目標：把 15 秒 B-roll 延展至整頁時長（例如 48 秒），每次循環用不同相位、不同推拉、不同速度。

```bash
ffmpeg -y -stream_loop 5 -i p08.mp4 -loop 1 -framerate 30 -t 34.32 -i p08_bg_card.png \
  -loop 1 -framerate 30 -t 34.32 -i p08_head.png \
  -loop 1 -framerate 30 -t 34.32 -i p08_b1.png ... -i pages/p8_n.wav \
  -filter_complex "
[0:v]setpts=1.1*PTS,fps=30,scale=1920:1080:flags=lanczos,setsar=1[bg0];
[bg0]split=3[s1][s2][s3];
[s1]trim=start_frame=0:end_frame=560,setpts=1.0*(PTS-STARTPTS),crop=w=1820:h=1024:x='(iw-ow)/2':y='(ih-oh)/2',scale=1920:1080[c1];
[s2]trim=start_frame=99:end_frame=659,setpts=1.16*(PTS-STARTPTS),crop=w=1744:h=980:x='(iw-ow)*min(1,t/16)':y='(ih-oh)/2',scale=1920:1080[c2];
[s3]trim=start_frame=198:end_frame=758,setpts=0.94*(PTS-STARTPTS),crop=w=1800:h=1012:x='(iw-ow)*(1-min(1,t/16))':y='(ih-oh)/2',scale=1920:1080[c3];
[c1][c2]xfade=transition=fade:duration=1.6:offset=15.014[x1];
[x1][c3]xfade=transition=fade:duration=1.6:offset=30.029[x2];
[x2]trim=0:34.32,setpts=PTS-STARTPTS[bg];
[bg][1:v]overlay=0:0:format=auto[v1];
[2:v]format=rgba,fade=t=in:st=0.3:d=0.7:alpha=1[l0];
[v1][l0]overlay=x=0:y='20*(1-min(1,max(0,(t-0.3)/0.7)))^2':eval=frame:format=auto[v2];
...
[vN]format=yuv420p[vout]"
  -map "[vout]" -map "<audio_index>:a" -t 34.32 \
  -c:v libx264 -preset slow -crf 19 -maxrate 18M -bufsize 36M -pix_fmt yuv420p -r 30 \
  -c:a aac -b:a 192k -ar 48000 -movflags +faststart pages/p8.mp4
```

要點：
- `-stream_loop 5` 在輸入層循環（低記憶體）；**不要**用 `loop` 濾鏡（會快取 498 幀 ≈1.5GB，全流程食 8GB+ 記憶體）。
- 每段起始相位相差 99 frames（3.3 秒），速度 1.0／1.16／0.94／1.08／1.0 循環使用。
- `xfade` offset = (i−1) × 15.014（= 15.104×1.1 − 1.6）。
- 頁碼／圖層輸入用 `-loop 1 -framerate 30 -t <dur>`。

## 2. 玻璃卡片底圖（Python + PIL，見 scripts/make_glass_card.py）

輸出 `p<NN>_bg_card.png` = 輕遮罩 + 統一卡片：
- 卡片 rect (76, 46, 1420, 1002)、radius 28、fill rgba(4,10,20,158)、GaussianBlur 2
- 金邊 outline rgba(214,178,106,42)、width 2、blur 1.2
- 輕遮罩：x ≤ 520 → alpha 96；520–1500 線性衰減（^1.2）；其餘 +12；y ≥ 820 起再加最多 46（^1.7）

在合成時以 `-loop 1 -framerate 30 -t <dur> -i p<NN>_bg_card.png` 作為第 2 個輸入（取代純 scrim）。

## 3. 字幕生成要點

- 輸入：逐句轉錄 JSON（含每句 start/end）。
- 映射：以全文拼接的字元位置 ↔ 時間線性映射，再以靜音偵測（`silencedetect=n=-35dB:d=0.35`）吸附句子邊界。
- 規則：最短 0.8s、句子間不重疊、每句單行（TVB 風格）。
- 繁化：`opencc -c s2hk`（Python: `opencc.OpenCC('s2hk')`）。

## 4. 音樂串接與混音

串接 3 段（段間 crossfade，尾段前可插 34–36s 過渡段）：
```bash
ffmpeg -y -i bed1.mp3 -i bed2.mp3 -ss 40 -t 36 -i bed2.mp3 -i bed3.mp3 \
 -filter_complex "[0:a][1:a]acrossfade=d=2:c1=tri:c2=tri[a1];\
[a1][2:a]acrossfade=d=3:c1=tri:c2=tri[a2];\
[a2][3:a]acrossfade=d=3:c1=tri:c2=tri[am];[am]loudnorm=I=-17:TP=-1.5:LRA=9[out]" \
 -map "[out]" -t 439.2 -c:a libmp3lame -b:a 192k music_bed.mp3
```

混入成片（音樂 −12dB ≈ −28.8 LUFS、片頭 3s 淡入、片尾淡出）：
```bash
ffmpeg -y -i video_noMusic.mp4 -i music_bed.mp3 -filter_complex \
"[0:a]anull[na];\
[1:a]volume=-12dB,afade=t=in:st=0:d=3,afade=t=out:st=435.0:d=4.2,aresample=48000[mu];\
[na][mu]amix=inputs=2:normalize=0:duration=first[aout]" \
 -map 0:v -map "[aout]" -c:v copy -c:a aac -b:a 192k -movflags +faststart out_v5.mp4
```

## 5. 驗證指令

```bash
ffprobe -v error -show_entries format=duration,size -show_entries stream=codec_name,width,height,r_frame_rate -of default=nw=1 out.mp4
ffmpeg -hide_banner -i out.mp4 -af loudnorm=I=-16:TP=-0.8:print_format=summary -f null -   # 應顯示 ≈ −16.0 LUFS / −0.8 dBTP
ffmpeg -y -ss 300 -i out.mp4 -frames:v 1 frame.jpg                                      # 抽幀核對
```
