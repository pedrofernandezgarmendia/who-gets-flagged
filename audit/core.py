"""Cohort construction, models and fixed-capacity metrics for the COMPAS retrospective audit.

Everything here follows config/evaluation_contract.json. No function in this module
uses race as a model input; race is only used to group evaluation results.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[1]
CONTRACT_PATH = ROOT / "config" / "evaluation_contract.json"

NUMERIC = ["age", "priors_count", "juv_fel_count", "juv_misd_count", "juv_other_count"]
CATEGORICAL = ["sex", "c_charge_degree"]
TARGET = "two_year_recid"
GROUP = "race"
DATE = "compas_screening_date"


def load_contract() -> tuple[dict, str]:
    raw = CONTRACT_PATH.read_bytes().replace(b"\r\n", b"\n")  # line-ending independent hash
    return json.loads(raw), hashlib.sha256(raw).hexdigest()


# --------------------------------------------------------------------------- data
def load_raw(path: Path) -> pd.DataFrame:
    return pd.read_csv(path)


def build_cohort(raw: pd.DataFrame, screening_max: str | None = None) -> tuple[pd.DataFrame, list[dict]]:
    """Apply ProPublica's published filters, logging the row count after each step.

    screening_max (ISO date, inclusive) is used only by contract amendment 1: it drops screenings
    that cannot have a complete two-year follow-up in the source data (see config/contract_amendment_1.json).
    """
    steps = [{"step": "raw file", "rows": len(raw)}]
    df = raw.copy()
    m = df["days_b_screening_arrest"].between(-30, 30)  # NaN -> False (as in R filter)
    df = df[m]
    steps.append({"step": "-30 <= days_b_screening_arrest <= 30 (missing excluded)", "rows": len(df)})
    df = df[df["is_recid"] != -1]
    steps.append({"step": "is_recid != -1", "rows": len(df)})
    df = df[df["c_charge_degree"] != "O"]
    steps.append({"step": "c_charge_degree != 'O'", "rows": len(df)})
    df = df[df["score_text"] != "N/A"]
    steps.append({"step": "score_text != 'N/A'", "rows": len(df)})
    if screening_max is not None:
        df = df[pd.to_datetime(df[DATE]) <= pd.Timestamp(screening_max)]
        steps.append({"step": f"amendment 1: {DATE} <= {screening_max}", "rows": len(df)})
    keep = NUMERIC + CATEGORICAL + [TARGET, GROUP, "decile_score", "age_cat", "id", DATE]
    return df[keep].reset_index(drop=True), steps


def split(cohort: pd.DataFrame, seed: int, test_size: float):
    train, test = train_test_split(
        cohort, test_size=test_size, random_state=seed, stratify=cohort[TARGET]
    )
    # Audit IDs: assigned in a seeded random order, unrelated to the source id or row order.
    rng = np.random.default_rng(seed)
    test = test.iloc[rng.permutation(len(test))].reset_index(drop=True)
    test.insert(0, "audit_id", [f"T-{i + 1:04d}" for i in range(len(test))])
    return train.reset_index(drop=True), test


def temporal_split(cohort: pd.DataFrame, cut: str, seed: int):
    """Train on screenings before `cut`, test on screenings from `cut` on (amendment 1 robustness)."""
    d = pd.to_datetime(cohort[DATE])
    train, test = cohort[d < pd.Timestamp(cut)], cohort[d >= pd.Timestamp(cut)]
    rng = np.random.default_rng(seed)
    test = test.iloc[rng.permutation(len(test))].reset_index(drop=True)
    test.insert(0, "audit_id", [f"T-{i + 1:04d}" for i in range(len(test))])
    return train.reset_index(drop=True), test


def load_json_hashed(path: Path) -> tuple[dict, str]:
    raw = path.read_bytes().replace(b"\r\n", b"\n")
    return json.loads(raw), hashlib.sha256(raw).hexdigest()


# ------------------------------------------------------------------------- models
def preprocessor(numeric=NUMERIC, categorical=CATEGORICAL) -> ColumnTransformer:
    return ColumnTransformer(
        [
            ("num", StandardScaler(), list(numeric)),
            ("cat", OneHotEncoder(drop="if_binary", handle_unknown="ignore"), list(categorical)),
        ]
    )


def make_lr(C: float, numeric=NUMERIC, categorical=CATEGORICAL) -> Pipeline:
    return Pipeline(
        [("prep", preprocessor(numeric, categorical)), ("clf", LogisticRegression(C=C, max_iter=5000))]
    )


def make_rf(max_depth, min_samples_leaf, fixed: dict, numeric=NUMERIC, categorical=CATEGORICAL) -> Pipeline:
    return Pipeline(
        [
            ("prep", preprocessor(numeric, categorical)),
            (
                "clf",
                RandomForestClassifier(
                    max_depth=max_depth, min_samples_leaf=min_samples_leaf, n_jobs=-1, **fixed
                ),
            ),
        ]
    )


# ------------------------------------------------------------------------ ranking
def k_for(q: float, n: int) -> int:
    return int(np.floor(q * n + 0.5))


def rank_order(scores: np.ndarray, tie_key: np.ndarray) -> np.ndarray:
    """Indices sorted by score descending, ties by tie_key ascending (outcome-independent)."""
    return np.lexsort((tie_key, -scores))


def flags_at(scores: np.ndarray, tie_key: np.ndarray, q: float) -> np.ndarray:
    n = len(scores)
    order = rank_order(scores, tie_key)
    flagged = np.zeros(n, dtype=bool)
    flagged[order[: k_for(q, n)]] = True
    return flagged


def ranks(scores: np.ndarray, tie_key: np.ndarray) -> np.ndarray:
    """0-based rank of each case (0 = highest score)."""
    r = np.empty(len(scores), dtype=int)
    r[rank_order(scores, tie_key)] = np.arange(len(scores))
    return r


def confusion(y: np.ndarray, flagged: np.ndarray) -> dict:
    tp = int(np.sum(flagged & (y == 1)))
    fp = int(np.sum(flagged & (y == 0)))
    fn = int(np.sum(~flagged & (y == 1)))
    tn = int(np.sum(~flagged & (y == 0)))
    pos, neg = tp + fn, fp + tn
    return {
        "n": int(len(y)), "flagged": tp + fp, "positives": pos, "negatives": neg,
        "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "recall": tp / pos if pos else np.nan,
        "precision": tp / (tp + fp) if (tp + fp) else np.nan,
        "fpr": fp / neg if neg else np.nan,
        "fnr": fn / pos if pos else np.nan,
        "share_of_flags_false": fp / (tp + fp) if (tp + fp) else np.nan,
    }


def wilson(successes: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    if n == 0:
        return (np.nan, np.nan)
    p = successes / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def recall_at_cv(y: np.ndarray, scores: np.ndarray, q: float, seed: int) -> float:
    tie = np.random.default_rng(seed).random(len(y))
    return confusion(y, flags_at(scores, tie, q))["recall"]


def cv_recall(model_factory, X: pd.DataFrame, y: np.ndarray, q: float, cv_seed: int) -> tuple[float, float]:
    """Mean and SD of recall@q across 5 stratified folds of the training data."""
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=cv_seed)
    vals = []
    for i, (tr, va) in enumerate(skf.split(X, y)):
        m = model_factory()
        m.fit(X.iloc[tr], y[tr])
        s = m.predict_proba(X.iloc[va])[:, 1]
        vals.append(recall_at_cv(y[va], s, q, seed=cv_seed * 100 + i))
    return float(np.mean(vals)), float(np.std(vals))
