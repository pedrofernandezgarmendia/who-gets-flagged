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
from .core import CATEGORICAL, DATE, GROUP, NUMERIC, TARGET
from .get_data import REVISION, SHA256, URL, ensure_data

ROOT = core.ROOT
OUT_ROOT = ROOT / "outputs"
OUT = OUT_ROOT
TAB = OUT / "tables"
FIG = OUT / "figures"
TAG = ""  # analysis label stamped on figures of the amendment runs (empty for the original run)
AMENDMENT_PATH = ROOT / "config" / "contract_amendment_1.json"


def set_out(out: Path, tag: str = ""):
    """Point every writer in this module at one analysis folder (outputs/ or outputs/<analysis>/)."""
    global OUT, TAB, FIG, TAG
    OUT, TAB, FIG, TAG = out, out / "tables", out / "figures", tag
    for d in (OUT, TAB, FIG):
        d.mkdir(parents=True, exist_ok=True)


def savefig(fig, name: str):
    if TAG:
        fig.text(0.995, -0.02, TAG, ha="right", va="top", fontsize=7, color=INK2)  # below the axes
    fig.savefig(FIG / name)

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
    QTY = ("recall", "precision", "gap", "fpr_a", "fpr_b", "fnr_a", "fnr_b", "fnr_gap")
    store = {(nm, q, m): np.empty(B) for nm in names for q in caps for m in QTY}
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
                na = np.sum(~f & ma & (yy == 1)) / np.sum(ma & (yy == 1))
                nb = np.sum(~f & mb & (yy == 1)) / np.sum(mb & (yy == 1))
                store[(nm, q, "fnr_a")][i], store[(nm, q, "fnr_b")][i] = na, nb
                store[(nm, q, "fnr_gap")][i] = na - nb
    rows = []

    def ci(v):
        return np.percentile(v, 2.5), np.percentile(v, 97.5)

    for nm in names:
        for q in caps:
            for m in QTY:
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
    savefig(fig, "fig1_recall_by_capacity.png")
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
    savefig(fig, "fig2_group_error_rates_20.png")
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
    savefig(fig, "fig3_errors_vs_capacity.png")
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
    savefig(fig, "fig4_robustness_rf_vs_lr.png")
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
    savefig(fig, "fig5_error_case_contributions.png")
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
    savefig(fig, "fig6_calibration.png")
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
    savefig(fig, "fig7_abstention_deferral.png")
    plt.close(fig)


# ------------------------------------------------------- exploratory additions (added after results)
def calibration_by_group(test, scores, groups, n_bins=5):
    """Within-group calibration (exploratory). Pooled score quintiles, so bins mean the same score
    range for every group; observed rate per group and bin with Wilson intervals."""
    y, g = test[TARGET].to_numpy(), test[GROUP].to_numpy()
    rows, summ = [], []
    for nm in MODELS:
        s = scores[nm]
        bins = pd.qcut(s, n_bins, labels=False, duplicates="drop")
        for gv in groups:
            m = g == gv
            summ.append({"model": nm, "group": gv, "n": int(m.sum()), "mean_score": s[m].mean(),
                         "observed_rate": y[m].mean(), "score_minus_observed": s[m].mean() - y[m].mean(),
                         "brier": brier_score_loss(y[m], s[m])})
            for b in range(int(np.nanmax(bins)) + 1):
                mb = m & (bins == b)
                if mb.sum() == 0:
                    continue
                lo, hi = core.wilson(int(y[mb].sum()), int(mb.sum()))
                rows.append({"model": nm, "group": gv, "score_bin": b + 1, "n": int(mb.sum()),
                             "mean_score": s[mb].mean(), "observed_rate": y[mb].mean(), "lo": lo, "hi": hi,
                             "score_minus_observed": s[mb].mean() - y[mb].mean()})
    a, b = pd.DataFrame(rows), pd.DataFrame(summ)
    save_table(a, "calibration_by_group_bins")
    save_table(b, "calibration_by_group_summary")
    return a, b


