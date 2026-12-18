import { test as base, expect } from "@playwright/test";

const origin = "http://127.0.0.1:4187";
// One CREATED order and twelve IN_TRANSIT orders exercise filtered exports beyond one page.
export const orders = Array.from({ length: 13 }, (_, index) => ({
  id: `order-${index + 1}`,
  reference: `CT-${String(index + 1).padStart(6, "0")}`,
  recipient_name: `Private Recipient ${index + 1}`,
  pickup_address: `Private Pickup ${index + 1}`,
  dropoff_address: `Private Destination ${index + 1}`,
  courier_id: index === 0 ? null : "courier-1",
  status: index === 0 ? "CREATED" : "IN_TRANSIT",
  delivery_attempts: 0,
  version: 1,
  created_at: `2026-01-${String(index + 1).padStart(2, "0")}T10:00:00Z`,
  updated_at: `2026-01-${String(index + 1).padStart(2, "0")}T11:00:00Z`,
}));

export const publicParcel = {
  reference: "CT-000001",
  status: "IN_TRANSIT",
  events: [
    { to_status: "CREATED", at: "2026-01-01T10:00:00Z" },
    { to_status: "IN_TRANSIT", at: "2026-01-02T10:00:00Z" },
  ],
};

type NetworkLog = { tiles: string[]; violations: string[]; failTiles: boolean };

// All requests are intercepted before a page opens. Only same-origin GET assets
// can reach the dedicated Vite server; API requests and OSM tiles are synthetic.
export const test = base.extend<{ network: NetworkLog; isolated: void }>({
  network: async ({ context }, use) => {
    const log: NetworkLog = { tiles: [], violations: [], failTiles: false };
    await context.route("**/*", async (route) => {
      const request = route.request();
      const url = new URL(request.url());
      if (request.method() !== "GET") {
        log.violations.push(`Blocked ${request.method()} ${url.href}`);
        await route.fulfill({ status: 405, json: { error: "Mutations are forbidden in browser tests" } });
      } else if (url.origin === origin && url.pathname.startsWith("/api/")) {
        if (url.pathname === "/api/v1/orders") {
          const offset = Number(url.searchParams.get("offset") ?? 0);
          const limit = Number(url.searchParams.get("limit") ?? 100);
          await route.fulfill({ json: orders.slice(offset, offset + limit) });
        } else if (url.pathname === "/api/v1/couriers") {
          await route.fulfill({ json: [{ id: "courier-1", name: "Synthetic Courier", phone: "000000000", is_active: true }] });
        } else if (url.pathname === `/api/v1/track/${publicParcel.reference}`) {
          await route.fulfill({ json: publicParcel });
        } else {
          log.violations.push(`Unexpected API request ${url.href}`);
          await route.fulfill({ status: 404, json: { error: { code: "NOT_FOUND", message: "Not found" } } });
        }
      } else if (url.protocol === "https:" && url.hostname === "tile.openstreetmap.org") {
        log.tiles.push(url.href);
        await route.fulfill({
          status: 200,
          contentType: log.failTiles ? "image/png" : "image/svg+xml",
          body: log.failTiles ? "invalid image" : '<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256"><rect width="256" height="256" fill="#e6e9e5"/></svg>',
        });
      } else if (url.origin === origin) {
        await route.continue();
      } else {
        log.violations.push(`Blocked external request ${url.href}`);
        await route.abort();
      }
    });
    await use(log);
    expect(log.violations, "Unexpected network requests must never reach real services").toEqual([]);
  },
  isolated: [async ({ context, page, network }, use) => {
    void network;
    const errors: string[] = [];
    page.on("pageerror", (error) => errors.push(`pageerror: ${error.message}`));
    page.on("console", (message) => {
      if (message.type() === "error") errors.push(`console: ${message.text()}`);
    });
    // Initialize once per fresh context, not on reload: language persistence is under test.
    await context.addInitScript(() => {
      if (!sessionStorage.getItem("e2e-initialized")) {
        localStorage.setItem("ct.language", "en");
        sessionStorage.setItem("e2e-initialized", "yes");
      }
    });
    await use();
    expect(errors, "Browser console/page errors").toEqual([]);
  }, { auto: true }],
});

export { expect };