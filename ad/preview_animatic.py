"""CPU-only animatic of the XPS floor-insulation ad (no GPU, no Wan weights).

It follows the same storyboard as shots.json so the client can approve the
story and copy before spending GPU time on the real Wan 2.2 render.

    python3 preview_animatic.py            # -> out/preview_animatic.mp4 + out/poster.png
"""
import json
import math
import os
import subprocess

from PIL import Image, ImageDraw, ImageFilter

import adkit as K
from intro import DURATION as INTRO_DUR, Intro

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1280, 704, 24
OUT = os.path.join(HERE, "out")

# scene name -> seconds
SCENES = [("intro", INTRO_DUR), ("hero", 4.0), ("install", 9.0), ("heat", 4.5), ("end", 5.0)]


def scene_hero(t, cutout):
    img = K.gradient(W, H, (240, 249, 254), (175, 222, 246))
    s = int(H * (0.95 + 0.12 * t))
    prod = cutout.resize((s, s), Image.LANCZOS)
    img = img.convert("RGBA")
    img.alpha_composite(prod, (int(W * 0.5 - s * 0.05 - 40 * t), int(H * 0.52 - s * 0.5)))
    img = img.convert("RGB")
    d = ImageDraw.Draw(img, "RGBA")
    a = K.seg(t, 0.15, 0.4)
    d.text((int(W * 0.05), int(H * 0.16)), "Stop the cold", font=K.font(int(H * 0.1)), fill=K.NAVY + (int(255 * a),))
    a2 = K.seg(t, 0.35, 0.65)
    d.text((int(W * 0.05), int(H * 0.29)), "at the source.", font=K.font(int(H * 0.1)), fill=K.XPS_BLUE_DARK + (int(255 * a2),))
    return K.caption(img, "XPS FOAM INSULATION BOARD", K.seg(t, 0.55, 0.8))


def floor_section(t, heat=0.0):
    """Animated floor cross-section built bottom-up. t in [0,1] is build progress."""
    img = K.gradient(W, H, (246, 248, 250), (222, 230, 236))
    d = ImageDraw.Draw(img, "RGBA")
    x0, x1 = int(W * 0.06), int(W * 0.66)
    base = int(H * 0.9)
    layers = []  # (label, top_y, bottom_y)

    # 1. concrete slab (always there)
    slab_top = base - 100
    d.rectangle([x0, slab_top, x1, base], fill=K.CONCRETE)
    for i in range(60):  # aggregate speckle
        rx = x0 + (i * 97) % (x1 - x0)
        ry = slab_top + 10 + (i * 37) % 80
        d.ellipse([rx, ry, rx + 6, ry + 4], fill=(120, 120, 116))
    layers.append(("Concrete slab", slab_top, base))

    # 2. XPS boards slide in one by one
    xps_h = 95
    xps_top = slab_top - xps_h
    n = 5
    bw = (x1 - x0) / n
    for i in range(n):
        p = K.seg(t, 0.02 + i * 0.05, 0.10 + i * 0.05)
        if p <= 0:
            continue
        drop = int((1 - p) * 160)
        bx0 = int(x0 + i * bw) + 1
        bx1 = int(x0 + (i + 1) * bw) - 1
        d.rectangle([bx0, xps_top - drop, bx1, slab_top - drop], fill=K.XPS_BLUE + (int(255 * p),))
        d.rectangle([bx0, xps_top - drop, bx1, xps_top - drop + 8], fill=(150, 215, 245, int(255 * p)))
        d.line([(bx1, xps_top - drop), (bx1, slab_top - drop)], fill=K.XPS_BLUE_DARK + (int(255 * p),), width=2)
    if t > 0.1:
        layers.append(("XPS foam board", xps_top, slab_top))

    # 3. heating pipes
    screed_h = 85
    screed_top = xps_top - screed_h
    pipe_p = K.seg(t, 0.36, 0.52)
    npipes = 9
    for i in range(int(npipes * pipe_p + 0.999)):
        cx = x0 + (i + 0.5) * (x1 - x0) / npipes
        cy = xps_top - 22
        d.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], fill=K.PIPE)
        d.ellipse([cx - 7, cy - 7, cx + 7, cy + 7], fill=(255, 210, 200))
    if pipe_p > 0:
        layers.append(("Heating pipes", xps_top - 36, xps_top - 8))

    # 4. screed pours left -> right
    sp = K.seg(t, 0.54, 0.70)
    if sp > 0:
        sx = int(x0 + (x1 - x0) * sp)
        d.rectangle([x0, screed_top, sx, xps_top], fill=K.SCREED + (235,))
        for i in range(npipes):  # re-draw pipes visible through screed
            cx = x0 + (i + 0.5) * (x1 - x0) / npipes
            if cx < sx:
                cy = xps_top - 22
                d.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], fill=K.PIPE)
                d.ellipse([cx - 7, cy - 7, cx + 7, cy + 7], fill=(255, 210, 200))
        layers.append(("Cement screed", screed_top, xps_top))

    # 5. oak planks
    oak_h = 34
    oak_top = screed_top - oak_h
    nplank = 6
    pw = (x1 - x0) / nplank
    for i in range(nplank):
        p = K.seg(t, 0.72 + i * 0.035, 0.78 + i * 0.035)
        if p <= 0:
            continue
        lift = int((1 - p) * 50)
        px0 = int(x0 + i * pw)
        px1 = int(x0 + (i + 1) * pw) - 2
        d.rectangle([px0, oak_top - lift, px1, screed_top - lift], fill=K.OAK + (int(255 * p),))
        for g in range(3):
            gy = oak_top - lift + 6 + g * 7
            d.line([(px0 + 6, gy), (px1 - 6, gy + (g % 2) * 2)], fill=K.OAK_DARK + (int(200 * p),), width=1)
    if t > 0.8:
        layers.append(("Wood floor", oak_top, screed_top))

    # heat / cold arrows
    if heat > 0:
        for i in range(7):
            cx = x0 + (i + 0.5) * (x1 - x0) / 7
            ph = (heat * 2.2 + i * 0.13) % 1.0
            y = oak_top - 20 - ph * 120
            a = int(255 * heat * math.sin(ph * math.pi))
            for k in range(4):
                yy = y - k * 12
                xx = cx + 10 * math.sin((yy / 18.0) + i)
                d.ellipse([xx - 5, yy - 5, xx + 5, yy + 5], fill=K.WARM + (a,))
            d.polygon([(cx - 12, y - 52), (cx + 12, y - 52), (cx, y - 70)], fill=K.WARM + (a,))
        for i in range(6):  # cold rising from ground, stopped by XPS
            cx = x0 + (i + 0.7) * (x1 - x0) / 6
            ph = (heat * 1.6 + i * 0.21) % 1.0
            y = H + 10 - ph * (H + 10 - slab_top)
            a = int(200 * heat * (1 - ph))
            d.line([(cx, y), (cx, y + 30)], fill=(70, 120, 220, a), width=5)
            d.polygon([(cx - 10, y), (cx + 10, y), (cx, y - 14)], fill=(70, 120, 220, a))
        bar_a = int(230 * K.seg(heat, 0, 0.2))
        d.rectangle([x0, xps_top, x1, xps_top + 4], fill=(255, 255, 255, bar_a))

    # labels on the right
    lf = K.font(26, False)
    lx = x1 + 40
    prev = None
    for label, top, bot in layers:
        cy = real = (top + bot) // 2
        if prev is not None and cy > prev - 44:
            cy = prev - 44
        prev = cy
        hl = label.startswith("XPS")
        col = K.XPS_BLUE_DARK if hl else K.NAVY
        d.line([(x1 + 6, real), (lx - 20, cy), (lx - 6, cy)], fill=col + (200,), width=2)
        d.ellipse([x1 + 2, real - 4, x1 + 10, real + 4], fill=col)
        d.text((lx, cy - 16), label, font=K.font(28) if hl else lf, fill=col)

    d.text((x0, int(H * 0.06)), "HOW IT GOES IN", font=K.font(30, False), fill=K.XPS_BLUE_DARK)
    return img


