"""Core data cleaning, KPI computation, Pareto, and diagnostic logic for Nassau Candy Distributor."""

from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from typing import Any, BinaryIO

import numpy as np
import pandas as pd

from src.mappings import (
    get_factories_df,
    join_product_factory_mappings,
    standardize_label,
)

DEFAULT_DATASET_PATH: Path = Path(__file__).resolve().parent.parent / "data" / "Nassau Candy Distributor.csv"

REQUIRED_COLUMNS: list[str] = [
    "Row ID",
    "Order ID",
    "Order Date",
    "Ship Date",
    "Ship Mode",
    "Customer ID",
    "Country/Region",
    "City",
    "State/Province",
    "Postal Code",
    "Division",
    "Region",
    "Product ID",
    "Product Name",
    "Sales",
    "Units",
    "Gross Profit",
    "Cost",
]

NUMERIC_COLUMNS: list[str] = ["Sales", "Units", "Gross Profit", "Cost"]


@dataclass
class DataQualityReport:
    """Summary of raw dataset cleaning and validation steps."""

    raw_rows: int
    valid_rows: int
    removed_zero_or_invalid_sales: int
    removed_invalid_cost_or_profit: int
    removed_invalid_dates: int
    missing_or_invalid_units: int
    recalculated_profit_discrepancies: int
    unmatched_products_count: int


def _clean_numeric_series(series: pd.Series) -> pd.Series:
    """Parse numeric values cleanly, stripping currency symbols and commas."""
    if pd.api.types.is_numeric_dtype(series):
        return pd.to_numeric(series, errors="coerce")
    cleaned = (
        series.astype(str)
        .str.strip()
        .str.replace(r"[\$,]", "", regex=True)
        .replace({"": np.nan, "nan": np.nan, "None": np.nan, "null": np.nan, "N/A": np.nan})
    )
    return pd.to_numeric(cleaned, errors="coerce")


def _parse_date_series(series: pd.Series) -> pd.Series:
    """Parse date strings reliably across ISO and DD-MM-YYYY / MM-DD-YYYY formats."""
    if pd.api.types.is_datetime64_any_dtype(series):
        return series

    cleaned = series.astype(str).str.strip().replace({"": np.nan, "nan": np.nan, "None": np.nan, "NaT": np.nan})
    non_null = cleaned.dropna()
    if non_null.empty:
        return pd.to_datetime(cleaned, errors="coerce")

    candidate_formats = [
        "%Y-%m-%d",
        "%Y/%m/%d",
        "%d-%m-%Y",
        "%d/%m/%Y",
        "%m-%d-%Y",
        "%m/%d/%Y",
    ]
    best_parsed: pd.Series | None = None
    best_valid = -1

    for fmt in candidate_formats:
        parsed = pd.to_datetime(cleaned, format=fmt, errors="coerce")
        valid_count = int(parsed.notna().sum())
        if valid_count == len(non_null):
            return parsed
        if valid_count > best_valid:
            best_valid = valid_count
            best_parsed = parsed

    if best_parsed is not None and best_valid > 0:
        return best_parsed

    return pd.to_datetime(cleaned, dayfirst=True, format="mixed", errors="coerce")


def _normalize_column_names(df: pd.DataFrame) -> pd.DataFrame:
    """Strip whitespace and align known minor column header variations."""
    renamed = df.copy()
    renamed.columns = [str(col).strip() for col in renamed.columns]
    alias_map = {
        "Country": "Country/Region",
        "State": "State/Province",
        "Profit": "Gross Profit",
    }
    for alias, target in alias_map.items():
        if alias in renamed.columns and target not in renamed.columns:
            renamed = renamed.rename(columns={alias: target})
    return renamed


