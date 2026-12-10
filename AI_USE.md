# AI use and verification log

## Generative AI use disclosure (submission statement)

This statement uses the same format as the disclosure in Pedro Fernandez's Exercise 04 notebook: tools and their purpose, the key judgment calls with reasons, what was checked, the limitation, and the human review. It is reproduced in report §11. The detailed log below supports it.

We used Claude (Anthropic), run as a coding assistant in the Claude desktop app, to write the audit pipeline, the offline audit view and the documentation, to draft this report and the slides, and to propose the evaluation contract. We kept race out of both models and used it only to audit their errors, because a model that never sees race can still treat groups differently through prior-arrest counts: dropping sex and age still left a 6.7-point false-positive gap, so leaving columns out did not remove the disparity. We judged the models on recall at 20% flagged rather than on accuracy or ROC-AUC, because the oversight question is who ends up in a fixed number of reviewed files. The random forest had the slightly higher AUC (0.726 vs 0.720) but flagged exactly as many recorded rearrests (278 of 843), so we did not advance it. We fixed the fairness tolerance (10 points), the recall margin (2 points) and the rule for choosing the illustrative error case before looking at held-out results, so case T-0627 is a typical false positive, not one picked to make a point. We checked the assistant's work against sources and reruns rather than taking it on trust:
- the cohort count (6,172) and race counts against ProPublica's own notebook;
- the data checksum;
- two fresh clones that reproduced every table exactly;
- an automated check that the report's numbers match the pipeline output.

We added that last check after the assistant rounded one interval bound wrongly (31.3% instead of 31.2%). The main limitation is that the label is a recorded rearrest, not offending itself, so our next step would be testing on recent independent data and auditing how rearrests are recorded. [TEAM TO CONFIRM before submission, then delete this bracket: We decided which suggestions to keep after reviewing the outputs and calculations, and we reviewed the final models, the robustness results and the recommendation.] The full prompt summary, checks and corrections are in `AI_USE.md`.

*If you also use ChatGPT or another assistant, for example to critique the package against the rubric, add one sentence naming the tool and what it was used for, as the Exercise 04 disclosure does.*

---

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
- The team name. It was **provided by Pedro Fernandez** in the session on 2026-12-10 ("Mercy") and applied to all materials; the AI did not choose it.
- Individual contributions.
- Whether the course has a rubric beyond the brief. No course-specific rubric file was found on the machine; an unrelated "Milestone 5" rubric from another course was ignored.

## Earlier AI use

**[TEAM TO ADD]** Record any AI use before 2026-12-10, such as for the proposal. If there was none, state "none."
