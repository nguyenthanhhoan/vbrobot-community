"use strict";
(function () {
  const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
  document.documentElement.classList.add("js");

  // Root page: send English browsers to /en/ once, remember explicit choices.
  if (document.body.dataset.root === "yes" && !sessionStorage.getItem("language") && /^en/i.test(navigator.language)) location.replace("en/");
  $$("[data-lang]").forEach(a => a.addEventListener("click", () => sessionStorage.setItem("language", a.dataset.lang)));

  // Mobile navigation.
  const menu = $(".menu"), nav = $("#site-nav");
  if (menu && nav) {
    const set = open => { menu.setAttribute("aria-expanded", String(open)); nav.classList.toggle("open", open); };
    menu.addEventListener("click", () => set(menu.getAttribute("aria-expanded") !== "true"));
    nav.addEventListener("click", e => { if (e.target.closest("a")) set(false); });
    addEventListener("keydown", e => { if (e.key === "Escape") set(false); });
  }
  const header = $(".site-header");
  const onScroll = () => header && header.classList.toggle("scrolled", scrollY > 8);
  addEventListener("scroll", onScroll, { passive: true }); onScroll();

  // Copy buttons.
  $$("[data-copy]").forEach(b => {
    const label = b.textContent;
    b.addEventListener("click", async () => {
      const node = b.closest("figure").querySelector("code");
      try { await navigator.clipboard.writeText(node.textContent); b.textContent = b.dataset.done || "✓"; }
      catch { const r = document.createRange(); r.selectNodeContents(node); const sel = getSelection(); sel.empty(); sel.addRange(r); }
      setTimeout(() => { b.textContent = label; }, 1600);
    });
  });

  // Generic tabs (install instructions).
  $$("[data-tabs]").forEach(group => {
    const tabs = [...group.querySelectorAll('[role="tab"]')];
    const select = (tab, focus) => tabs.forEach(t => {
      const on = t === tab; t.setAttribute("aria-selected", String(on)); t.tabIndex = on ? 0 : -1;
      document.getElementById(t.getAttribute("aria-controls")).hidden = !on; if (on && focus) t.focus();
    });
    tabs.forEach((t, i) => {
      t.addEventListener("click", () => select(t));
      t.addEventListener("keydown", e => {
        const d = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
        if (d) { e.preventDefault(); select(tabs[(i + d + tabs.length) % tabs.length], true); }
      });
    });
  });

  // Plugin catalog filter.
  const search = $("#search"), cap = $("#capability"), count = $("#plugin-count");
  if (search && cap) {
    const cards = $$("[data-plugin]");
    const filter = () => {
      const q = search.value.trim().toLowerCase(), c = cap.value; let shown = 0;
      cards.forEach(x => { const ok = x.textContent.toLowerCase().includes(q) && (!c || x.dataset.plugin.split(",").includes(c)); x.hidden = !ok; shown += ok ? 1 : 0; });
      if (count) count.textContent = `${shown} / ${cards.length}`;
    };
    search.addEventListener("input", filter); cap.addEventListener("change", filter);
  }

  // Example catalogue filter (examples page).
  const exSearch = $("#ex-search"), exProfile = $("#ex-profile"), exCount = $("#ex-count");
  if (exSearch && exProfile) {
    const cards = $$("[data-example]");
    const filter = () => {
      const q = exSearch.value.trim().toLowerCase(), p = exProfile.value; let shown = 0;
      cards.forEach(x => { const ok = x.textContent.toLowerCase().includes(q) && (!p || x.dataset.example === p); x.hidden = !ok; shown += ok ? 1 : 0; });
      if (exCount) exCount.textContent = `${shown} / ${cards.length}`;
    };
    exSearch.addEventListener("input", filter); exProfile.addEventListener("change", filter);
  }

  // Docs table of contents: highlight the section in view.
  const links = $$(".toc a[href^='#']");
  if (links.length && "IntersectionObserver" in window) {
    const byId = new Map(links.map(a => [a.getAttribute("href").slice(1), a]));
    const io = new IntersectionObserver(entries => entries.forEach(e => {
      if (!e.isIntersecting) return;
      links.forEach(a => a.setAttribute("aria-current", "false"));
      const a = byId.get(e.target.id); if (a) a.setAttribute("aria-current", "true");
    }), { rootMargin: "-20% 0px -70% 0px" });
    byId.forEach((_, id) => { const el = document.getElementById(id); if (el) io.observe(el); });
  }
})();