def intersectional(test, scores, tie, groups, q=0.20, min_support=50):
    """Race x sex and race x age band at 20% flagged (exploratory). Rates only where the cell has
    >= 50 cases in the relevant outcome class (same support rule as the contract); counts always."""
    y = test[TARGET].to_numpy()
    rows = []
    for nm in MODELS:
        f = core.flags_at(scores[nm], tie, q)
        for second in ("sex", "age_cat"):
            for (gv, sv), idx in test.groupby([GROUP, second]).groups.items():
                if gv not in groups:
                    continue
                ii = np.asarray(idx)
                c = core.confusion(y[ii], f[ii])
                fl, fh = core.wilson(c["fp"], c["negatives"])
                nl, nh = core.wilson(c["fn"], c["positives"])
                okf, okn = c["negatives"] >= min_support, c["positives"] >= min_support
                rows.append({"model": nm, "capacity": q, "slice": f"race x {second}", "race": gv, "second": sv,
                             "n": c["n"], "negatives": c["negatives"], "positives": c["positives"],
                             "fp": c["fp"], "fn": c["fn"], "flag_rate": c["flagged"] / c["n"],
                             "fpr": c["fpr"] if okf else np.nan, "fpr_lo": fl if okf else np.nan, "fpr_hi": fh if okf else np.nan,
                             "fnr": c["fnr"] if okn else np.nan, "fnr_lo": nl if okn else np.nan, "fnr_hi": nh if okn else np.nan,
                             "fpr_reported": bool(okf), "fnr_reported": bool(okn)})
    df = pd.DataFrame(rows)
    save_table(df, "intersectional_metrics")
    return df


def label_defect(raw):
    """Evidence for amendment 1: recorded two-year rearrest rate by screening quarter, after
    ProPublica's four filters and before any date restriction."""
    coh, _ = core.build_cohort(raw)
    d = pd.to_datetime(coh[DATE])
    coh = coh.assign(quarter=d.dt.to_period("Q").astype(str), after_cutoff=d >= pd.Timestamp("2014-04-01"))
    rows = []
    for (qt, grp_), sub in coh.groupby(["quarter", GROUP]):
        rows.append({"quarter": qt, "group": grp_, "rows": len(sub), "recorded_rearrests": int(sub[TARGET].sum())})
    by = pd.DataFrame(rows)
    allq = coh.groupby("quarter")[TARGET].agg(rows="size", recorded_rearrests="sum").reset_index()
    allq["group"] = "All"
    by = pd.concat([allq[["quarter", "group", "rows", "recorded_rearrests"]], by], ignore_index=True)
    by["recorded_rearrest_rate"] = by.recorded_rearrests / by.rows
    by["no_full_two_year_followup"] = by.quarter >= "2014Q2"
    save_table(by, "label_rate_by_quarter")
    late = coh[coh.after_cutoff]
    summary = {"rows_after_cutoff": int(len(late)), "share_after_cutoff": len(late) / len(coh),
               "rearrest_rate_after_cutoff": late[TARGET].mean(),
               "rearrest_rate_before_cutoff": coh[~coh.after_cutoff][TARGET].mean(),
               "negatives_after_cutoff": int((late[TARGET] == 0).sum())}
    fig, ax = plt.subplots(figsize=(6.8, 2.9))
    a = by[by.group == "All"]
    ax.bar(a.quarter, a.recorded_rearrest_rate, color=["#c0392b" if x else "#5b6b82" for x in a.no_full_two_year_followup])
    for xq, v, n in zip(a.quarter, a.recorded_rearrest_rate, a.rows):
        ax.text(xq, v + 0.02, f"{v:.0%}\nn={n}", ha="center", fontsize=7.5, color=INK)
    ax.set_ylim(0, 1.18)
    ax.set_ylabel("Recorded two-year\nrearrest rate")
    ax.set_title("Label defect: screenings from 2014 Q2 have no full two-year follow-up (records end 2016-04-01)",
                 fontsize=9, loc="left")
    savefig(fig, "fig0_label_defect.png")
    plt.close(fig)
    return by, summary


