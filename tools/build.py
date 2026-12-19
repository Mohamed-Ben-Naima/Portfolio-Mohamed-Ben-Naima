#!/usr/bin/env python3
"""Build the bilingual static site.

Sources (every sentence written once, in both languages, as {{English||Français}}):
  src/layout.html          the page shell: head, header, background, footer, dialogs
  src/pages/*.html         home, projects, thanks, 404
  src/projects/*.html      one file per project: a meta block, then the page body
  src/writeups/*.html      one file per writeup: a meta block, then the article body

Each source file starts with a meta block:
  <!--meta
  key: value
  -->
Values may hold {{en||fr}} pairs. Repeated keys (link, fact, glance) become lists.

Macros expanded after the language is chosen:
  <x-img src="slug/key" alt="…" sizes="…" [eager]>      responsive <img> from assets/img/projects
  <x-shot src="slug/key" alt="…" label="…" [eager]>     the same image in a browser frame, zoomable
  <x-stack names="Spring Boot, Keycloak">               tool chips with real icons

Output: index.html, projects/…, thanks/, 404.html, the same under fr/, and sitemap.xml.
Run:  python tools/build.py
"""
from __future__ import annotations

import hashlib
import html
import json
import re
import sys
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
SITE = "https://mohamed-ben-naima.netlify.app"
TODAY = "2026-12-18"
MONTHS_EN = "January February March April May June July August September October November December".split()
MONTHS_FR = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()

PAIR = re.compile(r"\{\{(?!@)(.*?)\|\|(.*?)\}\}", re.S)
VAR = re.compile(r"\{\{@([\w-]+)\}\}")
ASSET = re.compile(r'(/assets/(?:(?:css|js)/[\w.-]+\.(?:css|js)|img/[\w./-]+\.(?:webp|jpg|png)))(?:\?v=\w+)?')
META = re.compile(r"\A\s*<!--meta\n(.*?)\n-->\s*\n", re.S)
MANIFEST = json.loads((ROOT / "assets/img/projects/manifest.json").read_text(encoding="utf-8"))

GROUPS = [
    ("pro", "{{Professional||Professionnel}}", "{{Freelance work, still in development.||Du travail en freelance, encore en développement.}}"),
    ("intern", "{{Internships||Stages}}", "{{Four internships since 2024, at Alfa Computers and Polymaille.||Quatre stages depuis 2024, chez Alfa Computers et Polymaille.}}"),
    ("academic", "{{Academic||Académique}}", "{{Team projects at ESPRIM, defended in front of a jury and built like real systems.||Projets d'équipe à l'ESPRIM, soutenus devant un jury et construits comme de vrais systèmes.}}"),
    ("personal", "{{Personal||Personnel}}", "{{Side projects and small builds, outside school and work.||Projets personnels et petites réalisations, hors école et travail.}}"),
]

# tool name -> (icon file, needs the light filter)
ICONS = {
    "Spring Boot": ("springboot", 0), "Spring Modulith": ("springboot", 0), "Java": ("openjdk", 1), "Keycloak": ("keycloak", 1),
    "PostgreSQL": ("postgres", 0), "MySQL": ("mysql", 0), "MongoDB": ("mongodb", 0), "Redis": ("redis", 0), "SQLite": ("sqlite", 0),
    "MinIO": ("minio", 0), "React": ("react", 0), "React Native": ("react", 0), "Angular": ("angular", 0), "Node.js": ("nodejs", 0),
    "Express": ("express", 1), "FastAPI": ("fastapi", 0), "Python": ("python", 0), ".NET 9": ("dotnet", 0), "C#": ("dotnet", 0),
    "WPF": ("dotnet", 0), "Docker": ("docker", 0), "Kubernetes": ("kubernetes", 0), "Helm": ("helm", 0), "Jenkins": ("jenkins", 0),
    "GitHub Actions": ("github-actions", 0), "GitLab CI": ("gitlab", 0), "SonarQube": ("sonarqube", 0), "Trivy": ("trivy", 0),
    "CodeQL": ("codeql", 0), "OWASP ZAP": ("owasp", 1), "Dependency-Check": ("owasp", 1), "Nexus": ("sonatype", 1),
    "Prometheus": ("prometheus", 0), "Grafana": ("grafana", 0), "Terraform": ("terraform", 0), "AWS": ("aws", 1),
    "OpenStack": ("openstack", 0), "pfSense": ("pfsense", 1), "Cisco": ("cisco", 0), "Cisco NX-OS": ("cisco", 0), "Cisco IOS": ("cisco", 0),
    "Linux": ("linux-tux", 0), "Ubuntu": ("ubuntu", 0), "NGINX": ("nginx", 0), "Wireshark": ("wireshark", 0), "TypeScript": ("typescript", 0),
    "Fastify": ("fastify", 1), "Expo": ("expo", 1), "Symfony": ("symfony", 1), "HTML": ("html5", 0), "HTML & CSS": ("html5", 0),
    "Netlify": ("netlify", 0), "Tailwind CSS": ("tailwindcss", 0), "Jest": ("jest", 0), "Kali": ("kalilinux", 0),
    "Burp Suite": ("burpsuite", 0), "Git": ("git-icon", 0), "Docker Hub": ("docker", 0), "JavaFX": ("openjdk", 1),
}

STATUS = {"live": "is-live", "prod": "is-live", "deploy": "is-deploy", "progress": "is-deploy", "done": "is-done", "build": "is-build", "private": "is-done"}
LINK_ICON = {"live": "i-out", "repo": "i-git", "demo": "i-play", "doc": "i-file"}


# ---------------------------------------------------------------- helpers
def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:10]


def stamp(text: str) -> str:
    def sub(m: re.Match) -> str:
        f = ROOT / m.group(1).lstrip("/")
        return f"{m.group(1)}?v={digest(f)}" if f.exists() else m.group(0)
    return ASSET.sub(sub, text)


def pick(text: str, lang: str) -> str:
    i = 1 if lang == "en" else 2
    return PAIR.sub(lambda m: m.group(i), text)


def pre(text: str, lang: str, nproj: int = 0) -> str:
    """Fill the plain variables before the language pairs are split, so a pair may hold a link."""
    root = "" if lang == "en" else "/fr"
    y, m, _ = TODAY.split("-")
    months = (MONTHS_FR if lang == "fr" else MONTHS_EN)
    updated = f"{months[int(m) - 1]} {y}"
    return (text.replace("{{@root}}", root).replace("{{@lang}}", lang).replace("{{@nproj}}", str(nproj))
            .replace("{{@updated}}", updated))


def plain(s: str) -> str:
    return html.unescape(re.sub("<[^>]+>", "", s))


def parse(text: str) -> tuple[dict, str]:
    m = META.match(text)
    if not m:
        return {}, text
    meta: dict = {}
    for line in m.group(1).splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        k, _, v = line.partition(":")
        k, v = k.strip(), v.strip()
        if k in ("link", "fact", "glance", "source"):
            meta.setdefault(k, []).append(v)
        else:
            meta[k] = v
    return meta, text[m.end():]


def attr(s: str) -> str:
    return html.escape(plain(s), quote=True)


def icon_img(name: str, size: int = 18) -> str:
    f, ink = ICONS.get(name, ("", 0))
    if not f or not (ROOT / f"assets/icons/{f}.svg").exists():
        return ""
    cls = ' class="ic-ink"' if ink else ""
    return f'<img src="/assets/icons/{f}.svg" alt="" width="{size}" height="{size}"{cls} loading="lazy" decoding="async">'


def stack_html(names: str, cls: str = "stack") -> str:
    out = []
    for n in (x.strip() for x in names.split(",")):
        if not n:
            continue
        ic = icon_img(n)
        out.append(f'<li class="tool-i{"" if ic else " txt"}">{ic}{html.escape(html.unescape(n))}</li>')
    return f'<ul class="{cls}">' + "".join(out) + "</ul>"


