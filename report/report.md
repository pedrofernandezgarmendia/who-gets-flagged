# Who Gets Flagged? A Machine Learning Fairness Audit Inspired by *Mercy*

**Final System & Evidence Package** · AI & Machine Learning for Business · December 2026

**Team Mercy:** Kamyl Mamri · Giel Grouwels · Pedro Fernandez · Rogelio Garza

> **Bottom line.** Under the evaluation criteria recorded before held-out evaluation, the original analysis gives **hold both**. After we found and corrected a defect in the label (Amendment 1), the same criteria give **advance logistic regression to further independent evaluation only**, by a narrow margin, with fairness as the first test on new data. **Do not advance the random forest.** No model is fit for use on real people.
>
> - **We found and corrected a defect in the label.** Screenings from April 2014 onward cannot have a full two-year follow-up, because ProPublica's records end on 1 April 2016. Their recorded rearrest rate is 99.7%, against 36.6% before. These are 875 rows, 14.2% of the cohort. Amendment 1, made after the original results were seen, removes them. Every criterion stays unchanged.
> - **The original analysis says hold both.** Both models caught 278 of 843 recorded rearrests (33.0%) and flagged different people: 299 of their 370 flags are shared, and each flags 71 the other does not. The forest's estimated recall gain is 0.0 points (95% interval −1.2 to +1.5), short of the required 2. Logistic regression's disparity check is **inconclusive**: the Black–white false-positive gap is 6.5 points, with a 95% interval of 2.6–10.7 against the 10-point tolerance.
> - **On the corrected cohort, logistic regression passes, narrowly.** Recall at 20% flagged is 38.7% against 20.0% for random ranking. Black defendants with no recorded rearrest are still flagged about twice as often as white defendants: 12.2% vs 6.5%. The gap's upper bound is 9.4 points, just under the 10-point tolerance.
> - **The pass is fragile.** A time-based check (train on 2013, test on Nov 2013–Mar 2014) puts the gap's upper bound at 10.6 points, which is inconclusive. In 8 of 30 alternative random splits the gap itself is above 10 points. The disparity is concentrated among men aged 25–45.
> - This is a retrospective audit of historical records. It says nothing about any real person's guilt, bail or sentence.

*Title note:* the proposal's working title was "When Accurate AI Becomes Unfair." We changed it because the evidence does not support that framing as a finding. The models are only moderately accurate (ROC-AUC 0.72–0.74). The disparity is consistent in direction, but its size sits right at our tolerance rather than being an established failure.

## 1. Why *Mercy* led us here

