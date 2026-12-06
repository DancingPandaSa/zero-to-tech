/** @type {import('next').NextConfig} */

const nextConfig = {
    // Static export: `next build` renders every page to plain HTML and copies the
    // assets into out/, so no long-running Next.js server is needed.
    output: "export",
};

export default nextConfig;