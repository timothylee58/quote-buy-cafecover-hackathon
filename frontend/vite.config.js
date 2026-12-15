import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

const backend = `http://127.0.0.1:${process.env.CAFE_COVER_API_PORT || 8000}`;

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 5173,
    // Keep the dashboard, its assets and the React app on the same origin.
    proxy: {
      "/api": backend,
      "/underwriter": backend,
      "/static": backend,
    },
  },
});