def load_dataset(
    source: str | Path | BinaryIO | BytesIO = DEFAULT_DATASET_PATH,
    filename: str | None = None,
) -> pd.DataFrame:
    """Load CSV or Excel dataset from a path (defaults to data/Nassau Candy Distributor.csv) or uploaded file."""
    if isinstance(source, (str, Path)):
        path = Path(source)
        if not path.exists():
            raise FileNotFoundError(f"Dataset not found at: {path}")
        suffix = path.suffix.lower()
        if suffix == ".csv":
            return pd.read_csv(path)
        if suffix in {".xlsx", ".xls"}:
            return pd.read_excel(path)
        raise ValueError(f"Unsupported file format '{suffix}'. Please provide a CSV or Excel file.")

    # File-like object (e.g., Streamlit UploadedFile)
    inferred_name = (filename or getattr(source, "name", "") or "").lower()
    if hasattr(source, "seek"):
        source.seek(0)
    if inferred_name.endswith((".xlsx", ".xls")):
        return pd.read_excel(source)
    return pd.read_csv(source)


def clean_and_enrich_data(raw_df: pd.DataFrame) -> tuple[pd.DataFrame, DataQualityReport]:
    """
    Validate, clean, standardize, and enrich raw candy distributor transactions.

    Steps:
    1. Validate required columns and normalize column names.
    2. Parse Order Date and Ship Date to datetime.
    3. Clean numeric fields (Sales, Cost, Gross Profit, Units).
    4. Verify Gross Profit = Sales - Cost and remove zero-sales / invalid records.
    5. Standardize string labels and join Factory & Coordinate mappings.
    """
    df = _normalize_column_names(raw_df)

    missing_cols = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_cols:
        raise ValueError(
            "Dataset is missing required column(s): " + ", ".join(missing_cols)
        )

    raw_rows = len(df)
    if raw_rows == 0:
        empty_report = DataQualityReport(0, 0, 0, 0, 0, 0, 0, 0)
        return join_product_factory_mappings(df), empty_report

    df["Order Date"] = _parse_date_series(df["Order Date"])
    df["Ship Date"] = _parse_date_series(df["Ship Date"])

    invalid_date_mask = df["Order Date"].isna()
    removed_invalid_dates = int(invalid_date_mask.sum())
    df = df.loc[~invalid_date_mask].copy()

    for col in NUMERIC_COLUMNS:
        df[col] = _clean_numeric_series(df[col])

    # Remove zero-sales or missing/negative sales records
    invalid_sales_mask = df["Sales"].isna() | (df["Sales"] <= 0)
    removed_zero_or_invalid_sales = int(invalid_sales_mask.sum())
    df = df.loc[~invalid_sales_mask].copy()

    # Validate Cost and verify Gross Profit = Sales - Cost
    invalid_cost_mask = df["Cost"].isna() | (df["Cost"] < 0)
    removed_invalid_cost_or_profit = int(invalid_cost_mask.sum())
    df = df.loc[~invalid_cost_mask].copy()

    computed_profit = df["Sales"] - df["Cost"]
    discrepancy_mask = df["Gross Profit"].notna() & ((df["Gross Profit"] - computed_profit).abs() > 0.01)
    recalculated_profit_discrepancies = int(discrepancy_mask.sum())
    df["Reported Gross Profit"] = df["Gross Profit"]
    df["Gross Profit"] = computed_profit

    # Handle missing or non-positive Units safely
    invalid_units_mask = df["Units"].isna() | (df["Units"] <= 0)
    missing_or_invalid_units = int(invalid_units_mask.sum())
    df["Units"] = df["Units"].where(~invalid_units_mask, np.nan)

    # Standardize key categorical labels
    for text_col in ["Product Name", "Division", "Region", "State/Province", "City", "Country/Region", "Ship Mode"]:
        df[text_col] = df[text_col].map(standardize_label).replace("", "Unknown")

    # Join factory and coordinate reference tables
    df = join_product_factory_mappings(df, product_col="Product Name")

    # Derived transaction-level metrics
    df["Gross Margin (%)"] = (df["Gross Profit"] / df["Sales"]) * 100.0
    df["Profit per Unit"] = np.where(df["Units"] > 0, df["Gross Profit"] / df["Units"], np.nan)
    df["Order Month"] = df["Order Date"].dt.to_period("M").dt.to_timestamp()
    df["Shipping Lead Time (Days)"] = (df["Ship Date"] - df["Order Date"]).dt.days

    unmatched_products_count = int(df.loc[df["Factory"] == "Unassigned", "Product Name"].nunique())

    report = DataQualityReport(
        raw_rows=raw_rows,
        valid_rows=len(df),
        removed_zero_or_invalid_sales=removed_zero_or_invalid_sales,
        removed_invalid_cost_or_profit=removed_invalid_cost_or_profit,
        removed_invalid_dates=removed_invalid_dates,
        missing_or_invalid_units=missing_or_invalid_units,
        recalculated_profit_discrepancies=recalculated_profit_discrepancies,
        unmatched_products_count=unmatched_products_count,
    )
    return df, report


