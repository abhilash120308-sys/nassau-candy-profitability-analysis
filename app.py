"""Nassau Candy Distributor — Product Line Profitability & Margin Performance Dashboard."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

from src.analysis import (
    DEFAULT_DATASET_PATH,
    DataQualityReport,
    REQUIRED_COLUMNS,
    clean_and_enrich_data,
    compute_dependency_risks,
    compute_division_metrics,
    compute_factory_metrics,
    compute_monthly_division_trends,
    compute_pareto_analysis,
    compute_product_metrics,
    compute_region_metrics,
    load_dataset,
)

# Relative default dataset & logo paths (no hardcoded machine-specific paths)
BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DATA_PATH = DEFAULT_DATASET_PATH
LOGO_PATH = BASE_DIR / "assets" / "logo.png"

NAV_SECTIONS: list[str] = [
    "📊 Executive Overview",
    "🏭 Division Performance",
    "🩺 Cost vs. Margin Diagnostics",
    "📈 Pareto & Geographic Footprint",
]

ACTION_COLORS = {
    "On Target": "#10B981",
    "Repricing": "#F59E0B",
    "Cost Renegotiation": "#F97316",
    "Discontinuation Review": "#EF4444",
}

DIVISION_COLORS = {
    "Chocolate": "#8B5E3C",
    "Sugar": "#EC4899",
    "Other": "#2563EB",
    "Unassigned": "#64748B",
}

LIGHT_MARGIN_COLORSCALE = [
    [0.0, "#EF4444"],
    [0.45, "#F59E0B"],
    [1.0, "#10B981"],
]


def _configure_page() -> None:
    st.set_page_config(
        page_title="Nassau Candy | Profitability & Margin Intelligence",
        page_icon="🍬",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    st.markdown(
        """
        <style>
        /* App & Main Canvas: Soft Pastel Cool Tint */
        .stApp,
        [data-testid="stAppViewContainer"],
        [data-testid="stMain"] {
            background: linear-gradient(180deg, #F0F7FF 0%, #F1F5F9 45%, #F8FAFC 100%) !important;
            color: #0F172A;
        }
        [data-testid="stHeader"] {
            background-color: rgba(240, 247, 255, 0.85) !important;
            backdrop-filter: blur(8px);
            border-bottom: 1px solid #DBEAFE;
        }
        .block-container {
            padding-top: 3.75rem !important;
            padding-bottom: 2.5rem !important;
        }

        /* Typography & Pastel Hero Header Banner */
        h1, h2, h3, h4, h5, h6 {
            color: #0F172A !important;
        }
        .app-header {
            background: linear-gradient(135deg, #EFF6FF 0%, #EEF2FF 50%, #F0FDF4 100%) !important;
            border: 1px solid #BFDBFE !important;
            border-radius: 14px;
            padding: 1rem 1.35rem;
            margin-top: 0.75rem;
            margin-bottom: 1.25rem;
            box-shadow: 0 4px 12px rgba(37, 99, 235, 0.06);
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 1rem;
            flex-wrap: wrap;
        }
        .app-header-title {
            color: #0F172A;
            font-size: 1.42rem;
            font-weight: 700;
            line-height: 1.25;
            margin: 0;
        }
        .app-header-subtitle {
            color: #334155;
            font-size: 0.91rem;
            margin: 0.25rem 0 0 0;
        }
        .app-header-badge {
            background-color: #FFFFFF;
            color: #1E40AF;
            border: 1px solid #BFDBFE;
            border-radius: 9999px;
            padding: 0.3rem 0.85rem;
            font-size: 0.78rem;
            font-weight: 600;
            white-space: nowrap;
            box-shadow: 0 1px 2px rgba(37, 99, 235, 0.06);
        }
        .section-caption {
            color: #475569;
            font-size: 0.93rem;
            margin-top: -0.35rem;
            margin-bottom: 1rem;
        }

        /* Sidebar Soft Blue-Slate Surface & Logo */
        section[data-testid="stSidebar"] {
            background-color: #F4F7FC !important;
            border-right: 1px solid #DBEAFE !important;
        }
        section[data-testid="stSidebar"] > div {
            background-color: #F4F7FC !important;
        }
        section[data-testid="stSidebar"] [data-testid="stImage"] {
            display: flex;
            justify-content: center;
            margin-top: 0.25rem;
            margin-bottom: 0.25rem;
        }
        .sidebar-brand-fallback {
            background: linear-gradient(135deg, #FFFFFF 0%, #EFF6FF 100%);
            border: 1px solid #BFDBFE;
            border-radius: 12px;
            padding: 0.75rem 0.9rem;
            text-align: center;
            margin-bottom: 0.25rem;
            box-shadow: 0 1px 4px rgba(37, 99, 235, 0.05);
        }
        .sidebar-brand-fallback-title {
            color: #0F172A;
            font-weight: 700;
            font-size: 0.98rem;
            margin: 0;
        }
        .sidebar-brand-fallback-sub {
            color: #2563EB;
            font-weight: 600;
            font-size: 0.75rem;
            margin: 0.15rem 0 0 0;
        }
        .sidebar-divider {
            border: none;
            border-top: 1px solid #DBEAFE;
            margin: 0.65rem 0 0.9rem 0;
        }
        section[data-testid="stSidebar"] h1,
        section[data-testid="stSidebar"] h2,
        section[data-testid="stSidebar"] h3,
        section[data-testid="stSidebar"] label,
        section[data-testid="stSidebar"] p {
            color: #0F172A;
        }
        section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {
            color: #475569 !important;
        }
        section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] {
            background-color: #FFFFFF !important;
            border: 1px dashed #93C5FD !important;
            border-radius: 10px !important;
            color: #334155 !important;
        }
        section[data-testid="stSidebar"] [data-testid="stExpander"] {
            background-color: #FFFFFF !important;
            border: 1px solid #DBEAFE !important;
            border-radius: 10px !important;
            margin-bottom: 0.55rem;
        }

        /* Top Horizontal Navigation Bar (.st-key-top_nav) */
        .st-key-top_nav {
            margin-top: 0.25rem;
        }
        .st-key-top_nav div[role="radiogroup"] {
            background-color: #FFFFFF;
            border: 1px solid #DBEAFE;
            border-radius: 14px;
            padding: 0.4rem;
            gap: 0.45rem;
            box-shadow: 0 2px 8px rgba(15, 23, 42, 0.05);
            display: flex;
            flex-direction: row;
            flex-wrap: wrap;
            width: 100%;
        }
        .st-key-top_nav label[data-baseweb="radio"] {
            flex: 1 1 0;
            justify-content: center;
            padding: 0.6rem 0.95rem;
            border-radius: 10px;
            margin: 0 !important;
            cursor: pointer;
            transition: background-color 0.15s ease, color 0.15s ease, box-shadow 0.15s ease;
            background-color: #EFF6FF !important;
            border: 1px solid #DBEAFE !important;
            min-width: 180px;
        }
        .st-key-top_nav label[data-baseweb="radio"] > div:first-child {
            display: none !important;
        }
        .st-key-top_nav label[data-baseweb="radio"] p {
            color: #1E40AF !important;
            font-weight: 600 !important;
            font-size: 0.9rem !important;
            margin: 0 !important;
            text-align: center;
        }
        .st-key-top_nav label[data-baseweb="radio"]:hover {
            background-color: #DBEAFE !important;
        }
        .st-key-top_nav label[data-baseweb="radio"]:hover p {
            color: #1E3A8A !important;
        }
        .st-key-top_nav label[data-baseweb="radio"]:has(input:checked) {
            background-color: #2563EB !important;
            border-color: #2563EB !important;
            box-shadow: 0 3px 8px rgba(37, 99, 235, 0.28) !important;
        }
        .st-key-top_nav label[data-baseweb="radio"]:has(input:checked) p {
            color: #FFFFFF !important;
            font-weight: 700 !important;
        }

        /* Executive KPI Cards */
        div[data-testid="stMetric"] {
            background-color: #FFFFFF !important;
            border: 1px solid #E2E8F0 !important;
            border-top: 4px solid #3B82F6 !important;
            border-radius: 12px !important;
            padding: 0.95rem 1.1rem !important;
            box-shadow: 0 2px 8px rgba(15, 23, 42, 0.05) !important;
        }
        /* Overview 4-Card Soft Pastel Tints */
        .st-key-overview_kpis div[data-testid="stHorizontalBlock"] > div:nth-child(1) div[data-testid="stMetric"] {
            background-color: #EFF6FF !important;
            border: 1px solid #BFDBFE !important;
            border-top: 4px solid #3B82F6 !important;
        }
        .st-key-overview_kpis div[data-testid="stHorizontalBlock"] > div:nth-child(2) div[data-testid="stMetric"] {
            background-color: #ECFDF5 !important;
            border: 1px solid #A7F3D0 !important;
            border-top: 4px solid #10B981 !important;
        }
        .st-key-overview_kpis div[data-testid="stHorizontalBlock"] > div:nth-child(3) div[data-testid="stMetric"] {
            background-color: #EEF2FF !important;
            border: 1px solid #C7D2FE !important;
            border-top: 4px solid #6366F1 !important;
        }
        .st-key-overview_kpis div[data-testid="stHorizontalBlock"] > div:nth-child(4) div[data-testid="stMetric"] {
            background-color: #FFF1F2 !important;
            border: 1px solid #FECDD3 !important;
            border-top: 4px solid #F43F5E !important;
        }
        div[data-testid="stMetricLabel"],
        div[data-testid="stMetricLabel"] p {
            color: #475569 !important;
            font-weight: 600 !important;
            font-size: 0.86rem !important;
        }
        div[data-testid="stMetricValue"],
        div[data-testid="stMetricValue"] > div {
            color: #0F172A !important;
            font-weight: 700 !important;
        }
        div[data-testid="stMetricDelta"] {
            display: inline-flex !important;
            align-items: center !important;
            padding: 0.16rem 0.6rem !important;
            border-radius: 9999px !important;
            font-size: 0.78rem !important;
            font-weight: 600 !important;
            margin-top: 0.3rem !important;
            width: fit-content !important;
        }
        div[data-testid="stMetricDelta"] svg {
            fill: currentColor !important;
        }
        /* Green Pill: Positive / On Target */
        div[data-testid="stMetricDelta"][style*="rgb(9, 171, 59)"],
        div[data-testid="stMetricDelta"][style*="rgb(23, 114, 51)"],
        div[data-testid="stMetricDelta"][style*="rgb(21, 130, 55)"] {
            background-color: #DCFCE7 !important;
            color: #166534 !important;
        }
        /* Red/Coral Pill: Margin Risk / Action Needed */
        div[data-testid="stMetricDelta"][style*="rgb(255, 43, 43)"],
        div[data-testid="stMetricDelta"][style*="rgb(189, 64, 67)"],
        div[data-testid="stMetricDelta"][style*="rgb(197, 34, 31)"] {
            background-color: #FEE2E2 !important;
            color: #991B1B !important;
        }
        /* Blue Pill: Informational / Neutral Metrics */
        div[data-testid="stMetricDelta"][style*="rgb(0, 104, 201)"],
        div[data-testid="stMetricDelta"][style*="rgb(28, 131, 225)"],
        div[data-testid="stMetricDelta"][style*="rgba(49, 51, 63"] {
            background-color: #DBEAFE !important;
            color: #1E40AF !important;
        }

        /* Chart Cards */
        div[data-testid="stPlotlyChart"] {
            background-color: #FFFFFF !important;
            border: 1px solid #E2E8F0 !important;
            border-radius: 14px !important;
            padding: 0.75rem 0.75rem 0.35rem 0.75rem !important;
            box-shadow: 0 2px 8px rgba(15, 23, 42, 0.05) !important;
            overflow: hidden !important;
            margin-bottom: 0.75rem !important;
        }

        /* Tabs */
        div[data-baseweb="tab-list"] {
            gap: 0.4rem;
            border-bottom: 1px solid #E2E8F0;
            background-color: transparent;
        }
        button[data-baseweb="tab"] {
            color: #475569 !important;
            font-weight: 500 !important;
            padding: 0.55rem 0.95rem !important;
            border-radius: 8px 8px 0 0 !important;
            background-color: transparent !important;
        }
        button[data-baseweb="tab"]:hover {
            color: #0F172A !important;
            background-color: #F1F5F9 !important;
        }
        button[data-baseweb="tab"][aria-selected="true"] {
            color: #0F172A !important;
            font-weight: 700 !important;
            background-color: #FFFFFF !important;
        }
        div[data-baseweb="tab-highlight"] {
            background-color: #2563EB !important;
            height: 3px !important;
        }

        /* Dataframes, Radio Controls & Dividers */
        [data-testid="stDataFrame"] {
            background-color: #FFFFFF !important;
            border: 1px solid #E2E8F0 !important;
            border-radius: 10px !important;
            padding: 0.2rem !important;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04) !important;
        }
        div[data-testid="stRadio"] label p {
            color: #334155 !important;
            font-weight: 500 !important;
        }
        hr {
            border-color: #E2E8F0 !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _apply_light_plotly_theme(fig: go.Figure, **layout_kwargs: Any) -> go.Figure:
    """Apply consistent executive light-theme styling across all Plotly figures."""
    base_layout: dict[str, Any] = dict(
        template="plotly_white",
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(color="#0F172A", size=12),
        title=dict(font=dict(color="#0F172A", size=15)),
        legend=dict(
            font=dict(color="#334155", size=11),
            title_font=dict(color="#0F172A", size=12),
            bgcolor="rgba(255, 255, 255, 0.92)",
        ),
        hoverlabel=dict(
            bgcolor="#FFFFFF",
            bordercolor="#CBD5E1",
            font=dict(color="#0F172A", size=12),
        ),
        coloraxis_colorbar=dict(
            title_font=dict(color="#0F172A"),
            tickfont=dict(color="#334155"),
        ),
    )
    base_layout.update(layout_kwargs)
    fig.update_layout(**base_layout)
    fig.update_xaxes(
        title_font=dict(color="#334155"),
        tickfont=dict(color="#334155"),
        gridcolor="#E2E8F0",
        linecolor="#CBD5E1",
        zerolinecolor="#CBD5E1",
    )
    fig.update_yaxes(
        title_font=dict(color="#334155"),
        tickfont=dict(color="#334155"),
        gridcolor="#E2E8F0",
        linecolor="#CBD5E1",
        zerolinecolor="#CBD5E1",
    )
    return fig


def _color_action_badge(val: str) -> str:
    """Return light-pastel badge styles for operational action tags."""
    color_map = {
        "On Target": "background-color: #DCFCE7; color: #166534; font-weight: 600;",
        "Repricing": "background-color: #FEF3C7; color: #92400E; font-weight: 600;",
        "Cost Renegotiation": "background-color: #FFEDD5; color: #9A3412; font-weight: 600;",
        "Discontinuation Review": "background-color: #FEE2E2; color: #991B1B; font-weight: 600;",
    }
    return color_map.get(str(val), "")


def _color_risk_badge(val: str) -> str:
    """Return light-pastel badge styles for concentration risk levels."""
    color_map = {
        "Low": "background-color: #DCFCE7; color: #166534; font-weight: 600;",
        "Moderate": "background-color: #FEF3C7; color: #92400E; font-weight: 600;",
        "High": "background-color: #FEE2E2; color: #991B1B; font-weight: 600;",
    }
    return color_map.get(str(val), "")


def _color_margin_text(val: float) -> str:
    if pd.isna(val):
        return ""
    if val <= 0:
        return "color: #DC2626; font-weight: 700;"
    if val < 25:
        return "color: #D97706; font-weight: 600;"
    if val >= 40:
        return "color: #059669; font-weight: 600;"
    return "color: #0F172A;"


@st.cache_data(show_spinner=False)
def _load_and_prepare_from_path(path_str: str, mtime: float) -> tuple[pd.DataFrame, DataQualityReport]:
    raw_df = load_dataset(Path(path_str))
    return clean_and_enrich_data(raw_df)


@st.cache_data(show_spinner=False)
def _load_and_prepare_from_bytes(file_bytes: bytes, file_name: str) -> tuple[pd.DataFrame, DataQualityReport]:
    from io import BytesIO

    raw_df = load_dataset(BytesIO(file_bytes), filename=file_name)
    return clean_and_enrich_data(raw_df)


def _style_leaderboard(df: pd.DataFrame) -> pd.io.formats.style.Styler:
    """Apply executive light formatting and conditional coloring to the product leaderboard."""
    display_cols = [
        "Product Name",
        "Division",
        "Factory",
        "Total Sales",
        "Total Cost",
        "Total Gross Profit",
        "Gross Margin (%)",
        "Profit per Unit",
        "Revenue Contribution (%)",
        "Profit Contribution (%)",
        "Margin Volatility (%)",
        "Performance Category",
        "Recommended Action",
    ]
    view_df = df[display_cols].copy()

    styler = (
        view_df.style.set_properties(**{"background-color": "#FFFFFF", "color": "#0F172A"})
        .format(
            {
                "Total Sales": "${:,.0f}",
                "Total Cost": "${:,.0f}",
                "Total Gross Profit": "${:,.0f}",
                "Gross Margin (%)": "{:.1f}%",
                "Profit per Unit": lambda x: f"${x:,.2f}" if pd.notna(x) else "N/A",
                "Revenue Contribution (%)": "{:.1f}%",
                "Profit Contribution (%)": "{:.1f}%",
                "Margin Volatility (%)": "{:.1f} pp",
            }
        )
        .map(_color_margin_text, subset=["Gross Margin (%)"])
        .map(_color_action_badge, subset=["Recommended Action"])
    )
    return styler


def _render_empty_filter_state() -> None:
    st.warning(
        "No transactions match the current sidebar filters. "
        "Try widening the date range, selecting additional divisions, or clearing the product search bar."
    )


def _render_overview_tab(
    filtered_df: pd.DataFrame,
    product_df: pd.DataFrame,
    margin_threshold: float,
) -> None:
    total_sales = float(filtered_df["Sales"].sum())
    total_profit = float(filtered_df["Gross Profit"].sum())
    avg_margin = (total_profit / total_sales * 100.0) if total_sales > 0 else 0.0
    total_units = float(filtered_df["Units"].sum(min_count=1))
    risk_count = int(product_df["Is Margin Risk"].sum()) if not product_df.empty else 0
    total_products = len(product_df)

    with st.container(key="overview_kpis"):
        c1, c2, c3, c4 = st.columns(4)
        c1.metric(
            "Total Sales",
            f"${total_sales:,.0f}",
            delta=f"{len(filtered_df):,} order lines",
            delta_color="blue",
            delta_arrow="off",
        )
        c2.metric(
            "Total Gross Profit",
            f"${total_profit:,.0f}",
            delta=f"{total_units:,.0f} units" if pd.notna(total_units) else "Units N/A",
            delta_color="blue",
            delta_arrow="off",
        )
        c3.metric(
            "Avg Gross Margin",
            f"{avg_margin:.1f}%",
            delta=f"{avg_margin - margin_threshold:+.1f} pp vs {margin_threshold:.0f}% target",
            delta_color="green" if avg_margin >= margin_threshold else "red",
        )
        c4.metric(
            "Margin-Risk Products",
            f"{risk_count} / {total_products}",
            delta="Action needed" if risk_count > 0 else "All on target",
            delta_color="red" if risk_count > 0 else "green",
            delta_arrow="off",
        )

    st.markdown("---")

    col_left, col_right = st.columns(2)

    with col_left:
        st.subheader("Gross Margin % by Product Line")
        st.markdown(
            f"<div class='section-caption'>Sorted by Gross Margin % against the {margin_threshold:.0f}% target threshold.</div>",
            unsafe_allow_html=True,
        )
        margin_chart_df = product_df.sort_values("Gross Margin (%)", ascending=True)
        fig_margin = px.bar(
            margin_chart_df,
            x="Gross Margin (%)",
            y="Product Name",
            color="Recommended Action",
            color_discrete_map=ACTION_COLORS,
            orientation="h",
            hover_data={
                "Division": True,
                "Factory": True,
                "Total Sales": ":$,.0f",
                "Total Gross Profit": ":$,.0f",
                "Gross Margin (%)": ":.1f",
            },
            height=470,
        )
        fig_margin.add_vline(
            x=margin_threshold,
            line_dash="dash",
            line_color="#0F172A",
            annotation_text=f"Target {margin_threshold:.0f}%",
            annotation_position="top right",
            annotation_font_color="#0F172A",
        )
        _apply_light_plotly_theme(
            fig_margin,
            margin=dict(l=10, r=20, t=25, b=10),
            legend_title_text="Action Status",
            xaxis_title="Gross Margin (%)",
            yaxis_title="",
        )
        st.plotly_chart(fig_margin, width="stretch")

    with col_right:
        st.subheader("Revenue vs. Profit Contribution (%)")
        st.markdown(
            "<div class='section-caption'>Spot margin-eroding products whose Revenue share exceeds Profit share.</div>",
            unsafe_allow_html=True,
        )
        contrib_df = product_df.sort_values("Profit Contribution (%)", ascending=True)
        fig_contrib = go.Figure()
        fig_contrib.add_trace(
            go.Bar(
                y=contrib_df["Product Name"],
                x=contrib_df["Revenue Contribution (%)"],
                name="Revenue Contribution (%)",
                orientation="h",
                marker_color="#94A3B8",
            )
        )
        fig_contrib.add_trace(
            go.Bar(
                y=contrib_df["Product Name"],
                x=contrib_df["Profit Contribution (%)"],
                name="Profit Contribution (%)",
                orientation="h",
                marker_color="#2563EB",
            )
        )
        _apply_light_plotly_theme(
            fig_contrib,
            barmode="group",
            height=470,
            margin=dict(l=10, r=20, t=25, b=10),
            xaxis_title="Share of Portfolio (%)",
            yaxis_title="",
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1,
                font=dict(color="#334155"),
            ),
        )
        st.plotly_chart(fig_contrib, width="stretch")

    st.subheader("Product-Level Margin Leaderboard")
    st.markdown(
        "<div class='section-caption'>Click any column header to sort. Margin-risk status updates dynamically with the sidebar threshold.</div>",
        unsafe_allow_html=True,
    )
    st.dataframe(
        _style_leaderboard(product_df),
        width="stretch",
        hide_index=True,
    )


def _render_division_tab(
    filtered_df: pd.DataFrame,
    division_df: pd.DataFrame,
    monthly_div_df: pd.DataFrame,
    margin_threshold: float,
) -> None:
    st.subheader("Division Profitability & Margin Stability")
    st.markdown(
        "<div class='section-caption'>Compare Chocolate, Sugar, and Other divisions across volume, profitability, spread, and monthly volatility.</div>",
        unsafe_allow_html=True,
    )

    if not division_df.empty:
        summary_cols = st.columns(len(division_df))
        for idx, row in division_df.iterrows():
            summary_cols[idx].metric(
                f"{row['Division']} Division",
                f"{row['Gross Margin (%)']:.1f}% Margin",
                delta=f"${row['Total Gross Profit']:,.0f} Profit | {row['Margin Volatility (%)']:.1f} pp Vol.",
                delta_color="green" if row["Gross Margin (%)"] >= margin_threshold else "red",
                delta_arrow="off",
            )

    col_left, col_right = st.columns(2)

    with col_left:
        st.markdown("#### Revenue vs. Gross Profit by Division")
        fig_div = go.Figure()
        fig_div.add_trace(
            go.Bar(
                x=division_df["Division"],
                y=division_df["Total Sales"],
                name="Total Sales ($)",
                marker_color="#94A3B8",
                text=division_df["Total Sales"].map(lambda v: f"${v:,.0f}"),
                textposition="outside",
                textfont=dict(color="#0F172A"),
            )
        )
        fig_div.add_trace(
            go.Bar(
                x=division_df["Division"],
                y=division_df["Total Gross Profit"],
                name="Total Gross Profit ($)",
                marker_color="#2563EB",
                text=division_df["Total Gross Profit"].map(lambda v: f"${v:,.0f}"),
                textposition="outside",
                textfont=dict(color="#0F172A"),
            )
        )
        _apply_light_plotly_theme(
            fig_div,
            barmode="group",
            height=400,
            margin=dict(l=10, r=10, t=35, b=10),
            yaxis_title="Amount ($)",
            xaxis_title="Division",
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1,
                font=dict(color="#334155"),
            ),
        )
        st.plotly_chart(fig_div, width="stretch")

    with col_right:
        dist_mode = st.radio(
            "Margin Distribution View",
            options=["Box Plot", "Violin Plot"],
            horizontal=True,
            key="div_dist_mode",
        )
        if dist_mode == "Box Plot":
            fig_dist = px.box(
                filtered_df,
                x="Division",
                y="Gross Margin (%)",
                color="Division",
                color_discrete_map=DIVISION_COLORS,
                points="outliers",
                height=365,
            )
        else:
            fig_dist = px.violin(
                filtered_df,
                x="Division",
                y="Gross Margin (%)",
                color="Division",
                color_discrete_map=DIVISION_COLORS,
                box=True,
                points=False,
                height=365,
            )
        fig_dist.add_hline(
            y=margin_threshold,
            line_dash="dash",
            line_color="#0F172A",
            annotation_text=f"Target {margin_threshold:.0f}%",
            annotation_font_color="#0F172A",
        )
        _apply_light_plotly_theme(
            fig_dist,
            margin=dict(l=10, r=10, t=20, b=10),
            showlegend=False,
            yaxis_title="Order-Line Gross Margin (%)",
            xaxis_title="Division",
        )
        st.plotly_chart(fig_dist, width="stretch")

    st.markdown("#### Monthly Gross Margin Trajectory & Volatility")
    if monthly_div_df.empty:
        st.info("Not enough monthly history to render margin volatility over time.")
    else:
        fig_trend = px.line(
            monthly_div_df,
            x="Order Month",
            y="Gross Margin (%)",
            color="Division",
            color_discrete_map=DIVISION_COLORS,
            markers=True,
            hover_data={"Sales": ":$,.0f", "Gross Profit": ":$,.0f", "Gross Margin (%)": ":.1f"},
            height=380,
        )
        fig_trend.add_hline(
            y=margin_threshold,
            line_dash="dot",
            line_color="#475569",
            annotation_text=f"Target {margin_threshold:.0f}%",
            annotation_font_color="#334155",
        )
        _apply_light_plotly_theme(
            fig_trend,
            margin=dict(l=10, r=10, t=20, b=10),
            xaxis_title="Order Month",
            yaxis_title="Monthly Gross Margin (%)",
        )
        st.plotly_chart(fig_trend, width="stretch")

    st.dataframe(
        division_df.style.set_properties(**{"background-color": "#FFFFFF", "color": "#0F172A"})
        .format(
            {
                "Total Sales": "${:,.0f}",
                "Total Cost": "${:,.0f}",
                "Total Gross Profit": "${:,.0f}",
                "Total Units": lambda x: f"{x:,.0f}" if pd.notna(x) else "N/A",
                "Gross Margin (%)": "{:.1f}%",
                "Profit per Unit": lambda x: f"${x:,.2f}" if pd.notna(x) else "N/A",
                "Revenue Contribution (%)": "{:.1f}%",
                "Profit Contribution (%)": "{:.1f}%",
                "Margin Volatility (%)": "{:.1f} pp",
            }
        )
        .map(_color_margin_text, subset=["Gross Margin (%)"]),
        width="stretch",
        hide_index=True,
    )


