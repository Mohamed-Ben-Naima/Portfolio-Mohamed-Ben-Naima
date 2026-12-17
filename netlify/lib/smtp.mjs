// A small SMTP client with no dependencies: implicit TLS (port 465), AUTH PLAIN, one message.
// It does exactly what the contact form needs and nothing else, so there is little to audit.
import tls from "node:tls";
import { randomUUID } from "node:crypto";

const CRLF = "\r\n";

/** RFC 2047 encoded-word, so names and subjects in any language survive mail headers. */
export function encodeWord(text) {
  const clean = String(text).replace(/[\r\n]+/g, " ").trim();
  return /^[\x20-\x7e]*$/.test(clean) ? clean : `=?UTF-8?B?${Buffer.from(clean, "utf8").toString("base64")}?=`;
}

/** "Name" <address>, with the display name encoded and quoted. */
export function mailbox(name, address) {
  const n = encodeWord(name || "").replace(/["\\]/g, "");
  return n ? `"${n}" <${address}>` : `<${address}>`;
}

/** Base64 body in 76-character lines: no dot-stuffing or line-length rules to get wrong. */
function body64(text) {
  return Buffer.from(text.replace(/\r?\n/g, CRLF), "utf8").toString("base64").replace(/.{1,76}/g, (l) => l + CRLF);
}

export function buildMessage({ from, to, replyTo, subject, text, domain }) {
  const headers = [
    `From: ${from}`,
    `To: ${to}`,
    replyTo ? `Reply-To: ${replyTo}` : null,
    `Subject: ${encodeWord(subject)}`,
    `Date: ${new Date().toUTCString().replace("GMT", "+0000")}`,
    `Message-ID: <${randomUUID()}@${domain}>`,
    "MIME-Version: 1.0",
    "Content-Type: text/plain; charset=UTF-8",
    "Content-Transfer-Encoding: base64",
    "X-Mailer: portfolio-contact",
  ].filter(Boolean);
  return headers.join(CRLF) + CRLF + CRLF + body64(text);
}

/**
 * Sends one message. Resolves when the server accepts it, rejects with the server's reply otherwise.
 * opts: { host, port, user, pass, from, to, raw, timeoutMs }
 */
export function sendMail({ host, port = 465, user, pass, from, to, raw, timeoutMs = 15000 }) {
  return new Promise((resolve, reject) => {
    const socket = tls.connect({ host, port, servername: host, minVersion: "TLSv1.2" });
    let buffer = "";
    let waiting = null;
    const fail = (err) => { socket.destroy(); reject(err instanceof Error ? err : new Error(String(err))); };
    socket.setTimeout(timeoutMs, () => fail(new Error("SMTP timeout")));
    socket.on("error", fail);
    socket.setEncoding("utf8");
    socket.on("data", (chunk) => {
      buffer += chunk;
      // A reply is complete when a line has "NNN " (a space after the code), possibly after "NNN-" lines.
      const lines = buffer.split(CRLF);
      for (let i = 0; i < lines.length - 1; i++) {
        if (/^\d{3} /.test(lines[i])) {
          const reply = lines.slice(0, i + 1).join("\n");
          buffer = lines.slice(i + 1).join(CRLF);
          const w = waiting; waiting = null;
          if (w) w(reply);
          return;
        }
      }
    });
    const expect = (code) => new Promise((ok, no) => {
      waiting = (reply) => (reply.startsWith(String(code)) ? ok(reply) : no(new Error(`SMTP ${reply.split("\n").pop()}`)));
    });
    const cmd = (line, code) => { const p = expect(code); socket.write(line + CRLF); return p; };

    (async () => {
      await expect(220);
      await cmd(`EHLO ${from.split("@")[1] || "localhost"}`, 250);
      await cmd(`AUTH PLAIN ${Buffer.from(`\0${user}\0${pass}`, "utf8").toString("base64")}`, 235);
      await cmd(`MAIL FROM:<${from}>`, 250);
      await cmd(`RCPT TO:<${to}>`, 250);
      await cmd("DATA", 354);
      await cmd(raw + CRLF + ".", 250);
      socket.end("QUIT" + CRLF);
      resolve();
    })().catch(fail);
  });
}
