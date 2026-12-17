"""Share images (1200x630) for every project page, in English and French.

Run it after adding or renaming a project, then run build.py so the pages point at the new files:

    python tools/og.py
    python tools/build.py

It needs Google Chrome (or Edge) and Pillow. Each card is an HTML page rendered by headless Chrome
with the site's own fonts, colours and screenshots, then saved as a JPEG in assets/img/og/.
"""
from __future__ import annotations

import base64
import html
import importlib.util
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets/img/og"

spec = importlib.util.spec_from_file_location("build", ROOT / "tools/build.py")
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)

BROWSERS = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "/usr/bin/google-chrome", "/usr/bin/chromium", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
]
ACCENT = {"sec": "#ff7a6e", "cloud": "#62b6ff", "dev": "#46d88c"}
STATUS = {  # (label en, label fr, colour)
    "live": ("Live", "En ligne", "#46d88c"), "prod": ("Live", "En ligne", "#46d88c"),
    "deploy": ("Being deployed", "En déploiement", "#f2bb4b"), "build": ("In progress", "En cours", "#f2bb4b"),
}


def url(p: Path) -> str:
    return p.resolve().as_uri()


def font(name: str) -> str:
    """Fonts go inline so they are ready before Chrome takes the screenshot."""
    return "data:font/woff2;base64," + base64.b64encode((ROOT / "assets/fonts" / name).read_bytes()).decode()


def esc(s: str) -> str:
    return html.escape(build.plain(s))


