"""Generate a JSON profile of the raw retail dataset."""

from __future__ import annotations

import json

from config import REPORTS_DIR
from data import read_raw
from download import download_dataset


def profile(df):
    """Summarize the raw transaction dataset."""
    invoice = df["Invoice"].astype(str)
    dates = df["InvoiceDate"]

    missing_ids = df["Customer ID"].isna()
    cancelled = invoice.str.upper().str.startswith("C")

    valid_dates = dates.dropna()

    return {
        "rows": int(len(df)),
        "customers": int(df["Customer ID"].nunique()),
        "share_missing_customer_id": float(missing_ids.mean()),
        "share_cancelled_rows": float(cancelled.mean()),
        "date_min": valid_dates.min().strftime("%Y-%m-%d"),
        "date_max": valid_dates.max().strftime("%Y-%m-%d"),
        "countries": int(df["Country"].nunique()),
        "cancelled_rows": int(cancelled.sum()),
        "missing_customer_id_rows": int(missing_ids.sum()),
    }


def main():
    """Download data, profile it and save the report."""
    download_dataset()

    df = read_raw()
    result = profile(df)

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    report_path = REPORTS_DIR / "profile.json"
    report_path.write_text(
        json.dumps(result, indent=4),
        encoding="utf-8",
    )

    print("\nDATA PROFILE")
    print("--------------------")
    for key, value in result.items():
        print(f"{key}: {value}")

    print("\nSaved report:", report_path)


if __name__ == "__main__":
    main()
