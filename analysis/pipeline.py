import json
from pathlib import Path
import numpy as np
import pandas as pd


class PipelineValidationError(Exception):
    """Custom exception for expected dataset, column, or filter errors."""


REQUIRED_COLS = [
    "date",
    "station_id",
    "et0_mm",
    "temp_max_c",
    "rel_humidity_pct",
    "solar_rad_mj",
    "wind_speed_ms",
]


def load_dataset(filepath: str) -> pd.DataFrame:
    """Stage 1: Load raw CSV and verify required schema."""
    path = Path(filepath)
    if not path.is_file():
        raise PipelineValidationError(f"Dataset file not found at: {filepath}")
    try:
        df = pd.read_csv(path)
    except Exception as exc:
        raise PipelineValidationError(f"Failed to parse CSV file: {exc}") from exc

    missing = [col for col in REQUIRED_COLS if col not in df.columns]
    if missing:
        raise PipelineValidationError(f"Missing required columns: {', '.join(missing)}")
    return df


def standardize_data(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Stage 2: Parse dates, coerce numerics, and log conversion failures."""
    df = df.copy()
    initial_rows = len(df)

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    bad_dates = int(df["date"].isna().sum())

    numeric_cols = ["et0_mm", "temp_max_c", "rel_humidity_pct", "solar_rad_mj", "wind_speed_ms"]
    conversion_failures = {}
    for col in numeric_cols:
        before_na = int(df[col].isna().sum())
        df[col] = pd.to_numeric(df[col], errors="coerce")
        after_na = int(df[col].isna().sum())
        conversion_failures[col] = after_na - before_na

    # Derive Season Comparison Group from valid dates
    df["month"] = df["date"].dt.month
    df["season"] = np.where(df["month"].isin([11, 12, 1, 2, 3, 4]), "Dry Season", "Wet Season")

    audit = {
        "initial_rows": initial_rows,
        "invalid_date_rows": bad_dates,
        "numeric_coercion_nans": conversion_failures,
    }
    return df, audit


def apply_unique_filter(
    df: pd.DataFrame, station_id: str = "AGRI_STATION_04", start_date: str = "2022-01-01", end_date: str = "2024-12-31"
) -> tuple[pd.DataFrame, dict]:
    """Stage 3: Apply approved AGR-01 station and date-range filter."""
    filtered = df[
        (df["station_id"] == station_id)
        & (df["date"] >= pd.to_datetime(start_date))
        & (df["date"] <= pd.to_datetime(end_date))
    ].copy()

    if filtered.empty:
        raise PipelineValidationError(
            f"Filter returned 0 rows for station '{station_id}' between {start_date} and {end_date}."
        )

    audit = {
        "station_id": station_id,
        "date_range": f"{start_date} to {end_date}",
        "rows_after_filter": len(filtered),
    }
    return filtered, audit


def clean_dataset(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Stage 4: Deduplicate, drop missing critical records, and flag IQR outliers (retained)."""
    before_dedup = len(df)
    df = df.drop_duplicates(subset=["date", "station_id"]).copy()
    duplicates_removed = before_dedup - len(df)

    # Drop rows with missing core measurements or impossible physical bounds (e.g., negative ET0 or RH > 100%)
    valid_mask = (
        df[REQUIRED_COLS].notna().all(axis=1)
        & (df["et0_mm"] >= 0)
        & (df["rel_humidity_pct"].between(0, 100))
        & (df["solar_rad_mj"] >= 0)
    )
    invalid_or_missing_removed = int((~valid_mask).sum())
    df = df[valid_mask].sort_values("date").reset_index(drop=True)

    if len(df) < 10:
        raise PipelineValidationError("Insufficient valid observations (< 10 rows) remaining after cleaning.")

    # Flag ET0 outliers via 1.5 * IQR rule (retained in dataset as valid extreme weather events)
    q1, q3 = np.percentile(df["et0_mm"].to_numpy(), [25, 75])
    iqr = q3 - q1
    lower_bound = q1 - 1.5 * iqr
    upper_bound = q3 + 1.5 * iqr
    df["et0_outlier_flag"] = (df["et0_mm"] < lower_bound) | (df["et0_mm"] > upper_bound)

    audit = {
        "duplicates_removed": duplicates_removed,
        "missing_or_physical_invalid_removed": invalid_or_missing_removed,
        "final_clean_rows": len(df),
        "et0_iqr_bounds": [round(float(lower_bound), 3), round(float(upper_bound), 3)],
        "et0_outliers_flagged": int(df["et0_outlier_flag"].sum()),
        "outlier_policy": "Flagged via 1.5*IQR and retained as genuine meteorological extremes.",
    }
    return df, audit


def _compute_var_stats(arr: np.ndarray) -> dict:
    """Compute sample statistics (ddof=1) and Fisher-Pearson skewness using NumPy."""
    n = int(arr.size)
    mean_val = float(np.mean(arr))
    median_val = float(np.median(arr))
    std_val = float(np.std(arr, ddof=1))
    var_val = float(np.var(arr, ddof=1))
    q25, q75 = np.percentile(arr, [25, 75])
    iqr_val = float(q75 - q25)

    # Adjusted Fisher-Pearson sample skewness (G1)
    if n > 2 and std_val > 0:
        m3 = np.mean((arr - mean_val) ** 3)
        s_pop = np.std(arr, ddof=0)
        g1 = float((np.sqrt(n * (n - 1)) / (n - 2)) * (m3 / (s_pop ** 3)))
    else:
        g1 = float("nan")

    return {
        "count": n,
        "mean": round(mean_val, 3),
        "median": round(median_val, 3),
        "std_dev": round(std_val, 3),
        "variance": round(var_val, 3),
        "iqr": round(iqr_val, 3),
        "min": round(float(np.min(arr)), 3),
        "max": round(float(np.max(arr)), 3),
        "skewness": round(g1, 3),
    }


def analyze_et0(df: pd.DataFrame) -> dict:
    """Stage 5: Compute overall statistics, Pearson correlations, and seasonal comparisons."""
    et0 = df["et0_mm"].to_numpy(dtype=float)
    rad = df["solar_rad_mj"].to_numpy(dtype=float)
    rh = df["rel_humidity_pct"].to_numpy(dtype=float)
    tmax = df["temp_max_c"].to_numpy(dtype=float)

    # Pearson r calculations
    r_et0_rad = float(np.corrcoef(et0, rad)[0, 1]) if np.std(rad) > 0 else float("nan")
    r_et0_rh = float(np.corrcoef(et0, rh)[0, 1]) if np.std(rh) > 0 else float("nan")
    r_et0_tmax = float(np.corrcoef(et0, tmax)[0, 1]) if np.std(tmax) > 0 else float("nan")

    dry_et0 = df.loc[df["season"] == "Dry Season", "et0_mm"].to_numpy(dtype=float)
    wet_et0 = df.loc[df["season"] == "Wet Season", "et0_mm"].to_numpy(dtype=float)

    return {
        "convention": "Sample variance and standard deviation (NumPy ddof=1); Adjusted Fisher-Pearson skewness.",
        "overall": {
            "et0_mm": _compute_var_stats(et0),
            "solar_rad_mj": _compute_var_stats(rad),
            "rel_humidity_pct": _compute_var_stats(rh),
            "temp_max_c": _compute_var_stats(tmax),
        },
        "correlations": {
            "et0_vs_solar_rad": round(r_et0_rad, 3),
            "et0_vs_rel_humidity": round(r_et0_rh, 3),
            "et0_vs_temp_max": round(r_et0_tmax, 3),
        },
        "group_comparison": {
            "Dry Season (Nov-Apr)": _compute_var_stats(dry_et0),
            "Wet Season (May-Oct)": _compute_var_stats(wet_et0),
        },
    }