def compute_monthly_margin_volatility(df: pd.DataFrame, group_col: str) -> pd.DataFrame:
    """Compute monthly gross margin standard deviation and range per product or division."""
    if df.empty:
        return pd.DataFrame(columns=[group_col, "Margin Volatility (%)", "Active Months"])

    monthly = (
        df.groupby([group_col, "Order Month"], as_index=False)
        .agg(
            Monthly_Sales=("Sales", "sum"),
            Monthly_Profit=("Gross Profit", "sum"),
        )
    )
    monthly = monthly.loc[monthly["Monthly_Sales"] > 0].copy()
    monthly["Monthly Gross Margin (%)"] = (monthly["Monthly_Profit"] / monthly["Monthly_Sales"]) * 100.0

    vol = (
        monthly.groupby(group_col, as_index=False)
        .agg(
            **{
                "Margin Volatility (%)": ("Monthly Gross Margin (%)", lambda s: float(s.std(ddof=1)) if len(s) > 1 else 0.0),
                "Active Months": ("Order Month", "nunique"),
            }
        )
    )
    return vol


def _categorize_product(
    sales: float,
    gross_profit: float,
    gross_margin_pct: float,
    median_sales: float,
    margin_threshold: float,
) -> str:
    """Classify product into profitability and margin performance quadrants."""
    high_sales = sales >= median_sales
    high_margin = gross_margin_pct >= margin_threshold

    if high_sales and high_margin and gross_profit > 0:
        return "High-Profit / High-Margin"
    if high_sales and not high_margin:
        return "High-Sales / Low-Margin (Margin Trap)"
    if not high_sales and high_margin and gross_profit > 0:
        return "Low-Sales / High-Margin (Niche Performer)"
    return "Low-Sales / Low-Profit"


def _assign_risk_action(
    gross_margin_pct: float,
    sales: float,
    gross_profit: float,
    margin_volatility: float,
    median_sales: float,
    margin_threshold: float,
) -> tuple[bool, str, str]:
    """Determine if a product is at margin risk and recommend an operational action."""
    if gross_profit <= 0 or gross_margin_pct <= 0:
        return (
            True,
            "Discontinuation Review",
            f"Negative gross margin ({gross_margin_pct:.1f}%) actively erodes total profit.",
        )

    if gross_margin_pct < margin_threshold:
        severe_margin_floor = margin_threshold * 0.5
        if gross_margin_pct < severe_margin_floor and sales < median_sales:
            return (
                True,
                "Discontinuation Review",
                f"Margin ({gross_margin_pct:.1f}%) is below half the {margin_threshold:.1f}% target with below-median sales.",
            )
        if sales >= median_sales:
            return (
                True,
                "Cost Renegotiation",
                f"High sales volume (${sales:,.0f}) at compressed {gross_margin_pct:.1f}% margin (Margin Trap); target COGS reduction.",
            )
        return (
            True,
            "Repricing",
            f"Margin ({gross_margin_pct:.1f}%) trails the {margin_threshold:.1f}% target; evaluate list-price increase or discount guardrails.",
        )

    # Margin meets threshold, but extreme volatility still warrants monitoring/repricing check
    if margin_volatility >= 15.0 and gross_margin_pct < (margin_threshold + 5.0):
        return (
            True,
            "Repricing",
            f"Margin ({gross_margin_pct:.1f}%) sits near target with high monthly volatility ({margin_volatility:.1f} pp).",
        )

    return (False, "On Target", "Gross margin meets or exceeds target threshold.")