def img_html(src: str, alt: str, sizes: str = "(max-width: 900px) 100vw, 900px", eager: bool = False, cls: str = "") -> str:
    m = MANIFEST.get(src)
    if not m:
        sys.exit(f"unknown image {src}")
    ws = m["w"]
    rw, rh = m["ratio"]
    w0 = ws[0]
    h0 = round(rh * w0 / rw)
    srcset = ", ".join(f"/assets/img/projects/{src}-{w}.webp {w}w" for w in ws)
    load = 'fetchpriority="high" decoding="async"' if eager else 'loading="lazy" decoding="async"'
    c = f' class="{cls}"' if cls else ""
    return (f'<img{c} src="/assets/img/projects/{src}-{w0}.webp" srcset="{srcset}" sizes="{sizes}" '
            f'width="{w0}" height="{h0}" {load} alt="{attr(alt)}">')


def shot_html(src: str, alt: str, label: str, sizes: str, eager: bool = False, zoom: bool = True) -> str:
    big = MANIFEST[src]["w"][-1]
    inner = img_html(src, alt, sizes, eager)
    if zoom:
        inner = (f'<a class="zoom" href="/assets/img/projects/{src}-{big}.webp" data-zoom>{inner}'
                 f'<span class="zoom-hint" aria-hidden="true"><svg><use href="#i-expand"/></svg></span></a>')
    return (f'<figure class="shot"><div class="shot-bar" aria-hidden="true"><span class="lights"><i></i><i></i><i></i></span>'
            f'<span>{html.escape(html.unescape(label))}</span></div>{inner}</figure>')


ATTR = re.compile(r'([\w-]+)(?:="([^"]*)")?')


def macros(text: str) -> str:
    def args(s: str) -> dict:
        return {k: v for k, v in ATTR.findall(s)}

    def flag(s: str, name: str) -> bool:
        return re.search(rf'(?<![\w-]){name}(?![\w="-])', re.sub(r'"[^"]*"', '""', s)) is not None

    def x_img(m):
        a = args(m.group(1))
        return img_html(a["src"], a.get("alt", ""), a.get("sizes") or "(max-width: 900px) 100vw, 900px", flag(m.group(1), "eager"), a.get("class", ""))

    def x_shot(m):
        a = args(m.group(1))
        return shot_html(a["src"], a.get("alt", ""), a.get("label", ""), a.get("sizes") or "(max-width: 900px) 100vw, 860px",
                         flag(m.group(1), "eager"), not flag(m.group(1), "nozoom"))

    def x_stack(m):
        a = args(m.group(1))
        return stack_html(a["names"], a.get("class") or "stack")

    text = re.sub(r"<x-img\s+(.*?)>", x_img, text, flags=re.S)
    text = re.sub(r"<x-shot\s+(.*?)>", x_shot, text, flags=re.S)
    text = re.sub(r"<x-stack\s+(.*?)>", x_stack, text, flags=re.S)
    return text


def links(meta: dict) -> list[tuple[str, str, str]]:
    out = []
    for raw in meta.get("link", []):
        kind, url, label = [x.strip() for x in raw.split("|", 2)]
        out.append((kind, url, label))
    return out


def status_html(meta: dict) -> str:
    s = meta.get("status", "done")
    return f'<span class="status {STATUS.get(s, "is-done")}"><span class="dot" aria-hidden="true"></span>{meta.get("status_label", "")}</span>'


def gen_cover(meta: dict, extra_cls: str = "") -> str:
    tools = [n.strip() for n in meta.get("stack", "").split(",") if n.strip()][:4]
    icons = "".join(f"<span>{icon_img(t, 26) or html.escape(t[:2])}</span>" for t in tools)
    return (f'<div class="media media--gen{extra_cls}" aria-hidden="true"><span class="gen-path">~/projects/<b>{meta["slug"]}</b></span>'
            f'<span class="gen-icons">{icons}</span><span class="gen-title">{meta["title"]}</span></div>')


def cover_html(meta: dict, sizes: str) -> str:
    cov = meta.get("cover", "gen")
    if cov == "gen":
        return gen_cover(meta)
    return f'<div class="media">{img_html(cov, meta.get("cover_alt", ""), sizes)}</div>'


def ext_links(meta: dict) -> str:
    out = []
    for kind, url, label in links(meta):
        ico = LINK_ICON.get(kind, "i-out")
        out.append(f'<a class="ext" href="{url}" target="_blank" rel="noopener" aria-label="{attr(label)}" title="{attr(label)}">'
                   f'<svg aria-hidden="true"><use href="#{ico}"/></svg></a>')
    return f'<div class="ext-links">{"".join(out)}</div>' if out else ""


def card_html(meta: dict, root: str) -> str:
    url = f"{root}/projects/{meta['slug']}/"
    tags = " ".join(t.strip() for t in meta.get("tags", "").split(","))
    chips = "".join(f'<li class="chip">{html.escape(html.unescape(t.strip()))}</li>' for t in meta.get("stack", "").split(",")[:4] if t.strip())
    cover = cover_html(meta, "(max-width: 640px) 92vw, (max-width: 1080px) 46vw, 380px").replace('<div class="media', f'<div data-vt="{meta["slug"]}" class="media', 1)
    return f"""<article class="pcard" data-tags="{tags}">
  {cover}
  <div class="pcard-body">
    <div class="pcard-top"><span class="card-line">{meta.get('period', '')}</span>{status_html(meta)}</div>
    <h3><a class="stretched" href="{url}">{meta['title']}</a></h3>
    <p>{meta.get('summary', '')}</p>
    <ul class="chips">{chips}</ul>
    <div class="pcard-foot"><span class="card-line">{meta.get('teamline', '')}</span>{ext_links(meta)}</div>
  </div>
</article>"""


def feat_html(meta: dict, root: str, n: int) -> str:
    url = f"{root}/projects/{meta['slug']}/"
    facts = "".join(f"<li>{f}</li>" for f in meta.get("fact", []))
    sizes = "(max-width: 860px) 92vw, 700px" if n in (1, 4, 5) else "(max-width: 860px) 92vw, 500px"
    cov = meta.get("feature_cover") or meta.get("cover")
    media = (f'<div class="feat-media" data-vt="{meta["slug"]}"><div class="shot-bar" aria-hidden="true"><span class="lights"><i></i><i></i><i></i></span>'
             f'<span>{meta.get("cover_label", "")}</span></div>{img_html(cov, meta.get("cover_alt", ""), sizes)}</div>')
    tools = [t.strip() for t in meta.get("stack", "").split(",") if t.strip()][:7]
    ticons = "".join(f'<li title="{attr(t)}">{icon_img(t, 20) or "<b>" + html.escape(t) + "</b>"}<span class="sr-only">{html.escape(t)}</span></li>' for t in tools)
    return f"""<article class="feat feat--{n}">
  {media}
  <div class="feat-body">
    <div class="feat-meta"><span class="tag tag--{meta.get('accent', 'dev')}">{meta.get('kind', '')}</span><span class="feat-team">{meta.get('teamline', '')}</span>{status_html(meta)}</div>
    <h3><a class="stretched" href="{url}">{meta['title']}</a></h3>
    <p class="feat-line">{meta.get('tagline', '')}</p>
    <ul class="feat-facts">{facts}</ul>
    <div class="feat-foot"><ul class="ticons" aria-label="Stack">{ticons}</ul><span class="card-cta">{{{{Read the project||Voir le projet}}}}<svg aria-hidden="true"><use href="#i-arrow"/></svg></span></div>
  </div>
</article>"""


# ---------------------------------------------------------------- SEO
NAME = "Mohamed Ben Naima"
NAME_AR = "محمد بن نائمة"
PERSON_ID, SITE_ID = SITE + "/#person", SITE + "/#website"
TITLE_MAX, DESC_MAX = 70, 160


# Certificates checked against the originals: one list for the certificates page, the home page and the structured data.
CERTS = json.loads((SRC / "certs.json").read_text(encoding="utf-8"))
CERT_IMG = json.loads((ROOT / "assets/img/certs/manifest.json").read_text(encoding="utf-8"))
NVERIF = sum(1 for c in CERTS if c.get("url"))


