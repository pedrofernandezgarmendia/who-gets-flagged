"""Software self-tests. Part A uses a SYNTHETIC fixture (random numbers, not COMPAS data) to test
the metric code; it is never evidence about COMPAS. Part B checks the internal consistency of the
real outputs of all three analyses in outputs/ (run after `python -m audit.run_audit`).
Parts C and D recompute the numbers quoted in report/report.md from results.json.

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


ANALYSES = {"preregistered": ROOT / "outputs", "amendment1": ROOT / "outputs" / "amendment1",
            "amendment1_temporal": ROOT / "outputs" / "amendment1_temporal"}


def check_outputs(out, key, contract_hash):
    R = json.loads((out / "results.json").read_text(encoding="utf-8"))
    assert R["analysis"]["key"] == key
    assert R["contract_sha256"] == contract_hash, "results were produced under a different contract file"
    ov = pd.read_csv(out / "tables" / "overall_metrics.csv")
    for q in R["contract"]["flagging"]["capacities"]:
        sub = ov[(ov.capacity.round(2) == q) & ov.tp.notna()]
        assert sub.flagged.nunique() == 1, "models must flag the same number of cases"
        for _, row in sub.iterrows():
            assert abs(row.recall - row.tp / row.positives) < 1e-4
            assert abs(row.fpr - row.fp / row.negatives) < 1e-4
    g = pd.read_csv(out / "tables" / "group_metrics.csv")
    for (m, q), sub in g[g.grouping == "race"].groupby(["model", "capacity"]):
        tot = ov[(ov.model == m) & (ov.capacity == q)].iloc[0]
        assert sub.fp.sum() == tot.fp and sub.fn.sum() == tot.fn, "group counts must add up"
    inter = pd.read_csv(out / "tables" / "intersectional_metrics.csv")
    for (m, sl, race), sub in inter.groupby(["model", "slice", "race"]):
        row = g[(g.model == m) & (g.grouping == "race") & (g.group == race) & (g.capacity.round(2) == 0.2)].iloc[0]
        assert sub.fp.sum() == row.fp and sub.n.sum() == row.n, "intersectional cells must add up to the race group"
    case = R["error_case"]
    assert case["lr_rank"] <= case["k_flagged"] and "two_year_recid = 0" in case["recorded_outcome"]
    s = case["lr_logit_average_case"] + sum(c["log_odds_contribution"] for c in case["contributions"])
    assert abs(s - case["lr_logit"]) < 1e-9 and abs(1 / (1 + np.exp(-s)) - case["lr_score"]) < 1e-9
    assert R["data"]["sha256"].startswith("c451db85")
    return R


def part_b_outputs():
    contract, h = core.load_contract()
    amend, ah = core.load_json_hashed(ROOT / "config" / "contract_amendment_1.json")
    res = {k: check_outputs(d, k, h) for k, d in ANALYSES.items()}
    P, A, T = res["preregistered"], res["amendment1"], res["amendment1_temporal"]
    assert P["data"]["cohort_rows"] == 6172 and P["amendment"] is None
    for R in (A, T):  # amendment runs: same criteria, recorded amendment, no screening after the cutoff
        assert R["amendment"]["sha256"] == ah, "amendment results were produced under a different amendment file"
        assert R["data"]["screening_date_max"] <= amend["cohort_screening_max"]
        assert R["data"]["test_dates"][1] <= amend["cohort_screening_max"]
    assert A["label_defect"]["rearrest_rate_after_cutoff"] > 0.95, "label-defect evidence missing"
    assert T["data"]["train_dates"][1] < amend["temporal_cut"] <= T["data"]["test_dates"][0], "temporal split leaks"
    fz = json.loads((ANALYSES["amendment1"] / "frozen_model_lr.json").read_text(encoding="utf-8"))
    for x, p_ref in zip(fz["synthetic_reference_inputs"], fz["synthetic_reference_predictions"]):
        z = [(x[f] - m) / s for f, m, s in zip(fz["features_numeric"], fz["scaler_mean"], fz["scaler_scale"])]
        for f, cats in zip(fz["features_categorical"], fz["onehot_categories"]):
            z += [float(x[f] == cats[1])] if len(cats) == 2 else [float(x[f] == c) for c in cats]
        p_hat = 1 / (1 + np.exp(-(fz["intercept"] + float(np.dot(fz["coef"], z)))))
        assert abs(p_hat - p_ref) < 1e-9, "frozen model JSON does not reproduce the fitted pipeline"
    html = (ROOT / "outputs" / "audit_view.html").read_text(encoding="utf-8")
    for R in res.values():
        assert R["generated_utc"] in html, "audit_view.html is stale; run python -m audit.build_view"
    print("Part B (real outputs consistency, 3 analyses): OK  decisions =",
          " | ".join(f"{k}: {R['decision']['decision']}" for k, R in res.items()))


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


def part_d_amendment_numbers():
    """Recompute the Amendment 1 and temporal-check figures quoted in the report."""
    text = (ROOT / "report" / "report.md").read_text(encoding="utf-8")
    A = json.loads((ANALYSES["amendment1"] / "results.json").read_text(encoding="utf-8"))
    T = json.loads((ANALYSES["amendment1_temporal"] / "results.json").read_text(encoding="utf-8"))
    p1 = lambda x: f"{100 * x:.1f}"
    LR = "Logistic regression"

    def g(R, grp):
        return next(r for r in R["groups"] if r["model"] == LR and r["grouping"] == "race" and r["group"] == grp
                    and abs(r["capacity"] - 0.2) < 1e-9)

    def b(R, qty, m=LR):
        return next(r for r in R["bootstrap"] if r["quantity"] == qty and r["model"] == m and abs(r["capacity"] - 0.2) < 1e-9)

    expected = []
    for R in (A, T):
        D = R["decision"]
        expected += [f"{p1(D['lr_recall'])}% ({p1(D['lr_recall_lo'])}–{p1(D['lr_recall_hi'])})",
                     f"{D['lr_abs_gap_lo']:.3f}–{D['lr_abs_gap_hi']:.3f} {D['lr_fairness']}",
                     f"{D['rf_abs_gap_lo']:.3f}–{D['rf_abs_gap_hi']:.3f} PASS",
                     f"{g(R, 'African-American')['fp']}/{g(R, 'African-American')['negatives']}",
                     f"{g(R, 'Caucasian')['fp']}/{g(R, 'Caucasian')['negatives']}",
                     f"{R['data']['test_rows']:,}"]
    D = A["decision"]
    expected += [f"{A['data']['cohort_rows']:,}", f"{A['label_defect']['rows_after_cutoff']}",
                 f"{p1(A['label_defect']['rearrest_rate_after_cutoff'])}%", f"{p1(A['label_defect']['rearrest_rate_before_cutoff'])}%",
                 "{tp}/{positives}".format(**next(o for o in A["overall"] if o["model"] == LR and abs(o["capacity"] - 0.2) < 1e-9)),
                 f"{p1(g(A, 'African-American')['fpr'])}% ({g(A, 'African-American')['fp']}/{g(A, 'African-American')['negatives']})",
                 f"−{abs(100 * D['diff_lo']):.1f} to {100 * D['diff_hi']:.1f}",
                 f"−{abs(100 * b(A, 'fnr_gap')['hi']):.1f} to −{abs(100 * b(A, 'fnr_gap')['lo']):.1f}",
                 f"{A['repeated_splits_summary']['lr_gap_above_tau_splits']} of 30",
                 f"{100 * A['repeated_splits_summary']['lr_gap_min']:.1f} to {100 * A['repeated_splits_summary']['lr_gap_max']:.1f}",
                 A["error_case"]["audit_id"], f"{T['decision']['lr_abs_gap_hi'] * 100:.1f}",
                 f"{next(s['roc_auc'] for s in A['secondary'] if s['model'] == LR):.3f}"]
    for c in A["calibration_by_group"]["summary"]:
        if c["model"] == LR:
            expected.append(f"{c['mean_score']:.3f} vs {c['observed_rate']:.3f}")
    for r in A["intersectional"]:
        if r["model"] == LR and r["second"] in ("Male", "Female", "25 - 45"):
            expected.append(f"{p1(r['fpr'])}% ({r['fp']}/{r['negatives']})")
    ps = next(x for x in A["priors_strata"]["summary"] if x["model"] == LR)
    expected += [f"from {100 * ps['raw_gap']:.1f} to {100 * ps['standardised_gap']:.1f} points",
                 f"About {100 * ps['share_of_gap_explained_by_priors_mix']:.0f}% of the gap"]
    for r in A["priors_strata"]["by_band"]:
        if r["model"] == LR:
            expected.append(f"{p1(r['fpr'])}% ({r['fp']}/{r['negatives']})")
    ms = A["mitigation"]["summary"]
    cur = {c["variant"] + str(c["offset"]): c for c in A["mitigation"]["curve"]}
    par = next(c for c in A["mitigation"]["curve"] if c["offset"] == ms["parity_offset"])
    nop = next(c for c in A["mitigation"]["curve"] if "without prior" in c["variant"])
    expected += [f"Subtract {ms['parity_offset']:.2f}", f"| {p1(ms['parity_recall'])}% | {p1(par['fpr_African-American'])}% vs {p1(par['fpr_Caucasian'])}% | −{abs(100 * par['fnr_gap']):.1f} points |",
                 f"| {p1(ms['no_priors_recall'])}% (AUC {ms['no_priors_auc']:.3f}) | {p1(nop['fpr_African-American'])}% vs {p1(nop['fpr_Caucasian'])}% | −{abs(100 * nop['fnr_gap']):.1f} points |",
                 f"{100 * (ms['base_recall'] - ms['parity_recall']):.1f} recall points", f"{100 * (ms['base_recall'] - ms['no_priors_recall']):.1f} recall points",
                 f"{100 * ms['no_priors_fpr_gap']:.1f}-point gap"]
    missing = [e for e in expected if e not in text]
    assert not missing, f"report.md does not state these recomputed Amendment 1 values: {missing}"
    print(f"Part D (Amendment 1 numbers vs results.json): OK  {len(expected)} values found")


if __name__ == "__main__":
    part_a_synthetic()
    part_b_outputs()
    part_c_report_numbers()
    part_d_amendment_numbers()
