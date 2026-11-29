"""N4.1: Churn classifier compared with recency and 60-day rule baselines."""

from __future__ import annotations

import json

import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import (
    precision_score,
    recall_score,
    roc_auc_score,
)

from config import (
    PROCESSED_DIR,
    REPORTS_DIR,
    SEED,
    TEST_TABLE,
    TRAIN_TABLE,
)
from features import FEATURES

SCORED_TEST = PROCESSED_DIR / "scored_test.csv"
REPORT = REPORTS_DIR / "churn.json"


def rule_flag(data: pd.DataFrame, days: int = 60) -> pd.Series:
    """Flag customers whose last purchase was at least `days` ago."""
    return data["recency_days"] >= days


def train_model(
    train: pd.DataFrame | None = None,
) -> HistGradientBoostingClassifier:
    """Train the churn classifier using only approved historical features."""
    if train is None:
        train = pd.read_csv(TRAIN_TABLE)

    model = HistGradientBoostingClassifier(
        random_state=SEED,
        max_iter=150,
        learning_rate=0.08,
        max_leaf_nodes=15,
        min_samples_leaf=30,
        l2_regularization=1.0,
    )

    model.fit(train[FEATURES], train["churn"])
    return model


def _threshold_metrics(
    actual: pd.Series,
    probabilities: pd.Series,
    threshold: float,
) -> dict:
    """Calculate classification metrics at one probability threshold."""
    predicted = probabilities >= threshold

    return {
        "precision": round(
            float(precision_score(actual, predicted, zero_division=0)),
            6,
        ),
        "recall": round(
            float(recall_score(actual, predicted, zero_division=0)),
            6,
        ),
        "flagged": int(predicted.sum()),
    }


def run() -> dict:
    """Train, evaluate, save scored customers and write the report."""
    train = pd.read_csv(TRAIN_TABLE)
    test = pd.read_csv(TEST_TABLE)

    # Guard against accidentally using identifiers, targets or future revenue.
    X_train = train[FEATURES]
    X_test = test[FEATURES]
    y_train = train["churn"].astype(int)
    y_test = test["churn"].astype(int)

    model = train_model(train)

    train_probabilities = model.predict_proba(X_train)[:, 1]
    test_probabilities = model.predict_proba(X_test)[:, 1]

    auc_train = roc_auc_score(y_train, train_probabilities)
    auc_test = roc_auc_score(y_test, test_probabilities)

    # Higher recency means a higher risk of churn.
    auc_recency = roc_auc_score(
        y_test,
        test["recency_days"],
    )

    # Baseline: flag customers inactive for at least 60 days.
    rule_predictions = rule_flag(test, days=60)

    rule_metrics = {
        "precision": round(
            float(
                precision_score(
                    y_test,
                    rule_predictions,
                    zero_division=0,
                )
            ),
            6,
        ),
        "recall": round(
            float(
                recall_score(
                    y_test,
                    rule_predictions,
                    zero_division=0,
                )
            ),
            6,
        ),
        "flagged": int(rule_predictions.sum()),
    }

    thresholds = {
        str(threshold): _threshold_metrics(
            y_test,
            pd.Series(test_probabilities, index=test.index),
            threshold,
        )
        for threshold in (0.3, 0.5, 0.7)
    }

    # Save customer-level predictions for downstream call-list work.
    scored = test.copy()
    scored["churn_probability"] = test_probabilities
    scored["recency_score"] = test["recency_days"]
    scored["rule_60d"] = rule_predictions.astype(int)

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    scored.to_csv(SCORED_TEST, index=False)

    report = {
        "auc_train": round(float(auc_train), 6),
        "auc_test": round(float(auc_test), 6),
        "auc_recency_score": round(float(auc_recency), 6),
        "test_churners": int(y_test.sum()),
        "test_accounts": int(len(test)),
        "rule": rule_metrics,
        "thresholds": thresholds,
    }

    REPORT.write_text(
        json.dumps(report, indent=2) + "\n",
        encoding="utf-8",
    )

    print("N4.1 churn model completed")
    print(f"Train AUC:          {auc_train:.4f}")
    print(f"Test AUC:           {auc_test:.4f}")
    print(f"Recency score AUC:  {auc_recency:.4f}")
    print(
        "60-day rule:       "
        f"precision={rule_metrics['precision']:.4f}, "
        f"recall={rule_metrics['recall']:.4f}, "
        f"flagged={rule_metrics['flagged']}"
    )

    for threshold, metrics in thresholds.items():
        print(
            f"Threshold {threshold}:     "
            f"precision={metrics['precision']:.4f}, "
            f"recall={metrics['recall']:.4f}, "
            f"flagged={metrics['flagged']}"
        )

    print(f"Report: {REPORT}")
    print(f"Scored test table: {SCORED_TEST}")

    return report


if __name__ == "__main__":
    run()
