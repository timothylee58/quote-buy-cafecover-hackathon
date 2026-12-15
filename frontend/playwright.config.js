import { defineConfig } from "@playwright/test";
import { randomUUID } from "node:crypto";
import { tmpdir } from "node:os";
import { join } from "node:path";

const baseURL = "http://127.0.0.1:15173";
const apiPort = "18085";

export default defineConfig({
  testDir: "./tests/browser",
  workers: 3,
  use: { baseURL, trace: "retain-on-failure", screenshot: "only-on-failure" },
  projects: ["chromium", "firefox", "webkit"].map((browserName) => ({
    name: browserName, use: { browserName },
  })),
  // Never attach to a developer's running app or send a description to a model.
  webServer: [
    {
      command: `python -m uvicorn app.main:app --host 127.0.0.1 --port ${apiPort}`,
      cwd: "..",
      url: `http://127.0.0.1:${apiPort}/api/health`,
      env: {
        DB_PATH: join(tmpdir(), `cafe-cover-${randomUUID()}.db`),
        APP_SKIP_DOTENV: "1",
        LLM_PROVIDER: "stub",
        SMTP_HOST: "", TWILIO_ACCOUNT_SID: "",
        GEMINI_API_KEY: "",
        ANTHROPIC_API_KEY: "",
      },
    },
    {
      command: "npm run preview -- --host 127.0.0.1 --port 15173 --strictPort",
      url: baseURL,
      env: { CAFE_COVER_API_PORT: apiPort },
    },
  ],
});
