# AI use and verification log

### Generative AI use disclosure

We used ChatGPT in Codex to connect the premise of *Mercy* to an audit of criminal justice risk scores, sharpen the research question, draft the implementation brief, and review both versions of the package against the rubric. We used Claude to build the Python pipeline and offline demo, draft the report and slides, and propose the evaluation criteria. We compared the models using recall at 20% flagged because the oversight team needs to know how many recorded rearrests each model captures when both can flag the same number of cases. The random forest had a slightly higher ROC-AUC (0.726 vs. 0.720), but both models caught 278 of 843 recorded rearrests and flagged different people. The forest narrowly passed the false-positive-rate disparity check and fell short of the required recall improvement. Logistic regression’s disparity check was inconclusive, so the original evaluation criteria led us to hold both models. A second Claude review then found that screenings from April 2014 onward could not have a full two-year follow-up (99.7% recorded rearrest against 36.6% before), so we removed them in an amendment that kept every criterion unchanged. On the corrected data, logistic regression passed the disparity check narrowly, so we recommend advancing it to further independent evaluation only, with fairness tested first. We also tested whether the disparity persisted after removing age and sex. For logistic regression, the gap went from 6.5 to 6.7 percentage points, so removing those inputs did not resolve it. Codex reran Claude’s pipeline in a clean Python environment, checked the source data checksum, reproduced all 23 tables and figures exactly, and tested the demo controls at 10%, 20%, and 30%. That review also caught two places where the report went beyond the evidence: equal recall does not tell us whether the same people were flagged, and removing two features does not tell us what caused the disparity. The main limitation is that the data capture recorded rearrests in one county and period, so our next step would be to repeat the audit on newer, independent data and check how rearrests are recorded across groups. We decided which suggestions to keep after reviewing the pipeline outputs and calculations. We reviewed the final models, the robustness results, and the recommendation.

*This paragraph is the submission statement and appears verbatim in the report. The team supplied it on 2026-12-10; at Pedro Fernandez's request it was then edited to say 23 tables and figures, to add the closing review statement, and, in the merge, to describe the label-defect amendment. Statements about the Codex review were reported to Claude by the team; Claude did not observe that review.*

---

The proposal (§6) committed us to the following:
- AI may support brainstorming, debugging, documentation and explanations.
- AI-generated code must be reviewed and tested.
- AI conclusions must not be treated as evidence without verification.

This log records what actually happened. **Team members must add their own entries** for any other AI use (e.g., chat assistants used for writing or studying). They must also confirm or change the decisions marked *proposed*.

## Session 1 — 2026-12-10: implementation and evidence package

- **Tool:** Claude (Anthropic), run as an agentic coding assistant in the Claude desktop app (Claude Code). It had file, shell and web-reading access on the local machine.
- **Who ran it:** the session was run from Pedro Fernandez's account. Pedro Fernandez confirmed this on 2026-12-10.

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
| Report text and slide draft, including the speaker notes | `report/report.md`, `slides/build_slides.py` (the slides now sit in the separate presentation kit) |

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
| Evaluation contract values: 20% capacity, τ = 0.10, δ = 0.02, qualification = random + 10 points, small-group rule ≥ 50 / 50, tie rule, split seed | **Analyst-proposed classroom criteria**, proposed by the AI. Confirmed by Pedro Fernandez on 2026-12-10, after the held-out results were known; no value was changed. The other members have not recorded a confirmation. Recorded before held-out evaluation; not a formal preregistration. |
| Feature allowlist (age and sex included; race only for auditing; COMPAS only as a benchmark) | Proposed by the AI. Race-for-auditing-only matches the brief and proposal. |
| Title change to "Who Gets Flagged? A Machine Learning Fairness Audit Inspired by *Mercy*" | Proposed by the AI after seeing the results, as the brief allowed. Confirmed by Pedro Fernandez on 2026-12-10, after the held-out results were known; no value was changed. The other members have not recorded a confirmation. |
| Recommendation in the original analysis: HOLD both | Follows mechanically from the contract. Superseded by the Amendment 1 recommendation below. |
| Not redistributing raw data | Follows from the absence of a license. Team to revisit only after checking ProPublica's terms. |
| Contribution statements | Reported at team level at Pedro Fernandez's request, using only work on record. No individual work was invented for any member. |

### What the AI did not and could not verify

- Team members' own fresh-clone runs.
- The classroom presentation machine.
- Rehearsal timing.
- The team name.
- Individual contributions.
- Whether the course has a rubric beyond the brief. No course-specific rubric file was found on the machine; an unrelated "Milestone 5" rubric from another course was ignored.

## Session 2 — 2026-12-10: independent review, correction and re-verification

- **Tool:** Claude (Anthropic), as an agentic coding assistant in the Claude desktop app (Claude Code), with file and shell access on a macOS machine.
- **Who ran it:** the session was run from Giel Grouwels's account (confirmed by Pedro Fernandez on 10 December 2026).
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
| Original-analysis numbers unchanged by the refactor | `diff` of every table against the received archive | Identical apart from added FNR rows and one known 4th-decimal cell |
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
| Amendment 1: cohort ends 2014-03-31 | Proposed by the AI after results. Adopted by Pedro Fernandez on 2026-12-10; the other members have not yet recorded a decision (`docs/EVALUATION_CONTRACT.md`). |
| Temporal cut 2013-11-01 as a robustness check | Proposed by the AI; about 70/30 by time |
| Recommendation: advance LR to further evaluation only, with fairness tested first | Follows the contract on the amended data; the report presents it as fragile. Confirmed by Pedro Fernandez on 2026-12-10. |
| Team name "Mercy" filled in | Taken from the team's earlier decision (2026-12-07) |

