"""End-to-end retrospective audit. One command reproduces every table, figure and number:

    python -m audit.run_audit

Reads data/raw/compas-scores-two-years.csv (downloaded + checksum-verified if missing),
config/evaluation_contract.json, and writes outputs/ (tables/*.csv, figures/*.png,
results.json, audit_view.html).
"""
from __future__ import annotations

import json
import platform
import time
from datetime import datetime, timezone
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker
import numpy as np
import pandas as pd
import sklearn
from sklearn.metrics import brier_score_loss, roc_auc_score

from . import core
from .core import CATEGORICAL, GROUP, NUMERIC, TARGET
from .get_data import REVISION, SHA256, URL, ensure_data

ROOT = core.ROOT
OUT = ROOT / "outputs"
TAB = OUT / "tables"
FIG = OUT / "figures"

LR, RF, CO = "Logistic regression", "Random forest", "COMPAS decile (benchmark)"
MODELS = [LR, RF]
COLORS = {LR: "#257de0", RF: "#f47230", CO: "#00b894", "Random": "#8a8a8a"}
GROUP_COLORS = {"African-American": "#257de0", "Caucasian": "#f47230", "Hispanic": "#00b894"}
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"

plt.rcParams.update({
    "font.size": 10, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
    "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
    "figure.dpi": 150, "savefig.bbox": "tight", "legend.frameon": False,
})


def r(x, d=4):
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return None
    return round(float(x), d)


def clean(o):
    """Make results JSON-safe: numpy scalars -> Python, NaN -> null."""
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if o is pd.NA:
        return None
    if hasattr(o, "item") and not isinstance(o, (str, bytes)):
        o = o.item()
    if isinstance(o, float) and np.isnan(o):
        return None
    return o


def save_table(df: pd.DataFrame, name: str):
    df.to_csv(TAB / f"{name}.csv", index=False, float_format="%.4f", lineterminator="\n")


# ---------------------------------------------------------------------------------
def profile(raw, cohort, steps):
    save_table(pd.DataFrame(steps), "cohort_filters")
    miss = pd.DataFrame({
        "column": raw.columns,
        "missing_in_raw": raw.isna().sum().values,
    })
    miss["missing_in_cohort"] = [int(cohort[c].isna().sum()) if c in cohort else None for c in raw.columns]
    save_table(miss, "missingness")
    g = cohort.groupby(GROUP)[TARGET].agg(rows="size", recorded_recid="sum", prevalence="mean").reset_index()
    g = g.sort_values("rows", ascending=False)
    save_table(g, "cohort_by_race")
    return {
        "raw_rows": len(raw), "cohort_rows": len(cohort),
        "prevalence": r(cohort[TARGET].mean()),
        "id_unique": bool(raw["id"].is_unique),
        "repeated_name_dob_rows_raw": int(raw.duplicated(["name", "dob"]).sum()),
        "screening_date_min": str(raw.loc[raw["id"].isin(cohort["id"]), "compas_screening_date"].min()),
        "screening_date_max": str(raw.loc[raw["id"].isin(cohort["id"]), "compas_screening_date"].max()),
        "sex_counts": cohort["sex"].value_counts().to_dict(),
        "charge_degree_counts": cohort["c_charge_degree"].value_counts().to_dict(),
        "missing_in_model_features": int(cohort[NUMERIC + CATEGORICAL].isna().sum().sum()),
    }


def tune(train, contract):
    t = contract["tuning"]
    X, y = train[NUMERIC + CATEGORICAL], train[TARGET].to_numpy()
    rows = []
    for C in t["logistic_regression_grid"]["C"]:
        m, s = core.cv_recall(lambda: core.make_lr(C), X, y, 0.20, t["cv_seed"])
        rows.append({"model": LR, "params": f"C={C}", "C": C, "cv_recall20_mean": m, "cv_recall20_sd": s})
    for d in t["random_forest_grid"]["max_depth"]:
        for leaf in t["random_forest_grid"]["min_samples_leaf"]:
            m, s = core.cv_recall(lambda: core.make_rf(d, leaf, t["random_forest_fixed"]), X, y, 0.20, t["cv_seed"])
            rows.append({"model": RF, "params": f"max_depth={d}, min_samples_leaf={leaf}",
                         "max_depth": d, "min_samples_leaf": leaf, "cv_recall20_mean": m, "cv_recall20_sd": s})
    res = pd.DataFrame(rows)
    save_table(res, "tuning_cv")
    best = {}
    for name in MODELS:
        sub = res[res.model == name]
        best[name] = sub.loc[sub["cv_recall20_mean"].idxmax()]  # idxmax -> first (simpler) on ties
    return best, res


