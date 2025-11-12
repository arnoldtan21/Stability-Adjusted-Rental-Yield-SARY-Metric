# scripts/01_download_state_rent_data.py
import re, io, os
from pathlib import Path
import requests
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)

# --- Source files (free/state) ---
NSW_RENT_XLSX = "https://dcj.nsw.gov.au/content/dam/dcj/dcj-website/documents/about-us/families-and-communities-statistics/housing-and-rent-sales/Rent_tables_June_2025_quarter.xlsx"
# Note: VIC URL here is the landing page; some versions redirect. If it fails, download manually then place in data/raw.
VIC_RENT_XLSX = "https://www.dffh.vic.gov.au/quarterly-median-rents-local-government-area-march-quarter-2025-excel"

def download(url: str, out_path: Path, timeout=45):
    try:
        r = requests.get(url, timeout=timeout, allow_redirects=True, headers={"User-Agent":"sary-metric/1.0"})
        r.raise_for_status()
        out_path.write_bytes(r.content)
        print(f"Downloaded: {url} -> {out_path} ({len(r.content)} bytes)")
        return True
    except Exception as e:
        print(f"[WARN] Could not auto-download {url} ({e}). If needed, download manually to {out_path}.")
        return False

def read_first_matching_sheet(xlsx_path: Path) -> pd.DataFrame:
    """
    Robust reader: iterate all sheets, find a row that looks like the header
    (contains 'Suburb' or 'Locality' or 'LGA' and something like 'Median' and 'Rent'),
    then re-read the sheet using that row as header.
    Returns the first usable DataFrame found; otherwise raises ValueError.
    """
    xls = pd.ExcelFile(xlsx_path, engine="openpyxl")
    tried = []
    for name in xls.sheet_names:
        try:
            tmp = pd.read_excel(xls, sheet_name=name, header=None, engine="openpyxl")
            if tmp.empty:
                tried.append((name, "empty sheet"))
                continue

            # Find candidate header row
            header_row_idx = None
            for i in range(min(len(tmp), 30)):  # only search first 30 rows for speed
                row_vals = [str(v).strip().lower() for v in tmp.iloc[i].tolist()]
                row_str = " ".join(row_vals)
                # Heuristic: presence of "suburb" or "locality" or "lga" AND "median" and "rent"
                if (("suburb" in row_str or "locality" in row_str or "lga" in row_str) and
                    ("median" in row_str and "rent" in row_str)):
                    header_row_idx = i
                    break

            if header_row_idx is None:
                tried.append((name, "no header row match"))
                continue

            df = pd.read_excel(
                xls, sheet_name=name, header=header_row_idx, engine="openpyxl"
            )

            # drop fully empty columns
            df = df.dropna(axis=1, how="all")
            # drop fully empty rows
            df = df.dropna(axis=0, how="all")

            # quick sanity: must have at least 2 columns, some numeric 'median' column
            cols_l = {str(c).lower(): c for c in df.columns}
            has_loc = any("suburb" in c or "locality" in c or "lga" in c for c in cols_l)
            has_median_rent = any(("median" in c and "rent" in c) for c in cols_l)
            if has_loc and has_median_rent and len(df.columns) >= 2 and len(df) > 0:
                print(f"[NSW] Using sheet: {name} (header at row {header_row_idx})")
                return df

            tried.append((name, "failed sanity check"))
        except Exception as e:
            tried.append((name, f"exception: {e}"))

    raise ValueError(f"No usable sheet found. Tried: {tried}")


