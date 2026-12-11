# Who Gets Flagged? A Machine Learning Fairness Audit Inspired by *Mercy*

This is a capstone project for AI & Machine Learning for Business (December 2026).
Team: Kamyl Mamri, Giel Grouwels, Pedro Fernandez, Rogelio Garza. Team name: **Mercy**.

The project is a **retrospective audit**. We train two models on public COMPAS records from Broward County, Florida (screenings in 2013–2014): a logistic regression and a random forest. Both predict a *recorded* new arrest within two years. We then compare them at the same flagging share and audit how their errors fall across racial groups.

It is **not** an AI judge. It does not assess guilt, bail or sentencing, and it must not be used for any decision about a real person.

**Result (20% flagged): advance logistic regression to further independent evaluation only, narrowly. Do not advance the random forest.**
- **Label defect found and corrected.** Screenings from April 2014 onward have no full two-year follow-up, and their recorded rearrest rate is 99.7%. [Amendment 1](config/contract_amendment_1.json), made after the original results, ends the cohort on 2014-03-31. The criteria are unchanged.
- **Original analysis** (1,852 held-out cases): HOLD both. Both models caught 278 of 843 recorded rearrests (33.0%) and flagged different people (299 of 370 flags shared). The forest's estimated recall gain is 0.0 points (−1.2 to +1.5), short of the required 2. Logistic regression's FPR gap (6.5 points, 95% interval 2.6–10.7) is inconclusive against the 10-point tolerance.
- **Amendment 1** (1,590 held-out cases): logistic regression passes, with recall 38.7%. False-positive rates are 12.2% for Black defendants and 6.5% for white defendants, and the gap's upper bound of 9.4 points is under the tolerance. The forest is 1.5 points behind.
- **The pass is fragile:** the temporal check is inconclusive (upper bound 10.6), and the gap is above 10 points in 8 of 30 alternative splits.
- Full write-up: [`report/report.md`](report/report.md) and the exported PDF in `report/`. Side-by-side numbers: [`outputs/analysis_comparison.csv`](outputs/analysis_comparison.csv).

## Quick start (clean setup)

You need Python 3.11, Git, and internet access once, to download the data. `<REPOSITORY_URL>` and `<COMMIT>` stand for the repository address and the commit SHA named in our Blackboard submission; they are not filled in here because a file cannot contain the hash of its own commit. Commands for Windows PowerShell are below; macOS/Linux commands follow them.

```powershell
git clone <REPOSITORY_URL> who-gets-flagged
cd who-gets-flagged
git checkout <COMMIT>
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m audit.run_audit        # downloads + verifies data, runs all 3 analyses (a few minutes)
python -m audit.selftest         # software, output-consistency and report-number checks (4 OK lines)
```

macOS / Linux:

```bash
git clone <REPOSITORY_URL> who-gets-flagged && cd who-gets-flagged && git checkout <COMMIT>
python3.11 -m venv .venv && source .venv/bin/activate
python -m pip install -r requirements.txt
python -m audit.run_audit && python -m audit.selftest
open outputs/audit_view.html     # Linux: xdg-open
```

Then open `outputs\audit_view.html` in a browser to see the live demo view. It works offline and needs no server:

```powershell
start outputs\audit_view.html
```

## Check that you reproduced the principal results

The committed `outputs/` folder is the reference. Copy it **before** running the pipeline, then compare:

```powershell
Copy-Item -Recurse outputs $env:TEMP\reference      # macOS/Linux: cp -r outputs /tmp/reference
python -m audit.run_audit
python -m audit.verify --reference $env:TEMP\reference
```

`audit.verify` compares every table cell (tolerance 0.002) and requires identical decisions. You should see:

| Analysis | Decision | Key numbers (20% flagged) |
|---|---|---|
| Original (6,172 rows; 1,852 held out) | **HOLD both** | LR and RF each catch 278 of 843 recorded rearrests; RF−LR recall 0.0 (−1.2 to +1.5); LR FPR gap 6.5 points (2.6–10.7) |
| Amendment 1 (5,297 rows; 1,590 held out) | **ADVANCE logistic regression** | LR recall 38.7%; FPR 12.2% vs 6.5%; gap upper bound 9.4 points < 10 |
| Amendment 1, temporal check | **HOLD** | gap upper bound 10.6 points |

`python -m audit.selftest` also checks that every Amendment 1 number quoted in `report/report.md` matches `results.json`.

## What each command does

