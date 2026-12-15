import { useEffect, useRef, useState } from "react";
import { api, money } from "./api.js";

function Modal({ title, close, children }) {
  const ref = useRef(null);
  useEffect(() => {
    const dialog = ref.current;
    dialog.showModal();
    return () => dialog.close();
  }, []);
  return <dialog ref={ref} aria-labelledby="step-title" onCancel={close} className="owner-step">
    <h2 id="step-title">{title}</h2>
    {children}
    <button className="reset" onClick={close}>Back to quote</button>
  </dialog>;
}

export function Registration({ id }) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  function back() {
    if (history.state?.fromQuote) history.back();
    else location.replace("/?id=" + id);
  }
  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    try {
      await api.register(id, Object.fromEntries(new FormData(e.currentTarget)));
      back();
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }
  return <form className="owner-step register" onSubmit={submit}>
    <span>Application #{id}</span>
    <h1>Create your account</h1>
    <p>Choose where to receive the underwriter’s decision. This demo remembers your account in this browser.</p>
    <label>Your name<input name="name" autoComplete="name" required maxLength={80} /></label>
    <label>Email or phone number<input name="contact" required maxLength={254} placeholder="name@example.com or +60…" /></label>
    <p>If delivery is unavailable, you can still check your application in My quotes.</p>
    {error && <p role="alert">{error}</p>}
    <button className="primary" disabled={busy}>{busy ? "Saving…" : "Register for updates"}</button>
    <button className="reset" type="button" onClick={back}>Back to quote</button>
  </form>;
}

export function Review({ id, fresh, onChange }) {
  const [open, setOpen] = useState(fresh);
  const [account, setAccount] = useState(null);
  useEffect(() => {
    let active = true;
    api.account(id).then(a => { if (active) setAccount(a); }).catch(() => {});
    const timer = setInterval(async () => {
      const q = await api.getQuote(id).catch(() => null);
      if (active && q && q.status !== "REFERRED") onChange(q);
    }, 5000);
    return () => { active = false; clearInterval(timer); };
  }, [id]);
  const register = <button className="primary" onClick={() => { setOpen(false); history.pushState({fromQuote: true}, "", "#register"); window.dispatchEvent(new PopStateEvent("popstate")); }}>Create account</button>;
  if (account?.registered) return <p role="status">Account registered. {account.configured
    ? "We’ll send the decision by " + account.channel + "."
    : account.channel + " is unavailable. Updates will appear here."}</p>;
  return open ? <Modal title="An underwriter needs to review your quote" close={() => setOpen(false)}>
    <p>We’ve sent application #{id} for review. Create an account to get the decision by email or SMS.</p>
    {register}
  </Modal> : register;
}

export function Checkout({ quote, close, confirm, busy, error }) {
  return <Modal title="Confirm your purchase" close={() => { if (!busy) close(); }}>
    <p>Quote #{quote.id} · One year of cover</p>
    <h3>Annual total {money(quote.payable_price)}</h3>
    <p>This is a simulated purchase. No money will be taken and no real policy will be issued.</p>
    {error && <p role="alert">{error}</p>}
    <button className="primary" disabled={busy} onClick={confirm}>{busy ? "Confirming…" : "Confirm purchase"}</button>
  </Modal>;
}


export function Delivery({ id }) {
  const [info, setInfo] = useState(null);
  useEffect(() => {
    let active = true, timer;
    async function refresh() {
      const state = await api.account(id).catch(() => null);
      if (!active || !state?.registered) return;
      setInfo(state);
      if (["queued", "sending"].includes(state.delivery)) timer = setTimeout(refresh, 2000);
    }
    refresh();
    return () => { active = false; clearTimeout(timer); };
  }, [id]);
  if (!info) return null;
  return <p role="status">{info.channel} update · {({
    submitted: "Sent to the delivery provider.",
    failed: "Delivery failed. Your decision is saved here.",
    local: "Delivery unavailable. Your decision is saved here.",
  })[info.delivery] || "Sending…"}</p>;
}
