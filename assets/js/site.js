/* Mohamed Ben Naima · portfolio behaviour.
   No framework, no innerHTML (the CSP requires Trusted Types), nothing that waits for a third party. */
(() => {
  "use strict";
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const root = document.documentElement;
  const lang = root.lang === "fr" ? "fr" : "en";
  const base = lang === "fr" ? "/fr" : "";
  const T = (en, fr) => (lang === "fr" ? fr : en);
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  const finePointer = matchMedia("(hover: hover) and (pointer: fine)");
  const EMAIL = "medbennaima2021@gmail.com";

  /* ---------- entrance: once per page ---------- */
  requestAnimationFrame(() => requestAnimationFrame(() => document.body.classList.add("is-ready")));

  /* ---------- toast ---------- */
  const toast = $(".toast");
  let toastTimer;
  function say(msg) {
    if (!toast) return;
    toast.textContent = msg;
    toast.classList.add("is-on");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toast.classList.remove("is-on"), 2400);
  }

  /* ---------- header: scrolled state + reading progress ---------- */
  const header = $(".header");
  const progress = $(".progress");
  let ticking = false;
  function onScroll() {
    ticking = false;
    const y = scrollY;
    header?.classList.toggle("is-scrolled", y > 8);
    const max = root.scrollHeight - innerHeight;
    progress?.style.setProperty("--p", max > 0 ? Math.min(1, y / max).toFixed(4) : 0);
  }
  addEventListener("scroll", () => { if (!ticking) { ticking = true; requestAnimationFrame(onScroll); } }, { passive: true });
  onScroll();

  /* ---------- nav: section spy on the home page + mobile menu ---------- */
  const nav = $("#nav");
  const menuBtn = $(".menu-btn");
  const here = location.pathname.replace(/index\.html$/, "");
  const hashLinks = $$("#nav a").filter((a) => {
    const u = new URL(a.href, location.href);
    return u.hash && u.pathname === here;
  });
  if (hashLinks.length) {
    const spy = new IntersectionObserver((entries) => {
      entries.forEach((e) => {
        if (!e.isIntersecting) return;
        hashLinks.forEach((a) => a.setAttribute("aria-current", new URL(a.href).hash === "#" + e.target.id ? "true" : "false"));
      });
    }, { rootMargin: "-45% 0px -50% 0px" });
    hashLinks.forEach((a) => { const s = document.getElementById(new URL(a.href).hash.slice(1)); if (s) spy.observe(s); });
  }
  function setMenu(open) {
    if (!menuBtn || !nav) return;
    menuBtn.setAttribute("aria-expanded", String(open));
    menuBtn.setAttribute("aria-label", open ? T("Close menu", "Fermer le menu") : T("Open menu", "Ouvrir le menu"));
    nav.classList.toggle("is-open", open);
    root.classList.toggle("has-dialog", open);
  }
  menuBtn?.addEventListener("click", () => setMenu(menuBtn.getAttribute("aria-expanded") !== "true"));
  $$("#nav a").forEach((a) => a.addEventListener("click", () => setMenu(false)));
  addEventListener("keydown", (e) => { if (e.key === "Escape" && nav?.classList.contains("is-open")) { setMenu(false); menuBtn.focus(); } });
  matchMedia("(min-width: 861px)").addEventListener("change", (m) => { if (m.matches) setMenu(false); });

  /* ---------- CV picker ---------- */
  $$(".cv-pick").forEach((pick) => {
    const btn = $("button", pick);
    const close = () => { pick.classList.remove("is-open"); btn.setAttribute("aria-expanded", "false"); };
    btn.addEventListener("click", () => {
      const open = !pick.classList.contains("is-open");
      pick.classList.toggle("is-open", open);
      btn.setAttribute("aria-expanded", String(open));
      if (open) $("a", pick)?.focus();
    });
    pick.addEventListener("keydown", (e) => { if (e.key === "Escape") { close(); btn.focus(); } });
    document.addEventListener("click", (e) => { if (!pick.contains(e.target)) close(); });
    pick.addEventListener("focusout", (e) => { if (!pick.contains(e.relatedTarget)) close(); });
  });

  /* ---------- background: a quiet network of nodes and packets ----------
     Blue dots are hosts, green squares are services, amber squares are firewalls.
     Most packets get through (green, blue); some die at a firewall (red, with a flash). */
  const canvas = $(".bg-net");
  const bg = $(".bg");
  if (canvas && canvas.getContext) {
    const ctx = canvas.getContext("2d");
    const DPR = Math.min(1.5, devicePixelRatio || 1);
    const C = { pass: "70,216,140", cloud: "98,182,255", alert: "255,122,110", warn: "242,187,75" };
    const LINK = 150;
    let W = 0, H = 0, nodes = [], packets = [], links = [], last = 0, spawnAt = 0, running = false;
    const mouse = { x: -9999, y: -9999 };

    function build() {
      W = innerWidth; H = innerHeight;
      canvas.width = Math.round(W * DPR); canvas.height = Math.round(H * DPR);
      ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
      const n = Math.max(22, Math.min(72, Math.round((W * H) / 24000)));
      nodes = Array.from({ length: n }, (_, i) => ({
        x: Math.random() * W, y: Math.random() * H,
        vx: (Math.random() - .5) * .16, vy: (Math.random() - .5) * .16,
        r: Math.random() * 1.1 + .7, flash: 0,
        kind: i % 11 === 0 ? "fw" : i % 7 === 0 ? "svc" : "host",
      }));
      packets = [];
    }
    function computeLinks() {
      links = [];
      for (let i = 0; i < nodes.length; i++) {
        for (let j = i + 1; j < nodes.length; j++) {
          const a = nodes[i], b = nodes[j], d = Math.hypot(a.x - b.x, a.y - b.y);
          if (d < LINK) links.push([a, b, d]);
        }
      }
    }
    function spawn() {
      if (!links.length || packets.length > 9) return;
      const [a, b] = links[(Math.random() * links.length) | 0];
      const fwd = Math.random() < .5;
      const to = fwd ? b : a;
      const blocked = to.kind === "fw" && Math.random() < .7;
      packets.push({ from: fwd ? a : b, to, t: 0, speed: .006 + Math.random() * .006, color: blocked ? C.alert : Math.random() < .7 ? C.pass : C.cloud, blocked, done: false });
    }
    function draw(animate) {
      ctx.clearRect(0, 0, W, H);
      computeLinks();
      for (const [a, b, d] of links) {
        const near = Math.min(Math.hypot(a.x - mouse.x, a.y - mouse.y), Math.hypot(b.x - mouse.x, b.y - mouse.y));
        const boost = near < 180 ? (1 - near / 180) * .22 : 0;
        ctx.strokeStyle = `rgba(${C.cloud},${(1 - d / LINK) * .14 + boost})`;
        ctx.lineWidth = 1;
        ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke();
      }
      for (const p of nodes) {
        const near = Math.hypot(p.x - mouse.x, p.y - mouse.y);
        const lit = near < 180 ? 1 - near / 180 : 0;
        if (p.kind === "host") {
          ctx.fillStyle = `rgba(${C.cloud},${.35 + lit * .55})`;
          ctx.beginPath(); ctx.arc(p.x, p.y, p.r + lit, 0, Math.PI * 2); ctx.fill();
        } else {
          const c = p.kind === "fw" ? C.warn : C.pass;
          const s = 3.2 + lit * 1.5;
          ctx.strokeStyle = `rgba(${c},${.45 + lit * .5})`;
          ctx.lineWidth = 1;
          ctx.strokeRect(p.x - s, p.y - s, s * 2, s * 2);
          if (p.flash > 0) {
            ctx.strokeStyle = `rgba(${C.alert},${p.flash})`;
            ctx.beginPath(); ctx.arc(p.x, p.y, 14 - p.flash * 8, 0, Math.PI * 2); ctx.stroke();
          }
        }
      }
      if (mouse.x > -1) {
        for (const p of nodes) {
          const d = Math.hypot(p.x - mouse.x, p.y - mouse.y);
          if (d < 140) {
            ctx.strokeStyle = `rgba(${C.pass},${(1 - d / 140) * .16})`;
            ctx.beginPath(); ctx.moveTo(p.x, p.y); ctx.lineTo(mouse.x, mouse.y); ctx.stroke();
          }
        }
      }
      if (!animate) return;
      for (const k of packets) {
        const t = Math.min(k.t, k.blocked ? .72 : 1);
        const x = k.from.x + (k.to.x - k.from.x) * t, y = k.from.y + (k.to.y - k.from.y) * t;
        ctx.fillStyle = `rgba(${k.color},.95)`;
        ctx.shadowColor = `rgba(${k.color},.9)`; ctx.shadowBlur = 8;
        ctx.beginPath(); ctx.arc(x, y, 1.8, 0, Math.PI * 2); ctx.fill();
        ctx.shadowBlur = 0;
      }
    }
    function step(now) {
      if (!running) return;
      requestAnimationFrame(step);
      if (now - last < 33) return; // about 30 frames a second is plenty for a background
      last = now;
      for (const p of nodes) {
        p.x += p.vx; p.y += p.vy;
        if (p.x < -20) p.x = W + 20; else if (p.x > W + 20) p.x = -20;
        if (p.y < -20) p.y = H + 20; else if (p.y > H + 20) p.y = -20;
        if (p.flash > 0) p.flash = Math.max(0, p.flash - .04);
      }
      if (now > spawnAt) { spawn(); spawnAt = now + 380 + Math.random() * 520; }
      packets = packets.filter((k) => {
        k.t += k.speed;
        if (k.blocked && k.t >= .72 && !k.done) { k.done = true; k.to.flash = 1; }
        return k.t < (k.blocked ? 1.05 : 1);
      });
      draw(true);
    }
    const light = navigator.connection?.saveData || (navigator.hardwareConcurrency || 8) <= 2;
    function start() { if (running || reduced.matches || light || document.hidden) return; running = true; requestAnimationFrame(step); }
    function stop() { running = false; }
    // Start after the first screen has painted: the network is decoration, so it never competes with content.
    const boot = () => { build(); draw(false); canvas.classList.add("is-on"); start(); };
    if ("requestIdleCallback" in window) requestIdleCallback(boot, { timeout: 1500 }); else setTimeout(boot, 400);
    let rt;
    addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(() => { build(); draw(false); }, 150); });
    document.addEventListener("visibilitychange", () => (document.hidden ? stop() : start()));
    reduced.addEventListener("change", () => { if (reduced.matches) { stop(); draw(false); } else start(); });
    if (finePointer.matches) {
      let queued = false;
      addEventListener("pointermove", (e) => {
        mouse.x = e.clientX; mouse.y = e.clientY;
        if (queued) return;
        queued = true;
        requestAnimationFrame(() => {
          queued = false;
          bg?.style.setProperty("--cx", mouse.x + "px");
          bg?.style.setProperty("--cy", mouse.y + "px");
          if (!running) draw(false);
        });
      }, { passive: true });
      document.addEventListener("pointerleave", () => { mouse.x = mouse.y = -9999; });
    }
  }

  /* ---------- typed prompt and scrambled labels ---------- */
  const typed = $("[data-type]");
  if (typed && !reduced.matches) {
    const text = typed.dataset.type;
    typed.textContent = "";
    let i = 0;
    const tick = () => { typed.textContent = text.slice(0, ++i); if (i < text.length) setTimeout(tick, 70 + Math.random() * 60); };
    setTimeout(tick, 450);
  }
  const GLYPHS = "!<>-_\\/[]{}=+*^?#01";
  function scramble(el) {
    const node = Array.from(el.childNodes).reverse().find((n) => n.nodeType === 3 && n.textContent.trim());
    if (!node) return;
    const final = node.textContent;
    const t0 = performance.now(), dur = 650;
    const frame = (now) => {
      const k = Math.min(1, (now - t0) / dur);
      const keep = Math.floor(final.length * k);
      node.textContent = final.slice(0, keep) + Array.from(final.slice(keep), (c) => (c === " " ? " " : GLYPHS[(Math.random() * GLYPHS.length) | 0])).join("");
      if (k < 1) requestAnimationFrame(frame); else node.textContent = final;
    };
    requestAnimationFrame(frame);
  }
  if (!reduced.matches) {
    const sio = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) { scramble(e.target); sio.unobserve(e.target); } }), { threshold: .8 });
    $$("[data-scramble]").forEach((el) => sio.observe(el));
  }

  /* ---------- hero pipeline console ---------- */
  const consoleEl = $(".console .stages") ? $(".console") : null;
  if (consoleEl) {
    const stages = $$(".stage", consoleEl);
    const state = $(".run-state", consoleEl);
    const stateText = $(".run-state span", consoleEl);
    const elapsed = $("[data-elapsed]", consoleEl);
    const pauseBtn = $(".console-pause", consoleEl);
    let i = -1, timer = null, paused = false, visible = true;
    const total = stages.reduce((a, s) => a + (+s.dataset.dur || 0), 0);
    const fmt = (sec) => `${Math.floor(sec / 60)}m ${String(sec % 60).padStart(2, "0")}s`;
    const finish = () => {
      stages.forEach((s) => (s.dataset.s = "ok"));
      state.dataset.state = "pass";
      stateText.textContent = T("passed", "réussi");
      if (elapsed) elapsed.textContent = fmt(total);
    };
    const reset = () => {
      stages.forEach((s) => (s.dataset.s = "wait"));
      state.dataset.state = "run";
      stateText.textContent = T("running", "en cours");
      i = -1;
      if (elapsed) elapsed.textContent = "0m 00s";
    };
    const step = () => {
      timer = null;
      if (paused || !visible) return;
      if (i >= 0 && stages[i]) stages[i].dataset.s = "ok";
      i++;
      if (elapsed) elapsed.textContent = fmt(stages.slice(0, i).reduce((a, s) => a + (+s.dataset.dur || 0), 0));
      if (i < stages.length) {
        stages[i].dataset.s = "run";
        timer = setTimeout(step, Math.min(1500, 380 + (+stages[i].dataset.dur || 0) * 8));
      } else {
        finish();
        timer = setTimeout(() => { reset(); step(); }, 4200);
      }
    };
    const start = () => { if (!timer && !paused && visible) timer = setTimeout(step, 500); };
    const stop = () => { clearTimeout(timer); timer = null; };
    if (reduced.matches) { finish(); pauseBtn?.setAttribute("hidden", ""); }
    else {
      reset();
      new IntersectionObserver(([e]) => { visible = e.isIntersecting; visible ? start() : stop(); }).observe(consoleEl);
      pauseBtn?.addEventListener("click", () => {
        paused = !paused;
        pauseBtn.setAttribute("aria-pressed", String(paused));
        pauseBtn.setAttribute("aria-label", paused ? T("Play the pipeline animation", "Relancer l'animation") : T("Pause the pipeline animation", "Mettre l'animation en pause"));
        $(".i-pause", pauseBtn).toggleAttribute("hidden", paused);
        $(".i-play", pauseBtn).toggleAttribute("hidden", !paused);
        paused ? stop() : start();
      });
    }
  }

  /* ---------- pointer spotlight on cards ---------- */
  if (finePointer.matches) {
    $$(".feat, .pcard, .badge").forEach((el) => {
      el.addEventListener("pointermove", (e) => {
        const r = el.getBoundingClientRect();
        el.style.setProperty("--mx", `${e.clientX - r.left}px`);
        el.style.setProperty("--my", `${e.clientY - r.top}px`);
      });
    });
  }

  /* ---------- the badge scans once when it comes into view ---------- */
  const badge = $(".badge");
  if (badge && !reduced.matches) {
    const bio = new IntersectionObserver(([e]) => { if (e.isIntersecting) { badge.classList.add("is-scanned"); bio.disconnect(); } }, { threshold: .6 });
    bio.observe(badge);
  }

  /* ---------- lightbox for screenshots ---------- */
  const lb = $("#lightbox");
  if (lb) {
    const img = $("img", lb), cap = $(".lb-cap", lb);
    let opener = null;
    document.addEventListener("click", (e) => {
      const a = e.target.closest("a[data-zoom]");
      if (!a || e.metaKey || e.ctrlKey || e.shiftKey) return;
      e.preventDefault();
      opener = a;
      const inner = $("img", a);
      img.src = a.getAttribute("href");
      img.alt = inner?.alt || "";
      cap.textContent = inner?.alt || "";
      lb.showModal();
      root.classList.add("has-dialog");
    });
    $(".lb-close", lb).addEventListener("click", () => lb.close());
    lb.addEventListener("click", (e) => { if (e.target === lb || e.target === img) lb.close(); });
    lb.addEventListener("close", () => { root.classList.remove("has-dialog"); opener?.focus(); });
  }

  /* ---------- CV preview: every CV link opens the pages first, the PDF is one click away ---------- */
  const cvd = $("#cvd");
  if (cvd) {
    const tabs = $$("[data-cv-tab]", cvd), pagesBox = $("[data-cvd-pages]", cvd);
    const dl = $("[data-cvd-dl]", cvd), open = $("[data-cvd-open]", cvd);
    let cvOpener = null;
    function showCv(key) {
      const tab = tabs.find((t) => t.dataset.cvTab === key) || tabs[0];
      tabs.forEach((t) => t.setAttribute("aria-pressed", String(t === tab)));
      const title = tab.dataset.title, pdf = tab.dataset.pdf, n = +tab.dataset.pages || 1;
      $("[data-cvd-title]", cvd).textContent = title + " · " + tab.dataset.lang;
      $("[data-cvd-file]", cvd).textContent = pdf.split("/").pop();
      dl.href = pdf; open.href = pdf;
      const imgs = [];
      for (let i = 1; i <= n; i++) {
        const img = document.createElement("img");
        img.src = "/assets/img/cv/" + tab.dataset.cvTab + "-" + i + ".webp?v=" + tab.dataset.v;
        img.width = 900; img.height = 1273; img.decoding = "async";
        if (i > 1) img.loading = "lazy";
        img.alt = title + ", " + T("page ", "page ") + i + "/" + n;
        imgs.push(img);
      }
      pagesBox.replaceChildren(...imgs);
      pagesBox.scrollTop = 0;
      tab.scrollIntoView({ block: "nearest", inline: "nearest" });
    }
    document.addEventListener("click", (e) => {
      const a = e.target.closest("a[data-cv]");
      if (!a || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      e.preventDefault();
      cvOpener = a;
      $$(".cv-pick.is-open").forEach((pk) => { pk.classList.remove("is-open"); $("button", pk)?.setAttribute("aria-expanded", "false"); });
      showCv(a.dataset.cv);
      cvd.showModal();
      root.classList.add("has-dialog");
      $("[aria-pressed=true]", cvd)?.focus();
    });
    tabs.forEach((t) => t.addEventListener("click", () => showCv(t.dataset.cvTab)));
    $(".cvd-close", cvd).addEventListener("click", () => cvd.close());
    cvd.addEventListener("click", (e) => { if (e.target === cvd) cvd.close(); });
    cvd.addEventListener("close", () => { root.classList.remove("has-dialog"); cvOpener?.focus(); });
  }

  /* ---------- copy buttons on command blocks ---------- */
  $$("pre.term").forEach((pre) => {
    const b = document.createElement("button");
    b.type = "button"; b.className = "term-copy";
    b.textContent = T("Copy", "Copier");
    b.setAttribute("aria-label", T("Copy these commands", "Copier ces commandes"));
    b.addEventListener("click", async () => {
      const text = $("code", pre).innerText.split("\n").map((l) => l.replace(/\s+#.*$/, "").replace(/^#.*$/, "")).filter((l) => l.trim()).join("\n");
      try { await navigator.clipboard.writeText(text); b.textContent = T("Copied", "Copié"); say(T("Commands copied", "Commandes copiées")); }
      catch { b.textContent = T("Select and copy", "Sélectionnez et copiez"); }
      setTimeout(() => { b.textContent = T("Copy", "Copier"); }, 1800);
    });
    pre.append(b);
  });

  /* ---------- copy e-mail ---------- */
  async function copyEmail() {
    try { await navigator.clipboard.writeText(EMAIL); say(T("E-mail copied: ", "E-mail copié : ") + EMAIL); }
    catch { location.href = "mailto:" + EMAIL; }
  }
  $$("[data-copy-email]").forEach((b) => b.addEventListener("click", copyEmail));

  /* ---------- contact form: checked here, sent by /api/contact (netlify/functions/contact.mjs) ---------- */
  const form = $("form.cform");
  if (form) {
    form.noValidate = true; // the browser checks it natively when this script doesn't run
    const status = $(".form-status", form);
    const btn = $("button[type=submit]", form);
    const msg = $("#f-msg", form);
    const count = $("#c-msg", form);
    const stamp = () => { if (form.elements.t) form.elements.t.value = String(Date.now()); };
    stamp();
    const updateCount = () => { if (count && msg) count.textContent = `${msg.value.length} / 4000`; };
    msg?.addEventListener("input", updateCount);
    updateCount();
    const rules = {
      name: (v) => (v.trim().length < 2 ? T("Please tell me your name.", "Indiquez votre nom, s'il vous plaît.") : ""),
      email: (v) => (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(v.trim()) ? T("This e-mail address doesn't look right.", "Cette adresse e-mail semble incorrecte.") : ""),
      message: (v) => (v.trim().length < 20 ? T("A few more words, please: 20 characters at least.", "Quelques mots de plus : 20 caractères au minimum.") : ""),
    };
    const errFor = { name: "#e-name", email: "#e-email", message: "#e-msg" };
    const check = (field) => {
      const el = form.elements[field];
      const m = rules[field](el.value);
      el.setAttribute("aria-invalid", m ? "true" : "false");
      $(errFor[field], form).textContent = m;
      return !m;
    };
    Object.keys(rules).forEach((f) => {
      form.elements[f].addEventListener("blur", () => { if (form.elements[f].value) check(f); });
      form.elements[f].addEventListener("input", () => { if (form.elements[f].getAttribute("aria-invalid") === "true") check(f); });
    });
    const show = (kind, text, withMail) => {
      status.className = "form-status " + kind;
      status.replaceChildren(document.createTextNode(text));
      if (withMail) {
        const a = document.createElement("a");
        a.href = "mailto:" + EMAIL;
        a.textContent = EMAIL;
        status.append(" ", a);
      }
      status.focus();
    };
    const FAIL = {
      rate: T("You've sent several messages in a few minutes. Please wait a little, or write to me directly:", "Vous avez envoyé plusieurs messages en quelques minutes. Patientez un peu, ou écrivez-moi directement :"),
      invalid: T("Some fields need a second look.", "Certains champs sont à revoir."),
      other: T("It didn't go through. Please try again, or write to me directly:", "L'envoi n'a pas abouti. Réessayez, ou écrivez-moi directement :"),
    };
    // Coming back from a no-JavaScript post that failed
    const back = new URLSearchParams(location.search).get("form");
    if (back) show("bad", FAIL[back] || FAIL.other, back !== "invalid");
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const ok = Object.keys(rules).map(check).every(Boolean);
      if (!ok) { $("[aria-invalid=true]", form)?.focus(); return; }
      btn.disabled = true;
      form.classList.add("is-sending");
      try {
        const res = await fetch(form.action, {
          method: "POST",
          headers: { "Content-Type": "application/x-www-form-urlencoded", Accept: "application/json" },
          body: new URLSearchParams(new FormData(form)).toString(),
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok || !data.ok) {
          if (data.error === "invalid") { (data.fields || []).forEach((f) => rules[f] && check(f)); show("bad", FAIL.invalid); return; }
          show("bad", FAIL[data.error] || FAIL.other, true);
          return;
        }
        form.reset();
        stamp();
        updateCount();
        $$("[aria-invalid]", form).forEach((el) => el.setAttribute("aria-invalid", "false"));
        show("ok", T("Message sent. Thank you, I'll reply within a day or so.", "Message envoyé. Merci, je réponds en général sous 24 heures."));
      } catch {
        show("bad", FAIL.other, true);
      } finally {
        btn.disabled = false;
        form.classList.remove("is-sending");
      }
    });
  }

  /* ---------- command palette ---------- */
  const cmdk = $("#cmdk");
  if (cmdk) {
    const input = $("input", cmdk);
    const list = $(".cmdk-list", cmdk);
    const out = $(".cmdk-out", cmdk);
    let projects = [];
    try { projects = JSON.parse($("#site-data")?.textContent || "[]"); } catch { projects = []; }
    const go = (url) => () => { cmdk.close(); location.href = url; };
    const open = (url) => () => { cmdk.close(); window.open(url, "_blank", "noopener"); };
    const print = (text) => () => { out.hidden = false; out.textContent = text; };
    const other = lang === "fr" ? location.pathname.replace(/^\/fr/, "") || "/" : "/fr" + location.pathname;
    const NAV = "Pages", PROJ = T("Projects", "Projets"), ACT = "Actions";
    const cmds = [
      [NAV, T("Home", "Accueil"), "~", go(base + "/")],
      [NAV, T("All projects", "Tous les projets"), "/projects", go(base + "/projects/")],
      [NAV, T("About me", "À propos"), "#about", go(base + "/#about")],
      [NAV, T("Journey", "Parcours"), "#journey", go(base + "/#journey")],
      [NAV, T("Certificates", "Certificats"), "/certificates", go(base + "/certificates/")],
      [NAV, T("Skills", "Compétences"), "#skills", go(base + "/#skills")],
      [NAV, "Contact", "#contact", go(base + "/#contact")],
      ...projects.map((p) => [PROJ, p.t, p.k, go(p.u)]),
      [ACT, T("Copy my e-mail address", "Copier mon adresse e-mail"), EMAIL, () => { cmdk.close(); copyEmail(); }],
      [ACT, T("Download CV (English)", "Télécharger le CV (anglais)"), "PDF", open("/assets/cv/English/Mohamed-Ben-Naima-CV-EN.pdf")],
      [ACT, T("Download CV (French)", "Télécharger le CV (français)"), "PDF", open("/assets/cv/French/Mohamed-Ben-Naima-CV-FR.pdf")],
      [ACT, "GitHub", "Mohamed-Ben-Naima", open("https://github.com/Mohamed-Ben-Naima")],
      [ACT, "LinkedIn", "in/mohamed-ben-naima", open("https://www.linkedin.com/in/mohamed-ben-naima")],
      [ACT, T("Lire en français", "Read in English"), other, () => { location.href = other; }],
      ["Shell", "whoami", "", print(T(
        "mohamed: final-year cybersecurity & cloud engineering student.\nbuilds the API, the pipeline and the network, then tries to break all three.\nstatus: open to a 4–6 month PFE from January 2027.",
        "mohamed : élève ingénieur en dernière année, cybersécurité et cloud.\nconstruit l'API, le pipeline et le réseau, puis essaie de casser les trois.\nstatut : disponible pour un PFE de 4 à 6 mois dès janvier 2027."))],
      ["Shell", "sudo hire mohamed", "", print(T(
        "[sudo] password for recruiter: ********\nAccess granted. Opening a secure channel to the candidate…\n→ " + EMAIL,
        "[sudo] mot de passe pour recruteur : ********\nAccès accordé. Ouverture d'un canal sécurisé…\n→ " + EMAIL))],
      ["Shell", "cat flag.txt", "", print(T(
        "Permission denied. Real flags are earned: try the browser console, or /.well-known/security.txt.",
        "Permission refusée. Un vrai flag se mérite : essayez la console du navigateur, ou /.well-known/security.txt."))],
    ];
    let sel = 0, shown = [];
    function render() {
      const q = input.value.trim().toLowerCase();
      out.hidden = true;
      shown = cmds.filter((c) => !q || (c[1] + " " + c[2] + " " + c[0]).toLowerCase().includes(q));
      list.replaceChildren();
      if (!shown.length) {
        const p = document.createElement("p");
        p.className = "cmdk-empty";
        p.textContent = T("Nothing matches. Try “medlink”, “cv” or “whoami”.", "Aucun résultat. Essayez « medlink », « cv » ou « whoami ».");
        list.append(p);
        return;
      }
      let group = null;
      shown.forEach((c, i) => {
        if (c[0] !== group) {
          group = c[0];
          const g = document.createElement("div");
          g.className = "cmdk-group"; g.textContent = group; g.setAttribute("role", "presentation");
          list.append(g);
        }
        const b = document.createElement("button");
        b.type = "button"; b.className = "cmdk-item"; b.id = "cmd-" + i;
        b.setAttribute("role", "option");
        b.setAttribute("aria-selected", String(i === sel));
        const s = document.createElement("span"); s.textContent = c[1];
        const m = document.createElement("small"); m.textContent = c[2];
        b.append(s, m);
        b.addEventListener("click", () => c[3]());
        b.addEventListener("pointermove", () => { if (sel !== i) { sel = i; mark(); } });
        list.append(b);
      });
      input.setAttribute("aria-activedescendant", "cmd-" + sel);
    }
    function mark() {
      $$(".cmdk-item", list).forEach((b, i) => b.setAttribute("aria-selected", String(i === sel)));
      $("#cmd-" + sel, list)?.scrollIntoView({ block: "nearest" });
      input.setAttribute("aria-activedescendant", "cmd-" + sel);
    }
    function openCmdk() { if (cmdk.open) return; input.value = ""; sel = 0; render(); cmdk.showModal(); input.focus(); }
    input.addEventListener("input", () => { sel = 0; render(); });
    input.addEventListener("keydown", (e) => {
      if (e.key === "ArrowDown") { e.preventDefault(); sel = Math.min(shown.length - 1, sel + 1); mark(); }
      else if (e.key === "ArrowUp") { e.preventDefault(); sel = Math.max(0, sel - 1); mark(); }
      else if (e.key === "Enter") { e.preventDefault(); shown[sel]?.[3](); }
    });
    cmdk.addEventListener("click", (e) => { if (e.target === cmdk) cmdk.close(); });
    $$("[data-cmdk]").forEach((b) => b.addEventListener("click", openCmdk));
    addEventListener("keydown", (e) => {
      const typing = /^(input|textarea|select)$/i.test(e.target.tagName) || e.target.isContentEditable;
      if ((e.key === "k" && (e.metaKey || e.ctrlKey)) || (e.key === "/" && !typing)) {
        e.preventDefault();
        cmdk.open ? cmdk.close() : openCmdk();
      }
    });
  }

  /* ---------- footer year ---------- */
  $$("[data-year]").forEach((el) => (el.textContent = new Date().getFullYear()));

  /* ---------- for the curious ---------- */
  console.log("%cMohamed Ben Naima", "font:600 20px system-ui;color:#46d88c");
  console.log(T(
    "Reading the source? Good instinct. No framework, no tracker, a strict CSP with Trusted Types.\nflag{v13w_s0urc3_15_4_r3c0n_sk1ll}. Tell me where you found it: " + EMAIL,
    "Vous lisez le code ? Bon réflexe. Pas de framework, pas de traceur, une CSP stricte avec Trusted Types.\nflag{v13w_s0urc3_15_4_r3c0n_sk1ll}. Dites-moi où vous l'avez trouvé : " + EMAIL));
})();
