# AI use and verification log

### Generative AI use disclosure

We used ChatGPT in Codex to connect the premise of *Mercy* to an audit of criminal justice risk scores, sharpen the research question, draft the implementation brief, and review both versions of the package against the rubric. We used Claude to build the Python pipeline and offline demo, draft the report and slides, and propose the evaluation criteria. We compared the models using recall at 20% flagged because the oversight team needs to know how many recorded rearrests each model captures when both can flag the same number of cases. The random forest had a slightly higher ROC-AUC (0.726 vs. 0.720), but both models caught 278 of 843 recorded rearrests and flagged different people. The forest narrowly passed the false-positive-rate disparity check and fell short of the required recall improvement. Logistic regression’s disparity check was inconclusive, so the evaluation criteria led us to hold both models. We also tested whether the disparity persisted after removing age and sex. For logistic regression, the gap went from 6.5 to 6.7 percentage points, so removing those inputs did not resolve it. Codex reran Claude’s pipeline in a clean Python environment, checked the source data checksum, reproduced all 23 tables and figures exactly, and tested the demo controls at 10%, 20%, and 30%. That review also caught two places where the report went beyond the evidence: equal recall does not tell us whether the same people were flagged, and removing two features does not tell us what caused the disparity. The main limitation is that the data capture recorded rearrests in one county and period, so our next step would be to repeat the audit on newer, independent data and check how rearrests are recorded across groups. We decided which suggestions to keep after reviewing the pipeline outputs and calculations. We reviewed the final models, the robustness results, and the recommendation.

*This paragraph is the submission statement, supplied by the team on 2026-12-10 and reproduced verbatim in the report. The log below supports it. Statements in it about the Codex review were reported to Claude by the team; Claude did not observe that review (see Session 2).*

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
| Evaluation contract values: 20% capacity, τ = 0.10, δ = 0.02, qualification = random + 10 points, small-group rule ≥ 50 / 50, tie rule, split seed | **Analyst-proposed classroom criteria**, proposed by the AI. Confirmed by Pedro Fernandez on 2026-12-10, after the held-out results were known; no value was changed. The other members have not recorded a confirmation. Recorded before held-out evaluation; not a formal preregistration; see `docs/EVALUATION_CONTRACT.md` for confirmation lines. |
| Feature allowlist (age and sex included; race only for auditing; COMPAS only as a benchmark) | Proposed by the AI. Race-for-auditing-only matches the brief and proposal. |
| Title change to "Who Gets Flagged? A Machine Learning Fairness Audit Inspired by *Mercy*" | Proposed by the AI after seeing the results, as the brief allowed. Confirmed by Pedro Fernandez on 2026-12-10, after the held-out results were known; no value was changed. The other members have not recorded a confirmation. |
| Final recommendation: HOLD both | Follows mechanically from the contract. Confirmed by Pedro Fernandez on 2026-12-10, after the held-out results were known; no value was changed. The other members have not recorded a confirmation. |
| Not redistributing raw data | Follows from the absence of a license. Team to revisit only after checking ProPublica's terms. |
| Contribution statements | Reported at team level at Pedro Fernandez's request (2026-12-10). The statement uses only work on record: the proposal and team contract, the team's ChatGPT/Codex and Claude use described in the disclosure, and Pedro's documented actions. No individual work was attributed to Kamyl, Giel or Rogelio beyond being authors of the proposal and team contract. |

### What the AI did not and could not verify

- Team members' own fresh-clone runs.
- The classroom presentation machine.
- Rehearsal timing.
- The team name. It was **provided by Pedro Fernandez** in the session on 2026-12-10 ("Mercy") and applied to all materials; the AI did not choose it.
- Individual contributions.
- Whether the course has a rubric beyond the brief. No course-specific rubric file was found on the machine; an unrelated "Milestone 5" rubric from another course was ignored.

## Session 2 — 2026-12-10: final revision after external review

