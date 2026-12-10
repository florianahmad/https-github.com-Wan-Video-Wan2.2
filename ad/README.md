# Cosy Space XPS Foam Board: floor-installation video ad (Wan 2.2)

A 9-second cinematic brand intro, then a 6-shot ad (about 45 seconds in total) showing XPS insulation board going into a floor:
hero shot of the product, laying the boards on the slab, cutting, underfloor
heating and screed, a cutaway of the heat staying in, then the finished warm room
and an end card.

| File | What it is |
|---|---|
| `shots.json` | Storyboard: Wan 2.2 prompts and on-screen captions for each shot, plus the end-card copy |
| `run_wan_ad.py` | `setup` / `generate` / `assemble`: renders each shot with Wan 2.2 TI2V-5B and cuts the final ad |
| `preview_animatic.py` | CPU-only animatic of the same story, to approve before spending GPU time |
| `intro.py` | Cinematic intro: snowy cold open, spotlight reveal of the board, warm bloom, Cosy Space logo reveal |
| `adkit.py` | Shared captions, end card and brand colours |
| `out/` | Preview animatic, end card, cross-section poster |

## Render the real ad (CUDA GPU, 24 GB+ VRAM)

```bash
cd ad
python3 run_wan_ad.py setup                  # clone Wan 2.2, pip install, download TI2V-5B (~32 GB)
python3 run_wan_ad.py generate --steps 25    # quick draft; leave out --steps for full 50-step quality
python3 run_wan_ad.py assemble               # -> out/xps_floor_ad.mp4 (add --no_intro to skip the intro)
```

Shot `01_hero` is image-to-video from `assets/product.jpg`, so the real product
appears. The other shots are text-to-video. To regenerate one shot, run
`generate --only 03_cut --seed 7 --force`. To change wording, edit `shots.json`.

## Finished files (`final/`)

`python3 finalize.py` adds a synthesised soundtrack (made in code, no licensed music) and exports:

| File | Use |
|---|---|
| `CosySpace_XPS_Ad_16x9_1080p.mp4` | YouTube, website, TV screens |
| `CosySpace_XPS_Ad_9x16.mp4` | Instagram Reels, TikTok, Stories |
| `CosySpace_XPS_Ad_1x1.mp4` | Feed posts |
| `CosySpace_XPS_Ad_soundtrack.wav` | The music on its own |

These are cut from the motion-graphics version. Once you have the Wan 2.2 cut,
run `python3 finalize.py out/xps_floor_ad.mp4` to finish it the same way.