def fit_models(train, best, contract, numeric=NUMERIC, categorical=CATEGORICAL):
    fixed = contract["tuning"]["random_forest_fixed"]
    X, y = train[list(numeric) + list(categorical)], train[TARGET].to_numpy()
    b = best[RF]
    depth = None if pd.isna(b["max_depth"]) else int(b["max_depth"])
    lr = core.make_lr(float(best[LR]["C"]), numeric, categorical).fit(X, y)
    rf = core.make_rf(depth, int(b["min_samples_leaf"]), fixed, numeric, categorical).fit(X, y)
    return {LR: lr, RF: rf}


def score(models, df, numeric=NUMERIC, categorical=CATEGORICAL):
    X = df[list(numeric) + list(categorical)]
    out = {name: m.predict_proba(X)[:, 1] for name, m in models.items()}
    out[CO] = df["decile_score"].to_numpy(dtype=float)
    return out


def in_scope_groups(test, rule_min=50):
    sup = test.groupby(GROUP)[TARGET].agg(negatives=lambda s: int((s == 0).sum()), positives="sum", n="size")
    sup["in_scope"] = (sup.negatives >= rule_min) & (sup.positives >= rule_min)
    return sup.reset_index().sort_values("n", ascending=False)


def overall_and_group_tables(test, scores, tie, caps, groups_in_scope, extra_groupings=("age_cat", "sex")):
    y = test[TARGET].to_numpy()
    overall, grp = [], []
    for name, s in scores.items():
        for q in caps:
            f = core.flags_at(s, tie, q)
            c = core.confusion(y, f)
            overall.append({"model": name, "capacity": q, **c})
            for gcol in (GROUP,) + tuple(extra_groupings):
                for gval, idx in test.groupby(gcol).groups.items():
                    ii = np.asarray(idx)
                    cg = core.confusion(y[ii], f[ii])
                    fl, fh = core.wilson(cg["fp"], cg["negatives"])
                    nl, nh = core.wilson(cg["fn"], cg["positives"])
                    scope = (gval in groups_in_scope) if gcol == GROUP else True
                    grp.append({"model": name, "capacity": q, "grouping": gcol, "group": gval,
                                "in_scope": scope, **cg, "fpr_lo": fl, "fpr_hi": fh,
                                "fnr_lo": nl, "fnr_hi": nh, "flag_rate": cg["flagged"] / cg["n"]})
    for q in caps:
        k = core.k_for(q, len(y))
        overall.append({"model": "Random ranking (expected)", "capacity": q, "n": len(y), "flagged": k,
                        "positives": int(y.sum()), "negatives": int((y == 0).sum()),
                        "recall": k / len(y), "precision": y.mean(), "fpr": k / len(y), "fnr": 1 - k / len(y)})
    overall = pd.DataFrame(overall)
    counts = ["n", "flagged", "positives", "negatives", "tp", "fp", "fn", "tn"]
    overall[counts] = overall[counts].astype("Int64")  # random-reference rows have no counts
    return overall, pd.DataFrame(grp)


def bootstrap(test, scores, tie, caps, contract):
    u = contract["uncertainty"]
    a, b = contract["fairness"]["prespecified_comparison"]
    y = test[TARGET].to_numpy()
    g = test[GROUP].to_numpy()
    n = len(y)
    rng = np.random.default_rng(u["seed"])
    B = u["n_bootstrap"]
    names = list(scores)
    store = {(nm, q, m): np.empty(B) for nm in names for q in caps for m in ("recall", "precision", "gap", "fpr_a", "fpr_b")}
    for i in range(B):
        idx = rng.integers(0, n, n)
        yy, gg, tt = y[idx], g[idx], tie[idx]
        ma, mb = gg == a, gg == b
        for nm in names:
            ss = scores[nm][idx]
            for q in caps:
                f = core.flags_at(ss, tt, q)
                tp = np.sum(f & (yy == 1))
                store[(nm, q, "recall")][i] = tp / yy.sum()
                store[(nm, q, "precision")][i] = tp / f.sum()
                fa = np.sum(f & ma & (yy == 0)) / np.sum(ma & (yy == 0))
                fb = np.sum(f & mb & (yy == 0)) / np.sum(mb & (yy == 0))
                store[(nm, q, "fpr_a")][i], store[(nm, q, "fpr_b")][i] = fa, fb
                store[(nm, q, "gap")][i] = fa - fb
    rows = []

    def ci(v):
        return np.percentile(v, 2.5), np.percentile(v, 97.5)

    for nm in names:
        for q in caps:
            for m in ("recall", "precision", "gap", "fpr_a", "fpr_b"):
                lo, hi = ci(store[(nm, q, m)])
                rows.append({"quantity": m, "model": nm, "capacity": q, "lo": lo, "hi": hi})
    for q in caps:
        for m in ("recall", "gap", "precision"):
            d = store[(RF, q, m)] - store[(LR, q, m)]
            lo, hi = ci(d)
            rows.append({"quantity": f"diff_{m}", "model": "RF - LR", "capacity": q, "lo": lo, "hi": hi,
                         "share_above_0": float(np.mean(d > 0))})
    df = pd.DataFrame(rows)
    save_table(df, "bootstrap_intervals")
    return df, store


