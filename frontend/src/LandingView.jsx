import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { api } from "./api.js";
import { forget, recentQuotes } from "./recent.js";

function Brand({ size = 40 }) {
  return (
    <a className="brand" href="#top">
      <img src="/static/landing/mark.svg" width={size} height={size} alt="" />
      Café Cover
    </a>
  );
}

function Header() {
  const [expanded, setExpanded] = useState(false);
  const header = useRef(null);
  const toggle = useRef(null);
  const links = useRef(null);

  useEffect(() => {
    if (!expanded) return;
    links.current.querySelector("a").focus({ preventScroll: true });
    function outside(event) {
      if (!header.current?.contains(event.target)) setExpanded(false);
    }
    document.addEventListener("pointerdown", outside);
    return () => document.removeEventListener("pointerdown", outside);
  }, [expanded]);

  return (
    <header
      ref={header}
      onBlur={(event) => {
        if (event.relatedTarget && !event.currentTarget.contains(event.relatedTarget)) setExpanded(false);
      }}
      onKeyDown={(event) => {
        if (expanded && event.key === "Escape") {
          setExpanded(false);
          toggle.current.focus();
        }
      }}
      onClick={(event) => {
        if (event.target.closest("a")) setExpanded(false);
      }}
    >
      <div className="bar frame">
        <Brand />
        <nav id="links" ref={links} aria-label="Main" className={expanded ? "expanded" : ""}>
          <a href="#how">How it works</a>
          <a href="#pricing">Pricing</a>
          <a href="#faq">FAQ</a>
          <a href="/underwriter">Underwriter</a>
        </nav>
        <div className="actions">
          <a href="#reopen" className="saved" aria-haspopup="dialog">
            <svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinejoin="round" strokeLinecap="round" aria-hidden="true">
              <path d="M6 2.5h8l5.5 5.6V20a1.5 1.5 0 0 1-1.5 1.5H6A1.5 1.5 0 0 1 4.5 20V4A1.5 1.5 0 0 1 6 2.5Z"/><path d="M14 3v5.5h5M8.5 13h7M8.5 17h5"/>
            </svg>
            My quotes
          </a>
          <a href="#formCard" className="cta">Get your quote</a>
          <button
            id="toggle" type="button" ref={toggle} aria-label="Menu" aria-controls="links"
            aria-expanded={expanded} onClick={() => setExpanded(!expanded)}
          >
            <svg width="24" height="24" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" aria-hidden="true"><path d="M3 8h18M3 16h18"/></svg>
          </button>
        </div>
      </div>
    </header>
  );
}

