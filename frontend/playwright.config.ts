import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "tests",
  timeout: 30000,
  outputDir: "../local-data/test-results",
  use: {
    browserName:
      process.env.BROWSER_ENGINE === "webkit" ? "webkit" : "chromium",
    channel: process.env.BROWSER_ENGINE === "chrome" ? "chrome" : undefined,
    baseURL: process.env.WEB_URL || "http://127.0.0.1:5173",
  },
  projects: [
    { name: "desktop", use: { viewport: { width: 1360, height: 840 } } },
    {
      name: "phone",
      use: {
        viewport: { width: 390, height: 844 },
        isMobile: true,
        hasTouch: true,
      },
    },
  ],
});
