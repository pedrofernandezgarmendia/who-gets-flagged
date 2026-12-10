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

Not on our criteria. At 20% it captured 278 recorded rearrests, the same as LR. Its estimated gain is 0.0 points, short of the required 2-point improvement.
- The paired 95% interval for the difference is −1.2 to +1.5 points (`tables/bootstrap_intervals.csv`, `diff_recall`).
- It was behind at 10% and at 30%.
- Over 30 splits it was ahead 16 times and never by the 2-point margin.
- Tuning made almost no difference (`tables/tuning_cv.csv`).
- Equal recall does not mean the same people: 299 of the 370 flags are shared and each model flags 71 the other does not. LR flags 259 Black defendants, RF 251 (`tables/flag_overlap.csv`).
- The forest passed its disparity check only narrowly (upper bound 9.93 points against 10).

One possible reason is that seven mostly count features leave little non-linear structure to exploit; we did not test this. Under the criteria, a challenger needs at least +2 points of recall with an interval above zero, and the forest did not reach it.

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

Human decisions: Pedro Fernandez confirmed the contract values, the title and the HOLD recommendation on 2026-12-10, after the results were known, without changing them. We decided which AI suggestions to keep after reviewing the pipeline outputs and calculations, and we reviewed the final models, the robustness results and the recommendation. **[Each member: be ready to say what you personally reviewed.]**

**11. Explain one honest failure if challenged.**

Case T-0627: a man aged 25–45 with nine prior arrests and a felony charge.
- LR scored him 0.676, rank 219 of 1,852, so he was inside the top 370 and flagged.
- The record shows no rearrest within two years, so he is a false positive relative to the label.
- Prior arrests contribute +0.79 of the +0.92 log-odds above the average case.

He is one illustrative held-out false positive, selected using the rule in the evaluation contract: the LR false positive closest to the median rank of all 92. Prior count was the largest contributor to his score. One case shows how an error can arise; it does not explain the group disparity. The subgroup false-positive rates (13.1% vs 6.6%) are a separate finding from all held-out cases.

**12. Isn't excluding race enough to make the model fair?**

No. The feature-sensitivity check drops sex, then sex and age, and the gap persists at 5.6 and 6.7 points (`tables/feature_sensitivity.csv`). That shows these two inputs are not needed for the gap to appear. It does not identify what causes it; we did not test the remaining inputs or the label separately. Fairness has to be measured on outcomes; leaving a column out does not establish it.

**13. Why FPR parity and not calibration or predictive parity?**

FPR parity matches the harm we care about: being flagged when you would not have been rearrested. We also report FNR and precision by group. When base rates differ, these criteria cannot all be equal at once, a known impossibility result. So no single metric certifies fairness, and the contract says so.

**14. Why do you report COMPAS if it is not a candidate?**

It gives context on the same held-out cases with the same tie rule. It is a descriptive benchmark only:
- recall 32.3%;
- FPR gap 9.8 points (15.3% vs 5.6%), wider than LR's.

We do not claim anything about COMPAS beyond this cohort.

**15. What would change your recommendation?**

- **Advance LR** if new, independent data gave a gap whose 95% upper bound is ≤ 10 points with similar recall. At today's interval width, that means a point estimate of about 5.8 or below.
- **Advance LR** if the criteria recorded before held-out evaluation had used τ = 0.15.
- **Advance RF** if it had beaten LR by ≥ 2 points with an interval above zero.

Beyond the contract, real use would also need:
- recent local data;
- an audit of the label;
- agency-set capacity and error costs;
- a reviewer study;
- legal and community review.
