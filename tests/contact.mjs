// The contact function against a fake mail server: node tests/contact.mjs
import tls from "node:tls";
import { cert, key } from "./cert.mjs";
let received = null, authLine = null;
const srv = tls.createServer({ key, cert }, (s) => {
  s.setEncoding("utf8"); s.write("220 test ESMTP\r\n"); let data = false, buf = "";
  s.on("data", (c) => { buf += c; let i;
    while ((i = buf.indexOf("\r\n")) >= 0 || (data && buf.includes("\r\n.\r\n"))) {
      if (data) { const end = buf.indexOf("\r\n.\r\n"); if (end < 0) return; received = buf.slice(0, end); buf = buf.slice(end + 5); data = false; s.write("250 2.0.0 queued\r\n"); continue; }
      const line = buf.slice(0, i); buf = buf.slice(i + 2);
      if (/^EHLO/.test(line)) s.write("250-test\r\n250-AUTH PLAIN\r\n250 OK\r\n");
      else if (/^AUTH PLAIN/.test(line)) { authLine = line; s.write(Buffer.from(line.slice(11), "base64").toString().split("\0")[2] === "goodpass" ? "235 ok\r\n" : "535 5.7.8 bad credentials\r\n"); }
      else if (/^MAIL|^RCPT/.test(line)) s.write("250 ok\r\n");
      else if (line === "DATA") { data = true; s.write("354 go\r\n"); }
      else if (line === "QUIT") { s.end("221 bye\r\n"); }
    } });
});
await new Promise((r) => srv.listen(0, "localhost", r));
process.env.SMTP_HOST = "localhost"; process.env.SMTP_PORT = String(srv.address().port); process.env.GMAIL_USER = "me@example.com"; process.env.GMAIL_APP_PASSWORD = "good pass".replace(" ", "");
const { default: handler } = await import("../netlify/functions/contact.mjs");
const form = (o) => new URLSearchParams({ name: "Sami Recruiter", email: "sami@example.org", organisation: "Société Générale", topic: "PFE internship", language: "fr", message: "Bonjour Mohamed,\nNous avons un sujet DevSecOps.\n.leading dot line\nÀ bientôt ✓", "bot-field": "", t: String(Date.now() - 10000), ...o }).toString();
const req = (body, h = {}) => new Request("http://localhost/api/contact", { method: "POST", body, headers: { "content-type": "application/x-www-form-urlencoded", accept: "application/json", ...h } });
let fails = 0; const ok = (c, m) => { console.log((c ? "PASS " : "FAIL ") + m); if (!c) fails++; };
let r = await handler(req(form()), { ip: "1.1.1.1" }); ok(r.status === 200, "valid message accepted: " + r.status + " " + await r.text());
ok(received && /Subject: =\?UTF-8\?B\?/.test(received), "subject encoded as UTF-8");
const bodyB64 = received.split("\r\n\r\n")[1].replace(/\r\n/g, ""); const body = Buffer.from(bodyB64, "base64").toString();
ok(body.includes(".leading dot line") && body.includes("À bientôt ✓") && body.includes("Société Générale"), "body intact with accents and a leading dot");
ok(/Reply-To: "Sami Recruiter" <sami@example.org>/.test(received), "reply-to is the visitor");
received = null; r = await handler(req(form({ "bot-field": "spam" })), { ip: "2.2.2.2" }); ok(r.status === 200 && !received, "honeypot: fake success, nothing sent");
r = await handler(req(form({ t: String(Date.now() - 500) })), { ip: "2.2.2.3" }); ok(r.status === 200 && !received, "too-fast bot: fake success, nothing sent");
r = await handler(req(form({ email: "nope", message: "short" })), { ip: "3.3.3.3" }); const j = await r.json(); ok(r.status === 422 && j.fields.includes("email") && j.fields.includes("message"), "invalid fields reported: " + JSON.stringify(j));
r = await handler(req(form({ name: "Evil\r\nBcc: victim@x.com" })), { ip: "4.4.4.4" }); ok(r.status === 200 && !/\r\nBcc:/i.test(received), "header injection neutralised");
r = await handler(req(form(), { origin: "https://evil.example" }), { ip: "5.5.5.5" }); ok(r.status === 403, "foreign origin refused: " + r.status);
r = await handler(req(form(), { "content-type": "application/json" }), { ip: "5.5.5.6" }); ok(r.status === 415, "wrong content type refused");
r = await handler(req("x=" + "a".repeat(20000)), { ip: "5.5.5.7" }); ok(r.status === 413, "oversized body refused: " + r.status);
let last; for (let i = 0; i < 5; i++) last = await handler(req(form()), { ip: "6.6.6.6" }); ok(last.status === 429, "5th message in 10 min rate-limited: " + last.status);
r = await handler(req(form(), { accept: "text/html" }), { ip: "7.7.7.7" }); ok(r.status === 303 && r.headers.get("location") === "/fr/thanks/", "no-JS post redirects to thanks: " + r.headers.get("location"));
r = await handler(req(form({ email: "bad" }), { accept: "text/html" }), { ip: "7.7.7.8" }); ok(r.status === 303 && r.headers.get("location").includes("#contact"), "no-JS error redirects back: " + r.headers.get("location"));
process.env.GMAIL_APP_PASSWORD = "wrong"; r = await handler(req(form()), { ip: "8.8.8.8" }); ok(r.status === 502, "bad credentials surface as 502: " + r.status);
delete process.env.GMAIL_APP_PASSWORD; r = await handler(req(form()), { ip: "8.8.8.9" }); ok(r.status === 503, "missing config surfaces as 503");
srv.close(); console.log(fails ? fails + " FAILED" : "ALL PASS"); process.exit(fails ? 1 : 0);