PRIOR_BANDS = [(0, 0, "0"), (1, 3, "1-3"), (4, 9, "4-9"), (10, 10**6, "10+")]


def priors_strata(test, scores, tie, groups, pair, q=0.20):
    """Error analysis (exploratory): FPR by race WITHIN prior-arrest bands, and how much of the
    race-level FPR gap remains after direct standardisation to the Caucasian negatives' prior mix."""
    a, b = pair
    y, g, pr = test[TARGET].to_numpy(), test[GROUP].to_numpy(), test["priors_count"].to_numpy()
    rows, summ = [], []
    for nm in MODELS:
        f = core.flags_at(scores[nm], tie, q)
        for lo_, hi_, lab in PRIOR_BANDS:
            band = (pr >= lo_) & (pr <= hi_)
            for gv in groups:
                m = band & (g == gv)
                c = core.confusion(y[m], f[m])
                fl, fh = core.wilson(c["fp"], c["negatives"])
                neg_all = int(((g == gv) & (y == 0)).sum())
                rows.append({"model": nm, "priors_band": lab, "group": gv, "n": c["n"], "negatives": c["negatives"],
                             "share_of_group_negatives": c["negatives"] / neg_all if neg_all else np.nan,
                             "fp": c["fp"], "fpr": c["fpr"], "fpr_lo": fl, "fpr_hi": fh,
                             "positives": c["positives"], "fnr": c["fnr"]})
        df = pd.DataFrame([r for r in rows if r["model"] == nm])
        A, B = df[df.group == a].set_index("priors_band"), df[df.group == b].set_index("priors_band")
        raw_gap = (core.confusion(y[g == a], f[g == a])["fpr"] - core.confusion(y[g == b], f[g == b])["fpr"])
        std_a = float((A.fpr.fillna(0) * B.share_of_group_negatives).sum())  # A's band rates, B's band mix
        summ.append({"model": nm, "raw_gap": raw_gap, "fpr_a_standardised_to_b_priors": std_a,
                     "fpr_b": core.confusion(y[g == b], f[g == b])["fpr"], "standardised_gap": std_a - core.confusion(y[g == b], f[g == b])["fpr"],
                     "share_of_gap_explained_by_priors_mix": 1 - (std_a - core.confusion(y[g == b], f[g == b])["fpr"]) / raw_gap if raw_gap else np.nan,
                     f"share_negatives_10plus_{a}": float(A.loc["10+", "share_of_group_negatives"]),
                     f"share_negatives_10plus_{b}": float(B.loc["10+", "share_of_group_negatives"]),
                     f"share_negatives_0_{a}": float(A.loc["0", "share_of_group_negatives"]),
                     f"share_negatives_0_{b}": float(B.loc["0", "share_of_group_negatives"])})
    d, sm = pd.DataFrame(rows), pd.DataFrame(summ)
    save_table(d, "priors_strata")
    save_table(sm, "priors_strata_summary")
    fig, ax = plt.subplots(figsize=(6.6, 3.2))
    sub = d[d.model == LR]
    x = np.arange(len(PRIOR_BANDS))
    for j, gv in enumerate([a, b]):
        t = sub[sub.group == gv].set_index("priors_band").loc[[p[2] for p in PRIOR_BANDS]]
        xx = x + (j - 0.5) * 0.28
        ax.bar(xx, t.fpr, width=0.26, color=GROUP_COLORS.get(gv, INK2), label=gv)
        ax.errorbar(xx, t.fpr, yerr=[np.clip(t.fpr - t.fpr_lo, 0, None), np.clip(t.fpr_hi - t.fpr, 0, None)],
                    fmt="none", ecolor=INK, lw=1, capsize=2)
        for xi, (v, sh) in enumerate(zip(t.fpr, t.share_of_group_negatives)):
            ax.text(xx[xi], -0.07, f"{sh:.0%}", ha="center", fontsize=7, color=GROUP_COLORS.get(gv, INK2))
    ax.set_xticks(x, [f"{p[2]} priors" for p in PRIOR_BANDS])
    ax.set_ylim(-0.1, 1)
    ax.axhline(0, color=INK2, lw=0.8)
    ax.set_ylabel("LR false-positive rate at 20%")
    ax.legend(fontsize=8, loc="upper left")
    ax.set_title("Within the same prior-arrest band, flag rates are similar; the bands' mix differs\n"
                 "(small numbers under the bars: share of the group's non-rearrested cases in each band)", fontsize=9, loc="left")
    savefig(fig, "fig9_priors_strata.png")
    plt.close(fig)
    return d, sm


