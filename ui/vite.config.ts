import react from "@vitejs/plugin-react";
import { playwright } from "@vitest/browser-playwright";
import { loadEnv } from "vite";
import { defineConfig } from "vitest/config";

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, ".", "VITE_");
  // In development the API is reached through Vite's proxy, so the API needs no CORS change.
  const proxy = env.VITE_API_PROXY_TARGET
    ? { "/api": env.VITE_API_PROXY_TARGET }
    : undefined;

  return {
    plugins: [react()],
    server: { proxy },
    preview: { proxy },
    test: {
      include: ["tests/unit/**/*.test.{ts,tsx}"],
      browser: {
        enabled: true,
        headless: true,
        provider: playwright(),
        instances: [{ browser: "chromium" }],
      },
    },
  };
});
