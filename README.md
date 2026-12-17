# Mohamed Ben Naima — portfolio

Live: <https://mohamed-ben-naima.netlify.app/> · Français : <https://mohamed-ben-naima.netlify.app/fr/>

A static, two-language site with no framework, no tracker and no third-party request. Netlify deploys `main` as is;
there is no build step on Netlify.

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
   (`live`, `deploy`, `done`, `build`), `stack`, `link: live|Label|URL` or `link: repo|Label|URL`.
2. Put screenshots in `assets/img/projects/<slug>/`, list them in `manifest.json`, and use them with
   `<x-shot src="<slug>/<key>" label="…" alt="…">`.
3. Run the build. The page, its card, its place in the command palette and the sitemap all follow.

## Layout

| Path | What |
|---|---|
| `src/layout.html` | The shell every page shares: head, header, background, footer, dialogs |
| `src/pages/` | Home, all projects, thank-you page, 404 |
| `src/projects/` | One file per project: meta block plus the case study body |
| `tools/build.py` | The generator (Python 3, standard library only) |
| `netlify/` | The contact form's function and its SMTP client |
| `projects/` · `fr/` · `thanks/` · `index.html` · `404.html` | Generated pages |
| `assets/css/site.css` · `assets/js/site.js` | All styles and behaviour; `boot.js` only adds the `js` class before paint |
| `assets/img/projects/` | Project screenshots (WebP, two widths each) and `manifest.json` |
| `assets/icons/` | Tool logos, CC0 (SVG Logos) or Simple Icons, used nominatively |
| `assets/fonts/` | Geist, Geist Mono, Instrument Serif italic (SIL OFL), self-hosted |
| `assets/cv/` | CV PDFs, English and French |
| `_headers` | CSP, HSTS, framing, permissions and cache rules |
| `robots.txt` · `sitemap.xml` · `site.webmanifest` · `.well-known/security.txt` | The rest of a proper site |
| `oldest_version/` | The first design, archived (`noindex`). The CSP blocks its inline styles, so it no longer renders as it did |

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
