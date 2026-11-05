// AUTO-DOCUMENTATION: logical comments: html_v1/python_5d.js
// Purpose: Explain the module's responsibility without changing runtime behavior.
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
/* ════ python_5d.js — shared 3D / 4D / 5D engine for LANDING / DOCS / TRADING / OBSERVABILITY ═══
 *
 *  Public API (call after DOMContentLoaded):
 *    PyFiveD.hero(canvasId, opts)          — Three.js star-field + drifting cubes
 *    PyFiveD.timeline(elId, items)         — Animated 4D roadmap
 *    PyFiveD.nexus(canvasId, portals)      — 5D nexus cube with portal hotspots
 *    PyFiveD.kpis(elId, kpis)              — Animated counter KPI strip
 *    PyFiveD.ticker(elId, symbols)         — Scrolling marquee ticker
 *    PyFiveD.tabify(scopeSel)             — Activates .py-tabs button-driven panels
 *    PyFiveD.bridgeWs(wsUrl, onTick)       — Connect to /ws/dashboard once
 *    PyFiveD.commandPalette(commands)      — Ctrl+K search across page anchors
 *
 *  No bundler needed. Loaded via <script src="python_5d.js"></script>.
 *  Three.js is assumed loaded globally (https://cdn.jsdelivr.net/npm/three@0.158.0/build/three.min.js)
 * ═════════════════════════════════════════════════════════════════════════════════════════ */

