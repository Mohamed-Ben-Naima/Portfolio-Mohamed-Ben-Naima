# Mohamed Ben Naima — portfolio

Live: <https://mohamed-ben-naima.netlify.app/> · Français : <https://mohamed-ben-naima.netlify.app/fr/>

A static, two-language site with no framework, no tracker and no third-party request. Netlify deploys `main` as is;
there is no build step on Netlify.

## Editing

Every sentence lives once, in both languages, in `src/index.html`:

```html
<h2>{{Selected work||Projets choisis}}</h2>
```

Then build the two pages:

```bash
python tools/build.py   # writes index.html (EN) and fr/index.html (FR), stamps ?v=<hash> on CSS and JS
```

Commit the source and the generated pages together. Never edit `index.html` or `fr/index.html` by hand.

## Layout

| Path | What |
|---|---|
| `src/index.html` | The source: page, case studies (`<template id="tpl-…">`, deep-linkable as `#case-…`), both languages |
| `assets/css/site.css` · `assets/js/site.js` | All styles and behaviour; `boot.js` only adds the `js` class before paint |
| `assets/img/work/` | Project screenshots and renders (WebP, two widths each) |
| `assets/icons/` | Tool logos, CC0 (SVG Logos) or Simple Icons, used nominatively |
| `assets/fonts/` | Geist, Geist Mono, Instrument Serif italic (SIL OFL), self-hosted |
| `assets/cv/` | CV PDFs, English and French |
| `_headers` | CSP, HSTS, framing, permissions and cache rules |
| `404.html` · `robots.txt` · `sitemap.xml` · `site.webmanifest` · `.well-known/security.txt` | The rest of a proper site |
| `oldest_version/` | The first design, archived (`noindex`). The new CSP blocks its inline styles and Google Fonts, so it no longer renders as it did |

## Security notes

- Content-Security-Policy with `default-src 'none'`, scripts and styles from `'self'` only, no inline script or style
  (not even a `style=""` attribute), and Trusted Types required. The code never uses `innerHTML`.
- `frame-ancestors 'none'` and `X-Frame-Options: DENY` stop clickjacking; HSTS forces HTTPS.
- Fonts, images and icons are cached for a year as immutable: **give a changed image a new file name**.
- There are flags hidden in this site. They aren't hard.
