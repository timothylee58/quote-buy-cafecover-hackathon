(() => {
  const el = (id) => document.getElementById(id);
  const records = el("records");
  const search = el("search");
  const status = el("status");
  const sort = el("sort");
  const pageSize = 8;
  const labels = { ...STATUS_LABEL, QUOTED: "Auto-quoted", REFERRED: "Needs review" };
  const date = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", year: "numeric" });
  const time = new Intl.DateTimeFormat("en-MY", { hour: "numeric", minute: "2-digit" });
  const pending = (q) => q.allowedActions.includes("decide");
  const icon = (name) => `<svg aria-hidden="true"><use href="#${name}"/></svg>`;
  let quotes = [];
  let rules;
  let page = 1;
  let decisions = false;
  let loading = false;
  let selected;
  const requestedCase = new URLSearchParams(location.search).get("application");
  // Direct FastAPI visits use the React dev server for the customer page.
  // Through Vite's proxy, keep the current origin (including its port).
  const customer = new URL("/", location.href);
  if (customer.port === "8000" && ["127.0.0.1", "localhost"].includes(customer.hostname)) {
    customer.port = "5173";
    document.querySelector(".brand").href = customer.href;
    document.querySelector(".customer").href = customer.href;
  }

  function summary() {
    const waiting = quotes.filter(pending).length;
    const decided = quotes.filter(q => q.decided_at).length;
    el("count-all").textContent = quotes.length;
    el("count-pending").textContent = waiting;
    el("count-auto").textContent = quotes.length - waiting - decided;
    el("count-done").textContent = decided;
  }

  function row(q) {
    const stamp = new Date(decisions ? q.decided_at : q.created_at);
    const action = pending(q) ? "Review" : "View";
    const facts = decisions
      ? `<td class="note"><span>${esc(q.note || "Accepted at the suggested premium")}</span></td><td class="amount">${q.final_price == null ? "—" : money(q.final_price)}</td>`
      : `<td class="amount">${money(q.annual_revenue)}</td>
        <td class="compact">${q.staff_count}</td><td class="compact">${q.has_fryer ? "Yes" : "No"}</td>`;
    return `<tr>
      <th scope="row"><div class="identity">
        <span class="shop ${esc(q.building_type)}" aria-hidden="true"></span>
        <div>#${String(q.id).padStart(4, "0")}<small>${esc(q.answers ? rules.tariff.questions.business_type.choices[q.answers.business_type] + " · " + q.building_type : q.building_type)}</small></div>
      </div></th>
      <td class="stamp">${date.format(stamp)}<small>${time.format(stamp)}</small></td>
      ${facts}
      <td class="state"><span class="badge ${esc(q.status)}">${esc(labels[q.status])}</span></td>
      <td class="open"><button type="button" data-id="${q.id}" class="${pending(q) ? "primary" : "view"}"
        aria-label="${action} application #${q.id}" aria-haspopup="dialog">${action}${icon(pending(q) ? "arrow" : "forward")}</button></td>
    </tr>`;
  }

  function message(heading, text, action = "") {
    records.innerHTML = `<div class="message"><h3>${heading}</h3><p>${text}</p>${action}</div>`;
  }

  function showList() {
    if (!rules) return;
    const query = search.value.trim().toLowerCase();
    const matches = quotes.filter(q => {
      if (decisions && !q.decided_at) return false;
      if (status.value && status.value !== q.status) return false;
      if (/^#?\d+$/.test(query)) return q.id === Number(query.replace(/^#/, ""));
      return q.building_type.toLowerCase().includes(query) ||
        q.answers?.business_type.includes(query) ||
        (q.answers && rules.tariff.questions.construction.choices[q.building_type].toLowerCase().includes(query));
    });
    const byTime = decisions ? "decided_at" : "created_at";
    matches.sort((a, b) => {
      if (sort.value === "queue" && pending(a) !== pending(b)) return pending(a) ? -1 : 1;
      const earliest = sort.value === "asc" || (sort.value === "queue" && pending(a));
      const order = a[byTime].localeCompare(b[byTime]) || a.id - b.id;
      return earliest ? order : -order;
    });

    const total = matches.length;
    document.querySelector(".bottom").hidden = !total;
    el("feedback").textContent = `${total} ${decisions ? "decisions" : "applications"} found`;
    if (!total) {
      if (search.value || status.value) {
        message("No matches", "Check the application number or change your filters.",
          '<button type="button" id="clear">Clear filters</button>');
      } else if (decisions) {
        message("No decisions yet", "Completed reviews will appear here with the note sent to the customer.",
          '<a href="#overview">Return to applications</a>');
      } else {
        message("No applications yet", "Start a quote or try four businesses from the full questionnaire. Two need review.",
          `<button type="button" id="seed" class="primary">Load demo cases</button> <a href="${esc(customer.href)}#formCard">Start a quote</a>`);
      }
      return;
    }
    const pages = Math.ceil(total / pageSize);
    page = Math.min(pages, Math.max(1, page));
    const start = (page - 1) * pageSize;
    const titles = decisions ? ["Decided", "Customer note", "Offer"] : ["Submitted", "Annual revenue", "Staff", "Deep fryer"];
    records.innerHTML = `<table aria-labelledby="list-title">
      <thead><tr><th scope="col">Application</th>${titles.map(t => `<th scope="col">${t}</th>`).join("")}
        <th scope="col">Status</th><th scope="col" class="open">Action</th></tr></thead>
      <tbody>${matches.slice(start, start + pageSize).map(row).join("")}</tbody></table>`;
    el("range").textContent = `Showing ${start + 1}–${Math.min(total, start + pageSize)} of ${total}`;
    el("page").textContent = `Page ${page} of ${pages}`;
    el("prev").disabled = page === 1;
    el("next").disabled = page === pages;
  }

  function reset() {
    page = 1;
    showList();
  }

  function switchView() {
    decisions = location.hash === "#decisions";
    document.querySelectorAll("nav a").forEach(a => {
      if (a.hash === (decisions ? "#decisions" : "#overview")) a.setAttribute("aria-current", "page");
      else a.removeAttribute("aria-current");
    });
    el("list-title").textContent = decisions ? "Decision history" : "Applications";
    const options = decisions ? ["OFFERED", "DECLINED", "BOUND", "REJECTED", "EXPIRED"] : Object.keys(labels);
    status.replaceChildren(new Option("All statuses", ""), ...options.map(key => new Option(labels[key], key)));
    sort.options[0].hidden = decisions;
    sort.options[0].disabled = decisions;
    sort.value = decisions ? "desc" : "queue";
    search.value = "";
    reset();
  }

  function setBusy(busy) {
    loading = busy;
    records.setAttribute("aria-busy", String(busy));
    for (const ctrl of [el("refresh"), search, status, sort, el("prev"), el("next")]) {
      ctrl.disabled = busy || (!rules && ctrl !== el("refresh"));
    }
    records.inert = busy;
    el("guide-button").disabled = !rules;
  }

  function report(text) {
    el("problem").hidden = !text;
    el("problem").textContent = text;
  }

  async function load(seed = false) {
    if (loading) return;
    setBusy(true);
    report("");
    el("feedback").textContent = "Refreshing applications…";
    let seedError = "";
    if (seed) {
      records.textContent = "Saving demo applications…";
      try {
        const cases = rules.tariff.examples.map((example) => example.answers);
        for (const answers of cases) {
          await api("POST", "/api/quotes", answers);
        }
      } catch (error) {
        seedError = "Could not finish saving the demo cases. " + error.message;
      }
    }
    try {
      const [guide, data] = await Promise.all([api("GET", "/api/rules"), api("GET", "/api/quotes")]);
      rules = guide;
      quotes = data.quotes;
      el("updated").textContent = "Updated at " + time.format(new Date(data.asOf));
      summary();
      report(seedError);
    } catch (error) {
      if (!rules) message("Applications unavailable", "Check your connection and use Refresh to try again.");
      report([seedError, rules ? "Refresh failed. Showing the last saved list." : "Could not load the workspace.", error.message].join(" "));
    } finally {
      setBusy(false);
      showList();
    }
  }

  function updateCase(updated) {
    const original = quotes.find(q => q.id === updated.id);
    if (original?.status === updated.status) return;
    quotes = quotes.map(q => q.id === updated.id ? updated : q);
    summary();
    showList();
  }

  records.onclick = (event) => {
    const button = event.target.closest("button");
    if (!button) return;
    if (button.id === "seed") {
      load(true);
    } else if (button.id === "clear") {
      search.value = status.value = "";
      reset();
      search.focus();
    } else if (button.dataset.id) {
      selected = button.dataset.id;
      history.pushState({ drawer: selected }, "", "?application=" + selected + location.hash);
      openCase(selected, rules, updateCase);
    }
  };
  window.addEventListener("popstate", () => {
    if (history.state?.drawer && rules) {
      selected = history.state.drawer;
      openCase(selected, rules, updateCase);
    } else if (el("case").open) el("case").close();
  });
  el("case").addEventListener("close", () => {
    if (history.state?.drawer) history.back();
    else if (location.search) history.replaceState(null, "", location.pathname + location.hash);
    (records.querySelector(`button[data-id="${selected}"]`) || el("list-title")).focus({ preventScroll: true });
  });
  el("guide-button").onclick = () => {
    el("rates").innerHTML = `
      ${tariffUI.guide(rules.tariff)}
      <details><summary>Four-question demo rates</summary>
      <dl><dt>Base premium</dt><dd>${money(rules.base_premium)}</dd>
        <dt>Deep fryer</dt><dd>+${money(rules.fryer_loading)}</dd>
        <dt>${rules.large_team_from} or more staff</dt><dd>+${money(rules.large_team_loading)}</dd></dl>
      <h3>When to review</h3>
      <p>A wooden building with a deep fryer or annual revenue above ${money(rules.revenue_referral_above)} requires an underwriter’s decision before a price is offered.</p>
      <small>Rulebook ${esc(rules.rule_version)} · Fictional rates</small></details>`;
    el("guide").showModal();
    el("guide").scrollTop = 0;
  };
  el("guide").querySelector("button").onclick = () => el("guide").close();
  search.oninput = status.onchange = sort.onchange = reset;
  el("prev").onclick = () => { page--; showList(); };
  el("next").onclick = () => { page++; showList(); };
  el("refresh").onclick = () => load();
  document.querySelector(".skip").onclick = (event) => {
    event.preventDefault();
    el("list-title").focus();
  };
  window.addEventListener("hashchange", switchView);
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "visible" && rules && !document.querySelector("dialog[open]")) load();
  });
  switchView();
  if (location.protocol === "file:") {
    setBusy(false);
    el("refresh").hidden = true;
    message("Connect to the demo", "The application queue needs the local server.",
      '<a href="http://127.0.0.1:8000/underwriter">Open the dashboard</a>');
  } else {
    load().then(() => {
      if (!rules || !/^\d+$/.test(requestedCase)) return;
      selected = requestedCase;
      search.value = requestedCase;
      reset();
      openCase(requestedCase, rules, updateCase);
    });
  }
})();
