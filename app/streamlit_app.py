"""Interactive portfolio dashboard for the urban economics research project."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "outputs" / "tables"
FIGURES = ROOT / "outputs" / "figures"
REPORT = ROOT / "output" / "pdf" / "property_prices_urban_economics_report.pdf"
NAVY, BLUE, ORANGE, PALE, TEXT = "#15324A", "#28658B", "#D27A24", "#EAF2F6", "#25313A"

st.set_page_config(
    page_title="London Property Prices & Transport", page_icon="🏙️", layout="wide"
)
st.markdown(
    f"""<style>
    .stApp {{background:#F7F9FA;color:{TEXT}}}
    [data-testid="stSidebar"] {{background:{NAVY}}}
    [data-testid="stSidebar"] * {{color:#F4F8FA!important}}
    h1,h2,h3 {{color:{NAVY};letter-spacing:-.02em}}
    div[data-testid="stMetric"] {{background:white;border:1px solid #D9E2E7;border-radius:10px;padding:14px 16px;box-shadow:0 2px 8px rgba(21,50,74,.04)}}
    div[data-testid="stMetricValue"] {{color:{NAVY}}}
    .research-callout {{background:{PALE};border-left:5px solid {BLUE};border-radius:4px;padding:16px 18px;margin:8px 0 18px;color:{TEXT}}}
    .warning-callout {{background:#FFF4E8;border-left:5px solid {ORANGE};border-radius:4px;padding:14px 18px;margin:8px 0 16px;color:{TEXT}}}
    .eyebrow {{color:{BLUE};font-weight:700;letter-spacing:.12em;font-size:.78rem;text-transform:uppercase}}
    .block-container {{padding-top:2rem;padding-bottom:3rem;max-width:1320px}}
    </style>""",
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner=False)
def read_csv(path: str) -> pd.DataFrame:
    return pd.read_csv(ROOT / path)


@st.cache_data(show_spinner=False)
def read_json(path: str) -> dict:
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def base_layout(figure: go.Figure, height: int = 430) -> go.Figure:
    figure.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="white",
        font={"family": "Arial", "color": TEXT},
        title_font={"color": NAVY, "size": 18},
        margin={"l": 20, "r": 20, "t": 55, "b": 20},
        hoverlabel={"bgcolor": "white", "font_color": TEXT},
    )
    figure.update_xaxes(gridcolor="#E3EAEE", zerolinecolor="#71808A")
    figure.update_yaxes(gridcolor="#E3EAEE", zerolinecolor="#71808A")
    return figure


def effect_plot(frame: pd.DataFrame, label: str, title: str) -> go.Figure:
    data = frame.copy()
    low = data["percentage_effect"] - data["percentage_effect_ci_low"]
    high = data["percentage_effect_ci_high"] - data["percentage_effect"]
    figure = go.Figure(
        go.Scatter(
            x=data["percentage_effect"],
            y=data[label],
            mode="markers",
            marker={"size": 10, "color": BLUE},
            error_x={
                "type": "data",
                "symmetric": False,
                "array": high,
                "arrayminus": low,
                "color": BLUE,
            },
            customdata=data[
                ["percentage_effect_ci_low", "percentage_effect_ci_high", "p_value"]
            ],
            hovertemplate=(
                "%{y}<br>Estimate: %{x:.2f}%<br>95% CI: %{customdata[0]:.2f}% to %{customdata[1]:.2f}%<br>p=%{customdata[2]:.3f}<extra></extra>"
            ),
        )
    )
    figure.add_vline(x=0, line_dash="dash", line_color="#56636C")
    figure.update_layout(
        title=title, xaxis_title="Estimated price difference (%)", yaxis_title=""
    )
    figure.update_yaxes(autorange="reversed")
    return base_layout(figure)


sample = read_csv("outputs/tables/descriptive/sample_overview.csv").iloc[0]
models = read_csv("outputs/tables/models/within_800m_effects.csv")
models["model_label"] = models["model_id"].map(
    {
        "m1_unadjusted": "Unadjusted",
        "m2_property_controls": "Property controls",
        "m3_time_controls": "+ Month effects",
        "m4_preferred": "+ LSOA fixed effects",
    }
)
model_summary = read_csv("outputs/tables/models/model_summary.csv")
robustness = read_csv("outputs/tables/robustness/robustness_main_effects.csv")
diagnostics = read_csv("outputs/tables/diagnostics/diagnostic_tests.csv")
audit = read_json("outputs/models/diagnostics_audit.json")
preferred = models.loc[models["model_id"].eq("m4_preferred")].iloc[0]

with st.sidebar:
    st.markdown("## Research platform")
    st.caption("Property prices and public transport accessibility in Greater London")
    st.divider()
    st.markdown("**Study window**  \\2021-2025")
    st.markdown("**Transactions**  \\448,455")
    st.markdown("**Geography**  \\4,993 LSOAs")
    st.markdown("**Exposure**  \\Within 800 m of a station")
    st.divider()
    st.caption(
        "All estimates are conditional associations, not causal transport effects."
    )

st.markdown(
    '<div class="eyebrow">Urban economics research</div>', unsafe_allow_html=True
)
st.title("Public transport accessibility and residential property prices")
st.caption(
    "A reproducible analysis of Greater London residential transactions, 2021-2025"
)
tabs = st.tabs(
    [
        "Executive overview",
        "Market evidence",
        "Econometric models",
        "Robustness",
        "Diagnostics",
        "Research files",
    ]
)

with tabs[0]:
    st.subheader("The adjusted station premium is small and imprecise")
    cols = st.columns(4)
    cols[0].metric("Transactions", f"{int(sample['transactions']):,}")
    cols[1].metric(
        "Median sale price", f"£{sample['median_nominal_price_gbp'] / 1000:,.0f}k"
    )
    cols[2].metric("Within 800 m", f"{sample['share_within_800m']:.1%}")
    cols[3].metric("Preferred estimate", f"{preferred['percentage_effect']:.2f}%")
    st.markdown(
        f'<div class="research-callout"><b>Preferred result.</b> After property, transaction-month and LSOA controls, properties within 800 m sold for an estimated <b>{preferred["percentage_effect"]:.2f}% more</b>. The 95% confidence interval is {preferred["percentage_effect_ci_low"]:.2f}% to {preferred["percentage_effect_ci_high"]:.2f}% (p={preferred["p_value"]:.3f}).</div>',
        unsafe_allow_html=True,
    )
    chart, text = st.columns([1.65, 1])
    with chart:
        st.plotly_chart(
            effect_plot(
                models, "model_label", "How the estimate changes with controls"
            ),
            width="stretch",
        )
    with text:
        st.markdown("### Why the estimate changes")
        st.write(
            "The raw 10.84% difference compares unlike properties and neighbourhoods. Property controls raise the coarse estimate because station-proximate sales contain many more flats. Fine LSOA controls then reduce it to 0.53%, showing that local geography explains most of the apparent premium."
        )
        st.markdown(
            '<div class="warning-callout"><b>Interpretation boundary.</b> Station placement and household sorting are not random. This analysis cannot establish that transport access caused the observed difference.</div>',
            unsafe_allow_html=True,
        )

with tabs[1]:
    yearly = read_csv("outputs/tables/descriptive/yearly_market_summary.csv")
    types = read_csv("outputs/tables/descriptive/property_type_summary.csv")
    distance = read_csv("outputs/tables/descriptive/station_distance_summary.csv")
    st.subheader("Market composition changes sharply with station distance")
    left, right = st.columns(2)
    with left:
        fig = px.bar(
            distance,
            x="station_distance_band",
            y="transactions",
            title="Transactions by nearest-station distance",
            labels={
                "station_distance_band": "Distance band",
                "transactions": "Transactions",
            },
            color_discrete_sequence=[BLUE],
        )
        st.plotly_chart(base_layout(fig), width="stretch")
    with right:
        fig = px.bar(
            distance,
            x="station_distance_band",
            y="median_nominal_price_gbp",
            title="Unadjusted median price by distance",
            labels={
                "station_distance_band": "Distance band",
                "median_nominal_price_gbp": "Median price (£)",
            },
            color_discrete_sequence=[ORANGE],
        )
        st.plotly_chart(base_layout(fig), width="stretch")
    left, right = st.columns(2)
    with left:
        fig = px.line(
            yearly,
            x="transaction_year",
            y=["median_nominal_price_gbp", "median_real_2024_price_gbp"],
            markers=True,
            title="Nominal and constant-2024 median prices",
            labels={
                "transaction_year": "Year",
                "value": "Median price (£)",
                "variable": "Series",
            },
            color_discrete_sequence=[BLUE, ORANGE],
        )
        st.plotly_chart(base_layout(fig), width="stretch")
    with right:
        fig = px.scatter(
            types,
            x="median_station_distance_m",
            y="median_nominal_price_gbp",
            size="transactions",
            color="property_type",
            title="Property type, price and station distance",
            labels={
                "median_station_distance_m": "Median station distance (m)",
                "median_nominal_price_gbp": "Median price (£)",
                "property_type": "Property type",
            },
        )
        st.plotly_chart(base_layout(fig), width="stretch")
    with st.expander("View underlying property-type summary"):
        st.dataframe(types, width="stretch", hide_index=True)

with tabs[2]:
    st.subheader("Sequential hedonic models expose geographic confounding")
    st.plotly_chart(
        effect_plot(
            models, "model_label", "Within-800 m association across specifications"
        ),
        width="stretch",
    )
    display = models[
        [
            "model_label",
            "percentage_effect",
            "percentage_effect_ci_low",
            "percentage_effect_ci_high",
            "p_value",
        ]
    ].rename(
        columns={
            "model_label": "Model",
            "percentage_effect": "Estimate (%)",
            "percentage_effect_ci_low": "95% CI low",
            "percentage_effect_ci_high": "95% CI high",
            "p_value": "p-value",
        }
    )
    st.dataframe(
        display.style.format(
            {
                "Estimate (%)": "{:.2f}",
                "95% CI low": "{:.2f}",
                "95% CI high": "{:.2f}",
                "p-value": "{:.3f}",
            }
        ),
        width="stretch",
        hide_index=True,
    )
    with st.expander("Model fit and sample details"):
        st.dataframe(model_summary, width="stretch", hide_index=True)

with tabs[3]:
    st.subheader("Alternative specifications test model dependence")
    comparable = robustness.loc[
        robustness["exposure_kind"].eq("binary")
        & ~robustness["spec_id"].eq("r13_borough_effects")
    ]
    st.plotly_chart(
        effect_plot(
            comparable, "specification_label", "Comparable station-proximity estimates"
        ),
        width="stretch",
    )
    borough = robustness.loc[robustness["spec_id"].eq("r13_borough_effects")].iloc[0]
    st.markdown(
        f'<div class="warning-callout"><b>Geographic sensitivity.</b> Borough rather than LSOA effects produce {borough["percentage_effect"]:.2f}% (95% CI {borough["percentage_effect_ci_low"]:.2f}% to {borough["percentage_effect_ci_high"]:.2f}%).</div>',
        unsafe_allow_html=True,
    )
    selected = st.selectbox(
        "Inspect a robustness specification",
        robustness["specification_label"].drop_duplicates().tolist(),
    )
    st.dataframe(
        robustness.loc[robustness["specification_label"].eq(selected)],
        width="stretch",
        hide_index=True,
    )

with tabs[4]:
    st.subheader("Diagnostics qualify the preferred estimate")
    cols = st.columns(4)
    cols[0].metric("Maximum VIF", f"{audit['maximum_vif']:.2f}")
    cols[1].metric("Proximity VIF", "1.00")
    cols[2].metric(
        "Residual Moran's I", f"{audit['spatial_autocorrelation']['moran_i']:.4f}"
    )
    cols[3].metric("EPC-eligible rows", f"{audit['epc_control_eligible_rows']:,}")
    st.dataframe(diagnostics, width="stretch", hide_index=True)
    left, right = st.columns(2)
    with left:
        st.image(
            str(FIGURES / "diagnostics" / "residual_distribution.png"),
            caption="Residual distribution and Q-Q assessment",
            width="stretch",
        )
    with right:
        st.image(
            str(FIGURES / "diagnostics" / "lsoa_residual_map.png"),
            caption="Local unexplained price dispersion",
            width="stretch",
        )
    st.markdown(
        '<div class="research-callout"><b>Diagnostic conclusion.</b> Clustered inference remains necessary. Functional-form rejection, heavy tails and modest spatial dependence call for conservative interpretation.</div>',
        unsafe_allow_html=True,
    )

with tabs[5]:
    st.subheader("Reproducible research artifacts")
    st.write(
        "The platform is generated from public-source data through a tested Python pipeline. Large source files are excluded from version control; acquisition manifests, checksums, transformations and outputs are retained."
    )
    stages = pd.DataFrame(
        [
            ("1-2", "Specification, repository and acquisition", "Complete"),
            ("3-6", "Cleaning, geography, transport and model data", "Complete"),
            ("7-8", "Descriptive analysis and models", "Complete"),
            ("9-10", "Robustness and diagnostics", "Complete"),
            ("11", "Portfolio research report", "Complete"),
            ("12", "Interactive research platform", "Complete"),
        ],
        columns=["Phase", "Deliverable", "Status"],
    )
    st.dataframe(stages, width="stretch", hide_index=True)
    st.markdown("### Downloads")
    cols = st.columns(3)
    model_path = TABLES / "models" / "within_800m_effects.csv"
    robust_path = TABLES / "robustness" / "robustness_main_effects.csv"
    cols[0].download_button(
        "Download research report",
        REPORT.read_bytes(),
        REPORT.name,
        "application/pdf",
        width="stretch",
    )
    cols[1].download_button(
        "Download model estimates",
        model_path.read_bytes(),
        model_path.name,
        "text/csv",
        width="stretch",
    )
    cols[2].download_button(
        "Download robustness results",
        robust_path.read_bytes(),
        robust_path.name,
        "text/csv",
        width="stretch",
    )
    st.code(
        "source .venv/bin/activate\nmake descriptive\nmake estimate-models\nmake robustness\nmake diagnostics\nmake report\nmake app",
        language="bash",
    )

st.divider()
st.caption(
    "HM Land Registry | ONS Postcode Directory | London NaPTAN | ONS CPI D7BT | All conclusions are non-causal."
)
