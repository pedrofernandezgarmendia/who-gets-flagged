# AI use and verification log

The proposal (§6) committed us to the following:
- AI may support brainstorming, debugging, documentation and explanations.
- AI-generated code must be reviewed and tested.
- AI conclusions must not be treated as evidence without verification.

This log records what actually happened. **Team members must add their own entries** for any other AI use (e.g., chat assistants used for writing or studying). They must also confirm or change the decisions marked *proposed*.

## Session 1 — 2026-12-10: implementation and evidence package

- **Tool:** Claude (Anthropic), run as an agentic coding assistant in the Claude desktop app (Claude Code). It had file, shell and web-reading access on the local machine.
- **Who ran it:** the session was run from Pedro Fernandez's account. **[PEDRO TO CONFIRM; others to note whether they reviewed the output]**

### Material prompt (summary)

A single long brief asked the assistant to do the following:
- Build a reproducible retrospective audit of COMPAS risk predictions: logistic regression vs random forest, recall at 20% flagged, and false-positive-rate disparities.
- Record an evaluation contract before looking at held-out results.
- Build a local demo, the README, this log, a consolidated PDF, a Blackboard text-entry draft, slides with speaker notes, a defense question bank, and video and rehearsal plans.

The brief also set these constraints:
- Never invent results, approvals, contributions or links.
- Do not submit, publish or share anything.
- Keep raw identifiers out of the outputs.
- Treat the movie only as motivation.

### What the AI produced (all reviewable in Git history)

| Output | Files |
|---|---|
| Data retrieval with checksum | `audit/get_data.py` |
| Evaluation contract (values chosen by the AI) | `config/evaluation_contract.json`, `docs/EVALUATION_CONTRACT.md` |
| Pipeline, metrics, figures, demo view, self-tests | `audit/*.py` |
| All outputs | `outputs/` |
| Documentation | `README.md`, `docs/*.md`, this file |
| Report text and slide draft, including the speaker notes | `report/report.md`, `slides/build_slides.py` |

### What was verified and how

| Check | How | Result |
|---|---|---|
| Studio premise of *Mercy* | Read the Amazon page linked in the brief, via a web-fetch sub-agent | Confirmed: detective accused of murdering his wife, 90 minutes, AI judge. The page is dated 15 Dec 2025 (updated 23 Mar 2026) and gives a 22 March Prime Video release. |
| ProPublica methodology facts | Read the methodology article (web-fetch) | Broward County; 2013–2014 scores; public-records request; recidivism definition; reported FPRs |
| Cohort filters | Read `Compas Analysis.ipynb` at the pinned commit. The article does **not** list the filters. | The four filters were copied exactly. |
| Data integrity | SHA-256 check, enforced in code | Match |
| Cohort reproduces ProPublica | Row and race counts compared with the notebook | 6,172 rows; 3,175 / 2,103 / 509 / 343 / 31 / 11. Identical. |
| License | GitHub API `license` field; README and repository file list | None stated, so the raw data is not redistributed |
| Repeated persons | Duplicates checked on `id` and on name+DOB | None. The names were only processed locally and are never output. |
| Metric code | `audit/selftest.py` Part A, on a **synthetic** fixture labelled as such | Pass |
| Output consistency | Self-test Part B: equal k across models; recall = tp/positives; group counts sum to totals; contract hash matches; the error-case contributions reproduce the logit exactly | Pass |
| Determinism | Second full run, then `diff -r` on `outputs/tables` | Identical |
| Fresh clone | Clone into a new folder, new virtual environment, `pip install -r requirements.txt`, full run, compare tables | See `docs/REPRODUCIBILITY_LOG.md` |
| Demo view | Opened in a browser; toggled 10/20/30%; spot-checked numbers against the CSVs (e.g. 30%: 95/444 = 21.4%) | Matches; no console errors |
| PDF | Rendered each page to an image and inspected it; checked the links | 11 pages, no clipping found, 3 external links |
| Report numbers | Each number traced in `docs/RESULTS_MAP.md` | One arithmetic slip was found and fixed (see below) |

### Failures and corrections during the session

1. **Tooling.**
   - `pip.exe` was blocked ("Permission denied"). The fix was to use `python -m pip`.
   - Headless Edge with `--headless=new` and a profile inside the repository wrote no PDF. Switching to `--headless` with a temporary profile fixed it.
