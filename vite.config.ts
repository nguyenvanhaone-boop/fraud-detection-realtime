import vinext from "vinext";
import { defineConfig } from "vite";
import path from "node:path";

// Native Node runtime for self-hosting on Linux; no cloud bindings required.
export default defineConfig({
  resolve: { alias: { "@": path.resolve(import.meta.dirname, "app") } },
  server: process.env.CODEX_SANDBOX === "seatbelt"
    ? { watch: { useFsEvents: false, usePolling: true } }
    : undefined,
  plugins: [vinext()],
});
