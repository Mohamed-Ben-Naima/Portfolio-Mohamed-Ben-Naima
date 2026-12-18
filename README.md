# Mohamed Ben Naima — portfolio

Live: <https://mohamed-ben-naima.netlify.app/> · Français : <https://mohamed-ben-naima.netlify.app/fr/>

A static site in English and French with 13 projects, technical writeups, role-specific CVs and a contact form.
No framework, no tracker, no third-party request.

## Architecture

```mermaid
flowchart LR
  src["src/<br>one source, EN and FR"] --> build["tools/build.py<br>Python standard library"]
  build --> out["HTML pages, sitemap,<br>feeds, JSON-LD, llms.txt"]
  out --> test["tests/<br>real browser, production CSP"]
  test --> main["git push to main"]
  main --> netlify["Netlify<br>CDN and security headers"]
  netlify --> visitor["Visitor"]
  visitor -->|contact form| fn["Netlify Function<br>validation, rate limit"]
  fn -->|SMTP over TLS| inbox["Gmail inbox"]
```

Pages are built locally and committed, so what is tested is what gets served. The only step Netlify runs writes the
IndexNow key file. The contact function is the only server-side code, and the site stores no visitor data.

## Quick start

Python 3, Node.js 22.19 or later, and Chrome or Edge. Nothing to install from npm or pip for the site itself.

```bash
python tools/build.py     # build every page
node tests/preview.mjs    # preview on http://127.0.0.1:8765, with the production headers and a fake mail server
node tests/site.mjs       # with the preview running: every interaction, phone widths, every page, CSP errors
node tests/contact.mjs    # the contact function: validation, spam traps, header injection, rate limit
```

On Windows, set `PYTHONIOENCODING=utf-8` if the build cannot print accents. The contact limiter allows four messages
per address every ten minutes, so restart the preview before running the site test a second time.

## Editing

Every sentence lives once, in both languages, in `src/`:

```html
<h2>{{Selected work||Projets choisis}}</h2>
```

Then build:

```bash
python tools/build.py   # writes every page in EN and FR, the sitemap, and stamps ?v=<hash> on CSS and JS
```

Commit the source and the generated pages together. Never edit a generated `index.html` by hand.

### Add a project

1. Copy any file in `src/projects/` to `src/projects/<slug>.html` and edit its `<!--meta … -->` block: `group`
   (`pro`, `intern`, `academic`, `personal`), `order`, `featured` (1–5 puts it on the home page), `status`
   (`live`, `deploy`, `done`, `build`), `stack`, `link: live|URL|Label` or `link: repo|URL|Label`, `seo:` (what it is, in a few words).
2. Put screenshots in `assets/img/projects/<slug>/`, list them in `manifest.json`, and use them with
   `<x-shot src="<slug>/<key>" label="…" alt="…">`.
3. Run the build. The page, its card, its place in the command palette and the sitemap all follow.

### Add a writeup

1. Copy a file in `src/writeups/` to `src/writeups/<slug>.html`. In its meta block: `title`, `kind`, `date`
   (YYYY-MM-DD, newest first), `project` (the slug of the project it comes from), `when`, `role`, `summary`,
   `seo_desc` (160 characters at most) and one `source:` line per source: `URL|Label` for a public link, `|Label`
   for a private document.
2. Write the body as `<section>` blocks, each with an `<h2>`. Use `<pre class="term"><code>` for commands and
   `<ul class="ticks">` for results. Keep secrets, passwords and real credentials out.
3. Run the build. The article, its card on `/writeups/`, a link from its project page, the sitemap and `llms.txt` follow.

### CVs

The CVs in `assets/cv/` are built in the CV repository. The four role CVs (Cloud, DevSecOps, Software Engineering,
Network) come from `master/roles/build_roles.py` there; copy the PDFs to `assets/cv/English/` after a rebuild.
After replacing any PDF, run `python tools/cv_previews.py` (needs pypdfium2 and Pillow), then the build. It writes the
shelf thumbnails and the preview pages to `assets/img/cv/`; the build gives their URLs a version so the year-long image
cache never shows an old CV. Every link with `data-cv="<key>"` opens the preview window; without JavaScript it downloads
the PDF.

### Project screenshots

To add a screenshot, run `python tools/shots.py <capture.png> <slug>/<key> [--crop x0,y0,x1,y1] [--max 1440]`. It crops,
writes the 800 px and full-width WebP files to `assets/img/projects/<slug>/` and registers the image in `manifest.json`.
Then use it in a page as `<x-shot src="<slug>/<key>" alt="…" label="…">`. In a `.gallery`, wrap a shot in
`<div class="wide">` to span both columns, or `<div class="tall">` to span two rows. Before adding a capture, check it
for passwords, tokens, client data and real personal data, and blur anything like a QR code.

### Speed and feel

- `speculation-rules.json`, sent by the `Speculation-Rules` header in `_headers`, lets Chromium browsers prerender a
  page when a visitor hovers a link (or, on phones, when it is in view). Other browsers ignore it.
- Hover effects sit inside `@media (hover: hover)`, so a tap on a phone never leaves a card stuck in its hover state;
  touch screens get a short press instead.
- The cursor is CSS only (`assets/img/cursor/`), for mouse users only, and switches off for high-contrast and
  forced-colour modes.

## Layout

