import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./e2e",
  workers: 1,
  timeout: 60000,
  use: {
    baseURL: process.env.CT_TEST_URL,
    channel: process.env.CT_CHANNEL || undefined,
    trace: "retain-on-failure",
  },
});
