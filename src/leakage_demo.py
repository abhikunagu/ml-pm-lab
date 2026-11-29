"""N3.2: Demonstrate the impact of a deliberately leaky feature."""

from __future__ import annotations

import json

import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline

from config import REPORTS_DIR, TEST_TABLE, TRAIN_TABLE, decision
from features import FEATURES

# Deliberately leaky feature: uses transactions from the entire dataset,
# including transactions after the prediction cutoff.
LEAKY = "whole_dataset_order_count"


def leaky_counts(tx: pd.DataFrame) -> pd.Series:
    """Count distinct valid invoices per customer across all dates."""

    data = tx.copy()

    if "is_cancel" not in data.columns:
        data["is_cancel"] = (
            data["Invoice"].astype(str).str.startswith("C")
        )

    data["is_cancel"] = (
        data["is_cancel"].fillna(False).astype(bool)
    )

    valid = data.loc[
        (~data["is_cancel"])
        & (data["Quantity"] > 0)
        & (data["Price"] >= 0)
        & (data["customer"].notna())
    ]

    return (
        valid.groupby("customer")["Invoice"]
        .nunique()
        .rename(LEAKY)
    )


def _load_transactions() -> pd.DataFrame:
    """Load cleaned customer transactions using project decisions."""

    from data import clean, purchases, read_raw

    raw = read_raw()

    cleaned = clean(
        raw,
        missing_ids=decision("D1", "choice"),
    )

    return purchases(cleaned)


def _add_leaky_feature(
    table: pd.DataFrame,
    counts: pd.Series,
) -> pd.DataFrame:
    """Add whole-dataset order counts for the experiment only."""

    result = table.copy()

    result[LEAKY] = (
        result["customer"]
        .map(counts)
        .fillna(0)
        .astype(float)
    )

    return result


def _evaluate(
    train: pd.DataFrame,
    test: pd.DataFrame,
    feature_columns: list[str],
) -> float:
    """Train a classifier and calculate test ROC AUC."""

    model = make_pipeline(
        SimpleImputer(strategy="median"),
        RandomForestClassifier(
            n_estimators=300,
            min_samples_leaf=3,
            random_state=42,
            n_jobs=-1,
            class_weight="balanced",
        ),
    )

    model.fit(
        train[feature_columns],
        train["churn"].astype(int),
    )

    probabilities = model.predict_proba(
        test[feature_columns]
    )[:, 1]

    return float(
        roc_auc_score(
            test["churn"].astype(int),
            probabilities,
        )
    )


def run_demo() -> dict:
    """Compare clean and deliberately leaky model performance."""

    train = pd.read_csv(TRAIN_TABLE)
    test = pd.read_csv(TEST_TABLE)

    transactions = _load_transactions()
    counts = leaky_counts(transactions)

    train_with_leak = _add_leaky_feature(train, counts)
    test_with_leak = _add_leaky_feature(test, counts)

    # Baseline: only approved historical features.
    clean_features = list(FEATURES)

    # Experiment: approved features plus the leaky feature.
    leaky_features = [*clean_features, LEAKY]

    auc_clean = _evaluate(
        train_with_leak,
        test_with_leak,
        clean_features,
    )

    auc_leaky = _evaluate(
        train_with_leak,
        test_with_leak,
        leaky_features,
    )

    report = {
        "test_auc_clean": auc_clean,
        "test_auc_with_leaky_feature": auc_leaky,
        "auc_difference": auc_leaky - auc_clean,
        "leaky_feature": LEAKY,
        "leaky_feature_saved_to_production_tables": False,
        "production_features": clean_features,
    }

    REPORTS_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    report_path = REPORTS_DIR / "leakage.json"

    report_path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print("N3.2 leakage demonstration completed")
    print(f"Clean test AUC: {auc_clean:.4f}")
    print(f"Leaky test AUC: {auc_leaky:.4f}")
    print(f"AUC difference: {auc_leaky - auc_clean:.4f}")
    print(f"Report saved: {report_path}")

    return report


if __name__ == "__main__":
    run_demo()

