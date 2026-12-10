# Who Gets Flagged? A Machine Learning Fairness Audit Inspired by *Mercy*

**Final System & Evidence Package** · AI & Machine Learning for Business · December 2026

**Team Mercy:** Kamyl Mamri · Giel Grouwels · Pedro Fernandez · Rogelio Garza

> **Bottom line.** **Hold both candidate models** and do not advance either to further independent evaluation yet.
>
> - **Both models caught 278 recorded rearrests and flagged different people.** At 20% flagged, each caught 278 of 843 recorded two-year rearrests (33.0% recall). They agreed on 299 of their 370 flags; each flagged 71 cases the other did not. The forest's estimated recall gain is 0.0 points (paired 95% interval −1.2 to +1.5), short of the required 2-point improvement.
> - **Logistic regression clearly beats random ranking:** 33.0% recall against 20.0% expected from random selection.
> - **Its disparity check is inconclusive.** Logistic regression flags Black defendants who had no recorded rearrest about twice as often as white defendants: 13.1% vs 6.6%. The estimated gap is 6.5 points (95% interval 2.6–10.7), which crosses the 10-point tolerance set before held-out evaluation.
> - **The forest narrowly passed its disparity check** (upper bound 9.93 points against the 10-point tolerance) but fell short of the required recall improvement. Under the evaluation criteria, the decision is to **hold both**.
> - This is a retrospective audit of historical records. It says nothing about any real person's guilt, bail or sentence.

*Title note:* the proposal's working title was "When Accurate AI Becomes Unfair." We changed it because the evidence does not support that framing as a finding. The models are only moderately accurate (ROC-AUC 0.72), and the disparity result is inconclusive under our contract rather than an established failure.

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

**Features**
- **Allowlist** (all known at screening): age, sex, prior count, three juvenile counts, charge degree.
- **Race** is used only to group results.
- **COMPAS scores** are never model inputs. The decile score is shown only as a descriptive benchmark on the same held-out cases.
- **Excluded:** identifiers and every post-screening or outcome field.
- Omitting race does not make a model fair: prior arrests, age and the label itself can carry related information.

**Split and tuning**
- Stratified 70/30 split (seed 20261210): 4,320 training rows and 1,852 held-out rows.
- Preprocessing is fitted on training data only.
- Hyperparameters were chosen by 5-fold CV on training data only.

## 4. Evaluation contract (recorded before held-out evaluation)

**Status**
- Recorded 2026-12-10 in `config/evaluation_contract.json` and committed in Git *before any model code existed*. The pipeline stamps the contract's hash into every results file.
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

**Why these choices**
- **Recall at a fixed share** fits a capacity-limited review: if only 370 of 1,852 files can get attention, how many of the people with a recorded rearrest are among them?
- **The FPR gap** asks whether people who were *not* rearrested bear the burden of being flagged at different rates.
- **The 10-point tolerance is deliberately loose.** ProPublica reported a gap of about 21 points for COMPAS's medium/high label. A loose tolerance makes a FAIL or INCONCLUSIVE result harder to dismiss.

## 5. Baselines, experiments and results

### 5.1 Model comparison (Experiment A)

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

### 5.2 Who bears the errors at the same capacity (Experiment B)

![Group error rates at 20%](../outputs/figures/fig2_group_error_rates_20.png)

| Logistic regression, 20% flagged | FP ÷ no recorded rearrest | **FPR** (95% Wilson) | FN ÷ recorded rearrest | **FNR** | Precision of flags |
|---|---|---|---|---|---|
| African-American (n = 926) | 58 / 444 | **13.1%** (10.2–16.5) | 281 / 482 | 58.3% | 77.6% |
| Caucasian (n = 658) | 26 / 396 | **6.6%** (4.5–9.4) | 205 / 262 | 78.2% | 68.7% |
| Hispanic (n = 153) | 6 / 98 | 6.1% (2.8–12.7) | 41 / 55 | 74.5% | 70.0% |

