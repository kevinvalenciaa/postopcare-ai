import { networkInterfaces } from "node:os";
import type { NextConfig } from "next";

/** The addresses that a phone on the same Wi-Fi can open this computer with. */
const ownAddresses = Object.values(networkInterfaces()).flatMap((addresses = []) =>
  addresses.map(({ address }) => address)
);

const nextConfig: NextConfig = {
  // Without this, `next dev` refuses its own files to a phone, and the surgery date does nothing.
  allowedDevOrigins: ownAddresses,
  // Without both of these, `next dev` writes an AGENTS.md into the repository.
  agentRules: false,
  experimental: { agentUpgrade: false },
};

export default nextConfig;
