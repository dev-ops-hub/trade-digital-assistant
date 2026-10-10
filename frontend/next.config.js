/** @type {import('next').NextConfig} */
// Static export (ADR-002): the frontend is a build-time artifact served by
// FastAPI; no Next.js server/SSR/ISR runtime in v1.
module.exports = { output: 'export' };