2. **Bug in the cohort profile code.** A malformed pandas expression computed the earliest screening date. It was caught on review before the first run and fixed.
3. **Line-ending-dependent hash.** On Windows, Git would rewrite line endings, so the contract hash could differ between machines. The fix was to normalise CRLF to LF before hashing, and a `.gitattributes` file was added.
4. **Figure and view defects found by visual inspection.**
   - Overlapping tick labels in the robustness figure.
   - Right-aligned text in the demo's error-case table.
   - Both were fixed. Re-running confirmed the tables were unchanged.
5. **Arithmetic slip in the report draft.** The draft said an upper bound ≤ 10 points would need a point estimate of "2–3 points." The correct figure is about 5.8 points or less. It was corrected before export.
6. **Rounding error in hand-typed report numbers.** The draft reported RF's recall lower bound as 31.3%; the computed value 0.31249 rounds to 31.2%. It was caught by comparing the report with the demo screenshot and fixed in the report and the results map. To prevent recurrences, `audit/selftest.py` Part C now recomputes 26 key report values from `results.json` and fails if the report does not state them.
7. **Counts written as floats.** The slide draft showed "278.0", because pandas stored integer counts as floats next to the random-reference rows. Counts are now stored as integers in the pipeline.
8. **Claim not supported by the source, so not made.** The ProPublica article does not state the cohort filters. They were verified from the notebook instead.

### Consequential decisions

| Decision | Status |
|---|---|
| Evaluation contract values: 20% capacity, τ = 0.10, δ = 0.02, qualification = random + 10 points, small-group rule ≥ 50 / 50, tie rule, split seed | **Proposed by the AI; not yet confirmed by the team.** Recorded before held-out results; see `docs/EVALUATION_CONTRACT.md` for confirmation lines. |
| Feature allowlist (age and sex included; race only for auditing; COMPAS only as a benchmark) | Proposed by the AI. Race-for-auditing-only matches the brief and proposal. |
| Title change to "Who Gets Flagged? A Machine Learning Fairness Audit Inspired by *Mercy*" | Proposed by the AI after seeing the results, as the brief allowed. **Team to confirm.** |
| Final recommendation: HOLD both | Follows mechanically from the contract. The team should confirm the interpretation. |
| Not redistributing raw data | Follows from the absence of a license. Team to revisit only after checking ProPublica's terms. |
| Contribution statements | **Not written by the AI.** Left as prompts for each member. |

### What the AI did not and could not verify

- Team members' own fresh-clone runs.
- The classroom presentation machine.
- Rehearsal timing.
- The team name.
- Individual contributions.
- Whether the course has a rubric beyond the brief. No course-specific rubric file was found on the machine; an unrelated "Milestone 5" rubric from another course was ignored.

## Session 2 — 2026-12-10: independent review, correction and re-verification

- **Tool:** Claude (Anthropic), as an agentic coding assistant in the Claude desktop app (Claude Code), with file and shell access on a macOS machine.
- **Who ran it:** the session was run from Giel Grouwels's account. **[GIEL TO CONFIRM]**
- **Input:** the shared archive `who-gets-flagged_v1.0-candidate.zip`. The archive has no Git history, so the changes below are delivered as a working copy plus a patch for the team's repository.

### Material prompts (verbatim summary)

1. "Rate the project 1 to 100 … use multiple professionals grading this exercise … tell me where we could improve to get closer to 100." The full course rubric and submission requirements were pasted in.
2. "Get the project to the 95."

### What the AI did

| Step | Output |
|---|---|
| Graded the package against the rubric and re-ran it in a clean Python 3.11 environment on macOS | Grade about 76/100; reproduction succeeded (`docs/REPRODUCIBILITY_LOG.md`, run 4) |
| Tested label validity by screening quarter | Found the label defect: 99.7% recorded rearrest from 2014 Q2 |
| Wrote Amendment 1 as a new file; the original contract is untouched | `config/contract_amendment_1.json`, `docs/EVALUATION_CONTRACT.md` |
| Refactored the pipeline to run three analyses from one command | `audit/run_audit.py` (`run`, `main`), `audit/core.py` (`build_cohort(screening_max)`, `temporal_split`) |
| Added exploratory analyses | Within-group calibration, FNR-gap bootstrap, race × sex and race × age slices, label-defect table and figure |
| Updated the demo view with an analysis selector | `audit/build_view.py` |
| Extended self-tests | Part B checks all three analyses, including no screening after the cutoff and no time overlap in the temporal split. Part D recomputes 33 Amendment 1 values quoted in the report. |
| Rewrote the report around both analyses; updated the docs | `report/report.md`, `README.md`, `docs/*` |