def mitigation(train, test, scores, tie, best, contract, pair, q=0.20):
    """Mitigation trade-off (exploratory). (1) Post-processing: subtract an offset from group a's
    logistic scores before taking the same top-k, which uses race at decision time; (2) race-blind:
    refit without prior arrests. Shows what closing the FPR gap costs in recall."""
    a, b = pair
    y, g = test[TARGET].to_numpy(), test[GROUP].to_numpy()
    rows = []

    def measure(s, label, offset=np.nan):
        f = core.flags_at(s, tie, q)
        c, ca, cb = core.confusion(y, f), core.confusion(y[g == a], f[g == a]), core.confusion(y[g == b], f[g == b])
        rows.append({"variant": label, "offset": offset, "recall": c["recall"], "precision": c["precision"],
                     f"fpr_{a}": ca["fpr"], f"fpr_{b}": cb["fpr"], "fpr_gap": ca["fpr"] - cb["fpr"],
                     f"fnr_{a}": ca["fnr"], f"fnr_{b}": cb["fnr"], "fnr_gap": ca["fnr"] - cb["fnr"],
                     f"flag_rate_{a}": ca["flagged"] / ca["n"], f"flag_rate_{b}": cb["flagged"] / cb["n"]})

    base = scores[LR]
    for off in np.round(np.arange(0, 0.205, 0.01), 2):
        measure(base - off * (g == a), "LR, offset on group score (uses race)", off)
    num = [c for c in NUMERIC if c != "priors_count"]
    m = fit_models(train, best, contract, num, CATEGORICAL)
    measure(score(m, test, num, CATEGORICAL)[LR], "LR without prior arrests (race-blind)")
    df = pd.DataFrame(rows)
    save_table(df, "mitigation_tradeoff")
    off = df[df.variant.str.startswith("LR, offset")]
    parity = off.iloc[int(np.argmin(np.abs(off.fpr_gap.to_numpy())))]
    fig, ax = plt.subplots(figsize=(5.6, 3.4))
    ax.plot(off.fpr_gap * 100, off.recall * 100, "o-", color=COLORS[LR], ms=3.5, lw=1.4, label="Offset on group score (uses race)")
    nb = df[df.variant.str.contains("without prior")].iloc[0]
    ax.plot(nb.fpr_gap * 100, nb.recall * 100, "s", color=COLORS[RF], ms=7, label="Race-blind: drop prior arrests")
    ax.plot(off.fpr_gap.iloc[0] * 100, off.recall.iloc[0] * 100, "*", color=INK, ms=11, label="Selected model, no mitigation")
    ax.axvline(0, color=INK2, lw=0.8, ls=":")
    ax.set_xlabel(f"FPR gap, {a} − {b} (points)")
    ax.set_ylabel("Recall at 20% flagged (%)")
    ax.set_title("What closing the false-positive gap costs (exploratory)", fontsize=10, loc="left")
    ax.legend(fontsize=7.5)
    savefig(fig, "fig10_mitigation_tradeoff.png")
    plt.close(fig)
    return df, {"parity_offset": float(parity.offset), "parity_recall": float(parity.recall),
                "parity_fpr_gap": float(parity.fpr_gap), "parity_fnr_gap": float(parity.fnr_gap),
                "parity_fpr_a": float(parity[f"fpr_{a}"]), "parity_fpr_b": float(parity[f"fpr_{b}"]),
                "base_recall": float(off.recall.iloc[0]), "no_priors_recall": float(nb.recall),
                "no_priors_fpr_gap": float(nb.fpr_gap), "no_priors_auc": float(roc_auc_score(y, score(m, test, num, CATEGORICAL)[LR]))}