def abs_gap_bounds(lo, hi):
    """95% bounds for |gap| derived from the percentile interval of the signed gap."""
    if lo > 0 or hi < 0:
        return min(abs(lo), abs(hi)), max(abs(lo), abs(hi))
    return 0.0, max(abs(lo), abs(hi))


def decide(overall, boot, contract, tau, delta, q=0.20):
    def get(model, m):
        row = overall[(overall.model == model) & (overall.capacity == q)].iloc[0]
        return row[m]

    def bnd(quant, model):
        row = boot[(boot.quantity == quant) & (boot.model == model) & (boot.capacity == q)].iloc[0]
        return row["lo"], row["hi"]

    rand = core.k_for(q, int(get(LR, "n"))) / int(get(LR, "n"))
    out = {"tau": tau, "delta": delta, "capacity": q, "random_expected_recall": rand}
    for m in MODELS:
        rlo, rhi = bnd("recall", m)
        glo, ghi = bnd("gap", m)
        alo, ahi = abs_gap_bounds(glo, ghi)
        fair = "PASS" if ahi <= tau else ("FAIL" if alo > tau else "INCONCLUSIVE")
        key = "lr" if m == LR else "rf"
        out.update({f"{key}_recall": get(m, "recall"), f"{key}_recall_lo": rlo, f"{key}_recall_hi": rhi,
                    f"{key}_qualifies": bool(rlo >= rand + 0.10), f"{key}_abs_gap_lo": alo,
                    f"{key}_abs_gap_hi": ahi, f"{key}_fairness": fair})
    dlo, dhi = bnd("diff_recall", "RF - LR")
    diff = out["rf_recall"] - out["lr_recall"]
    rf_adv = diff >= delta and dlo > 0 and out["rf_qualifies"] and out["rf_fairness"] == "PASS"
    lr_adv = out["lr_qualifies"] and out["lr_fairness"] == "PASS"
    out.update({"rf_minus_lr_recall": diff, "diff_lo": dlo, "diff_hi": dhi,
                "rf_margin_met": bool(diff >= delta and dlo > 0),
                "decision": "ADVANCE random forest" if rf_adv else ("ADVANCE logistic regression" if lr_adv else "HOLD both")})
    return out


def flag_overlap(test, scores, tie, caps, groups):
    """Are the two candidates flagging the same people? Counts of cases flagged by both / only one."""
    y, g = test[TARGET].to_numpy(), test[GROUP].to_numpy()
    rows = []
    for q in caps:
        fl = core.flags_at(scores[LR], tie, q)
        fr = core.flags_at(scores[RF], tie, q)
        for gv in ["All"] + list(groups):
            m = np.ones(len(y), bool) if gv == "All" else g == gv
            rows.append({
                "capacity": q, "group": gv, "n": int(m.sum()),
                "lr_flagged": int((fl & m).sum()), "rf_flagged": int((fr & m).sum()),
                "both_flagged": int((fl & fr & m).sum()),
                "lr_only": int((fl & ~fr & m).sum()), "rf_only": int((fr & ~fl & m).sum()),
                "both_flagged_recorded_rearrest": int((fl & fr & m & (y == 1)).sum()),
                "lr_only_recorded_rearrest": int((fl & ~fr & m & (y == 1)).sum()),
                "rf_only_recorded_rearrest": int((fr & ~fl & m & (y == 1)).sum()),
            })
    df = pd.DataFrame(rows)
    save_table(df, "flag_overlap")
    return df


def capacity_curve(test, scores, tie, groups):
    y, g = test[TARGET].to_numpy(), test[GROUP].to_numpy()
    rows = []
    for nm in MODELS:
        for q in np.round(np.arange(0.05, 0.505, 0.01), 2):
            f = core.flags_at(scores[nm], tie, q)
            for gv in groups:
                m = g == gv
                c = core.confusion(y[m], f[m])
                rows.append({"model": nm, "capacity": q, "group": gv, "fpr": c["fpr"], "fnr": c["fnr"],
                             "fp": c["fp"], "fn": c["fn"], "flagged": c["flagged"]})
    df = pd.DataFrame(rows)
    save_table(df, "capacity_curve_by_group")
    return df