### What was verified and how

| Check | How | Result |
|---|---|---|
| Defect is real, not a coding error | Rate by quarter on the raw file after the four filters; `is_recid` matches `two_year_recid` in late rows | 872 of 875 late rows rearrested, 0.989–1.000 per quarter; 0.350–0.389 before |
| Pre-registered numbers unchanged by the refactor | `diff` of every table against the received archive | Identical apart from added FNR rows and one known 4th-decimal cell |
| Amendment cohort correct | Self-test: max screening date ≤ 2014-03-31; amendment hash matches the file | Pass |
| Temporal split has no leakage in time | Self-test: last train date < 2013-11-01 ≤ first test date | Pass |
| Intersectional cells add up | Self-test: cell FP and n sum to the race-group totals | Pass |
| Report numbers | Self-test Parts C and D | 26 + 33 values found |
| Demo view | Opened in a browser, switched analyses, checked the console | No errors |

### Failures and corrections in Session 2

1. A first version of the analysis-label footer overlapped the x-axis label on the figures. It was moved below the axes.
2. A first draft of the Part D check looked up the LR row at the 10% capacity instead of 20%, so it flagged a value that was correct. The lookup was fixed.
3. A sentence drafted for the data card contradicted itself about the race gap in the label. It was rewritten from the table values.

### Consequential decisions (Session 2)

| Decision | Status |
|---|---|
| Amendment 1: cohort ends 2014-03-31 | **Proposed by the AI after results; team must accept or reject** (`docs/EVALUATION_CONTRACT.md`) |
| Temporal cut 2013-11-01 as a robustness check | Proposed by the AI; about 70/30 by time |
| Recommendation: advance LR to further evaluation only, with fairness tested first | Follows the contract on the amended data; the report presents it as fragile. **Team to confirm.** |
| Team name "Mercy" filled in | Taken from the team's earlier decision (2026-12-07) |

## Session 3 — 2026-12-10: completing the evidence (Giel Grouwels's account) [GIEL TO CONFIRM]

### Material prompt (verbatim)
- "now get it to 100"

### What the AI did
- Added two exploratory analyses to all three runs:
  - a priors-stratified error analysis with direct standardisation (`priors_strata*.csv`, `fig9`);
  - a mitigation trade-off (Experiment F): a race-specific score offset and a no-priors model (`mitigation_tradeoff.csv`, `fig10`).
- Exported the selected LR as plain JSON (`frozen_model_lr.json`), with a self-test that it reproduces the fitted pipeline to 1e-9.
- Wrote `config/next_evaluation_plan.json`: pre-registered rules for the next evaluation, including a sample-size target.
- Wrote `audit/verify.py` (tolerance-based table comparison), `.github/workflows/reproduce.yml` (three-OS CI) and `audit/preflight.py` (pre-submission checker).
- Updated the slides (11 → 13), the report (§6 item 7, §7 mechanism, §9 next evaluation, §10, §11), self-test Part D (33 → 49 values) and the docs.

### What was verified and how
- All three analyses re-run; `selftest` 4 × OK, including the 16 new report values.
- `verify` against a copy of the outputs: OK on 69 tables. Against the committed Windows outputs: only the expected differences.
- `preflight` detects all open team placeholders (it found 18).
- The slide deck was checked for shapes running off the page. It was **not** checked visually, because Keynote's export hung; the team should page through it once.

### Failures and corrections in Session 3
- The error bars in `fig9` crashed on a tiny negative Wilson bound; fixed by clipping at zero.
- `verify` crashed on boolean columns; fixed by casting to float.
- The first preflight pattern missed "[PEDRO TO CONFIRM …]"; widened.
- The AI wrote "8.9 recall points" for the no-priors cost; the self-test caught it (true value 9.0); corrected.
- Two speaker-note strings broke the slide script (quoting); fixed.

### Consequential decisions (Session 3)

| Decision | Status |
|---|---|
| Mitigation is reported as a price, not adopted; race offsets are forbidden in the next evaluation | Proposed by the AI. **Team to confirm.** |
| Next-evaluation sample size ≥ 1,000 negatives per group | Proposed by the AI; derived from the observed FPRs. **Team to confirm.** |

### Not verified
- CI has not run (no team remote yet). Windows has not been re-run after Sessions 2–3.

## Earlier AI use

**[TEAM TO ADD]** Record any AI use before 2026-12-10, such as for the proposal. If there was none, state "none."
