# Data card: ProPublica COMPAS two-year general recidivism cohort

All counts below are produced by `python -m audit.run_audit`. The generating table is named in brackets.

## Source and provenance

| Item | Value |
|---|---|
| Upstream repository | <https://github.com/propublica/compas-analysis> ("Data and analysis for 'Machine Bias'") |
| Revision used | `bafff5da3f2e45eca6c2d5055faad269defd135a` (HEAD of `master`, committed 2017-06-13; checked via the GitHub API on 2026-12-10) |
| File | `compas-scores-two-years.csv` (2,546,489 bytes; 7,214 rows; 53 columns) |
| SHA-256 | `c451db85908b2f7fef1d83203bedf6b71ecda0d5af468d82ae62178f91d0cc7d` |
| Retrieval | `python -m audit.get_data` downloads `https://raw.githubusercontent.com/propublica/compas-analysis/<revision>/compas-scores-two-years.csv` and refuses to run if the checksum differs |
| Methodology | Larson, Mattu, Kirchner & Angwin, "How We Analyzed the COMPAS Recidivism Algorithm," ProPublica, 23 May 2016, <https://www.propublica.org/article/how-we-analyzed-the-compas-recidivism-algorithm> |
| Original collection | ProPublica obtained the scores through a public-records request to the Broward County Sheriff's Office. They linked them to Broward County criminal records collected through 1 April 2016, as described in the methodology article. |
| Geography and period | Broward County, Florida. COMPAS screening dates in the cohort run from 2013-01-01 to 2014-12-31 (`results.json → data`). |

## Access, permission and redistribution

- The repository is publicly accessible. **The GitHub API reports no license for it (`license: null`)**, and we found no reuse or redistribution terms in the repository itself. The methodology article does not state reuse terms either.
- Public access does not by itself establish permission to redistribute. The raw file also contains **names and dates of birth**.
- **What we do:**
  - The raw row-level file is git-ignored (`data/`) and is **not** part of the submission repository, PDF, slides or demo.
  - We redistribute only aggregate tables, figures, and one illustrative held-out case described by coarse attributes: age band, sex, prior count, charge degree, race group and scores. The case is shown under a random audit ID, never the source `id`.
  - Anyone can re-download the identical file with the command above.
- **Open item for the team:** if you want to redistribute row-level data, check ProPublica's current terms (e.g., its Data Store) first. We did not verify those terms.
- **Residual risk:** because the source file is public, a determined reader could try to match the illustrative case's attributes back to a row of the public file. We kept the attributes coarse (age band, not age or date) and never show names, dates or case numbers.

## Cohort (one row = one pretrial COMPAS "Risk of Recidivism" screening of one defendant)

We apply ProPublica's four filters exactly as in their `Compas Analysis.ipynb` notebook. We checked them against the notebook at the pinned revision, because the methodology article does not list them. [`tables/cohort_filters.csv`]

