"""Add a screenshot to the site: crop it, write the two WebP widths and register it in manifest.json.

    python tools/shots.py <source.png> <slug/key> [--crop x0,y0,x1,y1] [--max 1440]

The crop is in source pixels. The image is written as <key>-800.webp and <key>-<max>.webp (or its own width when it
is narrower) under assets/img/projects/<slug>/, and manifest.json gets its widths and ratio, which the build reads.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
IMG = ROOT / "assets/img/projects"


def add(src: str | Path, key: str, crop: tuple[int, int, int, int] | None = None, top: int = 1440) -> dict:
    im = Image.open(src).convert("RGB")
    if crop:
        im = im.crop(crop)
    widths = sorted({800, min(top, im.width)}) if im.width > 800 else [im.width]
    out = IMG / key
    out.parent.mkdir(parents=True, exist_ok=True)
    for w in widths:
        h = round(im.height * w / im.width)
        im.resize((w, h), Image.LANCZOS).save(f"{out}-{w}.webp", "WEBP", quality=80, method=6)
    manifest = IMG / "manifest.json"
    data = json.loads(manifest.read_text(encoding="utf-8"))
    data[key] = {"w": widths, "ratio": [widths[-1], round(im.height * widths[-1] / im.width)]}
    manifest.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
    kb = sum((IMG / f"{key}-{w}.webp").stat().st_size for w in widths) // 1024
    print(f"{key}: {widths} ratio {data[key]['ratio']} ({kb} KB)")
    return data[key]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("key")
    ap.add_argument("--crop")
    ap.add_argument("--max", type=int, default=1440)
    a = ap.parse_args()
    add(a.src, a.key, tuple(int(v) for v in a.crop.split(",")) if a.crop else None, a.max)
