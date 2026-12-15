// Underwriting decisions use the same quote API as the customer view.
(() => {
  const drawer = document.getElementById("case");
  const when = (date) => new Date(date).toLocaleString("en-MY", {
    day: "numeric", month: "short", year: "numeric", hour: "numeric", minute: "2-digit",
  });
  const activity = {
    QUOTED: "Auto-quoted", REFERRED: "Referred for review", ACCEPT: "Accepted",
    ADJUST: "Price adjusted", CONDITIONS: "Conditions attached", ACCEPTED: "Offer accepted",
    REJECTED: "Offer rejected", COUNTER: "Counteroffer made", DECLINE: "Declined", BOUND: "Purchase simulated",
  };
  let revision = 0;

  function historyHtml(events) {
    if (!events?.length) return "";
    return `<details>
      <summary>Application history</summary>
      <ol>${events.map((e) => `<li>
        <strong>${esc(activity[e.kind] ?? e.kind)}</strong>
        <span>${when(e.at)} · ${esc(e.actor)}</span>
        <p>${esc(e.detail)}</p>
      </li>`).join("")}</ol>
    </details>`;
  }

  function breakdown(lines, label, amount) {
    return `<dl class="case-rates">
      ${lines.map((item) => `<dt>${esc(item.label)}</dt><dd>${money(item.amount)}</dd>`).join("")}
      <dt>${label}</dt><dd>${money(amount)}</dd>
    </dl>`;
  }

  function review(q, rules) {
    // A referral has no quoted price. Only the reviewer sees this reference.
    const lines = [{ label: "Base premium", amount: rules.base_premium }];
    if (q.has_fryer) lines.push({ label: "Deep fryer", amount: rules.fryer_loading });
    if (q.staff_count >= rules.large_team_from) {
      lines.push({ label: `${rules.large_team_from} or more staff`, amount: rules.large_team_loading });
    }
    const rate = lines.reduce((sum, line) => sum + line.amount, 0);
    return `<h3>Rate guide <small>Internal only</small></h3>
      ${breakdown(lines, "Suggested annual premium", rate)}
      <form method="post" action="/api/quotes/${q.id}/decide" data-id="${q.id}">
        <fieldset>
          <legend>Your decision</legend>
          <div class="case-options">
            <label><input type="radio" name="action" value="accept" checked>Accept</label>
            <label><input type="radio" name="action" value="counter">Counter</label>
            <label><input type="radio" name="action" value="decline">Decline</label>
          </div>
          <label hidden>Annual premium (RM)
            <input name="price" type="number" value="${rate}" min="0.01" step="0.01" inputmode="decimal" required disabled>
          </label>
          <label>Note to customer (required)
            <textarea name="note" rows="2" placeholder="Explain your decision…" required></textarea>
          </label>
          <p class="case-error" role="alert"></p>
          <button type="submit" data-rate="${rate}">Offer ${money(rate)} per year</button>
        </fieldset>
      </form>`;
  }

  function completed(q) {
    if (!q.decided_at) {
      return `<h3>Premium breakdown</h3>${breakdown(q.factors, "Annual premium", q.quoted_price)}`;
    }
    const action = q.events?.find((e) => ["ACCEPT", "COUNTER", "DECLINE"].includes(e.kind));
    return `<h3>${action ? activity[action.kind] : "Decision"}${q.final_price == null ? "" : " · " + money(q.final_price) + " per year"}</h3>
      <p>${when(q.decided_at)} · ${esc(q.decided_by)}</p>
      <h3>Note to customer</h3><p class="case-note">${esc(q.note)}</p>`;
  }

  function render(q, rules, notice = "") {
    const reasons = q.referral_reasons.map((reason) => `<p>${esc(reason)}</p>`).join("");
    drawer.querySelector(".case-content").innerHTML = `
      ${notice ? `<p class="case-notice" role="status" tabindex="-1">${notice}</p>` : ""}
      <div class="case-meta"><strong>${esc(STATUS_LABEL[q.status])}</strong>Submitted ${when(q.created_at)}</div>
      ${q.answers ? tariffUI.answers(q, rules.tariff) :
        `<div class="case-facts">${answersHtml(q)}<small>Four-question demo</small></div>`}
      ${reasons ? `<section class="case-reasons"><h3>Reason for review</h3>${reasons}</section>` : ""}
      ${q.answers ? tariffUI.calculation(q) + (q.allowedActions.includes("decide")
        ? tariffUI.review(q, rules.tariff) : tariffUI.completed(q, when))
        : q.allowedActions.includes("decide") ? review(q, rules) : completed(q)}
      ${q.valid_until ? `<p>Valid until ${when(q.valid_until)}</p>` : ""}
      ${q.premium_due_at ? `<p>Simulated premium due by ${when(q.premium_due_at)}</p>` : ""}
      ${historyHtml(q.events)}
      <p class="case-version">Application rulebook ${esc(q.rule_version)}${q.allowedActions.includes("decide") && q.rule_version !== (q.answers ? rules.tariff : rules).rule_version
        ? ` · Current guide ${esc((q.answers ? rules.tariff : rules).rule_version)}` : ""}</p>`;
    if (notice) {
      drawer.scrollTop = 0;
      drawer.querySelector(".case-notice").focus({ preventScroll: true });
    }
  }

  window.openCase = async (id, rules, onRecord) => {
    const request = ++revision;
    const active = () => request === revision && drawer.open;
    const path = "/api/underwriter/quotes/" + encodeURIComponent(id);
    drawer.innerHTML = `<div class="case-bar">
      <h2 id="case-title">Application #${esc(id)}</h2>
      <button type="button" aria-label="Close application" autofocus>
        <svg width="22" height="22" viewBox="0 0 24 24" aria-hidden="true">
          <path d="m5 5 14 14M19 5 5 19" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
        </svg>
      </button></div>
      <div class="case-content" aria-live="polite">Loading application…</div>`;
    drawer.querySelector(".case-bar button").onclick = () => drawer.close();
    if (!drawer.open) drawer.showModal();
    drawer.scrollTop = 0;

    try {
      const q = await api("GET", path);
      if (!active()) return;
      onRecord(q);
      render(q, rules);
    } catch (error) {
      if (!active()) return;
      drawer.querySelector(".case-content").innerHTML = `<p role="alert">Couldn’t open this application. ${esc(error.message)}</p>
        <button type="button">Try again</button>`;
      drawer.querySelector(".case-content button").onclick = () => window.openCase(id, rules, onRecord);
      return;
    }

    const form = drawer.querySelector("form");
    if (!form) return;
    const help = document.createElement("section");
    help.className = "review-help";
    help.innerHTML = '<strong>Private review</strong><p aria-live="polite">Check whether an increase is justified. Only your final note goes to the owner.</p><button type="button">Suggest reasons with AI</button>';
    form.before(help);
    const ask = help.querySelector("button");
    const hint = help.querySelector("p");
    ask.onclick = async () => {
      ask.disabled = true;
      hint.textContent = "Reviewing risk factors…";
      try {
        const result = await api("POST", path + "/suggest");
        hint.textContent = result.source + " · " + result.text;
      } catch {
        hint.textContent = "Suggestions unavailable. Review the application manually.";
      } finally {
        ask.disabled = false;
      }
    };
    if (form.classList.contains("tariff-review")) {
      tariffUI.bind(form, path, save);
      return;
    }
    const { action, note, price } = form.elements;
    const submit = form.querySelector("button");
    const errorText = form.querySelector(".case-error");
    const rate = Number(submit.dataset.rate);
    function update() {
      const counter = action.value === "counter";
      price.disabled = price.parentElement.hidden = !counter;
      submit.textContent = counter ? "Send counteroffer" :
        action.value === "decline" ? "Decline application" : `Offer ${money(rate)} per year`;
    }
    form.onchange = (event) => {
      if (event.target.name === "action") update();
    };
    note.oninput = () => {
      note.setCustomValidity("");
      errorText.textContent = "";
    };
    form.onsubmit = async (event) => {
      event.preventDefault();
      const group = form.querySelector("fieldset");
      if (group.disabled) return;
      const body = { action: action.value, note: note.value.trim() };
      if (!body.note) {
        errorText.textContent = "Explain your decision to the customer.";
        note.setCustomValidity(errorText.textContent);
        note.focus();
        return;
      }
      if (body.action !== "decline") {
        body.price = body.action === "accept" ? rate : price.valueAsNumber;
        if (!Number.isFinite(body.price) || body.price <= 0) {
          errorText.textContent = "Enter a premium above zero.";
          return;
        }
      }
      await save(body, update);
    };

    async function save(body, reset) {
      const group = form.querySelector("fieldset");
      const submit = form.querySelector("button");
      const errorText = form.querySelector(".case-error");
      group.disabled = true;
      submit.textContent = "Saving decision…";
      errorText.textContent = "";
      // Re-read the record for the event log and to reconcile a concurrent
      // decision. A failed refresh must never prompt a duplicate submission.
      let saved, failed;
      try {
        saved = await api("POST", form.getAttribute("action"), body);
      } catch (error) {
        failed = error;
      }
      const latest = await api("GET", path).catch(() => saved);
      if (latest?.decided_at) {
        if (active()) render(latest, rules, saved ? "Decision saved." : "This application already has a decision. Here is the latest record.");
        onRecord(latest);
      } else if (active()) {
        group.disabled = false;
        reset();
        errorText.textContent = failed?.message || "Couldn’t confirm the decision. Check the application before retrying.";
      }
    }
  };
})();
