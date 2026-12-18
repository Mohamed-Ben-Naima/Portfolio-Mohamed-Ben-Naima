// Checks every interaction in a real browser against tests/preview.mjs, which enforces the production CSP.
// node tests/site.mjs [base URL] [part]   With no part, all three run at the same time.
// The "home" part submits the contact form: never point it at the live site.
import { spawn } from "node:child_process";
import { fileURLToPath } from "node:url";
import { open, sleep } from "./chrome.mjs";
const BASE = process.argv[2] || "http://127.0.0.1:8765";
const only = process.argv[3];
if (!only) {
  const runs = ["home", "layout", "pages"].map((part) => new Promise((done) => {
    let out = ""; const p = spawn(process.execPath, [fileURLToPath(import.meta.url), BASE, part]);
    p.stdout.on("data", (d) => (out += d)); p.stderr.on("data", (d) => (out += d));
    p.on("close", (code) => { console.log(`\n===== ${part}\n${out.trim()}`); done(code); });
  }));
  const bad = (await Promise.all(runs)).filter(Boolean).length;
  console.log(bad ? `\n${bad} PART(S) FAILED` : "\nALL PARTS PASS");
  process.exit(bad ? 1 : 0);
}
if (only === "home" && !/^https?:\/\/(127\.0\.0\.1|localhost)(:|\/|$)/.test(BASE)) throw new Error("The home part sends a contact message: local preview only");
const { send, ev, logs, close } = await open();
const VK = { Escape: 27, Enter: 13, "/": 191 }; const key = async (k, code, text) => { const v = VK[k] || 0; await send("Input.dispatchKeyEvent", { type: "keyDown", key: k, code, text, windowsVirtualKeyCode: v, nativeVirtualKeyCode: v }); await send("Input.dispatchKeyEvent", { type: "keyUp", key: k, code, windowsVirtualKeyCode: v, nativeVirtualKeyCode: v }); };
let fails = 0; const ok = (c, m) => { console.log((c ? "PASS " : "FAIL ") + m); if (!c) fails++; };
const PARTS = {
  async home() {
    for (const L of ["", "/fr"]) {
      const path = L + "/";
      console.log(`\n== ${path}`);
      await send("Page.navigate", { url: BASE + path }); await sleep(2000);
      ok(await ev("document.documentElement.classList.contains('js')"), "boot.js ran (js class)");
      ok(await ev("document.body.classList.contains('is-ready')"), "hero entrance ran");
      ok((await ev("[...document.images].filter(i=>i.getAttribute('src') && i.complete && i.naturalWidth===0 && i.loading!=='lazy').length")) === 0, "no broken eager images");
      ok(await ev("document.querySelector('.stage[data-s=ok]') !== null"), "pipeline console is animating");
      ok(await ev("(()=>{const c=document.querySelector('.bg-net');const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let n=0;for(let i=3;i<d.length;i+=4)if(d[i])n++;return n>200})()"), "background network draws");
      ok((await ev("document.querySelectorAll('#work .feat').length")) === 5, "5 featured projects on home");
      ok((await ev("[...document.querySelectorAll('#work .feat h3')].map(h=>h.textContent).join('|')")) === "MedLink|Hermes|Alfa ERP|Microtiss Confect ERP|Sentinel", "featured order: " + (await ev("[...document.querySelectorAll('#work .feat h3')].map(h=>h.textContent).join('|')")));
      ok(await ev("!!document.querySelector('#about .badge img') && document.querySelectorAll('#about .principles li').length===4"), "about section: badge + 4 habits");
      ok(await ev("[...document.querySelectorAll('.eyebrow b')].map(b=>b.textContent).join(',')==='// 01,// 02,// 03,// 04,// 05'"), "section numbers in order");
      ok((await ev("document.querySelectorAll('#journey .commit').length")) >= 7, "journey timeline has 7+ entries");
      ok(await ev("document.querySelector('#journey').textContent.includes('Tahar Sfar') && document.querySelector('#journey').textContent.includes('ISIMa') && document.querySelector('#journey').textContent.includes('ESPRIM')"), "Bac / ISIMa / ESPRIM present");
      // contact form: empty submit shows errors, valid submit posts
      await ev("document.querySelector('#contact').scrollIntoView()");
      await ev("document.querySelector('form.cform button[type=submit]').click()"); await sleep(300);
      ok(await ev("document.querySelector('#f-name').getAttribute('aria-invalid')==='true' && document.querySelector('#e-email').textContent.length>5"), "empty form shows field errors");
      await ev("(()=>{const f=document.querySelector('form.cform');f.elements.name.value='Test Recruiter';f.elements.email.value='qa@example.com';f.elements.message.value='Automated test message from the local e2e run, please ignore.';f.elements.message.dispatchEvent(new Event('input'));})()");
      ok((await ev("document.querySelector('#c-msg').textContent")).startsWith("61"), "character counter updates: " + (await ev("document.querySelector('#c-msg').textContent")));
      await sleep(2500);     await ev("document.querySelector('form.cform button[type=submit]').click()"); await sleep(800);
      ok(await ev("document.querySelector('.form-status').classList.contains('ok')"), "form posts and confirms: " + (await ev("document.querySelector('.form-status').textContent")));
      // command palette
      await ev("document.activeElement.blur()");
      await key("/", "Slash", "/"); await sleep(300);
      ok(await ev("document.getElementById('cmdk').open"), "'/' opens the command palette");
      await send("Input.insertText", { text: "sentinel" }); await sleep(150);
      ok((await ev("document.querySelectorAll('.cmdk-item').length")) >= 1, "palette finds projects from site data");
      await ev("document.querySelector('#cmdk input').value='';document.querySelector('#cmdk input').dispatchEvent(new Event('input'))");
      await send("Input.insertText", { text: "whoami" }); await sleep(150);
      await key("Enter", "Enter", "\r"); await sleep(200);
      ok((await ev("document.querySelector('.cmdk-out').textContent")).includes("mohamed"), "whoami prints output");
      await key("Escape", "Escape"); await sleep(200);
      ok(!(await ev("document.getElementById('cmdk').open")), "palette closes");
      ok(await ev("!!document.querySelector('script[type=\"application/ld+json\"]') && JSON.parse(document.querySelector('script[type=\"application/ld+json\"]').textContent) !== null"), "JSON-LD parses");
      // projects page
      await send("Page.navigate", { url: BASE + L + "/projects/" }); await sleep(1500);
      ok((await ev("document.querySelectorAll('.pgroup').length")) === 4, "projects page has 4 groups");
      ok((await ev("document.querySelectorAll('.pcard').length")) === 14, "13 project cards + coming soon: " + (await ev("document.querySelectorAll('.pcard').length")));
      ok(await ev("[...document.querySelectorAll('.pcard a[href]')].every(a=>a.getAttribute('href'))"), "every card has a link");
      // a project page + lightbox
      await send("Page.navigate", { url: BASE + L + "/projects/medlink/" }); await sleep(1500);
      ok(await ev("!!document.querySelector('.arch') && document.querySelectorAll('.modules li').length>=4"), "medlink page has architecture + modules");
      ok(await ev("!!document.querySelector('a[href=\"https://med-l.ink\"], a[href=\"https://med-l.ink/\"]')"), "medlink live link present");
      await ev("document.querySelector('.gallery a[data-zoom]').click()"); await sleep(500);
      ok(await ev("document.getElementById('lightbox').open && document.querySelector('#lightbox img').naturalWidth>0"), "lightbox opens with image");
      await key("Escape", "Escape"); await sleep(300);
      ok(!(await ev("document.getElementById('lightbox').open")), "lightbox closes");
    }
  },
  async layout() {
    // CV shelf and preview window
    await send("Page.navigate", { url: BASE + "/" }); await sleep(1500);
    ok((await ev("document.querySelectorAll('.cv-shelf .cv-card').length")) === 6, "CV shelf has 6 cards");
    await ev("document.querySelector('.cv-shelf').scrollIntoView({block:'center'})"); await sleep(1500);
    ok(await ev("[...document.querySelectorAll('.cv-card img')].every(i=>i.complete && i.naturalWidth>0)"), "CV thumbnails load: " + await ev("[...document.querySelectorAll('.cv-card img')].map(i=>i.naturalWidth).join(',')"));
    await ev("document.querySelector('.cv-card[data-cv=cloud]').click()"); await sleep(900);
    ok(await ev("document.getElementById('cvd').open"), "CV preview opens");
    ok(await ev("document.querySelector('[data-cvd-pages] img').naturalWidth===900"), "CV page image loads");
    ok(await ev("document.querySelector('[data-cvd-dl]').getAttribute('href').endsWith('CV-Cloud-EN.pdf')"), "download points at the Cloud PDF");
    await ev("document.querySelector('[data-cv-tab=fr]').click()"); await sleep(900);
    ok((await ev("document.querySelectorAll('[data-cvd-pages] img').length")) === 2 && await ev("document.querySelector('[data-cvd-dl]').getAttribute('href').endsWith('CV-FR.pdf')"), "switching to the French CV shows 2 pages");
    await key("Escape", "Escape"); await sleep(400);
    ok(!(await ev("document.getElementById('cvd').open")) && !(await ev("document.documentElement.classList.contains('has-dialog')")), "CV preview closes and unlocks scroll");
    await ev("document.querySelector('.cv-pick button').click()"); await sleep(200);
    await ev("document.querySelector('.cv-menu a[data-cv=devsecops]').click()"); await sleep(700);
    ok(await ev("document.getElementById('cvd').open && document.querySelector('[aria-pressed=true]').dataset.cvTab==='devsecops'"), "hero CV menu opens the DevSecOps preview");
    await key("Escape", "Escape"); await sleep(300);
    // writeup extras
    await send("Page.navigate", { url: BASE + "/writeups/silent-siem/" }); await sleep(1200);
    ok((await ev("document.querySelectorAll('.toc a').length")) === 5 && await ev("[...document.querySelectorAll('.toc a')].every(a=>document.getElementById(a.hash.slice(1)))"), "table of contents links to 5 headings");
    ok((await ev("document.querySelectorAll('pre.term .term-copy').length")) === 2, "copy buttons on both command blocks");
    ok(await ev("fetch('/speculation-rules.json').then(r=>r.headers.get('content-type'))") === "application/speculationrules+json", "speculation rules served with the right type");
    // certificates: every document loads, opens large, and the verify links go to the two issuers that publish records
    await send("Page.navigate", { url: BASE + "/certificates/" }); await sleep(1000);
    ok(await ev("Promise.all([...document.querySelectorAll('.cert-doc')].map(a=>Promise.all([a.href,a.firstElementChild.src].map(u=>fetch(u).then(r=>r.ok))))).then(r=>r.length===14 && r.flat().every(Boolean))"), "14 certificate documents are served, small and large");
    ok(await ev("(()=>{const l=[...document.querySelectorAll('.cert-check')].map(a=>new URL(a.href).hostname);return l.length===5 && l.every(h=>['courses.redteamleaders.com','learn.nvidia.com'].includes(h))})()"), "5 verify links point at the issuers");
    await ev("document.querySelector('.cert-doc').click()"); await sleep(700);
    ok(await ev("!!document.querySelector('dialog[open] img') && document.querySelector('dialog[open] img').src.includes('/certs/cllmsp-1200')"), "a certificate opens in the lightbox");
    await key("Escape", "Escape"); await sleep(300);
    // mobile-first: nothing wider than the screen
    for (const w of [390, 320]) {
      await send("Emulation.setDeviceMetricsOverride", { width: w, height: 800, deviceScaleFactor: 2, mobile: true });
      for (const p of ["/", "/fr/", "/projects/", "/writeups/", "/writeups/tokens-out-of-the-browser/", "/projects/medlink/", "/certificates/", "/fr/certificates/"]) {
        await send("Page.navigate", { url: BASE + p }); await sleep(900);
        const sw = await ev("document.documentElement.scrollWidth");
        ok(sw <= w, `${w}px ${p}: no sideways scroll (${sw})`);
      }
      await send("Page.navigate", { url: BASE + "/" }); await sleep(900);
      await ev("document.querySelector('.cv-card[data-cv=network]').click()"); await sleep(800);
      ok(await ev("(()=>{const r=document.getElementById('cvd').getBoundingClientRect();return Math.round(r.width)===innerWidth && Math.round(r.height)===innerHeight})()"), `${w}px: CV preview is a full-screen sheet`);
      ok(await ev("(()=>{const f=document.querySelector('.cvd-foot').getBoundingClientRect();return f.bottom<=innerHeight+1})()"), `${w}px: download button stays on screen`);
      await key("Escape", "Escape"); await sleep(300);
    }
    await send("Emulation.clearDeviceMetricsOverride");
  },
  async pages() {
    // every generated page loads with no CSP errors
    const pages = [...(await (await fetch(BASE + "/sitemap.xml")).text()).matchAll(/<loc>https?:\/\/[^/]+([^<]*)/g)].map((m) => m[1]).concat("/thanks/", "/fr/thanks/", "/404.html");
      ok(pages.length >= 41, "sitemap lists every page: " + pages.length);
    for (const p of pages) { await send("Page.navigate", { url: BASE + p }); await sleep(700); const b = await ev("[...document.images].filter(i=>i.getAttribute('src') && i.complete && i.naturalWidth===0 && i.loading!=='lazy').length"); if (b) ok(false, p + " broken images: " + b); }
    ok(true, "visited " + pages.length + " project/extra pages");
    // the page still shows when site.js never arrives
    logs.push = () => 0;
    await send("Network.enable"); await send("Network.setBlockedURLs", { urls: ["*site.js*"] });
    await send("Page.navigate", { url: BASE + "/" }); await sleep(4500);
    ok(await ev("!document.body.classList.contains('is-ready') && [...document.querySelectorAll('[data-enter]')].every(e=>getComputedStyle(e).opacity==='1')"), "content shows without site.js");
    for (const [u, t] of [["/favicon.ico", "image/vnd.microsoft.icon"], ["/feed.xml", "application/atom+xml"], ["/fr/feed.xml", "application/atom+xml"]]) {
      const r = await fetch(BASE + u); ok(r.status === 200 && r.headers.get("content-type").startsWith(t), `${u}: ${r.status} ${r.headers.get("content-type")}`);
    }
    for (const u of ["/README.md", "/tools/build.py", "/src/layout.html", "/tests/site.mjs", "/netlify/functions/contact.mjs"]) {
      const r = await fetch(BASE + u); ok(r.status === 404, `${u} is not served: ${r.status}`);
    }
  },
};
let errors = [];
try {
  if (!PARTS[only]) throw new Error("Unknown part: " + only);
  await PARTS[only]();
  errors = [...logs];
} finally { await close(); }
console.log("console/CSP errors:", errors.length ? errors : "none");
if (errors.length) fails++;
console.log(fails ? `${fails} FAILED` : "ALL PASS");
process.exit(fails ? 1 : 0);