def certs_html(group: str, lang: str) -> str:
    """Cards of one group: the document (opens large), what it is, and whether the issuer confirms it online."""
    T = lambda x: pick(x, lang)  # noqa: E731
    out = []
    for c in (c for c in CERTS if c["group"] == group):
        k, (w0, w1), (rw, rh) = c["key"], CERT_IMG[c["key"]]["w"], CERT_IMG[c["key"]]["ratio"]
        src, title, issuer = f"/assets/img/certs/{k}", T(c["title"]), html.escape(c["issuer"])
        kind = f", {plain(T(c['place']))}" if c.get("place") else ""
        alt = attr(T("{{Certificate||Certificat}}") + f": {plain(title)}{kind}, {c['issuer']}, {plain(T(c['when']))}")
        sizes = "(max-width: 700px) 92vw, 560px" if group in ("security", "ai") else "(max-width: 700px) 92vw, 380px"
        place = f'<span class="ev-place">{T(c["place"])}</span>' if c.get("place") else ""
        if c.get("url"):
            check = (f'<a class="cert-check" href="{html.escape(c["url"])}" target="_blank" rel="noopener"><svg aria-hidden="true"><use href="#i-check"/></svg>'
                     + T("{{Verify on the issuer's site||Vérifier chez l'émetteur}}") + f'<span class="sr-only">: {plain(title)}</span></a>')
        else:
            check = ""
        num = f'<span class="cert-id">ID {html.escape(c["id"])}</span>' if c.get("id") else ""
        foot = f'<div class="cert-foot">{num}{check}</div>' if num or check else ""
        out.append(
            f'<li class="cert-card{" is-verified" if c.get("url") else ""}" id="{k}">'
            f'<a class="cert-doc" href="{src}-{w1}.webp" data-zoom><img src="{src}-{w0}.webp" srcset="{src}-{w0}.webp {w0}w, {src}-{w1}.webp {w1}w" '
            f'sizes="{sizes}" width="{w0}" height="{round(rh * w0 / rw)}" loading="lazy" decoding="async" alt="{alt}">'
            f'<span class="zoom-hint" aria-hidden="true"><svg><use href="#i-expand"/></svg></span></a>'
            f'<div class="cert-body"><p class="cert-meta">{issuer} · <time datetime="{c["date"]}">{T(c["when"])}</time></p>'
            f'<h3>{title}{place}</h3><p>{T(c["about"])}</p>{foot}</div></li>')
    return "\n".join(out)


def person(lang: str) -> dict:
    fr = lang == "fr"
    return {
        "@type": "Person", "@id": PERSON_ID, "name": NAME, "alternateName": NAME_AR, "givenName": "Mohamed", "familyName": "Ben Naima",
        "jobTitle": "Élève ingénieur Cybersécurité & Cloud" if fr else "Cybersecurity & Cloud Engineering Student",
        "url": SITE + "/", "image": SITE + "/assets/img/profile.webp", "email": "mailto:medbennaima2021@gmail.com",
        "address": {"@type": "PostalAddress", "addressLocality": "Mahdia", "addressCountry": "TN"},
        "affiliation": {"@type": "CollegeOrUniversity", "name": "ESPRIM Monastir (ESPRIT group)"},
        "alumniOf": [{"@type": "CollegeOrUniversity", "name": "Institut Supérieur d'Informatique de Mahdia (ISIMa)"},
                     {"@type": "HighSchool", "name": "Lycée Tahar Sfar, Mahdia"}],
        "description": ("Élève ingénieur tunisien en cybersécurité et cloud computing à l'ESPRIM (diplôme en juin 2027), "
                        "co-développeur freelance d'Alfa ERP. Identité et accès, DevSecOps, sécurité réseau." if fr else
                        "Tunisian engineering student in cybersecurity and cloud computing at ESPRIM (graduating June 2027) "
                        "and freelance co-developer of Alfa ERP. Identity and access, DevSecOps, network security."),
        "nationality": {"@type": "Country", "name": "Tunisie" if fr else "Tunisia"},
        "homeLocation": {"@type": "Place", "name": "Mahdia, Tunisie" if fr else "Mahdia, Tunisia"},
        "hasOccupation": {"@type": "Occupation", "name": "Développeur logiciel freelance" if fr else "Freelance software developer",
                          "occupationLocation": {"@type": "Country", "name": "Tunisie" if fr else "Tunisia"}},
        "hasCredential": [
            {"@type": "EducationalOccupationalCredential", "credentialCategory": "degree",
             "name": "Licence en génie logiciel" if fr else "Bachelor's degree in software engineering",
             "recognizedBy": {"@type": "CollegeOrUniversity", "name": "Institut Supérieur d'Informatique de Mahdia (ISIMa)"}},
            {"@type": "EducationalOccupationalCredential", "credentialCategory": "high school diploma",
             "name": "Baccalauréat mathématiques" if fr else "Baccalaureate in mathematics",
             "recognizedBy": {"@type": "HighSchool", "name": "Lycée Tahar Sfar, Mahdia"}},
            *[{"@type": "EducationalOccupationalCredential", "credentialCategory": "certificate", "name": c["title"], "identifier": c["id"],
               "recognizedBy": {"@type": "Organization", "name": c["issuer"]}, "dateCreated": c["date"],
               "url": c.get("url") or f"{SITE}{'/fr' if fr else ''}/certificates/#{c['key']}"}
              for c in CERTS if c.get("credential")]],
        "seeks": {"@type": "Demand", "name": ("Stage de fin d'études (PFE) de 4 à 6 mois dès janvier 2027" if fr else
                                              "4 to 6 month end-of-study internship (PFE) from January 2027")},
        "knowsAbout": ["Cybersecurity", "Cloud security", "Cloud computing", "DevSecOps", "Application security",
                       "Identity and access management", "Keycloak", "OAuth 2.0", "Multi-factor authentication",
                       "Docker", "Kubernetes", "Jenkins", "GitHub Actions", "Trivy", "SonarQube", "Prometheus", "Grafana",
                       "Network security", "Network segmentation", "pfSense", "Wazuh", "SIEM", "GNS3",
                       "Spring Boot", ".NET", "Model Context Protocol"],
        "knowsLanguage": ["ar", "fr", "en", "de"],
        "sameAs": ["https://github.com/Mohamed-Ben-Naima", "https://www.linkedin.com/in/mohamed-ben-naima",
                   "https://tryhackme.com/p/medbennaima2021"],
    }


_DATES: dict[str, str] = {}


def src_date(*paths: Path) -> str:
    """Last commit date of the given sources; today if any of them has uncommitted changes."""
    import subprocess
    best = ""
    for f in paths:
        key = str(f)
        if key not in _DATES:
            rel = f.relative_to(ROOT).as_posix()
            dirty = subprocess.run(["git", "status", "--porcelain", "--", rel], cwd=ROOT, capture_output=True, text=True).stdout.strip()
            day = TODAY if dirty else subprocess.run(["git", "log", "-1", "--format=%cs", "--", rel], cwd=ROOT,
                                                     capture_output=True, text=True).stdout.strip() or TODAY
            _DATES[key] = day
        best = max(best, _DATES[key])
    return best or TODAY


def website() -> dict:
    return {"@type": "WebSite", "@id": SITE_ID, "url": SITE + "/", "name": NAME,
            "alternateName": f"{NAME} portfolio", "inLanguage": ["en", "fr"], "publisher": {"@id": PERSON_ID}}


def crumbs(items: list[tuple[str, str]], url: str) -> dict:
    return {"@type": "BreadcrumbList", "@id": url + "#breadcrumb", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(items)]}


