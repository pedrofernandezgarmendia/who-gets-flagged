"""Software self-tests. Part A uses a SYNTHETIC fixture (random numbers, not COMPAS data) to test
the metric code; it is never evidence about COMPAS. Part B checks the internal consistency of the
real outputs in outputs/ (run after `python -m audit.run_audit`).

    python -m audit.selftest
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from . import core
from .core import ROOT


def part_a_synthetic():
    rng = np.random.default_rng(0)
    y = rng.integers(0, 2, 1000)                     # SYNTHETIC labels
    s = rng.random(1000)                             # SYNTHETIC scores
    tie = rng.random(1000)
    assert core.k_for(0.2, 1852) == 370 and core.k_for(0.1, 1852) == 185 and core.k_for(0.3, 1852) == 556
    assert core.k_for(0.25, 2) == 1  # floor(0.5 + 0.5) = 1 (round half up)
    f = core.flags_at(s, tie, 0.2)
    assert f.sum() == 200
    # perfect score -> recall = k / positives (capped at 1)
    fp = core.flags_at(y.astype(float), tie, 0.2)
    c = core.confusion(y, fp)
    assert c["fp"] == 0 and c["tp"] == 200
    # all-tied scores: selection depends only on the tie key (outcome-independent)
    ft = core.flags_at(np.zeros(1000), tie, 0.2)
    assert set(np.where(ft)[0]) == set(np.argsort(tie)[:200])
    # confusion identities
    c = core.confusion(y, f)
    assert c["tp"] + c["fn"] == y.sum() and c["fp"] + c["tn"] == (y == 0).sum()
    assert abs(c["recall"] + c["fnr"] - 1) < 1e-12
    lo, hi = core.wilson(10, 100)
    assert 0.05 < lo < 0.1 < hi < 0.18
    r = core.ranks(s, tie)
    assert (np.sort(r) == np.arange(1000)).all() and r[np.argmax(s)] == 0
    print("Part A (synthetic fixture, software only): OK")


def part_b_outputs():
    R = json.loads((ROOT / "outputs" / "results.json").read_text(encoding="utf-8"))
    _, h = core.load_contract()
    assert R["contract_sha256"] == h, "results were produced under a different contract file"
    ov = pd.read_csv(ROOT / "outputs" / "tables" / "overall_metrics.csv")
    for q in R["contract"]["flagging"]["capacities"]:
        sub = ov[(ov.capacity.round(2) == q) & ov.tp.notna()]
        assert sub.flagged.nunique() == 1, "models must flag the same number of cases"
        for _, row in sub.iterrows():
            assert abs(row.recall - row.tp / row.positives) < 1e-4
            assert abs(row.fpr - row.fp / row.negatives) < 1e-4
    g = pd.read_csv(ROOT / "outputs" / "tables" / "group_metrics.csv")
    for (m, q), sub in g[g.grouping == "race"].groupby(["model", "capacity"]):
        tot = ov[(ov.model == m) & (ov.capacity == q)].iloc[0]
        assert sub.fp.sum() == tot.fp and sub.fn.sum() == tot.fn, "group counts must add up"
    case = R["error_case"]
    assert case["lr_rank"] <= case["k_flagged"] and "two_year_recid = 0" in case["recorded_outcome"]
    s = case["lr_logit_average_case"] + sum(c["log_odds_contribution"] for c in case["contributions"])
    assert abs(s - case["lr_logit"]) < 1e-9 and abs(1 / (1 + np.exp(-s)) - case["lr_score"]) < 1e-9
    assert R["data"]["cohort_rows"] == 6172 and R["data"]["sha256"].startswith("c451db85")
    html = (ROOT / "outputs" / "audit_view.html").read_text(encoding="utf-8")
    assert R["generated_utc"] in html, "audit_view.html is stale; run python -m audit.build_view"
    print("Part B (real outputs consistency): OK  decision =", R["decision"]["decision"])


def part_c_report_numbers():
    """Recompute key report figures from results.json and confirm the report text states them."""
    R = json.loads((ROOT / "outputs" / "results.json").read_text(encoding="utf-8"))
    text = (ROOT / "report" / "report.md").read_text(encoding="utf-8")

    def ov(m, q=0.2):
        return next(r for r in R["overall"] if r["model"] == m and abs(r["capacity"] - q) < 1e-9)

    def b(qty, m, q=0.2):
        return next(r for r in R["bootstrap"] if r["quantity"] == qty and r["model"] == m and abs(r["capacity"] - q) < 1e-9)

    def g(m, grp, q=0.2):
        return next(r for r in R["groups"] if r["model"] == m and r["grouping"] == "race" and r["group"] == grp
                    and abs(r["capacity"] - q) < 1e-9)

    p1 = lambda x: f"{100 * x:.1f}"
    LR, RF, CO = "Logistic regression", "Random forest", "COMPAS decile (benchmark)"
    aa, c = g(LR, "African-American"), g(LR, "Caucasian")
    D, C, RS = R["decision"], R["error_case"], R["repeated_splits_summary"]
    gaps = [g(LR, "African-American", q)["fpr"] - g(LR, "Caucasian", q)["fpr"] for q in (0.1, 0.2, 0.3)]
    d = b("diff_recall", "RF - LR")
    expected = [
        f"{ov(LR)['tp']} of {ov(LR)['positives']}", f"{p1(ov(LR)['recall'])}%", f"{p1(ov(CO)['recall'])}%",
        f"({p1(b('recall', LR)['lo'])}–{p1(b('recall', LR)['hi'])})", f"({p1(b('recall', RF)['lo'])}–{p1(b('recall', RF)['hi'])})",
        f"({p1(b('recall', CO)['lo'])}–{p1(b('recall', CO)['hi'])})",
        f"−{abs(100 * d['lo']):.1f} to +{100 * d['hi']:.1f}",
        f"{aa['fp']} / {aa['negatives']}", f"{c['fp']} / {c['negatives']}", f"**{p1(aa['fpr'])}%**", f"**{p1(c['fpr'])}%**",
        f"{p1(b('gap', LR)['lo'])}–{p1(b('gap', LR)['hi'])}",
        f"{D['lr_abs_gap_lo']:.3f}–{D['lr_abs_gap_hi']:.3f}", f"{D['rf_abs_gap_lo']:.3f}–{D['rf_abs_gap_hi']:.3f}",
        " → ".join(f"{100 * x:.1f}" for x in gaps),
        *[f"{s['roc_auc']:.3f}" for s in R["secondary"]],
        f"{100 * RS['lr_gap_min']:.1f} to {100 * RS['lr_gap_max']:.1f}", f"{RS['rf_ahead_splits']} of 30",
        C["audit_id"], f"rank {C['lr_rank']} of {C['n_test']:,}", f"{C['lr_score']:.3f}",
        D["decision"].split()[0],
    ]
    for ab in R["abstention"]["by_group"]:
        if ab["model"] == LR and ab["group"] in ("African-American", "Caucasian"):
            expected.append(f"{ab['deferred']}/{ab['n']}")
    missing = [e for e in expected if e not in text]
    assert not missing, f"report.md does not state these recomputed values: {missing}"
    print(f"Part C (report numbers vs results.json): OK  {len(expected)} values found")


if __name__ == "__main__":
    part_a_synthetic()
    part_b_outputs()
    part_c_report_numbers()
