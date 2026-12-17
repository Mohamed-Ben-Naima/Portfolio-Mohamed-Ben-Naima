/* Mohamed Ben Naima — portfolio behaviour.
   No framework, no innerHTML (the CSP requires Trusted Types), nothing that waits for the network. */
(() => {
  "use strict";
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const root = document.documentElement;
  const lang = root.lang === "fr" ? "fr" : "en";
  const T = (en, fr) => (lang === "fr" ? fr : en);
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  const finePointer = matchMedia("(hover: hover) and (pointer: fine)");

  /* ---------- hero entrance: once ---------- */
  requestAnimationFrame(() => requestAnimationFrame(() => document.body.classList.add("is-ready")));

  /* ---------- toast ---------- */
  const toast = $(".toast");
  let toastTimer;
  function say(msg) {
    if (!toast) return;
    toast.textContent = msg;
    toast.classList.add("is-on");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toast.classList.remove("is-on"), 2200);
  }

  /* ---------- header: scrolled state + reading progress ---------- */
  const header = $(".header");
  const progress = $(".progress");
  let ticking = false;
  function onScroll() {
    ticking = false;
    const y = window.scrollY;
    header.classList.toggle("is-scrolled", y > 8);
    const max = document.documentElement.scrollHeight - innerHeight;
    if (progress) progress.style.setProperty("--p", max > 0 ? Math.min(1, y / max).toFixed(4) : 0);
  }
  addEventListener("scroll", () => { if (!ticking) { ticking = true; requestAnimationFrame(onScroll); } }, { passive: true });
  onScroll();

  /* ---------- nav: scroll-spy + mobile menu ---------- */
  const nav = $("#nav");
  const menuBtn = $(".menu-btn");
  const navLinks = $$("#nav a[href^='#']");
  const spy = new IntersectionObserver((entries) => {
    entries.forEach((e) => {
      if (!e.isIntersecting) return;
      navLinks.forEach((a) => a.setAttribute("aria-current", a.getAttribute("href") === "#" + e.target.id ? "true" : "false"));
    });
  }, { rootMargin: "-45% 0px -50% 0px" });
  navLinks.forEach((a) => { const s = $(a.getAttribute("href")); if (s) spy.observe(s); });

  function setMenu(open) {
    if (!menuBtn) return;
    menuBtn.setAttribute("aria-expanded", String(open));
    menuBtn.setAttribute("aria-label", open ? T("Close menu", "Fermer le menu") : T("Open menu", "Ouvrir le menu"));
    nav.classList.toggle("is-open", open);
    root.classList.toggle("has-dialog", open);
  }
  menuBtn?.addEventListener("click", () => setMenu(menuBtn.getAttribute("aria-expanded") !== "true"));
  navLinks.forEach((a) => a.addEventListener("click", () => setMenu(false)));
  addEventListener("keydown", (e) => { if (e.key === "Escape" && nav.classList.contains("is-open")) { setMenu(false); menuBtn.focus(); } });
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

  /* ---------- hero pipeline console ---------- */
  const consoleEl = $(".console");
  if (consoleEl) {
    const stages = $$(".stage", consoleEl);
    const state = $(".run-state", consoleEl);
    const stateText = $(".run-state span", consoleEl);
    const elapsed = $("[data-elapsed]", consoleEl);
    const pauseBtn = $(".console-pause", consoleEl);
    let i = -1, timer = null, paused = false, visible = true;
    const finish = () => {
      stages.forEach((s) => (s.dataset.s = "ok"));
      state.dataset.state = "pass";
      stateText.textContent = T("passed", "réussi");
      if (elapsed) elapsed.textContent = "6m 36s";
    };
    const reset = () => {
      stages.forEach((s) => (s.dataset.s = "wait"));
      state.dataset.state = "run";
      stateText.textContent = T("running", "en cours");
      i = -1;
      if (elapsed) elapsed.textContent = "0m 00s";
    };
    const total = stages.reduce((a, s) => a + (+s.dataset.dur || 0), 0);
    const fmt = (sec) => `${Math.floor(sec / 60)}m ${String(sec % 60).padStart(2, "0")}s`;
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
        if (elapsed) elapsed.textContent = fmt(total);
        state.dataset.state = "pass";
        stateText.textContent = T("passed", "réussi");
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

  /* ---------- count-up (once, when seen) ---------- */
  const counters = $$("[data-count]");
  if (counters.length) {
    const run = (el) => {
      const to = parseFloat(el.dataset.count), suffix = el.dataset.suffix || "", dur = 1100;
      if (reduced.matches) { el.textContent = to + suffix; return; }
      const t = performance.now();
      const tick = (now) => {
        const k = Math.min(1, (now - t) / dur), v = Math.round(to * (1 - Math.pow(1 - k, 3)));
        el.textContent = v + suffix;
        if (k < 1) requestAnimationFrame(tick);
      };
      requestAnimationFrame(tick);
    };
    const io = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) { run(e.target); io.unobserve(e.target); } }), { threshold: .6 });
    counters.forEach((c) => io.observe(c));
  }

  /* ---------- diagrams animate only while on screen ---------- */
  const viewIO = new IntersectionObserver((es) => es.forEach((e) => e.target.classList.toggle("in-view", e.isIntersecting)), { threshold: .2 });
  $$(".spot-visual, .mini").forEach((v) => viewIO.observe(v));

  /* ---------- pointer spotlight on cards ---------- */
  if (finePointer.matches) {
    $$(".spot, .card").forEach((el) => {
      el.addEventListener("pointermove", (e) => {
        const r = el.getBoundingClientRect();
        el.style.setProperty("--mx", `${e.clientX - r.left}px`);
        el.style.setProperty("--my", `${e.clientY - r.top}px`);
      });
    });
  }

  /* ---------- work filters ---------- */
  const filterBtns = $$(".filters button");
  const items = $$("[data-cat]");
  filterBtns.forEach((b) => b.addEventListener("click", () => {
    const f = b.dataset.filter;
    filterBtns.forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
    items.forEach((it) => it.classList.toggle("is-filtered-out", f !== "all" && !it.dataset.cat.split(" ").includes(f)));
    $$(".work-group").forEach((g) => g.classList.toggle("is-filtered-out", !$$("[data-cat]:not(.is-filtered-out)", g).length));
  }));

  /* ---------- case-study dialogs (deep-linkable as #case-<id>) ---------- */
  const dlg = $("#case");
  const dlgBody = dlg && $(".case-slot", dlg);
  const dlgLabel = dlg && $(".case-label", dlg);
  let lastFocus = null;
  function openCase(id, push = true) {
    const tpl = document.getElementById("tpl-" + id);
    if (!tpl || !dlg) return false;
    dlgBody.replaceChildren(tpl.content.cloneNode(true));
    dlgLabel.textContent = tpl.dataset.label || "";
    const h = $("h2", dlgBody);
    if (h) { h.id = "case-title"; dlg.setAttribute("aria-labelledby", "case-title"); }
    lastFocus = document.activeElement;
    if (!dlg.open) dlg.showModal();
    root.classList.add("has-dialog");
    $(".case-inner", dlg).scrollTop = 0;
    if (push) history.replaceState(null, "", "#case-" + id);
    return true;
  }
  function closeCase() { if (dlg?.open) dlg.close(); }
  dlg?.addEventListener("close", () => {
    root.classList.remove("has-dialog");
    if (location.hash.startsWith("#case-")) history.replaceState(null, "", location.pathname + location.search);
    lastFocus?.focus?.();
  });
  dlg?.addEventListener("click", (e) => { if (e.target === dlg) closeCase(); });
  $(".case-close", dlg)?.addEventListener("click", closeCase);
  document.addEventListener("click", (e) => {
    const t = e.target.closest("[data-case]");
    if (!t) return;
    e.preventDefault();
    openCase(t.dataset.case);
  });
  const fromHash = () => { const m = location.hash.match(/^#case-([\w-]+)$/); if (m) openCase(m[1], false); };
  addEventListener("hashchange", fromHash);
  fromHash();

  /* ---------- copy e-mail ---------- */
  const EMAIL = "medbennaima2021@gmail.com";
  async function copyEmail() {
    try { await navigator.clipboard.writeText(EMAIL); say(T("E-mail copied: ", "E-mail copié : ") + EMAIL); }
    catch { location.href = "mailto:" + EMAIL; }
  }
  $$("[data-copy-email]").forEach((b) => b.addEventListener("click", copyEmail));

  /* ---------- command palette ---------- */
  const cmdk = $("#cmdk");
  if (cmdk) {
    const input = $("input", cmdk);
    const list = $(".cmdk-list", cmdk);
    const out = $(".cmdk-out", cmdk);
    const go = (sel) => () => { cmdk.close(); const el = $(sel); el?.scrollIntoView({ behavior: reduced.matches ? "auto" : "smooth" }); };
    const open = (url) => () => { cmdk.close(); window.open(url, "_blank", "noopener"); };
    const caseCmd = (id) => () => { cmdk.close(); openCase(id); };
    const print = (text) => () => { out.hidden = false; out.textContent = text; };
    const other = lang === "fr" ? "/" : "/fr/";
    const cmds = [
      [T("Navigate", "Naviguer"), T("Selected work", "Projets"), "#work", go("#work")],
      [T("Navigate", "Naviguer"), T("Experience", "Expérience"), "#experience", go("#experience")],
      [T("Navigate", "Naviguer"), T("Skills", "Compétences"), "#skills", go("#skills")],
      [T("Navigate", "Naviguer"), T("Awards & certifications", "Prix et certifications"), "#recognition", go("#recognition")],
      [T("Navigate", "Naviguer"), T("About me", "À propos"), "#about", go("#about")],
      [T("Navigate", "Naviguer"), T("Contact", "Contact"), "#contact", go("#contact")],
      ...$$("template[id^='tpl-']").map((t) => [T("Case studies", "Études de cas"), t.dataset.title || t.id.slice(4), t.dataset.label || "", caseCmd(t.id.slice(4))]),
      [T("Actions", "Actions"), T("Copy my e-mail address", "Copier mon adresse e-mail"), EMAIL, () => { cmdk.close(); copyEmail(); }],
      [T("Actions", "Actions"), T("Download CV (English)", "Télécharger le CV (anglais)"), "PDF", open("/assets/cv/English/Mohamed-Ben-Naima-CV-EN.pdf")],
      [T("Actions", "Actions"), T("Download CV (French)", "Télécharger le CV (français)"), "PDF", open("/assets/cv/French/Mohamed-Ben-Naima-CV-FR.pdf")],
      [T("Actions", "Actions"), "GitHub", "Mohamed-Ben-Naima", open("https://github.com/Mohamed-Ben-Naima")],
      [T("Actions", "Actions"), "LinkedIn", "in/mohamed-ben-naima", open("https://www.linkedin.com/in/mohamed-ben-naima")],
      [T("Actions", "Actions"), T("Lire en français", "Read in English"), other, () => { location.href = other; }],
      ["Shell", "whoami", "", print(T(
        "mohamed — final-year cybersecurity & cloud engineering student.\nbuilds the API, the pipeline and the network, then tries to break all three.\nstatus: open to a 6-month PFE from January 2027.",
        "mohamed — élève ingénieur en dernière année, cybersécurité et cloud.\nconstruit l'API, le pipeline et le réseau, puis essaie de casser les trois.\nstatut : disponible pour un PFE de 6 mois dès janvier 2027."))],
      ["Shell", "sudo hire mohamed", "", print(T(
        "[sudo] password for recruiter: ********\nAccess granted. Opening a secure channel to the candidate…\n→ medbennaima2021@gmail.com",
        "[sudo] mot de passe pour recruteur : ********\nAccès accordé. Ouverture d'un canal sécurisé…\n→ medbennaima2021@gmail.com"))],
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
        p.textContent = T("Nothing matches. Try “work”, “cv” or “whoami”.", "Aucun résultat. Essayez « projets », « cv » ou « whoami ».");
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
      const cur = $("#cmd-" + sel, list);
      cur?.scrollIntoView({ block: "nearest" });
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
    "Reading the source? Good instinct. No framework, no tracker, a strict CSP with Trusted Types.\nflag{v13w_s0urc3_15_4_r3c0n_sk1ll} — tell me where you found it: medbennaima2021@gmail.com",
    "Vous lisez le code ? Bon réflexe. Pas de framework, pas de traceur, une CSP stricte avec Trusted Types.\nflag{v13w_s0urc3_15_4_r3c0n_sk1ll} — dites-moi où vous l'avez trouvé : medbennaima2021@gmail.com"));
})();
