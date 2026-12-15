# Underwriter dashboard verification

## Try the demo

Start FastAPI and Vite as described in the [README](../../README.md). Choose **Underwriter** and **Open dashboard** or visit [/underwriter](http://localhost:5173/underwriter). In an empty workspace, **Load demo cases** saves the six valid examples through the quote API. This is optional and writes demo rows to that server’s database. The seventh fixture intentionally fails validation, so the loader skips it. In a workspace with records, use the customer form to add more examples.

Choose **Review** on a referral. The guide shows how the current rates add up. Accept uses that amount, Counter sets a different premium and Decline sends no price. All three require a customer note. Under Decisions, find the result by ID. Follow **Customer view** and reopen the same quote by number to see the message. The customer screen requires explicit acceptance before a simulated purchase.

## Gate A · Technical

- During design review, anti-slop lint returned 100/100 for the dashboard directory and 100/100 for the HTML. Impeccable found no dashboard issues.
- The integrated React and FastAPI branch passed 100 Python tests, Ruff, JavaScript syntax checks and the Vite production build. In a disposable database, the React underwriter tab opened the dashboard and the loader created six examples. The RM720 decision for quote #2 and its note appeared in Decisions and on the reopened customer quote. The purchase button stayed disabled pending customer acceptance.

### Original dashboard preview

- Real API tests in Chromium and WebKit covered a failed fetch with recovery, pagination, filtering, exact ID lookup, the required note, each decision, stale records, customer consent and purchase, and bought offers in history. A WebKit issue where leaving the note changed the submit button during a click was fixed and retested.
- Chromium screenshots covered 320, 360, 390, 600, 710, 711, 768, 800, 960, 961, 1024, 1140, 1280 and 1440 CSS pixels. No horizontal overflow. On very short phones, the first action needs a scroll. On desktop it is above the fold. Keyboard activation and Escape returned focus to the row. The drawer skips motion under reduced motion.
- Axe reported no WCAG A/AA findings on the sampled queue, empty state, drawer and rate guide. Text contrast is 9.64:1 on lime, 5.46:1 for secondary summary text and 6.62:1 on the review badge. Control outlines measure 3.12:1 or higher against paper. This browser review does not certify every device or assistive technology.
- Hover and focus identify actions. Loading disables actions that depend on the response. Errors and empty results have recovery actions. Only server-confirmed decisions update the list.

## Gate B · Judgment

The case file ties each café's building material to its review. The three different shop fronts represent the actual building options. Removing the artwork leaves the ID, material, price inputs, status, reasons and working actions intact. The display uses fictional rates and recorded demo data only. The independent first-look review picked Review immediately on both phone and desktop.

[Wise via Refero](https://styles.refero.design/style/367c0c6e-73a7-441c-a8ff-91d139ac60dc) informed heading weight and action contrast, while [Linear Triage](https://linear.app/docs/triage) informed queue density. Their brand marks, layouts and domain-specific fields were left out so the interface stays specific to Café Cover. See the [source log](research-notes.md) and [design](DESIGN.md).

Self-assessment totals 45/50. Direction 9, hierarchy 9, restraint 9, realness 9 and craft 9.

## Captures

[Phone](../screenshots/underwriter-320.webp) · [Tablet](../screenshots/underwriter-768.webp) · [Desktop](../screenshots/underwriter-1280.webp) · [Loading](../screenshots/underwriter-loading.webp) · [Empty](../screenshots/underwriter-empty.webp) · [Error](../screenshots/underwriter-error.webp) · [Review](../screenshots/underwriter-drawer.webp) · [Decisions](../screenshots/underwriter-decisions.webp)

The overview and decision tests used separate temporary databases. Application numbers and totals differ between captures.
