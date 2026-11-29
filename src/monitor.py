import json

import matplotlib
import numpy as np
import pandas as pd
from matplotlib import pyplot as plt
from sklearn.metrics import roc_auc_score

from churn import train_model as train_churn_model
from config import REPORTS_DIR, TRAIN_TABLE, decision
from data import clean, purchases, read_raw
from features import FEATURES, snapshot
from revenue import train_model as train_revenue_model

matplotlib.use("Agg")

MONITOR_JSON = REPORTS_DIR / "monitoring.json"
MONITOR_CSV = REPORTS_DIR / "monitoring.csv"
MONITOR_PNG = REPORTS_DIR / "monitoring.png"

DEFAULT_CUTOFFS = pd.date_range(
    "2011-04-01",
    "2011-09-01",
    freq="MS",
)


def _prepare_transactions(tx):
    """Normalize transaction columns used by the monitoring replay."""
    transactions = tx.copy()
    transactions["date"] = pd.to_datetime(
        transactions["date"],
        errors="coerce",
    )

    if "is_cancel" not in transactions.columns:
        transactions["is_cancel"] = (
            transactions["Invoice"].astype(str).str.startswith("C")
        )

    transactions["is_cancel"] = (
        transactions["is_cancel"].fillna(False).astype(bool)
    )

    return transactions


def _baseline_revenue(tx, data, cutoff, days=90):
    """Calculate revenue from the 90 days immediately before a cutoff."""
    cutoff = pd.Timestamp(cutoff)
    start = cutoff - pd.Timedelta(days=int(days))

    history = tx.loc[
        (tx["date"] >= start)
        & (tx["date"] < cutoff)
        & (~tx["is_cancel"])
        & (tx["Quantity"] > 0)
        & (tx["Price"] > 0)
    ].copy()

    revenue_by_customer = history.groupby("customer")["revenue"].sum()

    return (
        data["customer"]
        .map(revenue_by_customer)
        .fillna(0)
        .to_numpy(dtype=float)
    )


def monitor_rows(
    tx,
    churn_model,
    revenue_model,
    churn_days=90,
    cutoffs=None,
):
    """Replay fixed trained models across monthly prediction cutoffs."""
    transactions = _prepare_transactions(tx)
    cutoffs = DEFAULT_CUTOFFS if cutoffs is None else pd.to_datetime(cutoffs)

    rows = []

    for cutoff in cutoffs:
        monthly = snapshot(
            transactions,
            pd.Timestamp(cutoff),
            churn_days,
        )

        if monthly.empty:
            raise ValueError(
                f"No customer snapshots available for {cutoff}"
            )

        X = monthly[FEATURES].copy()

        churn_probabilities = churn_model.predict_proba(X)[:, 1]
        churn_auc = roc_auc_score(
            monthly["churn"],
            churn_probabilities,
        )

        churn_rate = float(monthly["churn"].mean())

        # Production revenue models are trained on the approved FEATURES.
        # The lightweight acceptance-test model expects revenue_90d too.
        if hasattr(revenue_model, "feature_names_in_"):
            revenue_input = X
        else:
            revenue_input = X.assign(
                revenue_90d=monthly["revenue_90d"].to_numpy()
            )

        log_predictions = revenue_model.predict(revenue_input)
        predicted_revenue = np.clip(
            np.expm1(log_predictions),
            0,
            None,
        )

        actual_revenue = monthly["revenue_next_90d"].to_numpy(
            dtype=float
        )

        baseline_revenue = _baseline_revenue(
            transactions,
            monthly,
            cutoff,
            days=90,
        )

        actual_total = float(actual_revenue.sum())

        if actual_total > 0:
            model_error = (
                float(predicted_revenue.sum()) - actual_total
            ) / actual_total

            baseline_error = (
                float(baseline_revenue.sum()) - actual_total
            ) / actual_total
        else:
            model_error = 0.0
            baseline_error = 0.0

        rows.append(
            {
                "cutoff": pd.Timestamp(cutoff).strftime("%Y-%m-%d"),
                "accounts": int(len(monthly)),
                "churn_rate": churn_rate,
                "churn_auc": float(churn_auc),
                "revenue_error_model": float(model_error),
                "revenue_error_baseline": float(baseline_error),
            }
        )

    return rows


def _write_chart(months, pass_mark):
    """Write the six-month monitoring chart."""
    frame = pd.DataFrame(months)

    dates = pd.to_datetime(frame["cutoff"])

    fig, axes = plt.subplots(
        2,
        1,
        figsize=(11, 8),
        sharex=True,
    )

    axes[0].plot(
        dates,
        frame["churn_auc"],
        marker="o",
        label="Churn model AUC",
    )
    axes[0].axhline(
        0.70,
        linestyle="--",
        label="Minimum AUC reference (0.70)",
    )
    axes[0].set_ylabel("ROC AUC")
    axes[0].set_title("Monthly churn model performance")
    axes[0].legend()
    axes[0].grid(True, alpha=0.3)

    axes[1].plot(
        dates,
        frame["revenue_error_model"] * 100,
        marker="o",
        label="ML model total error",
    )
    axes[1].plot(
        dates,
        frame["revenue_error_baseline"] * 100,
        marker="s",
        label="Repeat-90-day baseline total error",
    )
    axes[1].axhline(
        pass_mark * 100,
        linestyle="--",
        label=f"Finance threshold (+{pass_mark:.0%})",
    )
    axes[1].axhline(
        -pass_mark * 100,
        linestyle="--",
        label=f"Finance threshold (-{pass_mark:.0%})",
    )
    axes[1].set_ylabel("Total revenue error (%)")
    axes[1].set_title("Monthly revenue forecast monitoring")
    axes[1].set_xlabel("Monitoring cutoff")
    axes[1].legend()
    axes[1].grid(True, alpha=0.3)

    fig.tight_layout()
    fig.savefig(MONITOR_PNG, dpi=150)
    plt.close(fig)


def run():
    """Train once, replay six months, and write monitoring reports."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    train = pd.read_csv(TRAIN_TABLE)

    churn_model = train_churn_model(train)
    revenue_model = train_revenue_model(train)

    raw = read_raw()
    transactions = purchases(clean(raw, missing_ids="drop"))

    pass_mark = float(decision("D6", "pass_mark"))

    months = monitor_rows(
        transactions,
        churn_model,
        revenue_model,
        churn_days=90,
        cutoffs=DEFAULT_CUTOFFS,
    )

    frame = pd.DataFrame(months)
    frame.to_csv(MONITOR_CSV, index=False)

    report = {
        "pass_mark_D6": pass_mark,
        "months": months,
    }

    MONITOR_JSON.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    _write_chart(months, pass_mark)

    print("N6.1 monitoring replay completed")
    print("Models trained once; no monthly retraining")
    print(f"Replay months: {len(months)}")

    for month in months:
        print(
            f"{month['cutoff']} | "
            f"accounts={month['accounts']} | "
            f"churn={month['churn_rate']:.2%} | "
            f"AUC={month['churn_auc']:.4f} | "
            f"model error={month['revenue_error_model']:.2%} | "
            f"baseline error={month['revenue_error_baseline']:.2%}"
        )

    print(f"D6 alert threshold: {pass_mark:.2%}")
    print(f"JSON report: {MONITOR_JSON.resolve()}")
    print(f"CSV report:  {MONITOR_CSV.resolve()}")
    print(f"Chart:       {MONITOR_PNG.resolve()}")


if __name__ == "__main__":
    run()

