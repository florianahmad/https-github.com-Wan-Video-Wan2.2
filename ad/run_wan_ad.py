"""Render the XPS floor-insulation ad with Wan 2.2 and assemble the final cut.

Needs a CUDA GPU (24 GB+ VRAM for TI2V-5B with offloading, e.g. RTX 4090).

    # 1) one-time setup (clones Wan 2.2, installs deps, downloads TI2V-5B weights)
    python3 run_wan_ad.py setup
    # 2) generate every shot in shots.json (skips shots that already exist)
    python3 run_wan_ad.py generate [--only 02_lay] [--seed 42] [--steps 50]
    # 3) add captions + end card, crossfade, export out/xps_floor_ad.mp4
    python3 run_wan_ad.py assemble
"""
import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
WAN_DIR = os.environ.get("WAN_DIR", os.path.join(HERE, "Wan2.2"))
CKPT_DIR = os.environ.get("WAN_CKPT", os.path.join(HERE, "Wan2.2-TI2V-5B"))
CLIPS = os.path.join(HERE, "out", "clips")
CFG = json.load(open(os.path.join(HERE, "shots.json")))


def run(cmd, **kw):
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True, **kw)


def setup(_):
    if not os.path.isdir(WAN_DIR):
        run(["git", "clone", "--depth", "1", "https://github.com/Wan-Video/Wan2.2.git", WAN_DIR])
    run([sys.executable, "-m", "pip", "install", "-r", os.path.join(WAN_DIR, "requirements.txt")])
    if not os.path.isdir(CKPT_DIR):
        run([sys.executable, "-m", "pip", "install", "huggingface_hub[cli]"])
        run(["huggingface-cli", "download", "Wan-AI/Wan2.2-TI2V-5B", "--local-dir", CKPT_DIR])


def generate(a):
    os.makedirs(CLIPS, exist_ok=True)
    for shot in CFG["shots"]:
        if a.only and shot["id"] not in a.only:
            continue
        out = os.path.join(CLIPS, shot["id"] + ".mp4")
        if os.path.exists(out) and not a.force:
            print("skip (exists):", out)
            continue
        cmd = [sys.executable, "generate.py", "--task", CFG["model"], "--size", CFG["size"],
               "--frame_num", str(CFG["frame_num"]), "--ckpt_dir", CKPT_DIR,
               "--base_seed", str(a.seed), "--save_file", out, "--prompt", shot["prompt"]]
        if a.steps:
            cmd += ["--sample_steps", str(a.steps)]
        if not a.big_gpu:  # fits a 24 GB card
            cmd += ["--offload_model", "True", "--convert_model_dtype", "--t5_cpu"]
        if shot["mode"] == "i2v":
            cmd += ["--image", os.path.join(HERE, shot["image"])]
        run(cmd, cwd=WAN_DIR)


def assemble(a):
    sys.path.insert(0, HERE)
    import numpy as np
    from PIL import Image

    import adkit as K
    from intro import DURATION as INTRO_DUR, Intro

    fps = CFG["fps"]
    out_path = os.path.join(HERE, "out", "xps_floor_ad.mp4")
    clips = [(s, os.path.join(CLIPS, s["id"] + ".mp4")) for s in CFG["shots"]]
    clips = [(s, p) for s, p in clips if os.path.exists(p)]
    if not clips:
        sys.exit("No clips in out/clips. Run `generate` first.")
    W, H = map(int, CFG["size"].split("*"))
    cutout = K.product_cutout()

    def frames_of(path):
        p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", path, "-vf",
                              f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={fps}",
                              "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        while True:
            buf = p.stdout.read(W * H * 3)
            if len(buf) < W * H * 3:
                break
            yield Image.fromarray(np.frombuffer(buf, np.uint8).reshape(H, W, 3))
        p.wait()

    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-pix_fmt",
                           "yuv420p", "-crf", "17", "-movflags", "+faststart", out_path], stdin=subprocess.PIPE)
    fade = int(0.4 * fps)
    prev = None
    if not a.no_intro:  # cinematic Cosy Space brand intro
        intro = Intro(W, H, cutout)
        for i in range(int(INTRO_DUR * fps)):
            prev = intro.frame(i / fps, i)
            ff.stdin.write(prev.tobytes())
    for shot, path in clips:
        frames = list(frames_of(path))
        n = len(frames)
        for i, fr in enumerate(frames):
            t = i / max(1, n - 1)
            fr = K.caption(fr, shot["caption"], min(K.seg(t, 0.08, 0.2), 1 - K.seg(t, 0.9, 1.0)))
            if prev is not None and i < fade:
                fr = Image.blend(prev, fr, (i + 1) / fade)
            ff.stdin.write(fr.tobytes())
        prev = fr
    n = int(4.5 * fps)
    for i in range(n):
        fr = K.end_card(W, H, i / (n - 1), cutout, CFG["end_card"])
        if i < fade:
            fr = Image.blend(prev, fr, (i + 1) / fade)
        ff.stdin.write(fr.tobytes())
    ff.stdin.close()
    ff.wait()
    print("wrote", out_path)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("setup").set_defaults(fn=setup)
    g = sub.add_parser("generate")
    g.add_argument("--only", nargs="*")
    g.add_argument("--seed", type=int, default=42)
    g.add_argument("--steps", type=int, default=None, help="fewer = faster drafts (e.g. 25)")
    g.add_argument("--force", action="store_true")
    g.add_argument("--big_gpu", action="store_true", help="80 GB GPU: no offloading")
    g.set_defaults(fn=generate)
    s = sub.add_parser("assemble")
    s.add_argument("--no_intro", action="store_true", help="skip the brand intro")
    s.set_defaults(fn=assemble)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
