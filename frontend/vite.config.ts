import { fileURLToPath, URL } from "node:url";
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Every public page and the workspace is its own HTML entry, so the URLs stay the same
// (/, /login.html, /app.html). The backend serves the build output.
const page = (path: string) => fileURLToPath(new URL(path, import.meta.url));

export default defineConfig({
  plugins: [react()],
  publicDir: "public",
  build: {
    outDir: "web",
    emptyOutDir: true,
    rollupOptions: {
      input: {
        landing: page("./landing.html"),
        home: page("./index.html"),
        solutions: page("./solutions.html"),
        team: page("./team.html"),
        workflow: page("./workflow.html"),
        security: page("./security.html"),
        subscription: page("./subscription.html"),
        support: page("./support.html"),
        privacy: page("./privacy.html"),
        terms: page("./terms.html"),
        cookies: page("./cookies.html"),
        login: page("./login.html"),
        workspace: page("./app.html"),
      },
    },
  },
  server: {
    port: 5173,
    proxy: {
      // During development the React app talks to the API that is already running on port 8000.
      "/api": "http://127.0.0.1:8000",
      "/health": "http://127.0.0.1:8000",
      "/docs": "http://127.0.0.1:8000",
      "/openapi.json": "http://127.0.0.1:8000",
    },
  },
});
