/* The customer's own list of applications, kept in their browser.
   Ported from the Node implementation. Ours remembered exactly one quote, so
   a customer with a referral in flight and a second café to insure lost the
   first one the moment they started the second. There is no login here, so
   this list is the only way back to a quote. */

const KEY = "cafecover.recent";
const CURRENT = "cafecover.quoteId";
const LIMIT = 5;

// A blocked storage API must not prevent a quote or a manual lookup.
function save(key, value) {
  try {
    if (value == null) localStorage.removeItem(key);
    else localStorage.setItem(key, value);
  } catch {
    // The application number still works without storage.
  }
}

export function saveLastQuote(id) {
  save(CURRENT, id);
}

export function lastQuote() {
  try {
    const id = Number(localStorage.getItem(CURRENT));
    return Number.isSafeInteger(id) && id > 0 ? id : null;
  } catch {
    return null;
  }
}

export function recentQuotes() {
  try {
    const ids = JSON.parse(localStorage.getItem(KEY) || "[]");
    return Array.isArray(ids) ? ids.filter((i) => Number.isSafeInteger(i) && i > 0).slice(0, LIMIT) : [];
  } catch {
    // A corrupt entry must not take the page down with it.
    return [];
  }
}

export function remember(id) {
  if (id == null) return;
  const ids = [id, ...recentQuotes().filter((x) => x !== id)].slice(0, LIMIT);
  save(KEY, JSON.stringify(ids));
}

export function forget(id) {
  save(KEY, JSON.stringify(recentQuotes().filter((x) => x !== id)));
  if (Number(lastQuote()) === id) saveLastQuote(null);
}
