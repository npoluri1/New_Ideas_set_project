// AUTO-DOCUMENTATION: logical comments: examples/07-nextjs/simple/next.config.js
// Purpose: Empty-but-explicit Next config for the SSR demo. No rewrites needed
//          because the simple example renders purely server-side data.
/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
};

module.exports = nextConfig;
