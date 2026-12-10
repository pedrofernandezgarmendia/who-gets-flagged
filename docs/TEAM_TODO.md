# What the team still has to confirm or do

| # | Item | By | Where | Status |
|---|---|---|---|---|
| 1 | **Team name: Mercy** (set 2026-12-07; filled into README, report and Blackboard draft in Session 2). Rebuild the PDF after item 4: `python report/build_report.py --team "Mercy"`. | Dec 10 | report, README | ☑ name / ☐ final PDF |
| 1b | **Accept or reject Amendment 1** (label defect; cohort ends 2014-03-31). It changes the decision, so every member must be able to explain it. Sign the table in `docs/EVALUATION_CONTRACT.md`. If the team rejects it, the report's recommendation section must say HOLD both. | Dec 10 | `docs/EVALUATION_CONTRACT.md` | ☐ |
| 1c | **Slides updated (Session 3):** 13 slides now tell the full story: pre-registered HOLD → label defect → Amendment 1 ADVANCE LR (narrow) → temporal check → priors mechanism → mitigation cost. Assign speakers to the two new slides (7b, 7c) in `docs/PRESENTATION_PLAN.md`. If the team rejects Amendment 1, edit the recommendation slide. | Dec 13 | `slides/` | ☑ deck / ☐ speakers |
| 2 | **Confirm or change the evaluation contract.** The criteria were proposed by the AI. If any value changes now, label it *exploratory* in the report, because the results have already been seen. | Dec 10 | `docs/EVALUATION_CONTRACT.md` (sign-off table) | ☐ |
| 3 | **Confirm the title change** to "Who Gets Flagged? A Machine Learning Fairness Audit Inspired by *Mercy*". | Dec 10 | report title | ☐ |
| 4 | **Write and confirm the individual contribution statements**, one per member, with evidence. | Dec 10 | report §12 → rebuild the PDF | ☐ |
| 5 | **Add your own AI-use entries.** Cover earlier use, and confirm who ran or reviewed Session 1. | Dec 10 | `AI_USE.md` | ☐ |
| 6 | **Create the team repository** (private or class-visible, as the course requires). Push this repository, create the final tag, and resolve its SHA. Commands are in `docs/BLACKBOARD_ENTRY_DRAFT.md`. | Dec 10 | GitHub or the course host | ☐ |
| 7 | **Fresh-clone check on each member's machine.** Run the README quick start and confirm `selftest` prints four OK lines. Record it in `docs/REPRODUCIBILITY_LOG.md`. | Dec 12 | 4 machines | ☐ ☐ ☐ ☐ |
| 7b | **Run `python -m audit.preflight` after tagging.** It lists every open placeholder, a stale PDF, failing self-tests and a missing or unpushed tag. When it passes, it prints the SHA for Blackboard. Check that the GitHub Actions run (`reproduce.yml`) is green on all three operating systems. | Dec 10 | repo root | ☐ |
| 8 | **Fill in the Blackboard text entry**: URL, SHA, and any access instructions. One member submits the PDF and the text entry before **Dec 10, 11:59 p.m. ET**. | Dec 10 | Blackboard | ☐ |
| 9 | Choose a code license (optional). | — | `README.md` | ☐ |
| 10 | Assign speakers. Run rehearsal R1 (content). | Dec 12 | `docs/PRESENTATION_PLAN.md` | ☐ |
| 11 | Run rehearsal R2 **on the class machine from the submitted tag**. Record the offline fallback demo and test it there. | Dec 13–14 | `docs/PRESENTATION_PLAN.md` | ☐ |
| 12 | Practise the defense bank, with each member answering outside their own section. | Dec 13 | `docs/DEFENSE_BANK.md` | ☐ |
| 13 | Film, check and submit the team video. | Dec 17 | `docs/VIDEO_HANDOFF.md` | ☐ |

**If you edit the report after tagging** (for example to add contribution statements), commit the change and move the final tag to the new commit, **before** you copy the SHA into Blackboard. The PDF does not contain the SHA, so it does not need regenerating for that.
