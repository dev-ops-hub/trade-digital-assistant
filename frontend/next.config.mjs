/** @type {import('next').NextConfig} */
const nextConfig = {
  output: 'export',
  // Disable image optimization (not supported with static export)
  images: {
    unoptimized: true,
  },
};

export default nextConfig;
