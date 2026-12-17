"""Preview images of every CV, for the CV shelf and the preview window.

Run it after replacing a PDF in assets/cv/, then run build.py:

    python tools/cv_previews.py
    python tools/build.py

It needs pypdfium2 and Pillow. For each CV it writes, in assets/img/cv/:
  <key>-<n>.webp      every page at 900 px wide, 16 colours, lossless (text stays crisp at half the
                      weight of lossy WebP), loaded only when the preview opens
  <key>-thumb.webp    the top of page 1 at 320 x 240, for the shelf
"""
from __future__ import annotations

import json
from pathlib import Path

import pypdfium2 as pdfium
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets/img/cv"

# key, PDF, label (en || fr), language of the CV
CVS = [
    ("en", "assets/cv/English/Mohamed-Ben-Naima-CV-EN.pdf"),
    ("fr", "assets/cv/French/Mohamed-Ben-Naima-CV-FR.pdf"),
    ("cloud", "assets/cv/English/Mohamed-Ben-Naima-CV-Cloud-EN.pdf"),
    ("devsecops", "assets/cv/English/Mohamed-Ben-Naima-CV-DevSecOps-EN.pdf"),
    ("software", "assets/cv/English/Mohamed-Ben-Naima-CV-Software-Engineering-EN.pdf"),
    ("network", "assets/cv/English/Mohamed-Ben-Naima-CV-Network-EN.pdf"),
]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.webp"):
        old.unlink()
    pages: dict[str, int] = {}
    for key, rel in CVS:
        pdf = pdfium.PdfDocument(str(ROOT / rel))
        pages[key] = len(pdf)
        for i in range(len(pdf)):
            page = pdf[i]
            img = page.render(scale=900 / page.get_width()).to_pil().convert("RGB")
            img = img.quantize(colors=16, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert("RGB")
            img.save(OUT / f"{key}-{i + 1}.webp", "WEBP", lossless=True, quality=100, method=6)
            if i == 0:
                thumb = page.render(scale=640 / page.get_width()).to_pil().convert("RGB")
                thumb = thumb.crop((0, 0, 640, 480)).resize((320, 240), Image.LANCZOS)
                thumb.save(OUT / f"{key}-thumb.webp", "WEBP", quality=70, method=6)
        pdf.close()
    (OUT / "pages.json").write_text(json.dumps(pages, indent=1) + "\n", encoding="utf-8")
    total = sum(f.stat().st_size for f in OUT.glob("*.webp")) // 1024
    print(f"{len(CVS)} CVs, {sum(pages.values())} pages, {total} KB in {OUT.relative_to(ROOT)}")
    for f in sorted(OUT.glob("*.webp")):
        print(f"  {f.name}: {f.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