def jsonld(kind: str, lang: str, url: str, meta: dict, projects: list[dict], root: str) -> str:
    T = lambda s: pick(s, lang)  # noqa: E731
    home = SITE + root + "/"
    page = {"@id": url + "#page", "url": url, "name": plain(meta.get("title_tag", meta.get("title", ""))),
            "description": plain(meta.get("description", "")), "inLanguage": lang,
            "isPartOf": {"@id": SITE_ID}, "dateModified": meta.get("modified", TODAY)}
    graph: list[dict] = [website(), person(lang)]
    if kind == "home":
        graph.append({"@type": "ProfilePage", **page, "mainEntity": {"@id": PERSON_ID}, "about": {"@id": PERSON_ID}})
    elif kind == "about":
        graph.append({"@type": "AboutPage", **page, "mainEntity": {"@id": PERSON_ID}, "about": {"@id": PERSON_ID},
                      "breadcrumb": {"@id": url + "#breadcrumb"}})
        graph.append(crumbs([(NAME, home), (T("{{About||À propos}}"), url)], url))
    elif kind == "certificates":
        graph.append({"@type": "CollectionPage", **page, "about": {"@id": PERSON_ID}, "breadcrumb": {"@id": url + "#breadcrumb"}})
        graph.append(crumbs([(NAME, home), (T("{{Certificates||Certificats}}"), url)], url))
    elif kind == "projects":
        graph.append({"@type": "CollectionPage", **page, "about": {"@id": PERSON_ID}, "breadcrumb": {"@id": url + "#breadcrumb"},
                      "mainEntity": {"@type": "ItemList", "numberOfItems": len(projects), "itemListElement": [
                          {"@type": "ListItem", "position": i + 1, "url": f"{SITE}{root}/projects/{p['slug']}/", "name": plain(p["title"])}
                          for i, p in enumerate(projects)]}})
        graph.append(crumbs([(NAME, home), (T("{{Projects||Projets}}"), url)], url))
    elif kind == "project":
        p = meta["project"]
        solo = plain(p.get("role", "")).lower() in ("solo", "seul")
        work = {"@type": "CreativeWork", "@id": url + "#project", "name": plain(p["title"]), "headline": plain(p.get("tagline", "")),
                "description": plain(p.get("summary", "")), "url": url, "image": meta["og-image"], "inLanguage": lang,
                "keywords": ", ".join(plain(x).strip() for x in p.get("stack", "").split(",") if x.strip()),
                "genre": plain(p.get("kind", "")), ("creator" if solo else "contributor"): {"@id": PERSON_ID}}
        same = [u for k, u, _ in links(p) if k in ("live", "repo")]
        if same:
            work["sameAs"] = same
        graph.append({"@type": "WebPage", **page, "breadcrumb": {"@id": url + "#breadcrumb"},
                      "primaryImageOfPage": {"@type": "ImageObject", "url": meta["og-image"], "width": 1200, "height": 630},
                      "mainEntity": {"@id": url + "#project"}, "author": {"@id": PERSON_ID}})
        graph.append(work)
        graph.append(crumbs([(NAME, home), (T("{{Projects||Projets}}"), f"{SITE}{root}/projects/"), (plain(p["title"]), url)], url))
    elif kind == "writeups":
        graph.append({"@type": "CollectionPage", **page, "about": {"@id": PERSON_ID}, "breadcrumb": {"@id": url + "#breadcrumb"},
                      "mainEntity": {"@type": "ItemList", "numberOfItems": len(meta.get("writeups", [])), "itemListElement": [
                          {"@type": "ListItem", "position": i + 1, "url": f"{SITE}{root}/writeups/{w['slug']}/", "name": plain(w["title"])}
                          for i, w in enumerate(meta.get("writeups", []))]}})
        graph.append(crumbs([(NAME, home), (T("{{Writeups||Articles}}"), url)], url))
    elif kind == "writeup":
        w = meta["writeup"]
        graph.append({"@type": "TechArticle", **page, "@id": url + "#article", "headline": plain(w["title"]),
                      "datePublished": w["date"], "dateModified": w["date"], "author": {"@id": PERSON_ID},
                      "publisher": {"@id": PERSON_ID}, "image": meta["og-image"], "wordCount": w["words"],
                      "keywords": plain(w.get("keywords", "")), "breadcrumb": {"@id": url + "#breadcrumb"},
                      "mainEntityOfPage": url,
                      "about": {"@id": f"{SITE}{root}/projects/{w['project']}/#project"}})
        graph.append(crumbs([(NAME, home), (T("{{Writeups||Articles}}"), f"{SITE}{root}/writeups/"), (plain(w["title"]), url)], url))
    else:
        graph = [website()]
    data = {"@context": "https://schema.org", "@graph": graph}
    return json.dumps(data, ensure_ascii=False, indent=1).replace("</", "<\\/")


def seo_title(p: dict) -> str:
    t, d = plain(p["title"]), plain(p.get("seo", ""))
    full = f"{t} · {d} · {NAME}" if d else f"{t} · {NAME}"
    return full if len(full) <= TITLE_MAX else f"{t} · {d}"


def og_image(slug: str, lang: str) -> str:
    rel = f"assets/img/og/{slug}-{lang}.jpg"
    return f"{SITE}/{rel}" if (ROOT / rel).exists() else f"{SITE}/assets/img/og.jpg"


def llms_txt(projects: list[dict], writeups: list[dict]) -> str:
    """A plain summary for AI assistants and search tools (llmstxt.org)."""
    feat = sorted((p for p in projects if p.get("featured")), key=lambda p: int(p["featured"]))
    rest = [p for p in projects if not p.get("featured")]
    line = lambda p: f"- [{plain(p['title'])}]({SITE}/projects/{p['slug']}/): {plain(p.get('summary', ''))}"  # noqa: E731
    return "\n".join([
        f"# {NAME} ({NAME_AR})", "",
        "> Final-year cybersecurity and cloud engineering student at ESPRIM Monastir (ESPRIT group), Tunisia. "
        "Builds secure backends, identity and access (Keycloak, OAuth 2.0, MFA), DevSecOps pipelines and segmented networks. "
        "Looking for a 4 to 6 month end-of-study internship (PFE) from January 2027, on site or remote.", "",
        "Education: Baccalaureate in Mathematics (Lycée Tahar Sfar, Mahdia, 2021); BSc in Software Engineering "
        "(ISIMa, 2021–2024); Engineering degree in Cybersecurity & Cloud Computing (ESPRIM, 2024–2027, expected June 2027).",
        "Languages: Arabic (native), French (fluent), English (professional), German (basic).", "",
        "## Contact", "",
        f"- [About Mohamed Ben Naima]({SITE}/about/)", f"- [Certificates, with documents and verification links]({SITE}/certificates/)", f"- [Contact form]({SITE}/#contact)", "- E-mail: medbennaima2021@gmail.com",
        "- [LinkedIn](https://www.linkedin.com/in/mohamed-ben-naima)", "- [GitHub](https://github.com/Mohamed-Ben-Naima)",
        f"- [CV in English (PDF)]({SITE}/assets/cv/English/Mohamed-Ben-Naima-CV-EN.pdf)",
        f"- [CV en français (PDF)]({SITE}/assets/cv/French/Mohamed-Ben-Naima-CV-FR.pdf)",
        *[f"- [CV for {n} roles (PDF)]({SITE}/assets/cv/English/Mohamed-Ben-Naima-CV-{f}-EN.pdf)" for f, n in
          (("Cloud", "cloud"), ("DevSecOps", "DevSecOps"), ("Software-Engineering", "software engineering"), ("Network", "network and security"))], "",
        "## Featured projects", "", *[line(p) for p in feat], "",
        "## Other projects", "", *[line(p) for p in rest], "",
        "## Writeups", "", *[f"- [{plain(w['title'])}]({SITE}/writeups/{w['slug']}/): {plain(w.get('summary', ''))}" for w in writeups], "",
        "## Optional", "", f"- [Full text of every project page, for AI tools]({SITE}/llms-full.txt)",
        f"- [All projects, grouped by context]({SITE}/projects/)", f"- [Version française]({SITE}/fr/)", "",
    ])


def text_of(fragment: str) -> str:
    """Readable plain text from a page fragment: headings and list items on their own lines."""
    t = re.sub(r"<(script|style|svg|figure|nav)\b.*?</\1>", "", fragment, flags=re.S)
    t = re.sub(r"<x-[a-z]+\b[^>]*>", "", t)
    t = re.sub(r"<h[23][^>]*>(.*?)</h[23]>", lambda m: "\n### " + plain(m.group(1)) + "\n", t, flags=re.S)
    t = re.sub(r"<li[^>]*>", "\n- ", t)
    t = re.sub(r"</(p|li|ul|ol|section|div)>", "\n", t)
    t = plain(re.sub(r"<[^>]+>", " ", t).replace("\n", " \x00 ")).replace(" \x00 ", "\n").replace("\x00", "\n")
    lines = [re.sub(r"[ \t]+", " ", x).strip() for x in t.split("\n")]
    t = re.sub(r" +([,.;:!?)])(?=\s|$)", r"\1", "\n".join(lines))
    t = re.sub(r"\n\n+(?=- )", "\n", t)
    return re.sub(r"\n{3,}", "\n\n", t).strip()


