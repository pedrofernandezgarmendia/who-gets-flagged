# December 14 presentation plan (~15 minutes + individual technical defense)

- **Deck:** `slides/Who_Gets_Flagged_presentation.pptx`. It has 11 slides, and speaker notes are on every slide. Rebuild it with `python slides/build_slides.py`; every number is read from `outputs/results.json`.
- **Demo:** `outputs/audit_view.html`. Follow `docs/DEMO_SCRIPT.md`.
- **Defense practice:** `docs/DEFENSE_BANK.md`.

## Speaker assignment (team to fill in)

The notes use "Speaker 1–4". Assign names below. Presenting a section is **not** a contribution claim; contributions are stated separately in the report (Individual contributions section).

| Speaker | Name (team to assign) | Slides | Time |
|---|---|---|---|
| Speaker 1 | ______ | 1 (Mercy hook and decision), 8 (live demo, drives the laptop) | 1:15 + 2:30 |
| Speaker 2 | ______ | 2 (stakeholder), 3 (data), 9 (error case and robustness) | 1:00 + 1:30 + 1:30 |
| Speaker 3 | ______ | 4 (contract), 5 (baseline), 10 (use and non-use) | 1:30 + 1:00 + 1:00 |
| Speaker 4 | ______ | 6 (experiments), 7 (decision), 11 (recommendation) | 1:30 + 1:15 + 1:00 |

## Timing and handoffs

| # | Slide title (result-specific) | Time | Running | Handoff line (in the notes) |
|---|---|---|---|---|
| 1 | Who Gets Flagged? | 1:15 | 1:15 | "So who exactly is making this decision?" |
| 2 | An oversight team must decide: send a model on for more testing, or hold it back | 1:00 | 2:15 | — |
| 3 | 6,172 Broward County screenings, labelled by a recorded rearrest, not by guilt | 1:30 | 3:45 | "Before we looked at any results, we wrote down how we would judge the models." |
| 4 | We recorded the decision rules before held-out evaluation | 1:30 | 5:15 | — |
| 5 | The bar to clear: random ranking finds 20%; our baseline finds 33% | 1:00 | 6:15 | "Did the forest clear it?" |
| 6 | Both models caught 278 recorded rearrests and flagged different people | 1:30 | 7:45 | "Which leaves the baseline, and the fairness check." |
| 7 | Neither model clears the contract, so we hold both | 1:15 | 9:00 | "Let us show you this live." |
| 8 | Live demo: same recall, different people flagged | 2:30 | 11:30 | Error case → Speaker 2 |
| 9 | One illustrative false positive, and a separate group finding | 1:30 | 13:00 | "So where may this kind of system be used, and where not?" |
| 10 | Use it to understand historical model behaviour, never to decide about a person | 1:00 | 14:00 | "Back to the oversight team's question." |
| 11 | Recommendation: hold both, and here is the evidence that would change it | 1:00 | 15:00 | Questions |

**If you are running long:**
- Cut the optional abstention step (step 9) from the demo.
- Shorten slide 5 to one sentence ("33% vs 20% random").

## Mapping to the presentation grade (25 points)

| Area (points) | Where it is earned | What graders should see |
|---|---|---|
| Explanation and decision evidence (7) | Slides 2–7, 9–11 | A decision framed before results; denominators (58/444 vs 26/396); intervals; the HOLD outcome derived from the criteria recorded before held-out evaluation; what would change it |
| Live demo (7) | Slide 8 + `audit_view.html` | Equal overall recall; different subgroup flag counts; the 10/20/30% toggle; group error rates; the illustrative error case; the decision and use boundary |
| Technical responses (6) | Q&A, using `DEFENSE_BANK.md` | Answers grounded in code and outputs: leakage, splitting, metric choice, FPR vs share of flags that were false, uncertainty |
| Individual command (5) | Each member's own sections and Q&A | Each member explains their own contribution **and** can answer outside their section. Readiness has **not** been verified; it requires the rehearsals below. |

## Rehearsal plan (not yet done — the team must do and log these)

| Rehearsal | When (suggested) | Setup | Pass criteria | Log (team fills) |
|---|---|---|---|---|
| R1: content run | By Dec 12 | Any laptop; full talk with a timer, then 10 min of mock Q&A from `DEFENSE_BANK.md`, with questions asked to someone *other than* the section owner | ≤ 15:30; every speaker answers at least 2 questions outside their own section | Date, time taken, problems |
| R2: dress rehearsal on the class machine | Dec 13 or the morning of Dec 14 | **The physical machine used in class.** Fresh clone of the **submitted tag**; run the setup in `DEMO_SCRIPT.md`; open the view; run the full talk with clicker and projector if possible | `python -m audit.selftest` prints three OK lines; view loads offline; the demo finishes in ≤ 2:45; time ≤ 15:00 | Date, machine, commit checked out, result |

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
