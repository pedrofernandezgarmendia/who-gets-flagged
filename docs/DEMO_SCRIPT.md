# Live demo script (target 2½ minutes; slide 8)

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
- The self-test prints two `OK` lines.

**Fallback if there is no internet in class:** `outputs/audit_view.html` is committed. Open it straight from the clone. It needs no Python, no server and no network.

Open the view and leave it ready at the top of the page:

```powershell
start outputs\audit_view.html
```

## What to click and what to say

| Step | Click / show | Say (adapt in your own words) | Expected on screen |
|---|---|---|---|
| 1 | Top banner | "This is a retrospective audit of historical records. It doesn't judge anyone. The label is a *recorded* arrest within two years." | Yellow use-boundary note |
| 2 | **20%** button (default) | "Both models flag the same 370 of 1,852 held-out cases, the top 20% by score." | "370 of 1852 held-out cases flagged; 843 had a recorded rearrest, 1009 did not." |
| 3 | Section 2 tiles | "Both models caught 278 of 843 recorded rearrests, 33%. Random selection would get 20%. The forest's estimated gain is zero, with an interval from −1.2 to +1.5 points." | LR 33.0%, RF 33.0%, Random 20.0%; difference 0.0 pp (CI −1.2 to 1.5) |
| 4 | Section 3 table | "Same recall, but not the same people. 299 cases are flagged by both; each model flags 71 the other doesn't. The logistic model flags 259 Black defendants, the forest 251." | All groups: Both 299, LR only 71, RF only 71. African-American: LR 259, RF 251 |
| 5 | Section 4 chart. Hover the African-American and Caucasian blue bars. | "A separate finding, from all held-out cases: among people with **no** recorded rearrest, the logistic model flags 13.1% of Black defendants and 6.6% of white defendants, 58 of 444 vs 26 of 396." | Tooltips show the counts |
| 6 | Click **10%**, then **30%** | "Move the cutoff and the counts move. The logistic gap is 3.3 points at 10% and 10 points at 30%." | 10%: LR AA 6.1% / C 2.8%; overlap 105 both. 30%: AA 21.4% / C 11.4%; overlap 478 both |
| 7 | Click **20%** again; Section 5 (error case) | Use the 45-second script below | Case T-0627 |
| 8 | Section 6 (decision) | "Under the criteria we recorded before held-out evaluation, the logistic model's disparity check is inconclusive: 6.5 points, interval 2.6 to 10.7. The forest passed narrowly, at 9.93 against 10, but fell short of the 2-point recall gain. So: hold both, and neither is used to decide about anyone." | HOLD both pill; LR INCONCLUSIVE; RF PASS |
| 9 | (Optional, if time) Section 7 | "If we sent the borderline 10% to human review, 12% of Black and 7% of white defendants would be deferred. We can't say what reviewers would decide." | Abstention table |

## Error-case script (≈ 45 seconds)

> "This is held-out case **T-0627**, one illustrative false positive. We selected it using the rule in our evaluation contract: the logistic false positive closest to the median rank of all 92.
>
> He's a man aged 25 to 45 with **nine prior arrests** and a felony charge. The logistic score is 0.68, which ranks him 219th of 1,852. The 20% cutoff is at rank 370, so he's **flagged**. The historical record shows **no rearrest within two years**, so relative to the label this is a **false positive**.
>
> Why was the score high? Prior count was the largest contributor: +0.79 log-odds out of +0.92. That's a model association, not a cause.
>
> One case shows how a false positive can arise. It can't explain the group difference we just saw; that comes from all held-out cases, and this audit doesn't identify its cause."

## Reset

- Press **F5** to reload the page. It returns to 20% at the top.
- If the file was regenerated, it shows the new timestamp in the footer.

## If something fails

- **View will not open:** double-click `outputs/audit_view.html` in File Explorer, or drag it into any browser.
- **Python is not available:** the committed view still works. Say: "The view reads the committed outputs of `python -m audit.run_audit`."
- **Projector or laptop fails:** play the recorded fallback video (see `docs/PRESENTATION_PLAN.md`, "Offline fallback recording").
