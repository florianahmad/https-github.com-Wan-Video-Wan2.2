"""Turn out/preview_animatic.mp4 into finished, delivery-ready masters.

    python3 finalize.py
      -> final/CosySpace_XPS_Ad_16x9_1080p.mp4   (YouTube, TV, website)
      -> final/CosySpace_XPS_Ad_9x16.mp4         (Reels, TikTok, Stories)
      -> final/CosySpace_XPS_Ad_1x1.mp4          (Feed posts)
      -> final/CosySpace_XPS_Ad_soundtrack.wav

Pass a different source to finish the Wan 2.2 cut instead:
    python3 finalize.py out/xps_floor_ad.mp4
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FINAL = os.path.join(HERE, "final")


def run(cmd):
    subprocess.run(cmd, check=True)


def main():
    src = os.path.join(HERE, sys.argv[1] if len(sys.argv) > 1 else "out/preview_animatic.mp4")
    os.makedirs(FINAL, exist_ok=True)
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                         "-of", "csv=p=0", src]).decode())
    wav = os.path.join(FINAL, "CosySpace_XPS_Ad_soundtrack.wav")
    run([sys.executable, os.path.join(HERE, "soundtrack.py"), str(dur), wav])
    logo = os.path.join(HERE, "assets", "logo.png")
    enc = ["-c:v", "libx264", "-preset", "slow", "-crf", "21", "-maxrate", "12M", "-bufsize", "24M", "-pix_fmt", "yuv420p", "-r", "24",
           "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", "-shortest"]
    base = ["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-i", wav]

    # 16:9 Full HD
    run(base + ["-vf", "scale=1964:1080:flags=lanczos,crop=1920:1080,unsharp=5:5:0.4", *enc,
                os.path.join(FINAL, "CosySpace_XPS_Ad_16x9_1080p.mp4")])

    # 9:16 and 1:1: the film sits on a blurred, darkened copy of itself, logo band on top
    for name, W, H, vy, lw in [("9x16", 1080, 1920, 760, 560), ("1x1", 1080, 1080, 330, 380)]:
        vh = int(1080 * 704 / 1280)
        fc = (f"[0:v]split[a][b];"
              f"[a]scale=-2:{H},crop={W}:{H},gblur=sigma=40,eq=brightness=-0.12:saturation=0.8[bg];"
              f"[b]scale={W}:{vh}:flags=lanczos[fg];"
              f"[bg][fg]overlay=0:{vy}[v1];"
              f"[2:v]scale={lw}:-1[lg];"
              f"color=c=white@0.92:s={W}x{vy - 40}[band];"
              f"[v1][band]overlay=0:0[v2];"
              f"[v2][lg]overlay=(W-w)/2:({vy - 40}-h)/2[v3]")
        if name == "9x16":  # fill the space under the film with the message
            fb = "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf"
            fm = "/usr/share/fonts/opentype/inter/InterDisplay-Medium.otf"
            fc += (f";[v3]drawtext=fontfile={fb}:text='Warm Floors':fontsize=104:fontcolor=white:x=(w-tw)/2:y=1440,"
                   f"drawtext=fontfile={fb}:text='Start Here.':fontsize=104:fontcolor=white:x=(w-tw)/2:y=1560,"
                   f"drawbox=x=250:y=1730:w=580:h=84:color=0xB91414@1:t=fill,"
                   f"drawtext=fontfile={fm}:text='XPS FOAM INSULATION BOARD':fontsize=34:fontcolor=white:"
                   f"x=(w-tw)/2:y=1756[v]")
        else:
            fc += ";[v3]null[v]"
        run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-i", wav, "-loop", "1", "-i", logo,
             "-filter_complex", fc, "-map", "[v]", "-map", "1:a", *enc,
             os.path.join(FINAL, f"CosySpace_XPS_Ad_{name}.mp4")])
    for f in sorted(os.listdir(FINAL)):
        print(f, os.path.getsize(os.path.join(FINAL, f)) // 1024, "KB")


if __name__ == "__main__":
    main()