def llms_full(projects: list[dict], writeups: list[dict], about: str) -> str:
    out = [f"# {NAME}: full profile and project pages", "",
           f"> Source: {SITE}/ (every fact here is also on the site, and teammates' work is credited on each project).", "",
           "## About", "", text_of(about), "",
           "## Certificates", "", f"URL: {SITE}/certificates/", "",
           *[f"- {plain(pick(c['title'], 'en'))}, {c['issuer']}, {plain(pick(c['when'], 'en'))}" + (f", {plain(pick(c['place'], 'en'))}" if c.get("place") else "")
             + (f". Verify: {c['url']}" if c.get("url") else "") for c in CERTS], ""]
    for p in projects:
        out += [f"## {plain(p['title'])}", "", f"URL: {SITE}/projects/{p['slug']}/"]
        for k, label in (("kind", "Area"), ("period", "Period"), ("role", "My role"), ("team", "Team"), ("context", "Context"), ("stack", "Stack")):
            if p.get(k):
                out.append(f"{label}: {plain(p[k])}")
        out += ["", plain(p.get("summary", ""))]
        for k in ("fact", "glance"):
            v = p.get(k)
            for x in (v if isinstance(v, list) else [v] if v else []):
                out.append(f"- {plain(x)}")
        out += ["", text_of(macros(p["body"])), ""]
    for w in writeups:
        out += [f"## Writeup: {plain(w['title'])}", "", f"URL: {SITE}/writeups/{w['slug']}/", "", text_of(w["body"]), ""]
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- pages
def load_projects(lang: str) -> list[dict]:
    out = []
    files = sorted((SRC / "projects").glob("*.html"))
    for f in files:
        meta, body = parse(pick(pre(f.read_text(encoding="utf-8"), lang, len(files)), lang))
        meta["slug"] = f.stem
        meta["body"] = body
        out.append(meta)
    order = {g[0]: i for i, g in enumerate(GROUPS)}
    out.sort(key=lambda p: (order[p["group"]], int(p.get("order", 99))))
    return out


def load_writeups(lang: str) -> list[dict]:
    out = []
    for f in sorted((SRC / "writeups").glob("*.html")):
        meta, body = parse(pick(pre(f.read_text(encoding="utf-8"), lang), lang))
        meta["slug"], meta["body"] = f.stem, body
        meta["words"] = len(plain(body).split())
        meta["minutes"] = max(1, round(meta["words"] / 220))
        out.append(meta)
    out.sort(key=lambda w: w["date"], reverse=True)
    return out


def wu_date(w: dict, lang: str) -> str:
    y, m, d = (int(x) for x in w["date"].split("-"))
    return f"{d} {MONTHS_FR[m - 1]} {y}" if lang == "fr" else f"{d} {MONTHS_EN[m - 1]} {y}"


def wu_card(w: dict, projects: dict, root: str, lang: str) -> str:
    T = lambda s: pick(s, lang)  # noqa: E731
    p = projects[w["project"]]
    return f"""<article class="wu-card">
  <div class="wu-top"><span class="tag tag--{w.get('accent', 'sec')}">{w.get('kind', '')}</span><span class="card-line"><time datetime="{w['date']}">{wu_date(w, lang)}</time> · {w['minutes']} min</span></div>
  <h3><a class="stretched" href="{root}/writeups/{w['slug']}/">{w['title']}</a></h3>
  <p>{w.get('summary', '')}</p>
  <div class="wu-foot"><span class="card-line">{T('{{From the project||Tiré du projet}}')} <b>{p['title']}</b></span><span class="card-cta">{T('{{Read||Lire}}')}<svg aria-hidden="true"><use href="#i-arrow"/></svg></span></div>
</article>"""


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", html.unescape(plain(text)).lower().encode("ascii", "ignore").decode()).strip("-")


def feed(writeups: list[dict], lang: str) -> str:
    """Atom feed of the writeups, one per language."""
    root = "" if lang == "en" else "/fr"
    esc = lambda s: html.escape(plain(s))  # noqa: E731
    changed = {w["slug"]: max(w["date"], src_date(SRC / "writeups" / f"{w['slug']}.html")) for w in writeups}
    out = ['<?xml version="1.0" encoding="UTF-8"?>', f'<feed xmlns="http://www.w3.org/2005/Atom" xml:lang="{lang}">',
           f"  <title>{NAME} · {'Writeups' if lang == 'en' else 'Articles'}</title>",
           f"  <id>{SITE}{root}/writeups/</id>", f'  <link rel="self" type="application/atom+xml" href="{SITE}{root}/feed.xml"/>',
           f'  <link rel="alternate" type="text/html" href="{SITE}{root}/writeups/"/>',
           f"  <updated>{max(changed.values())}T00:00:00Z</updated>", f"  <author><name>{NAME}</name><uri>{SITE}/</uri></author>"]
    for w in writeups:
        url = f"{SITE}{root}/writeups/{w['slug']}/"
        out.append(f'  <entry><title>{esc(w["title"])}</title><id>{url}</id><link rel="alternate" type="text/html" href="{url}"/>'
                   f'<published>{w["date"]}T00:00:00Z</published><updated>{changed[w["slug"]]}T00:00:00Z</updated>'
                   f'<summary>{esc(w.get("summary", ""))}</summary></entry>')
    return "\n".join([*out, "</feed>"]) + "\n"


def writeup_page(w: dict, all_w: list[dict], projects: dict, root: str, lang: str) -> str:
    T = lambda s: pick(s, lang)  # noqa: E731
    p = projects[w["project"]]
    toc: list[tuple[str, str]] = []

    def anchor(m: re.Match) -> str:
        text = m.group(1)
        hid = slugify(text) or f"s{len(toc) + 1}"
        toc.append((hid, text))
        return f'<h2 id="{hid}">{text}</h2>'
    w = {**w, "body": re.sub(r"<h2>(.*?)</h2>", anchor, w["body"])}
    toc_block = (f'<div class="aside-block toc-block"><h2>{T("{{On this page||Sur cette page}}")}</h2><ol class="toc">' +
                 "".join(f'<li><a href="#{i}">{t}</a></li>' for i, t in toc) + "</ol></div>")
    sources = "".join(
        f'<li><a href="{u}" target="_blank" rel="noopener"><svg aria-hidden="true"><use href="#i-file"/></svg>{l}</a></li>' if u.startswith("http")
        else f'<li><span><svg aria-hidden="true"><use href="#i-lock"/></svg>{l}</span></li>'
        for u, _, l in (x.partition("|") for x in w.get("source", [])))
    src_block = f'<div class="aside-block"><h2>{T("{{Sources||Sources}}")}</h2><ul class="aside-links">{sources}</ul></div>' if sources else ""
    others = [x for x in all_w if x is not w]
    more = "".join(f'<a href="{root}/writeups/{x["slug"]}/"><small>{T("{{Next writeup||Article suivant}}")} →</small><b>{x["title"]}</b></a>' for x in others[:1])
    return f"""<article class="proj wu" aria-labelledby="wu-title">
<header class="proj-head">
  <div class="wrap">
    <nav class="crumbs" aria-label="{T('{{Breadcrumb||Fil d’Ariane}}')}"><a href="{root}/">~</a><span aria-hidden="true">/</span><a href="{root}/writeups/">{T('{{writeups||articles}}')}</a><span aria-hidden="true">/</span><b aria-current="page">{w['slug']}</b></nav>
    <div class="proj-title" data-enter="1">
      <div class="feat-meta"><span class="tag tag--{w.get('accent', 'sec')}">{w.get('kind', '')}</span><span class="card-line"><time datetime="{w['date']}">{wu_date(w, lang)}</time> · {w['minutes']} {T('{{min read||min de lecture}}')}</span></div>
      <h1 class="h1 h1--proj" id="wu-title">{w['title']}</h1>
      <p class="lede">{w.get('summary', '')}</p>
    </div>
    <dl class="proj-meta" data-enter="2"><div><dt>{T('{{Project||Projet}}')}</dt><dd><a href="{root}/projects/{p['slug']}/">{p['title']}</a></dd></div><div><dt>{T('{{My part||Ma part}}')}</dt><dd>{w.get('role', '')}</dd></div><div><dt>{T('{{When||Quand}}')}</dt><dd>{w.get('when', '')}</dd></div></dl>
  </div>
</header>
<div class="wrap proj-grid">
  <div class="prose">{w['body']}</div>
  <aside class="proj-aside" aria-label="{T('{{About this writeup||À propos de cet article}}')}">
    {toc_block}
    <div class="aside-block"><h2>{T('{{The project||Le projet}}')}</h2><a class="wu-proj" href="{root}/projects/{p['slug']}/"><b>{p['title']}</b><span>{p.get('tagline', '')}</span><span class="card-cta">{T('{{Open the project||Voir le projet}}')}<svg aria-hidden="true"><use href="#i-arrow"/></svg></span></a></div>
    {src_block}
    <div class="aside-block"><h2>{T('{{Share||Partager}}')}</h2><ul class="aside-links"><li><a href="https://www.linkedin.com/sharing/share-offsite/?url={quote(f"{SITE}{root}/writeups/{w['slug']}/", safe="")}" target="_blank" rel="noopener"><img src="/assets/icons/linkedin-icon.svg" alt="" width="16" height="16" loading="lazy">{T('{{Share on LinkedIn||Partager sur LinkedIn}}')}</a></li></ul></div>
  </aside>
</div>
<nav class="wrap pager" aria-label="{T('{{More writeups||Autres articles}}')}">
  <a class="pager-all" href="{root}/writeups/"><svg aria-hidden="true"><use href="#i-grid"/></svg>{T('{{All writeups||Tous les articles}}')}</a>
  {more}
</nav>
</article>
{T(CTA_BAND).replace('@@root', root)}"""


