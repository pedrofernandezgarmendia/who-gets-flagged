# Evaluation contract (recorded 2026-12-10, before held-out results)

**Status:** analyst-proposed classroom criteria. The AI assistant proposed these values. **The team has not confirmed them yet** (see "Team confirmation" below). The machine-readable copy that the pipeline actually reads is [`config/evaluation_contract.json`](../config/evaluation_contract.json). The pipeline writes that file's SHA-256 into `outputs/results.json`, so a reviewer can check that the criteria used are the criteria recorded here. Git history shows this file was committed before any model code or result existed.

**Prior exposure, disclosed:** before writing this contract the analyst looked only at full-cohort descriptive statistics: 6,172 rows, overall prevalence 45.5%, race counts and race-level prevalence, and missingness. No model had been fit and no held-out metric had been computed.

## What is being decided

An algorithmic oversight team must decide whether to **advance a candidate model to further independent evaluation** or **hold it back**. "Advance" never means use on real people.

## Design

| Item | Choice | Why |
|---|---|---|
| Cohort | ProPublica's four filters on `compas-scores-two-years.csv` (6,172 rows) | This reproduces the published analysis cohort, so the audit can be compared with the original. |
| Target | `two_year_recid`, a **recorded** new arrest within two years | This is the source label. It is a proxy for re-offending, not a measure of it. |
| Features | age, sex, priors_count, three juvenile counts, charge degree | All are known at screening. Race is kept for auditing only. COMPAS scores are kept as a benchmark only. |
| Split | 70/30 stratified random split, seed 20261210 | `id` is unique and no name+DOB repeats, so person-level leakage across the split is not expected. |
| Tuning | 5-fold CV on training data, selected by CV recall@20% | Tuning is aligned with the primary metric. The held-out set is never used for tuning. |
| Primary metric | Recall at 20% flagged | This fits a fixed-capacity review decision: of the people with a recorded rearrest, how many land in the top 20%? 20% is an illustrative capacity, not one supplied by an agency. |
| Rounding and ties | k = floor(0.2·n + 0.5); ties broken by a fixed random key independent of the outcome | This makes the metric exactly reproducible, which matters for COMPAS's 10-level decile score. |
| Random reference | Expected recall = k/n | A ranking that carries no information. |
| Fairness diagnostic | FPR by race at 20% flagged; comparison named in advance: African-American vs Caucasian | These are the two groups with enough held-out support for interval estimates. |
| Small groups | Rates are reported only if the group has ≥50 held-out negatives and ≥50 positives | Below that, an FPR interval would be too wide to read. These groups are shown with counts only. |
| Uncertainty | Paired bootstrap over held-out cases, B = 2000 | This captures test-sample variability. It does not capture training variability, which the repeated-split check covers. |

## Decision rule

1. **Qualification:** the lower 95% bound of the candidate's recall@20% must be at least random + 0.10. A model that cannot clearly beat random ranking is not worth auditing further.
2. **Fairness (τ = 0.10):** |FPR(African-American) − FPR(Caucasian)| at 20% flagged.
   - **PASS:** the upper 95% bound is ≤ τ.
   - **FAIL:** the lower bound is > τ.
   - **INCONCLUSIVE:** anything else.
   - A 10-percentage-point gap is a deliberately loose, illustrative tolerance. ProPublica reported a gap of about 21 points for COMPAS's medium/high label.
3. **Challenger (δ = 0.02):** the random forest advances only if all of these hold:
   - it beats logistic regression by at least 2 points of recall@20% (about 1 more captured recorded rearrest per 50);
   - the paired interval for that difference is entirely above 0;
   - it qualifies;
   - it PASSES fairness.
4. Otherwise, **logistic regression** advances if it qualifies and PASSES fairness.
5. Otherwise, **HOLD both**. INCONCLUSIVE counts as not passing.
6. Sensitivity: the decision is recomputed for τ ∈ {0.05, 0.10, 0.15} and δ ∈ {0.01, 0.02, 0.05}.

These are not legal standards. Passing one disparity metric does not make a model fair. Other criteria, such as FNR parity and calibration within groups, can conflict with FPR parity when base rates differ.

