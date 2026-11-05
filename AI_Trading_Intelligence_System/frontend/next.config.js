// AUTO-DOCUMENTATION: logical comments: frontend/next.config.js
// Purpose: Explain the module's responsibility without changing runtime behavior.
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
/** @type {import('next').NextConfig} */
const nextConfig = {
  async rewrites() {
    return [
      { source: '/api/:path*', destination: 'http://localhost:8189/api/:path*' },
    ];
  },
};
module.exports = nextConfig;
