// AUTO-DOCUMENTATION: logical comments: tools/e2e_broker_pages.js
// Purpose: Headless-Chrome end-to-end check of the new Broker Suite pages: each must load,
// render its expected heading, and show no runtime error text in the DOM.
// Execution guide: run with: node tools/e2e_broker_pages.js
const { execFile } = require('child_process');
const http = require('http');

const CHROME = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const BASE = 'http://localhost:4567';

const PAGES = [
  { path: '/broker/assistant', expect: 'AI Assistant' },
  { path: '/broker/news', expect: 'AI News' },
  { path: '/broker/strategies', expect: 'Options Strategy Lab' },
  { path: '/broker/risk', expect: 'Risk Lab' },
  { path: '/broker/performance', expect: 'Performance' },
];

function dumpDom(url) {
  const out = 'e2e_dom.html';
  const args = [
    '--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check',
    '--virtual-time-budget=15000', '--dump-dom', `--user-data-dir=${require('os').tmpdir()}\\chrome-e2e-${Date.now()}`,
    url,
  ];
  return new Promise((resolve) => {
    execFile(CHROME, args, { maxBuffer: 20 * 1024 * 1024, timeout: 60000 }, (err, stdout) => {
      resolve({ err, html: stdout || '' });
    });
  });
}

(async () => {
  let pass = 0;
  const failures = [];
  for (const p of PAGES) {
    const { err, html } = await dumpDom(BASE + p.path);
    const hasExpect = html.includes(p.expect);
    const hasError = /Application error|Internal Server Error|unhandled error/i.test(html);
    const ok = !err && hasExpect && !hasError;
    if (ok) pass += 1; else failures.push(p.path);
    console.log(`${ok ? 'PASS' : 'FAIL'}  ${p.path}  (expect="${p.expect}" found=${hasExpect} err=${err ? err.message.slice(0, 60) : 'none'})`);
  }
  console.log(`\nRESULT: ${pass}/${PAGES.length} pages OK${failures.length ? ' — failed: ' + failures.join(', ') : ''}`);
  process.exit(pass === PAGES.length ? 0 : 1);
})();