(function () {
  "use strict";
  if (window.PyFiveD) return;
  const PyFiveD = { _scene: null, _ws: null };

  /* ─────────────────── 3D: hero star-field + drifting cubes ─────────────────── */
  PyFiveD.hero = function (canvasId, opts = {}) {
    if (!window.THREE) return;
    const canvas = document.getElementById(canvasId);
    if (!canvas) return;

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(60, 1, 0.1, 1000);
    camera.position.z = 28;

    const renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true });
    renderer.setPixelRatio(window.devicePixelRatio);
    const sizeRendererToCanvas = () => {
      const w = canvas.clientWidth || canvas.parentElement.clientWidth;
      const h = canvas.clientHeight || 280;
      renderer.setSize(w, h, false);
      camera.aspect = w / Math.max(1, h);
      camera.updateProjectionMatrix();
    };
    sizeRendererToCanvas();

    /* 200 stars on a sphere shell */
    const starGeom = new THREE.BufferGeometry();
    const N = 240;
    const pos = new Float32Array(N * 3);
    const col = new Float32Array(N * 3);
    for (let i = 0; i < N; i++) {
      const r = 24 + Math.random() * 6;
      const theta = Math.random() * Math.PI * 2;
      const phi   = Math.acos(2 * Math.random() - 1);
      pos[i*3+0] = r * Math.sin(phi) * Math.cos(theta);
      pos[i*3+1] = r * Math.sin(phi) * Math.sin(theta);
      pos[i*3+2] = r * Math.cos(phi);
      const c = new THREE.Color();
      c.setHSL(0.55 + Math.random() * 0.25, 0.85, 0.65 + Math.random() * 0.3);
      col[i*3+0] = c.r; col[i*3+1] = c.g; col[i*3+2] = c.b;
    }
    starGeom.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    starGeom.setAttribute("color", new THREE.BufferAttribute(col, 3));
    const starMat = new THREE.PointsMaterial({ size: 0.18, vertexColors: true, transparent: true, opacity: 0.85, blending: THREE.AdditiveBlending });
    const stars = new THREE.Points(starGeom, starMat);
    scene.add(stars);

    /* 6 floating accent cubes */
    const cubes = [];
    const palette = ["#4fc3f7", "#b388ff", "#ff80ab", "#69f0ae", "#ffab40", "#00e5ff"];
    for (let i = 0; i < 6; i++) {
      const g = new THREE.BoxGeometry(1.2, 1.2, 1.2);
      const m = new THREE.MeshBasicMaterial({ color: palette[i], wireframe: true });
      const cube = new THREE.Mesh(g, m);
      cube.position.set(
        (Math.random() - 0.5) * 30,
        (Math.random() - 0.5) * 18,
        (Math.random() - 0.5) * 14
      );
      scene.add(cube);
      cubes.push({ mesh: cube, rot: { x: Math.random() * 0.01 + 0.005, y: Math.random() * 0.01 + 0.005 } });
    }

    /* Mouse parallax */
    const mouse = { x: 0, y: 0 };
    canvas.addEventListener("mousemove", (e) => {
      const rect = canvas.getBoundingClientRect();
      mouse.x = ((e.clientX - rect.left) / rect.width - 0.5) * 2;
      mouse.y = ((e.clientY - rect.top) / rect.height - 0.5) * 2;
    });

    let frame = null;
    function animate() {
      frame = requestAnimationFrame(animate);
      stars.rotation.y += 0.0008;
      cubes.forEach(c => {
        c.mesh.rotation.x += c.rot.x;
        c.mesh.rotation.y += c.rot.y;
      });
      camera.position.x += (mouse.x * 3 - camera.position.x) * 0.04;
      camera.position.y += (-mouse.y * 1.5 - camera.position.y) * 0.04;
      camera.lookAt(0, 0, 0);
      renderer.render(scene, camera);
    }
    animate();

    window.addEventListener("resize", sizeRendererToCanvas);
    PyFiveD._stopHero = () => { cancelAnimationFrame(frame); window.removeEventListener("resize", sizeRendererToCanvas); };
  };

  /* ─────────────────── 4D: animated roadmap timeline ─────────────────── */
  PyFiveD.timeline = function (elId, items) {
    const root = document.getElementById(elId);
    if (!root) return;
    root.innerHTML = "";
    const ul = document.createElement("div");
    ul.className = "py-timeline";
    items.forEach((it, i) => {
      const node = document.createElement("div");
      node.className = "py-t-node";
      node.innerHTML = `
        <div class="py-t-num">${it.tag || "D" + (i+1) + " " + (it.dim || "")}</div>
        <div class="py-t-label">${it.label}</div>
        <div class="py-t-sub">${it.sub}</div>`;
      node.style.opacity = "0";
      node.animate(
        [{ opacity: 0, transform: "translateY(10px)" },
         { opacity: 1, transform: "translateY(0)" }],
        { duration: 600, delay: i * 130, fill: "forwards", easing: "cubic-bezier(.18,.89,.32,1.28)" }
      );
      ul.appendChild(node);
    });
    root.appendChild(ul);
  };

  /* ─────────────────── 5D: nexus cube with portal nodes ─────────────────── */
  PyFiveD.nexus = function (canvasId, portals = []) {
    if (!window.THREE) return;
    const canvas = document.getElementById(canvasId);
    if (!canvas) return;
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(55, 1, 0.1, 1000);
    camera.position.set(0, 0, 30);

    const renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true });
    renderer.setPixelRatio(window.devicePixelRatio);
    const resize = () => {
      const w = canvas.clientWidth || canvas.parentElement.clientWidth;
      const h = canvas.clientHeight || 300;
      renderer.setSize(w, h, false);
      camera.aspect = w / Math.max(1, h);
      camera.updateProjectionMatrix();
    };
    resize();

    /* Central icosahedral nexus */
    const core = new THREE.Mesh(
      new THREE.IcosahedronGeometry(2.5, 1),
      new THREE.MeshBasicMaterial({ color: 0x4fc3f7, wireframe: true, transparent: true, opacity: 0.9 })
    );
    scene.add(core);
    const glow = new THREE.Mesh(
      new THREE.IcosahedronGeometry(3.0, 1),
      new THREE.MeshBasicMaterial({ color: 0xb388ff, wireframe: true, transparent: true, opacity: 0.25 })
    );
    scene.add(glow);

    /* Portal spheres around the nexus */
    const nodes = [];
    portals.forEach((p, i) => {
      const r = 9 + (i % 3) * 2;
      const theta = (i / portals.length) * Math.PI * 2;
      const phi   = (i % 2) ? Math.PI / 3 : -Math.PI / 3;
      const x = r * Math.cos(theta) * Math.cos(phi);
      const y = r * Math.sin(phi);
      const z = r * Math.sin(theta) * Math.cos(phi);
      const g = new THREE.SphereGeometry(0.9, 24, 24);
      const m = new THREE.MeshBasicMaterial({ color: p.color || 0xffffff });
      const s = new THREE.Mesh(g, m);
      s.position.set(x, y, z);
      s.userData = p;
      scene.add(s);
      nodes.push({ mesh: s, ring: theta, speed: p.speed || 0.6 });

      /* connection line from each portal to the core */
      const line = new THREE.Line(
        new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(0,0,0), new THREE.Vector3(x,y,z)]),
        new THREE.LineBasicMaterial({ color: p.color || 0x4fc3f7, transparent: true, opacity: 0.5 })
      );
      scene.add(line);
    });

    let frame = null;
    function animate() {
      frame = requestAnimationFrame(animate);
      core.rotation.x += 0.004;
      core.rotation.y += 0.006;
      glow.rotation.x -= 0.002;
      glow.rotation.y -= 0.003;

      nodes.forEach((n, i) => {
        n.ring += 0.002 * n.speed;
        const r = 9 + (i % 3) * 2;
        const phi = (i % 2) ? Math.PI / 3 : -Math.PI / 3;
        n.mesh.position.x = r * Math.cos(n.ring) * Math.cos(phi);
        n.mesh.position.z = r * Math.sin(n.ring) * Math.cos(phi);
      });
      camera.lookAt(0, 0, 0);
      renderer.render(scene, camera);
    }
    animate();

    /* click → fire userData.link */
    canvas.addEventListener("click", (e) => {
      const rect = canvas.getBoundingClientRect();
      const x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      const y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
      const ray = new THREE.Raycaster();
      ray.setFromCamera({ x, y }, camera);
      const hits = ray.intersectObjects(nodes.map(n => n.mesh));
      if (hits.length && hits[0].object.userData.link) {
        window.location.href = hits[0].object.userData.link;
      }
    });

    window.addEventListener("resize", resize);
    PyFiveD._stopNexus = () => { cancelAnimationFrame(frame); window.removeEventListener("resize", resize); };
  };

  /* ─────────────────── KPI strip with animated counters ─────────────────── */
  PyFiveD.kpis = function (targets) {
    targets.forEach(t => {
      const el = document.querySelector(`[data-kpi="${t.id}"]`);
      if (!el) return;
      if (t.initial != null) el.textContent = t.initial;
      el.dataset.target = t.target;
      el.dataset.value = String(t.initial || 0);
    });
  };

  /* animate the values every animation frame based on a target */
  PyFiveD.animateCounters = function () {
    document.querySelectorAll("[data-target]").forEach(el => {
      const target = parseFloat(el.dataset.target);
      if (!isFinite(target)) return;
      const cur = parseFloat(el.dataset.value || "0");
      const next = cur + (target - cur) * 0.18;
      el.dataset.value = String(next);
      el.textContent = Number.isInteger(target)
        ? Math.round(next).toLocaleString()
        : next.toFixed(target >= 10 ? 1 : 3);
      if (Math.abs(target - next) > 0.05) requestAnimationFrame(() => PyFiveD.animateCounters());
    });
  };

  /* ─────────────────── Marquee ticker ─────────────────── */
  PyFiveD.ticker = function (elId, symbols = []) {
    const root = document.getElementById(elId);
    if (!root) return;
    const items = symbols.map(s =>
      `<span>${s.sym} <span class="${(s.delta||0) >= 0 ? 'up' : 'down'}">${(s.delta||0) >= 0 ? '▲' : '▼'} ${(s.pct||0).toFixed(2)}% · $${(s.price||0).toFixed(2)}</span></span>`
    ).join("  •  ");
    root.innerHTML = items + "  •  " + items;
  };

  /* ─────────────────── Tabify ─────────────────── */
  PyFiveD.tabify = function (scopeSel = "body") {
    document.querySelectorAll(scopeSel + " .py-tabs button[data-tab]").forEach(btn => {
      btn.addEventListener("click", () => {
        const root = btn.closest(scopeSel) || document;
        root.querySelectorAll(".py-tabs button").forEach(b => b.classList.toggle("active", b === btn));
        root.querySelectorAll(".py-tab-panel").forEach(p => p.classList.toggle("active", p.id === btn.dataset.tab));
      });
    });
  };

  /* ─────────────────── Single WS bridge to /ws/dashboard ─────────────────── */
  PyFiveD.bridgeWs = function (onTick) {
    if (PyFiveD._ws) try { PyFiveD._ws.close(); } catch (_) {}
    const proto = location.protocol === "https:" ? "wss:" : "ws:";
    try {
      PyFiveD._ws = new WebSocket(proto + "//" + location.host + "/ws/dashboard");
      PyFiveD._ws.onmessage = (ev) => { try { onTick(JSON.parse(ev.data)); } catch (_) {} };
    } catch (_) { /* tolerate */ }
  };

  /* ─────────────────── Ctrl+K command palette ─────────────────── */
  PyFiveD.commandPalette = function (commands = []) {
    const palette = document.createElement("div");
    palette.className = "command-palette";
    palette.innerHTML = `
      <div class="command-palette-inner">
        <input type="text" placeholder="Jump to page, section, action… (Ctrl+K)" aria-label="command input">
        <div class="command-palette-list"></div>
      </div>`;
    document.body.appendChild(palette);
    const input = palette.querySelector("input");
    const list = palette.querySelector(".command-palette-list");
    let active = -1;
    function render(filter = "") {
      list.innerHTML = "";
      active = -1;
      const m = commands.filter(c => !filter || (c.name||"").toLowerCase().includes(filter.toLowerCase()));
      if (m.length === 0) {
        list.innerHTML = `<div class="command-empty">No matches for "${filter}"</div>`;
        return;
      }
      m.forEach((c, i) => {
        const r = document.createElement("div");
        r.className = "command-row";
        r.innerHTML = `<span class="cmd-name">${c.name}</span><span class="cmd-meta">${c.meta || ''}</span>`;
        r.onclick = () => { c.run && c.run(); close(); };
        list.appendChild(r);
      });
    }
    function open() { palette.setAttribute("data-open", "true"); input.value = ""; render(); setTimeout(()=>input.focus(),0); }
    function close() { palette.setAttribute("data-open", "false"); }
    input.addEventListener("input", () => render(input.value));
    input.addEventListener("keydown", e => {
      const rows = list.querySelectorAll(".command-row");
      if (e.key === "ArrowDown") active = Math.min(rows.length-1, active+1);
      else if (e.key === "ArrowUp") active = Math.max(0, active-1);
      else if (e.key === "Enter")  { rows[active >=0 ? active : 0]?.click(); return; }
      else if (e.key === "Escape") { close(); return; }
      else return;
      rows.forEach((el,i) => el.classList.toggle("is-active", i === active));
      if (active >= 0) rows[active].scrollIntoView({block:"nearest"});
      e.preventDefault();
    });
    palette.addEventListener("click", e => { if (e.target === palette) close(); });
    document.addEventListener("keydown", e => {
      if ((e.ctrlKey || e.metaKey) && (e.key === "k" || e.key === "K")) {
        e.preventDefault();
        palette.getAttribute("data-open") === "true" ? close() : open();
      }
    });
    return { open, close };
  };

  window.PyFiveD = PyFiveD;
})();