def compute_product_metrics(df: pd.DataFrame, margin_threshold: float = 30.0) -> pd.DataFrame:
    """Aggregate product-level profitability KPIs, quadrant classification, and risk actions."""
    columns = [
        "Product Name",
        "Division",
        "Factory",
        "Total Sales",
        "Total Cost",
        "Total Gross Profit",
        "Total Units",
        "Order Count",
        "Gross Margin (%)",
        "Profit per Unit",
        "Revenue Contribution (%)",
        "Profit Contribution (%)",
        "Margin Volatility (%)",
        "Active Months",
        "Performance Category",
        "Is Margin Risk",
        "Recommended Action",
        "Risk Rationale",
    ]
    if df.empty:
        return pd.DataFrame(columns=columns)

    grouped = (
        df.groupby("Product Name", as_index=False)
        .agg(
            Division=("Division", lambda s: s.mode().iat[0] if not s.mode().empty else "Unassigned"),
            Factory=("Factory", lambda s: s.mode().iat[0] if not s.mode().empty else "Unassigned"),
            Total_Sales=("Sales", "sum"),
            Total_Cost=("Cost", "sum"),
            Total_Gross_Profit=("Gross Profit", "sum"),
            Total_Units=("Units", lambda s: s.sum(min_count=1)),
            Order_Count=("Order ID", "nunique"),
        )
    )

    total_sales_all = float(grouped["Total_Sales"].sum())
    total_profit_all = float(grouped["Total_Gross_Profit"].sum())

    grouped["Gross Margin (%)"] = np.where(
        grouped["Total_Sales"] > 0,
        (grouped["Total_Gross_Profit"] / grouped["Total_Sales"]) * 100.0,
        0.0,
    )
    grouped["Profit per Unit"] = np.where(
        grouped["Total_Units"].notna() & (grouped["Total_Units"] > 0),
        grouped["Total_Gross_Profit"] / grouped["Total_Units"],
        np.nan,
    )
    grouped["Revenue Contribution (%)"] = (
        (grouped["Total_Sales"] / total_sales_all) * 100.0 if total_sales_all > 0 else 0.0
    )
    grouped["Profit Contribution (%)"] = (
        (grouped["Total_Gross_Profit"] / total_profit_all) * 100.0 if total_profit_all != 0 else 0.0
    )

    volatility_df = compute_monthly_margin_volatility(df, "Product Name")
    grouped = grouped.merge(volatility_df, on="Product Name", how="left")
    grouped["Margin Volatility (%)"] = grouped["Margin Volatility (%)"].fillna(0.0)
    grouped["Active Months"] = grouped["Active Months"].fillna(0).astype(int)

    grouped = grouped.rename(
        columns={
            "Total_Sales": "Total Sales",
            "Total_Cost": "Total Cost",
            "Total_Gross_Profit": "Total Gross Profit",
            "Total_Units": "Total Units",
            "Order_Count": "Order Count",
        }
    )

    median_sales = float(grouped["Total Sales"].median()) if len(grouped) > 0 else 0.0

    categories: list[str] = []
    risk_flags: list[bool] = []
    actions: list[str] = []
    rationales: list[str] = []

    for _, row in grouped.iterrows():
        cat = _categorize_product(
            sales=float(row["Total Sales"]),
            gross_profit=float(row["Total Gross Profit"]),
            gross_margin_pct=float(row["Gross Margin (%)"]),
            median_sales=median_sales,
            margin_threshold=margin_threshold,
        )
        is_risk, action, rationale = _assign_risk_action(
            gross_margin_pct=float(row["Gross Margin (%)"]),
            sales=float(row["Total Sales"]),
            gross_profit=float(row["Total Gross Profit"]),
            margin_volatility=float(row["Margin Volatility (%)"]),
            median_sales=median_sales,
            margin_threshold=margin_threshold,
        )
        categories.append(cat)
        risk_flags.append(is_risk)
        actions.append(action)
        rationales.append(rationale)

    grouped["Performance Category"] = categories
    grouped["Is Margin Risk"] = risk_flags
    grouped["Recommended Action"] = actions
    grouped["Risk Rationale"] = rationales

    grouped = grouped.sort_values("Gross Margin (%)", ascending=False).reset_index(drop=True)
    return grouped[columns]


