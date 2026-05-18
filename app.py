"""
app.py - Sales Intelligence Dashboard
Run with: python app.py

Features:
  • KPI header cards
  • 10 preset analytical charts
  • AI-powered on-demand chart generation (Claude via Anthropic API)
  • Sidebar filters: year, product line, country, status
  • File upload for custom datasets
  • Dark, monospaced terminal aesthetic
"""

import os
import gradio as gr
import pandas as pd
import plotly.graph_objects as go
from dotenv import load_dotenv

from data_utils import load_data, get_summary_stats, filter_dataframe
from charts import (
    sales_over_time,
    sales_by_product_line,
    deal_size_distribution,
    order_status_breakdown,
    top_customers,
    sales_by_country,
    quantity_vs_price,
    yoy_comparison,
    msrp_vs_sales_heatmap,
    territory_performance,
)
from ai_agent import generate_chart_from_prompt, check_ollama_connection

load_dotenv()

# ─── Global state ─────────────────────────────────────────────────────────────
DEFAULT_DATA = os.path.join(os.path.dirname(__file__), "sample_data.csv")
_df_cache: dict[str, pd.DataFrame] = {}


def _get_df(filepath: str | None = None) -> pd.DataFrame:
    key = filepath or DEFAULT_DATA
    if key not in _df_cache:
        _df_cache[key] = load_data(key)
    return _df_cache[key]


# ─── Filter helpers ──────────────────────────────────────────────────────────
def get_filter_choices(filepath: str | None = None):
    df = _get_df(filepath)
    years        = sorted(df["YEAR_ID"].unique().tolist())
    product_lines = sorted(df["PRODUCTLINE"].unique().tolist())
    countries    = sorted(df["COUNTRY"].unique().tolist())
    statuses     = sorted(df["STATUS"].unique().tolist())
    return years, product_lines, countries, statuses


def apply_filters(years, product_lines, countries, statuses, filepath):
    df = _get_df(filepath)
    return filter_dataframe(
        df,
        years=years or None,
        product_lines=product_lines or None,
        countries=countries or None,
        statuses=statuses or None,
    )


# ─── KPI Card builder ────────────────────────────────────────────────────────
def build_kpi_html(df: pd.DataFrame) -> str:
    s = get_summary_stats(df)
    cards = [
        ("💰 Total Revenue",     f"${s['total_sales']:,.0f}"),
        ("📦 Unique Orders",     f"{s['total_orders']:,}"),
        ("🏢 Customers",         f"{s['total_customers']:,}"),
        ("📊 Avg Order Value",   f"${s['avg_order_value']:,.0f}"),
        ("🏆 Top Product Line",  s["top_product_line"]),
        ("🌍 Top Country",       s["top_country"]),
    ]
    items = "".join(
        f"""<div style="background:#1a1d27;border:1px solid #2a2d3a;border-radius:8px;
                        padding:16px 20px;min-width:160px;flex:1;">
              <div style="color:#6c7280;font-size:11px;letter-spacing:0.08em;
                          font-family:'IBM Plex Mono',monospace;margin-bottom:6px;">{label}</div>
              <div style="color:#e8e9f0;font-size:22px;font-weight:700;
                          font-family:'IBM Plex Mono',monospace;">{value}</div>
            </div>"""
        for label, value in cards
    )
    return (
        f'<div style="display:flex;gap:12px;flex-wrap:wrap;padding:4px 0;">{items}</div>'
    )


# ─── Refresh all charts ──────────────────────────────────────────────────────
def refresh_dashboard(years, product_lines, countries, statuses, filepath):
    df = apply_filters(years, product_lines, countries, statuses, filepath)
    kpi = build_kpi_html(df)
    return (
        kpi,
        sales_over_time(df),
        sales_by_product_line(df),
        deal_size_distribution(df),
        order_status_breakdown(df),
        top_customers(df),
        sales_by_country(df),
        quantity_vs_price(df),
        yoy_comparison(df),
        msrp_vs_sales_heatmap(df),
        territory_performance(df),
    )


