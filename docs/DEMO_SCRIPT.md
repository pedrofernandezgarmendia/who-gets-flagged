# Live demo script (target 2¼ minutes; slide 10)

## Before class (on the presentation machine, from the submitted commit)

```powershell
git clone <REPOSITORY_URL> who-gets-flagged
cd who-gets-flagged
git checkout <FINAL_TAG_OR_SHA>
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m audit.run_audit
python -m audit.selftest
```

**Expected output:**
- The last lines of the run include `DECISION: HOLD both` and `done in …s`.
- The self-test prints four `OK` lines (Parts A–D).

**Fallback if there is no internet in class:** `outputs/audit_view.html` is committed. Open it straight from the clone. It needs no Python, no server and no network.

Open the view and leave it ready at the top of the page:

```powershell
start outputs\audit_view.html
```

## What to click and what to say

| Step | Click / show | Say (adapt in your own words) | Expected on screen |
|---|---|---|---|
| 0 | Section 0: leave **Pre-registered** selected | "We show the analysis exactly as pre-registered first, then the corrected one." | Comparison table of the three analyses |
| 1 | Top banner | "This is a retrospective audit of historical records. It doesn't judge anyone. The label is a *recorded* arrest within two years." | Yellow use-boundary note |
| 2 | **20%** button (default) | "Both models flag the same 370 of 1,852 held-out cases, the top 20% by score." | "370 of 1852 held-out cases flagged; 843 had a recorded rearrest, 1009 did not." |
| 3 | Section 2 tiles | "The forest catches exactly as many recorded rearrests as the logistic model: 278 of 843, 33%. Random selection would get 20%." | LR 33.0%, RF 33.0%, Random 20.0%; difference 0.0 pp (CI −1.2 to 1.5) |
| 4 | Section 3 chart. Hover the African-American and Caucasian blue bars. | "Among people with **no** recorded rearrest, the logistic model flags 13.1% of Black defendants and 6.6% of white defendants: 58 of 444 vs 26 of 396." | Tooltips show the counts |
| 5 | Click **10%**, then **30%** | "Move the cutoff and the burden moves. The gap is 3.3 points at 10% and 10 points at 30%." | 10%: LR AA 6.1% / C 2.8%. 30%: AA 21.4% / C 11.4% |
| 6 | Click **20%** again; scroll to Section 4 | "Under the contract we wrote before seeing results, the forest adds nothing. The logistic model's gap could be above our 10-point tolerance. So: hold both." | HOLD both pill; LR INCONCLUSIVE |
| 7 | Section 5 (error case) | Use the 45-second script below | Case T-0627 |
| 6b | Section 0: click **Amendment 1**, then **Amendment 1, temporal check** | "After the run we found a label defect: everyone screened from April 2014 had no full follow-up and shows 99.7% rearrest. Removing them, with the rules unchanged, the logistic model passes, at 9.4 against 10. The time-based check says inconclusive. So: advance only to further evaluation, fairness tested first." | A1: ADVANCE logistic regression. Temporal: HOLD both |
| 8 | (Optional, if time) Section 6 | "If we sent the borderline 10% to human review, 12% of Black and 7% of white defendants would be deferred. We can't say what reviewers would decide." | Abstention table |

## Error-case script (≈ 45 seconds)

> "This is held-out case **T-0627**. We didn't hand-pick it: our contract said to take the typical logistic false positive, the one closest to the median rank of all 92 false positives.
>
> He's a man aged 25 to 45 with **nine prior arrests** and a felony charge. The logistic score is 0.68, which ranks him 219th of 1,852. The 20% cutoff is at rank 370, so he's **flagged**. The historical record shows **no rearrest within two years**, so relative to the label this is a **false positive**.
>
> Why was the score high? Almost all of it comes from the prior-arrest count: +0.79 log-odds out of +0.92. That's a model association, not a cause.
>
> Is this one error part of a pattern? The case itself is white. The group numbers show that this kind of error, being flagged with no recorded rearrest, happens about twice as often to Black defendants. The single case shows *how* the error happens. The group rates show *how often*, and to whom."

## Reset

- Press **F5** to reload the page. It returns to 20% at the top.
- If the file was regenerated, it shows the new timestamp in the footer.

## If something fails

- **View will not open:** double-click `outputs/audit_view.html` in File Explorer, or drag it into any browser.
- **Python is not available:** the committed view still works. Say: "The view reads the committed outputs of `python -m audit.run_audit`."
- **Projector or laptop fails:** play the recorded fallback video (see `docs/PRESENTATION_PLAN.md`, "Offline fallback recording").