## Session 3 — 2026-12-10: completing the evidence (Giel Grouwels's account; confirmed by Pedro Fernandez)

### Material prompt (verbatim)
- "now get it to 100"

### What the AI did
- Added two exploratory analyses to all three runs:
  - a priors-stratified error analysis with direct standardisation (`priors_strata*.csv`, `fig9`);
  - a mitigation trade-off (Experiment F): a race-specific score offset and a no-priors model (`mitigation_tradeoff.csv`, `fig10`).
- Exported the selected LR as plain JSON (`frozen_model_lr.json`), with a self-test that it reproduces the fitted pipeline to 1e-9.
- Wrote `config/next_evaluation_plan.json`: rules for the next evaluation, recorded in advance, including a sample-size target.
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
- The first preflight pattern missed one form of placeholder wording; widened.
- The AI wrote "8.9 recall points" for the no-priors cost; the self-test caught it (true value 9.0); corrected.
- Two speaker-note strings broke the slide script (quoting); fixed.

### Consequential decisions (Session 3)

| Decision | Status |
|---|---|
| Mitigation is reported as a price, not adopted; race offsets are forbidden in the next evaluation | Proposed by the AI. Adopted by Pedro Fernandez with the merged package on 2026-12-10. |
| Next-evaluation sample size ≥ 1,000 negatives per group | Proposed by the AI; derived from the observed FPRs. Adopted by Pedro Fernandez with the merged package on 2026-12-10. |

### Not verified
- CI has not run (no team remote yet). Windows has not been re-run after Sessions 2–3.

## Session 4 — 2026-12-10: final revision after the Codex review (Pedro Fernandez's account)

- **Tool:** Claude (Claude Code, Windows), working on the Session 1 repository in parallel with Sessions 2–3.
- **Prompt (summary):** the team's revision brief after the Codex review: insert the team's disclosure verbatim; correct claims that went beyond the evidence wherever the audience sees or hears them; leave contributions as missing rather than inventing them; rebuild and re-verify; publish nothing.
- **What changed:** added `flag_overlap` (who each model flags); "the forest adds nothing" became an exact recall statement (gain 0.0, interval −1.2 to +1.5, short of +2) plus "the models flag different people"; the forest's disparity pass is described as narrow (9.93 vs 10); the age-and-sex removal test no longer claims a cause; T-0627 is described as one illustrative case, kept apart from the group rates; "pre-registered" wording was replaced; the demo was reordered (overall recall → subgroup flag counts → error case → decision).
- **Later requests from Pedro:** change the disclosure to 23 tables and figures and add a review statement adapted from his Exercise 04 disclosure; record his confirmation of the criteria, title and recommendation; report contributions at team level.
- **Checks:** self-test OK; disclosure found in the PDF; PPTX text and notes read back and rendered; demo exercised at 10/20/30%; fresh clone #3 reproduced every table and figure byte for byte.

## Session 5 — 2026-12-10: merging the two branches (Pedro Fernandez's account)

- **Prompt:** "Yes, merge them", after Claude graded v1.2 (Sessions 2–3) against the rubric.
- **Independent check of the key new claim:** on the raw file after ProPublica's filters, Claude recomputed the label defect: 875 screenings from 2014-04-01, 872 of them (99.7%) recorded as rearrested, against 36.6% earlier.
- **What was merged:** v1.2's code and analyses were kept whole. Session 4's corrections were re-applied to v1.2's report, slides, demo and docs, and extended to the new material: the priors breakdown and calibration are described as descriptive, not causal. `flag_overlap` now runs in all three analyses. The Session 1 opening was restored to be spoiler-free. The disclosure was adapted to mention Amendment 1.
- **Later prompts from Pedro in the same session:** (1) the course's list of what the repository must contain, including an individual contribution statement for every member and the test that another person can clone the named commit, follow the README and reproduce the principal results; (2) a pitch-deck PDF and eleven slide headings that the presentation must follow.
- **What changed in response:** the README now includes `git checkout <COMMIT>`, a "check that you reproduced the principal results" section with the expected decisions, and a table mapping each required element to its file. Report §12 gives one statement per member, limited to what the project record shows; Claude did not add contributions for Kamyl, Giel or Rogelio. The slides, demo script, defense bank, rehearsal plan, video handoff, Blackboard draft and team to-do list were moved out of the graded repository into a separate presentation kit, so the repository contains only the required elements. The deck was rebuilt as eleven slides under the team's headings.
- **Contributions:** Pedro then stated who did what: Giel ran Sessions 2–3; Kamyl worked on the slides and presentation; Rogelio worked on the data and data card; Pedro did about half of the work. Claude wrote report §12 from those statements and did not add anything beyond them.
- **Decision recorded:** Pedro Fernandez adopted Amendment 1 by choosing the merged package. Kamyl, Giel and Rogelio have not recorded a decision.
- **Checks:** see `docs/REPRODUCIBILITY_LOG.md` (merged run) and the self-test.

## Earlier and other AI use

- **ChatGPT in Codex** (team): used to connect the premise of *Mercy* to the audit, sharpen the research question, draft the implementation brief, and review both versions of the package against the rubric, including a clean-environment rerun of an earlier version. Claude did not observe these sessions; this entry restates the team's disclosure.