def _render_diagnostics_tab(product_df: pd.DataFrame, margin_threshold: float) -> None:
    st.subheader("Cost vs. Sales Margin Diagnostics")
    st.markdown(
        "<div class='section-caption'>Identify Margin Traps (high sales, low margin) and products requiring repricing, COGS renegotiation, or SKU rationalization.</div>",
        unsafe_allow_html=True,
    )

    color_mode = st.radio(
        "Scatter Color Encoding",
        options=["Risk Action", "Gross Margin %", "Performance Category"],
        horizontal=True,
        key="diag_color_mode",
    )

    scatter_df = product_df.copy()
    scatter_df["Bubble Size"] = scatter_df["Total Units"].fillna(1.0).clip(lower=1.0)

    if color_mode == "Risk Action":
        fig_scatter = px.scatter(
            scatter_df,
            x="Total Sales",
            y="Total Cost",
            size="Bubble Size",
            color="Recommended Action",
            color_discrete_map=ACTION_COLORS,
            hover_name="Product Name",
            hover_data={
                "Division": True,
                "Factory": True,
                "Total Sales": ":$,.0f",
                "Total Cost": ":$,.0f",
                "Total Gross Profit": ":$,.0f",
                "Gross Margin (%)": ":.1f",
                "Bubble Size": False,
                "Total Units": ":,.0f",
            },
            size_max=48,
            height=460,
        )
    elif color_mode == "Gross Margin %":
        fig_scatter = px.scatter(
            scatter_df,
            x="Total Sales",
            y="Total Cost",
            size="Bubble Size",
            color="Gross Margin (%)",
            color_continuous_scale=LIGHT_MARGIN_COLORSCALE,
            hover_name="Product Name",
            hover_data={
                "Division": True,
                "Factory": True,
                "Total Sales": ":$,.0f",
                "Total Cost": ":$,.0f",
                "Total Gross Profit": ":$,.0f",
                "Gross Margin (%)": ":.1f",
                "Bubble Size": False,
                "Total Units": ":,.0f",
            },
            size_max=48,
            height=460,
        )
    else:
        fig_scatter = px.scatter(
            scatter_df,
            x="Total Sales",
            y="Total Cost",
            size="Bubble Size",
            color="Performance Category",
            color_discrete_sequence=["#10B981", "#2563EB", "#F97316", "#EF4444"],
            hover_name="Product Name",
            hover_data={
                "Division": True,
                "Factory": True,
                "Total Sales": ":$,.0f",
                "Total Cost": ":$,.0f",
                "Total Gross Profit": ":$,.0f",
                "Gross Margin (%)": ":.1f",
                "Bubble Size": False,
                "Total Units": ":,.0f",
            },
            size_max=48,
            height=460,
        )

    # Add break-even line (Cost = Sales) and target margin boundary (Cost = Sales * (1 - threshold))
    max_sales = float(scatter_df["Total Sales"].max()) if not scatter_df.empty else 1.0
    x_line = np.linspace(0, max_sales * 1.05, 50)
    fig_scatter.add_trace(
        go.Scatter(
            x=x_line,
            y=x_line,
            mode="lines",
            name="Break-Even (0% Margin)",
            line=dict(color="#EF4444", dash="dot", width=1.8),
        )
    )
    target_cost_ratio = max(0.0, 1.0 - (margin_threshold / 100.0))
    fig_scatter.add_trace(
        go.Scatter(
            x=x_line,
            y=x_line * target_cost_ratio,
            mode="lines",
            name=f"Target Margin Boundary ({margin_threshold:.0f}%)",
            line=dict(color="#0F172A", dash="dash", width=1.8),
        )
    )

    _apply_light_plotly_theme(
        fig_scatter,
        margin=dict(l=10, r=10, t=20, b=10),
        xaxis_title="Total Sales ($)",
        yaxis_title="Total Cost ($)",
    )
    st.plotly_chart(fig_scatter, width="stretch")

    st.markdown("#### Flagged Margin-Risk Products & Action Plan")
    risk_df = product_df.loc[product_df["Is Margin Risk"]].sort_values("Gross Margin (%)", ascending=True)

    if risk_df.empty:
        st.success(f"No products are currently flagged below the {margin_threshold:.0f}% margin threshold.")
    else:
        action_counts = risk_df["Recommended Action"].value_counts()
        a1, a2, a3 = st.columns(3)
        repricing_n = int(action_counts.get("Repricing", 0))
        cost_n = int(action_counts.get("Cost Renegotiation", 0))
        disc_n = int(action_counts.get("Discontinuation Review", 0))

        a1.metric(
            "Repricing Candidates",
            repricing_n,
            delta="Price review" if repricing_n > 0 else "None",
            delta_color="red" if repricing_n > 0 else "green",
            delta_arrow="off",
        )
        a2.metric(
            "Cost Renegotiation",
            cost_n,
            delta="COGS action" if cost_n > 0 else "None",
            delta_color="red" if cost_n > 0 else "green",
            delta_arrow="off",
        )
        a3.metric(
            "Discontinuation Review",
            disc_n,
            delta="SKU audit" if disc_n > 0 else "None",
            delta_color="red" if disc_n > 0 else "green",
            delta_arrow="off",
        )

        risk_display_cols = [
            "Product Name",
            "Division",
            "Factory",
            "Total Sales",
            "Total Cost",
            "Total Gross Profit",
            "Gross Margin (%)",
            "Margin Volatility (%)",
            "Performance Category",
            "Recommended Action",
            "Risk Rationale",
        ]
        st.dataframe(
            risk_df[risk_display_cols]
            .style.set_properties(**{"background-color": "#FFFFFF", "color": "#0F172A"})
            .format(
                {
                    "Total Sales": "${:,.0f}",
                    "Total Cost": "${:,.0f}",
                    "Total Gross Profit": "${:,.0f}",
                    "Gross Margin (%)": "{:.1f}%",
                    "Margin Volatility (%)": "{:.1f} pp",
                }
            )
            .map(_color_margin_text, subset=["Gross Margin (%)"])
            .map(_color_action_badge, subset=["Recommended Action"]),
            width="stretch",
            hide_index=True,
        )

        csv_bytes = risk_df[risk_display_cols].to_csv(index=False).encode("utf-8")
        st.download_button(
            label="Download Margin-Risk Action Plan (CSV)",
            data=csv_bytes,
            file_name="nassau_margin_risk_action_plan.csv",
            mime="text/csv",
        )


