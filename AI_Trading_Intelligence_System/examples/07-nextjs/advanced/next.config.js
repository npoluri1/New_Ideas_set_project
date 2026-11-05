// AUTO-DOCUMENTATION: logical comments: examples/07-nextjs/advanced/next.config.js
// Purpose: Minimal Next config for the advanced order-desk example. The real
//          repo frontend proxies /api/* to FastAPI on :8189; here the route
//          handlers are self-contained, so no rewrites are needed.
/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
};

module.exports = nextConfig;
