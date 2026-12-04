import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

// The FastAPI backend runs on :8000. Vite forwards /api calls to it,
// so the browser sees one site and no CORS setup is needed.
export default defineConfig({
  plugins: [react(), tailwindcss()],
  test: { environment: "jsdom" },
  server: {
    port: 5173,
    proxy: { "/api": "http://localhost:8000" },
  },
});
