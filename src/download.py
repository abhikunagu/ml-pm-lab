"""Download and combine the UCI Online Retail II workbook."""

from __future__ import annotations

import hashlib
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

from config import RAW_CSV, RAW_DIR

DATA_URL = (
    "https://archive.ics.uci.edu/static/public/502/"
    "online+retail+ii.zip"
)

RAW_XLSX = RAW_DIR / "online_retail_II.xlsx"
RAW_ZIP = RAW_DIR / "online_retail_II.zip"


def sha256_file(path: Path) -> str:
    """Return the SHA-256 checksum of a file."""
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def combine_sheets(sheets: list[pd.DataFrame]) -> pd.DataFrame:
    """
    Combine Online Retail II sheets.

    Keep every row from the first sheet.
    Exclude invoices already present in the first sheet
    from the second sheet.
    """
    if len(sheets) != 2:
        raise ValueError(
            f"Expected 2 sheets, received {len(sheets)}"
        )

    first = sheets[0].copy()
    second = sheets[1].copy()

    existing_invoices = set(first["Invoice"].dropna())

    second_filtered = second[
        second["Invoice"].isna()
        | ~second["Invoice"].isin(existing_invoices)
    ]

    combined = pd.concat(
        [first, second_filtered],
        ignore_index=True
    )

    return combined.reset_index(drop=True)


def download_dataset() -> Path:
    """Download, combine and cache the retail dataset."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    if RAW_CSV.exists():
        print("Using cached CSV:", RAW_CSV)
        print("SHA-256:", sha256_file(RAW_CSV))
        return RAW_CSV

    if not RAW_XLSX.exists():
        if not RAW_ZIP.exists():
            print("Downloading Online Retail II from UCI...")
            request = urllib.request.Request(
                DATA_URL,
                headers={"User-Agent": "Mozilla/5.0"},
            )
            temporary_zip = RAW_ZIP.with_suffix(".zip.part")

            try:
                with urllib.request.urlopen(request, timeout=120) as response:
                    with temporary_zip.open("wb") as output:
                        while True:
                            chunk = response.read(1024 * 1024)
                            if not chunk:
                                break
                            output.write(chunk)

                temporary_zip.replace(RAW_ZIP)
            except Exception:
                temporary_zip.unlink(missing_ok=True)
                raise

        print("Extracting Excel workbook...")
        with zipfile.ZipFile(RAW_ZIP) as archive:
            workbook_name = next(
                name for name in archive.namelist()
                if name.lower().endswith(".xlsx")
            )
            RAW_XLSX.write_bytes(archive.read(workbook_name))

    print("Workbook SHA-256:", sha256_file(RAW_XLSX))
    print("Reading Excel sheets...")

    sheets = pd.read_excel(
        RAW_XLSX,
        sheet_name=None,
        engine="openpyxl",
    )

    combined = combine_sheets(list(sheets.values()))

    combined.to_csv(RAW_CSV, index=False)

    print("Combined rows:", len(combined))
    print("Saved:", RAW_CSV)
    print("CSV SHA-256:", sha256_file(RAW_CSV))

    return RAW_CSV


if __name__ == "__main__":
    download_dataset()

