# Oral-defense practice bank

**How to practise:** every member should be able to answer every question. In rehearsal, put each question to someone who did *not* present that section. The answers cite the file or table that proves them.

---

**1. Why is a recorded rearrest a limited proxy?**

It records police and court activity, not behaviour itself. It depends on where police patrol, whom they stop and how charges are booked.
- It is not guilt: an arrest is not a conviction.
- It misses offences that never led to an arrest.
- It is not a person's intrinsic risk.

Group differences in the label (52.3% African-American vs 39.1% Caucasian, `tables/cohort_by_race.csv`) can partly reflect enforcement. So every metric we report means "agreement with a historical record." See `docs/DATA_CARD.md`, section "Target".

**2. How did you prevent leakage? What was known at prediction time?**

We used an explicit allowlist of seven inputs recorded at or before screening: age, sex, priors_count, three juvenile counts and charge degree (`audit/core.py`, `NUMERIC`/`CATEGORICAL`). We excluded:
- every `r_*`/`vr_*` follow-up field, `is_recid`, `event`/`start`/`end`;
- jail-out dates, which can postdate screening;
- identifiers;
- COMPAS scores, which are what we audit.

Race is never an input. Scaling and encoding sit inside an sklearn `Pipeline`, so they are fitted on training folds only.

**3. How did you split, and could the same person be in train and test?**

We used a stratified 70/30 split on the outcome with seed 20261210 (`config/evaluation_contract.json`). Before splitting we checked for repeats:
- `id` is unique;
- no name + date-of-birth pair repeats.

So one person cannot appear on both sides, as far as those identifiers are reliable. Hyperparameters came from 5-fold CV on the training set only. The held-out set was used once, for the final evaluation.

**4. Why recall at a fixed 20% capacity rather than accuracy or AUC?**

The simulated decision is capacity-limited: suppose only so many files can get attention. Then the question is how many of the people with a recorded rearrest fall in the top k. Comparing both models at the same k makes the comparison fair. Accuracy depends on an arbitrary threshold and on the 45% base rate.

AUC averages over all thresholds, and differences there need not change who is flagged at the threshold that matters. RF's AUC is 0.006 higher, yet its recall at 20% is identical.

20% is illustrative. We also show 10% and 30%.

**5. What is the difference between the false-positive rate and the share of flags that were false?**

- **FPR** = flagged ÷ people with **no** recorded rearrest. For LR at 20% that is 92/1,009 = 9.1%. It asks: "if you weren't rearrested, how likely were you to be flagged?"
- **Share of flags that were false** = 1 − precision = 92/370 = 24.9%. It asks: "of the flags, how many were wrong?"

By group, Black defendants have the **higher** FPR (13.1% vs 6.6%) but the **lower** share of false flags (22.4% vs 31.3%), because their base rate is higher. Both numbers are correct. They answer different questions. Source: `tables/group_metrics.csv`.

**6. Why does changing the cutoff shift subgroup errors?**

The groups have different score distributions. Moving the cutoff lowers it into a region where more of one group's cases sit. For LR, the FPR gap grows from 3.3 points at 10% to 6.5 at 20% and 10.0 at 30% (`fig3_errors_vs_capacity.png`, `tables/capacity_curve_by_group.csv`). The decision passes the fairness rule at 10% but is inconclusive at 20% and 30% (`tables/decision_by_capacity.csv`).

So the cutoff is a policy choice about who bears errors, not a neutral technical setting.

**7. How do sample size and uncertainty affect the recommendation?**

The LR gap is 6.5 points, but its 95% interval is 2.6–10.7. We cannot exclude a gap above our 10-point tolerance, so the contract says INCONCLUSIVE, and that means hold.
- Across 30 re-drawn splits the gap ranged from 3.4 to 11.0. So its *size* is uncertain, but its *direction* was consistent.
- Groups with fewer than 50 held-out cases in either outcome class get counts only: Other (n = 101), Asian (11) and Native American (3). We cannot say anything reliable about errors for them.
- The bootstrap captures test-sample noise only. The repeated splits add training and split variation. Neither tells us about other places or years.

**8. Was the random forest worth its complexity?**

No. At 20% it captured 278 recorded rearrests, the same as LR.
- The paired 95% interval for the difference is −1.2 to +1.5 points (`tables/bootstrap_intervals.csv`, `diff_recall`).
- It was behind at 10% and at 30%.
- Over 30 splits it was ahead 16 times and never by the 2-point margin.
- Tuning made almost no difference (`tables/tuning_cv.csv`).

With seven mostly count features there is little non-linear structure to exploit. A less interpretable model with no gain fails the challenger rule.

**9. How do you reproduce the outputs and launch the demo?**

```
python -m pip install -r requirements.txt
python -m audit.run_audit
python -m audit.selftest
```

Then open `outputs/audit_view.html`.
- The first command downloads the pinned file and checks its SHA-256.
- Tables are byte-identical across reruns (`docs/REPRODUCIBILITY_LOG.md`).
- The view reads `results.json`, so it has no hard-coded numbers.
- The submitted commit is in the Blackboard entry.

**10. What did AI generate, what was verified, and what did humans decide?**

See `AI_USE.md`. An AI coding assistant wrote the pipeline, docs and drafts, and proposed the contract values. We verified the work in several ways:
- checksum;
- cohort and race counts checked against ProPublica's notebook;
- synthetic-fixture unit tests;
- output-consistency checks;
- an automated check that the report's numbers match `results.json`;
- reruns, and a fresh-clone run.

Failures it made and fixed:
- a rounding error, 31.3 that should have been 31.2, caught by comparing against the demo;
- an arithmetic slip about the 5.8-point threshold;
- chart layout issues.

**[Team: state here which decisions you confirmed — contract values, title, recommendation — and who reviewed what. Do not claim review that did not happen.]**

