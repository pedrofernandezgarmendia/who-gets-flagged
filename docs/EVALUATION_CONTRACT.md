# Evaluation contract (recorded 2026-12-10, before held-out results)

**Status:** analyst-proposed classroom criteria. The AI assistant proposed these values. Pedro Fernandez confirmed them on 2026-12-10, after the held-out results were known, without changing any value (see "Team confirmation" below). The machine-readable copy that the pipeline actually reads is [`config/evaluation_contract.json`](../config/evaluation_contract.json). The pipeline writes that file's SHA-256 into `outputs/results.json`, so a reviewer can check that the criteria used are the criteria recorded here. Git history shows this file was committed before any model code or result existed.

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
| Kamyl Mamri | _[TEAM TO CONFIRM]_ | |
| Giel Grouwels | _[TEAM TO CONFIRM]_ | |
| Pedro Fernandez | Yes, no change (confirmed after the held-out results were known) | 2026-12-10 |
| Rogelio Garza | _[TEAM TO CONFIRM]_ | |

If the team changes a criterion after seeing results, label the changed criterion **exploratory** in the report and keep this version in Git history.