| Path | What |
|---|---|
| `src/layout.html` | The shell every page shares: head, header, background, footer, dialogs |
| `src/pages/` | Home, about, all projects, writeups list, thank-you page, 404 |
| `src/projects/` | One file per project: meta block plus the case study body |
| `src/writeups/` | One file per writeup: meta block plus the article body |
| `tools/build.py` | The generator (Python 3, standard library only) |
| `tools/` (others) | `og.py` share cards, `shots.py` screenshots, `cv_previews.py` CV images, `indexnow.py` |
| `tests/` | Preview server, browser tests, contact tests, `shot.mjs` for screenshots |
| `netlify/` | The contact form's function and its SMTP client |
| `about/` · `projects/` · `writeups/` · `fr/` · `thanks/` · `index.html` · `404.html` | Generated pages |
| `assets/css/site.css` · `assets/js/site.js` | All styles and behaviour; `boot.js` only adds the `js` class before paint |
| `assets/img/projects/` | Project screenshots (WebP, two widths each) and `manifest.json` |
| `assets/icons/` | Tool logos, CC0 (SVG Logos) or Simple Icons, used nominatively |
| `assets/fonts/` | Geist, Geist Mono, Instrument Serif italic (SIL OFL), self-hosted |
| `assets/cv/` | CV PDFs, English and French |
| `_headers` | CSP, HSTS, framing, permissions and cache rules |
| `_redirects` | Old addresses, and a 404 for working files that live here but are not part of the site |
| `robots.txt` · `sitemap.xml` · `feed.xml` · `site.webmanifest` · `.well-known/security.txt` | The rest of a proper site |

## Search engines and link previews

`build.py` writes the SEO layer with the pages:

- A title and description per page. Each project sets `seo:` (a few words that say what it is) and, when its
  summary runs past 160 characters, `seo_desc:`. The build warns when a title passes 70 characters or a
  description falls outside 70 to 160.
- Structured data (JSON-LD): `WebSite` and `Person` everywhere, plus `ProfilePage` on the home page, `AboutPage` on
  `/about/` (the page that answers searches for the name and the role),
  `CollectionPage` with an `ItemList` on the projects page, and `WebPage`, `CreativeWork` and a
  `BreadcrumbList` on each project. Check a page with Google's [Rich Results Test](https://search.google.com/test/rich-results)
  or the [Schema validator](https://validator.schema.org/).
- `canonical` and `hreflang` (English, French, `x-default`) on indexable pages, `noindex` on the thanks and 404 pages,
  and `sitemap.xml` with both languages. Each URL's `lastmod` and `dateModified` is the last commit date of its source
  file (today when the file has uncommitted changes), so search engines can trust it.
- `llms.txt`: a plain summary of the site for AI assistants. `llms-full.txt`: the About page and every project and
  writeup as plain text, generated from the same sources.
- `feed.xml` and `fr/feed.xml`: an Atom feed of the writeups in each language.
- `robots.txt` allows everything and names the AI search crawlers (GPTBot, OAI-SearchBot, ClaudeBot, PerplexityBot,
  Google-Extended and others) explicitly. `rel="me"` links in the head and on `/about/` tie the site to GitHub,
  LinkedIn and TryHackMe; keep the same name and title on those profiles.

Link previews (LinkedIn, WhatsApp, Slack, X) use `assets/img/og.jpg` for the home and project list, and one card per
project and language in `assets/img/og/`. After adding or renaming a project, run:

```
python tools/og.py      # needs Chrome and Pillow
python tools/build.py
```

[IndexNow](https://www.indexnow.org/) tells Bing, Yandex and other engines (not Google) which pages changed. The key
is not in this repository: it sits in the `INDEXNOW_KEY` variable on Netlify, whose build writes `<key>.txt`, and in
a git-ignored copy at the root. After a deploy that changes a page's content:

```bash
python tools/indexnow.py          # list the pages that changed since the last submission
python tools/indexnow.py --send   # check the live site, then send them
```

Removed pages get a 301 in `_redirects`, so old links land on the project list.

## Deploying

A push to `main` goes live. Before one: build, run both tests, and commit the sources with the generated pages.
When a commit changes nothing visitors can see, put `[skip netlify]` in its message and Netlify does not deploy it.
After a content change, run `python tools/indexnow.py --send`.

## Contact form

The form posts to `/api/contact`, a Netlify Function (`netlify/functions/contact.mjs`) that checks the message and
e-mails it through Gmail's SMTP server with a small client written for this site (`netlify/lib/smtp.mjs`, no npm
dependencies). It refuses foreign origins, oversized bodies and bad input, rate-limits each address, drops bots
(honeypot field and a minimum fill time) without telling them, and strips line breaks from header fields.
Without JavaScript the browser posts the form itself and lands on `/thanks/`.

Set these in Netlify (Project configuration → Environment variables):

| Variable | Value |
|---|---|
| `GMAIL_USER` | the Gmail address that sends and receives the messages |
| `GMAIL_APP_PASSWORD` | a Google app password (Google Account → Security → 2-Step Verification → App passwords) |
| `CONTACT_TO` | optional: deliver to another inbox |

Each message arrives from your own address with the visitor in Reply-To, so answering is one click.

## Security notes

- Content-Security-Policy with `default-src 'none'`, scripts and styles from `'self'` only, no inline script or style
  (not even a `style=""` attribute), and Trusted Types required. The code never uses `innerHTML`.
- `frame-ancestors 'none'` and `X-Frame-Options: DENY` stop clickjacking; HSTS forces HTTPS.
- Fonts, images and icons are cached for a year as immutable: **give a changed image a new file name**.
- There are flags hidden in this site. They aren't hard.
