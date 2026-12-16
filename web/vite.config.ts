import { defineConfig } from "vite";

// The web build reads the same content/, contract/ and assets/ folders as the
// pygame prototype (one level up), so both versions always share one copy.
export default defineConfig({
  base: "./",
  server: { fs: { allow: [".."] } },
  build: { outDir: "dist", assetsInlineLimit: 0, chunkSizeWarningLimit: 2000 },
});