def _render_pareto_geo_tab(
    filtered_df: pd.DataFrame,
    product_df: pd.DataFrame,
) -> None:
    st.subheader("Profit Concentration (80/20 Pareto) & Dependency Risks")
    st.markdown(
        "<div class='section-caption'>Evaluate revenue and profit concentration across SKUs, regions, states, and manufacturing factories.</div>",
        unsafe_allow_html=True,
    )

    sort_metric = st.radio(
        "Rank Pareto Bars By",
        options=["Total Gross Profit", "Total Sales"],
        horizontal=True,
        key="pareto_sort_metric",
    )
    pareto = compute_pareto_analysis(product_df, sort_by=sort_metric)
    pareto_df = pareto["pareto_table"]

    p1, p2, p3 = st.columns(3)
    p1.metric(
        "Products Driving 80% of Profit",
        f"{pareto['products_for_80_profit_count']} of {pareto['total_products']}",
        delta=f"{pareto['products_for_80_profit_pct']:.1f}% of active SKUs",
        delta_color="blue",
        delta_arrow="off",
    )
    p2.metric(
        "Products Driving 80% of Revenue",
        f"{pareto['products_for_80_revenue_count']} of {pareto['total_products']}",
        delta=f"{pareto['products_for_80_revenue_pct']:.1f}% of active SKUs",
        delta_color="blue",
        delta_arrow="off",
    )
    top_product = pareto_df.iloc[0]["Product Name"] if not pareto_df.empty else "N/A"
    top_profit_share = pareto_df.iloc[0]["Profit Contribution (%)"] if not pareto_df.empty else 0.0
    p3.metric(
        "Top Profit Anchor SKU",
        str(top_product),
        delta=f"{top_profit_share:.1f}% of total profit",
        delta_color="green",
        delta_arrow="off",
    )

    if not pareto_df.empty:
        fig_pareto = make_subplots(specs=[[{"secondary_y": True}]])
        fig_pareto.add_trace(
            go.Bar(
                x=pareto_df["Product Name"],
                y=pareto_df[sort_metric],
                name=f"{sort_metric} ($)",
                marker_color="#60A5FA",
            ),
            secondary_y=False,
        )
        fig_pareto.add_trace(
            go.Scatter(
                x=pareto_df["Product Name"],
                y=pareto_df["Cumulative Profit (%)"],
                name="Cumulative Profit (%)",
                mode="lines+markers",
                line=dict(color="#10B981", width=3),
            ),
            secondary_y=True,
        )
        fig_pareto.add_trace(
            go.Scatter(
                x=pareto_df["Product Name"],
                y=pareto_df["Cumulative Revenue (%)"],
                name="Cumulative Revenue (%)",
                mode="lines+markers",
                line=dict(color="#2563EB", width=2.5, dash="dash"),
            ),
            secondary_y=True,
        )
        fig_pareto.add_hline(
            y=80,
            line_dash="dot",
            line_color="#EF4444",
            secondary_y=True,
            annotation_text="80% Pareto Threshold",
            annotation_position="top left",
            annotation_font_color="#991B1B",
        )
        _apply_light_plotly_theme(
            fig_pareto,
            height=430,
            margin=dict(l=10, r=10, t=35, b=40),
            xaxis_tickangle=-30,
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1,
                font=dict(color="#334155"),
            ),
        )
        fig_pareto.update_yaxes(
            title_text=f"{sort_metric} ($)",
            title_font=dict(color="#334155"),
            tickfont=dict(color="#334155"),
            gridcolor="#E2E8F0",
            secondary_y=False,
        )
        fig_pareto.update_yaxes(
            title_text="Cumulative Share (%)",
            title_font=dict(color="#334155"),
            tickfont=dict(color="#334155"),
            range=[0, 108],
            showgrid=False,
            secondary_y=True,
        )
        st.plotly_chart(fig_pareto, width="stretch")

    st.markdown("#### Portfolio Over-Dependency Diagnostics")
    dep_df = compute_dependency_risks(filtered_df)
    if not dep_df.empty:
        st.dataframe(
            dep_df.style.set_properties(**{"background-color": "#FFFFFF", "color": "#0F172A"})
            .format(
                {
                    "Top Entity Profit Share (%)": "{:.1f}%",
                    "Top Entity Revenue Share (%)": "{:.1f}%",
                    "Top 3 Profit Share (%)": "{:.1f}%",
                }
            )
            .map(_color_risk_badge, subset=["Concentration Risk"]),
            width="stretch",
            hide_index=True,
        )

    st.markdown("---")
    st.markdown("#### Regional & Factory Geographic Footprint")
    factory_df = compute_factory_metrics(filtered_df)
    region_df = compute_region_metrics(filtered_df)

    geo_left, geo_right = st.columns([1.35, 1.0])

    with geo_left:
        map_df = factory_df.dropna(subset=["Factory Latitude", "Factory Longitude"]).copy()
        if map_df.empty:
            st.info("No mapped factory coordinates available for the current filter selection.")
        else:
            map_df["Bubble Size"] = map_df["Total Sales"].clip(lower=1.0)
            fig_map = px.scatter_geo(
                map_df,
                lat="Factory Latitude",
                lon="Factory Longitude",
                size="Bubble Size",
                color="Gross Margin (%)",
                color_continuous_scale=LIGHT_MARGIN_COLORSCALE,
                hover_name="Factory",
                hover_data={
                    "Product Count": True,
                    "Total Sales": ":$,.0f",
                    "Total Gross Profit": ":$,.0f",
                    "Gross Margin (%)": ":.1f",
                    "Factory Latitude": False,
                    "Factory Longitude": False,
                    "Bubble Size": False,
                },
                scope="usa",
                size_max=42,
                height=420,
                title="Manufacturing Factory Profitability Map",
            )
            _apply_light_plotly_theme(
                fig_map,
                margin=dict(l=0, r=0, t=42, b=0),
                geo=dict(
                    bgcolor="#FFFFFF",
                    lakecolor="#EFF6FF",
                    landcolor="#F1F5F9",
                    subunitcolor="#CBD5E1",
                    countrycolor="#94A3B8",
                    showlakes=True,
                ),
            )
            st.plotly_chart(fig_map, width="stretch")

    with geo_right:
        fig_reg = px.bar(
            region_df,
            x="Region",
            y="Total Gross Profit",
            color="Gross Margin (%)",
            color_continuous_scale=LIGHT_MARGIN_COLORSCALE,
            text=region_df["Gross Margin (%)"].map(lambda v: f"{v:.1f}%"),
            hover_data={"Total Sales": ":$,.0f", "Total Gross Profit": ":$,.0f"},
            height=420,
            title="Gross Profit & Margin by Region",
        )
        fig_reg.update_traces(textposition="outside", textfont=dict(color="#0F172A"))
        _apply_light_plotly_theme(
            fig_reg,
            margin=dict(l=10, r=10, t=42, b=10),
            yaxis_title="Total Gross Profit ($)",
            xaxis_title="Region",
        )
        st.plotly_chart(fig_reg, width="stretch")

    st.dataframe(
        factory_df[
            [
                "Factory",
                "Product Count",
                "Total Sales",
                "Total Cost",
                "Total Gross Profit",
                "Gross Margin (%)",
                "Total Units",
            ]
        ]
        .style.set_properties(**{"background-color": "#FFFFFF", "color": "#0F172A"})
        .format(
            {
                "Total Sales": "${:,.0f}",
                "Total Cost": "${:,.0f}",
                "Total Gross Profit": "${:,.0f}",
                "Gross Margin (%)": "{:.1f}%",
                "Total Units": lambda x: f"{x:,.0f}" if pd.notna(x) else "N/A",
            }
        )
        .map(_color_margin_text, subset=["Gross Margin (%)"]),
        width="stretch",
        hide_index=True,
    )