def repeated_splits(cohort, best, contract, groups):
    a, b = contract["fairness"]["prespecified_comparison"]
    rows = []
    for seed in range(1, 31):
        tr, te = core.split(cohort, seed, contract["split"]["test_size"])
        models = fit_models(tr, best, contract)
        sc = score(models, te)
        tie = np.random.default_rng(99).random(len(te))
        y, g = te[TARGET].to_numpy(), te[GROUP].to_numpy()
        row = {"split_seed": seed}
        for nm, key in ((LR, "lr"), (RF, "rf"), (CO, "compas")):
            f = core.flags_at(sc[nm], tie, 0.20)
            row[f"{key}_recall20"] = core.confusion(y, f)["recall"]
            fa = core.confusion(y[g == a], f[g == a])["fpr"]
            fb = core.confusion(y[g == b], f[g == b])["fpr"]
            row[f"{key}_fpr_gap20"] = fa - fb
        row["rf_minus_lr_recall20"] = row["rf_recall20"] - row["lr_recall20"]
        rows.append(row)
    df = pd.DataFrame(rows)
    save_table(df, "repeated_splits")
    return df


def feature_sensitivity(train, test, best, contract, tie):
    a, b = contract["fairness"]["prespecified_comparison"]
    variants = {
        "main (all allowlisted features)": (NUMERIC, CATEGORICAL),
        "without sex": (NUMERIC, ["c_charge_degree"]),
        "without sex and age": ([c for c in NUMERIC if c != "age"], ["c_charge_degree"]),
    }
    y, g = test[TARGET].to_numpy(), test[GROUP].to_numpy()
    rows = []
    for vname, (num, cat) in variants.items():
        models = fit_models(train, best, contract, num, cat)
        sc = score(models, test, num, cat)
        for nm in MODELS:
            f = core.flags_at(sc[nm], tie, 0.20)
            c = core.confusion(y, f)
            ca, cb = core.confusion(y[g == a], f[g == a]), core.confusion(y[g == b], f[g == b])
            rows.append({"variant": vname, "model": nm, "recall20": c["recall"], "precision20": c["precision"],
                         "roc_auc": roc_auc_score(y, sc[nm]), f"fpr_{a}": ca["fpr"], f"fpr_{b}": cb["fpr"],
                         "fpr_gap": ca["fpr"] - cb["fpr"], f"fnr_{a}": ca["fnr"], f"fnr_{b}": cb["fnr"]})
    df = pd.DataFrame(rows)
    save_table(df, "feature_sensitivity")
    return df


def error_case(test, scores, tie, models, train):
    y = test[TARGET].to_numpy()
    lr_s = scores[LR]
    rk = core.ranks(lr_s, tie)
    k = core.k_for(0.20, len(y))
    fp = np.where((rk < k) & (y == 0))[0]
    med = np.median(rk[fp])
    dist = np.abs(rk[fp] - med)
    cand = fp[dist == dist.min()]
    i = int(cand[np.argmin(test.loc[cand, "audit_id"].to_numpy())])
    row = test.iloc[i]
    # Verified LR evidence: per-feature contribution to the log-odds relative to the average
    # training case, computed from the fitted coefficients. Sum + baseline must equal the logit.
    pipe = models[LR]
    prep, clf = pipe.named_steps["prep"], pipe.named_steps["clf"]
    Xtr = prep.transform(train[NUMERIC + CATEGORICAL])
    xi = prep.transform(test.iloc[[i]][NUMERIC + CATEGORICAL])[0]
    mean = np.asarray(Xtr).mean(axis=0)
    contrib = clf.coef_[0] * (xi - mean)
    base = clf.intercept_[0] + clf.coef_[0] @ mean
    logit = base + contrib.sum()
    assert np.isclose(logit, pipe.decision_function(test.iloc[[i]][NUMERIC + CATEGORICAL])[0])
    names = [n.replace("num__", "").replace("cat__", "") for n in prep.get_feature_names_out()]
    order = core.rank_order(lr_s, tie)
    rf_rk = core.ranks(scores[RF], tie)
    co_rk = core.ranks(scores[CO], tie)
    case = {
        "selection_rule": "LR false positive at 20% flagged whose rank is closest to the median rank of all LR false positives (ties -> lower audit ID)",
        "n_lr_false_positives_at_20": int(len(fp)),
        "audit_id": row["audit_id"],
        "recorded_outcome": "no recorded new arrest within two years (two_year_recid = 0)",
        "race_group": row[GROUP], "sex": row["sex"], "age_band": row["age_cat"],
        "priors_count": int(row["priors_count"]),
        "juvenile_counts_total": int(row["juv_fel_count"] + row["juv_misd_count"] + row["juv_other_count"]),
        "charge_degree": {"F": "felony", "M": "misdemeanor"}[row["c_charge_degree"]],
        "lr_score": float(lr_s[i]), "lr_rank": int(rk[i]) + 1, "n_test": len(y), "k_flagged": k,
        "lr_cutoff_score": float(lr_s[order[k - 1]]),
        "lr_first_unflagged_score": float(lr_s[order[k]]),
        "rf_score": float(scores[RF][i]), "rf_rank": int(rf_rk[i]) + 1, "rf_flagged_at_20": bool(rf_rk[i] < k),
        "compas_decile": int(row["decile_score"]), "compas_rank": int(co_rk[i]) + 1,
        "compas_flagged_at_20": bool(co_rk[i] < k),
        "lr_logit": float(logit), "lr_logit_average_case": float(base),
        "contributions": sorted(
            [{"feature": n, "log_odds_contribution": float(c)} for n, c in zip(names, contrib)],
            key=lambda d: -abs(d["log_odds_contribution"])),
        "lr_coefficients_per_sd_or_category": {n: float(c) for n, c in zip(names, clf.coef_[0])},
    }
    (OUT / "error_case.json").write_text(json.dumps(case, indent=2), encoding="utf-8", newline="\n")
    return case