- **Tool:** Claude (Anthropic), Claude Code in the Claude desktop app, run from Pedro Fernandez's account.
- **Separate tool, not observed by Claude:** ChatGPT in Codex. According to the team's revision brief, Codex reran the pipeline in a clean environment, checked the data checksum, compared the tables and figures and tested the demo at 10%, 20% and 30%. Claude has no record of that run beyond the brief.

### Material prompt (summary)

A revision brief from the team asked Claude to:
- replace the disclosure with a paragraph the team supplied, verbatim;
- correct claims that went beyond the evidence, in every place the audience sees or hears them;
- leave contribution statements as missing rather than turning proposed roles into completed work;
- rebuild the PDF, slides and demo, rerun the self-test, and produce a new review ZIP;
- not publish, push, move a tag or submit anything.

### What changed

- **New evidence, no new modelling:** `audit/run_audit.py` gained `flag_overlap`, which counts who each model flags at 10%, 20% and 30%. Output: `outputs/tables/flag_overlap.csv`, also in `results.json`. Data, split, models, contract and every earlier number are unchanged; the rerun left every existing table and figure byte-identical.
  - At 20%: 299 flagged by both models; 71 by logistic regression only and 71 by the forest only, each set including 50 recorded rearrests. Black defendants flagged: 259 by logistic regression, 251 by the forest.
- **Claims corrected** in the report, slides and notes, demo, demo script, README, presentation plan, defense bank and video handoff:
  - "the forest adds nothing" → equal recall (278 of 843), estimated gain 0.0 points (95% interval −1.2 to +1.5), short of the required 2 points; the models flag different people.
  - The forest's disparity check is described as a narrow pass (upper bound 9.93 points vs 10).
  - The age-and-sex removal test is described as showing the gap persists (6.5 → 6.7), not as identifying its cause.
  - T-0627 is described as one illustrative false positive selected by the contract rule, near the median rank. It is no longer used as evidence of a group pattern; subgroup FPRs are presented as a separate finding.
  - "pre-registered", "pre-set" and "pre-specified" wording replaced with "recorded before held-out evaluation" and "analyst-proposed classroom criteria".
- **Demo order** changed to: equal overall recall → subgroup flag counts → failure case → decision and oversight recommendation.
- **Contributions:** all four marked as not yet provided.

### Checks

| Check | Who | Result |
|---|---|---|
| `python -m audit.selftest` | Claude | Part A, B and C all OK; 26 report values matched `results.json`; decision HOLD both |
| Disclosure present in the PDF (text extraction, whitespace normalised) and verbatim in this file | Claude | Present in both; verbatim in `AI_USE.md` and `report/report.md` |
| PPTX text and speaker notes read back; slides rendered | Claude | 11 slides, all with notes; slide 6 title exact; slides 6–9 and 11 rendered in PowerPoint with no overflow |
| Demo exercised at 10%, 20% and 30%; values at 20% compared with `results.json` | Claude | All three shares render; at 20%: recall 278/843 for both, overlap 299/71/71, African-American flagged 259 vs 251, T-0627, HOLD both, all matching `results.json` |
| Clean-environment rerun and demo test (earlier package version) | Codex, as reported by the team | not observed by Claude |
| Fresh-clone runs by team members | Team | **not yet done / not confirmed** |

### Human decisions confirmed in this revision

- The disclosure paragraph: written and supplied by the team; inserted unchanged, then edited at Pedro Fernandez's request as described below.
- Team name "Mercy": provided by Pedro Fernandez earlier on 2026-12-10.
- Disclosure edits requested by Pedro Fernandez on 2026-12-10: the count changed from 24 to 23 tables and figures (the version Codex ran), and a closing human-review statement was added, adapted from the Exercise 04 disclosure.
- Contract values, title and recommendation: confirmed by Pedro Fernandez on 2026-12-10, after the results were known, without changes.
- Contributions: reported at team level at Pedro Fernandez's request; no individual statements were invented.

### Note for the team

Both earlier notes are resolved: the disclosure now says 23 tables and figures and includes the human-review statement. Each member should be ready to say what they personally reviewed.

## Earlier AI use

**[TEAM TO ADD]** Record any AI use before 2026-12-10, such as for the proposal. If there was none, state "none."