def nsw_to_standard(df_raw: pd.DataFrame) -> pd.DataFrame:
    """
    Convert NSW raw table into standard schema:
    suburb, state, date(YYYY-MM), median_weekly_rent, median_price(NaN), vacancy_rate(NaN)
    Accepts 'Suburb'/'Locality'/'LGA' as location and 'Median ... Rent' + a quarter/period column.
    """
    df = df_raw.copy()
    # Normalise column names dict
    cols_l = {str(c).lower().strip(): c for c in df.columns}

    # Location column
    suburb_col = None
    for key in ["suburb", "locality", "suburb/town", "sa2 name", "lga", "area"]:
        for k in cols_l:
            if key in k:
                suburb_col = cols_l[k]
                break
        if suburb_col:
            break
    if suburb_col is None:
        # fallback to first text-like column
        suburb_col = df.columns[0]

    # Median rent column
    rent_col = None
    for c in df.columns:
        cl = str(c).lower()
        if "median" in cl and "rent" in cl:
            rent_col = c
            break
    if rent_col is None:
        # fallback: last numeric column
        numeric_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
        rent_col = numeric_cols[-1] if numeric_cols else df.columns[-1]

    # Period column
    period_col = None
    for key in ["quarter", "period", "date", "year"]:
        for k in cols_l:
            if key in k:
                period_col = cols_l[k]
                break
        if period_col:
            break

    # Build output
    out = pd.DataFrame()
    out["suburb"] = df[suburb_col].astype(str).str.strip()
    out["state"] = "NSW"
    out["median_weekly_rent"] = pd.to_numeric(df[rent_col], errors="coerce")
    out["median_price"] = np.nan
    out["vacancy_rate"] = np.nan

    # Parse quarter → YYYY-MM
    def parse_quarter_to_ym(text: str) -> str | None:
        text = str(text).strip().lower()
        m = re.search(r"(20[0-9]{2})", text)
        year = m.group(1) if m else None
        if not year:
            return None
        if "march" in text or "q1" in text: return f"{year}-03"
        if "june" in text  or "q2" in text: return f"{year}-06"
        if "sept" in text or "september" in text or "q3" in text: return f"{year}-09"
        if "dec" in text or "december" in text or "q4" in text: return f"{year}-12"
        m2 = re.search(r"(20[0-9]{2})[-/](0[1-9]|1[0-2])", text)
        if m2: return f"{m2.group(1)}-{m2.group(2)}"
        return None

    if period_col:
        out["date"] = df[period_col].apply(parse_quarter_to_ym)
    else:
        out["date"] = None  # will be filled/forward-filled if needed

    # Clean rows
    out = out[out["suburb"].notna()]
    out = out[~out["suburb"].str.contains("total", case=False, na=False)]
    out = out[~out["suburb"].str.contains("median", case=False, na=False)]
    out = out.dropna(subset=["median_weekly_rent"], how="all")

    # Optional: forward-fill date if table is block-styled by quarter
    if out["date"].isna().all():
        # Try to infer one quarter from the workbook filename if needed
        out["date"] = None

    return out


def vic_to_standard(df_raw: pd.DataFrame) -> pd.DataFrame:
    cols_l = {str(c).lower(): c for c in df_raw.columns}
    suburb_col = cols_l.get("suburb") or cols_l.get("suburb/town") or list(df_raw.columns)[0]
    period_col = cols_l.get("quarter") or cols_l.get("period") or None
    rent_col = None
    for k in df_raw.columns:
        if "median" in str(k).lower() and "rent" in str(k).lower():
            rent_col = k
            break
    if rent_col is None:
        nums = [c for c in df_raw.columns if pd.api.types.is_numeric_dtype(df_raw[c])]
        rent_col = nums[-1] if nums else list(df_raw.columns)[-1]

    out = pd.DataFrame()
    out["suburb"] = df_raw[suburb_col].astype(str).str.strip()
    out["state"] = "VIC"
    out["median_weekly_rent"] = pd.to_numeric(df_raw[rent_col], errors="coerce")
    out["median_price"] = np.nan
    out["vacancy_rate"] = np.nan
    out["date"] = df_raw[period_col].astype(str).apply(parse_quarter_to_ym) if period_col else None
    out = out[out["suburb"].notna()]
    return out

def main():
    # NSW
    nsw_xlsx = RAW / "nsw_rent_tables.xlsx"
    if download(NSW_RENT_XLSX, nsw_xlsx):
        nsw_raw = read_first_matching_sheet(nsw_xlsx)
        nsw_clean = nsw_to_standard(nsw_raw)
        (RAW / "nsw_rental_quarterly_median.csv").write_text(nsw_clean.to_csv(index=False))
        print("Wrote:", RAW / "nsw_rental_quarterly_median.csv")
    else:
        print("Place NSW XLSX at:", nsw_xlsx, "then rerun.")

    # VIC (may require manual download if redirect blocks programmatic fetch)
    vic_xlsx = RAW / "vic_rent_tables.xlsx"
    if download(VIC_RENT_XLSX, vic_xlsx):
        try:
            vic_raw = pd.read_excel(vic_xlsx, sheet_name=0)
            vic_clean = vic_to_standard(vic_raw)
            (RAW / "vic_rental_quarterly_median.csv").write_text(vic_clean.to_csv(index=False))
            print("Wrote:", RAW / "vic_rental_quarterly_median.csv")
        except Exception as e:
            print("[WARN] Could not parse VIC automatically. If needed, open the XLSX and export a CSV with columns Suburb, Quarter, Median Rent, then save to data/raw/vic_rental_quarterly_median.csv")
    else:
        print("Place VIC XLSX at:", vic_xlsx, "then rerun.")

if __name__ == "__main__":
    main()