def abstention(test, scores, tie, groups, q=0.20, band=0.05):
    y, g = test[TARGET].to_numpy(), test[GROUP].to_numpy()
    n = len(y)
    k, h = core.k_for(q, n), core.k_for(band, n)
    rows, summ = [], []
    for nm in MODELS:
        rk = core.ranks(scores[nm], tie)
        deferred = (rk >= k - h) & (rk < k + h)
        flagged_kept = rk < k - h
        kept = ~deferred
        ck = core.confusion(y[kept], flagged_kept[kept])
        summ.append({"model": nm, "deferred": int(deferred.sum()), "coverage": kept.mean(),
                     "review_workload_share": deferred.mean(), "retained_n": int(kept.sum()),
                     "retained_positives": ck["positives"], "retained_negatives": ck["negatives"],
                     "retained_recall": ck["recall"], "retained_fpr": ck["fpr"], "retained_precision": ck["precision"]})
        for gv in list(groups) + ["All"]:
            m = np.ones(n, bool) if gv == "All" else g == gv
            d = int(deferred[m].sum())
            lo, hi = core.wilson(d, int(m.sum()))
            rows.append({"model": nm, "group": gv, "n": int(m.sum()), "deferred": d,
                         "deferral_rate": d / m.sum(), "lo": lo, "hi": hi})
    a, s = pd.DataFrame(rows), pd.DataFrame(summ)
    save_table(a, "abstention_by_group")
    save_table(s, "abstention_summary")
    return a, s


# ------------------------------------------------------------------------ figures
def fig_recall(overall, boot, caps):
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    names = [LR, RF, CO]
    w = 0.2
    x = np.arange(len(caps))
    for j, nm in enumerate(names):
        vals, los, his = [], [], []
        for q in caps:
            vals.append(overall[(overall.model == nm) & (overall.capacity == q)].recall.iloc[0])
            b = boot[(boot.quantity == "recall") & (boot.model == nm) & (boot.capacity == q)].iloc[0]
            los.append(b.lo), his.append(b.hi)
        vals, los, his = map(np.array, (vals, los, his))
        pos = x + (j - 1) * w
        ax.bar(pos, vals, width=w - 0.02, color=COLORS[nm], label=nm)
        ax.errorbar(pos, vals, yerr=[vals - los, his - vals], fmt="none", ecolor=INK, lw=1, capsize=2)
        for p, v in zip(pos, vals):
            ax.text(p, v + 0.045, f"{v:.2f}", ha="center", fontsize=7.5, color=INK)
    rnd = [overall[(overall.model == "Random ranking (expected)") & (overall.capacity == q)].recall.iloc[0] for q in caps]
    for xi, v in zip(x, rnd):
        ax.hlines(v, xi - 1.6 * w, xi + 1.6 * w, colors=COLORS["Random"], linestyles="--", lw=1.5)
    ax.plot([], [], ls="--", color=COLORS["Random"], label="Random ranking (expected)")
    ax.set_xticks(x, [f"{int(q*100)}% flagged" for q in caps])
    ax.set_ylabel("Recall (share of recorded\nrearrests that were flagged)")
    ax.set_ylim(0, 0.8)
    ax.legend(ncol=2, fontsize=8, loc="upper left")
    ax.set_title("Recall at fixed flagging capacity, held-out set (95% paired-bootstrap intervals)", fontsize=10, loc="left")
    fig.savefig(FIG / "fig1_recall_by_capacity.png")
    plt.close(fig)


