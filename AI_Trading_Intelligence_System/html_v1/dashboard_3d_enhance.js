// AUTO-DOCUMENTATION: logical comments: html_v1/dashboard_3d_enhance.js
// Purpose: Explain the module's responsibility without changing runtime behavior.
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
/* ═══════════════════════════════════════════════════════════════════════════
   dashboard_3d_enhance.js — theme toggle, command palette (Ctrl+K),
                              ARIA live updates, reduced-motion respect.
   Loaded AFTER dashboard_3d.js so it can listen to its globals.
   ═══════════════════════════════════════════════════════════════════════════ */

(function () {
  "use strict";

  const root = document.documentElement;
  const LS_THEME = "aitrade.theme";
  const LS_PALETTE = "aitrade.palette.recent";

  /* ─── Theme toggle ─────────────────────────────────────────────────── */
  function initTheme() {
    const saved = localStorage.getItem(LS_THEME);
    const initial = saved || (matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark");
    root.setAttribute("data-theme", initial);

    const btn = document.createElement("button");
    btn.className = "theme-toggle";
    btn.type = "button";
    btn.setAttribute("aria-label", "Toggle colour theme");
    btn.title = "Toggle light / dark theme (T)";
    btn.textContent = initial === "light" ? "🌙" : "☀️";
    btn.addEventListener("click", () => {
      const next = root.getAttribute("data-theme") === "light" ? "dark" : "light";
      root.setAttribute("data-theme", next);
      localStorage.setItem(LS_THEME, next);
      btn.textContent = next === "light" ? "🌙" : "☀️";
      announce(`Theme switched to ${next}`);
    });

    const bar = document.querySelector(".topbar");
    if (bar) bar.appendChild(btn);
  }

  /* ─── Skip link ────────────────────────────────────────────────────── */
  function injectSkipLink() {
    const a = document.createElement("a");
    a.href = "#modules";
    a.className = "skip-link";
    a.textContent = "Skip to modules";
    document.body.prepend(a);
  }

  /* ─── ARIA live region ─────────────────────────────────────────────── */
  function initLiveRegion() {
    const region = document.createElement("div");
    region.id = "sr-live";
    region.setAttribute("aria-live", "polite");
    region.setAttribute("aria-atomic", "true");
    document.body.appendChild(region);
  }
  function announce(text) {
    const r = document.getElementById("sr-live");
    if (r) r.textContent = text;
  }

  /* ─── Command palette ──────────────────────────────────────────────── */
  function initCommandPalette() {
    const palette = document.createElement("div");
    palette.className = "command-palette";
    palette.setAttribute("data-open", "false");
    palette.setAttribute("role", "dialog");
    palette.setAttribute("aria-modal", "true");
    palette.setAttribute("aria-label", "Command palette");
    palette.innerHTML = `
      <div class="command-palette-inner">
        <input type="text" id="cmdInput" placeholder="Type a command, jump to module, or action…" aria-label="Command input">
        <div class="command-palette-list" id="cmdList" role="listbox"></div>
      </div>`;
    document.body.appendChild(palette);

    const input = palette.querySelector("#cmdInput");
    const list = palette.querySelector("#cmdList");
    let activeIdx = -1;

    const commands = [
      ...Array.from(document.querySelectorAll(".module")).map((m) => ({
        id: m.id || m.dataset.module || Math.random().toString(36).slice(2),
        name: (m.dataset.title || m.querySelector("h3")?.textContent || "module").trim(),
        meta: "module",
        run: () => m.scrollIntoView({ behavior: "smooth", block: "start" }),
      })),
      { id: "theme", name: "Toggle theme (light/dark)", meta: "theme",
        run: () => document.querySelector(".theme-toggle").click() },
      { id: "ws",  name: "Status: WebSocket feed", meta: "ws-live", run: () => showHealth() },
      { id: "top", name: "Scroll to top", meta: "navigation", run: () => window.scrollTo({ top: 0, behavior: "smooth" }) },
      { id: "dash", name: "Open /api/v1/dashboard live-data", meta: "api",
        run: () => window.open("/api/v1/dashboard/live-data", "_blank") },
      { id: "kg",  name: "Open knowledge graph", meta: "api",
        run: () => window.open("/api/v1/dashboard/knowledge-graph", "_blank") },
      { id: "topo", name: "Open subsystem topology", meta: "api",
        run: () => window.open("/api/v1/dashboard/topology", "_blank") },
      { id: "fea", name: "Open 4D feature timeline", meta: "api",
        run: () => window.open("/api/v1/dashboard/features", "_blank") },
    );

    function render(filter = "") {
      list.innerHTML = "";
      activeIdx = -1;
      const lower = filter.toLowerCase();
      const matches = commands.filter((c) =>
        !filter || c.name.toLowerCase().includes(lower) || c.meta.toLowerCase().includes(lower)
      );
      if (matches.length === 0) {
        const empty = document.createElement("div");
        empty.className = "command-empty";
        empty.textContent = `No commands match "${filter}"`;
        list.appendChild(empty);
        return;
      }
      matches.forEach((c, i) => {
        const row = document.createElement("div");
        row.className = "command-row";
        row.setAttribute("role", "option");
        row.dataset.idx = i;
        row.innerHTML = `
          <span class="cmd-name">${highlight(c.name, filter)}</span>
          <span class="cmd-meta">${c.meta}</span>
          <span class="command-shortcut"><kbd>↵</kbd></span>`;
        row.onclick = () => { c.run(); close(); };
        list.appendChild(row);
      });
    }
    function highlight(name, q) {
      if (!q) return name;
      const idx = name.toLowerCase().indexOf(q.toLowerCase());
      if (idx === -1) return name;
      return name.slice(0, idx) + "<mark>" + name.slice(idx, idx + q.length) + "</mark>" + name.slice(idx + q.length);
    }
    function open() {
      palette.setAttribute("data-open", "true");
      input.value = ""; render(); setTimeout(() => input.focus(), 0);
      announce("Command palette opened");
    }
    function close() {
      palette.setAttribute("data-open", "false");
      announce("Command palette closed");
    }

    input.addEventListener("input", () => render(input.value));
    input.addEventListener("keydown", (e) => {
      const items = list.querySelectorAll(".command-row");
      if (e.key === "ArrowDown") {
        activeIdx = Math.min(items.length - 1, activeIdx + 1);
      } else if (e.key === "ArrowUp") {
        activeIdx = Math.max(0, activeIdx - 1);
      } else if (e.key === "Enter") {
        if (activeIdx >= 0 && items[activeIdx]) items[activeIdx].click();
        else if (items.length > 0) items[0].click();
      } else if (e.key === "Escape") {
        close();
        return;
      } else { return; }
      items.forEach((el, i) => el.classList.toggle("is-active", i === activeIdx));
      if (activeIdx >= 0 && items[activeIdx]) items[activeIdx].scrollIntoView({ block: "nearest" });
      e.preventDefault();
    });

    palette.addEventListener("click", (e) => {
      if (e.target === palette) close();
    });

    /* Global open shortcut */
    document.addEventListener("keydown", (e) => {
      const isMod = e.ctrlKey || e.metaKey;
      if (isMod && (e.key === "k" || e.key === "K")) {
        e.preventDefault();
        palette.getAttribute("data-open") === "true" ? close() : open();
      } else if (e.key === "Escape" && palette.getAttribute("data-open") === "true") {
        close();
      } else if ((e.key === "/" || e.key === "?")) {
        // Tap '/' to jump to search (like GitHub)
        const s = document.getElementById("search");
        if (s) { s.focus(); e.preventDefault(); }
      } else if (e.key === "t" || e.key === "T") {
        if (e.target.tagName !== "INPUT" && e.target.tagName !== "TEXTAREA") {
          document.querySelector(".theme-toggle")?.click();
        }
      } else if (e.key === "g") {
        // g then g = scroll to top (vim-like)
        if (window.__lastG && Date.now() - window.__lastG < 800) {
          window.scrollTo({ top: 0, behavior: "smooth" });
          window.__lastG = 0;
        } else window.__lastG = Date.now();
      }
    });
  }

  function showHealth() {
    fetch("/api/v1/dashboard/health-pulse").then(r => r.json()).then(j => {
      announce(`${j.subsystems.length} subsystems; ${j.ws_clients.connected_clients} dashboard client(s) connected; uptime OK`);
    }).catch(() => announce("Could not reach health endpoint"));
  }

  /* ─── Crosshair for keyboard-only mode (Tab when nav started with 'g') ─ */
  function initKeyboardMode() {
    document.addEventListener("keydown", (e) => {
      if (e.key === "Tab" && !document.body.dataset.mode) {
        document.body.dataset.mode = "keyboard";
      }
    });
    document.addEventListener("mousedown", () => {
      delete document.body.dataset.mode;
    });
  }

  /* ─── WebSocket status pill in the topbar ───────────────────────────── */
  function initWSStatus() {
    const pill = document.getElementById("ws-status");
    if (!pill) return;
    pill.classList.add("ws-status");
    function try() {
      try {
        const ws = new WebSocket((location.protocol === "https:" ? "wss://" : "ws://") + location.host + "/ws/dashboard");
        ws.onopen = () => pill.setAttribute("data-state", "live");
        ws.onclose = () => pill.setAttribute("data-state", "down");
        ws.onerror = () => pill.setAttribute("data-state", "down");
        setTimeout(() => ws.close(), 5000);  // heartbeat short test
      } catch (_) {
        pill.setAttribute("data-state", "down");
      }
    }
    try();
    setInterval(try, 30000);  // periodic health probe
  }

  /* ─── Reduced motion respect ───────────────────────────────────────── */
  function respectReducedMotion() {
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) {
      document.body.classList.add("reduce");
      // Pause the auto-rotating 3D sphere if present
      if (window.__aitradeOrbit && window.__aitradeOrbit.pauseSpin) {
        window.__aitradeOrbit.pauseSpin();
      }
    }
  }

  /* ─── Boot ─────────────────────────────────────────────────────────── */
  document.addEventListener("DOMContentLoaded", () => {
    injectSkipLink();
    initTheme();
    initLiveRegion();
    initCommandPalette();
    initKeyboardMode();
    initWSStatus();
    respectReducedMotion();
    announce("AI Trading Intelligence System dashboard ready");
  });
})();
