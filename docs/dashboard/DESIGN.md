# Café Cover · Field Notes

## 1. Job
An underwriter or judge finds the next referral, checks the reason and price, and records a decision. Desktop first, with the same flow on mobile. Field Notes fits the real measurements in a case. The dark directions conflicted with the approved light workspace.

## 2. Idea
A café case file. The building material identifies the application, the facts sit in one row, and the note follows the price into history.

## 3. Colours
Porcelain #fdfdfb for paper, forest #173521 for primary ink, herb #51665a for secondary text, mist #eaf4e5 for the summary, pencil #dce5dd for rules, and lime #abed76 to signal the primary action. Keep the navy customer logo. Status glyphs and text carry meaning without hue.

## 4. Typography
The existing DM Sans combines clear tabular digits and a compact 800-weight heading in one local font. Use 14–16px for cases, 24px for section labels, 32–44px for the overview. Keep reading measures under 70 characters.

## 5. Rhythm
Use an 8px grid with 4px subdivisions, 44px targets, medium-density 72px rows, 10px fields and a 20px rounded summary. Shrink the column set at 768px and stack the key facts at 320px. A full-height drawer keeps the list in view on desktop and fills the phone.

## 6. Components
Overview totals and a searchable, filterable list with oldest referrals first. A review drawer for each application, a read-only record after decision, a separate history list, and a current rate guide. Include loading, empty, filtered-empty, stale, offline, error, hover, focus, disabled, submitting and success. Preserve draft input across failed saves. Offer explicit demo data loading from the API on a fresh database.

## 7. Images
Original gouache espresso machine on the summary echoes the painted customer street scene. Small café studies identify construction materials. Original SVG controls. Reuse the brand mark and locally hosted DM Sans under the existing OFL.

## 8. Motion
Short drawer entrance for context and press feedback under 200ms. Honour reduced motion. No animated totals or moving rows.

## 9. Voice
Name the decision and the customer-visible consequence. Distinguish the rate guide from an offer. No invented café names, trends, times or staff identities.

```
logo     Overview   Decisions   Rate guide        Customer view    role
[ Underwriting overview                             espresso machine ]
[ applications    needs review    auto-quoted    decided              ]
Applications                              search   status   sort
building / ID      submitted   revenue   staff   fryer   status   review
                                                               | case
                                                               | reasons
                                                               | guide
                                                               | note + send
```

Primary [Wise via Refero](https://styles.refero.design/style/367c0c6e-73a7-441c-a8ff-91d139ac60dc) for emphasis, secondary [Linear](https://linear.app/docs/triage) for density. Omit their marks, proprietary fonts and arrangements. Checked banned list. No chart, decorative statistics, nested cards or generic stack of tiles. Inputs use the existing API. No open questions.

## Customer quote form

The café owner starts the same case file the underwriter will review. Use the
same paper, ink, DM Sans digits and illustrated summary. The shopfront for
each construction material should match its row in the dashboard. Keep all
ten questions together and let the owner pick a demo case or describe the
café without pushing the form below those shortcuts.

```
logo      Get a quote    My quotes                 Underwriter    role
[ Get your café quote                                 espresso machine ]
Business details                     Demo cases       Your quote
Business type             Location                    Answers completed
Building material                                     Get my price
Building age              Cooking                     Start again
Fire safety equipment                                 Describe your café
Staff count               Yearly revenue              or saved result
Equipment and stock       Claims in three years
```

Stack the form and optional description at tablet widths. Move focus to a
missing answer or a submitted result. Preserve the answers after an error.
Only show a price returned by the API. Reserve lime for the current primary
action and use short press feedback with reduced motion support.
