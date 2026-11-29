"""Build the N2.1 churn-window report."""

import json

import pandas as pd

from config import REPORTS_DIR, decision
from data import clean, purchases, read_raw
from labels import churn_by_window


def main():
    # Read the original dataset.
    raw = read_raw()

    # Apply the D1 product decision.
    cleaned = clean(raw, missing_ids=decision("D1", "choice"))

    # Keep valid customer purchases.
    tx = purchases(cleaned)

    # Calculate churn using the required observation date.
    report = churn_by_window(
        tx,
        as_of=pd.Timestamp("2011-03-01"),
        windows=(30, 60, 90, 180),
    )

    # Create the reports directory if necessary.
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    # Save the report.
    output = REPORTS_DIR / "labels.json"
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print("N2.1 churn-window report generated")
    print(f"Active customers: {report['active_accounts']}")
    print("Churn share by window:")

    for window, share in report["churn_share"].items():
        print(f"{window} days: {share:.4f}")

    print(f"Report saved to: {output}")


if __name__ == "__main__":
    main()
