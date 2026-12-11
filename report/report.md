# Who Gets Flagged? A Machine Learning Fairness Audit Inspired by *Mercy*

**Final System & Evidence Package** · AI & Machine Learning for Business · December 2026

**Team Mercy:** Kamyl Mamri · Giel Grouwels · Pedro Fernandez · Rogelio Garza

## What we found

We would send logistic regression for independent testing, starting with its false-positive rates. It narrowly passed our rules on the corrected cohort. When we trained on earlier cases and tested on later ones, the evidence was too uncertain and the rule said to hold both models.

| At 20% flagged | What happened |
|---|---|
| Original cohort | Both models caught 278 of 843 recorded rearrests (33.0%). They shared 299 of their 370 flags. The estimated recall gain for the forest was zero (95% interval −1.2 to +1.5 percentage points), so our decision was to hold both. |
| Corrected cohort | Logistic regression caught 38.7% of recorded rearrests. Its Black–white false-positive gap had an upper 95% bound of 9.4 points, just inside the 10-point tolerance. |
| Temporal check | The same upper bound was 10.6 points when we tested on a later period. That put the result back in the inconclusive range. |

The cohort correction matters. ProPublica's records end in April 2016. Of the 875 cases screened too late for two full years of follow-up, 872 were recorded as rearrested. We excluded those cases under Amendment 1 and published both sets of results below.

## 1. Why we chose this question

