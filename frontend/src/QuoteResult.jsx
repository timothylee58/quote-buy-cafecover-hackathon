import { useState } from "react";
import { Checkout, Delivery, Review } from "./Owner.jsx";
import { api, money } from "./api.js";

const statusLabel = {
  QUOTED: "Instant quote", REFERRED: "Review required", OFFERED: "Offer ready",
  DECLINED: "Declined", REJECTED: "Offer rejected", BOUND: "Covered", EXPIRED: "Expired",
};

const date = (iso) => new Date(iso).toLocaleDateString("en-MY", {
  day: "numeric", month: "short", year: "numeric",
});
const percent = (n) => n.toLocaleString("en-MY", {
  style: "percent", maximumFractionDigits: 3, signDisplay: "exceptZero",
});

function Breakdown({ quote }) {
  const details = quote.decision || quote.assessment;
  const rows = [];
  if (quote.assessment) {
    rows.push(["Base premium", money(details.gross_premium)]);
    for (const item of details.factors) rows.push([item.label, percent(item.percent)]);
  }
  if (details) {
    rows.push([details.minimum_applied ? "Minimum premium" : "Premium", money(details.premium)],
      ["SST", money(details.sst)], ["Stamp duty", money(details.stamp_duty)]);
  } else {
    for (const item of quote.factors) rows.push([item.label, money(item.amount)]);
  }
  if (!rows.length) return null;
  return (
    <details className="breakdown" open={quote.status === "QUOTED"}>
      <summary>Why this price</summary>
      <dl>{rows.map(([name, amount]) => (
        <div key={name}><dt>{name}</dt><dd>{amount}</dd></div>
      ))}</dl>
    </details>
  );
}

export default function QuoteResult({ fresh, quote, onChange, onReset }) {
  const [checkout, setCheckout] = useState(false);
  const [accepted, setAccepted] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const { id, status, decision, allowedActions } = quote;
  const offer = status === "OFFERED";

  async function run(action) {
    setBusy(true);
    setError("");
    try {
      onChange(await action());
    } catch (err) {
      setError(err.message);
      if (err.status === 409) {
        const latest = await api.getQuote(id).catch(() => null);
        if (latest) onChange(latest);
      }
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <div className="result-meta">
        <span className={`status ${status}`}>{statusLabel[status] || status}</span>
        <span>Quote #{id}</span>
      </div>
      {status === "REFERRED" && (
        <>
          <Review id={id} fresh={fresh} onChange={onChange} />
          <h2>Why we need a review</h2>
          <ul>{quote.referral_reasons.map((reason) => <li key={reason}>{reason}</li>)}</ul>
          <p>Keep your application number. You can check the decision here or in My quotes.</p>
          <button className="primary" onClick={() => run(() => api.getQuote(id))} disabled={busy}>
            {busy ? "Checking…" : "Check for a decision"}
          </button>
        </>
      )}
      {quote.decided_at && <Delivery id={id} />}
      {status === "DECLINED" && <h2>We can’t offer cover for this application.</h2>}
      {status === "REJECTED" && <p>You turned down this offer. Start again to get a new quote.</p>}
      {status === "EXPIRED" && <p>This price is no longer available. Start again for a new quote.</p>}
      {(allowedActions.includes("buy") || status === "BOUND") && (
        <>
          <h2 className="price">{money(quote.payable_price)}</h2>
          <p>Per year{quote.valid_until && ` · Valid until ${date(quote.valid_until)}`}</p>
          <Breakdown quote={quote} />
        </>
      )}
      {decision?.reason && <p><strong>Reason</strong><br />{decision.reason}</p>}
      {decision?.condition_text.length > 0 && (
        <>
          <h3>Conditions of cover</h3>
          <ul>{decision.condition_text.map((text) => <li key={text}>{text}</li>)}</ul>
        </>
      )}
      {quote.note && <p className="note"><strong>The underwriter’s note</strong><br />{quote.note}</p>}
      {status === "BOUND" && (
        <p><strong>Purchase confirmed</strong><br />Reference #{id}. {quote.premium_due_at && `The simulated premium is due by ${date(quote.premium_due_at)}. `}
          No payment was taken.</p>
      )}
      {error && <p role="alert">{error}</p>}
      {allowedActions.includes("buy") && (
        <>
          {checkout && <Checkout quote={quote} busy={busy} error={error} close={() => setCheckout(false)}
            confirm={() => run(() => api.buy(id, accepted))} />}
          {offer && (
            <label className="consent">
              <input type="checkbox" checked={accepted} onChange={(event) => setAccepted(event.target.checked)} />
              I accept the underwriter’s price of {money(quote.payable_price)}
              {decision?.condition_text.length ? " and the conditions of cover." : "."}
            </label>
          )}
          <button className="primary" onClick={() => setCheckout(true)}
            disabled={busy || (offer && !accepted)}>
            {busy ? "Working…" : `Buy for ${money(quote.payable_price)}`}
          </button>
        </>
      )}
      {allowedActions.includes("reject") && (
        <button className="secondary" disabled={busy} onClick={() => run(() => api.reject(id))}>Reject offer</button>
      )}
      <button className="reset" disabled={busy} onClick={onReset}>Start again</button>
    </>
  );
}
