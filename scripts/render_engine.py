#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""render_engine.py — 逐幀電影運鏡渲染引擎（簡報轉旁白影片用）

每頁：B-roll 電影運鏡（keyframe + C1 Hermite + 微手持漂移）→ 暗角/遮罩 →
光影掃動 → 玻璃卡片文字逐項揭示 → 頁間淡入淡出；逐頁編碼後 concat + 混音。

用法:
  python3 render_engine.py --config cfg.json --page 2      # 單頁測試
  python3 render_engine.py --config cfg.json --all         # 全片（含 finalize）
  python3 render_engine.py --config cfg.json --finalize    # 只做串接+混音

cfg.json:
{
  "root": "/abs/project",
  "broll_pattern": "broll/{no:02d}_broll.jpg",   # {no} = 1-based 頁號
  "narration": "narration/narration.wav",
  "out": "render_v04",
  "final_name": "PROJECT_v04_1080p.mp4",
  "fps": 30, "total_frames": 6324,
  "loudnorm": "I=-16:TP=-0.8:LRA=7",
  "pages": [
    {"no":1, "shot":"push_arc", "title":"...", "sub":"...", "cap":"...", "band":"..."}
  ]
}

out/boundaries.json（由靜音分析產生）:
  {"pages":[{"no":1,"frames":291}, ...]}   各頁 frames 總和必須 == total_frames
