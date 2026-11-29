"""Read and clean Online Retail II transactions."""

from __future__ import annotations

import pandas as pd

from config import RAW_CSV


def read_raw(path=RAW_CSV) -> pd.DataFrame:
    """Read the downloaded CSV and parse transaction dates."""
    if not path.exists():
        raise FileNotFoundError(
            f"Dataset not found: {path}. Run src/download.py first."
        )

    df = pd.read_csv(path, low_memory=False)
    df["InvoiceDate"] = pd.to_datetime(
        df["InvoiceDate"], errors="coerce"
    )
    return df


def clean(
    df: pd.DataFrame,
    missing_ids: str = "drop",
) -> pd.DataFrame:
    """Normalize columns, flag cancellations and calculate revenue."""
    if missing_ids != "drop":
        raise ValueError("only 'drop' is supported for missing_ids.")

    result = df.copy()

    result["Customer ID"] = pd.to_numeric(
        result["Customer ID"], errors="coerce"
    )

    result = result.dropna(subset=["Customer ID"]).copy()
    result["customer"] = result["Customer ID"].astype("int64")

    result["date"] = pd.to_datetime(
        result["InvoiceDate"], errors="coerce"
    )

    result["is_cancel"] = (
        result["Invoice"].astype(str).str.upper().str.startswith("C")
    )

    result["Quantity"] = pd.to_numeric(
        result["Quantity"], errors="coerce"
    )
    result["Price"] = pd.to_numeric(
        result["Price"], errors="coerce"
    )

    result["revenue"] = result["Quantity"] * result["Price"]

    return result.reset_index(drop=True)


def purchases(df: pd.DataFrame) -> pd.DataFrame:
    """Return valid, non-cancelled purchase rows."""
    return df.loc[
        (~df["is_cancel"])
        & (df["Quantity"] > 0)
        & (df["Price"] > 0)
    ].copy()