def fig_group_errors(grp, groups, q=0.20):
    fig, axes = plt.subplots(1, 2, figsize=(7.6, 3.4), sharey=True)
    for ax, (m, lab) in zip(axes, (("fpr", "False-positive rate\n(flagged among no recorded rearrest)"),
                                   ("fnr", "False-negative rate\n(not flagged among recorded rearrest)"))):
        y0 = np.arange(len(groups))
        for j, nm in enumerate([LR, RF, CO]):
            sub = grp[(grp.model == nm) & (grp.capacity == q) & (grp.grouping == GROUP)].set_index("group").loc[groups]
            yy = y0 + (j - 1) * 0.25
            ax.errorbar(sub[m], yy, xerr=[sub[m] - sub[f"{m}_lo"], sub[f"{m}_hi"] - sub[m]], fmt="o",
                        color=COLORS[nm], ms=5, lw=1.2, capsize=2, label=nm)
        ax.set_yticks(y0, [f"{g}" for g in groups])
        ax.set_xlabel(lab, fontsize=8.5)
        ax.set_xlim(0, 1)
        ax.invert_yaxis()
    axes[0].legend(fontsize=7.5, loc="lower right")
    fig.suptitle(f"Group error rates at {int(q*100)}% flagged (Wilson 95% intervals)", fontsize=10, x=0.02, ha="left")
    fig.savefig(FIG / "fig2_group_error_rates_20.png")
    plt.close(fig)


def fig_capacity_curve(curve, groups, model=LR):
    fig, axes = plt.subplots(1, 2, figsize=(7.6, 3.2), sharex=True)
    for ax, m, lab in ((axes[0], "fpr", "False-positive rate"), (axes[1], "fnr", "False-negative rate")):
        for gv in groups:
            sub = curve[(curve.model == model) & (curve.group == gv)]
            ax.plot(sub.capacity * 100, sub[m], color=GROUP_COLORS.get(gv, INK2), lw=2, label=gv)
        for q in (10, 20, 30):
            ax.axvline(q, color=INK2, lw=0.8, ls=":")
        ax.set_xlabel("Share of held-out cases flagged (%)")
        ax.set_ylabel(lab)
        ax.set_ylim(0, 1)
    axes[0].legend(fontsize=8)
    fig.suptitle(f"{model}: moving the cutoff shifts errors between groups", fontsize=10, x=0.02, ha="left")
    fig.savefig(FIG / "fig3_errors_vs_capacity.png")
    plt.close(fig)


def fig_robustness(store, reps, caps, q=0.20):
    fig, axes = plt.subplots(1, 2, figsize=(7.6, 3.2))
    d = store[(RF, q, "recall")] - store[(LR, q, "recall")]
    axes[0].hist(d, bins=40, color="#5b6b82", alpha=0.85)
    axes[0].axvline(0, color=INK, lw=1)
    lo, hi = np.percentile(d, [2.5, 97.5])
    axes[0].axvspan(lo, hi, color=GRID, alpha=0.6, zorder=0)
    axes[0].set_title(f"Paired bootstrap: RF − LR recall@20%\n95% interval [{lo:+.3f}, {hi:+.3f}]", fontsize=9)
    axes[0].set_xlabel("Difference in recall (same held-out cases)")
    axes[0].set_ylabel("Bootstrap resamples")
    axes[1].hist(reps["rf_minus_lr_recall20"], bins=12, color="#5b6b82", alpha=0.85)
    for ax in axes:
        ax.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(5))
    axes[1].axvline(0, color=INK, lw=1)
    axes[1].set_title(f"30 alternative splits: RF − LR recall@20%\nmedian {reps['rf_minus_lr_recall20'].median():+.3f}; "
                      f"RF ahead in {int((reps['rf_minus_lr_recall20'] > 0).sum())}/30", fontsize=9)
    axes[1].set_xlabel("Difference in recall (refit per split)")
    axes[1].set_ylabel("Splits")
    fig.savefig(FIG / "fig4_robustness_rf_vs_lr.png")
    plt.close(fig)


