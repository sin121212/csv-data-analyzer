"""
Simple Streamlit Data Analysis App
Upload a CSV, explore stats, and visualize columns.
"""

from __future__ import annotations

import io
from typing import Optional

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(
    page_title="CSV Data Analyzer",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

SAMPLE_CSV = """name,age,city,salary,department,years_experience
Alice,28,New York,72000,Engineering,4
Bob,34,San Francisco,95000,Engineering,8
Carol,29,Chicago,68000,Marketing,5
David,41,New York,110000,Sales,12
Eva,25,Austin,58000,Marketing,2
Frank,37,Seattle,88000,Engineering,10
Grace,31,Chicago,74000,HR,6
Henry,45,San Francisco,125000,Sales,15
Ivy,27,Austin,61000,Engineering,3
Jack,39,New York,98000,Marketing,11
Karen,33,Seattle,82000,HR,7
Leo,30,Chicago,70000,Sales,5
Mia,26,Austin,56000,Engineering,2
Noah,42,San Francisco,115000,Engineering,14
Olivia,35,New York,90000,Marketing,9
"""


@st.cache_data(show_spinner=False)
def load_csv(file_bytes: bytes, filename: str) -> pd.DataFrame:
    """Parse uploaded or sample CSV bytes into a DataFrame."""
    buffer = io.BytesIO(file_bytes)
    lower = filename.lower()
    if lower.endswith(".tsv"):
        return pd.read_csv(buffer, sep="\t")
    if lower.endswith((".xlsx", ".xls")):
        return pd.read_excel(buffer)
    return pd.read_csv(buffer)


def numeric_columns(df: pd.DataFrame) -> list[str]:
    return df.select_dtypes(include="number").columns.tolist()


def categorical_columns(df: pd.DataFrame) -> list[str]:
    return df.select_dtypes(exclude="number").columns.tolist()


def render_overview(df: pd.DataFrame) -> None:
    st.subheader("Dataset overview")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Rows", f"{len(df):,}")
    c2.metric("Columns", f"{df.shape[1]:,}")
    c3.metric("Numeric cols", len(numeric_columns(df)))
    c4.metric("Missing cells", f"{int(df.isna().sum().sum()):,}")

    with st.expander("Column dtypes & nulls", expanded=False):
        info = pd.DataFrame(
            {
                "dtype": df.dtypes.astype(str),
                "non_null": df.notna().sum(),
                "nulls": df.isna().sum(),
                "null_%": (df.isna().mean() * 100).round(1),
                "unique": df.nunique(dropna=True),
            }
        )
        st.dataframe(info, use_container_width=True)

    st.dataframe(df, use_container_width=True, height=320)


def render_statistics(df: pd.DataFrame) -> None:
    st.subheader("Descriptive statistics")
    nums = numeric_columns(df)
    if not nums:
        st.info("No numeric columns found for statistics.")
        return
    st.dataframe(df[nums].describe().T, use_container_width=True)

    cats = categorical_columns(df)
    if cats:
        st.markdown("**Top values (categorical)**")
        col = st.selectbox("Category column", cats, key="stats_cat")
        vc = df[col].value_counts(dropna=False).head(15).reset_index()
        vc.columns = [col, "count"]
        st.dataframe(vc, use_container_width=True)


def render_stacked_bar_chart(df: pd.DataFrame) -> None:
    """Stacked bar: category on X, stack segments by another category, count or numeric agg."""
    nums = numeric_columns(df)
    cats = categorical_columns(df)

    if len(cats) < 2:
        st.warning("Need at least two categorical columns for a stacked bar chart.")
        return

    x = st.selectbox("X axis (category)", cats, key="stack_x")
    stack_options = [c for c in cats if c != x]
    stack = st.selectbox("Stack by", stack_options, key="stack_by")
    value_mode = st.selectbox(
        "Bar height",
        ["Count"] + ([f"Sum of {c}" for c in nums] + [f"Mean of {c}" for c in nums]),
        key="stack_value",
    )
    top_n = st.slider("Top X categories", 3, 30, 10, key="stack_top_n")

    work = df[[x, stack]].copy() if value_mode == "Count" else df[[x, stack, value_mode.split(" of ", 1)[1]]].copy()
    work[x] = work[x].astype(str)
    work[stack] = work[stack].astype(str)
    work = work.dropna(subset=[x, stack])

    top_x = work[x].value_counts().head(top_n).index.tolist()
    work = work[work[x].isin(top_x)]
    if work.empty:
        st.info("No data to plot after filtering.")
        return

    if value_mode == "Count":
        agg = work.groupby([x, stack], dropna=False).size().reset_index(name="value")
        y_label = "count"
        title = f"Count of {x} stacked by {stack}"
    else:
        agg_fn, y_col = value_mode.split(" of ", 1)
        agg_fn = agg_fn.lower()
        work = work.dropna(subset=[y_col])
        if work.empty:
            st.info("No numeric values to aggregate.")
            return
        agg = (
            work.groupby([x, stack], dropna=False)[y_col]
            .agg(agg_fn)
            .reset_index(name="value")
        )
        y_label = f"{agg_fn}({y_col})"
        title = f"{y_label} of {x} stacked by {stack}"

    # Keep X order by total bar height (descending)
    order = (
        agg.groupby(x)["value"].sum().sort_values(ascending=False).index.tolist()
    )
    fig = px.bar(
        agg,
        x=x,
        y="value",
        color=stack,
        barmode="stack",
        category_orders={x: order},
        labels={"value": y_label},
        title=title,
    )
    st.plotly_chart(fig, use_container_width=True)


def render_charts(df: pd.DataFrame) -> None:
    st.subheader("Charts")
    nums = numeric_columns(df)
    cats = categorical_columns(df)

    chart_type = st.selectbox(
        "Chart type",
        [
            "Histogram",
            "Box plot",
            "Scatter",
            "Bar (counts)",
            "Stacked bar",
            "Correlation heatmap",
        ],
    )

    if chart_type == "Histogram":
        if not nums:
            st.warning("Need at least one numeric column.")
            return
        col = st.selectbox("Numeric column", nums, key="hist_col")
        bins = st.slider("Bins", 5, 50, 20)
        color = st.selectbox("Color by (optional)", ["(none)"] + cats, key="hist_color")
        kwargs = {"x": col, "nbins": bins, "title": f"Distribution of {col}"}
        if color != "(none)":
            kwargs["color"] = color
        fig = px.histogram(df, **kwargs)
        st.plotly_chart(fig, use_container_width=True)

    elif chart_type == "Box plot":
        if not nums:
            st.warning("Need at least one numeric column.")
            return
        y = st.selectbox("Numeric column", nums, key="box_y")
        x = st.selectbox("Group by (optional)", ["(none)"] + cats, key="box_x")
        if x == "(none)":
            fig = px.box(df, y=y, title=f"Box plot of {y}")
        else:
            fig = px.box(df, x=x, y=y, title=f"{y} by {x}")
        st.plotly_chart(fig, use_container_width=True)

    elif chart_type == "Scatter":
        if len(nums) < 2:
            st.warning("Need at least two numeric columns.")
            return
        x = st.selectbox("X axis", nums, key="sc_x")
        y = st.selectbox("Y axis", [c for c in nums if c != x] or nums, key="sc_y")
        color = st.selectbox("Color by (optional)", ["(none)"] + cats, key="sc_color")
        size = st.selectbox("Size by (optional)", ["(none)"] + nums, key="sc_size")
        kwargs = {"x": x, "y": y, "title": f"{y} vs {x}", "hover_data": df.columns.tolist()}
        if color != "(none)":
            kwargs["color"] = color
        if size != "(none)":
            kwargs["size"] = size
        fig = px.scatter(df, **kwargs)
        st.plotly_chart(fig, use_container_width=True)

    elif chart_type == "Bar (counts)":
        if not cats:
            st.warning("Need at least one categorical column.")
            return
        col = st.selectbox("Category", cats, key="bar_col")
        top_n = st.slider("Top N", 5, 30, 10)
        counts = df[col].value_counts().head(top_n).reset_index()
        counts.columns = [col, "count"]
        fig = px.bar(counts, x=col, y="count", title=f"Top {top_n} values of {col}")
        st.plotly_chart(fig, use_container_width=True)

    elif chart_type == "Stacked bar":
        render_stacked_bar_chart(df)

    elif chart_type == "Correlation heatmap":
        if len(nums) < 2:
            st.warning("Need at least two numeric columns.")
            return
        corr = df[nums].corr(numeric_only=True)
        fig = px.imshow(
            corr,
            text_auto=".2f",
            aspect="auto",
            color_continuous_scale="RdBu_r",
            zmin=-1,
            zmax=1,
            title="Correlation matrix",
        )
        st.plotly_chart(fig, use_container_width=True)


def render_filter(df: pd.DataFrame) -> pd.DataFrame:
    st.sidebar.header("Filters")
    filtered = df.copy()

    nums = numeric_columns(df)
    cats = categorical_columns(df)

    for col in cats[:6]:  # keep sidebar usable
        values = sorted(df[col].dropna().astype(str).unique().tolist())
        if not values:
            continue
        picked = st.sidebar.multiselect(col, values, default=values, key=f"f_{col}")
        if picked and len(picked) < len(values):
            filtered = filtered[filtered[col].astype(str).isin(picked)]

    for col in nums[:6]:
        series = df[col].dropna()
        if series.empty:
            continue
        lo, hi = float(series.min()), float(series.max())
        if lo == hi:
            continue
        selected = st.sidebar.slider(col, lo, hi, (lo, hi), key=f"s_{col}")
        filtered = filtered[filtered[col].between(selected[0], selected[1])]

    st.sidebar.caption(f"Showing **{len(filtered):,}** / {len(df):,} rows")
    return filtered


def main() -> None:
    st.title("📊 CSV Data Analyzer")
    st.caption(
        "Upload a CSV (or use the sample) · explore stats · build quick charts. "
        "Ready for Streamlit Community Cloud + Docker."
    )

    st.sidebar.title("Data source")
    use_sample = st.sidebar.toggle("Use sample dataset", value=True)
    uploaded = st.sidebar.file_uploader(
        "Or upload CSV / TSV / Excel",
        type=["csv", "tsv", "xlsx", "xls"],
        disabled=use_sample,
    )

    df: Optional[pd.DataFrame] = None
    source_label = ""

    try:
        if use_sample:
            df = load_csv(SAMPLE_CSV.encode("utf-8"), "sample.csv")
            source_label = "sample employees.csv"
        elif uploaded is not None:
            df = load_csv(uploaded.getvalue(), uploaded.name)
            source_label = uploaded.name
        else:
            st.info("👈 Toggle **Use sample dataset** or upload a file to begin.")
            st.stop()
    except Exception as exc:  # noqa: BLE001 — show friendly parse errors
        st.error(f"Could not read file: {exc}")
        st.stop()

    st.sidebar.success(f"Loaded: {source_label}")
    filtered = render_filter(df)

    tab_overview, tab_stats, tab_charts, tab_download = st.tabs(
        ["Overview", "Statistics", "Charts", "Download"]
    )

    with tab_overview:
        render_overview(filtered)
    with tab_stats:
        render_statistics(filtered)
    with tab_charts:
        render_charts(filtered)
    with tab_download:
        st.subheader("Export filtered data")
        csv_bytes = filtered.to_csv(index=False).encode("utf-8")
        st.download_button(
            "Download filtered CSV",
            data=csv_bytes,
            file_name="filtered_data.csv",
            mime="text/csv",
        )
        st.dataframe(filtered.head(50), use_container_width=True)


if __name__ == "__main__":
    main()
