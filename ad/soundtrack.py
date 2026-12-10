"""Synthesised soundtrack for the Cosy Space ad (no samples, no downloads).

Cues line up with intro.py and preview_animatic.py:
  cold wind + low minor drone -> riser -> spotlight "thunk" at 3.45 s ->
  warm major pad, dust shimmer -> bloom swell + logo chime at ~7 s ->
  soft pulse bed under the explainer -> resolve chord + chime on the end card.

    python3 soundtrack.py <duration_seconds> <out.wav>
"""
import sys
import wave

import numpy as np

SR = 48000


def env(t, a, b, fade_in=0.5, fade_out=0.5):
    e = np.clip((t - a) / max(fade_in, 1e-3), 0, 1) * np.clip((b - t) / max(fade_out, 1e-3), 0, 1)
    return e * e * (3 - 2 * e)


def note(f):
    return 440.0 * 2 ** ((f - 69) / 12)


def pad(t, midis, a, b, fi=1.0, fo=1.0, amp=0.08):
    out = np.zeros_like(t)
    for m in midis:
        f = note(m)
        for det in (-0.12, 0.0, 0.12):  # chorus-y detune
            ph = 2 * np.pi * f * (1 + det / 100) * t
            out += np.sin(ph) + 0.25 * np.sin(2 * ph) + 0.1 * np.sin(3 * ph)
    return out / (len(midis) * 3) * amp * env(t, a, b, fi, fo)


def bell(t, midi, at, amp=0.18, decay=1.8):
    f = note(midi)
    x = t - at
    m = x >= 0
    out = np.zeros_like(t)
    xs = x[m]
    out[m] = (np.sin(2 * np.pi * f * xs) + 0.4 * np.sin(2 * np.pi * f * 2.76 * xs) * np.exp(-xs * 3)
              + 0.2 * np.sin(2 * np.pi * f * 5.4 * xs) * np.exp(-xs * 6)) * np.exp(-xs * decay)
    return out * amp


def lowpass(x, alpha):
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):  # simple one-pole
        acc += alpha * (x[i] - acc)
        y[i] = acc
    return y


def build(dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    rng = np.random.default_rng(1)
    noise = rng.normal(0, 1, n)
    mix = np.zeros(n)

    # cold wind: band-limited noise with slow gusts
    wind = lowpass(noise, 0.02) - lowpass(noise, 0.002)
    gust = 0.6 + 0.4 * np.sin(2 * np.pi * 0.23 * t) * np.sin(2 * np.pi * 0.11 * t + 1)
    mix += wind * gust * 0.9 * env(t, 0, 3.6, 1.0, 0.6)
    # low minor drone (A minor) in the cold open
    mix += pad(t, [45, 52, 57, 60], 0.0, 3.5, 1.5, 0.3, 0.10)
    # riser into the spotlight
    r = env(t, 2.2, 3.45, 1.2, 0.03)
    mix += (lowpass(noise, 0.05 + 0.0) * r * np.clip((t - 2.2) / 1.25, 0, 1) ** 2) * 1.6
    # spotlight thunk: sub drop + click
    x = t - 3.45
    m = x >= 0
    mix[m] += np.sin(2 * np.pi * (55 - 20 * np.clip(x[m], 0, 0.4)) * x[m]) * np.exp(-x[m] * 5) * 0.55
    mix[m] += noise[m] * np.exp(-x[m] * 90) * 0.25
    # warm major pad (F - C/E - Am - G across the explainer), then resolve on C
    chords = [([53, 60, 65, 69], 3.5, 7.0), ([52, 60, 64, 67], 7.0, 13.5), ([57, 60, 64, 69], 13.5, 19.5),
              ([55, 59, 62, 67], 19.5, 26.0), ([48, 55, 60, 64, 67], 26.0, dur)]
    for i, (c, a, b) in enumerate(chords):
        mix += pad(t, c, a - 0.3, b + 0.3, 0.8, 0.8 if i < len(chords) - 1 else 2.0, 0.11)
    # dust shimmer in the beam
    for k, at in enumerate(np.arange(3.8, 6.4, 0.32)):
        mix += bell(t, 84 + [0, 4, 7, 12][k % 4], at, 0.035, 3.0)
    # bloom swell + logo chime
    mix += lowpass(noise, 0.08) * env(t, 5.9, 7.05, 1.0, 0.08) * 0.35
    mix += bell(t, 72, 7.0, 0.22, 1.2) + bell(t, 79, 7.0, 0.12, 1.4) + bell(t, 84, 7.25, 0.08, 1.6)
    # soft pulse bed under the explainer (quarter notes at 96 bpm)
    beat = 60 / 96
    for bt in np.arange(9.2, dur - 4.5, beat):
        x = t - bt
        m = (x >= 0) & (x < 0.5)
        mix[m] += np.sin(2 * np.pi * 65.4 * x[m]) * np.exp(-x[m] * 9) * 0.22
    for bt in np.arange(9.2 + beat / 2, dur - 4.5, beat):
        x = t - bt
        m = (x >= 0) & (x < 0.1)
        mix[m] += noise[m] * np.exp(-x[m] * 60) * 0.03
    # end-card chime
    end = dur - 5.0
    mix += bell(t, 76, end + 0.3, 0.14, 1.0) + bell(t, 84, end + 0.55, 0.10, 1.0) + bell(t, 79, end + 0.8, 0.08, 1.2)

    # gentle stereo + master
    left = mix + 0.15 * np.roll(mix, int(0.011 * SR))
    right = mix + 0.15 * np.roll(mix, int(0.017 * SR))
    st = np.stack([left, right], 1)
    st *= env(t, 0, dur, 0.3, 1.2)[:, None]
    st = np.tanh(st * 1.4) / np.tanh(1.4)
    st *= 0.89 / max(1e-6, np.abs(st).max())
    return (st * 32767).astype(np.int16)


def main():
    dur, out = float(sys.argv[1]), sys.argv[2]
    data = build(dur)
    with wave.open(out, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())
    print("wrote", out)


if __name__ == "__main__":
    main()
