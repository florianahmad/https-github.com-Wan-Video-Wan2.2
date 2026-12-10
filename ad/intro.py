"""Cinematic brand intro for the Cosy Space XPS ad (about 8.5 s).

Beats:
  0.0-3.3  Cold open: dark winter night, drifting snow, frost creeping in from the
           edges, letterboxed. "Every winter..." / "...the cold creeps up through your floor."
  3.3-6.4  A spotlight clicks on. The XPS board is revealed in the beam with dust
           motes, a glossy floor reflection, a light sweep across the board, and the
           grade warming from icy blue to amber.
  6.4-7.1  Warm bloom from the board whites out the frame; the letterbox opens.
  7.0-8.5  The Cosy Space logo resolves out of the light (blur to sharp, slow
           push), red swoosh glow, product line underneath.

Used by preview_animatic.py and run_wan_ad.py (prepended to the Wan 2.2 cut).
"""
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import adkit as K

DURATION = 9.0
BRAND_RED = (185, 20, 20)
BRAND_GREY = (64, 64, 64)


class Intro:
    def __init__(self, w, h, cutout):
        self.w, self.h = w, h
        self.cutout = cutout.crop(cutout.getbbox())
        rnd = random.Random(7)
        self.snow = [(rnd.random(), rnd.random(), 0.04 + rnd.random() * 0.12, 1 + rnd.random() * 3.5,
                      rnd.random() * 6.28) for _ in range(260)]
        self.dust = [(rnd.random(), rnd.random(), rnd.random() * 6.28, 0.5 + rnd.random() * 2.2)
                     for _ in range(120)]
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        nx, ny = (xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2)
        r = np.sqrt(nx ** 2 * 0.8 + ny ** 2)
        self.vignette = np.clip(1.15 - 0.55 * r ** 2, 0.25, 1.0)[..., None]
        self.edge = np.clip((r - 0.55) / 0.6, 0, 1)[..., None]  # where frost grows
        frost = np.random.default_rng(3).random((h // 2, w // 2)).astype(np.float32)
        frost = np.asarray(Image.fromarray((frost * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
                           .filter(ImageFilter.GaussianBlur(0.8)), np.float32)[..., None] / 255
        self.frost_tex = frost
        self.grain = [np.random.default_rng(i).normal(0, 1, (h, w, 1)).astype(np.float32) for i in range(6)]
        # night background: deep navy at top, faint floor at bottom
        bg = np.zeros((h, w, 3), np.float32)
        top, mid = np.array([6, 12, 24], np.float32), np.array([18, 30, 50], np.float32)
        k = (yy / h)[..., None]
        bg[:] = top * (1 - k) + mid * k
        hz = int(h * 0.70)
        fl = np.clip((yy - hz) / (h - hz), 0, 1)[..., None]
        floor = np.array([34, 44, 60], np.float32) * (1 - fl * 0.6)
        bg = np.where(yy[..., None] >= hz, floor, bg)
        bg[hz:hz + 2] += 18  # faint horizon edge
        self.bg = bg
        self.horizon = int(h * 0.70)
        # spotlight cone (white, alpha in L)
        cone = Image.new("L", (w, h), 0)
        cd = ImageDraw.Draw(cone)
        cx = w * 0.5
        cd.polygon([(cx - 40, -10), (cx + 40, -10), (cx + w * 0.30, self.horizon + 40), (cx - w * 0.30, self.horizon + 40)],
                   fill=120)
        cd.ellipse([cx - w * 0.33, self.horizon - 30, cx + w * 0.33, self.horizon + 70], fill=170)
        self.cone = np.asarray(cone.filter(ImageFilter.GaussianBlur(40)), np.float32)[..., None] / 255
        lg = Image.open(os.path.join(K.HERE, "assets", "logo.png")).convert("RGBA")
        lw = int(w * 0.52)
        self.logo = lg.resize((lw, int(lg.height * lw / lg.width)), Image.LANCZOS)
        self.logo_blur = [self.logo.filter(ImageFilter.GaussianBlur(b)) for b in (24, 12, 6, 3, 1)]

    # ---------- helpers ----------
    def _text(self, img, text, y, a, size, color=(235, 242, 250), spacing=3):
        if a <= 0:
            return
        d = ImageDraw.Draw(img, "RGBA")
        f = K.font(size, bold=False)
        total = sum(d.textlength(c, font=f) + spacing for c in text) - spacing
        x = (self.w - total) / 2
        rise = (1 - a) * 12
        for c in text:
            d.text((x, y + rise), c, font=f, fill=color + (int(255 * a),))
            x += d.textlength(c, font=f) + spacing

    def _particles(self, t_sec, warm, spot, snow=True, dust=True):
        w, h = self.w, self.h
        layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        snow_a = 1 - warm
        if snow and snow_a > 0.01:
            for x, y, sp, sz, ph in self.snow:
                py = ((y + t_sec * sp) % 1.1 - 0.05) * h
                px = (x + 0.02 * math.sin(t_sec * 0.8 + ph)) * w
                a = int(200 * snow_a * (0.4 + 0.6 * sz / 4.5))
                d.ellipse([px - sz, py - sz, px + sz, py + sz], fill=(220, 235, 255, a))
        if dust and spot > 0.01:  # dust motes in the beam
            cx = w * 0.5
            for x, y, ph, sz in self.dust:
                py = (y * 0.95 + 0.03 * math.sin(t_sec * 0.6 + ph) - t_sec * 0.01) % 1.0 * self.horizon
                half = 40 + (w * 0.30 - 40) * (py / self.horizon)
                px = cx + (x * 2 - 1) * half * 0.9 + 6 * math.sin(t_sec + ph)
                tw = 0.5 + 0.5 * math.sin(t_sec * 3 + ph * 5)
                d.ellipse([px - sz, py - sz, px + sz, py + sz], fill=(255, 236, 200, int(170 * spot * tw)))
        return layer.filter(ImageFilter.GaussianBlur(1.2))

    def _finish(self, arr, i, letterbox, vig=1.0):
        arr = arr * (1 - vig + vig * self.vignette) + self.grain[i % len(self.grain)] * 6.0
        img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
        if letterbox > 0:
            bar = int(((self.h - self.w / 2.39) / 2) * letterbox)
            d = ImageDraw.Draw(img)
            d.rectangle([0, 0, self.w, bar], fill=(0, 0, 0))
            d.rectangle([0, self.h - bar, self.w, self.h], fill=(0, 0, 0))
        return img

    # ---------- main ----------
    def frame(self, t_sec, i=0):
        w, h = self.w, self.h
        T = t_sec
        fade_in = K.seg(T, 0.0, 0.8)
        spot = 0.0 if T < 3.3 else (0.35 if T < 3.38 else (0.0 if T < 3.45 else K.seg(T, 3.45, 3.9)))
        warm = K.seg(T, 3.6, 6.0)
        bloom = K.seg(T, 6.3, 7.05)
        logo_t = K.seg(T, 6.9, 8.4)

        if bloom >= 1.0:
            return self._logo_frame(T, logo_t, i)

        arr = self.bg.copy()
        # grade: cold blue -> warm amber ambient
        cold_tint = np.array([0.85, 0.95, 1.25], np.float32)
        warm_tint = np.array([1.35, 1.05, 0.75], np.float32)
        arr *= cold_tint * (1 - warm) + warm_tint * warm
        # spotlight
        if spot > 0:
            beam_col = np.array([255, 232, 196], np.float32) * (0.75 + 0.25 * warm)
            arr = arr + self.cone * beam_col * spot * 0.85
        img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
        img.alpha_composite(self._particles(T, warm, spot))

        # product with reflection, push-in
        reveal = K.seg(T, 3.45, 4.6)
        if reveal > 0:
            push = 1.0 + 0.10 * K.seg(T, 3.45, 6.4)
            cw, ch = self.cutout.size
            s = int(w * 0.50 * push)
            sh_ = int(s * ch / cw)
            prod = self.cutout.resize((s, sh_), Image.LANCZOS)
            # light sweep across the board
            sweep = K.seg(T, 4.6, 5.5)
            if 0 < sweep < 1:
                band = Image.new("L", (s, sh_), 0)
                bd = ImageDraw.Draw(band)
                bx = -s * 0.4 + sweep * s * 1.8
                bd.polygon([(bx, 0), (bx + s * 0.12, 0), (bx - s * 0.25, sh_), (bx - s * 0.37, sh_)], fill=170)
                band = band.filter(ImageFilter.GaussianBlur(s * 0.03))
                white = Image.new("RGBA", (s, sh_), (255, 255, 255, 0))
                mask = Image.fromarray((np.asarray(band, np.float32) * np.asarray(prod.split()[3], np.float32) / 255).astype(np.uint8))
                white.putalpha(mask)
                prod = Image.alpha_composite(prod, white)
            lit = np.asarray(prod, np.float32)
            lit[..., :3] *= 0.55 + 0.45 * spot  # dim until the light is full
            lit[..., 3] *= reveal
            prod = Image.fromarray(lit.astype(np.uint8))
            px = (w - s) // 2
            py = self.horizon + int(h * 0.07) - sh_ + int((1 - reveal) * 30)
            # contact shadow
            sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            ImageDraw.Draw(sh).ellipse([px - s * 0.02, py + sh_ * 0.55, px + s * 1.02, py + sh_ * 1.06],
                                       fill=(0, 0, 0, int(150 * reveal)))
            img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(20)))
            # glossy floor reflection
            ref = prod.transpose(Image.FLIP_TOP_BOTTOM)
            ra = np.asarray(ref, np.float32)
            fade = np.linspace(0.22, 0.0, sh_, dtype=np.float32)[:, None]
            ra[..., 3] *= fade
            ref = Image.fromarray(ra.astype(np.uint8)).filter(ImageFilter.GaussianBlur(3))
            img.alpha_composite(ref, (px, py + sh_ - 4))
            img.alpha_composite(prod, (px, py))

        img = img.convert("RGB")

        # cold-open copy
        a1 = min(K.seg(T, 0.5, 1.1), 1 - K.seg(T, 3.0, 3.3))
        a2 = min(K.seg(T, 1.5, 2.1), 1 - K.seg(T, 3.0, 3.3))
        self._text(img, "Every winter,", int(h * 0.36), a1, int(h * 0.05))
        self._text(img, "the cold creeps up through your floor.", int(h * 0.46), a2, int(h * 0.05))
        # reveal copy
        a3 = min(K.seg(T, 4.9, 5.4), 1 - K.seg(T, 6.2, 6.5))
        self._text(img, "UNTIL NOW", int(h * 0.16), a3, int(h * 0.034), color=(255, 226, 180), spacing=10)

        arr = np.asarray(img, np.float32)
        # frost creeping in from the edges during the cold open
        frost = K.seg(T, 0.3, 3.2) * (1 - K.seg(T, 3.6, 5.0))
        if frost > 0:
            m = np.clip(self.edge * frost * 1.3, 0, 1) ** 1.5 * (0.30 + 0.25 * self.frost_tex)
            arr = arr * (1 - m) + np.array([200, 225, 245], np.float32) * m
        # warm bloom whiteout
        if bloom > 0:
            arr = arr * (1 - bloom) + np.array([255, 248, 238], np.float32) * bloom
        arr *= fade_in
        return self._finish(arr, i, 1 - bloom)

    def _logo_frame(self, T, lt, i):
        w, h = self.w, self.h
        img = Image.new("RGB", (w, h), (255, 248, 238))
        # soft warm radial glow behind the logo
        glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        gd.ellipse([w * 0.18, h * 0.12, w * 0.62, h * 0.62], fill=BRAND_RED + (int(40 * K.seg(lt, 0.15, 0.6)),))
        img = img.convert("RGBA")
        img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(80)))
        # logo: blur -> sharp, slow push
        idx = min(len(self.logo_blur), int(lt / 0.55 * len(self.logo_blur)))
        lg = self.logo_blur[idx] if idx < len(self.logo_blur) else self.logo
        sc = 1.10 - 0.10 * K.ease(lt) + 0.02 * lt
        lw, lh = int(lg.width * sc), int(lg.height * sc)
        lg = lg.resize((lw, lh), Image.LANCZOS)
        la = np.asarray(lg, np.float32)
        la[..., 3] *= K.seg(lt, 0.0, 0.35)
        img.alpha_composite(Image.fromarray(la.astype(np.uint8)), ((w - lw) // 2, int(h * 0.40 - lh / 2)))
        img = img.convert("RGB")
        d = ImageDraw.Draw(img, "RGBA")
        la2 = K.seg(lt, 0.45, 0.75)
        lwid = int(w * 0.16 * la2)
        d.rectangle([w // 2 - lwid, int(h * 0.70), w // 2 + lwid, int(h * 0.70) + 3], fill=BRAND_RED + (int(255 * la2),))
        self._text(img, "XPS FOAM INSULATION BOARD", int(h * 0.74), K.seg(lt, 0.55, 0.85), int(h * 0.036),
                   color=BRAND_GREY, spacing=8)
        arr = np.asarray(img, np.float32)
        out = K.seg(T, DURATION - 0.35, DURATION)  # clear the frame before the next scene
        arr = arr * (1 - out) + np.array([255, 248, 238], np.float32) * out
        return self._finish(arr, i, 0, vig=0.2 * (1 - out))