def export_frozen_lr(pipe, best, train, cutoff_score, analysis_label):
    """Write the selected logistic model as plain JSON (no pickle), so a later, independent evaluation
    can score new data with exactly this model. Includes synthetic reference inputs + predictions so
    the export can be checked without the raw data (self-test Part B)."""
    prep, clf = pipe.named_steps["prep"], pipe.named_steps["clf"]
    sc, oh = prep.named_transformers_["num"], prep.named_transformers_["cat"]
    synth = pd.DataFrame({  # SYNTHETIC reference inputs, not real people
        "age": [19, 30, 52], "priors_count": [0, 4, 12], "juv_fel_count": [0, 0, 1], "juv_misd_count": [1, 0, 0],
        "juv_other_count": [0, 1, 0], "sex": ["Female", "Male", "Male"], "c_charge_degree": ["M", "F", "F"]})
    frozen = {
        "what": "Frozen logistic regression selected under " + analysis_label + ". For further independent evaluation only; never for decisions about real people.",
        "features_numeric": list(NUMERIC), "features_categorical": list(CATEGORICAL),
        "scaler_mean": sc.mean_.tolist(), "scaler_scale": sc.scale_.tolist(),
        "onehot_categories": [c.tolist() for c in oh.categories_], "onehot_drop": "if_binary",
        "feature_names_out": [n.replace("num__", "").replace("cat__", "") for n in prep.get_feature_names_out()],
        "coef": clf.coef_[0].tolist(), "intercept": float(clf.intercept_[0]), "C": float(best[LR]["C"]),
        "train_rows": len(train), "train_screening_dates": [str(train[DATE].min()), str(train[DATE].max())],
        "heldout_cutoff_score_at_20pct": float(cutoff_score),
        "score_formula": "p = 1 / (1 + exp(-(intercept + coef . [ (x_num - mean) / scale , onehot(x_cat) ])))",
        "synthetic_reference_inputs": synth.to_dict(orient="records"),
        "synthetic_reference_predictions": pipe.predict_proba(synth[NUMERIC + CATEGORICAL])[:, 1].tolist(),
    }
    (OUT / "frozen_model_lr.json").write_text(json.dumps(frozen, indent=2), encoding="utf-8", newline="\n")
    return frozen


def fig_calibration_by_group(cb, groups, model=LR):
    fig, ax = plt.subplots(figsize=(4.8, 3.6))
    for gv in groups:
        sub = cb[(cb.model == model) & (cb.group == gv)]
        ax.errorbar(sub.mean_score, sub.observed_rate, yerr=[sub.observed_rate - sub.lo, sub.hi - sub.observed_rate],
                    fmt="o-", color=GROUP_COLORS.get(gv, INK2), ms=4, lw=1.4, capsize=2, label=gv)
    ax.plot([0, 1], [0, 1], ls="--", color=COLORS["Random"], lw=1)
    ax.set_xlim(0, 1), ax.set_ylim(0, 1)
    ax.set_xlabel("Mean logistic score (pooled score quintiles)")
    ax.set_ylabel("Observed share with recorded rearrest")
    ax.set_title(f"{model}: calibration within each group", fontsize=10, loc="left")
    ax.legend(fontsize=8)
    savefig(fig, "fig8_calibration_by_group.png")
    plt.close(fig)


