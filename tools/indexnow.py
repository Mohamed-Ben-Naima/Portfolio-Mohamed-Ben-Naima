"""Tell IndexNow (Bing, Yandex and the other participating engines) which pages changed. Run it after a deploy.

    python tools/indexnow.py                  # list what would be sent
    python tools/indexnow.py --send           # send it
    python tools/indexnow.py --since <commit> # compare with another commit than the last one submitted

A page counts as changed when its title, description or <main> differs from the last submitted commit, so a new
CSS version or a header edit does not resubmit the whole site. Nothing is sent unless the live site already serves
the key file and the committed version of every page. Standard library only.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOST = "mohamed-ben-naima.netlify.app"
SITE = f"https://{HOST}"
ENDPOINT = "https://api.indexnow.org/indexnow"
LAST = ROOT / ".indexnow-last"


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, encoding="utf-8").stdout


def find_key() -> str:
    if key := os.environ.get("INDEXNOW_KEY", "").strip():
        return key
    keys = [p for p in ROOT.glob("*.txt") if re.fullmatch(r"[0-9a-f]{32}", p.stem)]
    if len(keys) != 1:
        sys.exit(f"Expected one <key>.txt at the root, found {len(keys)}. Or set INDEXNOW_KEY.")
    key = keys[0].read_text(encoding="utf-8").strip()
    if key != keys[0].stem:
        sys.exit("The key file's name and content differ.")
    return key


def fetch(url: str) -> tuple[int, str]:
    req = urllib.request.Request(url, headers={"User-Agent": "indexnow-check", "Cache-Control": "no-cache"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, r.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        return e.code, ""


def content(html: str) -> str:
    """The parts a reader or a search result shows, without asset versions and line-ending noise."""
    parts = re.findall(r"<title>.*?</title>|<meta name=\"description\"[^>]*>|<main\b.*?</main>", html, re.S)
    return re.sub(r"\s+", " ", re.sub(r"\?v=[0-9a-f]+", "", " ".join(parts)))


def pages(commit: str) -> dict[str, str]:
    """Sitemap URL -> file, at a commit."""
    urls = re.findall(r"<loc>(.*?)</loc>", git("show", f"{commit}:sitemap.xml"))
    return {u: u.removeprefix(SITE + "/") + "index.html" for u in urls}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--send", action="store_true")
    ap.add_argument("--since", default=LAST.read_text().strip() if LAST.exists() else None)
    args = ap.parse_args()
    if not args.since:
        sys.exit("No earlier submission recorded: pass --since <commit>.")

    head = git("rev-parse", "HEAD").strip()
    old, new = pages(args.since), pages(head)
    now = {u: content(git("show", f"{head}:{f}")) for u, f in new.items()}
    changed = [u for u in new if u not in old or content(git("show", f"{args.since}:{old[u]}")) != now[u]]
    removed = [u for u in old if u not in new]
    for label, urls in (("changed", changed), ("removed", removed)):
        for u in urls:
            print(f"{label:8} {u}")
    print(f"{len(changed)} changed, {len(removed)} removed since {args.since[:7]}")
    if not args.send or not (changed or removed):
        return

    key = find_key()
    location = f"{SITE}/{key}.txt"
    status, body = fetch(location)
    if status != 200 or body.strip() != key:
        sys.exit(f"The live key file is not right (HTTP {status}). Nothing sent.")
    with ThreadPoolExecutor(6) as pool:
        live = dict(zip(changed, pool.map(fetch, changed)))
    stale = [u for u, (code, html) in live.items() if code != 200 or content(html) != now[u]]
    if stale:
        sys.exit("The live site does not serve this commit yet. Nothing sent.\n" + "\n".join(stale))

    data = json.dumps({"host": HOST, "key": key, "keyLocation": location, "urlList": changed + removed}).encode()
    req = urllib.request.Request(ENDPOINT, data=data, headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            status = r.status
    except urllib.error.HTTPError as e:
        sys.exit(f"IndexNow refused the list: HTTP {e.code} {e.read().decode('utf-8', 'replace')[:300]}")
    LAST.write_text(head + "\n")
    print(f"HTTP {status}:", "received" if status == 200 else "received, key check pending")


if __name__ == "__main__":
    main()
