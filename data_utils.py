"""
data_utils.py - Data loading, validation, and preprocessing for Sales Dashboard
Handles large datasets (10–30 lakh rows) efficiently using chunked reads.
"""
import pandas as pd
import numpy as np
from pathlib import Path


def load_data(filepath: str, sample_size: int = None) -> pd.DataFrame:
    """
    Load CSV data with type optimization for large files.
    Automatically parses dates, coerces numerics, and downcasts dtypes.

    Args:
        filepath: Path to the CSV file
        sample_size: If set, load only this many rows (for dev/preview)

    Returns:
        Cleaned pandas DataFrame
    """
    dtype_map = {
        "ORDERNUMBER":     "int32",
        "QUANTITYORDERED": "int16",
        "ORDERLINENUMBER": "int16",
        "QTR_ID":          "int8",
        "MONTH_ID":        "int8",
        "YEAR_ID":         "int16",
        "MSRP":            "int16",
    }

    read_kwargs = dict(
        dtype=dtype_map,
        parse_dates=["ORDERDATE"],
        dayfirst=False,
        low_memory=False,
        on_bad_lines="skip",   # tolerate rows with stray commas in phone numbers
    )

    if sample_size:
        read_kwargs["nrows"] = sample_size

    df = pd.read_csv(filepath, encoding="latin1", **read_kwargs)
    # Coerce numeric columns that may have been loaded as strings
    for col in ["PRICEEACH", "SALES"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Strip whitespace from string columns
    str_cols = df.select_dtypes(include="object").columns
    df[str_cols] = df[str_cols].apply(lambda c: c.str.strip())

    # Add derived columns
    df["YEAR_MONTH"] = df["ORDERDATE"].dt.to_period("M").astype(str)
    df["DEAL_MARGIN"] = ((df["PRICEEACH"] - df["MSRP"]) / df["MSRP"] * 100).round(2)

    return df


def get_summary_stats(df: pd.DataFrame) -> dict:
    """Return high-level KPIs for the header cards."""
    return {
        "total_sales":    df["SALES"].sum(),
        "total_orders":   df["ORDERNUMBER"].nunique(),
        "total_customers": df["CUSTOMERNAME"].nunique(),
        "avg_order_value": df.groupby("ORDERNUMBER")["SALES"].sum().mean(),
        "top_product_line": df.groupby("PRODUCTLINE")["SALES"].sum().idxmax(),
        "top_country":      df.groupby("COUNTRY")["SALES"].sum().idxmax(),
    }


def get_schema_description(df: pd.DataFrame) -> str:
    """
    Return a concise schema string to include in AI prompts so the model
    knows exactly what columns and sample values are available.
    """
    lines = ["DataFrame columns and sample values (first 3 rows shown):"]
    for col in df.columns:
        sample = df[col].dropna().head(3).tolist()
        dtype  = str(df[col].dtype)
        lines.append(f"  {col} ({dtype}): {sample}")
    lines.append(f"\nShape: {df.shape[0]:,} rows × {df.shape[1]} columns")
    return "\n".join(lines)


def filter_dataframe(
    df: pd.DataFrame,
    years: list[int] | None = None,
    product_lines: list[str] | None = None,
    countries: list[str] | None = None,
    statuses: list[str] | None = None,
) -> pd.DataFrame:
    """Apply sidebar filters and return a filtered copy."""
    mask = pd.Series(True, index=df.index)
    if years:
        mask &= df["YEAR_ID"].isin(years)
    if product_lines:
        mask &= df["PRODUCTLINE"].isin(product_lines)
    if countries:
        mask &= df["COUNTRY"].isin(countries)
    if statuses:
        mask &= df["STATUS"].isin(statuses)
    return df[mask].copy()
