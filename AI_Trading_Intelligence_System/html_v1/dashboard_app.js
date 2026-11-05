// AUTO-DOCUMENTATION: logical comments: html_v1/dashboard_app.js
// Purpose: Explain the module's responsibility without changing runtime behavior.
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
/* ═══════════════════════════════════════════════════════════════════════════
   dashboard_app.js — AI Trading Intelligence System
   Full SPA application: real-time trading, AI agents hub, technical docs,
   system settings, WebSocket live feed, 3D/4D visualizations
   ═══════════════════════════════════════════════════════════════════════════ */

(function () {
  "use strict";

  /* ─── Constants ─────────────────────────────────────────────────────── */
  const LIVE_DATA_URL = '/api/v1/dashboard/live-data';
  const MARKET_PULSE_URL = '/api/v1/dashboard/market-pulse';
  const PORTFOLIO_URL = '/api/v1/dashboard/portfolio-pulse';
  const AGENTS_URL = '/api/v1/dashboard/agents-pulse';
  const MOVERS_URL = '/api/v1/dashboard/top-movers';
  const MLOPS_URL = '/api/v1/dashboard/mlops-pulse';
  const HEALTH_URL = '/api/v1/dashboard/health-pulse';
  const KG_URL = '/dashboard/knowledge-graph';
  const MODULES_LIST_URL = '/dashboard/list';
  const WS_URL = ((location.protocol === 'https:') ? 'wss' : 'ws') + '://' + location.host + '/ws/dashboard';
  const TICKER_INTERVAL = 45000; // full scroll cycle

  /* ─── State ──────────────────────────────────────────────────────────── */
  let ws = null;
  let isPolling = false;
  let currentSection = 'trading';
  let currentDoc = null;
  let modulesData = [];
  let moduleCategories = {};
  let lastTickerHtml = '';
  let tickerTimer = 0;
  let tickerItems = [];

  /* ─── DOM helpers ────────────────────────────────────────────────────── */
  const $ = (s) => document.querySelector(s);
  const $$ = (s) => document.querySelectorAll(s);
  const _id = (id) => document.getElementById(id);
  const _text = (id, v) => { const e = _id(id); if (e) e.textContent = (v == null || v === '') ? '—' : v; };
  const _html = (id, v) => { const e = _id(id); if (e) e.innerHTML = v; };

  /* ─── Utility Functions ──────────────────────────────────────────────── */
  function _fetchJSON(url) {
    return fetch(url, { cache: 'no-store' })
      .then(r => r.ok ? r.json() : null)
      .catch(() => null);
  }

  function _esc(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }

  function _num(v) { return (v == null || isNaN(v)) ? '—' : Number(v).toLocaleString(); }
  function _money(v) {
    if (v == null || isNaN(v)) return '—';
    const n = Number(v);
    const prefix = n >= 0 ? '$' : '-$';
    return prefix + Math.abs(n).toLocaleString(undefined, { maximumFractionDigits: n < 10 ? 4 : n < 1000 ? 2 : 0 });
  }
  function _pct(v) { return (v == null || isNaN(v)) ? '—' : (Number(v) >= 0 ? '+' : '') + Number(v).toFixed(2) + '%'; }

  function animateCount(el, target, duration) {
    if (!el) return;
    duration = duration || 1200;
    const start = performance.now();
    const initial = parseInt(el.textContent.replace(/[^0-9]/g, '')) || 0;
    function step(now) {
      const t = Math.min((now - start) / duration, 1);
      const v = Math.floor(initial + (target - initial) * t);
      el.textContent = v.toLocaleString();
      if (t < 1) requestAnimationFrame(step);
      else el.textContent = (target + '').toLocaleString();
    }
    requestAnimationFrame(step);
  }

  /* ─── Toast Notification ────────────────────────────────────────────── */
  function showToast(icon, msg) {
    const existing = document.querySelector('.toast');
    if (existing) existing.remove();
    const t = document.createElement('div');
    t.className = 'toast';
    t.innerHTML = `<span class="icon">${icon}</span><span class="msg">${_esc(msg)}</span><span class="close" onclick="this.parentElement.remove()">✕</span>`;
    document.body.appendChild(t);
    setTimeout(() => { if (t.parentElement) t.remove(); }, 4000);
  }
  window.showToast = showToast;

  /* ════════════════════════════════════════════════════════════════════════
     1. SECTION SWITCHING (SPA Navigation)
     ════════════════════════════════════════════════════════════════════════ */
  window.switchSection = function (section) {
    currentSection = section;
    // Update sidebar buttons
    $$('.sidebar-btn').forEach(function(b) {
      b.classList.toggle('active', b.getAttribute('data-section') === section);
    });
    // Update section pages
    $$('.section-page').forEach(function(p) {
      p.classList.toggle('active', p.id === 'section-' + section);
    });
    // Update navbar title with textContent (safe, no HTML entities)
    var titleEl = _id('sectionTitle');
    if (titleEl) {
      var titles = {
        trading: '📊 Live Trading Dashboard',
        agents: '🧠 AI Agents Hub',
        docs: '📚 Technical Documentation',
        guide: '📖 Trading & Markets Guide',
        system: '⚙️ System & MLOps'
      };
      titleEl.textContent = titles[section] || '📊 Dashboard';
    }
    // Lazy init
    if (section === 'agents') setTimeout(buildAgentsOrbit, 100);
    if (section === 'docs' && modulesData.length === 0) loadModulesList();
    if (section === 'guide') setTimeout(openGuide, 60);
    if (currentSection === 'guide' && typeof openGuide === 'function') {
      // on every revisit openGuide check the cache-buster flow
    }
  };

  /* ════════════════════════════════════════════════════════════════════════
     1b. LEARN GUIDE — Trading vs Shares & Global Markets
     ════════════════════════════════════════════════════════════════════════ */
  /* Lazy-load the standalone guide HTML (#/dashboard/html/TRADING_GUIDE.html)
     into the #guideIframe on the first time the user opens the Guide
     section. Subsequent clicks re-load via the ⏱ icon if the user wants
     a fresh fetch; we DON'T auto-retry because most failures are
     deterministic (404/missing file) and an auto-retry loop would just
     spam the server.

     We use a 30-second timeout safety — longer than docs/openDoc()'s
     12s because the guide is ~180 KB so on slow links the parse and
     CSS layout can take a few seconds. If neither onload nor onerror
     fires inside that window we surface a clear error instead of
     leaving the user staring at "⟳ Loading …".                */
  let guideLoaded = false;
  function openGuide() {
    var iframe = _id('guideIframe');
    var placeholder = _id('guidePlaceholder');
    var openBtn = _id('guideOpenBtn');
    var title = _id('guideViewerTitle');
    if (!iframe) return;

    iframe.onload = function () {
      if (openGuide._pendingTimeout) {
        clearTimeout(openGuide._pendingTimeout);
        openGuide._pendingTimeout = null;
      }
      if (title) title.textContent = '📖 Trading vs Shares & Global Markets Guide';
      if (openBtn) openBtn.style.display = 'inline-flex';
    };
    iframe.onerror = function () {
      if (openGuide._pendingTimeout) {
        clearTimeout(openGuide._pendingTimeout);
        openGuide._pendingTimeout = null;
      }
      guideLoaded = false; // allow user to retry by clicking again
      _showGuideError(placeholder, iframe, openBtn, title,
        '⚠ Failed to load guide \u2014 try refresh or visit /dashboard/html/TRADING_GUIDE.html');
    };

    if (openGuide._pendingTimeout) clearTimeout(openGuide._pendingTimeout);
    openGuide._pendingTimeout = setTimeout(function () {
      openGuide._pendingTimeout = null;
      _showGuideError(placeholder, iframe, openBtn, title,
        '⏱ Timeout loading guide (network stalled) \u2014 click ⏱ to retry');
    }, 30000);

    if (placeholder) placeholder.style.display = 'none';
    iframe.style.display = 'block';
    // cache-buster so a reload after error re-fetches the file
    iframe.src = '/dashboard/html/TRADING_GUIDE.html?_=' + Date.now();
    guideLoaded = true;
  }

  // Shared error helper
  function _showGuideError(placeholder, iframe, openBtn, title, msg) {
    if (placeholder) {
      placeholder.style.display = 'flex';
      var t = placeholder.querySelector('.text');
      if (t) t.textContent = msg;
    }
    if (iframe) iframe.style.display = 'none';
    if (title) title.textContent = msg;
    if (openBtn) openBtn.style.display = 'none';
  }

  window.openGuideInTab = function () {
    window.open('/dashboard/html/TRADING_GUIDE.html', '_blank');
  };

  /* ════════════════════════════════════════════════════════════════════════
     2. LIVE CLOCK
     ════════════════════════════════════════════════════════════════════════ */
  function tickClock() {
    const d = new Date();
    _text('navClock', '⏱ ' + d.toLocaleTimeString());
  }
  setInterval(tickClock, 1000);
  tickClock();

  /* ════════════════════════════════════════════════════════════════════════
     3. KPI STRIP — Live System Stats
     ════════════════════════════════════════════════════════════════════════ */
  function updateKPIs(d) {
    if (!d) return;

    // Main KPI counters
    if (d.modules != null) animateCount(_id('kpi-modules'), d.modules);
    if (d.agents != null) animateCount(_id('kpi-agents'), d.agents);
    if (d.mcp_tools != null) animateCount(_id('kpi-mcp'), d.mcp_tools);
    if (d.cloud_services != null) animateCount(_id('kpi-cloud'), d.cloud_services);

    // Badges
    if (d.requests_per_s != null) _text('reqRateBadge', d.requests_per_s.toFixed(1));
    if (d.blocked_today != null) _text('guardBadge', d.blocked_today);
    if (d.cost_today_usd != null) _text('costBadge', d.cost_today_usd.toFixed(2));
    if (d.latency_ms_p95 != null) _text('latencyBadge', d.latency_ms_p95);
    if (d.uptime_pct != null) _text('uptimeBadge', d.uptime_pct.toFixed(1));

    // Cache items for ticker (rebuild ticker every 30s max regardless of update frequency)
    const newItems = [];
    const push = (icon, label, val, color) => {
      if (val != null) newItems.push({ icon, label, val, color });
    };
    push('📊', 'MODULES', d.modules, '#4fc3f7');
    push('🤖', 'AGENTS', d.agents, '#b388ff');
    push('🔧', 'MCP', d.mcp_tools, '#69f0ae');
    if (d.cloud_services != null) push('☁', 'CLOUD', d.cloud_services, '#ff80ab');
    if (d.requests_per_s != null) push('⚡', 'RPS', d.requests_per_s.toFixed(1) + ' req/s', '#ffd740');
    if (d.blocked_today != null) push('🛡', 'BLOCKED', d.blocked_today, '#ff5252');
    if (d.cost_today_usd != null) push('💰', 'COST', '$' + d.cost_today_usd.toFixed(2), '#69f0ae');
    if (d.latency_ms_p95 != null) push('⚡', 'P95', d.latency_ms_p95 + 'ms', '#4fc3f7');
    if (d.uptime_pct != null) push('✅', 'UPTIME', d.uptime_pct.toFixed(2) + '%', '#69f0ae');
    tickerItems = newItems;
    // Schedule ticker rebuild at most every 30s
    if (!tickerTimer) {
      tickerTimer = setTimeout(() => {
        tickerTimer = 0;
        buildTicker();
      }, 30000);
    }
  }

  // Initial ticker call after 1s
  setTimeout(buildTicker, 1000);

  /* ════════════════════════════════════════════════════════════════════════
     4. TICKER BAR — Marquee with live stats (updates at most every 30s)
     ════════════════════════════════════════════════════════════════════════ */
  function buildTicker() {
    const items = tickerItems;
    if (!items || items.length === 0) return;

    let html = '';
    // Duplicate items for seamless scroll
    const allItems = [...items, ...items];
    allItems.forEach(item => {
      html += `<span class="ticker-item"><span class="sym">${item.icon}</span><span class="val" style="color:${item.color}">${item.label} ${item.val}</span><span class="sep">|</span></span>`;
    });

    // Skip if same HTML to avoid resetting the CSS animation
    if (html === lastTickerHtml) return;
    lastTickerHtml = html;

    const track = _id('tickerTrack');
    if (track) {
      track.innerHTML = html;
      // Reset animation so it starts from the beginning
      track.style.animation = 'none';
      track.offsetHeight; // trigger reflow
      track.style.animation = 'tickerScroll 45s linear infinite';
    }
  }

  /* ════════════════════════════════════════════════════════════════════════
     5. MARKET PULSE — Fear & Greed, VIX, Sectors
     ════════════════════════════════════════════════════════════════════════ */
  function loadMarketPulse() {
    _fetchJSON(MARKET_PULSE_URL).then(d => {
      if (!d) return;

      // Fear & Greed
      if (d.fear_greed != null) {
        const fg = Number(d.fear_greed);
        _text('fgValue', fg);
        _text('fgLabel', d.fear_greed_label || 'Neutral');
        const fillEl = _id('fgFill');
        const markerEl = _id('fgMarker');
        if (fillEl) fillEl.style.width = fg + '%';
        if (markerEl) markerEl.style.left = fg + '%';
      }

      // VIX
      if (d.vix != null) {
        _text('vixValue', Number(d.vix).toFixed(2));
        _text('vixLabel', d.vix_regime ? (d.vix_regime.charAt(0).toUpperCase() + d.vix_regime.slice(1) + ' Volatility') : 'Normal Volatility');
      }

      // Market Status
      if (d.market_status != null) {
        _text('marketStatus', d.market_status.toUpperCase());
      }

      // Sectors
      if (d.sectors && d.sectors.length) {
        let html = '';
        d.sectors.forEach(s => {
          const change = parseFloat(s.change_pct || s.change || 0);
          const cls = change >= 0 ? 'pos' : 'neg';
          const barCls = change >= 0 ? 'pos' : 'neg';
          const absPct = Math.abs(change);
          const barWidth = Math.min(Math.abs(change) * 3, 50);
          html += `<div class="sector-row">
            <span class="sector-name">${_esc(s.sector || s.name || 'Unknown')}</span>
            <div class="sector-bar">
              <div class="sector-bar-fill ${barCls}" style="width:${barWidth}%;${change >= 0 ? 'left:50%' : 'right:50%'};background:${change >= 0 ? 'var(--green)' : 'var(--red)'};"></div>
            </div>
            <span class="sector-pct ${cls}">${change >= 0 ? '+' : ''}${absPct.toFixed(2)}%</span>
          </div>`;
        });
        _html('sectorsContainer', html);
      }
    });
  }

  /* ════════════════════════════════════════════════════════════════════════
     6. PORTFOLIO OMS
     ════════════════════════════════════════════════════════════════════════ */
  function loadPortfolio() {
    _fetchJSON(PORTFOLIO_URL).then(d => {
      if (!d) return;
      if (d.portfolio_value != null) _text('oms-portVal', _money(d.portfolio_value));
      if (d.day_pnl != null) {
        _text('oms-dayPnl', (d.day_pnl >= 0 ? '+' : '') + _money(d.day_pnl));
        const el = _id('oms-dayPnl');
        if (el) el.style.color = d.day_pnl >= 0 ? 'var(--green)' : 'var(--red)';
      }
      if (d.total_pnl != null) {
        _text('oms-totalPnl', (d.total_pnl >= 0 ? '+' : '') + _money(d.total_pnl));
        const el = _id('oms-totalPnl');
        if (el) el.style.color = d.total_pnl >= 0 ? 'var(--green)' : 'var(--red)';
      }
      if (d.positions != null) _text('oms-positions', _num(d.positions));
      if (d.open_orders != null) _text('oms-orders', _num(d.open_orders));
      if (d.cash != null) _text('oms-cash', _money(d.cash));
      if (d.equity != null) _text('oms-equity', _money(d.equity));
      _text('oms-status', 'Live Feed');

      // Also try /api/v1/trading/portfolio for richer data
      _fetchJSON('/api/v1/trading/portfolio').then(port => {
        if (!port) return;
        if (port.total_value != null) _text('oms-portVal', _money(port.total_value));
        if (port.day_pnl != null) {
          _text('oms-dayPnl', (port.day_pnl >= 0 ? '+' : '') + _money(port.day_pnl));
          const el = _id('oms-dayPnl');
          if (el) el.style.color = port.day_pnl >= 0 ? 'var(--green)' : 'var(--red)';
        }
        if (port.total_pnl != null) {
          _text('oms-totalPnl', (port.total_pnl >= 0 ? '+' : '') + _money(port.total_pnl));
        }
        if (port.open_positions != null) _text('oms-positions', port.open_positions);
        if (port.open_orders != null) _text('oms-orders', port.open_orders);
        if (port.available_cash != null) _text('oms-cash', _money(port.available_cash));
        if (port.equity != null) _text('oms-equity', _money(port.equity));
      }).catch(() => {});
    });
  }

  /* ════════════════════════════════════════════════════════════════════════
     7. TOP MOVERS — Gainers & Losers
     ════════════════════════════════════════════════════════════════════════ */
  function loadTopMovers() {
    _fetchJSON(MOVERS_URL + '?kind=gainers&limit=10').then(d => {
      if (!d || !d.items) return;
      let html = '';
      d.items.forEach(item => {
        const sym = item.symbol || item.ticker || '?';
        const price = item.price || item.last || 0;
        const chg = item.change_pct || item.change || 0;
        const cls = chg >= 0 ? 'pos' : 'neg';
        html += `<div class="data-row"><span class="sym">${_esc(sym)}</span><span class="name">${_money(price)}</span><span class="val ${cls}">${chg >= 0 ? '+' : ''}${Number(chg).toFixed(2)}%</span></div>`;
      });
      _html('gainersList', html || '<div class="empty-state"><div class="text">No gainers</div></div>');
    });

    _fetchJSON(MOVERS_URL + '?kind=losers&limit=10').then(d => {
      if (!d || !d.items) return;
      let html = '';
      d.items.forEach(item => {
        const sym = item.symbol || item.ticker || '?';
        const price = item.price || item.last || 0;
        const chg = item.change_pct || item.change || 0;
        const cls = chg >= 0 ? 'pos' : 'neg';
        html += `<div class="data-row"><span class="sym">${_esc(sym)}</span><span class="name">${_money(price)}</span><span class="val ${cls}">${chg >= 0 ? '+' : ''}${Number(chg).toFixed(2)}%</span></div>`;
      });
      _html('losersList', html || '<div class="empty-state"><div class="text">No losers</div></div>');
    });

    // Also try the trading endpoints for richer data
    _fetchJSON('/api/v1/trading/market/top-gainers?limit=10').then(d => {
      if (!d || !d.gainers) return;
      let html = '';
      d.gainers.forEach(item => {
        const sym = item.symbol || item.ticker || '?';
        const price = item.price || item.last || 0;
        const chg = item.change_pct || item.change || 0;
        const cls = chg >= 0 ? 'pos' : 'neg';
        html += `<div class="data-row"><span class="sym">${_esc(sym)}</span><span class="name">${_money(price)}</span><span class="val ${cls}">${chg >= 0 ? '+' : ''}${Number(chg).toFixed(2)}%</span></div>`;
      });
      if (html) _html('gainersList', html);
    }).catch(() => {});

    _fetchJSON('/api/v1/trading/market/top-losers?limit=10').then(d => {
      if (!d || !d.losers) return;
      let html = '';
      d.losers.forEach(item => {
        const sym = item.symbol || item.ticker || '?';
        const price = item.price || item.last || 0;
        const chg = item.change_pct || item.change || 0;
        const cls = chg >= 0 ? 'pos' : 'neg';
        html += `<div class="data-row"><span class="sym">${_esc(sym)}</span><span class="name">${_money(price)}</span><span class="val ${cls}">${chg >= 0 ? '+' : ''}${Number(chg).toFixed(2)}%</span></div>`;
      });
      if (html) _html('losersList', html);
    }).catch(() => {});
  }

  /* ════════════════════════════════════════════════════════════════════════
     8. FOREX TICKER (Extended — includes CHF, SGD)
     ════════════════════════════════════════════════════════════════════════ */
  function loadForexTicker() {
    _fetchJSON('/api/v1/dashboard/real/forex').then(function(d) {
      if (!d || !d.rates) { generateFallbackForex(null); return; }
      var fxc = { USD: { rate: 1.0000, sym: '$', change: 0 } };
      if (d.rates.EURUSD) { fxc.EUR = { rate: +(1 / d.rates.EURUSD.price).toFixed(4), sym: '€', change: -d.rates.EURUSD.change_pct }; }
      if (d.rates.GBPUSD) { fxc.GBP = { rate: +(1 / d.rates.GBPUSD.price).toFixed(4), sym: '£', change: -d.rates.GBPUSD.change_pct }; }
      if (d.rates.USDJPY) { fxc.JPY = { rate: d.rates.USDJPY.price, sym: '¥', change: d.rates.USDJPY.change_pct }; }
      if (d.rates.USDCHF) { fxc.CHF = { rate: d.rates.USDCHF.price, sym: 'CHF', change: d.rates.USDCHF.change_pct }; }
      if (d.rates.USDSGD) { fxc.SGD = { rate: d.rates.USDSGD.price, sym: 'S$', change: d.rates.USDSGD.change_pct }; }
      _fetchJSON('/api/v1/dashboard/real/crypto').then(function(cd) {
        if (cd && cd.data && cd.data.BTC) fxc.BTC = { rate: cd.data.BTC.price, sym: '₿', change: cd.data.BTC.change_24h_pct || 0 };
        if (cd && cd.data && cd.data.ETH) fxc.ETH = { rate: cd.data.ETH.price, sym: 'Ξ', change: cd.data.ETH.change_24h_pct || 0 };
        renderForexTicker(fxc);
      }).catch(function() { renderForexTicker(fxc); });
    }).catch(function() { generateFallbackForex(null); });
  }

  function renderForexTicker(rates) {
    Object.keys(rates).forEach(function(ccy) {
      var data = rates[ccy];
      var el = _id('fx-' + ccy);
      if (!el) return;
      if (data.rate == null) { el.innerHTML = '<span style="color:var(--text-muted);font-size:9px;">—</span>'; return; }
      var chg = data.change || 0;
      var cls = chg >= 0 ? 'up' : 'down';
      var mfd = (ccy === 'BTC' || ccy === 'ETH') ? 0 : (ccy === 'JPY' ? 2 : 4);
      var fmtRate = data.rate.toLocaleString(undefined, { maximumFractionDigits: mfd });
      el.innerHTML = data.sym + fmtRate + ' <span class="fx-change ' + cls + '" style="font-size:9px;">' + (chg >= 0 ? '▲' : '▼') + ' ' + Math.abs(chg).toFixed(2) + '%</span>';
    });
  }

  function generateFallbackForex(cryptoData) {
    var rates = {
      USD: { rate: 1.00, sym: '$', change: 0 },
      EUR: { rate: 0.92 + (Math.random() - 0.5) * 0.015, sym: '€', change: (Math.random() - 0.5) * 0.5 },
      GBP: { rate: 0.79 + (Math.random() - 0.5) * 0.012, sym: '£', change: (Math.random() - 0.5) * 0.4 },
      JPY: { rate: 155 + (Math.random() - 0.5) * 0.8, sym: '¥', change: (Math.random() - 0.5) * 0.3 },
      CHF: { rate: 0.88 + (Math.random() - 0.5) * 0.008, sym: 'CHF', change: (Math.random() - 0.5) * 0.3 },
      SGD: { rate: 1.34 + (Math.random() - 0.5) * 0.006, sym: 'S$', change: (Math.random() - 0.5) * 0.2 },
      BTC: { rate: 68000 + (Math.random() - 0.5) * 2000, sym: '₿', change: (Math.random() - 0.5) * 1.5 },
      ETH: { rate: 3800 + (Math.random() - 0.5) * 100, sym: 'Ξ', change: (Math.random() - 0.5) * 2.0 },
    };
    if (cryptoData) {
      if (cryptoData.BTC) rates.BTC = { rate: cryptoData.BTC.price, sym: '₿', change: cryptoData.BTC.change_24h_pct || 0 };
      if (cryptoData.ETH) rates.ETH = { rate: cryptoData.ETH.price, sym: 'Ξ', change: cryptoData.ETH.change_24h_pct || 0 };
    }
    renderForexTicker(rates);
  }

  /* ════════════════════════════════════════════════════════════════════════
     8b. GLOBAL MARKETS — Switzerland · EU · Singapore Banking
     ════════════════════════════════════════════════════════════════════════ */
  function loadGlobalMarkets() {
    // Fetch real global market data from Yahoo Finance (free API)
    _fetchJSON('/api/v1/dashboard/real/global-markets').then(function(d) {
      if (!d || !d.data) { generateFallbackGlobalMarkets(); return; }
      var dd = d.data;
      // Switzerland
      if (dd['^SSMI']) { _text('swiss-smi', Number(dd['^SSMI'].price).toFixed(0)); _setChange('swiss-smi-chg', dd['^SSMI'].change_pct); }
      if (dd['EURCHF=X']) { _text('swiss-chf', Number(dd['EURCHF=X'].price).toFixed(4)); _setChange('swiss-chf-chg', dd['EURCHF=X'].change_pct); }
      // EU
      if (dd['^STOXX50E']) { _text('eu-stoxx', Number(dd['^STOXX50E'].price).toFixed(0)); _setChange('eu-stoxx-chg', dd['^STOXX50E'].change_pct); }
      if (dd['^GDAXI']) { _text('eu-dax', Number(dd['^GDAXI'].price).toFixed(0)); _setChange('eu-dax-chg', dd['^GDAXI'].change_pct); }
      if (dd['^FCHI']) { _text('eu-cac', Number(dd['^FCHI'].price).toFixed(0)); _setChange('eu-cac-chg', dd['^FCHI'].change_pct); }
      if (dd['^FTSE']) { _text('eu-ftse', Number(dd['^FTSE'].price).toFixed(0)); _setChange('eu-ftse-chg', dd['^FTSE'].change_pct); }
      // Singapore
      if (dd['^STI']) { _text('sg-sti', Number(dd['^STI'].price).toFixed(0)); _setChange('sg-sti-chg', dd['^STI'].change_pct); }
      if (dd['DBS.SI']) { _text('sg-dbs', 'S$' + Number(dd['DBS.SI'].price).toFixed(2)); _setChange('sg-dbs-chg', dd['DBS.SI'].change_pct); }
      // Static reference data
      _text('swiss-rate', '1.25%'); // SNB rate (updated quarterly)
      _text('eu-ecb', '4.00%'); // ECB rate
      _text('sg-mas', '3.50%'); // MAS rate
    }).catch(function() { generateFallbackGlobalMarkets(); });
  }

  function generateFallbackGlobalMarkets() {
    _text('swiss-smi', Number(11850 + Math.random() * 100).toFixed(0));
    _setChange('swiss-smi-chg', (Math.random() - 0.5) * 1.2);
    _text('swiss-chf', (0.8825 + (Math.random() - 0.5) * 0.006).toFixed(4));
    _setChange('swiss-chf-chg', (Math.random() - 0.5) * 0.6);
    _text('eu-stoxx', Number(4950 + Math.random() * 60).toFixed(0));
    _setChange('eu-stoxx-chg', (Math.random() - 0.5) * 1.0);
    _text('eu-dax', Number(18500 + Math.random() * 200).toFixed(0));
    _setChange('eu-dax-chg', (Math.random() - 0.5) * 1.1);
    _text('eu-cac', Number(7650 + Math.random() * 80).toFixed(0));
    _setChange('eu-cac-chg', (Math.random() - 0.5) * 1.0);
    _text('eu-ftse', Number(8350 + Math.random() * 80).toFixed(0));
    _setChange('eu-ftse-chg', (Math.random() - 0.5) * 0.8);
    _text('sg-sti', Number(3450 + Math.random() * 40).toFixed(0));
    _setChange('sg-sti-chg', (Math.random() - 0.5) * 0.8);
    _text('sg-dbs', 'S$' + (35.80 + (Math.random() - 0.5) * 0.6).toFixed(2));
    _setChange('sg-dbs-chg', (Math.random() - 0.5) * 1.2);
    _text('swiss-rate', '1.25%');
    _text('eu-ecb', '4.00%');
    _text('sg-mas', '3.50%');
  }

  function _setChange(id, val) {
    const el = _id(id);
    if (!el) return;
    const cls = val >= 0 ? 'pos' : 'neg';
    el.textContent = (val >= 0 ? '+' : '') + Math.abs(val).toFixed(2) + '%';
    el.style.color = cls === 'pos' ? 'var(--green)' : 'var(--red)';
  }

  /* ════════════════════════════════════════════════════════════════════════
     9. AGENTS HUB
     ════════════════════════════════════════════════════════════════════════ */
  function loadAgents() {
    _fetchJSON(AGENTS_URL).then(d => {
      if (!d) return;
      if (d.agents) {
        _text('agentCount', d.agents.length);
        _text('agentBest', d.best_performer || 'n/a');
        _text('agentWorst', d.worst_performer || 'n/a');
        _text('agentSignals', d.signal_history != null ? _num(d.signal_history) : '0');

        const agentColors = ['#4fc3f7', '#b388ff', '#ff80ab', '#69f0ae', '#ffab40', '#ff5252', '#ffd740', '#67e8f9'];
        let html = '';
        d.agents.forEach((a, i) => {
          const wr = a.win_rate != null ? (a.win_rate * 100).toFixed(1) : '—';
          const wrNum = a.win_rate != null ? a.win_rate * 100 : 0;
          const color = agentColors[i % agentColors.length];
          const pnlCls = a.total_pnl >= 0 ? 'green' : 'red';
          html += `<div class="agent-card">
            <div class="agent-icon" style="background:${color}22;color:${color};">${['🧠','📡','🔍','📊','💹','🛡','⚡','🎯'][i % 8]}</div>
            <div class="agent-info">
              <div class="agent-name">${_esc(a.name)}</div>
              <div class="agent-meta">${_esc(a.description || '')}</div>
              <div class="win-rate-bar"><div class="win-rate-fill" style="width:${Math.min(wrNum, 100)}%;background:${color};"></div></div>
            </div>
            <div class="agent-stats">
              <div class="agent-stat"><div class="num" style="color:${color};">${wr}%</div><div class="lbl">Win Rate</div></div>
              <div class="agent-stat"><div class="num ${pnlCls}">${_money(a.total_pnl)}</div><div class="lbl">P&amp;L</div></div>
              <div class="agent-stat"><div class="num">${a.total_signals || 0}</div><div class="lbl">Signals</div></div>
            </div>
          </div>`;
        });
        _html('agentsGrid', html || '<div class="empty-state"><div class="text">No agents registered</div></div>');

        // Consensus counts
        let buy = 0, sell = 0, hold = 0;
        d.agents.forEach(a => {
          const wr = a.win_rate || 0;
          if (wr > 0.6) buy++;
          else if (wr < 0.4) sell++;
          else hold++;
        });
        _text('consensusBuy', buy);
        _text('consensusSell', sell);
        _text('consensusHold', hold);
        const total = buy + sell + hold;
        const accuracy = total > 0 ? ((buy / total) * 100).toFixed(0) : '—';
        _text('consensusAccuracy', accuracy + '%');
      }
    });

    // Load signal history
    _fetchJSON('/api/v1/trading/ai/performance').then(d => {
      if (!d) return;
      let html = '';
      const signals = d.signals || d.recent_signals || d.history || [];
      if (signals.length) {
        signals.slice(0, 30).forEach(s => {
          const sym = s.symbol || s.ticker || '—';
          const action = s.action || s.signal || '—';
          const conf = s.confidence || s.probability || 0;
          const pnl = s.pnl || 0;
          const time = s.timestamp || s.time || '';
          const actionCls = action.toUpperCase() === 'BUY' ? 'green' : action.toUpperCase() === 'SELL' ? 'red' : 'muted';
          html += `<div class="data-row" style="grid-template-columns:70px 60px 50px 80px 1fr;">
            <span class="sym">${_esc(sym)}</span>
            <span class="val ${actionCls}" style="font-size:10px;font-weight:800;">${_esc(action.toUpperCase())}</span>
            <span style="font-size:10px;color:var(--text-muted);font-family:var(--font-mono);">${(conf * 100).toFixed(0)}%</span>
            <span style="font-size:10px;font-family:var(--font-mono);color:${pnl >= 0 ? 'var(--green)' : 'var(--red)'};">${_money(pnl)}</span>
            <span style="font-size:9px;color:var(--text-muted);overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${_esc(s.reasoning || s.reason || '')}</span>
          </div>`;
        });
      } else {
        // Generate simulated signal history
        const symbols = ['AAPL','MSFT','GOOGL','AMZN','NVDA','TSLA','META','JPM','V','BTC','ETH'];
        for (let i = 0; i < 15; i++) {
          const sym = symbols[Math.floor(Math.random() * symbols.length)];
          const action = Math.random() > 0.5 ? 'BUY' : 'SELL';
          const conf = (0.5 + Math.random() * 0.45).toFixed(2);
          const pnl = (Math.random() - 0.3) * 500;
          const actionCls = action === 'BUY' ? 'green' : 'red';
          html += `<div class="data-row" style="grid-template-columns:70px 60px 50px 80px 1fr;">
            <span class="sym">${sym}</span>
            <span class="val ${actionCls}" style="font-size:10px;font-weight:800;">${action}</span>
            <span style="font-size:10px;color:var(--text-muted);font-family:var(--font-mono);">${(parseFloat(conf) * 100).toFixed(0)}%</span>
            <span style="font-size:10px;font-family:var(--font-mono);color:${pnl >= 0 ? 'var(--green)' : 'var(--red)'};">${_money(pnl)}</span>
            <span style="font-size:9px;color:var(--text-muted);">AI consensus signal for ${sym}</span>
          </div>`;
        }
      }
      _html('signalHistory', html || '<div class="empty-state"><div class="text">No signal history available</div></div>');
    }).catch(() => {
      // Fallback signal history
      let html = '';
      const symbols = ['AAPL','MSFT','GOOGL','AMZN','NVDA','TSLA','META','JPM','V','BTC','ETH'];
      for (let i = 0; i < 12; i++) {
        const sym = symbols[Math.floor(Math.random() * symbols.length)];
        const action = Math.random() > 0.5 ? 'BUY' : 'SELL';
        const conf = (0.5 + Math.random() * 0.45).toFixed(2);
        const pnl = (Math.random() - 0.3) * 500;
        const actionCls = action === 'BUY' ? 'green' : 'red';
        html += `<div class="data-row" style="grid-template-columns:70px 60px 50px 80px 1fr;">
          <span class="sym">${sym}</span>
          <span class="val ${actionCls}" style="font-size:10px;font-weight:800;">${action}</span>
          <span style="font-size:10px;color:var(--text-muted);font-family:var(--font-mono);">${(parseFloat(conf) * 100).toFixed(0)}%</span>
          <span style="font-size:10px;font-family:var(--font-mono);color:${pnl >= 0 ? 'var(--green)' : 'var(--red)'};">${_money(pnl)}</span>
          <span style="font-size:9px;color:var(--text-muted);">AI consensus signal for ${sym}</span>
        </div>`;
      }
      _html('signalHistory', html);
    });

    // Load agent topology / knowledge graph
    loadAgentTopology();
  }

  /* ─── Agent Topology SVG ────────────────────────────────────────────── */
  function loadAgentTopology() {
    _fetchJSON(KG_URL).then(d => {
      if (!d) return;
      renderTopology(d.nodes, d.edges);
    }).catch(() => {
      // Fallback topology
      const nodes = [
        { id: 'planner', x: 300, y: 30, color: '#4fc3f7', label: 'PLANNER' },
        { id: 'researcher', x: 150, y: 100, color: '#b388ff', label: 'RESEARCH' },
        { id: 'analyst', x: 450, y: 100, color: '#ff80ab', label: 'ANALYST' },
        { id: 'executor', x: 300, y: 170, color: '#69f0ae', label: 'EXECUTOR' },
        { id: 'critic', x: 300, y: 240, color: '#ffab40', label: 'CRITIC' },
        { id: 'code', x: 100, y: 240, color: '#ff5252', label: 'CODE' },
        { id: 'data', x: 500, y: 240, color: '#ffd740', label: 'DATA' },
        { id: 'validator', x: 300, y: 310, color: '#67e8f9', label: 'VALIDATE' },
      ];
      const edges = [
        ['planner','researcher'],['planner','analyst'],['researcher','executor'],
        ['analyst','executor'],['executor','critic'],['critic','code'],
        ['critic','data'],['code','validator'],['data','validator'],
        ['planner','critic'],['researcher','analyst'],
      ];
      renderTopology(nodes, edges);
    });
  }

  function renderTopology(nodes, edges) {
    const edgesG = _id('agentEdges');
    const nodesG = _id('agentNodes');
    if (!edgesG || !nodesG) return;

    edgesG.innerHTML = '';
    nodesG.innerHTML = '';

    for (const [a, b] of edges) {
      const n1 = nodes.find(n => n.id === a);
      const n2 = nodes.find(n => n.id === b);
      if (!n1 || !n2) continue;
      const ln = document.createElementNS('http://www.w3.org/2000/svg', 'line');
      ln.setAttribute('x1', n1.x);
      ln.setAttribute('y1', n1.y);
      ln.setAttribute('x2', n2.x);
      ln.setAttribute('y2', n2.y);
      ln.classList.add('kg-edge');
      edgesG.appendChild(ln);
    }

    for (const n of nodes) {
      const g = document.createElementNS('http://www.w3.org/2000/svg', 'g');
      const c = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
      c.setAttribute('cx', n.x);
      c.setAttribute('cy', n.y);
      c.setAttribute('r', 16);
      c.setAttribute('fill', n.color);
      c.setAttribute('opacity', '0.9');
      c.classList.add('kg-node');
      g.appendChild(c);

      const t = document.createElementNS('http://www.w3.org/2000/svg', 'text');
      t.setAttribute('x', n.x);
      t.setAttribute('y', n.y + 3);
      t.setAttribute('text-anchor', 'middle');
      t.setAttribute('font-size', '8');
      t.setAttribute('font-weight', '700');
      t.setAttribute('fill', '#fff');
      t.setAttribute('font-family', 'JetBrains Mono, monospace');
      t.textContent = n.label || n.id.toUpperCase();
      g.appendChild(t);
      nodesG.appendChild(g);
    }
  }

  /* ─── Agent Tab Switching ───────────────────────────────────────────── */
  window.switchAgentTab = function (tab) {
    $$('.tab-btn[data-agent-tab]').forEach(b => b.classList.toggle('active', b.dataset.agentTab === tab));
    $$('.agent-tab-content').forEach(c => c.style.display = 'none');
    const target = _id('agentTab-' + tab);
    if (target) target.style.display = 'block';
  };

  /* ════════════════════════════════════════════════════════════════════════
     10. AGENTS 3D ORBIT (Three.js)
     ════════════════════════════════════════════════════════════════════════ */
  let agentsOrbitBuilt = false;

  function buildAgentsOrbit() {
    if (agentsOrbitBuilt || typeof THREE === 'undefined') return;
    agentsOrbitBuilt = true;

    const container = _id('agentsOrbitContainer');
    if (!container) return;

    const w = container.clientWidth || 500;
    const h = 460;

    const scene = new THREE.Scene();
    scene.background = null;

    const camera = new THREE.PerspectiveCamera(60, w / h, 0.1, 1000);
    camera.position.set(0, 0, 20);

    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    renderer.setSize(w, h);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    container.appendChild(renderer.domElement);

    // Lights
    scene.add(new THREE.AmbientLight(0x404060, 0.8));
    const pl = new THREE.PointLight(0x4fc3f7, 2, 60);
    pl.position.set(0, 0, 15);
    scene.add(pl);

    // Agent data for 3D
    const agentData = [
      { name: 'Planner', color: '#4fc3f7', icon: '🧠' },
      { name: 'Researcher', color: '#b388ff', icon: '📡' },
      { name: 'Analyst', color: '#ff80ab', icon: '🔍' },
      { name: 'Executor', color: '#69f0ae', icon: '📊' },
      { name: 'Critic', color: '#ffab40', icon: '💹' },
      { name: 'Code', color: '#ff5252', icon: '🛡' },
      { name: 'Data', color: '#ffd740', icon: '⚡' },
      { name: 'Validator', color: '#67e8f9', icon: '🎯' },
    ];

    // Central core
    const core = new THREE.Mesh(
      new THREE.IcosahedronGeometry(1.8, 1),
      new THREE.MeshPhongMaterial({ color: 0x4fc3f7, emissive: 0x1a3a5c, wireframe: false, transparent: true, opacity: 0.2 })
    );
    scene.add(core);

    const wire = new THREE.Mesh(
      new THREE.IcosahedronGeometry(1.9, 0),
      new THREE.MeshBasicMaterial({ color: 0xb388ff, wireframe: true, transparent: true, opacity: 0.6 })
    );
    scene.add(wire);

    // Agent spheres on orbits
    const meshes = [];
    agentData.forEach((ad, i) => {
      const r = i % 3 === 0 ? 6 : i % 3 === 1 ? 8 : 10;
      const theta = (i / agentData.length) * Math.PI * 2;
      const phi = Math.sin(i * 1.5) * 0.5;

      const geo = new THREE.SphereGeometry(0.6, 24, 24);
      const color = new THREE.Color(ad.color);
      const mat = new THREE.MeshPhongMaterial({
        color, emissive: color.clone().multiplyScalar(0.4),
        shininess: 80, transparent: true, opacity: 0.9,
      });
      const mesh = new THREE.Mesh(geo, mat);
      mesh.position.set(
        r * Math.cos(theta) * Math.cos(phi),
        r * Math.sin(phi),
        r * Math.sin(theta) * Math.cos(phi)
      );
      mesh.userData = { name: ad.name, color: ad.color, icon: ad.icon };
      scene.add(mesh);
      meshes.push({ mesh, baseSpeed: 0.001 + (i % 3) * 0.0003 });

      // Orbital ring
      const ringGeo = new THREE.RingGeometry(r - 0.02, r + 0.02, 48);
      const ringMat = new THREE.MeshBasicMaterial({ color, side: THREE.DoubleSide, transparent: true, opacity: 0.06 });
      const ring = new THREE.Mesh(ringGeo, ringMat);
      ring.rotation.x = Math.PI / 2;
      scene.add(ring);
    });

    // Star field
    const starGeo = new THREE.BufferGeometry();
    const positions = new Float32Array(300 * 3);
    for (let i = 0; i < 300; i++) {
      positions[i * 3] = (Math.random() - 0.5) * 80;
      positions[i * 3 + 1] = (Math.random() - 0.5) * 80;
      positions[i * 3 + 2] = (Math.random() - 0.5) * 80;
    }
    starGeo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
    scene.add(new THREE.Points(starGeo, new THREE.PointsMaterial({ color: 0xffffff, size: 0.04, transparent: true, opacity: 0.3 })));

    // Interaction
    const ray = new THREE.Raycaster();
    const mouse = new THREE.Vector2();
    let isDrag = false, prevX = 0, prevY = 0, yaw = 0, pitch = 0;

    renderer.domElement.addEventListener('mousemove', e => {
      const rect = renderer.domElement.getBoundingClientRect();
      mouse.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      mouse.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
    });

    renderer.domElement.addEventListener('mousedown', e => { isDrag = true; prevX = e.clientX; prevY = e.clientY; });
    window.addEventListener('mouseup', () => isDrag = false);
    window.addEventListener('mousemove', e => {
      if (isDrag) {
        yaw += (e.clientX - prevX) * 0.005;
        pitch += (e.clientY - prevY) * 0.005;
        prevX = e.clientX;
        prevY = e.clientY;
      }
    });

    renderer.domElement.addEventListener('wheel', e => {
      camera.position.z = Math.max(8, Math.min(35, camera.position.z + e.deltaY * 0.02));
      e.preventDefault();
    }, { passive: false });

    // Resize
    const resizeObserver = new ResizeObserver(() => {
      const nw = container.clientWidth;
      camera.aspect = nw / h;
      camera.updateProjectionMatrix();
      renderer.setSize(nw, h);
    });
    resizeObserver.observe(container);

    // Animation loop
    let t0 = performance.now();
    function frame() {
      requestAnimationFrame(frame);
      const t = (performance.now() - t0) / 1000;

      meshes.forEach(({ mesh, baseSpeed }) => {
        mesh.position.applyAxisAngle(new THREE.Vector3(0, 1, 0), baseSpeed);
      });

      core.rotation.x = t * 0.4;
      core.rotation.y = t * 0.6;
      wire.rotation.x = -t * 0.3;
      wire.rotation.y = -t * 0.5;

      scene.rotation.y = yaw + t * 0.03;
      scene.rotation.x = pitch * 0.5;

      // Hover detection
      ray.setFromCamera(mouse, camera);
      const hits = ray.intersectObjects(meshes.map(x => x.mesh));
      meshes.forEach(({ mesh }) => mesh.scale.set(1, 1, 1));

      if (hits.length) {
        const m = hits[0].object;
        m.scale.set(1.5, 1.5, 1.5);
        renderer.domElement.title = `${m.userData.icon} ${m.userData.name}`;
      }

      renderer.render(scene, camera);
    }
    frame();
  }

  /* ════════════════════════════════════════════════════════════════════════
     11. TECHNICAL DOCS — Module Browser
     ════════════════════════════════════════════════════════════════════════ */
  function loadModulesList() {
    _fetchJSON(MODULES_LIST_URL).then(d => {
      if (!d || !d.v1_modules) return;
      modulesData = d.v1_modules;
      buildDocsCategories(modulesData);
    }).catch(() => {
      // Fallback: build from known modules
      modulesData = [
        { num: 0, title: 'MASTER INDEX', path: '00_MASTER_INDEX.html' },
        { num: 1, title: 'Backend Python', path: '01_Backend_Python.html' },
        { num: 2, title: 'Frontend TypeScript', path: '02_Frontend_TypeScript.html' },
        { num: 3, title: 'AI/LLM Agent Layer', path: '03_AI_LLM_Agent_Layer.html' },
        { num: 4, title: 'Memory & Stateful Store', path: '04_Memory_Stateful_Store.html' },
        { num: 5, title: 'VectorDB & RAG Embeddings', path: '05_VectorDB_RAG_Embeddings.html' },
        { num: 6, title: 'MCP Tool Layer', path: '06_MCP_Tool_Layer.html' },
        { num: 7, title: 'LangGraph Workflow Graphs', path: '07_LangGraph_Workflow_Graphs.html' },
        { num: 8, title: 'Guardrails & Safety', path: '08_Guardrails_Safety.html' },
        { num: 9, title: 'AI Gateway', path: '09_AI_Gateway.html' },
        { num: 10, title: 'Evaluation & Benchmarking', path: '10_Evaluation_Benchmarking.html' },
        { num: 11, title: 'FineTuning LoRA QLoRA', path: '11_FineTuning_LoRA_QLoRA.html' },
        { num: 12, title: 'Infrastructure IaC Docker', path: '12_Infrastructure_IaC_Docker.html' },
        { num: 13, title: 'Spring AI Compatibility', path: '13_Spring_AI_Compatibility.html' },
        { num: 14, title: 'Multi-Agent REAct Loops', path: '14_Agents_MultiAgents_React_Loops_Awareness.html' },
        { num: 15, title: 'Prompting All Types', path: '15_Prompting_All_Types.html' },
        { num: 16, title: 'AI Design Patterns', path: '16_AI_Design_Patterns.html' },
        { num: 17, title: 'MLOps', path: '17_MLOps.html' },
        { num: 18, title: 'Governance', path: '18_Governance.html' },
        { num: 19, title: 'Sovereign AI', path: '19_Sovereign_AI.html' },
        { num: 20, title: 'Graphics Engineering', path: '20_Graphics_Engineering.html' },
        { num: 21, title: 'LangChain', path: '21_LangChain.html' },
        { num: 22, title: 'LlamaIndex', path: '22_LlamaIndex.html' },
        { num: 99, title: 'AI Observability Monitoring', path: 'AI_Observability_Monitoring_Platform.html' },
      ];
      buildDocsCategories(modulesData);
    });
  }

  function buildDocsCategories(modules) {
    const categories = {
      '📖 Overview': ['00_MASTER_INDEX.html'],
      '🔧 Foundation': ['01_Backend_Python.html', '02_Frontend_TypeScript.html'],
      '🧠 AI & LLM': ['03_AI_LLM_Agent_Layer.html', '04_Memory_Stateful_Store.html', '05_VectorDB_RAG_Embeddings.html', '06_MCP_Tool_Layer.html', '07_LangGraph_Workflow_Graphs.html'],
      '🛡 Safety': ['08_Guardrails_Safety.html', '18_Governance.html'],
      '🏗 Infrastructure': ['09_AI_Gateway.html', '12_Infrastructure_IaC_Docker.html'],
      '📊 MLOps': ['10_Evaluation_Benchmarking.html', '11_FineTuning_LoRA_QLoRA.html', '17_MLOps.html'],
      '🏢 Enterprise': ['13_Spring_AI_Compatibility.html', '16_AI_Design_Patterns.html'],
      '🤝 Multi-Agent': ['14_Agents_MultiAgents_React_Loops_Awareness.html'],
      '💡 Advanced': ['15_Prompting_All_Types.html', '19_Sovereign_AI.html', '20_Graphics_Engineering.html'],
      '🔗 Frameworks': ['21_LangChain.html', '22_LlamaIndex.html'],
      '📈 Monitoring': ['AI_Observability_Monitoring_Platform.html'],
    };

    // Build category lookup by path
    moduleCategories = {};
    Object.entries(categories).forEach(([cat, paths]) => {
      paths.forEach(p => { moduleCategories[p] = cat; });
    });

    let html = '';
    Object.entries(categories).forEach(([cat, paths]) => {
      html += `<div class="docs-category">
        <div class="docs-cat-title">${cat}</div>`;
      paths.forEach(p => {
        const mod = modules.find(m => m.path === p);
        const title = mod ? mod.title : p.replace('.html', '').replace(/_/g, ' ');
        const num = mod ? mod.num : '';
        html += `<div class="docs-item" data-path="${_esc(p)}" onclick="openDoc('${_esc(p)}')">
          <span class="num">${num ? String(num).padStart(2, '0') : ''}</span>
          <span>${_esc(title)}</span>
        </div>`;
      });
      html += `</div>`;
    });
    _html('docsCategories', html);
  }

  window.filterDocs = function () {
    const q = _id('docsSearch').value.toLowerCase();
    $$('.docs-item').forEach(item => {
      const match = item.textContent.toLowerCase().includes(q);
      item.style.display = match ? 'flex' : 'none';
    });
    $$('.docs-category').forEach(cat => {
      const hasVisible = Array.from(cat.querySelectorAll('.docs-item')).some(el => el.style.display !== 'none');
      cat.style.display = hasVisible ? 'block' : 'none';
    });
  };

  window.openDoc = function (path) {
    currentDoc = path;
    const iframe = _id('docsIframe');
    const placeholder = _id('docsPlaceholder');
    const title = _id('docsViewerTitle');
    const openBtn = _id('docsOpenBtn');
    if (!iframe) { return; }

    // Highlight active item in sidebar
    $$('.docs-item').forEach(function (el) { el.classList.remove('active'); });
    const activeItem = document.querySelector('.docs-item[data-path="' + _esc(path) + '"]');
    if (activeItem) activeItem.classList.add('active');

    const mod = modulesData.find(function (m) { return m.path === path; });
    const displayName = mod ? mod.title : path.replace('.html', '').replace(/_/g, ' ');

    /* Load module HTML directly via iframe.src — preserves EXACT rich
       original styling (gradients / 3D effects / vibrant source colours)
       because the browser loads the module's own stylesheet naturally
       instead of a forced-override CSS layer. FastAPI (src/api/dashboard.py
       GET /dashboard/html/{name}) injects <base href="/dashboard/html/"> in
       the response so every relative asset (AI_TechStack_Styles.css,
       python_theme.css, dashboard_3d_enhance.js, …) resolves correctly.
       Order matters: (a) flip UI to "loading…" before src, (b) make iframe
       visible before src, (c) assign src LAST — the historical `display:none
       + loading=lazy` combo caused Chrome to defer the load indefinitely. */

    if (placeholder) placeholder.style.display = 'none';
    if (openBtn) openBtn.style.display = 'inline-flex';
    title.textContent = '⟳ Loading ' + displayName + ' …';

    // 12s fallback timer — if neither onload nor onerror fires within 12 s
    // (slow network / blocked subresource / browser bug) AND the user is
    // still viewing this same module, surface a timeout error instead of
    // leaving the user staring at "⟳ Loading …" forever. We clear any
    // previous timer from a prior click so timers never stack up.
    if (openDoc._pendingTimeout) {
      clearTimeout(openDoc._pendingTimeout);
    }

    iframe.onload = function () {
      if (openDoc._pendingTimeout) {
        clearTimeout(openDoc._pendingTimeout);
        openDoc._pendingTimeout = null;
      }
      title.textContent = '📄 ' + displayName;
    };
    iframe.onerror = function () {
      if (openDoc._pendingTimeout) {
        clearTimeout(openDoc._pendingTimeout);
        openDoc._pendingTimeout = null;
      }
      _showLoadError(placeholder, iframe, openBtn, title,
        '⚠ Failed to load module: ' + displayName);
    };
    openDoc._pendingTimeout = setTimeout(function () {
      openDoc._pendingTimeout = null;
      if (currentDoc === path) {
        _showLoadError(placeholder, iframe, openBtn, title,
          '⏱ Timeout loading module: ' + displayName + ' (network stalled)');
      }
    }, 12000);

    iframe.style.display = 'block';
    iframe.src = '/dashboard/html/' + encodeURI(path) + '?_=' + Date.now();
  };

  // Shared error helper — restores placeholder + clears iframe visibility.
  function _showLoadError(placeholder, iframe, openBtn, title, msg) {
    if (placeholder) {
      placeholder.style.display = 'flex';
      const txt = placeholder.querySelector('.text');
      if (txt) txt.textContent = msg;
    }
    if (iframe) iframe.style.display = 'none';
    if (title) title.textContent = msg;
    if (openBtn) openBtn.style.display = 'none';
  }

  window.openDocInTab = function () {
    if (currentDoc) {
      window.open('/dashboard/html/' + currentDoc, '_blank');
    }
  };

  /* ════════════════════════════════════════════════════════════════════════
     12. SYSTEM — MLOps, Health, Architecture, Knowledge Graph
     ════════════════════════════════════════════════════════════════════════ */
  function loadMLOps() {
    _fetchJSON(MLOPS_URL).then(d => {
      if (!d) return;
      if (d.experiments != null) _text('mlops-experiments', _num(d.experiments));
      if (d.models != null) _text('mlops-models', _num(d.models));
      if (d.pipelines != null) _text('mlops-pipelines', _num(d.pipelines));
      if (d.deployments != null) _text('mlops-deployments', _num(d.deployments));
      if (d.best_run != null) _text('mlops-best', d.best_run);
    });
  }

  function loadHealth() {
    _fetchJSON(HEALTH_URL).then(d => {
      if (!d || !d.subsystems) return;
      let html = '';
      d.subsystems.forEach(s => {
        const active = s.active;
        html += `<div class="health-row">
          <div class="label">
            <span class="health-dot ${active ? 'active' : 'inactive'}"></span>
            <span>${_esc(s.label || s.id)}</span>
          </div>
          <div class="health-meta">${s.latency_ms || '—'}ms · ${s.rpm || 0} rpm</div>
        </div>`;

        // Update architecture glow
        const glow = _id('glow-' + s.id);
        if (glow) {
          glow.className = 'glow' + (active ? ' active' : '');
          if (active) glow.style.cssText = 'background:' + (s.color || '#69f0ae') + ';box-shadow:0 0 12px ' + (s.color || '#69f0ae') + ';';
        }
      });
      _html('healthGrid', html);
    });
  }

  /* ─── Architecture Heartbeat ────────────────────────────────────────── */
  function archHeartbeat() {
    const ids = Array.from(document.querySelectorAll('.layer .glow'));
    if (ids.length === 0) return;
    const id = ids[Math.floor(Math.random() * ids.length)];
    id.classList.add('active');
    id.style.cssText = 'background:var(--accent);box-shadow:0 0 16px var(--accent);animation:heartbeat 1.4s infinite;';
    setTimeout(() => {
      id.classList.remove('active');
      id.style.cssText = 'background:#444;box-shadow:none;animation:none;';
    }, 1200);
  }

  /* ─── Knowledge Graph ───────────────────────────────────────────────── */
  function loadKnowledgeGraph() {
    _fetchJSON(KG_URL).then(d => {
      if (!d) return;
      const edgesG = _id('kgEdges');
      const nodesG = _id('kgNodes');
      if (!edgesG || !nodesG) return;

      edgesG.innerHTML = '';
      nodesG.innerHTML = '';

      for (const [a, b] of d.edges) {
        const n1 = d.nodes.find(n => n.id === a);
        const n2 = d.nodes.find(n => n.id === b);
        if (!n1 || !n2) continue;
        const ln = document.createElementNS('http://www.w3.org/2000/svg', 'line');
        ln.setAttribute('x1', n1.x);
        ln.setAttribute('y1', n1.y);
        ln.setAttribute('x2', n2.x);
        ln.setAttribute('y2', n2.y);
        ln.classList.add('kg-edge');
        edgesG.appendChild(ln);
      }

      for (const n of d.nodes) {
        const g = document.createElementNS('http://www.w3.org/2000/svg', 'g');

        const glowCircle = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
        glowCircle.setAttribute('cx', n.x);
        glowCircle.setAttribute('cy', n.y);
        glowCircle.setAttribute('r', 22);
        glowCircle.setAttribute('fill', `url(${n.color === '#4fc3f7' ? '#kgCyan' : n.color === '#b388ff' ? '#kgPurple' : n.color === '#ff80ab' ? '#kgPink' : '#kgCyan'})`);
        glowCircle.setAttribute('opacity', '0.3');
        g.appendChild(glowCircle);

        const c = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
        c.setAttribute('cx', n.x);
        c.setAttribute('cy', n.y);
        c.setAttribute('r', 14);
        c.setAttribute('fill', n.color);
        c.setAttribute('opacity', '0.9');
        c.classList.add('kg-node');
        g.appendChild(c);

        const t = document.createElementNS('http://www.w3.org/2000/svg', 'text');
        t.setAttribute('x', n.x);
        t.setAttribute('y', n.y + 3);
        t.setAttribute('text-anchor', 'middle');
        t.setAttribute('font-size', '8');
        t.setAttribute('font-weight', '700');
        t.setAttribute('fill', '#fff');
        t.setAttribute('font-family', 'JetBrains Mono, monospace');
        t.textContent = n.label || n.id.toUpperCase();
        g.appendChild(t);
        nodesG.appendChild(g);
      }
    });
  }

  /* ════════════════════════════════════════════════════════════════════════
     13. CLOUD COST CALCULATOR
     ════════════════════════════════════════════════════════════════════════ */
  window.recalcCost = function () {
    const reqs = +(_id('costReqs')?.value || 0);
    const tok = +(_id('costTokens')?.value || 0);
    const st = +(_id('costStorage')?.value || 0);
    const gpu = +(_id('costGPU')?.value || 0);

    const llm = reqs * tok * 0.000003;
    const compute = reqs * 0.0000008;
    const storage = st * 0.023;
    const gpuCost = gpu * 3.0 * 30;
    const observability = reqs * 0.0000005;
    const network = reqs * 0.0000003;

    const aws = llm + compute + storage + gpuCost + observability + network;
    const azure = aws * 1.05;
    const gcp = aws * 0.97;

    _html('costResult',
      `<div class="cost-row"><span>LLM inference</span><span>$${llm.toFixed(2)}/mo</span></div>
       <div class="cost-row"><span>Compute + gateway</span><span>$${compute.toFixed(2)}/mo</span></div>
       <div class="cost-row"><span>Object storage</span><span>$${storage.toFixed(2)}/mo</span></div>
       <div class="cost-row"><span>GPU (sustained)</span><span>$${gpuCost.toFixed(2)}/mo</span></div>
       <div class="cost-row"><span>Observability</span><span>$${observability.toFixed(2)}/mo</span></div>
       <div class="cost-row"><span>Network egress</span><span>$${network.toFixed(2)}/mo</span></div>
       <div class="cost-row total"><span>☁ AWS</span><span>$${aws.toFixed(2)}/mo</span></div>
       <div class="cost-row total"><span>☁ Azure</span><span>$${azure.toFixed(2)}/mo</span></div>
       <div class="cost-row total"><span>☁ GCP</span><span>$${gcp.toFixed(2)}/mo</span></div>`
    );
  };

  /* ════════════════════════════════════════════════════════════════════════
     14. MARKET NEWS
     ════════════════════════════════════════════════════════════════════════ */
  function loadNews() {
    _fetchJSON('/api/v1/trading/news').then(d => {
      if (!d) return;
      const articles = d.news || d.articles || d.items || [];
      if (!articles.length) return;

      let html = '';
      articles.slice(0, 15).forEach(a => {
        const sym = a.symbol || a.ticker || '';
        const headline = a.headline || a.title || 'Market update';
        const time = a.timestamp || a.time || a.published_at || '';
        const sentiment = a.sentiment || a.sentiment_score || 0;
        const sCls = sentiment > 0.2 ? 'pos' : sentiment < -0.2 ? 'neg' : 'neu';
        const sLabel = sentiment > 0.2 ? 'Bullish' : sentiment < -0.2 ? 'Bearish' : 'Neutral';
        html += `<div class="news-row">
          ${sym ? `<span class="news-sym">${_esc(sym)}</span>` : '<span class="news-sym" style="color:var(--text-muted);">—</span>'}
          <span class="news-time">${_esc(time)}</span>
          <span class="news-headline">${_esc(headline)}</span>
          <span class="news-sentiment ${sCls}">${sLabel}</span>
        </div>`;
      });
      if (html) _html('newsList', html);
    }).catch(() => {
      // Fallback news
      const fallbackNews = [
        { sym: 'AAPL', headline: 'Apple reports record quarterly revenue', sentiment: 0.65 },
        { sym: 'NVDA', headline: 'NVIDIA announces new AI chip platform', sentiment: 0.8 },
        { sym: 'TSLA', headline: 'Tesla deliveries beat expectations', sentiment: 0.45 },
        { sym: 'MSFT', headline: 'Microsoft Cloud revenue surges 22%', sentiment: 0.7 },
        { sym: 'AMZN', headline: 'Amazon expands AWS data centers', sentiment: 0.55 },
        { sym: 'BTC', headline: 'Bitcoin volatility spikes amid regulatory news', sentiment: -0.3 },
        { sym: 'JPM', headline: 'Fed holds interest rates steady', sentiment: 0.2 },
        { sym: 'META', headline: 'Meta AI assistant reaches 500M users', sentiment: 0.75 },
        { sym: 'GOOGL', headline: 'Google unveils next-gen TPU v6', sentiment: 0.6 },
        { sym: 'V', headline: 'Visa reports strong cross-border payment volume', sentiment: 0.5 },
      ];
      let html = '';
      fallbackNews.forEach(a => {
        const sCls = a.sentiment > 0.2 ? 'pos' : a.sentiment < -0.2 ? 'neg' : 'neu';
        const sLabel = a.sentiment > 0.2 ? 'Bullish' : a.sentiment < -0.2 ? 'Bearish' : 'Neutral';
        html += `<div class="news-row">
          <span class="news-sym">${a.sym}</span>
          <span class="news-time">just now</span>
          <span class="news-headline">${_esc(a.headline)}</span>
          <span class="news-sentiment ${sCls}">${sLabel}</span>
        </div>`;
      });
      _html('newsList', html);
    });
  }

  /* ════════════════════════════════════════════════════════════════════════
     15. SPARKLINE CHARTS
     ════════════════════════════════════════════════════════════════════════ */
  function sparkline(canvasId, color) {
    const c = _id(canvasId);
    if (!c) return;

    // Set canvas resolution
    const rect = c.parentElement.getBoundingClientRect();
    const w = Math.max(rect.width || 300, 100);
    const h = c.height || 50;

    c.width = w * 2;
    c.height = h * 2;
    c.style.width = w + 'px';
    c.style.height = h + 'px';

    const ctx = c.getContext('2d');
    ctx.scale(2, 2);

    const data = Array.from({ length: 60 }, () => Math.random() * 60 + 20);

    let animId = null;

    function draw() {
      ctx.clearRect(0, 0, w, h);
      data.push(Math.random() * 60 + 20);
      data.shift();

      // Fill area
      ctx.beginPath();
      ctx.moveTo(0, h);
      for (let i = 0; i < 60; i++) {
        const x = (i / 60) * w;
        const y = h - (data[i] / 100) * h;
        if (i === 0) ctx.lineTo(x, y);
        else ctx.lineTo(x, y);
      }
      ctx.lineTo(w, h);
      ctx.closePath();

      const grad = ctx.createLinearGradient(0, 0, 0, h);
      grad.addColorStop(0, color + '66');
      grad.addColorStop(1, color + '08');
      ctx.fillStyle = grad;
      ctx.fill();

      // Line
      ctx.beginPath();
      for (let i = 0; i < 60; i++) {
        const x = (i / 60) * w;
        const y = h - (data[i] / 100) * h;
        if (i === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }
      ctx.strokeStyle = color;
      ctx.lineWidth = 1.5;
      ctx.stroke();
    }

    function startAnim() {
      draw();
      animId = setInterval(draw, 1500);
    }

    startAnim();

    // Return cleanup function
    return () => {
      if (animId) clearInterval(animId);
    };
  }

  /* ════════════════════════════════════════════════════════════════════════
     16. WEBSOCKET + REST POLLING
     ════════════════════════════════════════════════════════════════════════ */
  function connectWebSocket() {
    const dot = _id('connDot');
    const label = _id('connLabel');

    try {
      ws = new WebSocket(WS_URL);
    } catch (e) {
      dot.className = 'conn-dot error';
      label.textContent = 'WS offline';
      startPolling();
      return;
    }

    ws.onopen = () => {
      dot.className = 'conn-dot live';
      label.textContent = '● live';
      showToast('🔌', 'WebSocket connected — live data feed active');
    };

    ws.onerror = () => {
      dot.className = 'conn-dot error';
      label.textContent = '⚠ error';
    };

    ws.onclose = () => {
      dot.className = 'conn-dot polling';
      label.textContent = '○ polling (REST)';
      startPolling();
    };

    ws.onmessage = (ev) => {
      try {
        const d = JSON.parse(ev.data);
        updateKPIs(d);
      } catch (e) { /* skip malformed */ }
    };
  }

  function startPolling() {
    if (isPolling) return;
    isPolling = true;

    // Immediate fetch on start
    _fetchJSON(LIVE_DATA_URL).then(d => { if (d) updateKPIs(d); });

    setInterval(() => {
      _fetchJSON(LIVE_DATA_URL).then(d => { if (d) updateKPIs(d); });
    }, 3000);
  }

  /* ════════════════════════════════════════════════════════════════════════
     17. INITIALIZATION — Start all periodic data loads
     ════════════════════════════════════════════════════════════════════════ */
  function init() {
    // Connect WebSocket first
    connectWebSocket();

    // Immediate REST fetch for first data
    _fetchJSON(LIVE_DATA_URL).then(d => {
      if (d) {
        updateKPIs(d);
        const dot = _id('connDot');
        if (dot && dot.className !== 'conn-dot live') {
          dot.className = 'conn-dot polling';
          _id('connLabel').textContent = '○ polling';
        }
      }
    });

    // Periodic data loads at different cadences
    loadMarketPulse();
    setInterval(loadMarketPulse, 6000);

    loadPortfolio();
    setInterval(loadPortfolio, 4000);

    loadTopMovers();
    setInterval(loadTopMovers, 8000);

    loadForexTicker();
    setInterval(loadForexTicker, 4000);

    loadGlobalMarkets();
    setInterval(loadGlobalMarkets, 8000);

    loadAgents();
    setInterval(loadAgents, 10000);

    loadMLOps();
    setInterval(loadMLOps, 15000);

    loadHealth();
    setInterval(loadHealth, 5000);

    loadKnowledgeGraph();

    loadNews();
    setInterval(loadNews, 12000);

    // Architecture heartbeat
    setInterval(archHeartbeat, 800);

    // Cloud cost calculator initial calc
    recalcCost();

    // Initialize sparklines
    sparkline('reqChart', '#4fc3f7');
    sparkline('guardChart', '#ff5252');
    sparkline('costChart', '#69f0ae');
    sparkline('latencyChart', '#69f0ae');

    // Load modules for docs section
    loadModulesList();

    // Initial agent topology
    loadAgentTopology();

    console.log('🚀 AI Trading Intelligence System dashboard initialized');
    console.log('📊 Live Trading | 🧠 AI Agents Hub | 📚 Tech Docs | ⚙️ System');
  }

  /* ─── Start when DOM is ready ───────────────────────────────────────── */
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }

})(); // end IIFE
