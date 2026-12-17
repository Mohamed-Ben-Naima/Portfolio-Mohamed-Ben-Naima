// POST /api/contact: checks the portfolio's contact form and e-mails it to Mohamed through Gmail SMTP.
// Settings (Netlify environment variables, never in the repo):
//   GMAIL_USER          the Gmail address that sends and receives
//   GMAIL_APP_PASSWORD  a 16-character Google app password (needs 2-Step Verification)
//   CONTACT_TO          optional, another inbox to deliver to
import { buildMessage, mailbox, sendMail } from "../lib/smtp.mjs";

export const config = { path: "/api/contact", method: ["POST"] };

const TOPICS = new Set(["PFE internship", "Job", "Freelance", "Other"]);
const LIMITS = { name: [2, 120], email: [6, 160], organisation: [0, 160], message: [20, 4000] };
const EMAIL_RE = /^[^\s@<>"(),;:]+@[^\s@<>"(),;:]+\.[a-z]{2,}$/i;
const MAX_BODY = 16 * 1024;
const WINDOW_MS = 10 * 60 * 1000;
const PER_WINDOW = 4;
const hits = new Map(); // per warm instance; Gmail's own daily cap is the backstop

const env = (k) => (globalThis.Netlify?.env?.get(k) ?? process.env[k] ?? "").trim();

function reply(req, status, data, lang) {
  const wantsJson = (req.headers.get("accept") || "").includes("application/json");
  const base = { "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer" };
  if (wantsJson) return new Response(JSON.stringify(data), { status, headers: { ...base, "Content-Type": "application/json; charset=utf-8" } });
  // Without JavaScript the browser posted the form itself: send it to a real page.
  const root = lang === "fr" ? "/fr" : "";
  const to = data.ok ? `${root}/thanks/` : `${root}/?form=${encodeURIComponent(data.error || "error")}#contact`;
  return new Response(null, { status: 303, headers: { ...base, Location: to } });
}

function allowedOrigin(req) {
  const origin = req.headers.get("origin");
  if (!origin) return true; // some privacy tools strip it; the other checks still apply
  const site = env("URL");
  const own = [site, env("DEPLOY_PRIME_URL"), env("DEPLOY_URL")].filter(Boolean).map((u) => new URL(u).origin);
  if (own.includes(origin)) return true;
  try { return /^http:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/.test(origin) && !site; } catch { return false; }
}

function limited(ip) {
  const now = Date.now();
  const list = (hits.get(ip) || []).filter((t) => now - t < WINDOW_MS);
  list.push(now);
  hits.set(ip, list);
  if (hits.size > 5000) hits.clear();
  return list.length > PER_WINDOW;
}

export function validate(fields) {
  const v = {};
  for (const k of ["name", "email", "organisation", "message", "topic", "language", "bot-field", "t"]) {
    v[k] = String(fields.get(k) ?? "").trim();
  }
  // single-line fields: no control characters at all
  for (const k of ["name", "email", "organisation", "topic"]) v[k] = v[k].replace(/[\u0000-\u001f\u007f]+/g, " ");
  v.message = v.message.replace(/\r\n?/g, "\n").replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]/g, "");
  const errors = [];
  for (const [k, [min, max]] of Object.entries(LIMITS)) {
    if (v[k].length < min || v[k].length > max) errors.push(k);
  }
  if (!EMAIL_RE.test(v.email)) errors.push("email");
  if (!TOPICS.has(v.topic)) v.topic = "Other";
  v.language = v.language === "fr" ? "fr" : "en";
  return { v, errors: [...new Set(errors)] };
}

export default async (req, context) => {
  const ctype = req.headers.get("content-type") || "";
  if (!allowedOrigin(req)) return reply(req, 403, { ok: false, error: "origin" });
  if (!/^application\/x-www-form-urlencoded|^multipart\/form-data/.test(ctype)) return reply(req, 415, { ok: false, error: "type" });
  const len = Number(req.headers.get("content-length") || 0);
  if (len > MAX_BODY) return reply(req, 413, { ok: false, error: "size" });

  let form;
  try {
    const raw = await req.text();
    if (raw.length > MAX_BODY) return reply(req, 413, { ok: false, error: "size" });
    form = ctype.startsWith("multipart") ? await new Response(raw, { headers: { "content-type": ctype } }).formData() : new URLSearchParams(raw);
  } catch {
    return reply(req, 400, { ok: false, error: "parse" });
  }

  const { v, errors } = validate(form);
  const lang = v.language;

  // Bots: fill the hidden field, or post faster than a person can type. Pretend it worked.
  const elapsed = Date.now() - Number(v.t || 0);
  if (v["bot-field"] || (v.t && elapsed >= 0 && elapsed < 2500)) return reply(req, 200, { ok: true }, lang);
  if (errors.length) return reply(req, 422, { ok: false, error: "invalid", fields: errors }, lang);
  if (limited(context?.ip || req.headers.get("x-nf-client-connection-ip") || "unknown")) return reply(req, 429, { ok: false, error: "rate" }, lang);

  const user = env("GMAIL_USER");
  const pass = env("GMAIL_APP_PASSWORD").replace(/\s+/g, "");
  if (!user || !pass) {
    console.error("contact: GMAIL_USER or GMAIL_APP_PASSWORD is not set");
    return reply(req, 503, { ok: false, error: "config" }, lang);
  }
  const to = env("CONTACT_TO") || user;
  const where = [context?.geo?.city, context?.geo?.country?.name].filter(Boolean).join(", ");
  const text = [
    `${v.name} wrote through the portfolio contact form.`,
    "",
    `Topic:        ${v.topic}`,
    `Name:         ${v.name}`,
    `E-mail:       ${v.email}`,
    `Organisation: ${v.organisation || "(not given)"}`,
    `Page:         ${lang === "fr" ? "French" : "English"}${where ? ` · from ${where}` : ""}`,
    "",
    "-".repeat(60),
    v.message,
    "-".repeat(60),
    "",
    "Reply to this e-mail to answer them directly.",
  ].join("\n");

  try {
    const raw = buildMessage({
      from: mailbox("Portfolio contact", user),
      to: mailbox("Mohamed Ben Naima", to),
      replyTo: mailbox(v.name, v.email),
      subject: `Portfolio · ${v.topic} · ${v.name}${v.organisation ? ` (${v.organisation})` : ""}`,
      text,
      domain: user.split("@")[1] || "localhost",
    });
    await sendMail({ host: env("SMTP_HOST") || "smtp.gmail.com", port: Number(env("SMTP_PORT") || 465), user, pass, from: user, to, raw });
    return reply(req, 200, { ok: true }, lang);
  } catch (err) {
    console.error("contact: send failed:", err?.message);
    return reply(req, 502, { ok: false, error: "send" }, lang);
  }
};