# ─── File upload handler ─────────────────────────────────────────────────────
def handle_upload(file_obj, years, product_lines, countries, statuses):
    if file_obj is None:
        return gr.update(), gr.update(), gr.update(), gr.update()
    filepath = file_obj.name
    _df_cache.clear()  # bust cache
    new_years, new_pls, new_countries, new_statuses = get_filter_choices(filepath)
    return (
        gr.update(choices=new_years, value=new_years),
        gr.update(choices=new_pls, value=new_pls),
        gr.update(choices=new_countries, value=new_countries),
        gr.update(choices=new_statuses, value=new_statuses),
    )


# ─── AI chart generation ─────────────────────────────────────────────────────
def handle_ai_prompt(prompt, years, product_lines, countries, statuses, filepath, history):
    if not prompt.strip():
        return None, "Please enter a prompt.", history

    ok, msg = check_ollama_connection()
    if not ok:
        return None, f"⚠️ {msg}", history

    df = apply_filters(years, product_lines, countries, statuses, filepath)
    fig, status, updated_history = generate_chart_from_prompt(prompt, df, history or [])
    return fig, status, updated_history


def clear_ai_history():
    return None, "History cleared.", []


# ─── CSS ─────────────────────────────────────────────────────────────────────
CUSTOM_CSS = """
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;700&display=swap');

body, .gradio-container {
    background: #0f1117 !important;
    font-family: 'IBM Plex Mono', monospace !important;
    color: #e8e9f0 !important;
}

.gr-panel, .gr-box, .gr-form, .gr-block {
    background: #1a1d27 !important;
    border-color: #2a2d3a !important;
}

h1, h2, h3, label, .label-wrap span {
    color: #e8e9f0 !important;
    font-family: 'IBM Plex Mono', monospace !important;
}

.gr-button-primary {
    background: linear-gradient(135deg, #4f46e5, #7c3aed) !important;
    border: none !important;
    font-family: 'IBM Plex Mono', monospace !important;
    font-weight: 700 !important;
    letter-spacing: 0.04em !important;
}

.gr-button {
    background: #1a1d27 !important;
    border: 1px solid #2a2d3a !important;
    color: #e8e9f0 !important;
    font-family: 'IBM Plex Mono', monospace !important;
}

.gr-input, .gr-textarea, input, textarea {
    background: #0f1117 !important;
    border: 1px solid #2a2d3a !important;
    color: #e8e9f0 !important;
    font-family: 'IBM Plex Mono', monospace !important;
}

footer { display: none !important; }

.tab-selected {
    border-bottom: 2px solid #7c3aed !important;
    color: #7c3aed !important;
}

.section-title {
    font-size: 13px;
    letter-spacing: 0.12em;
    color: #6c7280;
    text-transform: uppercase;
    margin-bottom: 8px;
    padding-bottom: 4px;
    border-bottom: 1px solid #2a2d3a;
}

.ai-status {
    font-size: 12px;
    color: #6c7280;
    font-family: 'IBM Plex Mono', monospace;
}

/* Better checkbox containers */
.gr-checkboxgroup {
    background: #141824 !important;
    border: 1px solid #2a2d3a !important;
    border-radius: 8px !important;
    padding: 10px !important;
}

/* Checkbox visibility fix */
input[type="checkbox"] {
    accent-color: #7c3aed !important;
    width: 16px !important;
    height: 16px !important;
    cursor: pointer;
}

/* Checkbox labels */
.checkbox-group label,
.gr-checkbox label {
    color: #e8e9f0 !important;
    font-size: 13px !important;
}

/* Selected checkbox glow */
input[type="checkbox"]:checked {
    box-shadow: 0 0 6px #7c3aed !important;
}
"""


