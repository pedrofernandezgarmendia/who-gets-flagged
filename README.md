# Who Gets Flagged?

We used historical COMPAS data to ask whether an oversight team should keep evaluating either model. Logistic regression narrowly passed on the corrected random split. When we tested on later cases, the result was inconclusive. The [report](report/report.md) explains the difference, and the [results table](outputs/analysis_comparison.csv) shows all three runs side by side.

## Reproduce the audit

Use Git, Python 3.11, and internet access for dependencies and the pinned source data. Clone the public repository and check out the submission tag.

```powershell
git clone https://github.com/pedrofernandezgarmendia/who-gets-flagged.git
cd who-gets-flagged
git checkout v1.2.1-final
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$reference = Join-Path $env:TEMP ('mercy-reference-' + [guid]::NewGuid())
Copy-Item -LiteralPath outputs -Destination $reference -Recurse
python -m audit.run_audit
python -m audit.selftest
python -m audit.verify --reference $reference
```

On macOS or Linux, replace the virtual environment commands with `python3.11 -m venv .venv` and `source .venv/bin/activate`. To save the reference outputs before the run, use `reference=$(mktemp -d); cp -R outputs "$reference/outputs"`. Run `python -m audit.verify --reference "$reference/outputs"` after the self-tests.

The pipeline downloads the ProPublica file and verifies its checksum. The raw file is stored locally under `data/raw/` and excluded from version control. The source repository does not state a license. The submitted outputs use aggregate results and anonymized examples. See the [data card](docs/DATA_CARD.md) for provenance, permissions and use restrictions.

The self-test should print four OK lines. The verifier compares 72 tables within 0.002. Use this table to check the decisions:

| Analysis | Expected decision |
|---|---|
| Original cohort | HOLD both |
| Amendment 1, corrected random split | ADVANCE logistic regression to further independent evaluation only |
| Amendment 1, temporal check | HOLD both |

Open `outputs/audit_view.html` directly in a browser to use the offline audit view. To rebuild only that view from the result files, run `python -m audit.build_view`. To rebuild the PDF from source, run `python report/build_report.py --team Mercy` with Microsoft Edge or Chrome installed.

## Submission evidence

| Requirement | Location |
|---|---|
| Stakeholder, decision and use boundaries | [Report](report/report.md), sections 1–3 and 8–9 |
| Data, target, provenance and permissions | [Data card](docs/DATA_CARD.md) |
| Evaluation criteria and what would change the decision | [Evaluation contract](docs/EVALUATION_CONTRACT.md), [original criteria](config/evaluation_contract.json), [Amendment 1](config/contract_amendment_1.json) |
| Baseline, experiments, selected system, results, errors and robustness | [Report](report/report.md), sections 5–9, and [results map](docs/RESULTS_MAP.md) |
| Implementation and reproducible outputs | `audit/`, `outputs/`, [pinned environment](requirements.txt), and [reproducibility log](docs/REPRODUCIBILITY_LOG.md) |
| AI use, verification, failures and decisions | [AI-use log](AI_USE.md) |
| Individual contribution statements | [Report](report/report.md), section 12 |