def fig_error_case(case):
    c = case["contributions"]
    labels = {"age": f"Age (band {case['age_band']})", "priors_count": f"Prior arrests ({case['priors_count']})",
              "juv_fel_count": "Juvenile felonies", "juv_misd_count": "Juvenile misdemeanors",
              "juv_other_count": "Juvenile other", "sex_Male": f"Sex ({case['sex']})",
              "c_charge_degree_M": f"Charge degree ({case['charge_degree']})"}
    fig, ax = plt.subplots(figsize=(6.8, 2.9))
    vals = [d["log_odds_contribution"] for d in c][::-1]
    names = [labels.get(d["feature"], d["feature"]) for d in c][::-1]
    ax.barh(names, vals, color=[COLORS[RF] if v > 0 else COLORS[LR] for v in vals], height=0.6)
    ax.axvline(0, color=INK, lw=1)
    ax.set_xlabel("Contribution to the LR log-odds vs. the average training case\n(model association, not cause)")
    ax.set_title(f"Case {case['audit_id']}: why the logistic score ranked it in the top 20%", fontsize=10, loc="left")
    fig.savefig(FIG / "fig5_error_case_contributions.png")
    plt.close(fig)


def fig_calibration(test, scores):
    y = test[TARGET].to_numpy()
    fig, ax = plt.subplots(figsize=(4.6, 3.6))
    for nm in MODELS:
        s = scores[nm]
        bins = pd.qcut(s, 10, labels=False, duplicates="drop")
        dfc = pd.DataFrame({"s": s, "y": y, "b": bins}).groupby("b").mean()
        ax.plot(dfc.s, dfc.y, "o-", color=COLORS[nm], ms=4, lw=1.5, label=nm)
    ax.plot([0, 1], [0, 1], ls="--", color=COLORS["Random"], lw=1)
    ax.set_xlabel("Mean model score (decile bins)")
    ax.set_ylabel("Observed share with recorded rearrest")
    ax.set_title("Calibration on held-out set", fontsize=10, loc="left")
    ax.legend(fontsize=8)
    fig.savefig(FIG / "fig6_calibration.png")
    plt.close(fig)


def fig_abstention(ab, groups):
    fig, ax = plt.subplots(figsize=(6.4, 2.8))
    y0 = np.arange(len(groups) + 1)
    for j, nm in enumerate(MODELS):
        sub = ab[ab.model == nm].set_index("group").loc[list(groups) + ["All"]]
        yy = y0 + (j - 0.5) * 0.3
        ax.errorbar(sub.deferral_rate, yy, xerr=[sub.deferral_rate - sub.lo, sub.hi - sub.deferral_rate],
                    fmt="o", color=COLORS[nm], ms=5, capsize=2, label=nm)
    ax.set_yticks(y0, list(groups) + ["All"])
    ax.invert_yaxis()
    ax.set_xlabel("Share of cases deferred to review (ranks within ±5% of n around the 20% cutoff)")
    ax.legend(fontsize=8)
    ax.set_title("Simulated abstention: who would be sent to review", fontsize=10, loc="left")
    fig.savefig(FIG / "fig7_abstention_deferral.png")
    plt.close(fig)


