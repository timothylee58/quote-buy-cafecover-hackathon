import { useEffect, useLayoutEffect, useRef, useState } from "react";
import CustomerView from "./CustomerView.jsx";
import LandingView from "./LandingView.jsx";
import { Registration } from "./Owner.jsx";
import rulebook from "./rulebook_cases.json";

const example = rulebook.cases.find((item) => item.id === "concrete-fryer-3-staff");

function currentView() {
  const id = new URLSearchParams(location.search).get("id");
  if (id && /^\d+$/.test(id)) return { tab: location.hash === "#register" ? "register" : "customer", id };
  switch (location.hash) {
    case "#referrals": location.replace("/underwriter"); return { tab: "landing" };
    case "#formCard": return { tab: "customer" };
    case "#example": return { tab: "customer", example };
    default: return { tab: "landing", lookup: location.hash === "#reopen" };
  }
}

// Update a submitted quote's permalink without remounting the form.
function quoteChanged(id) {
  history.replaceState(null, "", id ? `/?id=${id}` : "/#formCard");
}

export default function App() {
  const [view, setView] = useState(currentView);
  const main = useRef(null);
  const { tab } = view;

  useEffect(() => {
    const sync = () => setView(currentView());
    window.addEventListener("popstate", sync);
    window.addEventListener("hashchange", sync);
    return () => {
      window.removeEventListener("popstate", sync);
      window.removeEventListener("hashchange", sync);
    };
  }, []);

  useLayoutEffect(() => {
    if (tab !== "landing") {
      window.scrollTo({ top: 0, behavior: "instant" });
      main.current.focus({ preventScroll: true });
    }
  }, [tab]);

  function home() {
    history.pushState(null, "", "/");
    setView(currentView());
    window.scrollTo(0, 0);
  }

  if (tab === "landing") {
    return (
      <LandingView
        lookup={view.lookup}
        onClose={() => {
          history.replaceState(null, "", "/");
          setView(currentView());
        }}
        onOpen={(quote) => {
          quoteChanged(quote.id);
          setView({ tab: "customer", quote });
        }}
      />
    );
  }

  if (tab === "customer" || tab === "register") {
    return (
      <div className="quote-view">
        <header>
          <div className="wrap bar">
            <button className="brand" onClick={home} aria-label="Café Cover home">
              <img src="/static/landing/mark.svg" alt="" width="36" height="36" />
              Café Cover
            </button>
            <nav aria-label="Customer">
              <a href="/#formCard" aria-current="page">Get a quote</a>
              <a href="/#reopen" aria-haspopup="dialog">My quotes</a>
            </nav>
            <button className="underwriter" onClick={() => location.assign("/underwriter")}>
              Underwriter
              <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14m-6-6 6 6-6 6" /></svg>
            </button>
            <div className="role">
              <svg viewBox="0 0 24 24" aria-hidden="true">
                <circle cx="12" cy="8" r="3.8" /><path d="M4.5 20c0-4 3.1-6 7.5-6s7.5 2 7.5 6" />
              </svg>
              <span>Customer<small>Demo workspace</small></span>
            </div>
          </div>
        </header>
        <main ref={main} tabIndex={-1} className="wrap">
          {tab === "register" ? <Registration id={view.id} /> : <CustomerView
            key={view.id ?? view.quote?.id ?? view.example?.id ?? history.state?.draftId ?? "customer"}
            openQuoteId={view.id}
            initialQuote={view.quote}
            initialExample={view.example}
            onQuoteChange={(id, draft) => {
              if (!id) return quoteChanged(null);
              history.replaceState({draft, draftId: "draft-" + id}, "", location.href);
              history.pushState(null, "", "/?id=" + id);
            }}
          />}
        </main>
        <footer className="wrap">
          Café Cover is a demo. Prices and purchases are simulated. No payment is taken.
        </footer>
      </div>
    );
  }
}
