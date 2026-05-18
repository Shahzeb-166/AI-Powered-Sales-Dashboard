"""
charts.py - Pre-built Plotly chart generators for Sales Dashboard.
All functions accept a filtered DataFrame and return a plotly Figure.
"""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# ── Shared theme ──────────────────────────────────────────────────────────────
PALETTE = px.colors.qualitative.Bold
BG      = "#0f1117"
PAPER   = "#1a1d27"
GRID    = "#2a2d3a"
TEXT    = "#e8e9f0"

LAYOUT_BASE = dict(
    paper_bgcolor=PAPER,
    plot_bgcolor=BG,
    font=dict(family="IBM Plex Mono, monospace", color=TEXT, size=12),
    margin=dict(l=40, r=20, t=50, b=40),
    legend=dict(bgcolor="rgba(0,0,0,0)", bordercolor=GRID),
)


def _apply_theme(fig: go.Figure) -> go.Figure:
    fig.update_layout(**LAYOUT_BASE)
    fig.update_xaxes(gridcolor=GRID, zerolinecolor=GRID)
    fig.update_yaxes(gridcolor=GRID, zerolinecolor=GRID)
    return fig


# ── 1. Sales Over Time (line) ──────────────────────────────────────────────
def sales_over_time(df: pd.DataFrame) -> go.Figure:
    monthly = (
        df.groupby(["YEAR_MONTH", "PRODUCTLINE"])["SALES"]
        .sum()
        .reset_index()
        .sort_values("YEAR_MONTH")
    )
    fig = px.line(
        monthly,
        x="YEAR_MONTH",
        y="SALES",
        color="PRODUCTLINE",
        title="Monthly Sales by Product Line",
        color_discrete_sequence=PALETTE,
        markers=True,
    )
    fig.update_traces(line_width=2)
    return _apply_theme(fig)


# ── 2. Sales by Product Line (bar) ────────────────────────────────────────
def sales_by_product_line(df: pd.DataFrame) -> go.Figure:
    data = (
        df.groupby("PRODUCTLINE")["SALES"]
        .sum()
        .reset_index()
        .sort_values("SALES", ascending=False)
    )
    fig = px.bar(
        data,
        x="PRODUCTLINE",
        y="SALES",
        title="Total Sales by Product Line",
        color="PRODUCTLINE",
        color_discrete_sequence=PALETTE,
        text_auto=".2s",
    )
    fig.update_traces(textposition="outside")
    return _apply_theme(fig)


# ── 3. Deal Size Distribution (pie) ───────────────────────────────────────
def deal_size_distribution(df: pd.DataFrame) -> go.Figure:
    counts = df["DEALSIZE"].value_counts().reset_index()
    counts.columns = ["DEALSIZE", "COUNT"]
    fig = px.pie(
        counts,
        names="DEALSIZE",
        values="COUNT",
        title="Deal Size Distribution",
        color_discrete_sequence=PALETTE,
        hole=0.45,
    )
    fig.update_traces(textposition="inside", textinfo="percent+label")
    return _apply_theme(fig)


# ── 4. Order Status Breakdown ─────────────────────────────────────────────
def order_status_breakdown(df: pd.DataFrame) -> go.Figure:
    data = df["STATUS"].value_counts().reset_index()
    data.columns = ["STATUS", "COUNT"]
    fig = px.bar(
        data,
        x="COUNT",
        y="STATUS",
        orientation="h",
        title="Orders by Status",
        color="STATUS",
        color_discrete_sequence=PALETTE,
        text_auto=True,
    )
    return _apply_theme(fig)


# ── 5. Top 10 Customers ───────────────────────────────────────────────────
def top_customers(df: pd.DataFrame, n: int = 10) -> go.Figure:
    data = (
        df.groupby("CUSTOMERNAME")["SALES"]
        .sum()
        .nlargest(n)
        .reset_index()
        .sort_values("SALES")
    )
    fig = px.bar(
        data,
        x="SALES",
        y="CUSTOMERNAME",
        orientation="h",
        title=f"Top {n} Customers by Revenue",
        color="SALES",
        color_continuous_scale="Blues",
        text_auto=".2s",
    )
    fig.update_coloraxes(showscale=False)
    return _apply_theme(fig)


