# scripts/02_ingest_and_harmonise.py
from pathlib import Path
import pandas as pd
import numpy as np
import re

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"

def clean_suburb(s: str) -> str:
    return re.sub(r"\s+", " ", str(s).strip()).title()

def combine_state_rents():
    frames = []
    for fn in ["nsw_rental_quarterly_median.csv", "vic_rental_quarterly_median.csv"]:
        p = RAW / fn
        if p.exists():
            df = pd.read_csv(p)
            # enforce schema & clean
            for col in ["suburb","state","date","median_weekly_rent"]:
                if col not in df.columns:
                    df[col] = np.nan
            df["suburb"] = df["suburb"].apply(clean_suburb)
            df["state"] = df["state"].fillna("NA")
            df["date"] = df["date"].astype(str).str[:7]
            df["median_weekly_rent"] = pd.to_numeric(df["median_weekly_rent"], errors="coerce")
            # keep only expected columns
            df = df[["suburb","state","date","median_weekly_rent"]]
            frames.append(df)
    if not frames:
        raise SystemExit("No state rent CSVs found in data/raw/. Run the downloader first.")
    all_rent = pd.concat(frames, ignore_index=True)
    # create median_price column as NaN (no free suburb price source in this script)
    all_rent["median_price"] = np.nan
    # vacancy_rate not available from these sources → NaN (your metric handles it)
    all_rent["vacancy_rate"] = np.nan
    # final ordering
    all_rent = all_rent[["suburb","state","date","median_weekly_rent","median_price","vacancy_rate"]]
    out = RAW / "rental_yield_history.csv"
    all_rent.to_csv(out, index=False)
    print("Wrote:", out, "rows:", len(all_rent))

if __name__ == "__main__":
    combine_state_rents()
