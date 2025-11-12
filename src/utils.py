import pandas as pd
def parse_month(date_str: str) -> pd.Timestamp:
    return pd.to_datetime(date_str + "-01", errors="coerce")
