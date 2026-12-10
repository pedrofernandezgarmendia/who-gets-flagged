# December 14 presentation plan (~15 minutes + individual technical defense)

- **Deck:** `slides/Who_Gets_Flagged_presentation.pptx`. It has 13 slides, and speaker notes are on every slide. Rebuild it with `python slides/build_slides.py`; every number is read from the three `results.json` files (pre-registered, Amendment 1, temporal check).
- **Demo:** `outputs/audit_view.html`. Follow `docs/DEMO_SCRIPT.md`.
- **Defense practice:** `docs/DEFENSE_BANK.md`.

## Speaker assignment (team to fill in)

The notes use "Speaker 1–4". Assign names below. Presenting a section is **not** a contribution claim; contributions are stated separately in the report (§12).

| Speaker | Name (team to assign) | Slides | Time |
|---|---|---|---|
| Speaker 1 | ______ | 1 (Mercy hook and decision), 10 (live demo, drives the laptop) | 1:00 + 2:15 |
| Speaker 2 | ______ | 2 (stakeholder), 3 (data), 8 (label defect), 11 (error case, mechanism, mitigation) | 1:00 + 1:15 + 1:00 + 1:30 |
| Speaker 3 | ______ | 4 (contract), 5 (baseline), 9 (amended decision), 12 (use and non-use) | 1:15 + 0:45 + 1:15 + 0:45 |
| Speaker 4 | ______ | 6 (experiments), 7 (pre-registered decision), 13 (recommendation) | 1:15 + 1:00 + 1:00 |

## Timing and handoffs

| # | Slide title (result-specific) | Time | Running | Handoff line (in the notes) |
|---|---|---|---|---|
| 1 | Who Gets Flagged? | 1:00 | 1:00 | "So who exactly is making this decision?" |
| 2 | An oversight team must decide: send a model on for more testing, or hold it back | 1:00 | 2:00 | — |
| 3 | 6,172 Broward County screenings, labelled by a recorded rearrest, not by guilt | 1:15 | 3:15 | "Before we looked at any results, we wrote down how we would judge the models." |
| 4 | We wrote the rejection rules down before seeing any held-out result | 1:15 | 4:30 | — |
| 5 | The bar to clear: random ranking finds 20%; our baseline finds 33% | 0:45 | 5:15 | "Did the forest clear it?" |
| 6 | The random forest catches exactly as many recorded rearrests: 278 vs 278 | 1:15 | 6:30 | "Which leaves the baseline, and the fairness check." |
| 7 | Under the pre-registered rules, neither model clears, so we hold both | 1:00 | 7:30 | "But then we checked the label itself." |
| 8 | Then we found a defect in the label: 99.7% 'rearrested' after March 2014 | 1:00 | 8:30 | "What happens to the decision?" |
| 9 | On the corrected data, logistic regression passes, but only just | 1:15 | 9:45 | "Let us show you this live." |
| 10 | Live demo: same 370 flags, different burdens | 2:15 | 12:00 | Error case → Speaker 2 |
| 11 | One typical false positive, and the pattern behind it | 1:30 | 13:30 | "So where may this kind of system be used, and where not?" |
| 12 | Use it to understand historical model behaviour, never to decide about a person | 0:45 | 14:15 | "Back to the oversight team's question." |
| 13 | Recommendation: advance logistic regression to more testing only, with fairness tested first | 0:45 | 15:00 | Questions |

**If you are running long:**
- Cut the optional abstention step (step 8) from the demo.
- Shorten slide 5 to one sentence, and skip the mitigation bullet on slide 11 ("33% vs 20% random").

## Mapping to the presentation grade (25 points)

| Area (points) | Where it is earned | What graders should see |
|---|---|---|
| Explanation and decision evidence (7) | Slides 2–9, 11–13 | A decision framed before results; denominators (58/444 vs 26/396); intervals; the HOLD outcome under the pre-set rules, the label defect and the amended ADVANCE outcome; the priors mechanism; what would change it |
| Live demo (7) | Slide 10 + `audit_view.html` | The analysis switch (pre-registered / Amendment 1 / temporal); same flagging share for both models; the 10/20/30% toggle; group error rates; the honest error case; the use boundary |
| Technical responses (6) | Q&A, using `DEFENSE_BANK.md` | Answers grounded in code and outputs: leakage, splitting, metric choice, FPR vs share of flags that were false, uncertainty |
| Individual command (5) | Each member's own sections and Q&A | Each member explains their own contribution **and** can answer outside their section. Readiness has **not** been verified; it requires the rehearsals below. |

## Rehearsal plan (not yet done — the team must do and log these)

| Rehearsal | When (suggested) | Setup | Pass criteria | Log (team fills) |
|---|---|---|---|---|
| R1: content run | By Dec 12 | Any laptop; full talk with a timer, then 10 min of mock Q&A from `DEFENSE_BANK.md`, with questions asked to someone *other than* the section owner | ≤ 15:30; every speaker answers at least 2 questions outside their own section | Date, time taken, problems |
| R2: dress rehearsal on the class machine | Dec 13 or the morning of Dec 14 | **The physical machine used in class.** Fresh clone of the **submitted tag**; run the setup in `DEMO_SCRIPT.md`; open the view; run the full talk with clicker and projector if possible | `python -m audit.selftest` prints four OK lines; view loads offline; the demo finishes in ≤ 2:45; time ≤ 15:00 | Date, machine, commit checked out, result |

**Checks on the class machine:**
- The Python version is 3.11 or later.
- Network access is available, or the committed `outputs/audit_view.html` is used.
- The display resolution makes the view readable. Browser zoom of 125–150% works well for a projector.

## Offline fallback recording (for technical failure only)

Record it after R1, from the submitted commit:

1. Open `outputs/audit_view.html` full-screen at 125% zoom.
2. Screen-record the demo steps 1–7 from `DEMO_SCRIPT.md`, with narration, in about 2½ minutes. Windows: Win+Alt+R (Xbox Game Bar), or the Snipping Tool's video mode. macOS: Cmd+Shift+5.
3. Save it as `fallback_demo.mp4` on the presentation laptop **and** on a USB stick. Do not commit it to the repository, because it is a large binary.
4. Test playback on the class machine during R2.
5. In class, use it only if the live demo fails. Say so plainly: "Our live demo isn't loading; this is a recording of the same view from the submitted commit."
