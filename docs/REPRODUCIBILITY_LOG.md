# Reproducibility log

## Verified by the AI assistant on 2026-12-10 (one machine only)

- **Machine:** Windows 11 Home (10.0.26300), Python 3.11.9, Git 2.55.
- **Data:** downloaded live from GitHub during each run.

| # | Run | Commit | Commands | Result |
|---|---|---|---|---|
| 1 | Working copy, twice | pre-commit | `python -m audit.run_audit` twice; `diff -r` on `outputs/tables` | All tables byte-identical between runs |
| 2 | Fresh clone #1 into a new folder; new `venv` from the then top-level `requirements.txt` | `34a93ee` | `pip install -r requirements.txt`; `python -m audit.run_audit`; `python -m audit.selftest`; `python report/build_report.py`; `python slides/build_slides.py` | Data checksum OK; 6,172 rows; **HOLD both**; self-test 3 × OK. All 16 tables byte-identical to the committed ones. `results.json` differed only in `generated_utc` and `runtime_seconds`. The 7 PNG figures differed in bytes but were **pixel-identical** (PIL difference bbox = None): only the PNG encoding differed, because Pillow 10.4 was in the working environment and 13.0 in the clean one. |
| — | Fix | `5c8f7bb` | Pinned the full environment (all 24 packages) in `requirements.txt` and regenerated the committed outputs under those pins | — |
| 3 | Fresh clone #2 into a new folder; new `venv` from the full pins | `5c8f7bb` | Same as run 2 | Checksum OK; **HOLD both**; self-test 3 × OK. **Only** `outputs/results.json` and `outputs/audit_view.html` changed, and only in the timestamp and runtime fields (checked after normalising those two fields). Every table and figure was byte-identical. Pipeline runtime was 64 s; the whole run took about 2 minutes, including the install. |

**What reproduced:**
- Every principal result in the report and slides. The self-test Part C recomputes 26 key report values from the fresh `results.json` and found each of them stated in `report/report.md`.
- The demo view, the PDF and the slide build.

**What was NOT verified:**
- The four team members' own machines and fresh clones.
- macOS or Linux.
- The class presentation machine.
- Python versions other than 3.11.9.
- A clone from the team's remote repository: none exists yet. All clones above were made from the local repository.

## Reported by the team, not observed by the AI assistant

| Run | Who | Result as reported |
|---|---|---|
| Clean-environment rerun of the earlier package version | Codex (ChatGPT), run by the team | Reported: data checksum OK, tables and figures reproduced exactly, demo controls tested at 10%, 20% and 30%. Claude has no record of this run beyond the team's revision brief. The commit it used was not recorded. |
| Revision of 2026-12-10 (adds `tables/flag_overlap.csv`) | Claude | Pipeline rerun under the pinned environment: every pre-existing table and figure byte-identical; one new table. Self-test 3 × OK. |
| Fresh clone #3 of commit `c1bf5e5` into a new folder; new `venv` from the pinned `requirements.txt` | Claude | Data checksum OK; **HOLD both**; self-test 3 × OK; report PDF and slides built. All 17 tables and 7 figures byte-identical to the committed ones. `results.json` differed only in `generated_utc`, `runtime_seconds` and one Brier score in the 17th significant digit (0.2115312865126284 vs 0.21153128651262837), which rounds to the same reported value (0.212). Install plus pipeline took about 4 minutes. |

## Team verification (to be filled in by each member)

| Member | Date | OS / Python | Commit or tag | `selftest` 3 × OK? | Notes |
|---|---|---|---|---|---|
| Kamyl Mamri | | | | | |
| Giel Grouwels | | | | | |
| Pedro Fernandez | | | | | |
| Rogelio Garza | | | | | |
| Class machine (R2) | | | | | |
