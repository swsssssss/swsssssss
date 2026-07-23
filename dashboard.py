"""Streamlit dashboard: Pre-Order Cancel Rate."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from cancel_rate import (
    cancel_rate_by,
    daily_trend,
    filter_orders,
    load_orders,
    summary_metrics,
    top_cancelled_products,
)
from config import DEFAULT_CSV, get_data_dir

st.set_page_config(
    page_title="Cancel Rate Dashboard",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="expanded",
)

# Visual direction: cool slate + coral accent (not purple / cream / broadsheet)
st.markdown(
    """
    <style>
      @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;700&family=Fraunces:opsz,wght@9..144,600;9..144,700&display=swap');
      :root {
        --ink: #1a2332;
        --muted: #5b6b7c;
        --panel: #f3f6f9;
        --accent: #e85d4c;
        --line: #d5dee8;
      }
      html, body, [class*="css"] {
        font-family: "DM Sans", sans-serif;
        color: var(--ink);
      }
      .block-container { padding-top: 1.5rem; max-width: 1200px; }
      h1, h2, h3 {
        font-family: "Fraunces", Georgia, serif !important;
        letter-spacing: -0.02em;
      }
      div[data-testid="stMetric"] {
        background: linear-gradient(160deg, #ffffff 0%, #eef3f8 100%);
        border: 1px solid var(--line);
        border-radius: 12px;
        padding: 0.75rem 1rem;
      }
      div[data-testid="stMetric"] label { color: var(--muted) !important; }
      [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #1a2332 0%, #243447 100%);
      }
      [data-testid="stSidebar"] * { color: #e8eef5 !important; }
      .hero-kicker {
        font-size: 0.85rem;
        text-transform: uppercase;
        letter-spacing: 0.12em;
        color: var(--accent);
        font-weight: 700;
        margin-bottom: 0.25rem;
      }
    </style>
    """,
    unsafe_allow_html=True,
)


def _discover_csvs() -> list[Path]:
    data_dir = get_data_dir()
    files = sorted(data_dir.glob("*.csv"), key=lambda p: p.stat().st_mtime, reverse=True)
    if DEFAULT_CSV.exists() and DEFAULT_CSV not in files:
        files.append(DEFAULT_CSV)
    return files


@st.cache_data(show_spinner=False)
def _cached_load(path_str: str, mtime: float) -> pd.DataFrame:
    return load_orders(path_str)


def main() -> None:
    st.markdown('<div class="hero-kicker">Pre-Order Ops</div>', unsafe_allow_html=True)
    st.title("Cancel Rate Dashboard")
    st.caption(
        "Cancel rate = cancelled orders ÷ total orders. "
        "Data source: Looker CSV via `run_daily.py` download (or local upload)."
    )

    csvs = _discover_csvs()
    with st.sidebar:
        st.header("Data")
        source = st.radio("Source", ["Local data folder", "Upload CSV"], index=0)
        csv_path: Path | None = None
        uploaded = None

        if source == "Upload CSV":
            uploaded = st.file_uploader("Order CSV", type=["csv"])
        else:
            if not csvs:
                st.warning("No CSV in data/. Run download or use sample.")
            else:
                labels = [p.name for p in csvs]
                choice = st.selectbox("CSV file", labels, index=0)
                csv_path = next(p for p in csvs if p.name == choice)

        st.divider()
        st.caption(
            "Pipeline: `run_daily.py` downloads Looker CSV → "
            "this dashboard reads `data/*.csv`."
        )

    try:
        if uploaded is not None:
            tmp = get_data_dir() / "_upload_latest.csv"
            tmp.write_bytes(uploaded.getvalue())
            df = _cached_load(str(tmp), tmp.stat().st_mtime)
            used_name = uploaded.name
        elif csv_path is not None:
            df = _cached_load(str(csv_path), csv_path.stat().st_mtime)
            used_name = csv_path.name
        else:
            st.info("Select or upload a CSV to begin.")
            return
    except Exception as exc:
        st.error(f"Failed to load CSV: {exc}")
        return

    # Filters
    with st.sidebar:
        st.header("Filters")
        stores = sorted(df["store_name"].unique().tolist())
        cats = sorted(df["category"].unique().tolist())
        sel_stores = st.multiselect("Store", stores, default=stores)
        sel_cats = st.multiselect("Category", cats, default=cats)

        dated = df.dropna(subset=["order_date"])
        if not dated.empty:
            min_d = dated["order_date"].min().date()
            max_d = dated["order_date"].max().date()
            date_range = st.date_input("Order date range", value=(min_d, max_d), min_value=min_d, max_value=max_d)
            if isinstance(date_range, tuple) and len(date_range) == 2:
                start_d, end_d = date_range
            else:
                start_d, end_d = min_d, max_d
        else:
            start_d = end_d = None

    filtered = filter_orders(
        df,
        start_date=pd.Timestamp(start_d) if start_d else None,
        end_date=pd.Timestamp(end_d) + pd.Timedelta(days=1) - pd.Timedelta(seconds=1) if end_d else None,
        stores=sel_stores or None,
        categories=sel_cats or None,
    )

    st.caption(f"Loaded **{used_name}** · {len(filtered):,} / {len(df):,} orders after filters")

    m = summary_metrics(filtered)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Cancel rate", f"{m['cancel_rate_pct']:.2f}%")
    c2.metric("Cancelled / Total", f"{m['cancelled_orders']:,} / {m['total_orders']:,}")
    c3.metric("GMV cancel rate", f"{m['gmv_cancel_rate_pct']:.2f}%")
    c4.metric("Cancelled GMV (HKD)", f"{m['cancelled_gmv']:,.0f}")

    trend = daily_trend(filtered)
    by_store = cancel_rate_by(filtered, "store_name")
    by_cat = cancel_rate_by(filtered, "category")
    by_reason = cancel_rate_by(filtered[filtered["is_cancelled"]], "cancel_reason")
    top_prod = top_cancelled_products(filtered, n=10)

    left, right = st.columns(2)

    with left:
        st.subheader("Daily cancel rate")
        if trend.empty:
            st.write("No dated rows to chart.")
        else:
            fig = px.line(
                trend,
                x="order_date",
                y="cancel_rate_pct",
                markers=True,
                labels={"order_date": "Order date", "cancel_rate_pct": "Cancel rate %"},
            )
            fig.update_traces(line_color="#e85d4c", marker_color="#1a2332")
            fig.update_layout(
                margin=dict(l=10, r=10, t=10, b=10),
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
                yaxis_title="Cancel rate %",
                xaxis_title=None,
                height=320,
            )
            st.plotly_chart(fig, use_container_width=True)

    with right:
        st.subheader("Cancel rate by store")
        if by_store.empty:
            st.write("No store breakdown.")
        else:
            fig = px.bar(
                by_store,
                x="cancel_rate_pct",
                y="store_name",
                orientation="h",
                text="cancel_rate_pct",
                labels={"cancel_rate_pct": "Cancel rate %", "store_name": "Store"},
            )
            fig.update_traces(marker_color="#3d5a80", texttemplate="%{text:.1f}%", textposition="outside")
            fig.update_layout(
                margin=dict(l=10, r=40, t=10, b=10),
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
                yaxis={"categoryorder": "total ascending"},
                height=320,
                showlegend=False,
            )
            st.plotly_chart(fig, use_container_width=True)

    left2, right2 = st.columns(2)
    with left2:
        st.subheader("By category")
        if by_cat.empty:
            st.write("No category data.")
        else:
            fig = px.bar(
                by_cat,
                x="category",
                y="cancel_rate_pct",
                labels={"cancel_rate_pct": "Cancel rate %", "category": "Category"},
            )
            fig.update_traces(marker_color="#e85d4c")
            fig.update_layout(
                margin=dict(l=10, r=10, t=10, b=10),
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
                height=300,
                showlegend=False,
            )
            st.plotly_chart(fig, use_container_width=True)

    with right2:
        st.subheader("Cancel reasons")
        if by_reason.empty:
            st.write("No cancelled orders in range.")
        else:
            fig = px.pie(
                by_reason,
                names="cancel_reason",
                values="cancelled_orders",
                hole=0.45,
            )
            fig.update_layout(
                margin=dict(l=10, r=10, t=10, b=10),
                height=300,
                showlegend=True,
                legend=dict(orientation="h", y=-0.1),
            )
            st.plotly_chart(fig, use_container_width=True)

    st.subheader("Top cancelled products")
    if top_prod.empty:
        st.write("No cancelled products.")
    else:
        st.dataframe(
            top_prod.rename(
                columns={
                    "product_name": "Product",
                    "cancelled_orders": "Cancelled orders",
                    "cancelled_gmv": "Cancelled GMV (HKD)",
                }
            ),
            use_container_width=True,
            hide_index=True,
        )

    with st.expander("Detailed tables"):
        st.markdown("**By store**")
        st.dataframe(by_store, use_container_width=True, hide_index=True)
        st.markdown("**By category**")
        st.dataframe(by_cat, use_container_width=True, hide_index=True)
        st.markdown("**Daily trend**")
        st.dataframe(trend, use_container_width=True, hide_index=True)


if __name__ == "__main__":
    main()
