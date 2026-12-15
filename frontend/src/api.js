// One place that talks to the backend. Every call goes through here, so there
// is one definition of "what went wrong" rather than a try/catch per button.

const TIMEOUT_MS = 15000;

async function call(path, options = {}) {
  let res;
  try {
    res = await fetch(path, {
      headers: { "Content-Type": "application/json" },
      signal: AbortSignal.timeout(path === "/api/extract" ? 55000 : TIMEOUT_MS),
      ...options,
    });
  } catch (err) {
    if (err.name === "TimeoutError") throw new Error("The server did not answer in time.");
    throw new Error("Could not reach the server. Is the API running on port 8000?");
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    // FastAPI puts validation errors in detail; ours are either a string or
    // an object carrying allowedActions so a stale tab can recover.
    const d = data.detail;
    const message =
      typeof d === "string" ? d
      : d?.message ? d.message
      : Array.isArray(d) ? d.map((e) => e.msg).join("; ")
      : res.statusText;
    const error = new Error(message);
    error.status = res.status;
    error.allowedActions = d?.allowedActions;
    throw error;
  }
  return data;
}

export const api = {
  createQuote: (answers) =>
    call("/api/quotes", { method: "POST", body: JSON.stringify(answers) }),
  getQuote: (id) => call(`/api/quotes/${id}`),
  account: (id) => call(`/api/quotes/${id}/account`),
  register: (id, data) => call(`/api/quotes/${id}/account`, {method: "POST", body: JSON.stringify(data)}),
  buy: (id, accepted = false) => call(`/api/quotes/${id}/buy`, {
    method: "POST", body: JSON.stringify({ accepted }),
  }),
  reject: (id) => call(`/api/quotes/${id}/reject`, { method: "POST" }),
  rules: () => call("/api/rules"),
  extract: (text, full = false) =>
    call("/api/extract", { method: "POST", body: JSON.stringify({ text, full }) }),
};

export const money = (n) =>
  n == null ? "—" : `RM${Number(n).toLocaleString("en-MY", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
