"""Shared drawing helpers for the XPS floor-insulation ad.

Used by both `assemble.py` (overlays on real Wan 2.2 clips) and
`preview_animatic.py` (a CPU-only animatic of the same storyboard).
"""
import math
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))

FONT_BOLD = "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf"
FONT_MED = "/usr/share/fonts/opentype/inter/InterDisplay-Medium.otf"
FALLBACK = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# Palette taken from the product photo.
XPS_BLUE = (92, 190, 236)
XPS_BLUE_DARK = (38, 128, 190)
NAVY = (14, 36, 64)
WARM = (255, 150, 60)
CONCRETE = (150, 150, 146)
SCREED = (196, 192, 184)
OAK = (196, 146, 92)
OAK_DARK = (160, 112, 66)
PIPE = (220, 50, 50)
WHITE = (255, 255, 255)


def font(size, bold=True):
    path = FONT_BOLD if bold else FONT_MED
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.truetype(FALLBACK, size)


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def seg(t, start, end):
    """Eased progress of t within [start, end]."""
    if end <= start:
        return 1.0 if t >= end else 0.0
    return ease((t - start) / (end - start))


def product_cutout():
    """The product photo with its white background made transparent."""
    im = Image.open(os.path.join(HERE, "assets", "product.jpg")).convert("RGBA")
    px = im.load()
    w, h = im.size
    for y in range(h):
        for x in range(w):
            r, g, b, _ = px[x, y]
            m = min(r, g, b)
            if m > 245 and max(r, g, b) - m < 8:
                px[x, y] = (r, g, b, 0)
            elif m > 232 and max(r, g, b) - m < 12:
                px[x, y] = (r, g, b, int(255 * (245 - m) / 13))
    return im


def gradient(w, h, top, bottom):
    img = Image.new("RGB", (w, h), top)
    d = ImageDraw.Draw(img)
    for y in range(h):
        k = y / max(1, h - 1)
        d.line([(0, y), (w, y)], fill=tuple(int(a + (b - a) * k) for a, b in zip(top, bottom)))
    return img


def caption(img, text, alpha=1.0, y_frac=0.82):
    """Lower-third caption bar: blue accent + bold white text on navy pill."""
    if alpha <= 0:
        return img
    w, h = img.size
    f = font(int(h * 0.055))
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    tw = d.textlength(text, font=f)
    pad_x, pad_y = int(h * 0.035), int(h * 0.022)
    bh = int(h * 0.055) + 2 * pad_y
    slide = int((1 - alpha) * 40)
    x0 = int(w * 0.05) - slide
    y0 = int(h * y_frac)
    a = int(220 * alpha)
    d.rounded_rectangle([x0, y0, x0 + tw + 2 * pad_x + 14, y0 + bh], radius=10, fill=NAVY + (a,))
    d.rectangle([x0, y0, x0 + 10, y0 + bh], fill=XPS_BLUE + (int(255 * alpha),))
    d.text((x0 + 14 + pad_x, y0 + pad_y - int(h * 0.006)), text, font=f, fill=WHITE + (int(255 * alpha),))
    out = img.convert("RGBA")
    out.alpha_composite(layer)
    return out.convert("RGB")


def end_card(w, h, t, cutout, card):
    """Animated end card. t in [0, 1]."""
    img = gradient(w, h, (236, 247, 253), (190, 228, 247))
    d = ImageDraw.Draw(img)
    # product, left half, gentle float
    s = int(h * 0.92)
    prod = cutout.resize((s, s), Image.LANCZOS)
    py = int(h * 0.04 + math.sin(t * math.pi) * 6)
    px = int(w * 0.0 - (1 - seg(t, 0, 0.25)) * w * 0.3)
    shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).ellipse([px + s * 0.1, py + s * 0.78, px + s * 0.95, py + s * 0.86], fill=(20, 60, 100, 70))
    img = img.convert("RGBA")
    img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(18)))
    img.alpha_composite(prod, (px, py))
    img = img.convert("RGB")
    d = ImageDraw.Draw(img, "RGBA")

    x = int(w * 0.53)
    a1 = seg(t, 0.12, 0.32)
    logo_path = os.path.join(HERE, "assets", "logo.png")
    if os.path.exists(logo_path):
        lg = Image.open(logo_path).convert("RGBA")
        lw = int(w * 0.24)
        lg = lg.resize((lw, int(lg.height * lw / lg.width)), Image.LANCZOS)
        la = lg.split()[3].point(lambda v: int(v * a1))
        lg.putalpha(la)
        img.paste(lg, (x - 8, int(h * 0.03)), lg)
    d.text((x, int(h * 0.235)), card["sub"].upper(), font=font(int(h * 0.036), False),
           fill=XPS_BLUE_DARK + (int(255 * a1),))
    a2 = seg(t, 0.18, 0.40)
    hf = font(int(h * 0.088))
    words = card["headline"].split()
    line1 = " ".join(words[:2])
    line2 = " ".join(words[2:])
    d.text((x, int(h * 0.29)), line1, font=hf, fill=NAVY + (int(255 * a2),))
    d.text((x, int(h * 0.39)), line2, font=hf, fill=NAVY + (int(255 * a2),))
    bf = font(int(h * 0.036), False)
    for i, b in enumerate(card["bullets"]):
        ab = seg(t, 0.35 + i * 0.08, 0.5 + i * 0.08)
        by = int(h * (0.54 + i * 0.065))
        bx = x + int((1 - ab) * 30)
        d.ellipse([bx, by + 6, bx + 22, by + 28], fill=XPS_BLUE + (int(255 * ab),))
        d.line([(bx + 6, by + 17), (bx + 10, by + 22), (bx + 17, by + 11)], fill=WHITE + (int(255 * ab),), width=3)
        d.text((bx + 36, by), b, font=bf, fill=NAVY + (int(255 * ab),))
    ac = seg(t, 0.62, 0.8)
    cf = font(int(h * 0.036))
    cw = d.textlength(card["cta"], font=cf)
    cy = int(h * 0.78)
    d.rounded_rectangle([x, cy, x + cw + 56, cy + int(h * 0.09)], radius=int(h * 0.045),
                        fill=(185, 20, 20, int(255 * ac)))
    d.text((x + 28, cy + int(h * 0.022)), card["cta"], font=cf, fill=WHITE + (int(255 * ac),))
    return img
