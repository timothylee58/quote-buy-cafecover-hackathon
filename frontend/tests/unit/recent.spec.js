import { test, expect } from "@playwright/test";
import { forget, lastQuote, recentQuotes, remember, saveLastQuote } from "../../src/recent.js";

const original = Object.getOwnPropertyDescriptor(globalThis, "localStorage");

test.beforeEach(() => {
  const data = new Map();
  Object.defineProperty(globalThis, "localStorage", {
    configurable: true,
    value: {
      getItem: (key) => data.get(key) ?? null,
      setItem: (key, value) => data.set(key, String(value)),
      removeItem: (key) => data.delete(key),
    },
  });
});

test.afterEach(() => {
  if (original) Object.defineProperty(globalThis, "localStorage", original);
  else delete globalThis.localStorage;
});

test("My quotes keeps the five latest numbers, moving reopened quotes to the front", () => {
  [1, 2, 3, 4, 5, 6, 4].forEach(remember);
  expect(recentQuotes()).toEqual([4, 6, 5, 3, 2]);
});

test("forgetting a missing quote clears the current number only if it matches", () => {
  remember(12);
  remember(13);
  saveLastQuote(13);
  forget(12);
  expect(lastQuote()).toBe(13);
  expect(recentQuotes()).toEqual([13]);
  forget(13);
  expect(lastQuote()).toBeNull();
  expect(recentQuotes()).toEqual([]);
});

test("damaged storage never produces an invalid application link", () => {
  localStorage.setItem("cafecover.recent", "{");
  expect(recentQuotes()).toEqual([]);
  localStorage.setItem("cafecover.recent", '[1, -1, 2.5, "3", 0, null, 8]');
  expect(recentQuotes()).toEqual([1, 8]);
  saveLastQuote(Number.MAX_SAFE_INTEGER + 1);
  expect(lastQuote()).toBeNull();
});

test("blocked storage does not interrupt manual quoting", () => {
  Object.defineProperty(globalThis, "localStorage", {
    configurable: true,
    get() { throw new Error("Storage blocked"); },
  });
  remember(13);
  saveLastQuote(13);
  forget(13);
  expect(lastQuote()).toBeNull();
  expect(recentQuotes()).toEqual([]);
});
