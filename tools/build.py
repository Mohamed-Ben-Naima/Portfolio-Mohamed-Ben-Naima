#!/usr/bin/env python3
"""Build the two language pages from one source.

    python tools/build.py

src/index.html holds every sentence once, in both languages:  {{English text||Texte français}}
The build writes:
    index.html      English (the default, served at /)
    fr/index.html   French  (served at /fr/)
and stamps ?v=<hash> on the CSS and JS so the year-long cache in _headers is safe.

Other placeholders:
    {{@lang}}  en | fr          {{@url}}   this page's canonical URL
    {{@alt}}   the other page   {{@locale}} en_US | fr_FR
"""
from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src" / "index.html"
SITE = "https://mohamed-ben-naima.netlify.app"

PAIR = re.compile(r"\{\{(?!@)(.*?)\|\|(.*?)\}\}", re.S)
VAR = re.compile(r"\{\{@(\w+)\}\}")
ASSET = re.compile(r'(/assets/(?:css|js)/[\w.-]+\.(?:css|js))(?:\?v=\w+)?')


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:10]


def stamp(html: str) -> str:
    def sub(m: re.Match) -> str:
        f = ROOT / m.group(1).lstrip("/")
        return f"{m.group(1)}?v={digest(f)}" if f.exists() else m.group(0)
    return ASSET.sub(sub, html)


def render(src: str, lang: str) -> str:
    i = 0 if lang == "en" else 1
    out = PAIR.sub(lambda m: m.group(1 + i), src)
    values = {
        "lang": lang,
        "url": f"{SITE}/" if lang == "en" else f"{SITE}/fr/",
        "alt": "/fr/" if lang == "en" else "/",
        "locale": "en_US" if lang == "en" else "fr_FR",
    }
    out = VAR.sub(lambda m: values[m.group(1)], out)
    left = re.findall(r"\{\{.{0,60}", out)
    if left:
        sys.exit(f"[{lang}] unbuilt markers left: {left[:3]}")
    return stamp(out)


def main() -> None:
    src = SRC.read_text(encoding="utf-8")
    pairs = PAIR.findall(src)
    for lang, dest in (("en", ROOT / "index.html"), ("fr", ROOT / "fr" / "index.html")):
        dest.parent.mkdir(exist_ok=True)
        dest.write_text(render(src, lang), encoding="utf-8", newline="\n")
        print(f"wrote {dest.relative_to(ROOT)}  ({dest.stat().st_size // 1024} KB)")
    nf = ROOT / "404.html"
    nf.write_text(stamp(re.sub(r"(/assets/(?:css|js)/[\w.-]+\.(?:css|js))\?v=\w+", r"\1", nf.read_text(encoding="utf-8"))), encoding="utf-8", newline="\n")
    print(f"{len(pairs)} translated strings")


if __name__ == "__main__":
    main()