In *Mercy*, a detective accused of murder has 90 minutes to prove his innocence to an AI judge. That premise gave us a question we could actually test: if an oversight team is considering a model, how would it find out who the model gets wrong? [Studio synopsis](https://www.aboutamazon.com/news/entertainment/mercy-chris-pratt-amazon-mgm-studios)

## 2. What the oversight team has to decide

Our stakeholder is a public-sector accountability team. It has to decide whether either model deserves further independent evaluation. We give both models the same number of flags and ask which catches more recorded rearrests and how the errors fall across groups.

A **false positive** is a flag for someone with no recorded rearrest. A **false negative** is a recorded rearrest the model misses. Those distinctions matter because an erroneous flag could have serious consequences in a real setting. This project's scope is the historical audit. Individual decisions about guilt, bail, sentencing, and supervision are outside it.

## 3. Data: source, cohort, target and permissions

The full data card is in `docs/DATA_CARD.md`.

**Source and access**
- **File:** `compas-scores-two-years.csv` from [propublica/compas-analysis](https://github.com/propublica/compas-analysis) at commit `bafff5da3f2e`, SHA-256 `c451db85…0cc7d`.
- **Origin:** ProPublica obtained the scores from the Broward County (Florida) Sheriff's Office through a public-records request ([methodology](https://www.propublica.org/article/how-we-analyzed-the-compas-recidivism-algorithm)).
- **Permissions:** the repository states **no license**. The raw file contains names and dates of birth. So we **do not redistribute row-level data**. The pipeline downloads the pinned file and verifies its checksum.

**Cohort**
- **Filters:** ProPublica's four published filters, verified against their notebook. They leave 6,172 of 7,214 rows, with screenings from 2013-01-01 to 2014-12-31.
- **Unit of analysis:** one pretrial COMPAS screening of one defendant.
- **Repeats:** `id` is unique and no name + DOB pair repeats, so a random split does not put the same person in both sets.

**Target**
- `two_year_recid`, a **recorded new arrest within two years**. Prevalence is 45.5% overall: 52.3% African-American, 39.1% Caucasian, 37.1% Hispanic.
- This is a proxy shaped by policing and booking practices. It is not guilt, it does not capture all offending, and it is not a person's intrinsic risk.

**Label defect found after the original run, and Amendment 1** (`config/contract_amendment_1.json`)

![Label defect](../outputs/amendment1/figures/fig0_label_defect.png)

- ProPublica linked the scores to criminal records **only through 2016-04-01**. A screening on or after 2014-04-01 therefore cannot have a full two-year follow-up.
- Almost every late screening retained in the two-year file had a recorded rearrest. The recorded rate is **99.7%**: 872 of 875, with only 3 not rearrested. Before the cutoff it is **36.6%**, between 35% and 39% in every quarter (`amendment1/tables/label_rate_by_quarter.csv`).
- These rows are 14.2% of the cohort. They inflate prevalence from 36.6% to 45.5%. The late screenings overrepresent cases with recorded rearrests.
- This problem in ProPublica's two-year file is described in the literature (Barenstein, *ProPublica's COMPAS Data Revisited*, arXiv:1906.04711, 2019). We had cited the 1 April 2016 cutoff in our data card without drawing the consequence.
- **Amendment 1** keeps screenings up to 2014-03-31: 5,297 rows. Claude proposed it. All four team members adopted it on December 10, after seeing the original results. The cutoff follows from the documented end of follow-up, not from model results. We kept the metric, thresholds, seeds, tuning grid, and group-support rule.
- Because the amendment was made *after* seeing the original results, we report both analyses side by side (Section 5). The original contract file is untouched, and its hash is still stamped into every results file.

**Features**
- **Allowlist** (all known at screening): age, sex, prior count, three juvenile counts, charge degree.
- **Race** is used only to group results.
- **COMPAS scores** are never model inputs. The decile score is shown only as a descriptive benchmark on the same held-out cases.
- **Excluded:** identifiers and every post-screening or outcome field.
- Omitting race does not make a model fair: prior arrests, age and the label itself can carry related information.

**Split and tuning**
- **Original analysis:** stratified 70/30 split (seed 20261210): 4,320 training rows and 1,852 held-out rows.
- **Amendment 1:** the same split rule on 5,297 rows gives 3,707 training rows and 1,590 held-out rows.
- **Temporal check (Amendment 1):** train on 3,657 screenings from 2013-01-01 to 2013-10-31, and test on 1,640 from 2013-11-01 to 2014-03-31. This is about 70/30 by time and is closest to how a tool would really be used: fit on the past, applied to later cases.
- Preprocessing is fitted on training data only.
- Hyperparameters were chosen by 5-fold CV on training data only, separately in each analysis.

## 4. Evaluation contract (recorded before held-out evaluation)

**Status**
- Recorded 2026-12-10 in `config/evaluation_contract.json` and committed in Git *before any model code existed*. The pipeline stamps the contract's hash into every results file. It is not a formal preregistration.
- These are **analyst-proposed classroom criteria**. The AI assistant proposed them. All four members confirmed them on December 10, after the held-out results were known, without changing any value. They are not legal standards.
- Disclosure: before recording the contract, the analyst had seen only full-cohort descriptive statistics.

| Element | Choice |
|---|---|
| Primary metric | **Recall at 20% flagged:** recorded rearrests among the top-ranked 20% ÷ all recorded rearrests in the held-out set (denominator 843). 20% is an illustrative capacity, not one an agency supplied. |
| Ranking rule | k = floor(0.2 · 1,852 + 0.5) = 370 cases. Ties are broken by a fixed random key drawn independently of outcomes. This matters for the 10-level COMPAS decile. |
| Reference | Random ranking. Expected recall = k / n = 20.0%. |
| Fairness diagnostic | **False-positive rate (FPR)** by race = flagged ÷ cases with **no** recorded rearrest in that group. Comparison named in the contract: African-American vs Caucasian. False-negative rates, counts and intervals are also reported. |
| Small groups | Rates are reported only for groups with ≥ 50 held-out cases in *each* outcome class: African-American, Caucasian, Hispanic. Other (n = 101), Asian (11) and Native American (3) are shown as counts only. |
| Uncertainty | Paired bootstrap over the held-out cases (2,000 resamples, same resample for every model, models not refit). Wilson intervals for individual group rates. |
| Qualify | Lower 95% bound of recall@20% ≥ random + 10 points (≥ 30.0%). |
| Fairness (τ = 0.10) | Based on the 95% bounds of the FPR gap. **PASS** if the upper bound is ≤ 0.10. **FAIL** if the lower bound is > 0.10. Otherwise **INCONCLUSIVE**. |
| Challenger (δ = 0.02) | Advance the random forest only if it beats logistic regression by ≥ 2 points of recall with a paired interval above 0, **and** it qualifies, **and** it passes fairness. |
| Then | Advance logistic regression if it qualifies and passes fairness. Otherwise **hold both**. INCONCLUSIVE counts as not passing. |
| Amendment 1 (post-results) | Cohort ends 2014-03-31 because of the label defect (Section 3). Criteria unchanged. Adds a temporal check as robustness evidence, not as a second primary test. |

**Why these choices**
- **Recall at a fixed share** fits a capacity-limited review: if only 370 of 1,852 files can get attention, how many of the people with a recorded rearrest are among them?
- **The FPR gap** asks whether people who were *not* rearrested bear the burden of being flagged at different rates.
- **The 10-point tolerance is deliberately loose.** ProPublica reported a gap of about 21 points for COMPAS's medium/high label. A loose tolerance makes a FAIL or INCONCLUSIVE result harder to dismiss.

## 5. Baselines, experiments and results

We start with the analysis we originally planned, then show how the corrected cohort and temporal check changed the result.

### 5.1 Model comparison (Experiment A, original analysis)

**What we tried**
- **Logistic regression:** C ∈ {0.01, 0.1, 1, 10}.
- **Random forest:** 500 trees, max_depth ∈ {4, 6, 8, none} × min_samples_leaf ∈ {5, 20, 50}.
- Both were tuned by 5-fold CV on recall@20% using training data only.
- CV recall barely moved across the grid: 0.331–0.332 for LR and 0.329–0.337 for RF (`outputs/tables/tuning_cv.csv`).
- Selected settings: **LR C = 0.01** and **RF max_depth = none, min_samples_leaf = 50**.

**Held-out results** (n = 1,852; 843 with a recorded rearrest; 1,009 without):

| At 20% flagged (370 cases) | Recall (95% CI) | Precision of flags | FPR | ROC-AUC | Brier |
|---|---|---|---|---|---|
| Random ranking (expected) | 20.0% | 45.5% | 20.0% | 0.50 | – |
| **Logistic regression** | **33.0%** (31.1–34.9) · 278/843 | 75.1% (278/370) | 9.1% (92/1,009) | 0.720 | 0.213 |
| Random forest | 33.0% (31.2–35.0) · 278/843 | 75.1% | 9.1% | 0.726 | 0.212 (uncalibrated score) |
| COMPAS decile (benchmark only) | 32.3% (30.5–34.4) · 272/843 | 73.5% | 9.7% | 0.700 | – |

**What we learned**
- **Both models caught 278 recorded rearrests and flagged different people.**
  - The forest's estimated recall gain at 20% is 0.0 points (paired 95% CI −1.2 to +1.5). The contract required at least +2 points with an interval above zero, so it fell short.
  - At 10% and 30% flagged it is 1.1 and 1.3 points *behind*.
  - Its ROC-AUC is 0.006 higher (0.726 vs 0.720). That does not change how many recorded rearrests it captures at the capacity that matters.
  - **Equal recall does not mean the same people.** Of the 370 cases each model flags, 299 are flagged by both and 71 by only one model. Each model's 71 unique flags include 50 recorded rearrests. Logistic regression flags 259 Black defendants; the forest flags 251 (`outputs/tables/flag_overlap.csv`).
- **Both candidates qualify on performance:** their recall lower bounds (31.1%, 31.2%) clear 30.0%.
- **Calibration:** the logistic probabilities track observed rates reasonably well (`fig6_calibration.png`). We still call RF outputs "scores," not probabilities.

### 5.2 Who bears the errors at the same capacity (Experiment B, original analysis)

![Group error rates at 20%](../outputs/figures/fig2_group_error_rates_20.png)

| Logistic regression, 20% flagged | FP ÷ no recorded rearrest | **FPR** (95% Wilson) | FN ÷ recorded rearrest | **FNR** | Precision of flags |
|---|---|---|---|---|---|
| African-American (n = 926) | 58 / 444 | **13.1%** (10.2–16.5) | 281 / 482 | 58.3% | 77.6% |
| Caucasian (n = 658) | 26 / 396 | **6.6%** (4.5–9.4) | 205 / 262 | 78.2% | 68.7% |
| Hispanic (n = 153) | 6 / 98 | 6.1% (2.8–12.7) | 41 / 55 | 74.5% | 70.0% |

**What the table shows**
- **False positives:** Black defendants with no recorded rearrest were flagged about **twice as often** as white defendants with none. The gap is 6.5 points (bootstrap 95% CI 2.6–10.7), and its lower bound is above zero.
- **False negatives run the other way:** white defendants with a recorded rearrest were more often missed (78.2% vs 58.3%). The FNR gap's bootstrap 95% interval is −26.9 to −13.9 points.
- **Precision is higher for Black defendants** (77.6% vs 68.7%). With base rates of 52% vs 39%, equal FPR, equal FNR and equal precision cannot all hold at once. That is a known trade-off, not a coding error.
- **The random forest shows a similar gap:** 12.6% vs 6.8%. The COMPAS decile shows a wider gap: 15.3% vs 5.6%.

**Other groupings (descriptive, LR at 20%)**
- Men's FPR is 11.0%, women's is 2.3%.
- Defendants over 45 have an FPR of 2.5%, against 9.8–12.2% for younger age bands (`tables/group_metrics.csv`).

**Changing the cutoff moves the errors**
- From 10% to 30% flagged, LR's African-American FPR rises from 6.1% to 21.4% and its Caucasian FPR from 2.8% to 11.4%.
- The absolute gap therefore *widens* as capacity grows: 3.3 → 6.5 → 10.0 points.
- At 10% flagged the gap PASSES the τ = 0.10 rule. At 30% it is INCONCLUSIVE (`tables/decision_by_capacity.csv`).
- The cutoff is a policy choice that changes who carries the error burden. An absolute-gap rule is more lenient at low capacities, where every FPR is small.

### 5.3 Contract decision (original analysis)

| Check (20% flagged) | Logistic regression | Random forest |
|---|---|---|
| Recall lower bound ≥ 30.0% | 31.1% ✓ | 31.2% ✓ |
| abs(FPR gap), 95% bounds vs τ = 0.10 | 0.026–0.107 → **INCONCLUSIVE** | 0.019–0.099 → PASS, narrowly (upper bound 9.93 points) |
| RF − LR ≥ 2 points, CI > 0 | – | 0.0 points (−1.2 to +1.5) ✗ |
| **Outcome** | **HOLD both** | |

**Sensitivity** (`tables/decision_sensitivity.csv`):
- The decision is HOLD for τ = 0.05 and τ = 0.10 under every δ.
- It becomes "advance logistic regression" only if the tolerance is loosened to τ = 0.15.
- No δ in {0.01, 0.02, 0.05} lets the forest advance, because its margin is zero.

### 5.4 The decision on the corrected cohort (Amendment 1)

| At 20% flagged | Original (full cohort) | **Amendment 1 (to 2014-03-31)** | Amendment 1, temporal check |
|---|---|---|---|
| Held-out cases (rearrest / none) | 1,852 (843 / 1,009) | **1,590 (581 / 1,009)** | 1,640 (602 / 1,038) |
| LR recall (95% CI) | 33.0% (31.1–34.9) | **38.7% (36.4–41.8)** · 225/581 | 38.0% (35.4–40.9) |
| RF recall | 33.0% | 37.2% | 37.2% |
| RF − LR (paired 95% CI) | 0.0 (−1.2 to +1.5) | **−1.5 (−3.7 to 0.0)** | −0.8 (−2.4 to +1.0) |
| LR ROC-AUC | 0.720 | **0.742** | 0.737 |
| LR FPR African-American vs Caucasian | 13.1% vs 6.6% | **12.2% (51/418) vs 6.5% (26/400)** | 13.4% (60/447) vs 7.1% (30/420) |
| LR abs(FPR gap), 95% bounds vs τ = 0.10 | 0.026–0.107 INCONCLUSIVE | **0.017–0.094 PASS** | 0.025–0.106 INCONCLUSIVE |
| RF abs(FPR gap), 95% bounds | 0.019–0.099 PASS | 0.016–0.097 PASS | 0.007–0.088 PASS |
| **Contract decision** | HOLD both | **ADVANCE logistic regression** | HOLD both |

Source: `outputs/analysis_comparison.csv`, plus `decision_main.csv` in each analysis folder.

**What changes after the correction**
- **The task gets easier and the models get better:** recall rises from 33.0% to 38.7% and AUC from 0.720 to 0.742. Defective labels had added noise to the outcome.
- **The disparity barely moves:** the FPR gap is 5.7 points against 6.5 before. The defect did not create the gap. It only widened the uncertainty enough to push it over the tolerance line.
- **The forest still falls short:** it is 1.5 points *behind* logistic regression, with a paired interval of −3.7 to 0.0.
- **Hispanic defendants drop out of the rate analysis:** only 43 held-out recorded rearrests remain, below the 50 the support rule requires. They are reported as counts only. This is a real loss of coverage.

**How solid is the pass?**
- **Threshold:** the upper bound of 9.4 points clears the 10-point tolerance by 0.6 points.
- **Tolerance sensitivity** (`amendment1/tables/decision_sensitivity.csv`): HOLD at τ = 0.05; ADVANCE logistic regression at τ = 0.10 and 0.15, for every δ.
- **Temporal check:** INCONCLUSIVE, with an upper bound of 10.6 points.
- **30 alternative random splits** (`amendment1/tables/repeated_splits.csv`): the LR gap has a median of 8.7 points, ranges from 5.3 to 12.9, and is above 10 points in 8 of 30 splits.
- **Capacity:** at 30% flagged the gap is INCONCLUSIVE (0.051–0.161).
- **Our reading:** the rule is met on the primary corrected analysis, but by a margin smaller than the variation between splits. The direction of the gap is stable: it is positive in every split and every analysis. Its size relative to 10 points is not.

## 6. Robustness and sensitivity (Experiment C)

![Robustness](../outputs/figures/fig4_robustness_rf_vs_lr.png)

**1. Paired bootstrap** (left panel)
- Resamples the *same* 1,852 held-out cases 2,000 times and recomputes both models' top-20% and recall on each resample.
- The RF − LR difference interval, −1.2 to +1.5 points, captures **test-sample variability only**. It does not reflect training randomness or a different population.

**2. Thirty alternative splits** (right panel; selected hyperparameters held fixed, everything refit)
- RF − LR recall@20% had a median of +0.1 points and ranged from −1.5 to +0.9 points.
- RF was ahead in 16 of 30 splits and **never by the 2-point margin** (0 of 30).
- LR's Black–white FPR gap ranged from 3.4 to 11.0 points (median 6.9). The gap was positive in every split.
- The split-to-split spread confirms that our single held-out gap estimate is uncertain, in line with the inconclusive call.

**3. Feature sensitivity** (same split; `tables/feature_sensitivity.csv`)

| LR variant | Recall@20% | FPR gap |
|---|---|---|
| Main model | 33.0% | 6.5 points |
| Without sex | 33.2% | 5.6 points |
| Without sex and age | 31.3% | 6.7 points |

- Without sex and age, AUC falls from 0.720 to 0.689 and both groups' FPRs rise (15.3% and 8.6%).
- **Removing age and sex did not resolve the gap.** For logistic regression it went from 6.5 to 6.7 points.
- **This test does not identify what caused the gap.** It shows only that these two inputs are not needed for the gap to appear. Section 7 breaks the gap down by prior-arrest count; that breakdown is descriptive too.
- The same holds on the corrected cohort (Amendment 1). Without sex: recall 39.2%, gap 5.7 points. Without sex and age: recall 36.8%, gap 6.6 points, AUC 0.708.

**4. Temporal validation** (Amendment 1; `outputs/amendment1_temporal/`)
- Train on screenings before 2013-11-01 and test on the next five months, re-tuning on the earlier period only. Selected settings: LR C = 0.1; RF max_depth = 4, min_samples_leaf = 20.
- Performance carries forward in time: recall is 38.0% against 38.7% on the random split, and AUC is 0.737.
- The fairness result does not carry forward cleanly: the gap is 6.3 points with an upper bound of 10.6, which is **INCONCLUSIVE**.

**5. Calibration within groups** (exploratory, added after results; `fig8_calibration_by_group.png`, `tables/calibration_by_group_*.csv`)

- On the corrected cohort, logistic scores are on average **5.0 points below** the observed rate for African-American defendants (0.412 vs 0.462) and **3.0 points above** it for Caucasian defendants (0.311 vs 0.281).
- The under-prediction for African-American defendants is largest in the top score quintile: mean score 0.62 against an observed rate of 0.77.
- The average scores underpredicted observed rearrest for Black defendants and overpredicted it for white defendants, while Black defendants still had a higher false-positive rate at the audit cutoff. Calibration and false-positive rates measure different properties. This comparison does not establish what caused the disparity.

**6. False-negative gap with uncertainty** (exploratory)
- Logistic regression misses recorded rearrests of white defendants more often than those of Black defendants.
- The FNR gap (African-American minus Caucasian) is −13.9 to −26.9 points in the original analysis and −16.8 to −34.3 points on the corrected cohort.
- The error burden is **asymmetric in both directions**. Black defendants carry more wrongful flags, and white defendants with a recorded rearrest are more often missed.

**7. What two proposed changes would cost (Experiment F, exploratory; `tables/mitigation_tradeoff.csv`, `fig10_mitigation_tradeoff.png`)**

We tested two changes while keeping the same overall flagging share of 20%.

| Corrected cohort, LR at 20% | Recall | FPR African-American vs Caucasian | FNR gap |
|---|---|---|---|
| Selected model | 38.7% | 12.2% vs 6.5% | −25.0 points |
| Subtract 0.07 from African-American scores (uses race) | 37.2% | 10.0% vs 9.8% | −14.9 points |
| Drop prior arrests (race-blind) | 29.8% (AUC 0.655) | 17.5% vs 13.2% | −18.0 points |

- **The tested group offset reduces the observed FPR gap to about 0.3 points for 1.5 recall points.** The absolute FNR gap falls from 25.0 to 14.9 points. This exploratory result does not establish equalized odds or performance on new data. The offset uses race at scoring time and is excluded from the independent-evaluation plan.
- **Removing prior counts reduces the gap modestly.** It costs 9.0 recall points and leaves a 4.2-point gap. These experiments do not establish what causes the gap or what other models could achieve.

## 7. Error analysis (Experiment D) and known failure modes

**Illustrative held-out error (original analysis): audit ID T-0627.** This is one illustrative held-out false positive, selected using the rule in the evaluation contract: the logistic false positive whose rank is closest to the median rank of all 92 logistic false positives at 20% flagged. One case illustrates how an error can happen; it is not evidence about how often errors happen or to whom.

**The record**
- Man, age band 25–45, 9 prior arrests, no juvenile counts, current felony charge.
- Group, used for auditing only: Caucasian.

**What the model did**
- **LR score 0.676**, rank 219 of 1,852. The 20% cutoff is at rank 370 (score 0.581), so the case was **flagged**.
- **Historical record:** no recorded rearrest within two years. Relative to the label, this is a **false positive**.
- The random forest also flagged it (rank 144). The COMPAS decile (4) did not (rank 992).

**Why the score was high**
- **Prior count was the largest contributor to this case's logistic score:** +0.79 log-odds relative to the average training case, out of a total of +0.92, computed from the fitted coefficients.
- Felony charge, age and sex each add less than 0.07.
- These are model associations for this one case. They do not explain the group disparity.

![Error case](../outputs/figures/fig5_error_case_contributions.png)

**Separate finding: subgroup false-positive rates.** This group-level result comes from all held-out cases, not from the example.
- At 20% flagged, logistic regression flags 13.1% (58/444) of Black defendants and 6.6% (26/396) of white defendants who had no recorded rearrest (Section 5.2).
- The example case is a white defendant, so it does not illustrate the group gap. It shows one way a false positive arises.
- The same selection rule on the corrected cohort picks **T-0744**: an African-American man aged 25–45, with 6 priors and a felony charge. His LR score of 0.555 ranks 176 of 1,590, and the cutoff is rank 318. He has no recorded rearrest. Prior arrests (+0.38) and age (+0.37) were the largest contributors to his score, about equally. Race is not a model input, but that alone does not make the outcome race-neutral.

**Error rates by age and sex** (exploratory, LR at 20%, corrected cohort; `amendment1/tables/intersectional_metrics.csv`; rates only for cells with ≥ 50 cases in the outcome class)

| Slice | African-American FPR | Caucasian FPR |
|---|---|---|
| Men | 16.2% (49/303) | 8.1% (24/295) |
| Women | 1.7% (2/115) | 1.9% (2/105) |
| Age 25–45 | 15.9% (39/245) | 7.7% (16/208) |
| Age under 25 | 8.7% (8/92) | 14.8% (9/61) |
| Age over 45 | 4.9% (4/81) | 0.8% (1/131) |

- **The disparity is concentrated among men aged 25–45.** That is where prior-arrest counts are highest and where the model flags most people.
- For women there is no gap.
- Among under-25s the direction reverses, but those intervals are wide (4.5–16.2% vs 8.0–25.7%).
- A single race-level number hides this. Any further evaluation should report these slices.

**How the gap relates to the prior-arrest mix** (exploratory; `tables/priors_strata.csv`, `priors_strata_summary.csv`)

![Priors strata](../outputs/amendment1/figures/fig9_priors_strata.png)

| Corrected cohort, LR at 20% | 0 priors | 1–3 | 4–9 | 10+ |
|---|---|---|---|---|
| FPR, African-American | 0.0% (0/161) | 3.8% (6/160) | 33.8% (25/74) | 87.0% (20/23) |
| FPR, Caucasian | 1.1% (2/186) | 4.4% (7/158) | 17.4% (8/46) | 90.0% (9/10) |
| Share of the group's non-rearrested: African-American vs Caucasian | 38.5% vs 46.5% | 38.3% vs 39.5% | 17.7% vs 11.5% | 5.5% vs 2.5% |

- **Within the same prior-arrest band, flag rates are mostly similar.** What differs is how many non-rearrested people sit in the high-prior bands: 23.2% of Black defendants against 14.0% of white defendants have 4 or more priors.
- **Direct standardisation:** give Black defendants white defendants' prior-arrest mix, keeping their own within-band flag rates. The FPR gap then falls from 5.7 to 1.0 points. **About 82% of the gap disappears when we reweight the prior-arrest distribution** in this descriptive standardisation (72% in the original analysis, 84% in the temporal check).
- **The residual sits in the 4–9 band:** 33.8% vs 17.4%, with overlapping intervals (24.0–45.1 vs 9.1–30.7). It reverses in the temporal check (29.0% vs 33.3%), so we do not read it as a stable effect.
- **Interpretation:** within prior-arrest bands the model flags the two groups at mostly similar rates, so most of the measured gap is associated with differences in recorded prior arrests. Prior arrests are records of police contact, so historical enforcement patterns could enter here; this audit did not test that directly. We still saw a gap when we switched from logistic regression to the random forest.

**Known failure mode 2: the data pipeline itself**
- The label defect (Section 3) is a failure mode of the *audit*, not of the model: a selection rule upstream made 14% of labels depend on the screening date.
- It changed the contract decision.
- Any reuse of the two-year file needs the same check: is the outcome rate stable across screening dates?

**Simulated abstention (Experiment E, optional)**
- Setup: defer the cases ranked within ±5% of n around the 20% cutoff, 186 cases (10%), to a hypothetical review queue.
- **For LR, 12.0% of African-American cases would be deferred** (111/926), against 7.1% of Caucasian cases (47/658) and 11.8% of Hispanic cases (18/153). Who gets sent to review is therefore also unequal.
- On the 1,666 retained cases, recall is 29.8% of 719 retained positives and FPR is 6.7% of 947 retained negatives. These come from a selected subset and are not comparable with full-set metrics.
- On the corrected cohort the pattern is the same: 13.6% of African-American cases (106/777) against 6.8% of Caucasian cases (38/556) would be deferred.
- The experiment shows who would go to review. It **cannot** show what a reviewer would decide, because we have no reviewer outcome data.

## 8. What this audit can tell us

Recorded rearrest depends on enforcement and recordkeeping. The data come from one county, and the corrected cohort covers January 2013 through March 2014. Several groups are too small for reliable rates. Even the amended random split leaves only 43 recorded rearrests for Hispanic defendants, below our support rule.

We changed the cohort after seeing the original results because of the follow-up defect. That makes the time-based check especially important. The 20% capacity and decision thresholds are classroom assumptions. The audit is for studying historical model errors and can support an independent evaluation. Using it to score people or decide guilt, bail, sentencing, or supervision falls outside that scope.

## 9. What we would do next

We would send logistic regression for independent testing on newer cases with complete two-year follow-up. On the corrected random split, the upper bound of the FPR gap was 9.4 points against a tolerance of 10. In the temporal check it was 10.6, and the gap itself was above 10 points in 8 of 30 alternative splits. That is why the next check should start with the gap and look at who bears the errors within age and sex groups.

Hold logistic regression if the upper bound exceeds 10 points on new data or if the race-by-sex gap is confirmed above the tolerance. A 5-point tolerance would also give HOLD in all three analyses. For the random forest, we would need at least 2 points of recall improvement, a paired interval above zero, and a passing fairness check. The forest never cleared the improvement margin in 60 alternative splits.

The protocol in `config/next_evaluation_plan.json` specifies how to evaluate the frozen model, measure subgroup performance, and check calibration. All four team members confirmed Amendment 1 and the recommendation on December 10.

## 10. Working system and reproduction

Use Python 3.11 and the pinned dependencies in `requirements.txt`. Follow `README.md` to retrieve the data, verify its checksum, and run `python -m audit.run_audit` and `python -m audit.selftest`. The pipeline regenerates all three analyses. Use `python -m audit.verify --reference <saved output directory>` to compare with the submitted outputs.

Open `outputs/audit_view.html` for the offline audit. It shows all three analyses at 10%, 20%, and 30% flagged, with subgroup metrics, an example error, and each decision. The Blackboard text entry identifies the repository revision.

## 11. AI use and verification

We used ChatGPT in Codex to shape the project, write the implementation brief, and check the results and rubric. Claude built the pipeline and offline audit, drafted the report, and proposed the thresholds before the held-out run. A later review found incomplete follow-up, so the team adopted a revised cohort and kept the original thresholds. All four members confirmed the criteria, the cohort amendment, and the recommendation on December 10.

Codex checked the source checksum and reproduced 24 tables and figures byte for byte in the first independent run. On the merged analysis, Codex reran all three variants, matched all 72 tables within the documented tolerance, and checked all nine settings in the offline audit. All four self-tests passed. We revised the report to distinguish equal recall from agreement on who gets flagged, and to describe the subgroup and mitigation results without implying they establish cause. AI_USE.md records the prompts, checks, corrections, and decisions.

## 12. Individual contributions

We all worked on the November 11 proposal and team contract. The entries below describe work recorded in the project log and Pedro’s December 10 account. Codex did not independently verify individual confirmations.

| Member | Individual contribution |
|---|---|
| **Pedro Fernandez** | Framed the audit and wrote the implementation brief with Codex. Ran the Claude build and merge sessions, reviewed the results against the rubric, and adopted Amendment 1 after reviewing the original result. |
| **Giel Grouwels** | Ran the second and third Claude sessions. Those reviews identified the follow-up problem and added the corrected cohort, the temporal check, the analysis by prior count, and a cross-platform reproduction check. |
| **Kamyl Mamri** | Worked on the slides, speaker notes, and demo walk-through. |
| **Rogelio Garza** | Checked the ProPublica source, license status, and cohort filters, and worked on the data card. |

**Sources:**
- ProPublica, *How We Analyzed the COMPAS Recidivism Algorithm* (2016): <https://www.propublica.org/article/how-we-analyzed-the-compas-recidivism-algorithm>
- ProPublica, compas-analysis repository: <https://github.com/propublica/compas-analysis>
- M. Barenstein, *ProPublica's COMPAS Data Revisited* (2019): <https://arxiv.org/abs/1906.04711>
- Amazon, *Mercy* synopsis: <https://www.aboutamazon.com/news/entertainment/mercy-chris-pratt-amazon-mgm-studios>
