from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


ROOT = Path(__file__).resolve().parent
GOLD = ROOT / "data" / "gold"
ANALYTE_NAMES = {
    "CLIDUR": "Chloride",
    "PPUT": "Total phosphorus",
    "NNOTUR": "Nitrate + nitrite",
    "RSP": "Suspended solids",
}

st.set_page_config(
    page_title="Ontario Watershed Watch",
    page_icon="🌊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
      :root { --ink:#0c1b2a; --muted:#5b6b79; --accent:#d8ff4f; --teal:#1bb8a6; }
      .stApp { background:#f5f7f2; color:var(--ink); }
      [data-testid="stSidebar"] { background:#0c1b2a; }
      [data-testid="stSidebar"] * { color:#eef7f3; }
      [data-testid="stSidebar"] [data-baseweb="select"] > div {
        background:#14394a; border-color:#315869;
      }
      [data-testid="stSidebar"] [data-baseweb="select"] * {
        color:#0c1b2a !important; -webkit-text-fill-color:#0c1b2a !important;
      }
      [data-testid="stSidebar"] [role="combobox"],
      [data-testid="stSidebar"] [role="combobox"] * {
        color:#0c1b2a !important; -webkit-text-fill-color:#0c1b2a !important;
      }
      .hero {
        padding:2.2rem 2.4rem; border-radius:24px; color:white;
        background:radial-gradient(circle at 84% 18%, rgba(51,214,196,.36), transparent 29%),
                   linear-gradient(125deg,#0c1b2a 0%,#14394a 54%,#17665f 100%);
        box-shadow:0 18px 55px rgba(12,27,42,.17); margin-bottom:1.15rem;
      }
      .eyebrow { color:var(--accent); font-weight:800; letter-spacing:.12em; font-size:.78rem; }
      .hero h1 { font-size:2.7rem; margin:.4rem 0 .55rem; line-height:1.04; }
      .hero p { color:#d8e8e5; font-size:1.05rem; max-width:850px; margin:0; }
      .status-pill { display:inline-block; margin-top:1rem; padding:.38rem .72rem;
        border-radius:999px; background:rgba(216,255,79,.13);
        border:1px solid rgba(216,255,79,.55); color:#efffb6; font-size:.82rem; }
      [data-testid="stMetric"] { background:white; border:1px solid #e2e8df;
        padding:1rem 1.05rem; border-radius:16px; box-shadow:0 7px 24px rgba(12,27,42,.06); }
      [data-testid="stMetricLabel"] { color:#66766f; }
      .callout { background:#e9f7f2; border-left:5px solid #1c9f8f; border-radius:10px;
        padding:.85rem 1rem; color:#173d39; margin:.5rem 0 1rem; }
      .warning-note { background:#fff8df; border-left:5px solid #d9a514; border-radius:10px;
        padding:.85rem 1rem; color:#57460b; margin:.5rem 0 1rem; }
      .section-note { color:#65746e; margin-top:-.35rem; }
      .footer-note { color:#6b7872; font-size:.82rem; border-top:1px solid #dce4dc;
        padding-top:1rem; }
      div[data-testid="stTabs"] button { font-weight:700; }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data
def load_outputs() -> dict[str, object]:
    required = {
        "quality": GOLD / "quality_report.json",
        "highlights": GOLD / "verified_highlights.json",
        "network": GOLD / "annual_network.csv",
        "core_summary": GOLD / "core_analyte_summary.csv",
        "core_trends": GOLD / "core_annual_trends.csv",
        "latest_stations": GOLD / "latest_station_summary.csv",
        "balanced": GOLD / "balanced_site_trends.csv",
        "balanced_change": GOLD / "balanced_site_change.csv",
        "chloride": GOLD / "latest_chloride_samples.csv",
        "anomalies": GOLD / "anomaly_signals.csv",
        "pairs": GOLD / "phosphorus_solids_pairs.csv",
    }
    missing = [path for path in required.values() if not path.exists()]
    if missing:
        raise FileNotFoundError(
            "Gold outputs are missing. Run `PYTHONPATH=src python run_pipeline.py --download`."
        )
    data: dict[str, object] = {}
    for key, path in required.items():
        if path.suffix == ".json":
            data[key] = json.loads(path.read_text(encoding="utf-8"))
        else:
            read_options = {"dtype": {"station_id": "string"}} if key in {
                "latest_stations", "chloride", "anomalies", "pairs"
            } else {}
            data[key] = pd.read_csv(path, **read_options)
    for key, column in {
        "latest_stations": "latest_sample_date",
        "chloride": "sample_date",
        "anomalies": "sample_date",
        "pairs": "sample_date",
    }.items():
        data[key][column] = pd.to_datetime(data[key][column])
    return data


def style_figure(figure: go.Figure, height: int = 430) -> go.Figure:
    figure.update_layout(
        height=height,
        margin=dict(l=20, r=20, t=75, b=25),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#ffffff",
        font=dict(family="Inter, Arial, sans-serif", color="#173042"),
        title=dict(y=0.98, x=0.01, xanchor="left"),
        legend=dict(orientation="h", y=1.06, x=0.52, xanchor="left"),
    )
    figure.update_xaxes(showgrid=False)
    figure.update_yaxes(gridcolor="#e8eeea", zeroline=False)
    return figure


try:
    data = load_outputs()
except FileNotFoundError as error:
    st.error(str(error))
    st.stop()

quality = data["quality"]
highlights = data["highlights"]
latest = highlights["latest_year"]
observed_years = int(data["network"]["year"].nunique())

with st.sidebar:
    st.markdown("## 🌊 Watershed Watch")
    st.caption("Ontario environmental intelligence")
    selected_name = st.selectbox(
        "Core signal",
        list(ANALYTE_NAMES.values()),
        index=0,
    )
    selected_code = next(code for code, name in ANALYTE_NAMES.items() if name == selected_name)
    min_samples = st.slider("Minimum 2025 samples per station", 1, 12, 5)
    st.markdown("---")
    st.markdown("**Official source**")
    st.caption(f"Ontario PWQMN • {quality['source_files']} measurement files")
    st.markdown("**Coverage**")
    st.caption(f"{quality['start_date']} — {quality['end_date']}")
    st.markdown("**Interpretation**")
    st.caption("Monitoring signals only • no safe/unsafe labels")

st.markdown(
    f"""
    <section class="hero">
      <div class="eyebrow">ONTARIO ENVIRONMENTAL DATA</div>
      <h1>{observed_years} years of stream chemistry, made explorable.</h1>
      <p>A data-quality-first lakehouse and decision interface for {quality['raw_rows'] / 1_000_000:.2f} million official measurements—connecting province-wide station coverage, seasonal signals, long-run context and explainable anomaly prompts.</p>
      <div class="status-pill">VERIFIED THROUGH {pd.Timestamp(quality['end_date']):%B %d, %Y}</div>
    </section>
    """,
    unsafe_allow_html=True,
)

kpis = st.columns(4)
kpis[0].metric("Measurements", f"{quality['raw_rows'] / 1_000_000:.2f}M")
kpis[1].metric("Sampled station IDs", f"{quality['sampled_station_ids']:,}")
kpis[2].metric("Observed years", f"{observed_years:,}")
kpis[3].metric(
    "2025 mapped sites",
    f"{latest['mapped_site_labels']}/{latest['site_labels']}",
)

map_tab, trends_tab, chloride_tab, signals_tab, methods_tab = st.tabs(
    ["Station explorer", "Long view", "Winter chloride", "Signals & quality", "Methodology"]
)

with map_tab:
    st.subheader(f"2025 station explorer · {selected_name}")
    st.markdown(
        '<p class="section-note">Colour shows each station’s median analysis value, using half the detection limit for censored numeric results; marker size reflects sample count. Unmapped IDs remain in the quality totals.</p>',
        unsafe_allow_html=True,
    )
    stations = data["latest_stations"]
    mapped = stations[
        (stations["analyte_code"] == selected_code)
        & (stations["measurements"] >= min_samples)
        & stations["latitude"].notna()
        & stations["longitude"].notna()
    ].copy()
    if selected_code == "PPUT":
        mapped["display_value"] = mapped["station_median"] * 1000
        unit_label = "µg/L"
    else:
        mapped["display_value"] = mapped["station_median"]
        unit_label = "mg/L"
    mapped["colour_value"] = mapped["display_value"].clip(
        upper=mapped["display_value"].quantile(0.95)
    )
    mapped["station_label"] = mapped["waterbody_name"].fillna(mapped["station_id"])
    map_figure = px.scatter_map(
        mapped,
        lat="latitude",
        lon="longitude",
        color="colour_value",
        size="measurements",
        hover_name="station_label",
        hover_data={
            "station_id": True,
            "location_description": True,
            "display_value": ":.3f",
            "measurements": True,
            "latitude": False,
            "longitude": False,
            "colour_value": False,
        },
        color_continuous_scale=["#d7f4eb", "#1bb8a6", "#0c1b2a"],
        zoom=4.35,
        center={"lat": 46.3, "lon": -82.4},
        title=f"Mapped station medians ({unit_label}); colour capped at the 95th percentile",
    )
    map_figure.update_layout(map_style="carto-positron", coloraxis_colorbar_title=unit_label)
    st.plotly_chart(style_figure(map_figure, 570), width="stretch")

    summary = data["core_summary"].copy()
    summary["Signal"] = summary["analyte_code"].map(ANALYTE_NAMES)
    summary["Coverage"] = summary["start_date"].astype(str) + " — " + summary["end_date"].astype(str)
    summary["Measurements"] = summary["measurements"].map(lambda value: f"{value:,}")
    summary["Stations"] = summary["sampled_stations"].map(lambda value: f"{value:,}")
    st.dataframe(
        summary[["Signal", "Measurements", "Stations", "Coverage", "bdl_percent"]]
        .rename(columns={"bdl_percent": "BDL rows (%)"}),
        hide_index=True,
        width="stretch",
    )

with trends_tab:
    st.subheader("Coverage and balanced-site trends")
    network = data["network"]
    coverage_figure = go.Figure()
    coverage_figure.add_trace(
        go.Bar(x=network["year"], y=network["measurements"], name="Measurements", marker_color="#1bb8a6")
    )
    coverage_figure.add_trace(
        go.Scatter(x=network["year"], y=network["sampled_stations"], name="Sampled stations", yaxis="y2", line=dict(color="#0c1b2a", width=2.5))
    )
    coverage_figure.update_layout(
        title="Ontario stream-monitoring coverage, 1964–2025",
        yaxis=dict(title="Measurements"),
        yaxis2=dict(title="Stations", overlaying="y", side="right", showgrid=False),
        hovermode="x unified",
    )
    st.plotly_chart(style_figure(coverage_figure), width="stretch")

    balanced = data["balanced"]
    selected_trend = balanced[balanced["analyte_code"] == selected_code].copy()
    if selected_code == "PPUT":
        selected_trend["display_median"] = selected_trend["median_of_station_medians"] * 1000
        trend_unit = "µg/L"
    else:
        selected_trend["display_median"] = selected_trend["median_of_station_medians"]
        trend_unit = "mg/L"
    trend_figure = px.line(
        selected_trend,
        x="year",
        y="display_median",
        markers=True,
        title=f"Balanced-site {selected_name.lower()} profile (minimum 5 results per station-year)",
    )
    trend_figure.update_traces(line=dict(color="#0c1b2a", width=3), marker=dict(size=10, color="#1bb8a6"))
    trend_figure.update_yaxes(title=trend_unit)
    trend_figure.update_xaxes(dtick=1, title="")
    st.plotly_chart(style_figure(trend_figure, 390), width="stretch")
    st.markdown(
        '<div class="callout">Balanced-site views hold the station cohort constant across 2022–2025 and use half the detection limit for censored numeric results. They describe this monitored sample; they do not prove causation or compliance.</div>',
        unsafe_allow_html=True,
    )

with chloride_tab:
    st.subheader("The winter chloride pulse")
    chloride = data["chloride"].copy()
    chloride["site_label"] = (
        chloride["waterbody_name"].fillna(chloride["station_id"])
        + " · "
        + chloride["location_description"].fillna("")
    )
    station_rank = (
        chloride.groupby("site_label")["chloride_mg_l"].median().sort_values(ascending=False)
    )
    story_options = list(station_rank.head(12).index)
    story_site = st.selectbox("2025 high-median chloride station", story_options)
    story = chloride[chloride["site_label"] == story_site]
    chloride_figure = px.line(
        story,
        x="sample_date",
        y="chloride_mg_l",
        markers=True,
        title=story_site,
    )
    chloride_figure.update_traces(line=dict(color="#0c1b2a", width=3), marker=dict(size=9, color="#1bb8a6"))
    chloride_figure.update_yaxes(title="Chloride (mg/L)")
    chloride_figure.update_xaxes(title="")
    st.plotly_chart(style_figure(chloride_figure), width="stretch")
    st.caption("Detected, non-negative 2025 chloride results only; BDL rows are excluded from this view.")
    st.markdown(
        '<div class="warning-note">The timing is consistent with a winter salt pulse, but PWQMN measurements alone do not establish the source. This view intentionally avoids a regulatory or safe/unsafe classification.</div>',
        unsafe_allow_html=True,
    )

    pairs = data["pairs"].copy()
    pairs["phosphorus_ug_l"] = pairs["phosphorus_mg_l"] * 1000
    pair_figure = px.scatter(
        pairs,
        x="suspended_solids_mg_l",
        y="phosphorus_ug_l",
        log_x=True,
        log_y=True,
        hover_name="waterbody_name",
        color="sample_date",
        color_continuous_scale=["#d7f4eb", "#1bb8a6", "#0c1b2a"],
        title=f"Paired 2025 phosphorus and suspended-solids events · log r = {latest['log10_phosphorus_solids_correlation']:.3f}",
    )
    pair_figure.update_xaxes(title="Suspended solids (mg/L)")
    pair_figure.update_yaxes(title="Total phosphorus (µg/L)")
    st.plotly_chart(style_figure(pair_figure), width="stretch")
    st.caption("Pairs use positive, detected station-day medians for both phosphorus and suspended solids.")

with signals_tab:
    st.subheader("Explainable anomaly prompts and quality observatory")
    st.markdown(
        '<div class="warning-note">A priority signal means a 2025 daily value is far from that station’s own detected 2022–2024 baseline after a conservative MAD floor. It is an investigation prompt—not a violation or safety finding.</div>',
        unsafe_allow_html=True,
    )
    anomalies = data["anomalies"].copy()
    anomalies["Signal"] = anomalies["analyte_code"].map(ANALYTE_NAMES)
    anomalies["Station"] = anomalies["waterbody_name"].fillna(anomalies["station_id"])
    flagged = anomalies[anomalies["priority_signal"]].head(25).copy()
    flagged["Score"] = flagged["robust_deviation_score"].round(1)
    flagged["Observed"] = flagged["observed_value"].round(3)
    flagged["Baseline median"] = flagged["baseline_median"].round(3)
    st.dataframe(
        flagged[["sample_date", "Station", "Signal", "Observed", "Baseline median", "Score"]]
        .rename(columns={"sample_date": "Date"}),
        hide_index=True,
        width="stretch",
        height=390,
    )

    quality_columns = st.columns(4)
    quality_columns[0].metric("Exact duplicate rows", f"{quality['exact_duplicate_rows']:,}")
    quality_columns[1].metric("BDL flags", f"{quality['bdl_rows']:,}")
    quality_columns[2].metric("Unmatched station IDs", f"{quality['unmatched_station_ids']:,}")
    quality_columns[3].metric("Invalid dates", f"{quality['invalid_dates']:,}")

with methods_tab:
    st.subheader("Evidence before interpretation")
    left, right = st.columns(2)
    with left:
        st.markdown("#### Pipeline contract")
        st.markdown(
            """
            - Resolve the current Ontario CKAN package, then hash immutable files
            - Read 12 measurement files as strings across four schema families
            - Preserve raw units, methods, qualifiers, remarks and detection limits
            - Keep station IDs as strings and left-join coordinates
            - Convert only analyte-aware common units
            - De-duplicate exact source-row hashes before Gold aggregation
            - Publish sample counts and quality states with every analytical view
            """
        )
    with right:
        st.markdown("#### Guardrails")
        st.markdown(
            """
            - No universal safe/unsafe label
            - No threshold claim without a separately matched official objective
            - Below-detection-limit values remain explicitly flagged
            - Field and laboratory measurements retain different method context
            - Cross-year trends are descriptive and sensitive to coverage and methods
            - Anomaly signals prioritize review; they do not diagnose a cause
            """
        )

st.markdown(
    """
    <p class="footer-note">Contains information licensed under the Open Government Licence - Ontario. Source: Ontario Ministry of the Environment, Conservation and Parks, Provincial (Stream) Water Quality Monitoring Network. Independent portfolio project by Hazim Ali; not affiliated with or endorsed by the Government of Ontario.</p>
    """,
    unsafe_allow_html=True,
)