**What the table shows**
- **False positives:** Black defendants with no recorded rearrest were flagged about **twice as often** as white defendants with none. The gap is 6.5 points (bootstrap 95% CI 2.6–10.7), and its lower bound is above zero.
- **False negatives run the other way:** white defendants with a recorded rearrest were more often missed (78.2% vs 58.3%).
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

### 5.3 Contract decision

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
- **This test does not identify what caused the gap.** It shows only that these two inputs are not needed for the gap to appear. The remaining inputs, the recorded label and differences between the groups could each contribute; we did not test them separately.

## 7. Error analysis (Experiment D) and known failure modes

**Illustrative held-out error: audit ID T-0627.** This is one illustrative held-out false positive, selected using the rule in the evaluation contract: the logistic false positive whose rank is closest to the median rank of all 92 logistic false positives at 20% flagged. It was near the median rank among logistic regression's false positives. One case illustrates how an error can happen; it is not evidence about how often errors happen or to whom.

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
- What causes the gap is untested. Prior arrests are records of police contact, so differences in recorded priors are one hypothesis for a future audit. This audit did not test it.

**Simulated abstention (Experiment E, optional)**
- Setup: defer the cases ranked within ±5% of n around the 20% cutoff, 186 cases (10%), to a hypothetical review queue.
- **For LR, 12.0% of African-American cases would be deferred** (111/926), against 7.1% of Caucasian cases (47/658) and 11.8% of Hispanic cases (18/153). Who gets sent to review is therefore also unequal.
- On the 1,666 retained cases, recall is 29.8% of 719 retained positives and FPR is 6.7% of 947 retained negatives. These come from a selected subset and are not comparable with full-set metrics.
- The experiment shows who would go to review. It **cannot** show what a reviewer would decide, because we have no reviewer outcome data.

## 8. Limitations, conditions for use and non-use

**Limitations**
- **The label is a recorded rearrest,** shaped by enforcement, so error rates are measured against a possibly biased label.
- **Narrow data:** one county, 2013–2014, a cohort selected by ProPublica's linkage and two-year filters, which we did not re-derive.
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

**Recommendation to the oversight team**
1. **Do not advance the random forest.** At 20% flagged it caught the same 278 of 843 recorded rearrests as logistic regression (estimated gain 0.0 points, 95% interval −1.2 to +1.5), short of the required 2-point improvement. It was 1.1 and 1.3 points behind at 10% and 30%. It passed the disparity check only narrowly (upper bound 9.93 points).
2. **Hold logistic regression.** It is the simpler candidate, but its disparity check, set before held-out evaluation, is inconclusive. Black defendants without a recorded rearrest are flagged at about twice the rate of white defendants, and we cannot rule out a gap above the tolerance.

**What would have changed the recommendation**
- **Advance logistic regression** if the upper bound of LR's FPR-gap interval at 20% had been ≤ 10 points with recall unchanged. With roughly the same interval width, that means a point estimate of about 5.8 points or less, against the observed 6.5.
- **Advance logistic regression** if the team had set τ = 0.15 in advance.
- **Advance the random forest** if it had beaten LR by ≥ 2 recall points with a paired interval above zero. It already passed the fairness rule, narrowly.

**Next evidence the stakeholder would need before any further evaluation**
1. Independent, more recent data from the jurisdiction in question, to test transportability.
2. An outcome audit: how rearrest recording differs by group, plus alternative outcomes such as conviction.
3. Calibration and error rates within groups, with enough sample size to assess currently excluded groups.
4. Agency-supplied capacity and the relative costs of false positives and false negatives.
5. A reviewer study with real reviewer decisions.
6. Legal and community review of whether any such tool is appropriate at all.

## 10. Working system, reproduction and demo