| Command | Reads | Writes |
|---|---|---|
| `python -m audit.get_data` | ProPublica GitHub (pinned commit `bafff5da…`) | `data/raw/compas-scores-two-years.csv`. Refuses to continue if the SHA-256 differs. Git-ignored. |
| `python -m audit.run_audit` | raw file + `config/evaluation_contract.json` + `config/contract_amendment_1.json` | Original analysis in `outputs/` (`tables/`, `figures/`, `results.json`, `error_case.json`); Amendment 1 in `outputs/amendment1/`; the temporal check in `outputs/amendment1_temporal/`; `outputs/analysis_comparison.csv`; `outputs/audit_view.html` |
| `python -m audit.build_view` | the three `results.json` files | `outputs/audit_view.html` only, with no model re-run |
| `python -m audit.selftest` | `outputs/`, `report/report.md` | Nothing. Exits with an error if a check fails. Part D checks that every Amendment 1 number quoted in the report matches `results.json`. |
| `python report/build_report.py --team "Mercy"` | `report/report.md`, figures | `report/Mercy_Capstone_Final_Package.pdf`. Needs Microsoft Edge or Google Chrome. |
| `python -m audit.verify --reference <dir>` | `outputs/` and a reference copy | Nothing. Compares every table cell to within 0.002 and requires identical decisions. Used by CI to check that a fresh run on another OS reproduces the committed outputs. |
| `python -m audit.preflight` | the repository | Nothing. Pre-submission checklist: open placeholders, stale PDF, self-test, clean Git tree, `v1.0-final` tag on HEAD and on the remote. Prints the SHA for Blackboard when everything passes. |

The run is deterministic on a given platform. Re-running on the same machine and package versions gives byte-identical `outputs/tables/*.csv`; only the timestamps in `results.json` and the view change. Across operating systems, random-forest values can differ in the 4th decimal: on macOS one cell of `tuning_cv.csv` was 0.3286 against 0.3291 on Windows. No reported number or decision changes (`docs/REPRODUCIBILITY_LOG.md`).

## Repository map

```
audit/            pipeline: get_data.py, core.py (cohort, models, metrics), run_audit.py, build_view.py, selftest.py,
                  verify.py (cross-platform tolerance check), preflight.py (pre-submission checklist)
.github/workflows/reproduce.yml   clean-start reproduction + selftest + verify on Ubuntu, Windows and macOS
config/           evaluation_contract.json (dated; read by the pipeline; hash stamped into results)
                  contract_amendment_1.json (post-results data-validity amendment; hash stamped into amendment results)
                  next_evaluation_plan.json (rules recorded in advance for the next, independent evaluation)
outputs/          committed aggregate outputs: original tables/, figures/, results.json, error_case.json;
                  amendment1/ and amendment1_temporal/ (same layout); analysis_comparison.csv; audit_view.html;
                  amendment1/frozen_model_lr.json (the selected model as plain JSON, for the next evaluation)
report/           report.md (editable source), build_report.py, exported PDF
docs/             DATA_CARD, EVALUATION_CONTRACT, RESULTS_MAP, REPRODUCIBILITY_LOG
AI_USE.md         AI-use and verification log
requirements.txt  pinned package versions
```

## Where to find each required element

| Required element | Where |
|---|---|
| Stakeholder and decision | `report/report.md` §1; `docs/EVALUATION_CONTRACT.md` |
| Data source, target, provenance, permissions, use restrictions | `docs/DATA_CARD.md`; `report/report.md` §2; "Data and privacy" below |
| Evaluation contract: metric, threshold, what would have changed the approach | `config/evaluation_contract.json`; `docs/EVALUATION_CONTRACT.md`; `report/report.md` §3–4 |
| Amendment to the contract (label defect) | `config/contract_amendment_1.json`; `report/report.md` §5 |
| Baseline, experiments, selected system | `report/report.md` §5–6; `outputs/tables/` |
| Results, error analysis, robustness tests | `report/report.md` §6–8; `outputs/` (all three analyses); `docs/RESULTS_MAP.md` |
| Limitations and responsible-use boundaries | `report/report.md` §8–10 |
| Working implementation and demo | `audit/`; `outputs/audit_view.html` |
| Environment and data-access instructions | this README; `requirements.txt`; `audit/get_data.py` |
| Reproducible outputs and evidence | `outputs/`; `audit/verify.py`; `.github/workflows/reproduce.yml`; `docs/REPRODUCIBILITY_LOG.md` |
| AI use: prompts, verification, corrections, human decisions | `AI_USE.md` |
| Individual contribution statements | `report/report.md` §12 |

## Data and privacy

- **Source:** [propublica/compas-analysis](https://github.com/propublica/compas-analysis), file `compas-scores-two-years.csv`, commit `bafff5da3f2e45eca6c2d5055faad269defd135a`, SHA-256 `c451db85908b2f7fef1d83203bedf6b71ecda0d5af468d82ae62178f91d0cc7d`.
- **No redistribution:** the upstream repository states no license, and the raw file contains names and dates of birth. **This repository therefore does not redistribute row-level data.** `data/` is git-ignored.
- **What is committed:** aggregate tables, figures, and one illustrative held-out case. The case is described by coarse attributes and a random audit ID.
- Full details are in [`docs/DATA_CARD.md`](docs/DATA_CARD.md).

## Tested environment

The pipeline was tested on Windows 11 with Python 3.11.9 and on macOS (Apple silicon) with Python 3.11.16, using the pinned `requirements.txt` in a new virtual environment each time. See [`docs/REPRODUCIBILITY_LOG.md`](docs/REPRODUCIBILITY_LOG.md) for the exact runs. Linux and team members' own machines have **not** been verified yet.

## License

No license has been chosen, so by default all rights are reserved by the authors. A license, if the team adds one, would cover the team's own code and text only. It does not cover the ProPublica data, which is not included here.
