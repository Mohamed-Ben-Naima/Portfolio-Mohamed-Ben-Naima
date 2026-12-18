// Local preview: the site with the rules of _headers and _redirects, and the real contact function sending to a fake
// mail server. No message leaves this machine. node tests/preview.mjs  ->  http://127.0.0.1:8765
import http from "node:http";
import tls from "node:tls";
import zlib from "node:zlib";
import { readFileSync } from "node:fs";
import { readFile } from "node:fs/promises";
import { extname, join, resolve, sep } from "node:path";
import { fileURLToPath } from "node:url";
import { cert, key } from "./cert.mjs";
const ROOT = resolve(fileURLToPath(new URL("..", import.meta.url)));
const PORT = +(process.env.PORT || 8765), SMTP = PORT + 1;

tls.createServer({ key, cert }, (s) => {
  let data = false, buf = ""; s.setEncoding("utf8"); s.on("error", () => {}); s.write("220 preview\r\n");
  s.on("data", (c) => {
    buf += c;
    for (;;) {
      const end = buf.indexOf(data ? "\r\n.\r\n" : "\r\n"); if (end < 0) return;
      const line = buf.slice(0, end); buf = buf.slice(end + (data ? 5 : 2));
      if (data) { data = false; console.log("contact message received (not sent anywhere)"); s.write("250 ok\r\n"); }
      else if (line.startsWith("EHLO")) s.write("250-preview\r\n250 AUTH PLAIN\r\n");
      else if (line.startsWith("AUTH")) s.write("235 ok\r\n");
      else if (line === "DATA") { data = true; s.write("354 go\r\n"); }
      else if (line === "QUIT") s.end("221 bye\r\n");
      else s.write("250 ok\r\n");
    }
  });
}).listen(SMTP, "localhost");
Object.assign(process.env, { SMTP_HOST: "localhost", SMTP_PORT: String(SMTP), GMAIL_USER: "me@example.com", GMAIL_APP_PASSWORD: "x" });
const { default: contact } = await import("../netlify/functions/contact.mjs");

const toRe = (p) => new RegExp("^" + p.split("*").map((x) => x.replace(/[.+?^${}()|[\]\\]/g, "\\$&")).join(".*") + "$");
const rules = []; // _headers: a path line, then indented "Name: value" lines
for (const l of readFileSync(join(ROOT, "_headers"), "utf8").split(/\r?\n/)) {
  if (!l.trim() || l.trim().startsWith("#")) continue;
  if (/^\s/.test(l)) { const i = l.indexOf(":"); rules.at(-1).h.push([l.slice(0, i).trim(), l.slice(i + 1).trim()]); }
  else rules.push({ re: toRe(l.trim()), h: [] });
}
const redirects = readFileSync(join(ROOT, "_redirects"), "utf8").split(/\r?\n/).filter((l) => l.trim() && !l.startsWith("#"))
  .map((l) => l.trim().split(/\s+/)).map(([from, to, code = "301"]) => ({ re: toRe(from), to, code: parseInt(code) }));
const TYPES = { ".html": "text/html; charset=utf-8", ".css": "text/css", ".js": "text/javascript", ".svg": "image/svg+xml", ".webp": "image/webp", ".woff2": "font/woff2", ".json": "application/json", ".png": "image/png", ".ico": "image/vnd.microsoft.icon", ".pdf": "application/pdf", ".webmanifest": "application/manifest+json", ".jpg": "image/jpeg", ".xml": "application/xml", ".txt": "text/plain; charset=utf-8" };

http.createServer(async (req, res) => {
  try {
    const url = new URL(req.url, `http://127.0.0.1:${PORT}`), at = decodeURIComponent(url.pathname);
    if (at === "/api/contact") {
      const chunks = []; for await (const c of req) chunks.push(c);
      const r = await contact(new Request(url, { method: req.method, headers: req.headers, body: chunks.length ? Buffer.concat(chunks) : undefined }), { ip: req.socket.remoteAddress });
      res.writeHead(r.status, Object.fromEntries(r.headers)); res.end(Buffer.from(await r.arrayBuffer())); return;
    }
    const headers = {}; // later rules win
    for (const r of rules) if (r.re.test(at)) for (const [k, v] of r.h) headers[k.toLowerCase()] = v;
    delete headers["strict-transport-security"]; // plain http here
    const rule = redirects.find((r) => r.re.test(at));
    if (rule && rule.code < 400) { res.writeHead(rule.code, { ...headers, location: rule.to }); res.end(); return; }
    let file = join(ROOT, at), status = 200; if (at.endsWith("/")) file = join(file, "index.html");
    let body = null;
    if (!rule && file.startsWith(ROOT + sep) && !/[\\/]\./.test(at.replace("/.well-known/", "/"))) body = await readFile(file).catch(() => null);
    if (!body) { status = 404; file = join(ROOT, "404.html"); body = await readFile(file); }
    headers["content-type"] ??= TYPES[extname(file)] || "application/octet-stream";
    headers["cache-control"] = "no-store";
    if (/text|json|xml|javascript/.test(headers["content-type"]) && /gzip/.test(req.headers["accept-encoding"] || "")) { headers["content-encoding"] = "gzip"; body = zlib.gzipSync(body); }
    res.writeHead(status, headers); res.end(body);
  } catch (e) { console.error(e); if (!res.headersSent) res.writeHead(500); res.end(); }
}).listen(PORT, "127.0.0.1", () => console.log(`preview on http://127.0.0.1:${PORT}/`));