def _render_sidebar_brand() -> None:
    """Render project logo centered at the top of the sidebar with graceful fallback."""
    rendered_logo = False
    if LOGO_PATH.exists() and LOGO_PATH.is_file():
        try:
            st.sidebar.image(str(LOGO_PATH), width=170)
            rendered_logo = True
        except Exception:
            rendered_logo = False

    if not rendered_logo:
        st.sidebar.markdown(
            """
            <div class="sidebar-brand-fallback">
                <p class="sidebar-brand-fallback-title">🍬 Nassau Candy Distributor</p>
                <p class="sidebar-brand-fallback-sub">Margin Intelligence</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.sidebar.markdown("<hr class='sidebar-divider' />", unsafe_allow_html=True)


def main() -> None:
    _configure_page()

    with st.sidebar:
        _render_sidebar_brand()
        st.subheader("Global Filters")

    data_df: pd.DataFrame | None = None
    quality_report: DataQualityReport | None = None
    data_source_label = ""

    with st.sidebar.expander("Dataset Source & Override", expanded=False):
        uploaded_file = st.file_uploader(
            "Override Dataset (CSV / Excel)",
            type=["csv", "xlsx", "xls"],
            help="Optional override: by default the app loads data/Nassau Candy Distributor.csv.",
        )

    try:
        if uploaded_file is not None:
            data_df, quality_report = _load_and_prepare_from_bytes(uploaded_file.getvalue(), uploaded_file.name)
            data_source_label = f"Uploaded override: `{uploaded_file.name}`"
        elif DEFAULT_DATA_PATH.exists():
            data_df, quality_report = _load_and_prepare_from_path(
                str(DEFAULT_DATA_PATH), DEFAULT_DATA_PATH.stat().st_mtime
            )
            data_source_label = "Default: `data/Nassau Candy Distributor.csv`"
    except Exception as exc:
        st.error(f"Could not load or validate the dataset: {exc}")
        st.stop()

    if data_df is None:
        st.info(
            "Default dataset `data/Nassau Candy Distributor.csv` was not found. "
            "Place the file in `data/Nassau Candy Distributor.csv` or upload a CSV/Excel override using the sidebar."
        )
        with st.expander("Expected Dataset Columns"):
            st.code(", ".join(REQUIRED_COLUMNS))
        st.stop()

    if data_df.empty:
        st.warning("The loaded dataset contains 0 valid transaction rows after cleaning.")
        st.stop()

    # Global Filters
    min_date = data_df["Order Date"].min().date()
    max_date = data_df["Order Date"].max().date()
    date_selection = st.sidebar.date_input(
        "Order Date Range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
    )
    if isinstance(date_selection, tuple) and len(date_selection) == 2:
        start_date, end_date = date_selection
    elif isinstance(date_selection, tuple) and len(date_selection) == 1:
        start_date = end_date = date_selection[0]
    else:
        start_date = end_date = date_selection

    if start_date > end_date:
        start_date, end_date = end_date, start_date

    available_divisions = sorted(data_df["Division"].dropna().unique().tolist())
    selected_divisions = st.sidebar.multiselect(
        "Division Filter",
        options=available_divisions,
        default=available_divisions,
    )

    margin_threshold = float(
        st.sidebar.slider(
            "Margin Threshold (%)",
            min_value=0,
            max_value=80,
            value=30,
            step=1,
            help="Products below this Gross Margin % are flagged as margin risks.",
        )
    )

    product_search = st.sidebar.text_input(
        "Product Search",
        value="",
        placeholder="e.g. Wonka Bar, Taffy, Gobstopper...",
    ).strip()

    # Data Quality Summary in Sidebar
    if quality_report is not None:
        with st.sidebar.expander("Data Quality & Cleaning Log", expanded=False):
            st.caption(data_source_label)
            st.write(f"- Raw Rows: **{quality_report.raw_rows:,}**")
            st.write(f"- Valid Rows: **{quality_report.valid_rows:,}**")
            st.write(f"- Removed Zero/Invalid Sales: **{quality_report.removed_zero_or_invalid_sales:,}**")
            st.write(f"- Removed Invalid Cost/Profit: **{quality_report.removed_invalid_cost_or_profit:,}**")
            st.write(f"- Missing/Invalid Units Coerced: **{quality_report.missing_or_invalid_units:,}**")
            st.write(f"- Profit Recalculations Applied: **{quality_report.recalculated_profit_discrepancies:,}**")
            st.write(f"- Unmapped Products: **{quality_report.unmatched_products_count:,}**")

    # Top Horizontal Navigation Bar & Compact Header
    active_section = st.radio(
        "Navigation",
        options=NAV_SECTIONS,
        horizontal=True,
        label_visibility="collapsed",
        key="top_nav",
    )

    st.markdown(
        f"""
        <div class="app-header">
            <div>
                <h1 class="app-header-title">Nassau Candy Distributor — Profitability &amp; Margin Intelligence</h1>
                <p class="app-header-subtitle">Uncovering true SKU unit economics, margin traps, divisional volatility, and concentration risk.</p>
            </div>
            <span class="app-header-badge">{start_date.strftime('%b %d, %Y')} – {end_date.strftime('%b %d, %Y')}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Apply filters safely
    mask = (
        (data_df["Order Date"].dt.date >= start_date)
        & (data_df["Order Date"].dt.date <= end_date)
        & (data_df["Division"].isin(selected_divisions))
    )
    if product_search:
        mask &= data_df["Product Name"].str.contains(product_search, case=False, na=False, regex=False)

    filtered_df = data_df.loc[mask].copy()

    if filtered_df.empty:
        _render_empty_filter_state()
        st.stop()

    product_df = compute_product_metrics(filtered_df, margin_threshold=margin_threshold)
    division_df = compute_division_metrics(filtered_df)
    monthly_div_df = compute_monthly_division_trends(filtered_df)

    if active_section == NAV_SECTIONS[0]:
        _render_overview_tab(filtered_df, product_df, margin_threshold)
    elif active_section == NAV_SECTIONS[1]:
        _render_division_tab(filtered_df, division_df, monthly_div_df, margin_threshold)
    elif active_section == NAV_SECTIONS[2]:
        _render_diagnostics_tab(product_df, margin_threshold)
    else:
        _render_pareto_geo_tab(filtered_df, product_df)


if __name__ == "__main__":
    main()