- **Reproduce everything:**
  - `python -m audit.run_audit` downloads and verifies the data, then rebuilds every table, figure, `results.json` and the demo view, in about 100 s on a laptop.
  - Then run `python -m audit.selftest`.
  - Setup steps are in `README.md`. Each claim is mapped to its file in `docs/RESULTS_MAP.md`.
- **Demo:**
  - Open `outputs/audit_view.html` in any browser. It works offline with no server.
  - Toggle 10%, 20% or 30% flagged to see recall, precision, number flagged, how many cases each group has flagged by each model, and group error rates.
  - The view shows equal overall recall first, then the different subgroup flag counts, then the illustrative error case and the decision under the evaluation criteria, with the use boundary throughout. Every number is read from `results.json`.
  - The script is in `docs/DEMO_SCRIPT.md`.
- **Code reference:** see the Blackboard text entry. The verified commit is recorded there, not in this PDF.

### Generative AI use disclosure

We used ChatGPT in Codex to connect the premise of *Mercy* to an audit of criminal justice risk scores, sharpen the research question, draft the implementation brief, and review both versions of the package against the rubric. We used Claude to build the Python pipeline and offline demo, draft the report and slides, and propose the evaluation criteria. We compared the models using recall at 20% flagged because the oversight team needs to know how many recorded rearrests each model captures when both can flag the same number of cases. The random forest had a slightly higher ROC-AUC (0.726 vs. 0.720), but both models caught 278 of 843 recorded rearrests and flagged different people. The forest narrowly passed the false-positive-rate disparity check and fell short of the required recall improvement. Logistic regression’s disparity check was inconclusive, so the evaluation criteria led us to hold both models. We also tested whether the disparity persisted after removing age and sex. For logistic regression, the gap went from 6.5 to 6.7 percentage points, so removing those inputs did not resolve it. Codex reran Claude’s pipeline in a clean Python environment, checked the source data checksum, reproduced all 23 tables and figures exactly, and tested the demo controls at 10%, 20%, and 30%. That review also caught two places where the report went beyond the evidence: equal recall does not tell us whether the same people were flagged, and removing two features does not tell us what caused the disparity. The main limitation is that the data capture recorded rearrests in one county and period, so our next step would be to repeat the audit on newer, independent data and check how rearrests are recorded across groups. We decided which suggestions to keep after reviewing the pipeline outputs and calculations. We reviewed the final models, the robustness results, and the recommendation.

The detailed log of prompts, checks and corrections is in `AI_USE.md`.

## 11. Contributions

We report contributions at team level. All four members (Kamyl Mamri, Giel Grouwels, Pedro Fernandez and Rogelio Garza) worked on the project as a team:
- **Proposal and team contract** (11 November 2026): written together, with all four listed as authors. They set the research question, the use of AI, and the review rules.
- **Framing:** we connected the premise of *Mercy* to an audit of criminal-justice risk scores, sharpened the research question and drafted the implementation brief, using ChatGPT in Codex.
- **Build:** we directed Claude to build the pipeline, offline demo, report and slides, and to propose the evaluation criteria (see `AI_USE.md`).
- **Review:** we decided which AI suggestions to keep after reviewing the pipeline outputs and calculations. We reviewed the final models, the robustness results and the recommendation. We had Codex rerun the pipeline in a clean environment and review the package against the rubric; that review led to the corrections recorded in `AI_USE.md`, Session 2.

**Documented individual actions:** Pedro Fernandez ran the Claude build sessions on 2026-12-10 from his account, supplied the team name and the disclosure text, directed the final revision, and confirmed the evaluation criteria, title and recommendation.

**Sources:**
- ProPublica, *How We Analyzed the COMPAS Recidivism Algorithm* (2016): <https://www.propublica.org/article/how-we-analyzed-the-compas-recidivism-algorithm>
- ProPublica, compas-analysis repository: <https://github.com/propublica/compas-analysis>
- Amazon, *Mercy* synopsis: <https://www.aboutamazon.com/news/entertainment/mercy-chris-pratt-amazon-mgm-studios>