| Step | Rows |
|---|---|
| Raw file | 7,214 |
| −30 ≤ `days_b_screening_arrest` ≤ 30 (307 rows with a missing value are also excluded, matching R's `filter`) | 6,172 |
| `is_recid != -1` | 6,172 |
| `c_charge_degree != 'O'` | 6,172 |
| `score_text != 'N/A'` | 6,172 |

The final count of 6,172 matches the count in ProPublica's notebook and article. So do the race counts: 3,175 African-American, 2,103 Caucasian, 509 Hispanic, 343 Other, 31 Asian and 11 Native American [`tables/cohort_by_race.csv`].

**Upstream selection we inherit.** ProPublica's notebook says the two-year file keeps only people who either recidivated within two years or spent at least two years outside a correctional facility. That selection happened before our analysis, and we did not re-derive it.

**Label defect caused by that selection (found after the original run; see Amendment 1).**
- Records were linked only through 2016-04-01. A person screened on or after 2014-04-01 cannot have spent two full years outside custody before that date.
- So people screened from April 2014 onward stay in the file **only if they were rearrested**.
- Result: 875 cohort rows (14.2%) with a recorded rearrest rate of 99.7%. Only 3 of them have no recorded rearrest. Before the cutoff the rate is 36.6%, and 35–39% in every quarter [`amendment1/tables/label_rate_by_quarter.csv`, `amendment1/figures/fig0_label_defect.png`].
- The same problem is described by Barenstein, *ProPublica's COMPAS Data Revisited* (arXiv:1906.04711, 2019).
- **Amendment 1** (`config/contract_amendment_1.json`) ends the cohort on 2014-03-31: 5,297 rows, prevalence 36.6%. By group: African-American 2,677 rows (43.5% recorded rearrest), Caucasian 1,828 (30.0%), Hispanic 447 (28.6%), Other 309, Asian 27, Native American 9 [`amendment1/tables/cohort_by_race.csv`]. The African-American vs Caucasian gap in the label is 13.2 points in the full cohort (52.3% vs 39.1%) and 13.5 points after the amendment (43.5% vs 30.0%). The defect raised both groups' rates by similar amounts.
- The original analysis on the full cohort is still run and reported, unchanged.

**Repeated individuals.** `id` is unique in the file, and no two rows share name and date of birth (0 duplicates). Person-level leakage across a random split is therefore not expected. This check depends on name and DOB being recorded consistently, which we cannot verify further.

## Target: what the label means

- **Target:** `two_year_recid` = 1 if the record shows a new arrest within two years of the COMPAS screening.
- **ProPublica's definition:** based on Northpointe's, "a new misdemeanor or felony offense within two years," operationalised as a new fingerprintable arrest / jail booking. It excludes traffic tickets, some municipal-ordinance violations and failure-to-appear arrests.
- **Prevalence:** 45.5% overall (2,809 / 6,172). By group: 52.3% African-American, 39.1% Caucasian, 37.1% Hispanic.

**Why this is a proxy.** A recorded arrest depends on where police patrol, whom they stop, and how charges are booked, as well as on behaviour. It is **not** a finding of guilt, it does not measure all underlying offending, and it is not an intrinsic "risk" of a person. Differences in recorded rearrest between groups can partly reflect differences in policing and processing. Every metric in this audit is therefore "agreement with a recorded historical label." In the text we call it a **recorded rearrest within two years** (short form of `two_year_recid`).

## Features: what was known at screening

**Allowlist (model inputs):**
- `age`
- `sex`
- `priors_count`
- `juv_fel_count`, `juv_misd_count`, `juv_other_count`
- `c_charge_degree` (felony / misdemeanor)

All are recorded at or before screening. None is missing in the cohort (`results.json → data.missing_in_model_features = 0`).

| Excluded column(s) | Reason |
|---|---|
| `name`, `first`, `last`, `dob`, `id`, case numbers | Direct identifiers |
| `race` | Used **only** to group results, never as a model input |
| `decile_score`, `score_text`, `v_decile_score`, … | The tool being audited. `decile_score` appears only as a separate, descriptive benchmark on the same held-out cases |
| `is_recid`, `r_*`, `vr_*`, `violent_recid`, `is_violent_recid`, `event`, `start`, `end` | The outcome itself, or information recorded after screening (leakage) |
| `c_jail_out`, `out_custody`, `in_custody` | Can postdate screening (length of stay) |
| `c_charge_desc` | 389 free-text charge descriptions. Sparse, and partially redundant with degree. Not used in the main model |
| `days_b_screening_arrest`, `c_days_from_compas` | Data-linkage fields. Used only for the cohort filter |

**Sex and age** are demographic attributes. We keep them as inputs because they are known at screening and used by comparable tools. A sensitivity analysis, recorded in the contract before held-out evaluation, drops `sex`, then `sex` and `age` [`tables/feature_sensitivity.csv`].

**Omitting race does not make a model fair.** Prior-arrest counts, age and the recorded label itself can all carry information related to race, for example through policing intensity. That is why we measure group error rates directly.

## Missingness in the raw file [`tables/missingness.csv`]

Missing values occur only in columns we do not use as features:
- `days_b_screening_arrest`: 307 rows missing, all excluded by the filter.
- Offense and arrest dates, and the `r_*` / `vr_*` follow-up fields: missing by design for people without a new charge.

## Split and group support

- **Split:** stratified random 70/30 split on the target, seed 20261210. Train: 4,320 rows (prevalence 45.5%). Held-out: 1,852 rows (prevalence 45.5%).
- **Preprocessing** (standardisation and one-hot encoding) is fitted on training data only, inside an sklearn `Pipeline`.
- **Group support in the held-out set** [`tables/group_support_test.csv`]:

| Group | n | No recorded rearrest | Recorded rearrest | Rates reported? |
|---|---|---|---|---|
| African-American | 926 | 444 | 482 | yes |
| Caucasian | 658 | 396 | 262 | yes |
| Hispanic | 153 | 98 | 55 | yes |
| Other | 101 | 61 | 40 | counts only (< 50 positives) |
| Asian | 11 | 7 | 4 | counts only |
| Native American | 3 | 3 | 0 | counts only |