def compute_division_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate division-level sales, profit, margin, contribution, and volatility."""
    columns = [
        "Division",
        "Total Sales",
        "Total Cost",
        "Total Gross Profit",
        "Total Units",
        "Product Count",
        "Gross Margin (%)",
        "Profit per Unit",
        "Revenue Contribution (%)",
        "Profit Contribution (%)",
        "Margin Volatility (%)",
    ]
    if df.empty:
        return pd.DataFrame(columns=columns)

    div_df = (
        df.groupby("Division", as_index=False)
        .agg(
            Total_Sales=("Sales", "sum"),
            Total_Cost=("Cost", "sum"),
            Total_Gross_Profit=("Gross Profit", "sum"),
            Total_Units=("Units", lambda s: s.sum(min_count=1)),
            Product_Count=("Product Name", "nunique"),
        )
    )
    total_sales_all = float(div_df["Total_Sales"].sum())
    total_profit_all = float(div_df["Total_Gross_Profit"].sum())

    div_df["Gross Margin (%)"] = np.where(
        div_df["Total_Sales"] > 0,
        (div_df["Total_Gross_Profit"] / div_df["Total_Sales"]) * 100.0,
        0.0,
    )
    div_df["Profit per Unit"] = np.where(
        div_df["Total_Units"].notna() & (div_df["Total_Units"] > 0),
        div_df["Total_Gross_Profit"] / div_df["Total_Units"],
        np.nan,
    )
    div_df["Revenue Contribution (%)"] = (
        (div_df["Total_Sales"] / total_sales_all) * 100.0 if total_sales_all > 0 else 0.0
    )
    div_df["Profit Contribution (%)"] = (
        (div_df["Total_Gross_Profit"] / total_profit_all) * 100.0 if total_profit_all != 0 else 0.0
    )

    vol_df = compute_monthly_margin_volatility(df, "Division")
    div_df = div_df.merge(vol_df[["Division", "Margin Volatility (%)"]], on="Division", how="left")
    div_df["Margin Volatility (%)"] = div_df["Margin Volatility (%)"].fillna(0.0)

    div_df = div_df.rename(
        columns={
            "Total_Sales": "Total Sales",
            "Total_Cost": "Total Cost",
            "Total_Gross_Profit": "Total Gross Profit",
            "Total_Units": "Total Units",
            "Product_Count": "Product Count",
        }
    )
    return div_df.sort_values("Total Gross Profit", ascending=False).reset_index(drop=True)[columns]


def compute_monthly_division_trends(df: pd.DataFrame) -> pd.DataFrame:
    """Compute monthly gross margin and sales trends by division for time-series plotting."""
    if df.empty:
        return pd.DataFrame(columns=["Order Month", "Division", "Sales", "Gross Profit", "Gross Margin (%)"])

    monthly = (
        df.groupby(["Order Month", "Division"], as_index=False)
        .agg(Sales=("Sales", "sum"), Gross_Profit=("Gross Profit", "sum"))
        .rename(columns={"Gross_Profit": "Gross Profit"})
    )
    monthly["Gross Margin (%)"] = np.where(
        monthly["Sales"] > 0,
        (monthly["Gross Profit"] / monthly["Sales"]) * 100.0,
        0.0,
    )
    return monthly.sort_values(["Order Month", "Division"]).reset_index(drop=True)


def compute_pareto_analysis(product_df: pd.DataFrame, sort_by: str = "Total Gross Profit") -> dict[str, Any]:
    """
    Perform 80/20 Pareto analysis across products for both Revenue and Profit.

    Returns a dictionary containing:
    - pareto_table: sorted DataFrame with cumulative revenue & profit percentages
    - products_for_80_revenue_count / pct
    - products_for_80_profit_count / pct
    """
    if product_df.empty:
        return {
            "pareto_table": pd.DataFrame(),
            "total_products": 0,
            "products_for_80_revenue_count": 0,
            "products_for_80_revenue_pct": 0.0,
            "products_for_80_profit_count": 0,
            "products_for_80_profit_pct": 0.0,
        }

    total_products = len(product_df)
    total_sales = float(product_df["Total Sales"].sum())
    total_profit = float(product_df["Total Gross Profit"].sum())

    # Independent 80% threshold counts (each ranked by its own contribution)
    rev_sorted = product_df.sort_values("Total Sales", ascending=False).reset_index(drop=True)
    if total_sales > 0:
        rev_cum = (rev_sorted["Total Sales"].cumsum() / total_sales) * 100.0
        rev_80_idx = int((rev_cum >= 80.0).idxmax()) + 1 if (rev_cum >= 80.0).any() else total_products
    else:
        rev_80_idx = 0

    prof_sorted = product_df.sort_values("Total Gross Profit", ascending=False).reset_index(drop=True)
    if total_profit > 0:
        prof_cum = (prof_sorted["Total Gross Profit"].cumsum() / total_profit) * 100.0
        prof_80_idx = int((prof_cum >= 80.0).idxmax()) + 1 if (prof_cum >= 80.0).any() else total_products
    else:
        prof_80_idx = 0

    sort_col = sort_by if sort_by in {"Total Gross Profit", "Total Sales"} else "Total Gross Profit"
    pareto_table = product_df.sort_values(sort_col, ascending=False).reset_index(drop=True).copy()
    pareto_table["Rank"] = np.arange(1, total_products + 1)
    pareto_table["Cumulative Sales"] = pareto_table["Total Sales"].cumsum()
    pareto_table["Cumulative Gross Profit"] = pareto_table["Total Gross Profit"].cumsum()
    pareto_table["Cumulative Revenue (%)"] = (
        (pareto_table["Cumulative Sales"] / total_sales) * 100.0 if total_sales > 0 else 0.0
    )
    pareto_table["Cumulative Profit (%)"] = (
        (pareto_table["Cumulative Gross Profit"] / total_profit) * 100.0 if total_profit != 0 else 0.0
    )

    return {
        "pareto_table": pareto_table,
        "total_products": total_products,
        "products_for_80_revenue_count": rev_80_idx,
        "products_for_80_revenue_pct": (rev_80_idx / total_products) * 100.0 if total_products else 0.0,
        "products_for_80_profit_count": prof_80_idx,
        "products_for_80_profit_pct": (prof_80_idx / total_products) * 100.0 if total_products else 0.0,
    }


def compute_dependency_risks(df: pd.DataFrame) -> pd.DataFrame:
    """Assess revenue and profit concentration risks across Product, Region, and State/Province."""
    columns = [
        "Dimension",
        "Top Entity",
        "Top Entity Profit Share (%)",
        "Top Entity Revenue Share (%)",
        "Top 3 Profit Share (%)",
        "Unique Entities",
        "Concentration Risk",
    ]
    if df.empty:
        return pd.DataFrame(columns=columns)

    total_sales = float(df["Sales"].sum())
    total_profit = float(df["Gross Profit"].sum())
    records = []

    for dim_label, col_name in [
        ("Product", "Product Name"),
        ("Region", "Region"),
        ("State/Province", "State/Province"),
    ]:
        agg = (
            df.groupby(col_name, as_index=False)
            .agg(Sales=("Sales", "sum"), Profit=("Gross Profit", "sum"))
            .sort_values("Profit", ascending=False)
            .reset_index(drop=True)
        )
        if agg.empty:
            continue

        top_name = str(agg.loc[0, col_name])
        top_profit_share = (float(agg.loc[0, "Profit"]) / total_profit) * 100.0 if total_profit != 0 else 0.0
        top_rev_share = (float(agg.loc[0, "Sales"]) / total_sales) * 100.0 if total_sales > 0 else 0.0
        top3_profit_share = (float(agg.head(3)["Profit"].sum()) / total_profit) * 100.0 if total_profit != 0 else 0.0

        if top_profit_share >= 40.0 or top3_profit_share >= 75.0:
            risk_level = "High"
        elif top_profit_share >= 25.0 or top3_profit_share >= 55.0:
            risk_level = "Moderate"
        else:
            risk_level = "Low"

        records.append(
            {
                "Dimension": dim_label,
                "Top Entity": top_name,
                "Top Entity Profit Share (%)": top_profit_share,
                "Top Entity Revenue Share (%)": top_rev_share,
                "Top 3 Profit Share (%)": top3_profit_share,
                "Unique Entities": len(agg),
                "Concentration Risk": risk_level,
            }
        )

    return pd.DataFrame(records, columns=columns)


def compute_factory_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate sales, profit, margin, and coordinates at the manufacturing factory level."""
    factories_ref = get_factories_df()
    if df.empty:
        empty = factories_ref.copy()
        for col in ["Total Sales", "Total Cost", "Total Gross Profit", "Total Units", "Gross Margin (%)", "Product Count"]:
            empty[col] = 0.0
        return empty

    agg = (
        df.groupby("Factory", as_index=False)
        .agg(
            Total_Sales=("Sales", "sum"),
            Total_Cost=("Cost", "sum"),
            Total_Gross_Profit=("Gross Profit", "sum"),
            Total_Units=("Units", lambda s: s.sum(min_count=1)),
            Product_Count=("Product Name", "nunique"),
            Factory_Latitude=("Factory Latitude", "first"),
            Factory_Longitude=("Factory Longitude", "first"),
        )
        .rename(
            columns={
                "Total_Sales": "Total Sales",
                "Total_Cost": "Total Cost",
                "Total_Gross_Profit": "Total Gross Profit",
                "Total_Units": "Total Units",
                "Product_Count": "Product Count",
                "Factory_Latitude": "Factory Latitude",
                "Factory_Longitude": "Factory Longitude",
            }
        )
    )
    agg["Gross Margin (%)"] = np.where(
        agg["Total Sales"] > 0,
        (agg["Total Gross Profit"] / agg["Total Sales"]) * 100.0,
        0.0,
    )
    return agg.sort_values("Total Gross Profit", ascending=False).reset_index(drop=True)


def compute_region_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate sales, gross profit, and gross margin by geographic Region."""
    columns = ["Region", "Total Sales", "Total Cost", "Total Gross Profit", "Total Units", "Gross Margin (%)"]
    if df.empty:
        return pd.DataFrame(columns=columns)

    reg = (
        df.groupby("Region", as_index=False)
        .agg(
            Total_Sales=("Sales", "sum"),
            Total_Cost=("Cost", "sum"),
            Total_Gross_Profit=("Gross Profit", "sum"),
            Total_Units=("Units", lambda s: s.sum(min_count=1)),
        )
        .rename(
            columns={
                "Total_Sales": "Total Sales",
                "Total_Cost": "Total Cost",
                "Total_Gross_Profit": "Total Gross Profit",
                "Total_Units": "Total Units",
            }
        )
    )
    reg["Gross Margin (%)"] = np.where(
        reg["Total Sales"] > 0,
        (reg["Total Gross Profit"] / reg["Total Sales"]) * 100.0,
        0.0,
    )
    return reg.sort_values("Total Gross Profit", ascending=False).reset_index(drop=True)[columns]