"""
import argparse, json, math, subprocess, sys, time
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

# ------------------------- 版面常數（可按專案改） -------------------------
W, H = 1920, 1080
EYEBROW = '香港體檢  ·  ONE FINE HEALTH JOURNEY'                 # 眉標，例如 '香港體檢  ·  ONE FINE HEALTH JOURNEY'
MAXSCALE = 1.28              # 預縮放倍率；s=1.28 時為原圖 1:1
REVEAL_END = 4.3             # 文字揭示動畫結束時間（之後用快取 overlay）
VEIL_IN, VEIL_OUT = 0.30, 0.35   # 頁首淡入／頁尾淡出（要落在旁白停頓內）
CARD = (76, 46, 1420, 1002)  # 玻璃卡片 x0,y0,x1,y1
CARD_FILL = (4, 10, 20, 166)
CARD_EDGE = (214, 178, 106, 100)
VEIL_RGB = (4, 10, 20)

# ------------------------- 鏡頭庫（10 式） -------------------------
# s/xf/yf: [(progress, value)]；drift: (amp_x, freq_x, amp_y, freq_y, phase)
SHOT_LIB = {
    'push_arc':    dict(s=[(0,1.09),(1,1.26)], xf=[(0,0.30),(0.55,0.55),(1,0.62)],
                        yf=[(0,0.50),(0.50,0.44),(1,0.40)], drift=(4.0,0.085,3.0,0.110,0.3)),
    'truck_lr':    dict(s=[(0,1.22),(1,1.28)], xf=[(0,0.05),(1,0.95)],
                        yf=[(0,0.30),(1,0.38)], drift=(3.5,0.090,2.5,0.120,1.2)),
    'diag_push':   dict(s=[(0,1.10),(1,1.26)], xf=[(0,0.28),(1,0.80)],
                        yf=[(0,0.26),(1,0.64)], drift=(3.5,0.080,3.0,0.130,2.1)),
    'pull_drift':  dict(s=[(0,1.27),(1,1.09)], xf=[(0,0.62),(1,0.42)],
                        yf=[(0,0.45),(1,0.55)], drift=(3.0,0.100,2.5,0.090,0.7)),
    'crane_up':    dict(s=[(0,1.26),(1,1.14)], xf=[(0,0.42),(1,0.62)],
                        yf=[(0,0.88),(1,0.08)], drift=(3.0,0.070,3.5,0.100,1.6)),
    'push_tilt':   dict(s=[(0,1.10),(1,1.28)], xf=[(0,0.56),(1,0.47)],
                        yf=[(0,0.40),(1,0.64)], drift=(4.0,0.090,3.0,0.120,2.6)),
    'arc_orbit':   dict(s=[(0,1.20),(1,1.26)], xf=[(0,0.10),(1,0.90)],
                        yf=[(0,0.52),(0.50,0.36),(1,0.50)], drift=(3.5,0.080,3.0,0.110,0.4)),
    'two_phase':   dict(s=[(0,1.14),(0.55,1.18),(1,1.28)], xf=[(0,0.15),(0.55,0.80),(1,0.72)],
                        yf=[(0,0.40),(1,0.48)], drift=(3.0,0.100,3.0,0.080,3.1)),
    'pedestal_dn': dict(s=[(0,1.22),(1,1.28)], xf=[(0,0.50),(1,0.58)],
                        yf=[(0,0.15),(1,0.85)], drift=(3.5,0.090,3.0,0.130,1.9)),
    'pull_rise':   dict(s=[(0,1.26),(1,1.08)], xf=[(0,0.50),(1,0.42)],
                        yf=[(0,0.65),(1,0.30)], drift=(3.0,0.080,3.5,0.110,0.9)),
}


def sample(keys, p):
    """C1-continuous cubic Hermite (Catmull-Rom) interpolation over keyframes."""
    if len(keys) == 1: return keys[0][1]
    if p <= keys[0][0]: return keys[0][1]
    if p >= keys[-1][0]: return keys[-1][1]
    i = 0
    while i < len(keys) - 2 and p > keys[i + 1][0]:
        i += 1
    p0, v0 = keys[i]; p1, v1 = keys[i + 1]
    pm, vm = keys[i - 1] if i > 0 else keys[i]
    pp, vp = keys[i + 2] if i + 2 < len(keys) else keys[i + 1]
    h = p1 - p0
    m0 = (v1 - vm) / (p1 - pm) if p1 > pm else 0.0
    m1 = (vp - v0) / (pp - p0) if pp > p0 else 0.0
    t = (p - p0) / h; t2, t3 = t * t, t * t * t
    return ((2 * t3 - 3 * t2 + 1) * v0 + (t3 - 2 * t2 + t) * h * m0
            + (-2 * t3 + 3 * t2) * v1 + (t3 - t2) * h * m1)


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def clamp(v, a, b):
    return max(a, min(v, b))


def fnt(cands, size):
    for p in cands:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def make_fonts():
    noto = '/usr/share/fonts/opentype/noto/'
    return dict(
        bold=fnt([noto + 'NotoSansCJK-Bold.ttc'], 84),
        sub=fnt([noto + 'NotoSansCJK-Regular.ttc'], 40),
        lab=fnt([noto + 'NotoSansCJK-Regular.ttc'], 27),
        cap=fnt([noto + 'NotoSansCJK-Regular.ttc'], 27),
        small=fnt([noto + 'NotoSansCJK-Regular.ttc'], 23),
    )


def alpha_window(t, start, d):
    return ease((t - start) / d)


def text_width(d, text, font):
    return d.textbbox((0, 0), text, font=font)[2]


def wrapped_chars(d, text, font, maxw):
    lines = []
    for raw in text.split('\n'):
        cur = ''
        for ch in raw:
            if cur and text_width(d, cur + ch, font) > maxw:
                lines.append(cur); cur = ch
            else:
                cur += ch
        if cur:
            lines.append(cur)
    return lines


def draw_text_fade(im, text, xy, font, fill, t, start, dur, maxw=1100, line_gap=10, rise=20):
    a = alpha_window(t, start, dur)
    if a <= 0:
        return
    d = ImageDraw.Draw(im)
    x, y = xy
    for j, line in enumerate(wrapped_chars(d, text, font, maxw)):
        la = alpha_window(t, start + j * 0.16, dur)
        if la <= 0:
            continue
        yy = int(y - rise * (1 - la))
        layer = Image.new('RGBA', im.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(layer)
        ld.text((x + 3, yy + 3), line, font=font, fill=(0, 0, 0, int(150 * la)))
        ld.text((x, yy), line, font=font, fill=tuple(fill[:3]) + (int(fill[3] * la),))
        im.alpha_composite(layer)
        bb = d.textbbox((0, 0), line, font=font)
        y += (bb[3] - bb[1]) + line_gap


def draw_reveal(im, t, pg, F, total):
    """文字/卡片揭示；t >= REVEAL_END 時等於最終狀態（可快取）。"""
    a = alpha_window(t, 0.05, 0.7)
    if a > 0:
        s = 0.965 + 0.035 * a
        card = Image.new('RGBA', (W, H), (0, 0, 0, 0)); cd = ImageDraw.Draw(card)
        x0, y0, x1, y1 = CARD
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        cd.rounded_rectangle((cx + (x0 - cx) * s, cy + (y0 - cy) * s,
                              cx + (x1 - cx) * s, cy + (y1 - cy) * s),
                             radius=int(28 * s), fill=CARD_FILL[:3] + (int(CARD_FILL[3] * a),),
                             outline=CARD_EDGE[:3] + (int(CARD_EDGE[3] * a),), width=2)
        im.alpha_composite(card)
    la = alpha_window(t, 0.35, 0.55)
    if la > 0 and EYEBROW:
        d = ImageDraw.Draw(im)
        d.text((133, 113), EYEBROW, font=F['lab'], fill=(0, 0, 0, int(120 * la)))
        d.text((130, 110), EYEBROW, font=F['lab'], fill=(168, 185, 216, int(255 * la)))
    draw_text_fade(im, pg['title'], (130, 215), F['bold'], (244, 242, 237, 255), t, 0.65, 0.55, 1100, 10, 24)
    draw_text_fade(im, pg.get('sub', ''), (130, 420), F['sub'], (197, 211, 229, 255), t, 1.55, 0.55, 1100, 12, 18)
    ln = alpha_window(t, 2.35, 0.55)
    if ln > 0:
        d = ImageDraw.Draw(im)
        d.line((130, 620, 130 + 1110 * ln, 620), fill=(168, 185, 216, int(210 * ln)), width=3)
    draw_text_fade(im, pg.get('cap', ''), (130, 670), F['cap'], (244, 242, 237, 255), t, 2.65, 0.55, 1100, 8, 16)
    ba = alpha_window(t, 3.35, 0.65)
    if ba > 0 and pg.get('band'):
        band = Image.new('RGBA', (W, H), (0, 0, 0, 0)); bd = ImageDraw.Draw(band)
        bd.rounded_rectangle((130, 920, 1430, 985), radius=14, fill=(4, 10, 20, int(215 * ba)),
                             outline=(214, 178, 106, int(65 * ba)), width=1)
        im.alpha_composite(band)
        draw_text_fade(im, pg['band'], (160, 938), F['small'], (255, 255, 255, 255), t, 3.55, 0.5, 1220, 4, 10)
    pa = alpha_window(t, 0.8, 0.5)
    if pa > 0:
        ImageDraw.Draw(im).text((1780, 1018), f"{pg['no']:02d} / {total}", font=F['small'],
                                fill=(160, 173, 194, int(255 * pa)))


def build_static_layers():
    dark = Image.new('RGBA', (W, H), (4, 10, 20, 48))
    mask = Image.new('RGBA', (W, H), (0, 0, 0, 0)); md = ImageDraw.Draw(mask)
    for x in range(0, 1600, 4):
        aa = int(210 * (1 - min(x / 1600, 1)) ** 0.78)
        md.rectangle((x, 0, x + 4, H), fill=(4, 10, 20, aa))
    base = Image.alpha_composite(dark, mask)
    band = Image.new('RGBA', (3000, H), (0, 0, 0, 0)); bd = ImageDraw.Draw(band)
    bd.polygon([(610, 0), (760, 0), (570, H), (420, H)], fill=(150, 190, 225, 25))
    return base, band.filter(ImageFilter.GaussianBlur(24))


def render_page(cfg, pg, frames, base, sweep_band, F, FR, SEG, FPS):
    no = pg['no']; DUR = frames / FPS
    shot = SHOT_LIB[pg['shot']]
    src = Image.open(cfg['root'] / cfg['broll_pattern'].format(no=no)).convert('RGB')
    cover = max(W / src.width, H / src.height)
    pre = src.resize((int(src.width * cover * MAXSCALE), int(src.height * cover * MAXSCALE)), Image.LANCZOS)
    PW, PH = pre.size
    ax, fx, ay, fy, ph = shot['drift']
    overlay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    draw_reveal(overlay, REVEAL_END + 0.1, pg, F, len(cfg['pages']))
    for f in FR.glob('f*.jpg'):
        f.unlink()
    t0 = time.time()
    for n in range(frames):
        t = n / FPS; p = t / DUR
        s = sample(shot['s'], p)
        xf = clamp(sample(shot['xf'], p), 0, 1)
        yf = clamp(sample(shot['yf'], p), 0, 1)
        win_w = W * MAXSCALE / s; win_h = H * MAXSCALE / s
        dx = ax * math.sin(2 * math.pi * fx * t + ph)
        dy = ay * math.sin(2 * math.pi * fy * t + 1.7 * ph)
        x = clamp((PW - win_w) * xf + dx, 0, PW - win_w)
        y = clamp((PH - win_h) * yf + dy, 0, PH - win_h)
        frame = pre.crop((int(x), int(y), int(x + win_w), int(y + win_h))) \
                   .resize((W, H), Image.BICUBIC).convert('RGBA')
        frame.alpha_composite(base)
        sweep = (t * 360) % 2500 - 420
        frame.alpha_composite(sweep_band, dest=(int(sweep - 610), 0))
        if t < REVEAL_END:
            draw_reveal(frame, t, pg, F, len(cfg['pages']))
        else:
            frame.alpha_composite(overlay)
        veil = 0.0
        if no > 1 and t < VEIL_IN:
            veil = 255 * (1 - ease(t / VEIL_IN))
        if t > DUR - VEIL_OUT:
            veil = max(veil, 255 * ease((t - (DUR - VEIL_OUT)) / VEIL_OUT))
        if veil > 0.5:
            frame.alpha_composite(Image.new('RGBA', (W, H), VEIL_RGB + (int(veil),)))
        frame.convert('RGB').save(FR / f'f{n:04d}.jpg', quality=90)
        if n % 60 == 0:
            el = time.time() - t0
            print(f'  p{no:02d} {n}/{frames} ({el:.0f}s, {n/max(el,1e-9):.1f} fps)', flush=True)
    seg = SEG / f'p{no:02d}.mp4'
    subprocess.run(['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error',
                    '-framerate', str(FPS), '-i', str(FR / 'f%04d.jpg'),
                    '-c:v', 'libx264', '-preset', 'medium', '-crf', '19',
                    '-pix_fmt', 'yuv420p', '-r', str(FPS), str(seg)], check=True)
    for f in FR.glob('f*.jpg'):
        f.unlink()
    print(f"p{no:02d} done: {frames}f {DUR:.2f}s shot={pg['shot']} -> {seg}", flush=True)


def finalize(cfg, OUT, SEG, FPS):
    audio = OUT / 'audio_master_norm.wav'
    subprocess.run(['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error',
                    '-i', str(cfg['root'] / cfg['narration']),
                    '-af', f"loudnorm={cfg.get('loudnorm', 'I=-16:TP=-0.8:LRA=7')}",
                    '-ar', '48000', '-ac', '1', '-c:a', 'pcm_s16le', str(audio)], check=True)
    lst = OUT / 'concat.txt'
    lst.write_text(''.join(f"file '{(SEG / f'p{i:02d}.mp4').as_posix()}'\n"
                           for i in range(1, len(cfg['pages']) + 1)))
    vid = OUT / 'video_only.mp4'
    subprocess.run(['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error', '-f', 'concat',
                    '-safe', '0', '-i', str(lst), '-c', 'copy', str(vid)], check=True)
    final = OUT / cfg['final_name']
    subprocess.run(['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error',
                    '-i', str(vid), '-i', str(audio), '-c:v', 'copy',
                    '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '1',
                    '-movflags', '+faststart', '-shortest', str(final)], check=True)
    print('FINAL:', final)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--config', required=True)
    ap.add_argument('--page', type=int, default=None)
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--finalize', action='store_true')
    a = ap.parse_args()
    cfg = json.loads(Path(a.config).read_text())
    cfg['root'] = Path(cfg['root'])
    FPS = cfg.get('fps', 30)
    OUT = cfg['root'] / cfg['out']; FR = OUT / 'frames'; SEG = OUT / 'segments'
    for d in (OUT, FR, SEG):
        d.mkdir(parents=True, exist_ok=True)
    bj = json.loads((OUT / 'boundaries.json').read_text())
    pdata = {p['no']: p for p in bj['pages']}
    total = sum(p['frames'] for p in bj['pages'])
    assert total == cfg['total_frames'], f"frame sum {total} != {cfg['total_frames']}"
    if a.finalize:
        finalize(cfg, OUT, SEG, FPS); sys.exit(0)
    F = make_fonts()
    base, sweep_band = build_static_layers()
    if a.page:
        pg = [p for p in cfg['pages'] if p['no'] == a.page][0]
        render_page(cfg, pg, pdata[pg['no']]['frames'], base, sweep_band, F, FR, SEG, FPS)
    elif a.all:
        for pg in cfg['pages']:
            render_page(cfg, pg, pdata[pg['no']]['frames'], base, sweep_band, F, FR, SEG, FPS)
        finalize(cfg, OUT, SEG, FPS)