# ---------------------------------------------------------------- CVs
# key, PDF, title (en||fr), language, short tab label. Preview images come from tools/cv_previews.py.
CVS = [
    ("en", "/assets/cv/English/Mohamed-Ben-Naima-CV-EN.pdf", "{{General CV||CV général}}", "EN", "{{General||Général}}"),
    ("fr", "/assets/cv/French/Mohamed-Ben-Naima-CV-FR.pdf", "{{General CV||CV général}}", "FR", "{{General||Général}}"),
    ("cloud", "/assets/cv/English/Mohamed-Ben-Naima-CV-Cloud-EN.pdf", "{{Cloud engineer||Ingénieur cloud}}", "EN", "Cloud"),
    ("devsecops", "/assets/cv/English/Mohamed-Ben-Naima-CV-DevSecOps-EN.pdf", "{{DevSecOps engineer||Ingénieur DevSecOps}}", "EN", "DevSecOps"),
    ("software", "/assets/cv/English/Mohamed-Ben-Naima-CV-Software-Engineering-EN.pdf", "{{Software engineer||Ingénieur logiciel}}", "EN", "Software"),
    ("network", "/assets/cv/English/Mohamed-Ben-Naima-CV-Network-EN.pdf", "{{Network &amp; security||Réseau et sécurité}}", "EN", "{{Network||Réseau}}"),
]
CV_PAGES = json.loads((ROOT / "assets/img/cv/pages.json").read_text(encoding="utf-8"))
# Images under /assets/img are cached for a year, so the CV previews carry a version that changes with them.
CV_V = hashlib.sha256(b"".join(f.read_bytes() for f in sorted((ROOT / "assets/img/cv").glob("*.webp")))).hexdigest()[:10]


def pages_label(n: int) -> str:
    return f"{n} page" if n == 1 else f"{n} pages"


def cv_shelf() -> str:
    cards = "".join(
        f'<a class="cv-card" href="{pdf}" data-cv="{k}" download>'
        f'<span class="cv-paper"><img src="/assets/img/cv/{k}-thumb.webp?v={CV_V}" width="320" height="240" alt="{{{{Preview of Mohamed Ben Naima’s CV:||Aperçu du CV de Mohamed Ben Naima :}}}} {t} ({lang})" loading="lazy" decoding="async">'
        f'<span class="cv-eye" aria-hidden="true"><svg><use href="#i-search"/></svg></span></span>'
        f'<b>{t}</b><small>{lang} · {pages_label(CV_PAGES[k])}</small></a>'
        for k, pdf, t, lang, _ in CVS)
    return (f'<li class="cv-shelf-wrap"><p class="cv-shelf-label">{{{{CV · preview, then download||CV · aperçu, puis téléchargement}}}}</p>'
            f'<div class="cv-shelf">{cards}</div></li>')


def cv_dialog() -> str:
    tabs = "".join(
        f'<button type="button" data-cv-tab="{k}" data-pdf="{pdf}" data-pages="{CV_PAGES[k]}" data-v="{CV_V}" data-lang="{lang}" data-title="{t}" aria-pressed="false">{short}<small>{lang}</small></button>'
        for k, pdf, t, lang, short in CVS)
    return f"""<dialog class="cvd" id="cvd" aria-labelledby="cvd-title">
  <div class="cvd-head">
    <div><p class="cvd-path">~/cv/<b data-cvd-file></b></p><h2 id="cvd-title" data-cvd-title></h2></div>
    <button class="lb-close cvd-close" type="button" aria-label="{{{{Close the preview||Fermer l'aperçu}}}}"><svg aria-hidden="true"><use href="#i-x"/></svg></button>
  </div>
  <div class="cvd-tabs" aria-label="{{{{CV versions||Versions du CV}}}}">{tabs}</div>
  <div class="cvd-pages" data-cvd-pages tabindex="0" aria-label="{{{{CV pages||Pages du CV}}}}"></div>
  <div class="cvd-foot">
    <a class="btn btn--primary" href="/assets/cv/English/Mohamed-Ben-Naima-CV-EN.pdf" data-cvd-dl download>{{{{Download the PDF||Télécharger le PDF}}}}<svg class="down" aria-hidden="true"><use href="#i-down"/></svg></a>
    <a class="btn cvd-open" href="/assets/cv/English/Mohamed-Ben-Naima-CV-EN.pdf" data-cvd-open target="_blank" rel="noopener" aria-label="{{{{Open the PDF in a new tab||Ouvrir le PDF dans un onglet}}}}"><span class="cvd-open-txt">{{{{Open in a new tab||Ouvrir dans un onglet}}}}</span><svg aria-hidden="true"><use href="#i-out"/></svg></a>
  </div>
</dialog>"""


CTA_BAND = """<section class="cta-band" aria-labelledby="cta-title">
  <div class="wrap">
    <div class="cta-card">
      <div class="cta-copy"><span class="eyebrow"><b>//</b> {{next commit||prochain commit}}</span>
      <h2 class="h2" id="cta-title">{{Want this kind of work <em>on your team?</em>||Ce genre de travail <em>dans votre équipe ?</em>}}</h2>
      <p class="lede">{{I'm looking for a 4–6 month PFE from January 2027. Tell me what you're building.||Je cherche un PFE de 4 à 6 mois dès janvier 2027. Parlez-moi de ce que vous construisez.}}</p></div>
      <div class="hero-actions"><a class="btn btn--primary" href="@@root/#contact">{{Get in touch||Me contacter}}<svg class="go" aria-hidden="true"><use href="#i-arrow"/></svg></a><a class="btn" href="@@root/projects/">{{All projects||Tous les projets}}</a></div>
    </div>
  </div>
</section>"""


