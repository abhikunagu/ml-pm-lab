"""Compare customer rankings for a fixed-capacity churn intervention list."""

from __future__ import annotations

import json

import pandas as pd
from sklearn.metrics import roc_auc_score

from config import PROCESSED_DIR, REPORTS_DIR, decision

RANKING_METHODS = (
    "probability",
    "revenue_at_risk",
    "rule_then_revenue",
)

CALL_LIST = REPORTS_DIR / "call_list.csv"


def _columns(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize fixture and production column names."""
    data = df.copy()

    aliases = {
        "p_churn": "churn_probability",
        "revenue_90d": "historical_revenue",
        "total_revenue": "historical_revenue",
        "revenue_next_90d": "actual_revenue_90d",
    }

    for source, target in aliases.items():
        if source in data.columns and target not in data.columns:
            data[target] = data[source]

    if "actual_revenue_90d" not in data.columns:
        if "revenue_90d" in data.columns:
            data["actual_revenue_90d"] = data["revenue_90d"]
        else:
            data["actual_revenue_90d"] = 0.0

    if "historical_revenue" not in data.columns:
        data["historical_revenue"] = data["actual_revenue_90d"]

    if "churn_probability" not in data.columns:
        raise ValueError("Missing churn probability column.")

    return data


def rank(df: pd.DataFrame, method: str) -> pd.DataFrame:
    """Return customers ordered by one of the three ranking strategies."""
    data = _columns(df)

    if method == "probability":
        data = data.sort_values(
            "churn_probability",
            ascending=False,
            kind="stable",
        )

    elif method == "revenue_at_risk":
        data["estimated_revenue_at_risk"] = (
            data["churn_probability"] * data["historical_revenue"]
        )
        data = data.sort_values(
            "estimated_revenue_at_risk",
            ascending=False,
            kind="stable",
        )

    elif method == "rule_then_revenue":
        if "rule_60d" in data.columns:
            data["rule_flag"] = data["rule_60d"].astype(bool)
        elif "recency_days" in data.columns:
            data["rule_flag"] = data["recency_days"] >= 60
        else:
            raise ValueError(
                "Missing rule_60d or recency_days column."
            )

        data = data.sort_values(
            [
                "rule_flag",
                "historical_revenue",
                "churn_probability",
            ],
            ascending=[False, False, False],
            kind="stable",
        )

    else:
        raise ValueError(f"Unknown ranking method: {method}")

    return data.reset_index(drop=True)


def top_k_report(
    df: pd.DataFrame,
    method: str,
    k: int = 200,
) -> dict:
    """Calculate precision, recall and historical churner revenue coverage."""
    data = _columns(df)
    ordered = rank(data, method)
    selected = ordered.head(k)

    churners_in_list = int(selected["churn"].sum())
    total_churners = int(data["churn"].sum())

    churner_revenue_in_list = float(
        selected.loc[
            selected["churn"] == 1,
            "historical_revenue",
        ].sum()
    )

    all_churner_revenue = float(
        data.loc[
            data["churn"] == 1,
            "historical_revenue",
        ].sum()
    )

    precision = (
        churners_in_list / len(selected)
        if len(selected)
        else 0.0
    )

    recall = (
        churners_in_list / total_churners
        if total_churners
        else 0.0
    )

    revenue_share = (
        churner_revenue_in_list / all_churner_revenue
        if all_churner_revenue
        else 0.0
    )

    return {
        "churners_in_list": churners_in_list,
        "precision_at_k": round(precision, 4),
        "recall": round(recall, 4),
        "churner_recent_revenue_in_list": round(
            churner_revenue_in_list,
            2,
        ),
        "share_of_all_churner_recent_revenue": round(
            revenue_share,
            4,
        ),
    }


def _auc_for_slice(data: pd.DataFrame) -> dict:
    """Calculate model AUC for a customer slice."""
    accounts = len(data)

    if accounts == 0 or data["churn"].nunique() < 2:
        auc = None
    else:
        auc = round(
            float(
                roc_auc_score(
                    data["churn"],
                    data["churn_probability"],
                )
            ),
            4,
        )

    return {
        "accounts": accounts,
        "auc": auc,
    }


def slice_auc(df: pd.DataFrame) -> dict:
    """Report model AUC for country and historical-revenue segments."""
    data = _columns(df)

    if "is_uk" not in data.columns:
        raise ValueError("Missing is_uk column.")

    if "total_revenue" not in data.columns:
        raise ValueError("Missing total_revenue column.")

    median_revenue = float(data["total_revenue"].median())

    return {
        "uk": _auc_for_slice(data[data["is_uk"] == 1]),
        "other_countries": _auc_for_slice(
            data[data["is_uk"] == 0]
        ),
        "small_accounts": _auc_for_slice(
            data[data["total_revenue"] <= median_revenue]
        ),
        "large_accounts": _auc_for_slice(
            data[data["total_revenue"] > median_revenue]
        ),
    }


def main() -> None:
    """Generate ranking comparisons and the final D5-selected call list."""
    k = int(decision("D0", "calls_per_month"))

    selected_ranking = decision("D5")

    if selected_ranking not in RANKING_METHODS:
        raise ValueError(
            f"Invalid D5 ranking: {selected_ranking}. "
            f"Choose one of {RANKING_METHODS}"
        )

    scored_path = PROCESSED_DIR / "scored_test.csv"
    data = pd.read_csv(scored_path)

    # Compare all three ranking strategies.
    top_k = {
        method: top_k_report(data, method, k=k)
        for method in RANKING_METHODS
    }

    report = {
        "k": k,
        "ranking_D5": selected_ranking,
        "top_k": top_k,
        "slices": slice_auc(data),
    }

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    report_path = REPORTS_DIR / "call_list.json"
    report_path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    # Generate only the final customer list selected by D5.
    selected = rank(data, selected_ranking).head(k).copy()

    selected.insert(
        0,
        "rank",
        range(1, len(selected) + 1),
    )
    selected.insert(
        0,
        "ranking",
        selected_ranking,
    )

    CALL_LIST.parent.mkdir(parents=True, exist_ok=True)
    selected.to_csv(CALL_LIST, index=False)

    print(f"N4.2 call-list analysis completed (capacity={k})")

    for method, metrics in top_k.items():
        print(
            f"{method:20s} "
            f"precision={metrics['precision_at_k']:.4f} "
            f"recall={metrics['recall']:.4f} "
            f"revenue_covered="
            f"{metrics['share_of_all_churner_recent_revenue']:.4f}"
        )

    print(f"\nSelected ranking: {selected_ranking}")
    print(f"Selected customers: {len(selected)}")

    print("\nSlice AUC:")
    for name, metrics in report["slices"].items():
        print(
            f"{name:20s} "
            f"accounts={metrics['accounts']} "
            f"auc={metrics['auc']}"
        )

    print(f"\nJSON report: {report_path}")
    print(f"Final call-list CSV: {CALL_LIST}")


if __name__ == "__main__":
    main()

