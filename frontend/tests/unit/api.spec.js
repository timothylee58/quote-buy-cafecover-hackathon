import { test, expect } from "@playwright/test";
import { api, money } from "../../src/api.js";

const originalFetch = globalThis.fetch;
test.afterEach(() => { globalThis.fetch = originalFetch; });

test("ringgit amounts distinguish an unavailable price from zero", () => {
  expect(money(null)).toBe("—");
  expect(money(0)).toBe("RM0.00");
  expect(money(720)).toBe("RM720.00");
  expect(money(1234.5)).toBe("RM1,234.50");
});

test("a missing quote is distinguishable from a temporary network error", async () => {
  globalThis.fetch = async () => Response.json({ detail: "No such quote" }, { status: 404 });
  await expect(api.getQuote(99)).rejects.toMatchObject({ status: 404, message: "No such quote" });
  globalThis.fetch = async () => { throw new TypeError("offline"); };
  await expect(api.getQuote(99)).rejects.toThrow("Could not reach the server");
});

test("stale decisions preserve the server's allowed next actions", async () => {
  const detail = { message: "Already decided", allowedActions: ["buy"] };
  globalThis.fetch = async () => Response.json({ detail }, { status: 409 });
  await expect(api.buy(9, true)).rejects.toMatchObject({ status: 409, ...detail });
});


test("registration sends contact information only in the request body", async () => {
  const data = { name: "Mia", contact: "+60123456789" };
  globalThis.fetch = async (url, options) => {
    expect(url).toBe("/api/quotes/8/account");
    expect(options.method).toBe("POST");
    expect(JSON.parse(options.body)).toEqual(data);
    return Response.json({ registered: true });
  };
  expect(await api.register(8, data)).toEqual({ registered: true });
});