## Robustness (recorded before held-out evaluation)

- 30 alternative split seeds, with the selected hyperparameters held fixed.
- Feature sensitivity: drop `sex`; then drop `sex` and `age`.

## Illustrative error case (selection rule recorded before held-out evaluation)

The case is the held-out logistic-regression false positive at 20% whose rank is closest to the median rank of all LR false positives. The rule fixes the choice in advance, so the case is not chosen for effect. It yields one illustrative case; it is not evidence about how often errors occur or to whom.

## Team confirmation

| Member | Confirms the criteria above (yes / proposes change) | Date |
|---|---|---|
| Kamyl Mamri | Yes, no change (after the held-out results were known; reported by Pedro Fernandez) | 2026-12-10 |
| Giel Grouwels | Yes, no change (after the held-out results were known; reported by Pedro Fernandez) | 2026-12-10 |
| Pedro Fernandez | Yes, no change (confirmed after the held-out results were known) | 2026-12-10 |
| Rogelio Garza | Yes, no change (after the held-out results were known; reported by Pedro Fernandez) | 2026-12-10 |

If the team changes a criterion after seeing results, label the changed criterion **exploratory** in the report and keep this version in Git history.

---

## Amendment 1 (recorded 2026-12-10, AFTER the original results)

Machine-readable copy: [`config/contract_amendment_1.json`](../config/contract_amendment_1.json). Its SHA-256 is stamped into `outputs/amendment1/results.json` and `outputs/amendment1_temporal/results.json`. **The contract above is not edited.**

| Item | Amendment |
|---|---|
| What changes | **The cohort only:** screenings after 2014-03-31 are removed (5,297 of 6,172 rows remain). |
| What does not change | Metric, 20% capacity, τ = 0.10, δ = 0.02, qualification rule, tie rule, split rule and seed, tuning grid, bootstrap, group-support rule, error-case rule. |
| Why | Records end on 2016-04-01. A screening from 2014-04-01 on cannot have a full two-year follow-up, so in the two-year file it appears only if rearrested: the recorded rearrest rate is 99.7% (872/875). This is a label defect, not a property of the people. See `docs/DATA_CARD.md`. |
| Why this cutoff | It is fixed by the documented end of follow-up minus two years, not by model results. |
| Added robustness | A temporal check: train on screenings before 2013-11-01, test on 2013-11-01 to 2014-03-31, with the same decision rule. It is reported as robustness, not as a second primary test. |
| Reporting | Both the original and the amended results are reported side by side. The amendment changed the decision (HOLD both → ADVANCE logistic regression), and the report says so. |
| Status | Proposed by the AI assistant (Session 2). Adopted by all four members on 2026-12-10 (Pedro Fernandez directly; Kamyl, Giel and Rogelio as reported by Pedro). |

| Member | Accepts Amendment 1 (yes / no / proposes change) | Date |
|---|---|---|
| Kamyl Mamri | Yes (reported by Pedro Fernandez) | 2026-12-10 |
| Giel Grouwels | Yes (reported by Pedro Fernandez) | 2026-12-10 |
| Pedro Fernandez | Yes (adopted with the merged package) | 2026-12-10 |
| Rogelio Garza | Yes (reported by Pedro Fernandez) | 2026-12-10 |

**Added after results (exploratory, not part of the decision rule):** calibration within groups, a bootstrap interval for the FNR gap, race × sex and race × age slices, a priors-stratified analysis with direct standardisation, and a mitigation trade-off. They are computed in all three analyses.

## Next evaluation (rules recorded now, before any such data exists)

Rules: [`config/next_evaluation_plan.json`](../config/next_evaluation_plan.json). Summary:
- score the frozen model `outputs/amendment1/frozen_model_lr.json`, with no refitting;
- use data with complete two-year follow-up;
- include at least 1,000 non-rearrested people per compared group;
- apply the same τ = 0.10 gate, where INCONCLUSIVE or FAIL stops;
- report the slices, the priors-standardised gap and calibration within groups;
- do not use race-specific score offsets.

**Status:** proposed by the AI (Session 3); the team confirms it together with Amendment 1.