**11. Explain one honest failure if challenged.**

Case T-0627: a man aged 25–45 with nine prior arrests and a felony charge.
- LR scored him 0.676, rank 219 of 1,852, so he was inside the top 370 and flagged.
- The record shows no rearrest within two years, so he is a false positive relative to the label.
- Prior arrests contribute +0.79 of the +0.92 log-odds above the average case.

He was picked by a rule fixed in advance: the false positive at the median rank. That makes him typical, not cherry-picked. The model treats prior-arrest counts as strong evidence, and prior arrests are themselves records of police contact. This kind of error falls about twice as often on Black defendants.

**12. Isn't excluding race enough to make the model fair?**

No. The feature-sensitivity check drops sex, then sex and age, and the gap persists at 5.6 and 6.7 points (`tables/feature_sensitivity.csv`). Criminal-history counts carry the group difference. Fairness has to be measured on outcomes; leaving a column out does not establish it.

**13. Why FPR parity and not calibration or predictive parity?**

FPR parity matches the harm we care about: being flagged when you would not have been rearrested. We also report FNR and precision by group. When base rates differ, these criteria cannot all be equal at once, a known impossibility result. So no single metric certifies fairness, and the contract says so.

**14. Why do you report COMPAS if it is not a candidate?**

It gives context on the same held-out cases with the same tie rule. It is a descriptive benchmark only:
- recall 32.3%;
- FPR gap 9.8 points (15.3% vs 5.6%), wider than LR's.

We do not claim anything about COMPAS beyond this cohort.

**15. What would change your recommendation?**

- **Hold LR** if the gap's 95% upper bound exceeded 10 points on new, independent data, or under a stricter tolerance: at τ = 0.05 every analysis says HOLD.
- **Hold LR** if the team rejects Amendment 1: the pre-registered rule then gives HOLD both.
- **Advance RF** only if it beat LR by ≥ 2 points with an interval above zero. That happened in 0 of 60 alternative splits.

**16. You changed the cohort after seeing the results. Isn't that p-hacking?**

That's a fair challenge. Here is why we think it is a correction and not a search for a better answer:
- **The cutoff is not chosen by us.** Records end on 2016-04-01, so anyone screened from 2014-04-01 on cannot have two years of follow-up. In the two-year file they appear only if rearrested: 99.7% recorded rearrest against 36.6% before (`amendment1/figures/fig0_label_defect.png`). The problem is documented in the literature (Barenstein 2019).
- **No criterion moved.** τ, δ, the metric, the seeds and the grid are identical. The original contract file is untouched, and its hash is in every results file.
- **We report both.** The pre-registered analysis (HOLD both) stays first in the report.
- **We say the pass is fragile.** The temporal check is inconclusive, and 8 of 30 splits have a gap above 10 points. If we were fishing for "advance", we would not show that.

**17. Why is the corrected model better calibrated for one group than the other, and why doesn't that settle fairness?**

On the corrected cohort, logistic scores are 5.0 points *below* the observed rate for Black defendants and 3.0 points *above* it for white defendants (`amendment1/tables/calibration_by_group_summary.csv`).
- So the higher FPR for Black defendants does not come from overstated scores. It follows from the different recorded base rates: 46% vs 28% in the held-out set.
- With different base rates, equal calibration and equal FPR cannot both hold. Which one matters more is a policy choice, and the base rate is itself shaped by policing.

**18. Where is the gap concentrated?**

Among men aged 25–45 (`amendment1/tables/intersectional_metrics.csv`):
- men: 16.2% vs 8.1%;
- age 25–45: 15.9% vs 7.7%;
- women: no gap (1.7% vs 1.9%);
- under 25: the direction reverses (8.7% vs 14.8%), with wide intervals.

A single race-level number hides this.

Beyond the contract, real use would also need:
- recent local data;
- an audit of the label;
- agency-set capacity and error costs;
- a reviewer study;
- legal and community review.

**19. If the model is race-blind, where does the gap come from?**

Mostly from the prior-arrest record.
- Within the same prior-arrest band, Black and white defendants without a rearrest are flagged at similar rates (for example 3.8% vs 4.4% with 1–3 priors).
- But 23.2% of Black non-rearrested defendants have 4 or more priors, against 14.0% of white ones.
- If we give Black defendants the white prior-arrest mix, the gap falls from 5.7 to 1.0 points: about 82% is explained by the mix.
- Prior arrests are a record of police contact. So the model treats similar records alike, and the disparity enters through the records. Changing the algorithm does not fix that, as the forest shows.
- Caveat: the residual in the 4–9 band (33.8% vs 17.4%) has wide, overlapping intervals and reverses in the temporal check.

**20. Why not just fix the gap?**

We priced two fixes (Experiment F, exploratory):
- **Lower Black defendants' scores by 0.07:** FPR parity (10.0% vs 9.8%) for 1.5 recall points, and the FNR gap halves. But this uses race at decision time, which is disparate treatment and likely unlawful here. So our next-evaluation plan forbids it.
- **Drop prior arrests (race-blind):** recall falls 9 points to 29.8%, and a 4.2-point gap remains.
- Conclusion: there is no cheap race-blind fix in these data. That is an argument for questioning the label and the features, not for a cleverer model.

**21. How would anyone check your result on another machine, or test the model on new data?**

- `python -m audit.verify` compares every regenerated table with the committed one to within 0.002 and requires identical decisions. The CI workflow runs the full clean-start reproduction on Ubuntu, Windows and macOS.
- The selected model is frozen as plain JSON (`frozen_model_lr.json`), so a new evaluation scores exactly this model with no refitting.
- The rules for that evaluation are already written down in `config/next_evaluation_plan.json`, before any such data exists: we repeat the pre-registration lesson.