def card(p: dict, lang: str) -> str:
    fr = lang == "fr"
    title = esc(p["title"])
    size = 92 if len(title) <= 10 else 76 if len(title) <= 16 else 62
    accent = ACCENT.get(p.get("accent", "dev"), "#46d88c")
    stack = [s.strip() for s in build.plain(p.get("stack", "")).split(",") if s.strip()][:4]
    chips = "".join(f"<span class='chip'>{html.escape(s)}</span>" for s in stack)
    st = STATUS.get(p.get("status", ""))
    status = f"<span class='status' style='--c:{st[2]}'><i></i>{st[1] if fr else st[0]}</span>" if st else ""
    cover = p.get("cover", "gen")
    if cover != "gen":
        files = sorted((ROOT / "assets/img/projects").glob(cover + "-*.webp"),
                       key=lambda f: int(f.stem.rsplit("-", 1)[1]))
        img = files[-1] if files else None
        shot = (f"<div class='win'><div class='bar'><i></i><i></i><i></i><span>~/projects/{p['slug']}</span></div>"
                f"<img src='{url(img)}'></div>") if img else ""
    else:
        icons = ""
        for name in stack:
            f, ink = build.ICONS.get(name, ("", 0))
            path = ROOT / f"assets/icons/{f}.svg"
            if f and path.exists():
                icons += f"<span class='ic{' ink' if ink else ''}'><img src='{url(path)}'></span>"
        shot = (f"<div class='win gen'><div class='bar'><i></i><i></i><i></i><span>~/projects/{p['slug']}</span></div>"
                f"<div class='gen-body'><p class='prompt'>$ cd ~/projects/<b>{p['slug']}</b><i class='caret'></i></p>"
                f"<div class='icons'>{icons}</div><p class='gen-title'>{title}</p></div></div>")
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
@font-face {{ font-family: Geist; src: url('{font("geist.woff2")}') format('woff2'); font-weight: 100 900; font-display: block; }}
@font-face {{ font-family: GeistMono; src: url('{font("geist-mono.woff2")}') format('woff2'); font-weight: 100 900; font-display: block; }}
@font-face {{ font-family: 'OgSerif'; src: url('{font("instrument-serif-italic.woff2")}') format('woff2'); font-style: italic; font-display: block; }}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
html, body {{ width: 1200px; height: 630px; overflow: hidden; }}
body {{ background: #06080b; color: #edf1f5; font-family: Geist, sans-serif; position: relative; }}
.grid {{ position: absolute; inset: 0; background-image: linear-gradient(rgba(255,255,255,.035) 1px, transparent 1px),
  linear-gradient(90deg, rgba(255,255,255,.035) 1px, transparent 1px); background-size: 40px 40px;
  -webkit-mask-image: radial-gradient(120% 90% at 20% 30%, #000 30%, transparent 80%); }}
.glow {{ position: absolute; width: 760px; height: 760px; left: -300px; top: -380px; border-radius: 50%;
  background: radial-gradient(closest-side, {accent}26, transparent); }}
.left {{ position: absolute; left: 72px; top: 64px; width: 560px; bottom: 60px; display: flex; flex-direction: column; }}
.brand {{ display: flex; align-items: center; gap: 16px; }}
.mark {{ width: 52px; height: 52px; border-radius: 12px; border: 1px solid #2a333e; background: #0f1319; display: grid;
  place-items: center; font-family: GeistMono; font-weight: 600; font-size: 19px; color: #46d88c; }}
.who b {{ display: block; font-size: 22px; font-weight: 600; }}
.who span {{ font-family: GeistMono; font-size: 14px; color: #8f9ba8; }}
.meta {{ margin-top: 44px; display: flex; gap: 12px; align-items: center; }}
.kind {{ font-family: GeistMono; font-size: 15px; letter-spacing: .04em; text-transform: uppercase; color: {accent};
  border: 1px solid {accent}55; background: {accent}14; padding: 6px 12px; border-radius: 999px; }}
.status {{ font-size: 15px; color: #c3ccd5; display: inline-flex; align-items: center; gap: 8px; }}
.status i {{ width: 9px; height: 9px; border-radius: 50%; background: var(--c); box-shadow: 0 0 12px var(--c); }}
h1 {{ margin-top: 18px; font-size: {size}px; line-height: 1; font-weight: 640; letter-spacing: -.035em; }}
.tag {{ margin-top: 18px; font-family: 'OgSerif'; font-style: italic; font-size: 33px; line-height: 1.15; color: #c3ccd5;
  display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }}
.foot {{ margin-top: auto; display: flex; flex-wrap: wrap; gap: 10px; }}
.chip {{ font-family: GeistMono; font-size: 15px; color: #c3ccd5; border: 1px solid #2a333e; background: #0f1319;
  padding: 7px 13px; border-radius: 10px; }}
.team {{ font-size: 16px; color: #46d88c; border: 1px solid #46d88c55; background: #46d88c14; padding: 8px 14px;
  border-radius: 999px; margin-bottom: 14px; align-self: flex-start; }}
.win {{ position: absolute; right: 64px; top: 84px; width: 470px; height: 462px; border-radius: 18px; overflow: hidden;
  border: 1px solid #2a333e; background: #0f1319; box-shadow: 0 30px 80px rgba(0,0,0,.55), 0 0 0 6px #ffffff06; }}
.bar {{ height: 36px; display: flex; align-items: center; gap: 7px; padding: 0 14px; border-bottom: 1px solid #1e252e;
  background: #0a0d12; }}
.bar i {{ width: 10px; height: 10px; border-radius: 50%; background: #2a333e; }}
.bar span {{ margin-left: 10px; font-family: GeistMono; font-size: 13px; color: #66717e; }}
.win img {{ display: block; width: 100%; height: calc(100% - 36px); object-fit: cover; object-position: top left; }}
.gen-body {{ height: calc(100% - 36px); padding: 34px; display: flex; flex-direction: column;
  background: radial-gradient(90% 70% at 80% 10%, {accent}1f, transparent 70%); }}
.prompt {{ font-family: GeistMono; font-size: 18px; color: #8f9ba8; }}
.prompt b {{ color: {accent}; font-weight: 500; }}
.caret {{ display: inline-block; width: 10px; height: 20px; background: {accent}; margin-left: 4px; vertical-align: -3px; }}
.icons {{ margin-top: 40px; display: flex; gap: 14px; flex-wrap: wrap; }}
.ic {{ width: 76px; height: 76px; border-radius: 16px; border: 1px solid #2a333e; background: #141920; display: grid; place-items: center; }}
.ic img {{ width: 40px; height: 40px; }}
.ic.ink img {{ filter: invert(1) brightness(1.6); }}
.gen-title {{ margin-top: auto; font-size: 54px; font-weight: 640; letter-spacing: -.03em; color: #edf1f5; opacity: .9; }}
</style></head><body><div class="grid"></div><div class="glow"></div>
<div class="left">
  <div class="brand"><div class="mark">MB</div><div class="who"><b>Mohamed Ben Naima</b><span>mohamed-ben-naima.netlify.app</span></div></div>
  <div class="meta"><span class="kind">{esc(p.get('kind', ''))}</span>{status}</div>
  <h1>{title}</h1>
  <p class="tag">{esc(p.get('tagline', ''))}</p>
  <div class="foot"><span class="team">{esc(p.get('teamline', ''))}</span><div class="foot">{chips}</div></div>
</div>
{shot}
</body></html>"""


def main() -> None:
    chrome = next((b for b in BROWSERS if Path(b).exists()), None)
    if not chrome:
        sys.exit("Chrome or Edge not found")
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for lang in ("en", "fr"):
            for p in build.load_projects(lang):
                page, png = Path(tmp) / f"{p['slug']}-{lang}.html", Path(tmp) / f"{p['slug']}-{lang}.png"
                page.write_text(card(p, lang), encoding="utf-8")
                subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                                f"--user-data-dir={Path(tmp) / 'profile'}", "--window-size=1200,630",
                                "--virtual-time-budget=4000", f"--screenshot={png}", url(page)],
                               check=True, capture_output=True)
                dest = OUT / f"{p['slug']}-{lang}.jpg"
                Image.open(png).convert("RGB").crop((0, 0, 1200, 630)).save(dest, "JPEG", quality=84, optimize=True, progressive=True)
                print(f"{dest.relative_to(ROOT)}  {os.path.getsize(dest) // 1024} KB")


if __name__ == "__main__":
    main()
