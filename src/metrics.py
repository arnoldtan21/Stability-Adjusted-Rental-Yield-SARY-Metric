from __future__ import annotations
import pandas as pd
import numpy as np

def compute_monthly_yield(row: pd.Series) -> float:
    if pd.isna(row.get("median_weekly_rent")) or pd.isna(row.get("median_price")) or row.get("median_price", 0) == 0:
        return np.nan
    return 52.0 * float(row["median_weekly_rent"]) / float(row["median_price"])

def summarise_yield_window(df: pd.DataFrame, min_history_months: int = 18) -> pd.DataFrame:
    agg = (
        df.groupby(["suburb","state"], dropna=False)
          .agg(avg_yield=("yield", "mean"),
               yield_sd=("yield", "std"),
               vacancy=("vacancy_rate", "mean"),
               data_depth_months=("yield", "count"))
          .reset_index()
    )
    agg["low_history"] = agg["data_depth_months"] < min_history_months
    return agg

def compute_sary_w(agg: pd.DataFrame, alpha_vol: float = 1.5, beta_vac: float = 0.5, vacancy_clip_max: float = 0.12) -> pd.DataFrame:
    out = agg.copy()
    out["vacancy_clipped"] = out["vacancy"].clip(lower=0, upper=vacancy_clip_max).fillna(0.0)
    denom = 1.0 + alpha_vol * out["yield_sd"].fillna(0.0)
    denom = denom.replace({0.0: 1.0})
    out["SARY_w"] = (out["avg_yield"] / denom) * (1.0 - beta_vac * out["vacancy_clipped"])
    out["high_volatility"] = out["yield_sd"] > (2.0 * out["yield_sd"].median(skipna=True))
    out["high_vacancy"] = out["vacancy"] > 0.06
    return out

def compute_cagr(price_df: pd.DataFrame, months: int = 60) -> pd.DataFrame:
    price_df = price_df.sort_values(["suburb","state","date"])
    out = []
    for (suburb, state), g in price_df.groupby(["suburb","state"]):
        g = g.dropna(subset=["median_price"])
        if len(g) < 12:
            continue
        start, end = g.iloc[0], g.iloc[-1]
        n_months = len(g)
        cagr = (end["median_price"] / start["median_price"]) ** (12.0 / n_months) - 1.0
        out.append({"suburb": suburb, "state": state, "cagr": cagr, "price_pts": n_months})
    return pd.DataFrame(out)

def robust_minmax(series: pd.Series, p_low: float = 5, p_high: float = 95) -> pd.Series:
    lo, hi = np.nanpercentile(series, [p_low, p_high])
    scaled = (series - lo) / (hi - lo if hi != lo else 1)
    return scaled.clip(0, 1)

def composite_saryc(df: pd.DataFrame, w_s: float = 0.6, w_g: float = 0.4, p_low: float = 5, p_high: float = 95) -> pd.DataFrame:
    out = df.copy()
    out["SARY_w_star"] = robust_minmax(out["SARY_w"], p_low, p_high)
    out["cagr_star"] = robust_minmax(out["cagr"], p_low, p_high)
    out["SARYC"] = w_s * out["SARY_w_star"] + w_g * out["cagr_star"]
    return out
