import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react()],
  // While developing, send data requests to the Python server
  server: { proxy: { "/api": "http://localhost:8765" } },
  // The map library is big by nature, and it loads in its own file
  build: { chunkSizeWarningLimit: 1200 },
});
