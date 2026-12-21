import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Vite configuration for the EMG Rehab Web Dashboard
// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    // Port 5173 matches CORS_ALLOWED_ORIGINS in the Django backend settings
    port: 5173,
    // Forward /api requests to the Django backend running on port 8000
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true,
      },
    },
  },
});
