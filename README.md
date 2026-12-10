# Who Gets Flagged? A Machine Learning Fairness Audit Inspired by *Mercy*

This is a capstone project for AI & Machine Learning for Business (December 2026).
Team: Kamyl Mamri, Giel Grouwels, Pedro Fernandez, Rogelio Garza. Team name: **Mercy**.

The project is a **retrospective audit**. We train two models on public COMPAS records from Broward County, Florida (screenings in 2013–2014): a logistic regression and a random forest. Both predict a *recorded* new arrest within two years. We then compare them at the same flagging share and audit how their errors fall across racial groups.

It is **not** an AI judge. It does not assess guilt, bail or sentencing, and it must not be used for any decision about a real person.

**Result (held-out set of 1,852 cases, 20% flagged): HOLD both models.**
- The random forest captures no more recorded rearrests than logistic regression: 33.0% vs 33.0%. The paired 95% CI for the difference is −1.2 to +1.5 points.
- Logistic regression flags 13.1% of Black defendants who had no recorded rearrest, compared with 6.6% of white defendants.
- The 95% interval for that gap, 2.6–10.7 points, crosses the 10-point tolerance recorded before held-out evaluation. The fairness check is therefore inconclusive.
- Full write-up: [`report/report.md`](report/report.md) and the exported PDF in `report/`.

## Quick start (clean setup)

You need Python 3.11 and internet access once, to download the data. The commands below are for Windows PowerShell. On macOS/Linux, use `python3 -m venv .venv` and `source .venv/bin/activate`.

```powershell
git clone <REPOSITORY_URL> who-gets-flagged
cd who-gets-flagged
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m audit.run_audit        # downloads + verifies data, rebuilds all outputs (~2 min)
python -m audit.selftest         # software + output-consistency checks
```

Then open `outputs\audit_view.html` in a browser to see the live demo view. It works offline and needs no server:

```powershell
start outputs\audit_view.html
```

## What each command does

| Command | Reads | Writes |
|---|---|---|
| `python -m audit.get_data` | ProPublica GitHub (pinned commit `bafff5da…`) | `data/raw/compas-scores-two-years.csv`. Refuses to continue if the SHA-256 differs. Git-ignored. |
| `python -m audit.run_audit` | raw file + `config/evaluation_contract.json` | `outputs/tables/*.csv`, `outputs/figures/*.png`, `outputs/error_case.json`, `outputs/results.json`, `outputs/audit_view.html` |
| `python -m audit.build_view` | `outputs/results.json` | `outputs/audit_view.html` only, with no model re-run |
| `python -m audit.selftest` | `outputs/` | Nothing. Exits with an error if a check fails. |
| `python report/build_report.py` | `report/report.md`, figures | `report/Mercy_Capstone_Final_Package.pdf` (team name set by `--team`, default "Mercy"). Needs Microsoft Edge or Google Chrome. |
| `python slides/build_slides.py` | figures, `results.json` | `slides/Who_Gets_Flagged_presentation.pptx`, including speaker notes |

The run is deterministic. Re-running gives byte-identical `outputs/tables/*.csv` on the same package versions. Only the timestamp in `results.json` and the view changes.

## Repository map

```
audit/            pipeline: get_data.py, core.py (cohort, models, metrics), run_audit.py, build_view.py, selftest.py
config/           evaluation_contract.json (dated; read by the pipeline; hash stamped into results)
outputs/          committed aggregate outputs: tables/, figures/, results.json, error_case.json, audit_view.html
report/           report.md (editable source), build_report.py, exported PDF
slides/           build_slides.py, the .pptx deck with speaker notes
docs/             DATA_CARD, EVALUATION_CONTRACT, RESULTS_MAP, DEMO_SCRIPT, REPRODUCIBILITY_LOG,
                  PRESENTATION_PLAN, DEFENSE_BANK, VIDEO_HANDOFF, BLACKBOARD_ENTRY_DRAFT, TEAM_TODO
AI_USE.md         AI-use and verification log
```

## Data and privacy

- **Source:** [propublica/compas-analysis](https://github.com/propublica/compas-analysis), file `compas-scores-two-years.csv`, commit `bafff5da3f2e45eca6c2d5055faad269defd135a`, SHA-256 `c451db85908b2f7fef1d83203bedf6b71ecda0d5af468d82ae62178f91d0cc7d`.
- **No redistribution:** the upstream repository states no license, and the raw file contains names and dates of birth. **This repository therefore does not redistribute row-level data.** `data/` is git-ignored.
- **What is committed:** aggregate tables, figures, and one illustrative held-out case. The case is described by coarse attributes and a random audit ID.
- Full details are in [`docs/DATA_CARD.md`](docs/DATA_CARD.md).

## Tested environment

The pipeline was tested on Windows 11 with Python 3.11.9, using the pinned `requirements.txt`. See [`docs/REPRODUCIBILITY_LOG.md`](docs/REPRODUCIBILITY_LOG.md) for the exact runs, including a fresh-clone run in a new virtual environment. Runs on other operating systems and on team members' machines have **not** been verified yet.

## License

No license has been chosen yet. **[TEAM TO DECIDE]** This choice covers the team's own code and text only. It does not cover the ProPublica data, which is not included here.