function MyQuotes({ onClose, onOpen }) {
  const dialog = useRef(null);
  const [number, setNumber] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const recent = recentQuotes();

  useLayoutEffect(() => {
    const sheet = dialog.current;
    sheet.showModal();
    sheet.querySelector("input").focus();
    return () => sheet.close();
  }, []);

  async function open(id) {
    if (busy) return;
    if (!Number.isSafeInteger(id) || id < 1) {
      setError("Enter a valid application number.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      const quote = await api.getQuote(id);
      if (dialog.current?.open) onOpen(quote);
    } catch (err) {
      if (err.status === 404) {
        forget(id);
        setError(`We have no quote numbered ${id}. Check the number and try again.`);
      } else {
        setError(err.message);
      }
    } finally {
      setBusy(false);
    }
  }

  return (
    <dialog
      ref={dialog}
      aria-labelledby="lookup-title"
      onCancel={(event) => { event.preventDefault(); onClose(); }}
      onClick={(event) => { if (event.target === event.currentTarget) onClose(); }}
    >
      <div className="sheet">
        <div className="sheet-heading">
          <h2 id="lookup-title">My quotes</h2>
          <button type="button" className="close" aria-label="Close" onClick={onClose}>
            <svg aria-hidden="true" width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round">
              <path d="m5 5 14 14M19 5 5 19" />
            </svg>
          </button>
        </div>
        <form onSubmit={(event) => { event.preventDefault(); open(Number(number)); }}>
          <label>
            Application number
            <input
              name="id" type="text" inputMode="numeric" pattern="[0-9]+" required
              placeholder="Quote number, e.g. 9" value={number}
              onChange={(event) => { setNumber(event.target.value); setError(""); }}
            />
          </label>
          <button className="cta" type="submit" disabled={busy || !number.trim()}>
            {busy ? "Looking…" : "Open"}
          </button>
        </form>
        {error && <p role="alert">{error}</p>}
        <div className="recent">
          {recent.length ? "Recent on this device" : "No recent quotes on this device."}
          {recent.map((id) => (
            <button key={id} type="button" disabled={busy} onClick={() => open(id)}>#{id}</button>
          ))}
        </div>
        <a href="#formCard">Get your quote</a>
      </div>
    </dialog>
  );
}

export default function LandingView({ lookup, onClose, onOpen }) {
  return (
    <div className="landing" id="top">
      <a href="#main" className="skip">Skip to content</a>
      <Header />
      <main id="main">
        <section className="hero" aria-labelledby="headline">
          <img className="scene" src="/static/landing/shophouse.webp" alt="" width="1881" height="836" fetchPriority="high" />
          <div className="frame">
            <h1 id="headline">Café insurance,<br />made simple.</h1>
            <p>Answer ten questions to see your price in ringgit or find out why your café needs review.</p>
            <a className="cta" href="#formCard">Get your quote
              <svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M4 12h16m-7-7 7 7-7 7"/></svg>
            </a>
            <small>
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M12 2c3 2 6 3 9 3v6c0 5-4 9-9 11-5-2-9-6-9-11V5c3 0 6-1 9-3Z"/><path d="m8.5 12 2.3 2.3 4.7-5"/></svg>
              Demo only. No payment required.
            </small>
          </div>
        </section>

        <section id="how" className="frame section" aria-labelledby="process-heading">
          <h2 id="process-heading">How it works</h2>
          <ol className="steps">
            <li>
              <span className="spot" aria-hidden="true"></span>
              <h3>Tell us about your café</h3>
              <p>Tell us about your premises, cooking, safety equipment, staff, revenue, stock and claims.</p>
            </li>
            <li>
              <span className="spot" aria-hidden="true"></span>
              <h3>See how it adds up</h3>
              <p>Get an itemised quote right away, or see exactly why an underwriter needs to review your answers.</p>
            </li>
            <li>
              <span className="spot" aria-hidden="true"></span>
              <h3>Review your options</h3>
              <p>Use your application number to check a decision, review the price or try a simulated purchase.</p>
            </li>
          </ol>
        </section>

        <section id="pricing" aria-labelledby="pricing-heading">
          <div className="frame section split">
            <div>
              <h2 id="pricing-heading">What goes into <br />your quote?</h2>
              <p>Your quote depends on the value of your equipment and stock, your building and how you run your café.</p>
              <p>Try the separate four-question demo for a simple example. A concrete café with three staff, a fryer and RM400,000 in revenue gets the price shown here.</p>
              <a href="#example">Try this example</a>
            </div>
            <div className="bill">
              <img src="/static/landing/mark.svg" alt="" width="34" height="34" loading="lazy" />
              <h3>Sample quote</h3>
              <dl>
                <dt>Base premium</dt><dd>RM600</dd>
                <dt>Deep fryer</dt><dd>RM120</dd>
                <dt>Team of three</dt><dd>RM0</dd>
                <dt>Annual total</dt><dd>RM720</dd>
              </dl>
              <small>Four-question demo rates</small>
            </div>
          </div>
        </section>

        <section className="frame section split" id="faq" aria-labelledby="faq-heading">
          <h2 id="faq-heading">Frequently asked <br />questions</h2>
          <div className="questions">
            <details>
              <summary>When does an underwriter review my café?</summary>
              <p>The full questionnaire checks seven risks, including a fryer in a timber building, two or more claims in three years and yearly revenue of RM3 million or more. You’ll see every reason that applies.</p>
            </details>
            <details>
              <summary>What happens after a review?</summary>
              <p>An underwriter may offer a price, attach conditions or decline. You can reject an offer or accept its price and conditions before a simulated purchase.</p>
            </details>
            <details>
              <summary>How do I find a previous quote?</summary>
              <p>Open <a href="#reopen" aria-haspopup="dialog">My quotes</a> and enter your application number. You can also select a recent application on this device.</p>
            </details>
            <details>
              <summary>Can I buy a real policy here?</summary>
              <p>No. Café Cover is a hackathon demo. The rates are fictional, no money changes hands and no insurance policy is issued.</p>
            </details>
          </div>
        </section>
      </main>
      <footer>
        <div className="frame">
          <Brand size={36} />
          <small>Demo only. All prices and purchases are simulated.</small>
          <a href="/underwriter">Underwriters</a>
          <a href="#formCard" className="cta">Get your quote</a>
        </div>
      </footer>
      {lookup && <MyQuotes onClose={onClose} onOpen={onOpen} />}
    </div>
  );
}