# ── 6. Sales by Country (choropleth) ──────────────────────────────────────
def sales_by_country(df: pd.DataFrame) -> go.Figure:
    data = df.groupby("COUNTRY")["SALES"].sum().reset_index()
    fig = px.choropleth(
        data,
        locations="COUNTRY",
        locationmode="country names",
        color="SALES",
        title="Sales by Country",
        color_continuous_scale="Plasma",
    )
    fig.update_layout(
        geo=dict(
            bgcolor=BG,
            landcolor="#2a2d3a",
            lakecolor=BG,
            showframe=False,
            showcoastlines=True,
            coastlinecolor="#3a3d4a",
        ),
        coloraxis_colorbar=dict(tickfont=dict(color=TEXT), title=dict(text="Sales", font=dict(color=TEXT))),
    )
    return _apply_theme(fig)


# ── 7. Quantity vs Price scatter ──────────────────────────────────────────
def quantity_vs_price(df: pd.DataFrame) -> go.Figure:
    fig = px.scatter(
        df.sample(min(3000, len(df))),   # cap at 3k for rendering speed
        x="PRICEEACH",
        y="QUANTITYORDERED",
        color="PRODUCTLINE",
        size="SALES",
        title="Price vs Quantity (bubble = Sales)",
        color_discrete_sequence=PALETTE,
        opacity=0.7,
        hover_data=["CUSTOMERNAME", "SALES"],
    )
    return _apply_theme(fig)


# ── 8. YoY Comparison (grouped bar) ──────────────────────────────────────
def yoy_comparison(df: pd.DataFrame) -> go.Figure:
    data = (
        df.groupby(["YEAR_ID", "MONTH_ID"])["SALES"]
        .sum()
        .reset_index()
        .sort_values(["YEAR_ID", "MONTH_ID"])
    )
    data["MONTH_NAME"] = pd.to_datetime(data["MONTH_ID"], format="%m").dt.strftime("%b")
    fig = px.bar(
        data,
        x="MONTH_NAME",
        y="SALES",
        color="YEAR_ID",
        barmode="group",
        title="Year-over-Year Monthly Comparison",
        color_discrete_sequence=PALETTE,
        text_auto=".2s",
        category_orders={"MONTH_NAME": ["Jan","Feb","Mar","Apr","May","Jun",
                                         "Jul","Aug","Sep","Oct","Nov","Dec"]},
    )
    fig.update_layout(coloraxis_colorbar=None)
    return _apply_theme(fig)


# ── 9. MSRP vs Sales heatmap by product ──────────────────────────────────
def msrp_vs_sales_heatmap(df: pd.DataFrame) -> go.Figure:
    pivot = (
        df.groupby(["PRODUCTLINE", "DEALSIZE"])["SALES"]
        .sum()
        .unstack(fill_value=0)
    )
    fig = go.Figure(
        go.Heatmap(
            z=pivot.values,
            x=pivot.columns.tolist(),
            y=pivot.index.tolist(),
            colorscale="Viridis",
            text=pivot.values,
            texttemplate="%{text:,.0f}",
        )
    )
    fig.update_layout(title="Sales Heatmap: Product Line × Deal Size", **LAYOUT_BASE)
    return fig


# ── 10. Territory performance ────────────────────────────────────────────
def territory_performance(df: pd.DataFrame) -> go.Figure:
    data = (
        df.groupby(["TERRITORY", "PRODUCTLINE"])["SALES"]
        .sum()
        .reset_index()
    )
    fig = px.sunburst(
        data,
        path=["TERRITORY", "PRODUCTLINE"],
        values="SALES",
        title="Sales Sunburst: Territory → Product Line",
        color="SALES",
        color_continuous_scale="RdBu",
    )
    fig.update_layout(**LAYOUT_BASE)
    return fig
