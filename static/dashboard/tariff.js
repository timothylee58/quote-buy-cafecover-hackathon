// The server supplies the answer choices, applicable rules and monetary
// amounts. The drawer only formats them and collects the reviewer's input.
const tariffUI = (() => {
  const amount = (n) => "RM" + Number(n).toLocaleString("en-MY", {
    minimumFractionDigits: 2, maximumFractionDigits: 2,
  });
  const percent = (n, sign = true) => Number(n).toLocaleString("en-MY", {
    style: "percent", maximumFractionDigits: 6, signDisplay: sign ? "exceptZero" : "auto",
  });
  const line = (name, value) => `<dt>${esc(name)}</dt><dd>${esc(value)}</dd>`;
  const list = (values) => `<ul>${values.map((v) => `<li>${esc(v)}</li>`).join("")}</ul>`;

  function guide(g) {
    const choices = (key, values, signed = true) => Object.entries(values).map(([id, n]) =>
      line(g.questions[key].choices[id], percent(n, signed))).join("");
    const bands = (title, values, currency = false) => values.map(([start, n]) =>
      line(`${title} from ${currency ? money(start) : start}`, percent(n))).join("");
    return `<p>Full questionnaire · ${esc(g.rule_version)} · Demo only</p>
      <h3>When to review</h3>
      <p>Any one of these triggers a review. The application lists every reason that applies.</p>
      ${list(Object.values(g.referrals))}
      <details><summary>Base rates and adjustments</summary>
        <p>Multiply equipment and stock value by the construction rate. Add increases and subtract discounts.</p>
        <dl>${choices("construction", g.rates, false)}
          ${choices("location", g.location)}${bands("Building age", g.age_bands)}
          ${choices("cooking", g.cooking)}${choices("safety_equipment", g.equipment)}
          ${line("Combined safety discount limit", percent(-g.safety_cap))}
          ${bands("Staff", g.staff_bands)}${bands("Revenue", g.revenue_bands, true)}
          ${bands("Claims in 3 years", g.claims)}</dl>
        <p>Business type identifies the application. Flood cover is outside this demo.
           A fryer without hood suppression receives no hood discount.</p>
      </details>
      <details><summary>Decisions, reasons and conditions</summary>
        <p>Accept the suggestion, adjust it by ${percent(g.min_adjustment)} to ${percent(g.max_adjustment)},
          attach conditions or decline. Individually rated cases require a rate instead of an adjustment.</p>
        <h3>Reasons for a change or decline</h3>${list(Object.values(g.reasons))}
        <h3>Conditions of cover</h3>${list(Object.values(g.conditions))}
        <p>Include a note for changes, conditions, individual rates and declines.
           A customer must accept the offer and its conditions before buying.</p>
      </details>
      <p>Minimum premium ${money(g.minimum)}, plus ${percent(g.sst, false)} SST and ${money(g.stamp_duty)} stamp duty.
        Offers last ${g.valid_days} days. The simulated premium is due within ${g.due_days} days of purchase.</p>`;
  }

  function answers(q, g) {
    const lines = Object.entries(g.questions).map(([key, field]) => {
      const value = q.answers[key];
      let text = value;
      if (field.multiple) text = value.map((id) => field.choices[id]).join(", ") || "None";
      else if (field.choices) text = field.choices[value];
      else if (field.unit === "RM") text = money(value);
      else if (field.unit) text = `${value} ${field.unit}`;
      return line(field.label, text);
    });
    return `<h3>Questionnaire</h3><dl class="case-answers">${lines.join("")}</dl>`;
  }

  function bill(details) {
    return `<dl class="case-rates">
      ${line("Premium", amount(details.premium))}
      ${line("SST", amount(details.sst))}
      ${line("Stamp duty", amount(details.stamp_duty))}
      ${line("Annual total", amount(details.total_payable))}
    </dl>`;
  }

  function calculation(q) {
    const a = q.assessment;
    if (!a) return "";
    if (a.needs_manual_rate) {
      return `<h3>Individual rate required</h3>
        <p>No suggested price. Enter an annual rate against ${money(a.sum_insured)} of equipment and stock.</p>`;
    }
    return `<h3>${q.quoted_price != null ? "Premium breakdown" : "Suggested premium"} <small>Before tax</small></h3>
      <dl class="case-rates">
        ${line("Base rate", percent(a.base_rate, false))}
        ${line("Base premium", amount(a.gross_premium))}
        ${a.factors.map((f) => line(f.label, percent(f.percent))).join("")}
        ${line(a.minimum_applied ? "Minimum premium" : "Premium", amount(a.premium))}
      </dl>
      ${q.quoted_price != null ? bill(a) :
        `<p class="case-range">Allowed range <strong>${q.allowed_range.map(amount).join(" – ")}</strong></p>`}`;
  }

  function completed(q, when) {
    const d = q.decision;
    if (!d) return "";
    return `<h3>${esc(({ accept: "Accepted", adjust: "Adjusted offer", conditions: "Conditional offer",
      decline: "Declined" })[d.action])}</h3>
      <p>${when(q.decided_at)} · ${esc(q.decided_by)}</p>
      ${d.adjustment ? `<p>Adjustment ${percent(d.adjustment)}</p>` : ""}
      ${d.manual_rate ? `<p>Individual rate ${percent(d.manual_rate, false)}</p>` : ""}
      ${d.reason ? `<p>${esc(d.reason)}</p>` : ""}
      ${d.condition_text.length ? list(d.condition_text) : ""}
      ${q.note ? `<h3>Note to customer</h3><p class="case-note">${esc(q.note)}</p>` : ""}
      ${d.total_payable != null ? bill(d) : ""}`;
  }

  function review(q, g) {
    const manual = q.assessment.needs_manual_rate;
    const options = Object.entries(g.reasons).map(([code, name]) =>
      `<option value="${esc(code)}">${esc(name)}</option>`).join("");
    const conditions = Object.entries(g.conditions).map(([code, text]) =>
      `<label><input type="checkbox" name="condition" value="${esc(code)}">${esc(text)}</label>`).join("");
    return `<form class="tariff-review" action="/api/quotes/${q.id}/decide" method="post">
      <fieldset>
        <legend>Your decision</legend>
        <div class="case-options">
          <label><input type="radio" name="action" value="accept" checked>Accept</label>
          ${manual ? "" : '<label><input type="radio" name="action" value="adjust">Adjust price</label>'}
          <label><input type="radio" name="action" value="conditions">With conditions</label>
          <label><input type="radio" name="action" value="decline">Decline</label>
        </div>
        ${manual ? `<label>Individual rate (%)
          <input type="number" name="manual_rate" min="0.000001" step="0.000001" required inputmode="decimal">
          </label>` : `<label hidden>Adjustment (%)
          <input type="number" name="adjustment" value="0" min="${g.min_adjustment * 100}"
            max="${g.max_adjustment * 100}" step="0.01" required disabled aria-describedby="adjustment-range">
          <small id="adjustment-range">${percent(g.min_adjustment)} to ${percent(g.max_adjustment)} of the suggested premium.</small>
          </label>`}
        <label hidden>Reason
          <select name="reason_code" required disabled><option value="">Choose a reason</option>${options}</select>
        </label>
        <div class="conditions" hidden><h3>Conditions of cover</h3>${conditions}</div>
        <label>Note to customer <span class="note-label"></span>
          <textarea name="note" rows="2" maxlength="2000" placeholder="Explain the decision or any deadlines."></textarea>
        </label>
        <div class="offer-preview" role="status"></div>
        <p class="case-error" role="alert"></p>
        <button type="submit">Preview offer</button>
      </fieldset>
    </form>`;
  }

  // Any edit invalidates the preview. Only the second submission writes, and
  // the backend validates the same values against the saved assessment again.
  function bind(form, path, save) {
    const { action, manual_rate, adjustment, reason_code, note } = form.elements;
    const submit = form.querySelector("button");
    const group = form.querySelector("fieldset");
    const error = form.querySelector(".case-error");
    const preview = form.querySelector(".offer-preview");
    const conditions = form.querySelector(".conditions");
    let confirmed;

    function toggle(input, visible) {
      if (input) input.disabled = input.parentElement.hidden = !visible;
    }

    function update() {
      confirmed = null;
      preview.replaceChildren();
      error.textContent = "";
      const decline = action.value === "decline";
      const conditional = action.value === "conditions";
      toggle(manual_rate, !decline);
      toggle(adjustment, conditional || action.value === "adjust");
      toggle(reason_code, decline || action.value === "adjust" || (conditional && Boolean(adjustment?.valueAsNumber)));
      conditions.hidden = !conditional;
      note.required = action.value !== "accept" || Boolean(manual_rate);
      form.querySelector(".note-label").textContent = note.required ? "(required)" : "(optional)";
      submit.textContent = decline ? "Decline application" : "Preview offer";
    }
    update();
    form.oninput = update;

    form.onsubmit = async (event) => {
      event.preventDefault();
      if (group.disabled) return;
      const body = { action: action.value };
      if (note.value.trim()) body.note = note.value.trim();
      if (manual_rate && !manual_rate.disabled) body.manual_rate = manual_rate.valueAsNumber / 100;
      if (adjustment && !adjustment.disabled) body.adjustment = adjustment.valueAsNumber / 100;
      if (!reason_code.disabled) body.reason_code = reason_code.value;
      if (!conditions.hidden) body.conditions = new FormData(form).getAll("condition");
      if (confirmed === JSON.stringify(body) || body.action === "decline") {
        await save(body, update);
        return;
      }
      group.disabled = true;
      submit.textContent = "Calculating…";
      try {
        const offer = await api("POST", path + "/preview", body);
        preview.innerHTML = `<h3>Offer to customer</h3>${bill(offer)}`;
        confirmed = JSON.stringify(body);
        submit.textContent = "Send offer";
      } catch (err) {
        update();
        error.textContent = err.message;
      } finally {
        group.disabled = false;
        submit.focus();
      }
    };
  }
  return { guide, answers, calculation, completed, review, bind };
})();
