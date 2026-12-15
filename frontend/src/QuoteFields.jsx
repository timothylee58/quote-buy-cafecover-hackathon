import rulebook from "./rulebook_cases.json";

const materials = { brick: "Brick", concrete: "Concrete", wood: "Wood" };

export const quickQuestions = {
  building_type: { label: "Your building", choices: materials },
  staff_count: { label: "People working there", min: 1 },
  annual_revenue: { label: "Revenue a year", unit: "RM", min: 0 },
  has_fryer: { label: "Deep fryer on the premises", choices: { yes: "Yes", no: "No" } },
};

export function quickAnswers({ buildingType, staffCount, annualRevenue, hasFryer }) {
  return { building_type: buildingType, staff_count: staffCount,
    annual_revenue: annualRevenue, has_fryer: hasFryer };
}

export function DemoPicker({ examples, selected, onPick, disabled }) {
  return (
    <div className="demo-picker">
      <select
        aria-label="Demo cases"
        disabled={disabled}
        value={selected ?? ""}
        onChange={(event) => {
          const id = event.target.value;
          const quick = rulebook.cases.find((item) => item.id === id);
          if (quick) onPick(quickAnswers(quick.answers), true, id);
          else onPick(examples.find((item) => item.id === id)?.answers ?? {}, false, id);
        }}
      >
        <option value="">Blank questionnaire</option>
        <optgroup label="Full questionnaire">
          {examples.map(({ id, title }) => <option key={id} value={id}>{title}</option>)}
        </optgroup>
        <optgroup label="Four-question demo">
          {rulebook.cases.map(({ id, title }) => <option key={id} value={id}>{title}</option>)}
        </optgroup>
      </select>
      <span aria-hidden="true">Demo cases <Down /></span>
    </div>
  );
}

function Down() {
  return <svg aria-hidden="true" viewBox="0 0 24 24"><path d="m6 9 6 6 6-6" /></svg>;
}

function Question({ name, question, value, onChange, invalid }) {
  const { label, unit, choices, multiple, min } = question;
  const props = { name, "aria-invalid": invalid || undefined, "aria-describedby": invalid ? "answer-error" : undefined };
  const material = name === "construction" || name === "building_type";
  if (material || multiple || name === "has_fryer") {
    const options = Object.entries(choices);
    if (multiple) options.push(["none", "None"]);
    return (
      <fieldset className={material || multiple ? "full" : ""}>
        <legend>{label}</legend>
        <div className={material ? "materials" : multiple ? "equipment" : "fryer"}>
          {options.map(([id, text]) => {
            const none = id === "none";
            const choice = name === "has_fryer" ? id === "yes" : id;
            const active = multiple
              ? (none ? value?.length === 0 : value?.includes(id))
              : value === choice;
            return (
              <label key={id}>
                <input {...props} type={multiple ? "checkbox" : "radio"} value={id}
                  checked={Boolean(active)}
                  onChange={(event) => {
                    if (!multiple) return onChange(choice);
                    if (none) return onChange(event.target.checked ? [] : undefined);
                    if (event.target.checked) return onChange([...(value ?? []), id]);
                    const remaining = value.filter((item) => item !== id);
                    onChange(remaining.length ? remaining : undefined);
                  }}
                />
                {material && <span className={`shop ${id}`} aria-hidden="true" style={{ "--shop-image": "url(/static/dashboard/shops.webp)" }} />}
                {text}
              </label>
            );
          })}
        </div>
      </fieldset>
    );
  }

  return (
    <label className="question">
      <span>{label}</span>
      {choices ? (
        <span className="control">
          <select {...props} value={value ?? ""} onChange={(event) => onChange(event.target.value)}>
            <option value="" disabled>Choose an option</option>
            {Object.entries(choices).map(([id, text]) => <option value={id} key={id}>{text}</option>)}
          </select>
          <Down />
        </span>
      ) : (
        <span className="control">
          {unit === "RM" && <span aria-hidden="true">RM</span>}
          <input {...props} type="number" inputMode={unit === "RM" ? "decimal" : "numeric"}
            min={min} step={unit === "RM" ? "0.01" : "1"}
            value={value ?? ""} onChange={(event) => onChange(event.target.value)}
          />
          {unit === "years" && <span aria-hidden="true">years</span>}
        </span>
      )}
    </label>
  );
}

export function Fields({ questions, answers, update, error }) {
  return Object.entries(questions).map(([name, question]) => (
    <div key={name} className={["construction", "building_type", "safety_equipment"].includes(name) ? "full" : ""}>
      <Question name={name} question={question} value={answers[name]}
        onChange={(value) => update({ [name]: value })} invalid={error?.name === name} />
      {error?.name === name && <p role="alert" id="answer-error">{error.message}</p>}
    </div>
  ));
}
