import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Without both of these, `next dev` writes an AGENTS.md into the repository.
  agentRules: false,
  experimental: { agentUpgrade: false },
};

export default nextConfig;