# ─── Build Gradio UI ─────────────────────────────────────────────────────────
def build_app():
    years_default, pl_default, country_default, status_default = get_filter_choices()

    with gr.Blocks(
        css=CUSTOM_CSS,
        title="Sales Intelligence Dashboard",
        theme=gr.themes.Base(
            primary_hue="violet",
            neutral_hue="slate",
            font=[gr.themes.GoogleFont("IBM Plex Mono"), "monospace"],
        ),
    ) as demo:

        # ── Header ────────────────────────────────────────────────────────
        gr.HTML("""
        <div style="padding: 24px 0 8px 0; border-bottom: 1px solid #2a2d3a; margin-bottom: 20px;">
          <div style="display:flex; align-items:center; gap:14px;">
            <div style="width:36px;height:36px;background:linear-gradient(135deg,#4f46e5,#7c3aed);
                        border-radius:8px;display:flex;align-items:center;justify-content:center;
                        font-size:18px;">📈</div>
            <div>
              <h1 style="margin:0;font-size:22px;font-weight:700;letter-spacing:0.05em;
                         color:#e8e9f0;font-family:'IBM Plex Mono',monospace;">
                SALES INTELLIGENCE DASHBOARD
              </h1>
              <div style="color:#6c7280;font-size:11px;letter-spacing:0.1em;margin-top:2px;">
                POWERED BY CLAUDE AI · PLOTLY · GRADIO
              </div>
            </div>
          </div>
        </div>
        """)

        # ── Shared state ──────────────────────────────────────────────────
        ai_history   = gr.State([])
        active_file  = gr.State(DEFAULT_DATA)

        with gr.Row():

            # ── Sidebar ───────────────────────────────────────────────────
            with gr.Column(scale=1, min_width=220):
                gr.HTML('<div class="section-title">📁 Data Source</div>')
                file_upload = gr.File(
                    label="Upload CSV",
                    file_types=[".csv"],
                    type="filepath",
                )

                gr.HTML('<div class="section-title" style="margin-top:16px;">🔍 Filters</div>')

                filter_year = gr.CheckboxGroup(
                    label="Year",
                    choices=years_default,
                    value=years_default,
                )
                filter_pl = gr.CheckboxGroup(
                    label="Product Line",
                    choices=pl_default,
                    value=pl_default,
                )
                filter_country = gr.CheckboxGroup(
                    label="Country",
                    choices=country_default,
                    value=country_default,
                )
                filter_status = gr.CheckboxGroup(
                    label="Order Status",
                    choices=status_default,
                    value=status_default,
                )
                apply_btn = gr.Button("▶  Apply Filters", variant="primary")

            # ── Main content ──────────────────────────────────────────────
            with gr.Column(scale=5):

                # KPI Cards
                kpi_html = gr.HTML(build_kpi_html(_get_df()))

                with gr.Tabs():

                    # ── Tab 1: Sales Trends ───────────────────────────────
                    with gr.Tab("📈 Trends"):
                        plot_timeline = gr.Plot(
                            value=sales_over_time(_get_df()),
                            label="Monthly Sales",
                        )
                        with gr.Row():
                            plot_yoy = gr.Plot(
                                value=yoy_comparison(_get_df()),
                                label="YoY Comparison",
                            )

                    # ── Tab 2: Product Analysis ───────────────────────────
                    with gr.Tab("🛍️ Products"):
                        with gr.Row():
                            plot_product_bar = gr.Plot(
                                value=sales_by_product_line(_get_df()),
                                label="By Product Line",
                            )
                            plot_deal_pie = gr.Plot(
                                value=deal_size_distribution(_get_df()),
                                label="Deal Sizes",
                            )
                        with gr.Row():
                            plot_heatmap = gr.Plot(
                                value=msrp_vs_sales_heatmap(_get_df()),
                                label="Product × Deal Size Heatmap",
                            )

                    # ── Tab 3: Customers & Geo ────────────────────────────
                    with gr.Tab("🌍 Geo & Customers"):
                        plot_map = gr.Plot(
                            value=sales_by_country(_get_df()),
                            label="World Map",
                        )
                        with gr.Row():
                            plot_top_cust = gr.Plot(
                                value=top_customers(_get_df()),
                                label="Top Customers",
                            )
                            plot_territory = gr.Plot(
                                value=territory_performance(_get_df()),
                                label="Territory Sunburst",
                            )

                    # ── Tab 4: Order Analysis ─────────────────────────────
                    with gr.Tab("📦 Orders"):
                        with gr.Row():
                            plot_status  = gr.Plot(
                                value=order_status_breakdown(_get_df()),
                                label="Order Status",
                            )
                            plot_scatter = gr.Plot(
                                value=quantity_vs_price(_get_df()),
                                label="Price vs Quantity",
                            )

                    # ── Tab 5: AI Chart Builder ───────────────────────────
                    with gr.Tab("🤖 AI Chart Builder"):
                        gr.HTML("""
                        <div style="background:#1a1d27;border:1px solid #2a2d3a;border-radius:8px;
                                    padding:14px 16px;margin-bottom:16px;">
                          <div style="font-size:13px;color:#e8e9f0;margin-bottom:6px;font-weight:700;">
                            ✨ Ask for any visualisation in plain English
                          </div>
                          <div style="font-size:11px;color:#6c7280;line-height:1.6;">
                            Powered by <b style="color:#a78bfa;">Ollama (local LLM)</b> — no API key needed.<br>
                            Examples: &nbsp;"Show top 5 customers by sales as a horizontal bar" &nbsp;·&nbsp;
                            "Sales trend for Classic Cars in 2004" &nbsp;·&nbsp;
                            "Compare quarterly revenue across territories" &nbsp;·&nbsp;
                            "Heatmap of deals per country and product line"
                          </div>
                        </div>
                        """)
                        ai_prompt = gr.Textbox(
                            placeholder="Describe the chart you want…",
                            label="Your Prompt",
                            lines=2,
                            max_lines=4,
                        )
                        with gr.Row():
                            ai_submit  = gr.Button("⚡ Generate Chart", variant="primary", scale=3)
                            ai_clear   = gr.Button("🗑 Clear History", scale=1)

                        ai_status = gr.Markdown("", elem_classes=["ai-status"])
                        ai_plot   = gr.Plot(label="AI Generated Chart")

        # ── Wire up Apply Filters ─────────────────────────────────────────
        filter_inputs  = [filter_year, filter_pl, filter_country, filter_status, active_file]
        chart_outputs  = [
            kpi_html,
            plot_timeline, plot_product_bar, plot_deal_pie, plot_status,
            plot_top_cust, plot_map, plot_scatter, plot_yoy,
            plot_heatmap, plot_territory,
        ]

        apply_btn.click(
            fn=refresh_dashboard,
            inputs=filter_inputs,
            outputs=chart_outputs,
        )

        # ── Wire up File Upload ───────────────────────────────────────────
        file_upload.change(
            fn=handle_upload,
            inputs=[file_upload, filter_year, filter_pl, filter_country, filter_status],
            outputs=[filter_year, filter_pl, filter_country, filter_status],
        )

        # ── Wire up AI ────────────────────────────────────────────────────
        ai_submit.click(
            fn=handle_ai_prompt,
            inputs=[ai_prompt, filter_year, filter_pl, filter_country, filter_status,
                    active_file, ai_history],
            outputs=[ai_plot, ai_status, ai_history],
        )
        ai_prompt.submit(
            fn=handle_ai_prompt,
            inputs=[ai_prompt, filter_year, filter_pl, filter_country, filter_status,
                    active_file, ai_history],
            outputs=[ai_plot, ai_status, ai_history],
        )
        ai_clear.click(
            fn=clear_ai_history,
            outputs=[ai_plot, ai_status, ai_history],
        )

    return demo

# ─── Entry point ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    demo = build_app()
    demo.launch(
        server_name="0.0.0.0",
        server_port=7861,
        share=False,
        show_error=True,
        favicon_path=None,
    )
