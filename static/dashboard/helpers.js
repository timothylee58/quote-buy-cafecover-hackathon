async function api(method, url, body) {
  const res = await fetch(url, {
    method,
    headers: { "content-type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(errorText(data.detail) || `Request failed (${res.status})`);
  return data;
}

// FastAPI errors come as a string, {message}, or a list of field errors.
function errorText(detail) {
  if (!detail) return "";
  if (typeof detail === "string") return detail;
  if (detail.message) return detail.message;
  if (Array.isArray(detail)) {
    const names = { has_fryer: "Deep fryer", staff_count: "Number of staff", annual_revenue: "Annual revenue", building_type: "Building type" };
    return detail.map((d) => {
      const field = names[d.loc?.[d.loc.length - 1]] ?? d.loc?.join(".");
      return d.type === "missing" ? `${field}: please answer this question` : `${field}: ${d.msg}`;
    }).join(". ");
  }
  return JSON.stringify(detail);
}

const money = (n) => "RM" + Number(n).toLocaleString("en-MY", { maximumFractionDigits: 2 });
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

const STATUS_LABEL = { QUOTED: "Quoted", REFERRED: "In review", OFFERED: "Offer ready", DECLINED: "Declined", BOUND: "Bought", REJECTED: "Rejected", EXPIRED: "Expired" };

const answersHtml = (q) => `<dl>
  <dt>Building</dt><dd>${esc(q.building_type)}</dd>
  <dt>Staff</dt><dd>${q.staff_count}</dd>
  <dt>Deep fryer</dt><dd>${q.has_fryer ? "Yes" : "No"}</dd>
  <dt>Annual revenue</dt><dd>${money(q.annual_revenue)}</dd></dl>`;