def project_page(p: dict, all_p: list[dict], root: str, lang: str) -> str:
    T = lambda s: pick(s, lang)  # noqa: E731
    i = all_p.index(p)
    prev_p, next_p = all_p[i - 1], all_p[(i + 1) % len(all_p)]
    group_name = dict((g[0], T(g[1])) for g in GROUPS)[p["group"]]
    rows = "".join(f"<div><dt>{label}</dt><dd>{p[key]}</dd></div>" for key, label in (
        ("role", T("{{Role||Rôle}}")), ("team", T("{{Team||Équipe}}")),
        ("period", T("{{Period||Période}}")), ("context", T("{{Context||Contexte}}"))) if p.get(key))
    btns = "".join(
        f'<a class="{"btn btn--primary" if n == 0 else "btn"}" href="{u}" target="_blank" rel="noopener">{l}'
        f'<svg aria-hidden="true"><use href="#{LINK_ICON.get(k, "i-out")}"/></svg></a>'
        for n, (k, u, l) in enumerate(links(p)))
    note = p.get("private_note") or T("{{The code is private. I'm happy to walk through it in an interview.||Le code est privé. Je le présente volontiers en entretien.}}")
    if not btns:
        btns = f'<p class="private-note"><svg aria-hidden="true"><use href="#i-lock"/></svg>{note}</p>'
    cover = p.get("cover", "gen")
    hero_media = (shot_html(cover, p.get("cover_alt", ""), p.get("cover_label", ""), "(max-width: 1240px) 100vw, 1200px", eager=True)
                  if cover != "gen" else gen_cover(p, " media--hero"))
    glance = "".join(f"<li>{g}</li>" for g in p.get("glance", []))
    glance_block = f'<div class="aside-block"><h2>{T("{{At a glance||À retenir}}")}</h2><ul class="glance">{glance}</ul></div>' if glance else ""
    link_block = ""
    if links(p):
        link_block = (f'<div class="aside-block"><h2>{T("{{Links||Liens}}")}</h2><ul class="aside-links">' +
                      "".join(f'<li><a href="{u}" target="_blank" rel="noopener"><svg aria-hidden="true"><use href="#{LINK_ICON.get(k, "i-out")}"/></svg>{l}</a></li>' for k, u, l in links(p)) +
                      "</ul></div>")
    wu_block = ""
    if p.get("writeups"):
        wu_block = (f'<div class="aside-block"><h2>{T("{{Writeup||Article}}")}</h2><ul class="aside-links">' +
                    "".join(f'<li><a href="{root}/writeups/{w["slug"]}/"><svg aria-hidden="true"><use href="#i-file"/></svg>{w["title"]}</a></li>' for w in p["writeups"]) +
                    "</ul></div>")
    return f"""<article class="proj" aria-labelledby="proj-title">
<header class="proj-head">
  <div class="wrap">
    <nav class="crumbs" aria-label="{T('{{Breadcrumb||Fil d’Ariane}}')}"><a href="{root}/">~</a><span aria-hidden="true">/</span><a href="{root}/projects/">{T('{{projects||projets}}')}</a><span aria-hidden="true">/</span><a href="{root}/projects/#{p['group']}">{group_name.lower()}</a><span aria-hidden="true">/</span><b aria-current="page">{p['slug']}</b></nav>
    <div class="proj-title" data-enter="1">
      <div class="feat-meta"><span class="tag tag--{p.get('accent', 'dev')}">{p.get('kind', '')}</span>{status_html(p)}</div>
      <h1 class="h1 h1--proj" id="proj-title">{p['title']}</h1>
      <p class="lede">{p.get('tagline', '')}</p>
    </div>
    <dl class="proj-meta" data-enter="2">{rows}</dl>
    <div class="hero-actions" data-enter="3">{btns}</div>
  </div>
</header>
<div class="wrap proj-hero" data-vt="{p['slug']}">{hero_media}</div>
<div class="wrap proj-grid">
  <div class="prose">{p['body']}</div>
  <aside class="proj-aside" aria-label="{T('{{Project details||Détails du projet}}')}">
    <div class="aside-block"><h2>{T('{{Tech stack||Stack technique}}')}</h2>{stack_html(p.get('stack', ''))}</div>
    {glance_block}
    {wu_block}
    {link_block}
  </aside>
</div>
<nav class="wrap pager" aria-label="{T('{{More projects||Autres projets}}')}">
  <a href="{root}/projects/{prev_p['slug']}/" rel="prev"><small>← {T('{{Previous||Précédent}}')}</small><b>{prev_p['title']}</b></a>
  <a class="pager-all" href="{root}/projects/"><svg aria-hidden="true"><use href="#i-grid"/></svg>{T('{{All projects||Tous les projets}}')}</a>
  <a href="{root}/projects/{next_p['slug']}/" rel="next"><small>{T('{{Next||Suivant}}')} →</small><b>{next_p['title']}</b></a>
</nav>
</article>
{T(CTA_BAND).replace('@@root', root)}"""


SOON = """<article class="pcard pcard--soon">
  <div class="media media--gen media--soon" aria-hidden="true"><span class="gen-path">~/projects/<b>next</b><i class="caret"></i></span><span class="gen-title">{{coming soon||bientôt}}</span></div>
  <div class="pcard-body">
    <div class="pcard-top"><span class="card-line">{{From January 2027||Dès janvier 2027}}</span><span class="status is-build"><span class="dot" aria-hidden="true"></span>{{Open||Ouvert}}</span></div>
    <h3><a class="stretched" href="@@root/#contact">{{This could be your project||Ce projet pourrait être le vôtre}}</a></h3>
    <p>{{My PFE is still unwritten. If your team needs DevSecOps, identity, cloud or network security work for 4–6 months, this card is yours.||Mon PFE reste à écrire. Si votre équipe a besoin de DevSecOps, d'identité, de cloud ou de sécurité réseau pendant 4 à 6 mois, cette carte est pour vous.}}</p>
    <div class="pcard-foot"><span class="card-cta">{{Propose a topic||Proposer un sujet}}<svg aria-hidden="true"><use href="#i-arrow"/></svg></span></div>
  </div>
</article>"""


def grid_html(projects: list[dict], root: str, lang: str) -> str:
    out = []
    for key, name, blurb in GROUPS:
        items = [p for p in projects if p["group"] == key]
        if not items:
            continue
        cards = "".join(card_html(p, root) for p in items)
        if key == "personal":
            cards += pick(SOON, lang).replace("@@root", root)
        out.append(f'<section class="pgroup" id="{key}" aria-labelledby="g-{key}"><div class="pgroup-head"><h2 id="g-{key}"><span class="mono">{len(out) + 1:02d}</span>{pick(name, lang)}<small>{len(items)} {pick("{{project||projet}}", lang)}{"s" if len(items) > 1 else ""}</small></h2><p>{pick(blurb, lang)}</p></div><div class="pgrid{' pgrid--one' if len(items) == 1 else ''}">{cards}</div></section>')
    return "\n".join(out)


def featured_html(projects: list[dict], root: str) -> str:
    feats = sorted((p for p in projects if p.get("featured")), key=lambda p: int(p["featured"]))
    return "\n".join(feat_html(p, root, int(p["featured"])) for p in feats)


def site_data(projects: list[dict], root: str, writeups: list[dict] | None = None) -> str:
    data = [{"t": plain(p["title"]), "u": f"{root}/projects/{p['slug']}/", "k": plain(p.get("kind", ""))} for p in projects]
    data += [{"t": plain(w["title"]), "u": f"{root}/writeups/{w['slug']}/", "k": "Writeup" if root == "" else "Article"} for w in (writeups or [])]
    return json.dumps(data, ensure_ascii=False).replace("</", "<\\/")


