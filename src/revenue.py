"""N5.1/D6.1: Revenue forecasting and finance-source selection."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error

from config import (
    PROCESSED_DIR,
    RAW_CSV,
    REPORTS_DIR,
    SEED,
    TEST_TABLE,
    TRAIN_TABLE,
    decision,
)
from data import clean, purchases, read_raw
from features import FEATURES

REPORT = REPORTS_DIR / "revenue.json"
FINANCE_REPORT = REPORTS_DIR / "finance_forecast.json"
MODEL_PATH = PROCESSED_DIR / "revenue_model_predictions.csv"


def train_model(
    train: pd.DataFrame | None = None,
) -> HistGradientBoostingRegressor:
    """Train a revenue regressor on the log-transformed target."""

    if train is None:
        train = pd.read_csv(TRAIN_TABLE)

    model = HistGradientBoostingRegressor(
        random_state=SEED,
        max_iter=150,
        learning_rate=0.08,
        max_leaf_nodes=15,
        min_samples_leaf=30,
        l2_regularization=1.0,
    )

    model.fit(
        train[FEATURES],
        np.log1p(train["revenue_next_90d"].clip(lower=0)),
    )

    return model


def predict(
    model: HistGradientBoostingRegressor,
    data: pd.DataFrame,
) -> np.ndarray:
    """Predict revenue and reverse the log transformation."""

    log_predictions = model.predict(data[FEATURES])

    return np.maximum(np.expm1(log_predictions), 0.0)


def total_error(
    predicted_total: float,
    actual_total: float,
) -> float:
    """Calculate relative forecast error against actual total."""

    if actual_total == 0:
        raise ValueError("Actual total must be greater than zero.")

    return float(
        (predicted_total - actual_total) / actual_total
    )


def finance_source(
    model_error: float,
    baseline_error: float,
    pass_mark: float,
) -> str:
    """Select the finance source using the total-error pass mark."""

    if abs(model_error) <= pass_mark:
        return "model"

    if abs(baseline_error) <= pass_mark:
        return "baseline"

    return "none"


def _historical_90d_baseline(
    data: pd.DataFrame,
) -> pd.Series:
    """Calculate revenue during the 90 days before each cutoff."""

    raw = read_raw(RAW_CSV)
    cleaned = clean(raw, missing_ids="drop")
    tx = purchases(cleaned)

    tx["date"] = pd.to_datetime(tx["date"])

    results = []

    for cutoff_value in data["cutoff"].unique():
        cutoff = pd.Timestamp(cutoff_value)
        start = cutoff - pd.Timedelta(days=90)

        window = tx.loc[
            (tx["date"] >= start)
            & (tx["date"] < cutoff)
        ]

        revenue_by_customer = (
            window.groupby("customer")["revenue"].sum()
        )

        cutoff_rows = data.loc[
            data["cutoff"] == cutoff_value
        ]

        for customer in cutoff_rows["customer"]:
            results.append(
                {
                    "customer": customer,
                    "cutoff": cutoff_value,
                    "baseline_revenue": float(
                        revenue_by_customer.get(customer, 0.0)
                    ),
                }
            )

    baseline = pd.DataFrame(results)

    return baseline["baseline_revenue"]


def run() -> dict:
    """Train, evaluate, save predictions and generate finance reports."""

    train = pd.read_csv(TRAIN_TABLE)
    test = pd.read_csv(TEST_TABLE)

    model = train_model(train)

    actual = test["revenue_next_90d"].clip(lower=0).to_numpy()
    model_predictions = predict(model, test)

    baseline_predictions = (
        _historical_90d_baseline(test).to_numpy()
    )

    zero_predictions = np.zeros(len(test))

    # Account-level errors.
    mae_model = mean_absolute_error(
        actual,
        model_predictions,
    )

    mae_baseline = mean_absolute_error(
        actual,
        baseline_predictions,
    )

    mae_zero = mean_absolute_error(
        actual,
        zero_predictions,
    )

    # Aggregate forecast errors.
    model_total = float(model_predictions.sum())
    baseline_total = float(baseline_predictions.sum())
    actual_total = float(actual.sum())

    model_error = total_error(
        model_total,
        actual_total,
    )

    baseline_error = total_error(
        baseline_total,
        actual_total,
    )

    zero_actual_share = float(
        np.mean(actual == 0)
    )

    # Read the actual Finance decision from product.toml.
    metric_d6 = decision("D6")
    pass_mark = float(
        decision("D6", "pass_mark")
    )

    source = finance_source(
        model_error,
        baseline_error,
        pass_mark,
    )

    # Customer-level prediction output.
    predictions = test[
        ["customer", "cutoff", "revenue_next_90d"]
    ].copy()

    predictions["model_prediction"] = model_predictions
    predictions["baseline_prediction"] = baseline_predictions
    predictions["zero_prediction"] = zero_predictions

    PROCESSED_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    REPORTS_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    predictions.to_csv(
        MODEL_PATH,
        index=False,
    )

    # N5.1 report.
    report = {
        "mae_model": float(mae_model),
        "mae_baseline": float(mae_baseline),
        "mae_zero": float(mae_zero),
        "model_total": model_total,
        "baseline_total": baseline_total,
        "actual_total": actual_total,
        "model_total_error": model_error,
        "baseline_total_error": baseline_error,
        "share_accounts_zero_actual": zero_actual_share,
        "finance_source": source,
        "pass_mark": pass_mark,
        "test_accounts": int(len(test)),
    }

    REPORT.write_text(
        json.dumps(report, indent=2) + "\n",
        encoding="utf-8",
    )

    # D6.1 finance forecast report.
    finance_report = {
        "metric_D6": metric_d6,
        "pass_mark_D6": pass_mark,
        "model_total_error": model_error,
        "baseline_total_error": baseline_error,
        "source": source,
    }

    FINANCE_REPORT.write_text(
        json.dumps(finance_report, indent=2) + "\n",
        encoding="utf-8",
    )

    print("N5.1/D6.1 revenue forecast completed")
    print(f"Model MAE:             {mae_model:,.2f}")
    print(f"Repeat-90d MAE:        {mae_baseline:,.2f}")
    print(f"Zero baseline MAE:     {mae_zero:,.2f}")
    print(f"Model total error:     {model_error:.4f}")
    print(f"Baseline total error:  {baseline_error:.4f}")
    print(f"Zero actual accounts:  {zero_actual_share:.2%}")
    print(f"D6 metric:             {metric_d6}")
    print(f"D6 pass mark:          {pass_mark:.2%}")
    print(f"Finance source:        {source}")
    print(f"Revenue report:        {REPORT}")
    print(f"Finance report:        {FINANCE_REPORT}")
    print(f"Predictions:           {MODEL_PATH}")

    return report


if __name__ == "__main__":
    run()