# --------------------------------------------------------------------------- main
def run(raw, contract, chash, out, key, label, screening_max=None, temporal_cut=None, amendment=None):
    """One full analysis: cohort -> split -> tune -> fit -> evaluate -> decide -> robustness -> outputs."""
    t0 = time.time()
    set_out(out, "" if key == "preregistered" else label)
    caps = contract["flagging"]["capacities"]
    print(f"\n=== {label} -> {out.relative_to(ROOT)}")
    cohort, steps = core.build_cohort(raw, screening_max)
    prof = profile(raw, cohort.drop(columns=[DATE]), steps)
    print(f"cohort rows={len(cohort)} prevalence={prof['prevalence']}")

    if temporal_cut:
        train, test = core.temporal_split(cohort, temporal_cut, contract["split"]["seed"])
    else:
        train, test = core.split(cohort, contract["split"]["seed"], contract["split"]["test_size"])
    sup = in_scope_groups(test)
    save_table(sup, "group_support_test")
    groups = sup[sup.in_scope][GROUP].tolist()
    split_info = {"train_rows": len(train), "test_rows": len(test),
                  "train_prevalence": r(train[TARGET].mean()), "test_prevalence": r(test[TARGET].mean()),
                  "split_method": (f"temporal: train screenings before {temporal_cut}, test from {temporal_cut}"
                                   if temporal_cut else "stratified random 70/30"),
                  "train_dates": [str(train[DATE].min()), str(train[DATE].max())],
                  "test_dates": [str(test[DATE].min()), str(test[DATE].max())]}
    print("split", {k: v for k, v in split_info.items() if "rows" in k or "prev" in k}, "in-scope groups", groups)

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
    cap_dec = [decide(overall, boot, contract, dr["fairness_tolerance_tau"], dr["challenger_margin_delta"], q) for q in caps]
    save_table(pd.DataFrame(cap_dec), "decision_by_capacity")
    print("DECISION:", main_dec["decision"])

    overlap = flag_overlap(test, scores, tie, caps, groups)
    curve = capacity_curve(test, scores, tie, groups)
    reps = None if temporal_cut else repeated_splits(cohort, best, contract, groups)
    fsens = feature_sensitivity(train, test, best, contract, tie)
    case = error_case(test, scores, tie, models, train)
    ab, ab_s = abstention(test, scores, tie, groups)
    cb, cb_s = calibration_by_group(test, scores, groups)
    inter = intersectional(test, scores, tie, groups)
    pair = contract["fairness"]["prespecified_comparison"]
    pstr, pstr_s = priors_strata(test, scores, tie, groups, pair)
    mit, mit_s = mitigation(train, test, scores, tie, best, contract, pair)
    defect = label_defect(raw)[1] if key == "amendment1" else None
    if key == "amendment1":
        export_frozen_lr(models[LR], best, train, case["lr_cutoff_score"], label)

    fig_recall(overall, boot, caps)
    fig_group_errors(grp, groups)
    fig_capacity_curve(curve, groups)
    if reps is not None:
        fig_robustness(store, reps, caps)
    fig_error_case(case)
    fig_calibration(test, scores)
    fig_abstention(ab, groups)
    fig_calibration_by_group(cb, groups)

    results = {
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "analysis": {"key": key, "label": label, "screening_max": screening_max, "temporal_cut": temporal_cut},
        "environment": {"python": platform.python_version(), "sklearn": sklearn.__version__,
                        "pandas": pd.__version__, "numpy": np.__version__, "platform": platform.platform()},
        "contract_sha256": chash, "contract": contract,
        "amendment": ({"sha256": amendment[1], **amendment[0]} if amendment else None),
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
        "repeated_splits_summary": None if reps is None else {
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
            "lr_gap_above_tau_splits": int((reps.lr_fpr_gap20 > dr["fairness_tolerance_tau"]).sum()),
        },
        "feature_sensitivity": fsens.to_dict(orient="records"),
        "flag_overlap": overlap.to_dict(orient="records"),
        "error_case": case,
        "abstention": {"by_group": ab.to_dict(orient="records"), "summary": ab_s.to_dict(orient="records")},
        "calibration_by_group": {"summary": cb_s.to_dict(orient="records"), "bins": cb.to_dict(orient="records")},
        "intersectional": inter.to_dict(orient="records"),
        "priors_strata": {"by_band": pstr.to_dict(orient="records"), "summary": pstr_s.to_dict(orient="records")},
        "mitigation": {"curve": mit.to_dict(orient="records"), "summary": mit_s},
        "label_defect": defect,
        "runtime_seconds": round(time.time() - t0, 1),
    }
    (OUT / "results.json").write_text(json.dumps(clean(results), indent=2), encoding="utf-8", newline="\n")
    return results