def render(layout: str, meta: dict, body: str, path: str, lang: str, extra: dict) -> str:
    root = "" if lang == "en" else "/fr"
    values = {
        "lang": lang, "root": root, "path": path, "url": SITE + root + path,
        "alt": ("/fr" + path) if lang == "en" else path,
        "en-url": SITE + path, "fr-url": SITE + "/fr" + path,
        "locale": "en_US" if lang == "en" else "fr_FR",
        "title": meta.get("title_tag", meta.get("title", "")),
        "description": meta.get("description", ""),
        "cur-projects": ' aria-current="page"' if meta.get("section") == "projects" else "",
        "cur-writeups": ' aria-current="page"' if meta.get("section") == "writeups" else "",
        "cur-about": ' aria-current="page"' if meta.get("section") == "about" else "",
        "robots": ('<meta name="robots" content="noindex, follow">' if meta.get("noindex") else
                   '<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1">'),
        "og-image": meta.get("og-image", SITE + "/assets/img/og.jpg"),
        "og-alt": attr(meta.get("og-alt", "")) or pick("{{Mohamed Ben Naima, cybersecurity, cloud and DevSecOps engineering student||Mohamed Ben Naima, élève ingénieur cybersécurité, cloud et DevSecOps}}", lang),
        "body": body,
        "cv-shelf": cv_shelf(),
        "cv-dialog": cv_dialog(),
        **extra,
    }
    if path == "/404.html":
        values["alt"] = "/fr/"
    values["head-links"] = "" if meta.get("noindex") else (
        f'<link rel="canonical" href="{values["url"]}">\n<link rel="alternate" hreflang="en" href="{values["en-url"]}">\n'
        f'<link rel="alternate" hreflang="fr" href="{values["fr-url"]}">\n<link rel="alternate" hreflang="x-default" href="{values["en-url"]}">')
    values["og-type"] = '<meta property="og:type" content="website">'
    if w := meta.get("writeup"):
        values["og-type"] = ('<meta property="og:type" content="article">\n'
                             f'<meta property="article:published_time" content="{w["date"]}">\n'
                             f'<meta property="article:modified_time" content="{max(w["date"], meta["modified"])}">')
    values["jsonld"] = jsonld(meta.get("kind", "other"), lang, values["url"], meta, extra.get("projects", []), root)
    out = pre(layout, lang)
    for _ in range(3):
        out = VAR.sub(lambda m: str(values.get(m.group(1), m.group(0))), out)
    out = pick(out, lang)
    left = re.findall(r"\{\{.{0,60}", out)
    if left:
        sys.exit(f"[{lang} {path}] unbuilt markers left: {left[:3]}")
    return stamp(macros(out))


def write(path: str, lang: str, text: str) -> Path:
    rel = ("" if lang == "en" else "fr/") + path.strip("/")
    dest = (ROOT / rel / "index.html") if path.endswith("/") else (ROOT / rel)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(text, encoding="utf-8", newline="\n")
    return dest


def vt_css(slugs: list[str]) -> None:
    """One view-transition name per project, so a card morphs into its page."""
    css = ROOT / "assets/css/site.css"
    s = css.read_text(encoding="utf-8")
    block = "/* @vt:start (generated by tools/build.py) */\n" + "\n".join(
        f'[data-vt="{x}"] {{ view-transition-name: p-{x}; }}' for x in slugs) + "\n/* @vt:end */"
    if "@vt:start" in s:
        s = re.sub(r"/\* @vt:start.*?@vt:end \*/", lambda m: block, s, flags=re.S)
    else:
        s = s.rstrip() + "\n\n" + block + "\n"
    css.write_text(s, encoding="utf-8", newline="\n")


def main() -> None:
    raw_layout = (SRC / "layout.html").read_text(encoding="utf-8")
    pages = {p.stem: p.read_text(encoding="utf-8") for p in (SRC / "pages").glob("*.html")}
    slugs = sorted(f.stem for f in (SRC / "projects").glob("*.html"))
    vt_css(slugs)
    urls: list[str] = []
    seo_checks: list[tuple[str, dict]] = []
    lastmod: dict[str, str] = {}
    count = 0
    for lang in ("en", "fr"):
        root = "" if lang == "en" else "/fr"
        projects = load_projects(lang)
        writeups = load_writeups(lang)
        by_slug = {p["slug"]: p for p in projects}
        for w in writeups:
            by_slug[w["project"]].setdefault("writeups", []).append(w)
        extra = {"site-data": site_data(projects, root, writeups), "writeups-list": "\n".join(wu_card(w, by_slug, root, lang) for w in writeups),
                 "nwu": str(len(writeups)), "featured": featured_html(projects, root),
                 "grid": grid_html(projects, root, lang), "nproj": str(len(projects)), "projects": projects, "nverif": str(NVERIF), "ndocs": str(len(CERTS) - NVERIF),
                 **{f"certs-{g}": certs_html(g, lang) for g in ("security", "ai", "events")}}
        for name, path in (("home", "/"), ("about", "/about/"), ("projects", "/projects/"), ("writeups", "/writeups/"), ("certificates", "/certificates/"), ("thanks", "/thanks/"), ("404", "/404.html")):
            if name == "404" and lang == "fr":
                continue
            meta, body = parse(pick(pre(pages[name], lang, len(projects)), lang))
            meta["kind"] = name
            meta["writeups"] = writeups
            meta["modified"] = src_date(SRC / "pages" / f"{name}.html", *((SRC / "projects").glob("*.html") if name in ("home", "projects") else ()),
                                        *((SRC / "writeups").glob("*.html") if name == "writeups" else ()),
                                        *((SRC / "certs.json",) if name == "certificates" else ()))
            lastmod[path] = max(lastmod.get(path, ""), meta["modified"])
            write(path, lang, render(raw_layout, meta, body, path, lang, extra))
            seo_checks.append((lang + path, meta))
            count += 1
            if name in ("home", "about", "projects", "writeups", "certificates"):
                urls.append(path)
        for p in projects:
            path = f"/projects/{p['slug']}/"
            meta = {"title_tag": seo_title(p), "description": plain(p.get("seo_desc") or p.get("summary", "")),
                    "section": "projects", "kind": "project", "project": p, "og-image": og_image(p["slug"], lang),
                    "og-alt": f"{plain(p['title'])}: {plain(p.get('tagline', ''))}",
                    "modified": src_date(SRC / "projects" / f"{p['slug']}.html")}
            lastmod[path] = meta["modified"]
            seo_checks.append((lang + path, meta))
            write(path, lang, render(raw_layout, meta, project_page(p, projects, root, lang), path, lang, extra))
            count += 1
            if lang == "en":
                urls.append(path)
        write("/feed.xml", lang, feed(writeups, lang))
        for w in writeups:
            path = f"/writeups/{w['slug']}/"
            meta = {"title_tag": f"{plain(w['title'])} · {NAME}" if len(plain(w['title'])) + len(NAME) + 3 <= TITLE_MAX else plain(w["title"]),
                    "description": plain(w.get("seo_desc") or w.get("summary", "")), "section": "writeups", "kind": "writeup",
                    "writeup": w, "og-image": og_image(w["project"], lang), "og-alt": plain(w["title"]),
                    "modified": src_date(SRC / "writeups" / f"{w['slug']}.html")}
            lastmod[path] = meta["modified"]
            seo_checks.append((lang + path, meta))
            write(path, lang, render(raw_layout, meta, writeup_page(w, writeups, by_slug, root, lang), path, lang, extra))
            count += 1
            if lang == "en":
                urls.append(path)
    urls = list(dict.fromkeys(urls))
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    for u in urls:
        alts = (f'<xhtml:link rel="alternate" hreflang="en" href="{SITE}{u}"/>'
                f'<xhtml:link rel="alternate" hreflang="fr" href="{SITE}/fr{u}"/>')
        for loc in (SITE + u, SITE + "/fr" + u):
            sm.append(f"  <url><loc>{loc}</loc><lastmod>{lastmod.get(u, TODAY)}</lastmod>{alts}</url>")
    sm.append("</urlset>")
    (ROOT / "sitemap.xml").write_text("\n".join(sm) + "\n", encoding="utf-8", newline="\n")
    (ROOT / "llms.txt").write_text(llms_txt(load_projects("en"), load_writeups("en")), encoding="utf-8", newline="\n")
    about_en = parse(pick(pre(pages["about"], "en"), "en"))[1].replace("{{@root}}", "")
    (ROOT / "llms-full.txt").write_text(llms_full(load_projects("en"), load_writeups("en"), about_en), encoding="utf-8", newline="\n")
    for where, m in seo_checks:
        if m.get("noindex"):
            continue
        t, d = plain(m.get("title_tag", m.get("title", ""))), plain(m.get("description", ""))
        if len(t) > TITLE_MAX or not 70 <= len(d) <= DESC_MAX:
            print(f"  seo: {where} title {len(t)} / description {len(d)} characters")
    print(f"wrote {count} pages ({len(slugs)} projects x 2 languages), sitemap with {len(urls) * 2} URLs")


if __name__ == "__main__":
    main()
