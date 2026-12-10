"""Compare freshly regenerated outputs with a reference copy (normally the committed outputs).

Byte-identity only holds on one platform: random-forest values can differ in the 4th decimal
between Windows, macOS and Linux. This check therefore compares every table cell by cell with an
absolute tolerance, requires identical decisions, and fails on any other difference.

    cp -r outputs /tmp/reference          # before re-running (CI does this automatically)
    python -m audit.run_audit
    python -m audit.verify --reference /tmp/reference
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from .core import ROOT

ANALYSES = ["", "amendment1", "amendment1_temporal"]
DECISION_KEYS = ["decision", "lr_fairness", "rf_fairness", "lr_qualifies", "rf_qualifies", "rf_margin_met"]


def compare_table(a: Path, b: Path, atol: float) -> list[str]:
    x, y = pd.read_csv(a), pd.read_csv(b)
    if list(x.columns) != list(y.columns) or len(x) != len(y):
        return [f"{a.name}: shape/columns differ {x.shape} vs {y.shape}"]
    problems = []
    for c in x.columns:
        xn = pd.to_numeric(x[c], errors="coerce").astype(float) if x[c].dtype != bool else x[c].astype(float)
        yn = pd.to_numeric(y[c], errors="coerce").astype(float) if y[c].dtype != bool else y[c].astype(float)
        numeric = xn.notna().sum() == x[c].notna().sum() and yn.notna().sum() == y[c].notna().sum()
        if numeric:
            both_nan = xn.isna() & yn.isna()
            diff = (xn - yn).abs()
            bad = ~both_nan & ~(diff <= atol)
            if bad.any():
                problems.append(f"{a.parent.parent.name}/{a.name}:{c} max |diff| {np.nanmax(diff.to_numpy()):.2e} > {atol}")
        elif not x[c].fillna("").astype(str).equals(y[c].fillna("").astype(str)):
            problems.append(f"{a.parent.parent.name}/{a.name}:{c} text differs")
    return problems


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reference", required=True, help="folder holding a reference copy of outputs/")
    ap.add_argument("--atol", type=float, default=2e-3)
    ap.add_argument("--allow-missing", action="store_true",
                    help="skip tables that the reference does not have (e.g. an older version)")
    a = ap.parse_args()
    ref, new = Path(a.reference), ROOT / "outputs"
    problems, n = [], 0
    for sub in ANALYSES:
        for t in sorted((new / sub / "tables").glob("*.csv")):
            r = ref / sub / "tables" / t.name
            if not r.exists():
                if not a.allow_missing:
                    problems.append(f"missing in reference: {sub}/tables/{t.name}")
                continue
            n += 1
            problems += compare_table(t, r, a.atol)
        rj, nj = ref / sub / "results.json", new / sub / "results.json"
        if rj.exists() and nj.exists():
            dr, dn = json.loads(rj.read_text(encoding="utf-8"))["decision"], json.loads(nj.read_text(encoding="utf-8"))["decision"]
            for k in DECISION_KEYS:
                if dr.get(k) != dn.get(k):
                    problems.append(f"{sub or 'preregistered'}: decision field {k} differs: {dr.get(k)} vs {dn.get(k)}")
    for p in problems:
        print("FAIL", p)
    if problems:
        return 1
    print(f"verify: OK  {n} tables match the reference within {a.atol}; decisions identical")
    return 0


if __name__ == "__main__":
    sys.exit(main())
