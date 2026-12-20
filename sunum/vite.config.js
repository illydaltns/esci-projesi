import { defineConfig } from "vite";
import { viteSingleFile } from "vite-plugin-singlefile";

// One self-contained dist/index.html (scripts, styles and fonts inlined) that opens from file://.
export default defineConfig({
  base: "./",
  plugins: [viteSingleFile()],
  build: { target: "es2020", assetsInlineLimit: 100_000_000, cssCodeSplit: false },
});
