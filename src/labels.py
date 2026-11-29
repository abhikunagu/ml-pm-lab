"""Customer churn labels across different observation windows."""

import pandas as pd


def churn_by_window(
    tx: pd.DataFrame,
    as_of: pd.Timestamp,
    windows=(30, 60, 90, 180),
) -> dict:
    """Calculate churn share for active customers over future windows."""

    as_of = pd.Timestamp(as_of)

    # Exclude cancelled transactions.
    purchases = tx.loc[~tx["is_cancel"]].copy()

    # Use transactions up to the observation date to identify
    # customers who were active in the preceding 180 days.
    history = purchases[
        (purchases["date"] <= as_of)
        & (purchases["date"] >= as_of - pd.Timedelta(days=180))
    ]

    active_customers = set(history["customer"].dropna())
    active_accounts = len(active_customers)

    churn_share = {}

    for window in windows:
        future_end = as_of + pd.Timedelta(days=window)

        future_purchases = purchases[
            (purchases["date"] > as_of)
            & (purchases["date"] <= future_end)
            & (purchases["customer"].isin(active_customers))
        ]

        retained_customers = set(
            future_purchases["customer"].dropna()
        )

        churned = active_accounts - len(retained_customers)

        churn_share[str(window)] = (
            churned / active_accounts if active_accounts else 0.0
        )

    return {
        "active_accounts": active_accounts,
        "churn_share": churn_share,
    }