def scene_install(t, cutout):
    img = floor_section(t)
    steps = [(0.0, "1. LAY THE BOARDS TIGHT ON THE SLAB"), (0.34, "2. CLIP HEATING PIPES ON TOP"),
             (0.53, "3. POUR THE SCREED"), (0.71, "4. FINISH WITH YOUR FLOOR")]
    cur = [s for s in steps if t >= s[0]][-1]
    nxt = [s[0] for s in steps if s[0] > cur[0]]
    end = nxt[0] if nxt else 1.0
    a = min(K.seg(t, cur[0], cur[0] + 0.04), 1 - K.seg(t, end - 0.03, end)) if nxt else K.seg(t, cur[0], cur[0] + 0.04)
    return _top_caption(img, cur[1], a)


def _top_caption(img, text, a):
    return K.caption(img, text, a, y_frac=0.12)


def scene_heat(t, cutout):
    img = floor_section(1.0, heat=max(0.02, t))
    return _top_caption(img, "LOCKS IN HEAT. BLOCKS COLD & DAMP.", K.seg(t, 0.05, 0.25))


def main():
    os.makedirs(OUT, exist_ok=True)
    card = json.load(open(os.path.join(HERE, "shots.json")))["end_card"]
    cutout = K.product_cutout()
    intro = Intro(W, H, cutout)
    fns = {"intro": lambda t, c: intro.frame(t * INTRO_DUR, int(t * INTRO_DUR * FPS)),
           "hero": scene_hero, "install": scene_install, "heat": scene_heat,
           "end": lambda t, c: K.end_card(W, H, t, c, card)}
    path = os.path.join(OUT, "preview_animatic.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                           "-crf", "18", "-movflags", "+faststart", path], stdin=subprocess.PIPE)
    prev_last = None
    fade = int(0.4 * FPS)
    for name, dur in SCENES:
        n = int(dur * FPS)
        for i in range(n):
            frame = fns[name](i / (n - 1), cutout)
            if prev_last is not None and i < fade:  # crossfade from previous scene
                frame = Image.blend(prev_last, frame, (i + 1) / fade)
            ff.stdin.write(frame.tobytes())
            last = frame
        prev_last = last
    ff.stdin.close()
    ff.wait()
    K.end_card(W, H, 1.0, cutout, card).save(os.path.join(OUT, "end_card.png"))
    poster = floor_section(1.0, heat=0.55)
    poster = _top_caption(poster, "WARM FLOORS START HERE", 1.0)
    poster.save(os.path.join(OUT, "poster_cross_section.png"))
    print("wrote", path)


if __name__ == "__main__":
    main()