*Mercy* (Amazon MGM Studios, 2026) follows a detective accused of murdering his wife. He has 90 minutes to prove his innocence to an AI judge ([studio synopsis](https://www.aboutamazon.com/news/entertainment/mercy-chris-pratt-amazon-mgm-studios)). The film made us ask a question that comes much earlier: **before an algorithm gets any influence over a high-stakes decision, how would an oversight team know whom it gets wrong?**

The film's AI judge decides guilt. Our project does something much narrower:
- Our models estimate a **recorded historical outcome**: a new arrest within two years of a 2013–2014 COMPAS screening.
- We **evaluate those predictions retrospectively** on held-out historical cases.
- We built no judge, produce no sentencing or bail recommendation, and nothing here supports decisions about actual people.

## 2. Stakeholder, decision and boundary

- **Stakeholder:** a public-sector algorithmic accountability team reviewing a candidate risk model *before* any consideration of real-world use.
- **Decision:** advance a candidate model to *further independent evaluation*, or hold it back because the evidence is inadequate.
- **Research question:** when two models flag the same share of historical cases, does the more complex one capture more recorded two-year rearrests? And how do false positives and false negatives vary across racial groups?
- **What an error costs in this setting:**
  - A **false positive** is a person flagged although no rearrest was recorded. In real use, flags can mean detention or stricter conditions.
  - A **false negative** is a person with a recorded rearrest who was not flagged.
  - Our audit measures how often each happens and to whom. It does not price them.
- **Intended use of this system:** understanding model behaviour on historical records.
- **Out of scope:** guilt, bail, sentencing, person-level scoring of anyone, and any claim that a model is "fair."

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
- In the two-year file, such people appear only if they were rearrested. Their recorded rearrest rate is **99.7%**: 872 of 875, with only 3 not rearrested. Before the cutoff it is **36.6%**, between 35% and 39% in every quarter (`amendment1/tables/label_rate_by_quarter.csv`).
- These rows are 14.2% of the cohort. They inflate prevalence from 36.6% to 45.5%. The model learns from positives that are selected by date, not by behaviour.
- This problem in ProPublica's two-year file is described in the literature (Barenstein, *ProPublica's COMPAS Data Revisited*, arXiv:1906.04711, 2019). We had cited the 1 April 2016 cutoff in our data card without drawing the consequence.
- **Amendment 1** keeps screenings up to 2014-03-31: 5,297 rows. The AI assistant proposed it; All four members adopted it on 2026-12-10 (Pedro directly; Kamyl, Giel and Rogelio as reported by Pedro). The cutoff follows from the documented end of follow-up, not from model results. **Nothing else changes:** metric, capacity, τ, δ, qualification rule, seeds, tuning grid and group-support rule are the same.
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
- These are **analyst-proposed classroom criteria**. The AI assistant proposed them. Pedro Fernandez confirmed them on 2026-12-10, after the held-out results were known, without changing any value. They are not legal standards.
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

Sections 5.1–5.3 report the **original analysis** exactly as the contract specified it. Section 5.4 repeats the decision on the corrected cohort (Amendment 1) and on the temporal check.

### 5.1 Model comparison (Experiment A, original analysis)

**What we tried**
- **Logistic regression:** C ∈ {0.01, 0.1, 1, 10}.
- **Random forest:** 500 trees, max_depth ∈ {4, 6, 8, none} × min_samples_leaf ∈ {5, 20, 50}.
- Both were tuned by 5-fold CV on recall@20% using training data only.
- CV recall barely moved across the grid: 0.331–0.332 for LR and 0.329–0.337 for RF (`outputs/tables/tuning_cv.csv`).
- Selected settings: **LR C = 0.01** and **RF max_depth = none, min_samples_leaf = 50**.

![Recall at fixed capacity](../outputs/figures/fig1_recall_by_capacity.png)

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

![Errors vs capacity](../outputs/figures/fig3_errors_vs_capacity.png)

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

![Calibration by group](../outputs/amendment1/figures/fig8_calibration_by_group.png)

- On the corrected cohort, logistic scores are on average **5.0 points below** the observed rate for African-American defendants (0.412 vs 0.462) and **3.0 points above** it for Caucasian defendants (0.311 vs 0.281).
- The under-prediction for African-American defendants is largest in the top score quintile: mean score 0.62 against an observed rate of 0.77.
- So the higher FPR for Black defendants is **not** explained by scores that overstate their recorded rearrest rate. It is consistent with the different base rates: 46% vs 28% recorded rearrest in the held-out set. With different base rates, equal calibration and equal FPR cannot both hold.
- This tension is the core of the COMPAS debate. Our audit measures it but cannot resolve it, because the "true" base rate is itself a record of policing.

**6. False-negative gap with uncertainty** (exploratory)
- Logistic regression misses recorded rearrests of white defendants more often than those of Black defendants.
- The FNR gap (African-American minus Caucasian) is −13.9 to −26.9 points in the original analysis and −16.8 to −34.3 points on the corrected cohort.
- The error burden is **asymmetric in both directions**. Black defendants carry more wrongful flags, and white defendants with a recorded rearrest are more often missed.

**7. Mitigation trade-off (Experiment F, exploratory; `tables/mitigation_tradeoff.csv`, `fig10_mitigation_tradeoff.png`)**

![Mitigation trade-off](../outputs/amendment1/figures/fig10_mitigation_tradeoff.png)

What would it cost to close the gap? Both levers keep the same 20% flagged.

| Corrected cohort, LR at 20% | Recall | FPR African-American vs Caucasian | FNR gap |
|---|---|---|---|
| Selected model | 38.7% | 12.2% vs 6.5% | −25.0 points |
| Subtract 0.07 from African-American scores (uses race) | 37.2% | 10.0% vs 9.8% | −14.9 points |
| Drop prior arrests (race-blind) | 29.8% (AUC 0.655) | 17.5% vs 13.2% | −18.0 points |

- **Post-processing by group closes the FPR gap for 1.5 recall points.** The same offset also halves the FNR gap. This is the equalised-odds-style correction found in the literature.
- But it **uses race at decision time**, which is disparate treatment and likely unlawful for this use. That is why the next-evaluation plan (Section 9) forbids it. We show it only to put a price on the gap.
- **The race-blind lever is worse on both counts.** Dropping the main predictor costs 9.0 recall points and still leaves a 4.2-point gap.
- **Technical conclusion:** in these data, neither lever reaches FPR parity cheaply without using race. Swapping logistic regression for a random forest did not change the gap either (Section 5). What produces the gap was not tested directly.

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

**Where the gap sits: intersectional slices** (exploratory, LR at 20%, corrected cohort; `amendment1/tables/intersectional_metrics.csv`; rates only for cells with ≥ 50 cases in the outcome class)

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
- **Direct standardisation:** give Black defendants white defendants' prior-arrest mix, keeping their own within-band flag rates. The FPR gap then falls from 5.7 to 1.0 points. **About 82% of the gap is explained by the prior-arrest mix** in this descriptive standardisation (72% in the original analysis, 84% in the temporal check).
- **The residual sits in the 4–9 band:** 33.8% vs 17.4%, with overlapping intervals (24.0–45.1 vs 9.1–30.7). It reverses in the temporal check (29.0% vs 33.3%), so we do not read it as a stable effect.
- **Interpretation (descriptive, not causal):** within prior-arrest bands the model flags the two groups at mostly similar rates, so most of the measured gap is associated with differences in recorded prior arrests. Prior arrests are records of police contact, so historical enforcement patterns could enter here; this audit did not test that directly. It is a **consequential failure mode** of any model built on these features, and swapping algorithms did not remove it.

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

## 8. Limitations, conditions for use and non-use

**Limitations**
- **The label is a recorded rearrest,** shaped by enforcement, so error rates are measured against a possibly biased label.
- **Narrow data:** one county, 2013–2014, a cohort selected by ProPublica's linkage and two-year filters, which we did not re-derive. After Amendment 1 it covers only 15 months of screenings (Jan 2013–Mar 2014).
- **A post-results amendment:** Amendment 1 was made after we saw the original result, and it changed the decision. It changes data validity, not criteria, and the cutoff follows from the documented follow-up end. We still report both analyses and treat the narrow pass as fragile.
- **Coverage loss:** after the correction, Hispanic defendants (43 held-out recorded rearrests) fall below the support rule. They are reported only as counts.
- **Thin features:** seven inputs.
- **Uncertainty:** a single held-out set of 1,852. Small groups (Other, Asian, Native American) could not be assessed, which is itself a gap.
- **Arbitrary thresholds:** the 20% capacity and the τ and δ values are illustrative.
- **Narrow fairness check:** FPR parity is one criterion and conflicts with others when base rates differ. Passing it would not establish fairness.

**Conditions under which this audit system may be used:** to understand and compare model behaviour on historical records, in teaching or in a pre-deployment review, with the use boundary displayed.

**Conditions for non-use:**
- any decision about a real person (guilt, bail, sentencing, supervision);
- any population, place or period other than Broward County 2013–2014;
- any use that presents the 20% cutoff or the τ and δ values as validated policy;
- any claim that a model passing this audit is fair.

## 9. Recommendation and the evidence that would change it

**Recommendation to the oversight team** (follows the evaluation criteria on the corrected cohort; confirmed by all four members on 2026-12-10, as recorded by Pedro Fernandez)
1. **Do not advance the random forest.** It never beats logistic regression by the required margin in any analysis, any capacity or any of 60 alternative splits. On the corrected cohort it is 1.5 points behind.
2. **Advance logistic regression to further independent evaluation only, with a binding condition.**
   - On the corrected cohort it qualifies and passes the fairness rule recorded before held-out evaluation, so the criteria say advance.
   - The pass is narrow: the upper bound is 9.4 against a tolerance of 10. The temporal check is inconclusive, and 8 of 30 splits have a gap above 10 points.
   - The condition: the next evaluation must test the African-American vs Caucasian FPR gap first, on independent and more recent data, with the same tolerance fixed in advance. It must also report the race × sex and race × age slices.
   - "Advance" never means use on real people.
3. **If the team does not accept Amendment 1,** the original analysis gives HOLD both. A team that weighs the temporal check as heavily as the random split would also hold. We present this as a judgement call, not a technical certainty.

**What would change the recommendation**
- **Hold logistic regression** if the gap's upper bound exceeds 10 points on new data, or if the race × sex slice gap is confirmed above tolerance.
- **Hold logistic regression** under a stricter tolerance: at τ = 0.05 the decision is HOLD in every analysis.
- **Advance the random forest** only if it beat LR by ≥ 2 recall points with a paired interval above zero. That happened in 0 of 60 alternative splits.

**The next evaluation is already planned and recorded** (`config/next_evaluation_plan.json`, written before any such data exists)
- **Frozen model:** the selected logistic model is exported as plain JSON (`outputs/amendment1/frozen_model_lr.json`): coefficients, scaling, encoding and the 20% cutoff score. The next test scores new data with exactly this model and no refitting. The self-test checks that the JSON reproduces the fitted pipeline to 1e-9.
- **Data:** complete two-year follow-up for every case, checked with the same label-rate-by-quarter test.
- **Sample size:** at least 1,000 non-rearrested people in each compared group. With FPRs near 12% and 7%, that gives a gap interval of about ±2.5 points, against about ±4 points in our held-out sets. That is narrow enough to separate a 6-point gap from the 10-point line.
- **Gate:** the same τ = 0.10 rule. INCONCLUSIVE or FAIL stops the evaluation.
- **Must report:** the race × sex and race × age slices, the priors-standardised gap and within-group calibration.
- **Not allowed:** race-conditional score offsets.

**Next evidence the stakeholder would need before any further evaluation**
1. Independent, more recent data from the jurisdiction in question, to test transportability, with full two-year follow-up for every case.
2. An outcome audit: how rearrest recording differs by group, plus alternative outcomes such as conviction.
3. Larger samples so that Hispanic, Asian, Native American and "Other" defendants can be assessed.
4. Agency-supplied capacity and the relative costs of false positives and false negatives.
5. A reviewer study with real reviewer decisions.
6. Legal and community review of whether any such tool is appropriate at all.

## 10. Working system, reproduction and demo

- **Check before submitting:** `python -m audit.preflight` lists every open placeholder, a stale PDF, failing self-tests, and a missing or unpushed `v1.0-final` tag. When everything passes, it prints the commit ID for Blackboard.
- **Cross-platform check:** `python -m audit.verify --reference <copy of outputs>` compares every regenerated table with the committed one to within 0.002 and requires identical decisions. The GitHub Actions workflow `.github/workflows/reproduce.yml` runs the full clean-start reproduction plus `selftest` and `verify` on Ubuntu, Windows and macOS on every push.
- **Reproduce everything:**
  - `python -m audit.run_audit` downloads and verifies the data, then runs all three analyses: the original one in `outputs/`, Amendment 1 in `outputs/amendment1/` and the temporal check in `outputs/amendment1_temporal/`. It writes `outputs/analysis_comparison.csv` and the demo view, in a few minutes on a laptop (about 6.5 minutes in our last Windows run).
  - Then run `python -m audit.selftest`.
  - Setup steps are in `README.md`. Each claim is mapped to its file in `docs/RESULTS_MAP.md`.
- **Demo:**
  - Open `outputs/audit_view.html` in any browser. It works offline with no server.
  - Switch between the three analyses at the top.
  - Toggle 10%, 20% or 30% flagged to see recall, precision, number flagged, how many cases in each group each model flags, and group error rates.
  - The view shows equal overall recall first, then the different subgroup flag counts, then the illustrative error case and the decision under the evaluation criteria, with the use boundary throughout. Every number is read from `results.json`.
  - The demo follows the order of the view: analysis switch, share flagged, overall recall, who each model flags, group error rates, the error case, the decision and the abstention rule.
- **Code reference:** see the Blackboard text entry. The verified commit is recorded there, not in this PDF.

## 11. AI use and verification (summary; full log in `AI_USE.md`)

### Generative AI use disclosure

We used ChatGPT in Codex to connect the premise of *Mercy* to an audit of criminal justice risk scores, sharpen the research question, draft the implementation brief, and review both versions of the package against the rubric. We used Claude to build the Python pipeline and offline demo, draft the report and slides, and propose the evaluation criteria. We compared the models using recall at 20% flagged because the oversight team needs to know how many recorded rearrests each model captures when both can flag the same number of cases. The random forest had a slightly higher ROC-AUC (0.726 vs. 0.720), but both models caught 278 of 843 recorded rearrests and flagged different people. The forest narrowly passed the false-positive-rate disparity check and fell short of the required recall improvement. Logistic regression’s disparity check was inconclusive, so the original evaluation criteria led us to hold both models. A second Claude review then found that screenings from April 2014 onward could not have a full two-year follow-up (99.7% recorded rearrest against 36.6% before), so we removed them in an amendment that kept every criterion unchanged. On the corrected data, logistic regression passed the disparity check narrowly, so we recommend advancing it to further independent evaluation only, with fairness tested first. We also tested whether the disparity persisted after removing age and sex. For logistic regression, the gap went from 6.5 to 6.7 percentage points, so removing those inputs did not resolve it. Codex reran Claude’s pipeline in a clean Python environment, checked the source data checksum, reproduced all 23 tables and figures exactly, and tested the demo controls at 10%, 20%, and 30%. That review also caught two places where the report went beyond the evidence: equal recall does not tell us whether the same people were flagged, and removing two features does not tell us what caused the disparity. The main limitation is that the data capture recorded rearrests in one county and period, so our next step would be to repeat the audit on newer, independent data and check how rearrests are recorded across groups. We decided which suggestions to keep after reviewing the pipeline outputs and calculations. We reviewed the final models, the robustness results, and the recommendation.

**How it was verified**
- Data checksum.
- Cohort count (6,172) and race counts checked against ProPublica's notebook.
- Self-tests of the metric code on a labelled synthetic fixture.
- Consistency checks on the real outputs: group counts sum to totals, and the error-case contributions reproduce the model's logit exactly.
- A second full run gave byte-identical tables.
- A fresh-clone run in a clean environment (see `docs/REPRODUCIBILITY_LOG.md`).

**Claude Session 2 (2026-12-10, run by Giel Grouwels): independent review and correction**
- A second AI session graded the package against the course rubric and re-ran it from a clean macOS environment, which reproduced it.
- It found the label defect and wrote Amendment 1, the temporal check, within-group calibration, the FNR-gap interval and the intersectional slices.
- The original tables were checked to be unchanged apart from the added rows.
- The self-test now checks all three analyses, including that no screening after the cutoff remains and that the temporal split does not overlap in time.

**Claude Session 3 (2026-12-10, run by Giel Grouwels): completing the evidence**
- Added the priors-stratified error analysis, the mitigation trade-off (Experiment F) and the frozen-model export with a self-test.
- Added the next-evaluation plan, the tolerance-based cross-platform verifier with a three-OS CI workflow, the pre-submission checker, and updated slides.
- `verify` against the committed Windows outputs passes at tolerance 0.002. At 1e-5 it flags exactly the known random-forest tuning cell, which shows the check is sensitive.
- **CI:** the three-OS reproduction workflow has since passed on Ubuntu, Windows and macOS for the submitted tag.

**Failures that were corrected**
- A rounding error in a hand-typed number (31.3% where the computed value rounds to 31.2%). An automated check of the report's numbers against `results.json` was added as a result.
- Overlapping chart labels.
- A cohort-profile bug.
- Line-ending-dependent contract hashing.
- **The label defect itself.** Session 1 cited the April 2016 follow-up end but did not test whether the label was complete for late screenings. Session 2 caught it.

**Final revision and merge (2026-12-10, Pedro Fernandez's account).** After Codex's review, Claude corrected claims that went beyond the evidence, added the flag-overlap table, replaced the disclosure with the team's text, and merged that revision with Sessions 2–3.

**Not verified by the AI:** team members' own fresh-clone runs, and the classroom machine. The other members' confirmations of the criteria and Amendment 1 were reported to Claude by Pedro Fernandez.

## 12. Contributions

We report shared work first, then each member's own part. All four members (Kamyl Mamri, Giel Grouwels, Pedro Fernandez and Rogelio Garza) worked on the project as a team:
- **Proposal and team contract** (11 November 2026): written together, with all four listed as authors. They set the research question, the use of AI, and the review rules.
- **Framing:** we connected the premise of *Mercy* to an audit of criminal-justice risk scores, sharpened the research question and drafted the implementation brief, using ChatGPT in Codex.
- **Build and review:** we directed Claude to build the pipeline, offline demo, report and slides, to propose the evaluation criteria, and to review and extend the package (see `AI_USE.md`).
- **Review:** we decided which AI suggestions to keep after reviewing the pipeline outputs and calculations. We reviewed the final models, the robustness results and the recommendation. We had Codex rerun the pipeline in a clean environment and review the package against the rubric.

**Individual contribution statements.** Pedro Fernandez did about half of the work; Giel Grouwels, Kamyl Mamri and Rogelio Garza shared the other half. Each row is based on the project record (the proposal, the team contract, the AI-use log and the Git history) and on Pedro's account of who did what, recorded on 10 December 2026. Each member should check their own row before submission.

| Member | Individual contribution |
|---|---|
| **Pedro Fernandez** | About half of the work. Co-author of the proposal and team contract. Ran Claude Session 1, which built the pipeline, the offline demo, the report and the first slides, and ran the final-revision and merge sessions from his account. Supplied the team name and the AI-use disclosure text. Confirmed the evaluation criteria, title and recommendation after the results were known, and adopted Amendment 1 for the merged package. Reviewed the package against the rubric and integrated the team's work into the final repository. |
| **Giel Grouwels** | Co-author of the proposal and team contract. Ran Claude Sessions 2 and 3 from his account: the independent review that found the label defect, Amendment 1, the temporal check, and the added analyses (priors-stratified errors, mitigation trade-off, frozen model, cross-platform verifier and CI workflow). Confirmed by Pedro Fernandez. |
| **Kamyl Mamri** | Co-author of the proposal and team contract (11 November 2026), which set the research question, the use of AI and the review rules. Worked on the slides and the presentation: the deck, the speaker notes and the demo walk-through. |
| **Rogelio Garza** | Co-author of the proposal and team contract (11 November 2026), which set the research question, the use of AI and the review rules. Worked on the data: checked the ProPublica source, its license status and the cohort filters, and the data card (`docs/DATA_CARD.md`). |

**Sources:**
- ProPublica, *How We Analyzed the COMPAS Recidivism Algorithm* (2016): <https://www.propublica.org/article/how-we-analyzed-the-compas-recidivism-algorithm>
- ProPublica, compas-analysis repository: <https://github.com/propublica/compas-analysis>
- M. Barenstein, *ProPublica's COMPAS Data Revisited* (2019): <https://arxiv.org/abs/1906.04711>
- Amazon, *Mercy* synopsis: <https://www.aboutamazon.com/news/entertainment/mercy-chris-pratt-amazon-mgm-studios>
