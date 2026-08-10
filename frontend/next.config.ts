import type { NextConfig } from "next";

// Set NEXT_BASE_PATH at build time when this app is reverse-proxied under a
// path prefix (e.g. "/remote-scout" on a shared nginx host). Left unset for
// local dev, where the app is served from "/".
const basePath = process.env.NEXT_BASE_PATH || undefined;

const nextConfig: NextConfig = {
  basePath,
  // Dev server binds to 0.0.0.0 so it's reachable from LAN IPs / VPN
  // interfaces, not just localhost — allow those origins to load static
  // chunks and connect the HMR websocket (dev-only; ignored in production).
  allowedDevOrigins: ["10.1.1.176", "172.21.143.116", "26.208.11.32", "100.126.13.12"],
};

export default nextConfig;