def comparison_table(runs):
    """One row per analysis: the headline numbers side by side (written to outputs/analysis_comparison.csv)."""
    rows = []
    for R in runs:
        D, a = R["decision"], R["analysis"]
        g = {(x["model"], x["group"]): x for x in R["groups"] if x["grouping"] == "race" and abs(x["capacity"] - 0.2) < 1e-9}
        b = {(x["quantity"], x["model"]): x for x in R["bootstrap"] if abs(x["capacity"] - 0.2) < 1e-9}
        rows.append({
            "analysis": a["label"], "cohort_rows": R["data"]["cohort_rows"], "test_rows": R["data"]["test_rows"],
            "test_prevalence": R["data"]["test_prevalence"],
            "lr_recall20": D["lr_recall"], "lr_recall20_lo": D["lr_recall_lo"], "rf_recall20": D["rf_recall"],
            "rf_minus_lr": D["rf_minus_lr_recall"], "diff_lo": D["diff_lo"], "diff_hi": D["diff_hi"],
            "lr_auc": next(s["roc_auc"] for s in R["secondary"] if s["model"] == LR),
            "lr_fpr_aa": g[(LR, "African-American")]["fpr"], "lr_fpr_c": g[(LR, "Caucasian")]["fpr"],
            "lr_gap_lo": b[("gap", LR)]["lo"], "lr_gap_hi": b[("gap", LR)]["hi"],
            "lr_fnr_gap_lo": b[("fnr_gap", LR)]["lo"], "lr_fnr_gap_hi": b[("fnr_gap", LR)]["hi"],
            "lr_fairness": D["lr_fairness"], "rf_fairness": D["rf_fairness"], "decision": D["decision"]})
    df = pd.DataFrame(rows)
    df.to_csv(OUT_ROOT / "analysis_comparison.csv", index=False, float_format="%.4f", lineterminator="\n")
    return df


def main():
    t0 = time.time()
    contract, chash = core.load_contract()
    amend, ahash = core.load_json_hashed(AMENDMENT_PATH)
    raw = core.load_raw(ensure_data())
    runs = [
        run(raw, contract, chash, OUT_ROOT, "preregistered", "Original analysis (contract v1.0, full 2013-2014 cohort)"),
        run(raw, contract, chash, OUT_ROOT / "amendment1", "amendment1",
            "Amendment 1 (screenings to 2014-03-31, random split)",
            screening_max=amend["cohort_screening_max"], amendment=(amend, ahash)),
        run(raw, contract, chash, OUT_ROOT / "amendment1_temporal", "amendment1_temporal",
            "Amendment 1, temporal validation (train before 2013-11-01)",
            screening_max=amend["cohort_screening_max"], temporal_cut=amend["temporal_cut"], amendment=(amend, ahash)),
    ]
    set_out(OUT_ROOT)
    comp = comparison_table(runs)
    print("\n" + comp[["analysis", "lr_recall20", "lr_gap_lo", "lr_gap_hi", "lr_fairness", "decision"]].to_string(index=False))
    from .build_view import build
    build()
    print(f"done in {time.time() - t0:.1f}s -> outputs/")


if __name__ == "__main__":
    main()
