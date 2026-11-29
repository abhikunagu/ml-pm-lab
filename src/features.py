
"""N3.1: Customer features, targets and chronological time split."""

from __future__ import annotations

import pandas as pd

from config import TEST_TABLE, TRAIN_TABLE, decision

FEATURES = [
    "recency_days",
    "n_orders",
    "total_revenue",
    "n_returns",
    "is_uk",
    "n_items",
    "avg_order_value",
    "n_unique_products",
    "n_active_days",
    "customer_tenure_days",
]

TRAIN_CUTOFFS = pd.date_range(
    start="2010-03-01",
    end="2010-11-01",
    freq="MS",
)

TEST_CUTOFF = pd.Timestamp("2011-03-01")
LOOKBACK_DAYS = 180


def _prepare_transactions(tx: pd.DataFrame) -> pd.DataFrame:
    """Prepare transaction dates and cancellation flags."""
    data = tx.copy()
    data["date"] = pd.to_datetime(data["date"])

    if "is_cancel" not in data.columns:
        data["is_cancel"] = (
            data["Invoice"].astype(str).str.startswith("C")
        )

    data["is_cancel"] = (
        data["is_cancel"].fillna(False).astype(bool)
    )

    return data


def snapshot(
    tx: pd.DataFrame,
    cutoff: pd.Timestamp,
    churn_days: int = 90,
) -> pd.DataFrame:
    """Build customer features using past data and targets using future data."""

    if churn_days <= 0:
        raise ValueError("churn_days must be greater than zero")

    data = _prepare_transactions(tx)
    cutoff = pd.Timestamp(cutoff)

    # Valid purchases only.
    purchases = data.loc[
        (~data["is_cancel"])
        & (data["Quantity"] > 0)
        & (data["Price"] >= 0)
    ].copy()

    # Cancellation records are used only for the return feature.
    returns = data.loc[data["is_cancel"]].copy()

    # Historical lookback: strictly before the cutoff.
    history_start = cutoff - pd.Timedelta(
        LOOKBACK_DAYS, unit="D"
    )

    history = purchases.loc[
        (purchases["date"] < cutoff)
        & (purchases["date"] >= history_start)
    ].copy()

    customers = sorted(
        history["customer"].dropna().unique()
    )

    if not customers:
        return pd.DataFrame(
            columns=[
                "customer",
                *FEATURES,
                "revenue_next_90d",
                "revenue_90d",
                "churn",
            ]
        )

    # ---------------------------------------------------------
    # Aggregate historical information once per customer.
    # ---------------------------------------------------------

    historical_returns = returns.loc[
        (returns["date"] < cutoff)
        & (returns["date"] >= history_start)
        & (returns["customer"].isin(customers))
    ]

    history_by_customer = {
        customer: group
        for customer, group in history.groupby(
            "customer", sort=False
        )
    }

    returns_by_customer = (
        historical_returns.groupby("customer")["Invoice"]
        .nunique()
        .to_dict()
    )

    # ---------------------------------------------------------
    # Calculate future targets once, outside the customer loop.
    # ---------------------------------------------------------

    future_end = cutoff + pd.Timedelta(90, unit="D")
    churn_end = cutoff + pd.Timedelta(
        churn_days, unit="D"
    )

    future_purchases = purchases.loc[
        (purchases["date"] > cutoff)
        & (purchases["date"] <= future_end)
    ]

    future_revenue_by_customer = (
        future_purchases.groupby("customer")["revenue"]
        .sum()
        .to_dict()
    )

    churn_window_purchases = purchases.loc[
        (purchases["date"] > cutoff)
        & (purchases["date"] <= churn_end)
    ]

    customers_with_future_purchase = set(
        churn_window_purchases["customer"]
        .dropna()
        .unique()
    )

    # ---------------------------------------------------------
    # Build one feature/target row per customer.
    # ---------------------------------------------------------

    rows = []

    for customer in customers:
        customer_history = history_by_customer[customer]

        last_purchase = customer_history["date"].max()
        first_purchase = customer_history["date"].min()

        n_orders = customer_history["Invoice"].nunique()

        total_revenue = float(
            customer_history["revenue"].sum()
        )

        n_items = int(
            customer_history["Quantity"].sum()
        )

        avg_order_value = (
            total_revenue / n_orders
            if n_orders
            else 0.0
        )

        n_unique_products = (
            customer_history["StockCode"].nunique()
        )

        n_active_days = (
            customer_history["date"]
            .dt.normalize()
            .nunique()
        )

        latest_country = (
            customer_history.sort_values("date")
            .iloc[-1]["Country"]
        )

        revenue_next_90d = float(
            future_revenue_by_customer.get(customer, 0.0)
        )

        churn = int(
            customer not in customers_with_future_purchase
        )

        rows.append(
            {
                "customer": customer,
                "recency_days": (
                    cutoff - last_purchase
                ).days,
                "n_orders": int(n_orders),
                "total_revenue": total_revenue,
                "n_returns": int(
                    returns_by_customer.get(customer, 0)
                ),
                "is_uk": int(
                    latest_country == "United Kingdom"
                ),
                "n_items": n_items,
                "avg_order_value": avg_order_value,
                "n_unique_products": int(
                    n_unique_products
                ),
                "n_active_days": int(n_active_days),
                "customer_tenure_days": (
                    last_purchase - first_purchase
                ).days,
                "revenue_next_90d": revenue_next_90d,
                # Alias retained for compatibility with tests.
                "revenue_90d": revenue_next_90d,
                "churn": churn,
            }
        )

    return (
        pd.DataFrame(rows)
        .sort_values("customer")
        .reset_index(drop=True)
    )


def build_tables(
    tx: pd.DataFrame | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Build and save chronological training and test datasets."""

    if tx is None:
        from data import clean, purchases, read_raw

        raw = read_raw()

        cleaned = clean(
            raw,
            missing_ids=decision("D1", "choice"),
        )

        tx = purchases(cleaned)

    churn_days = int(decision("D2", "choice"))

    train_frames = []

    for cutoff in TRAIN_CUTOFFS:
        frame = snapshot(
            tx,
            cutoff,
            churn_days=churn_days,
        )

        frame.insert(
            1,
            "cutoff",
            cutoff.date().isoformat(),
        )

        train_frames.append(frame)

    train = pd.concat(
        train_frames,
        ignore_index=True,
    )

    test = snapshot(
        tx,
        TEST_CUTOFF,
        churn_days=churn_days,
    )

    test.insert(
        1,
        "cutoff",
        TEST_CUTOFF.date().isoformat(),
    )

    columns = [
        "customer",
        "cutoff",
        *FEATURES,
        "revenue_next_90d",
        "churn",
    ]

    train = train[columns]
    test = test[columns]

    TRAIN_TABLE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    train.to_csv(
        TRAIN_TABLE,
        index=False,
    )

    test.to_csv(
        TEST_TABLE,
        index=False,
    )

    print("N3.1 feature tables generated")
    print(f"Training rows: {len(train)}")
    print(f"Testing rows: {len(test)}")
    print(f"Training cut-offs: {len(TRAIN_CUTOFFS)}")
    print(f"Churn window: {churn_days} days")
    print(f"Training output: {TRAIN_TABLE}")
    print(f"Testing output: {TEST_TABLE}")

    return train, test


if __name__ == "__main__":
    build_tables()

