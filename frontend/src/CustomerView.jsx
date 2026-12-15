import { useEffect, useRef, useState } from "react";
import { api, money } from "./api.js";
import { forget, remember, saveLastQuote } from "./recent.js";
import { DemoPicker, Fields, quickAnswers, quickQuestions } from "./QuoteFields.jsx";
import QuoteResult from "./QuoteResult.jsx";
import rulebook from "./rulebook_cases.json";
import "./customer.css";

function savedAnswers(q) {
  if (q.answers) return q.answers;
  const { building_type, staff_count, annual_revenue, has_fryer } = q;
  return { building_type, staff_count, annual_revenue, has_fryer };
}

function saveQuote(quote) {
  saveLastQuote(quote.id);
  remember(quote.id);
}

const answered = (value) => value != null && value !== "";

export default function CustomerView({ initialExample, initialQuote, openQuoteId, onQuoteChange }) {
  const [guide, setGuide] = useState(null);
  const [reload, setReload] = useState(0);
  const [loadError, setLoadError] = useState("");
  const [quick, setQuick] = useState(Boolean(history.state?.draft?.quick || initialExample || (initialQuote && !initialQuote.answers)));
  const [selected, setSelected] = useState(initialExample?.id);
  const [answers, setAnswers] = useState(() => initialQuote ? savedAnswers(initialQuote)
    : history.state?.draft?.answers ?? (initialExample ? quickAnswers(initialExample.answers) : {}));
  const [quote, setQuote] = useState(initialQuote);
  const [busy, setBusy] = useState("");
  const [error, setError] = useState(null);
  const [description, setDescription] = useState("");
  const [feedback, setFeedback] = useState("");
  const form = useRef(null);
  const result = useRef(null);
  const revision = useRef(0);

  useEffect(() => {
    const current = ++revision.current;
    setLoadError("");
    Promise.all([api.rules(), openQuoteId ? api.getQuote(openQuoteId) : initialQuote])
      .then(([rules, saved]) => {
        if (current !== revision.current) return;
        if (!rules.tariff) throw new Error("The full questionnaire is unavailable. Check the API version.");
        setGuide(rules.tariff);
        if (saved) {
          setQuote(saved);
          setAnswers(savedAnswers(saved));
          setQuick(!saved.answers);
          saveQuote(saved);
        }
      })
      .catch((err) => {
        if (current !== revision.current) return;
        if (openQuoteId && err.status === 404) forget(Number(openQuoteId));
        setLoadError(err.message);
      });
    return () => { revision.current++; };
  }, [initialQuote, openQuoteId, reload]);

  useEffect(() => {
    if (quote && result.current) {
      result.current.focus({ preventScroll: true });
      result.current.scrollIntoView({ block: "nearest" });
    }
  }, [quote, guide]);

  function reset(next = {}, isQuick = false, id = "") {
    revision.current++;
    saveLastQuote(null);
    setQuick(isQuick);
    setSelected(id);
    setAnswers(next);
    setQuote(null);
    setBusy("");
    setError(null);
    setDescription("");
    setFeedback("");
    onQuoteChange(null);
    if (!id) form.current?.focus();
  }

  function update(patch) {
    if (quote) {
      setQuote(null);
      onQuoteChange(null);
    }
    setSelected("");
    setAnswers((old) => ({ ...old, ...patch }));
    setError(null);
  }

  async function describe() {
    const current = ++revision.current;
    setBusy("describe");
    setFeedback("");
    try {
      const out = await api.extract(description, !quick);
      if (current !== revision.current) return;
      const count = Object.keys(out.answers).length;
      if (count) update(out.answers);
      setFeedback(count ? ` ${out.model === "local" ? "Local match. " : ""}Filled ${count} of ${fields.length} answers. Check them before submitting.`
        : out.note || "We couldn’t identify any answers. Please fill in the questions.");
    } catch (err) {
      if (current === revision.current) setFeedback(err.message);
    } finally {
      if (current === revision.current) setBusy("");
    }
  }

  async function submit(event) {
    event.preventDefault();
    if (busy || quote) return;
    const payload = {};
    for (const [name, question] of fields) {
      const value = answers[name];
      if (!answered(value)) {
        setError({ name, message: name === "has_fryer"
          ? "Please answer whether there is a deep fryer on the premises."
          : `Please complete “${question.label}” before submitting.` });
        form.current.querySelector(`[name="${name}"]`).focus();
        return;
      }
      payload[name] = question.choices ? value : Number(value);
    }
    const current = ++revision.current;
    setBusy("submit");
    setError(null);
    try {
      const saved = await api.createQuote(payload);
      if (current !== revision.current) return;
      setQuote(saved);
      saveQuote(saved);
      onQuoteChange(saved.id, { answers, quick });
    } catch (err) {
      if (current === revision.current) setError({ message: err.message });
    } finally {
      if (current === revision.current) setBusy("");
    }
  }

  if (loadError) return (
    <section className="load-message">
      <h1>Couldn’t open {openQuoteId ? "this quote" : "the questionnaire"}</h1>
      <p role="alert">{loadError}</p>
      <button className="secondary" onClick={() => setReload((n) => n + 1)}>Try again</button>
      <a href="/#reopen">My quotes</a>
    </section>
  );
  if (!guide) return <p className="load-message" role="status">Loading your quote…</p>;

  const questions = quick ? quickQuestions : guide.questions;
  const fields = Object.entries(questions);
  const count = fields.filter(([name]) => answered(answers[name])).length;
  const example = (quick ? rulebook.cases : guide.examples).find(({ id }) => id === selected);

  return (
    <>
      <section className="summary" aria-labelledby="quote-title">
        <div>
          <h1 id="quote-title">{quick ? "Quick quote demo" : "Get your café quote"}</h1>
          <p>{quick ? "Try the original four questions with simple demo rates."
            : "Answer ten questions to see your annual price or find out why your business needs review."}</p>
        </div>
        <img src="/static/dashboard/espresso.webp" alt="" width="920" height="400" />
      </section>

      <div className="quote-layout">
        <form id="application" ref={form} tabIndex={-1} onSubmit={submit} aria-labelledby="details-title">
          <div className="form-title">
            <h2 id="details-title">{quick ? "Café details" : "Business details"}</h2>
            <DemoPicker examples={guide.examples} selected={selected} onPick={reset} disabled={Boolean(busy)} />
          </div>
          {example && <p className="example" role="status">
            {example.title}
            {quick && ` · Expected ${example.expect.outcome}${example.expect.premium ? " at " + money(example.expect.premium) : ""}`}
          </p>}
          <fieldset className="fields" disabled={Boolean(busy)}>
            <Fields questions={questions} answers={answers} update={update} error={error} />
          </fieldset>
          {quick && <button className="text-link" type="button" onClick={() => reset()}>Use the full questionnaire</button>}
        </form>

        <aside aria-label="Quote and next steps">
          <section className="quote-panel" ref={result} tabIndex={-1} aria-live="polite">
            {quote ? (
              <QuoteResult fresh={!initialQuote && !openQuoteId} key={quote.id} quote={quote} onReset={() => reset()}
                onChange={(updated) => setQuote((q) => q?.id === updated.id ? updated : q)} />
            ) : (
              <>
                <h2>Your quote</h2>
                <label className="progress">
                  <span>{count} of {fields.length} questions answered</span>
                  <progress max={fields.length} value={count} />
                </label>
                <p>{quick ? "This example uses the quick demo rates."
                  : `Your total includes ${guide.sst * 100}% SST and RM${guide.stamp_duty} stamp duty.`}</p>
                {error && !error.name && <p role="alert">{error.message}</p>}
                <button type="submit" form="application" className="primary" disabled={Boolean(busy)}>
                  {busy === "submit" ? "Getting your price…" : "Get my price"}
                  <svg aria-hidden="true" viewBox="0 0 24 24"><path d="M5 12h14m-6-6 6 6-6 6" /></svg>
                </button>
                <button className="reset" type="button" onClick={() => reset()}>Start again</button>
              </>
            )}
          </section>
          {!quote && (
            <section className="describe">
              <h3><label htmlFor="description">Describe your café</label></h3>
              <p>Optional. Let AI fill in the details you mention, then check each answer.</p>
              <textarea id="description" rows={3} maxLength={2000}
                placeholder="My bakery is in a brick shop lot with three staff and a deep fryer."
                value={description} disabled={Boolean(busy)}
                onChange={(event) => { setDescription(event.target.value); setFeedback(""); }}
              />
              <button className="secondary" type="button" onClick={describe} disabled={Boolean(busy) || !description.trim()}>
                {busy === "describe" ? "Reading…" : "Fill the form for me"}
              </button>
              {feedback && <p role="status">{feedback}</p>}
            </section>
          )}
        </aside>
      </div>
    </>
  );
}
