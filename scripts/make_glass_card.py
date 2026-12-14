#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_glass_card.py — 生成統一玻璃卡片底圖（簡報轉影片用）

輸出 1920x1080 RGBA PNG = 輕遮罩（左側漸暗） + 統一尺寸玻璃卡片。
卡片規格（v4/v5 採用）：x 76–1420、y 46–1002、圓角 28、
填色 rgba(4,10,20,158)、金邊 rgba(214,178,106,42) 2px、模糊 2px/1.2px。

用法：
  python3 make_glass_card.py --page 8 --outdir design/layers_v3
  python3 make_glass_card.py --all --layers design/layers --outdir design/layers_v3
  python3 make_glass_card.py --page 8 --style dark --outdir design/layers_dark
"""
import argparse
import os
import re

from PIL import Image, ImageDraw, ImageFilter

W, H = 1920, 1080
CX0, CX1 = 76, 1420
CARD_Y = (46, 1002)
CARD_RADIUS = 28
CARD_FILL = (4, 10, 20, 158)
GOLD_EDGE = (214, 178, 106, 42)
BASE_RGB = (3, 9, 18)


def light_scrim():
    """左側輕遮罩：plateau 520 / alpha 96 / 衰減至 1500 / 全畫面 +12 / 底部 y820 起 +46。"""
    scrim = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = scrim.load()
    PLATEAU, FADE_END, ALPHA, GLOBAL = 520, 1500, 96, 12
    for x in range(W):
        if x <= PLATEAU:
            a = ALPHA
        elif x < FADE_END:
            t = (x - PLATEAU) / (FADE_END - PLATEAU)
            a = int(round(ALPHA * ((1.0 - t) ** 1.2)))
        else:
            a = 0
        a = min(255, a + GLOBAL)
        for y in range(H):
            sd[x, y] = (*BASE_RGB, a)
    bd = scrim.load()
    for y in range(820, H):
        t = (y - 820) / (H - 820)
        a = int(round(46 * (t ** 1.7)))
        if a:
            for x in range(W):
                bd[x, y] = (*BASE_RGB, min(255, bd[x, y][3] + a))
    return scrim


def dark_scrim():
    """純壓暗方案（不用卡片）：plateau 760 / alpha 232 / +30 / 指數 0.9 / 底部 +68。"""
    scrim = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = scrim.load()
    PLATEAU, FADE_END, ALPHA, GLOBAL = 760, 1920, 232, 30
    for x in range(W):
        if x <= PLATEAU:
            a = ALPHA
        else:
            t = (x - PLATEAU) / (FADE_END - PLATEAU)
            a = int(round(ALPHA * ((1.0 - t) ** 0.9)))
        a = min(255, a + GLOBAL)
        for y in range(H):
            sd[x, y] = (*BASE_RGB, a)
    bd = scrim.load()
    for y in range(820, H):
        t = (y - 820) / (H - 820)
        a = int(round(68 * (t ** 1.7)))
        if a:
            for x in range(W):
                bd[x, y] = (*BASE_RGB, min(255, bd[x, y][3] + a))
    return scrim


def card_layer():
    pl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(pl).rounded_rectangle(
        [CX0, CARD_Y[0], CX1, CARD_Y[1]], radius=CARD_RADIUS, fill=CARD_FILL
    )
    pl = pl.filter(ImageFilter.GaussianBlur(2))
    edge = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(edge).rounded_rectangle(
        [CX0, CARD_Y[0], CX1, CARD_Y[1]], radius=CARD_RADIUS, outline=GOLD_EDGE, width=2
    )
    edge = edge.filter(ImageFilter.GaussianBlur(1.2))
    return Image.alpha_composite(pl, edge)


def build(style="glass"):
    if style == "dark":
        return dark_scrim()
    return Image.alpha_composite(light_scrim(), card_layer())


def main():
    ap = argparse.ArgumentParser(description="生成玻璃卡片底圖 p<NN>_bg_card.png")
    ap.add_argument("--page", type=int, help="頁碼（如 8）")
    ap.add_argument("--all", action="store_true", help="為 --layers 內所有 p<NN>_*.png 生成")
    ap.add_argument("--layers", default=None, help="文字圖層資料夾（配合 --all 偵測頁碼）")
    ap.add_argument("--outdir", required=True, help="輸出資料夾")
    ap.add_argument("--style", choices=["glass", "dark"], default="glass")
    args = ap.parse_args()

    os.makedirs(args.outdir, exist_ok=True)
    pages = []
    if args.all:
        if not args.layers:
            ap.error("--all 需要同時提供 --layers")
        for fn in sorted(os.listdir(args.layers)):
            m = re.match(r"p(\d{2})_.*\.png$", fn)
            if m:
                pages.append(int(m.group(1)))
        pages = sorted(set(pages))
    elif args.page:
        pages = [args.page]
    else:
        ap.error("請提供 --page 或 --all")

    bg = build(args.style)
    for p in pages:
        out = os.path.join(args.outdir, f"p{p:02d}_bg_card.png")
        bg.save(out)
        print("saved", out)


if __name__ == "__main__":
    main()
