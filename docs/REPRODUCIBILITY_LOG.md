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

## Verified by the AI assistant on 2026-12-10 (Session 2, second machine)

- **Machine:** macOS 26 (Apple silicon), Python 3.11.16 in a new virtual environment created with `uv`, from the pinned `requirements.txt`.
- **Input:** the shared archive `who-gets-flagged_v1.0-candidate.zip` (no Git history inside), unpacked into an empty folder.

| # | Run | Result |
|---|---|---|
| 4 | Candidate as received: `python -m audit.run_audit`; `python -m audit.selftest` | Checksum OK; 6,172 rows; **HOLD both**; self-test 3 × OK. 15 of 16 tables byte-identical to the committed (Windows) ones. `tuning_cv.csv` differed in one random-forest cell in the 4th decimal (0.3286 vs 0.3291), which does not change the selected settings. `fig3_errors_vs_capacity.png` differed in bytes; the other 6 figures were byte-identical. Pipeline 31.5 s. |
| 5 | After Amendment 1 and the exploratory additions: full run of all three analyses, then `selftest` | Original-analysis tables unchanged, apart from added FNR rows in `bootstrap_intervals.csv` and the same 4th-decimal cell. `error_case.json` differs from the Windows file only in the last (16th) significant digit of three floats. Amendment 1 gives **ADVANCE logistic regression**; the temporal check gives **HOLD both**. Self-test 4 × OK. About 85 s for all three analyses. |

**Not verified in Session 2:** Windows after the changes, Linux, and the team's remote repository.

## Session 3 (same macOS machine)

| # | Run | Result |
|---|---|---|
| 6 | Full run with the priors-strata, mitigation and frozen-model additions; `selftest`; `verify --reference` against a copy of the outputs | Decisions unchanged (HOLD both / ADVANCE LR / HOLD both). Self-test 4 × OK (Part D: 49 values). `verify`: OK, 69 tables. |
| 7 | `verify` against the committed Windows v1.0 outputs (`--allow-missing`) | Only expected differences: the added FNR rows in `bootstrap_intervals.csv`. At a strict 1e-5 tolerance it also flags the known random-forest tuning cell, which shows the check is sensitive. |
| 8 | Fresh clone of the merged package into a new folder on Windows 11, Python 3.11.9, new `venv` from `requirements.txt`, following only the README quick start and "Check that you reproduced" steps | `44c7ca2` | `git checkout 44c7ca2`; copy `outputs` to a reference folder; `python -m audit.run_audit`; `python -m audit.selftest`; `python -m audit.verify --reference <copy>` | Data checksum OK. Decisions: original **HOLD both**, Amendment 1 **ADVANCE logistic regression**, temporal **HOLD both**. Self-test 4 × OK. `verify`: 72 tables within 0.002, decisions identical. All 73 CSV files byte-identical to the committed ones. Runtime 273 s. The next commit changed only report text (§12 contributions), `AI_USE.md`, this log and the PDF; no code or outputs. |

**Cross-platform CI:** [The original public release passed on Ubuntu, Windows and macOS](https://github.com/pedrofernandezgarmendia/who-gets-flagged/actions/runs/48708419521). Codex also independently reran the merged analysis on Windows and matched all 72 tables and all three decisions.

## Team verification

Only runs that actually took place are filled in.

| Member | Date | OS / Python | Commit or tag | `selftest` 4 × OK? | Notes |
|---|---|---|---|---|---|
| Kamyl Mamri | 2026-12-10 | Windows 11 / Python 3.11.9 (shared team laptop) | `44c7ca2`; outputs identical at the final commit | Yes (same run as Pedro's row) | Worked on the team's shared laptop, where the fresh-clone run in Pedro's row took place; no separate run on a second machine |
| Giel Grouwels | 2026-12-10 | macOS 26 (Apple silicon) / Python 3.11.16 | v1.2 package, before the merge (no Git history) | Yes | Runs 4–5 above, from Giel's Claude session; same decisions |
| Pedro Fernandez | 2026-12-10 | Windows 11 / Python 3.11.9 | `44c7ca2` (fresh clone #4); outputs identical at `v1.0-final` | Yes | Run 8 above: all 73 CSV tables byte-identical, `verify` OK |
| Rogelio Garza | 2026-12-10 | Windows 11 / Python 3.11.9 (shared team laptop) | `44c7ca2`; outputs identical at the final commit | Yes (same run as Pedro's row) | Worked on the team's shared laptop, where the fresh-clone run in Pedro's row took place; no separate run on a second machine |
| GitHub Actions | 2026-12-10 | Ubuntu, Windows and macOS (latest) / Python 3.11 | `v1.0-final` | Yes, on all three | Clean-start reproduction plus `verify` against the committed outputs: all three jobs passed |
| Class machine (R2) | | | | | Planned before the 14 December presentation |
