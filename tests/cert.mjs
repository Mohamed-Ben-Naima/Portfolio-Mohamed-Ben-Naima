// A throwaway certificate for the local mail server. Made on first use in tests/.cert/, which git ignores.
import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import tls from "node:tls";
const dir = fileURLToPath(new URL("./.cert/", import.meta.url));
if (!existsSync(dir + "cert.pem")) {
  mkdirSync(dir, { recursive: true });
  const git = "C:/Program Files/Git/mingw64/bin/openssl.exe";
  execFileSync(existsSync(git) ? git : "openssl", ["req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "3650", "-subj", "/CN=localhost",
    "-addext", "subjectAltName=DNS:localhost", "-keyout", dir + "key.pem", "-out", dir + "cert.pem"], { stdio: "pipe" });
}
export const key = readFileSync(dir + "key.pem"), cert = readFileSync(dir + "cert.pem");
// Trusted by this process only (Node 22.19 or later), so the mail client keeps verifying certificates.
tls.setDefaultCACertificates([...tls.getCACertificates("default"), cert.toString()]);