# --------------------------------------------------------------------------- main
def main():
    t0 = time.time()
    for d in (OUT, TAB, FIG):
        d.mkdir(parents=True, exist_ok=True)
    contract, chash = core.load_contract()
    caps = contract["flagging"]["capacities"]
    path = ensure_data()
    raw = core.load_raw(path)
    cohort, steps = core.build_cohort(raw)
    prof = profile(raw, cohort, steps)
    print(f"cohort rows={len(cohort)} prevalence={prof['prevalence']}")

    train, test = core.split(cohort, contract["split"]["seed"], contract["split"]["test_size"])
    sup = in_scope_groups(test)
    save_table(sup, "group_support_test")
    groups = sup[sup.in_scope][GROUP].tolist()
    split_info = {"train_rows": len(train), "test_rows": len(test),
                  "train_prevalence": r(train[TARGET].mean()), "test_prevalence": r(test[TARGET].mean())}
    print("split", split_info, "in-scope groups", groups)

    best, tuning = tune(train, contract)
    print("selected:", best[LR]["params"], "|", best[RF]["params"])
    models = fit_models(train, best, contract)
    scores = score(models, test)
    tie = np.random.default_rng(contract["flagging"].get("tie_seed", 99)).random(len(test))

    overall, grp = overall_and_group_tables(test, scores, tie, caps, groups)
    y = test[TARGET].to_numpy()
    sec = []
    for nm, s in scores.items():
        row = {"model": nm, "roc_auc": roc_auc_score(y, s)}
        row["brier"] = brier_score_loss(y, s) if nm != CO else None
        sec.append(row)
    secondary = pd.DataFrame(sec)
    save_table(overall, "overall_metrics")
    save_table(grp, "group_metrics")
    save_table(secondary, "secondary_metrics")

    boot, store = bootstrap(test, scores, tie, caps, contract)
    dr = contract["decision_rule"]
    main_dec = decide(overall, boot, contract, dr["fairness_tolerance_tau"], dr["challenger_margin_delta"])
    sens = [decide(overall, boot, contract, t, d) for t in dr["sensitivity_grid"]["tau"] for d in dr["sensitivity_grid"]["delta"]]
    save_table(pd.DataFrame([main_dec]), "decision_main")
    save_table(pd.DataFrame(sens)[["tau", "delta", "lr_fairness", "rf_fairness", "rf_margin_met", "decision"]], "decision_sensitivity")
    # Same decision at the other capacities (descriptive sensitivity; the contract's primary is 20%)
    cap_dec = [decide(overall, boot, contract, dr["fairness_tolerance_tau"], dr["challenger_margin_delta"], q) for q in caps]
    save_table(pd.DataFrame(cap_dec), "decision_by_capacity")
    print("DECISION:", main_dec["decision"])

    curve = capacity_curve(test, scores, tie, groups)
    overlap = flag_overlap(test, scores, tie, caps, groups)
    reps = repeated_splits(cohort, best, contract, groups)
    fsens = feature_sensitivity(train, test, best, contract, tie)
    case = error_case(test, scores, tie, models, train)
    ab, ab_s = abstention(test, scores, tie, groups)

    fig_recall(overall, boot, caps)
    fig_group_errors(grp, groups)
    fig_capacity_curve(curve, groups)
    fig_robustness(store, reps, caps)
    fig_error_case(case)
    fig_calibration(test, scores)
    fig_abstention(ab, groups)

    results = {
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "environment": {"python": platform.python_version(), "sklearn": sklearn.__version__,
                        "pandas": pd.__version__, "numpy": np.__version__, "platform": platform.platform()},
        "contract_sha256": chash, "contract": contract,
        "data": {"url": URL, "revision": REVISION, "sha256": SHA256, **prof, "filters": steps, **split_info},
        "group_support_test": sup.to_dict(orient="records"),
        "in_scope_groups": groups,
        "tuning": tuning.to_dict(orient="records"),
        "selected": {LR: best[LR]["params"], RF: best[RF]["params"]},
        "overall": overall.to_dict(orient="records"),
        "groups": grp.to_dict(orient="records"),
        "secondary": secondary.to_dict(orient="records"),
        "bootstrap": boot.to_dict(orient="records"),
        "decision": main_dec, "decision_sensitivity": sens, "decision_by_capacity": cap_dec,
        "repeated_splits_summary": {
            "n_splits": len(reps),
            "rf_minus_lr_recall20_median": reps.rf_minus_lr_recall20.median(),
            "rf_minus_lr_recall20_min": reps.rf_minus_lr_recall20.min(),
            "rf_minus_lr_recall20_max": reps.rf_minus_lr_recall20.max(),
            "rf_ahead_splits": int((reps.rf_minus_lr_recall20 > 0).sum()),
            "rf_ahead_by_delta_splits": int((reps.rf_minus_lr_recall20 >= dr["challenger_margin_delta"]).sum()),
            "lr_gap_median": reps.lr_fpr_gap20.median(), "lr_gap_min": reps.lr_fpr_gap20.min(), "lr_gap_max": reps.lr_fpr_gap20.max(),
            "rf_gap_median": reps.rf_fpr_gap20.median(), "rf_gap_min": reps.rf_fpr_gap20.min(), "rf_gap_max": reps.rf_fpr_gap20.max(),
            "compas_gap_median": reps.compas_fpr_gap20.median(),
            "lr_recall_median": reps.lr_recall20.median(), "rf_recall_median": reps.rf_recall20.median(),
        },
        "flag_overlap": overlap.to_dict(orient="records"),
        "feature_sensitivity": fsens.to_dict(orient="records"),
        "error_case": case,
        "abstention": {"by_group": ab.to_dict(orient="records"), "summary": ab_s.to_dict(orient="records")},
        "runtime_seconds": round(time.time() - t0, 1),
    }
    (OUT / "results.json").write_text(json.dumps(clean(results), indent=2), encoding="utf-8", newline="\n")
    from .build_view import build
    build()
    print(f"done in {results['runtime_seconds']}s -> outputs/")


if __name__ == "__main__":
    main()
