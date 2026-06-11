import streamlit as st
import pandas as pd
import plotly.express as px
from plotly.subplots import make_subplots
import plotly.graph_objects as go

st.set_page_config(
    page_title="Protector Case Dashboard",
    page_icon="📊",
    layout="wide",
)

# -----------------------------
# Theme
# -----------------------------
PROTECTOR_PRIMARY = "#393F4C"
PROTECTOR_ACCENT = "#D97A28"

COLOR_MAP = {
    "Client 18": PROTECTOR_ACCENT,
    "Others": PROTECTOR_PRIMARY,
}

st.markdown(
    f"""
    <style>
    section[data-testid="stSidebar"] {{
        background-color: {PROTECTOR_PRIMARY};
    }}

    section[data-testid="stSidebar"] * {{
        color: white;
    }}

    section[data-testid="stSidebar"] input {{
        color: {PROTECTOR_PRIMARY} !important;
        -webkit-text-fill-color: {PROTECTOR_PRIMARY} !important;
    }}

    section[data-testid="stSidebar"] [data-baseweb="select"] *,
    section[data-testid="stSidebar"] [data-baseweb="popover"] *,
    section[data-testid="stSidebar"] div[role="listbox"] * {{
        color: {PROTECTOR_PRIMARY} !important;
        -webkit-text-fill-color: {PROTECTOR_PRIMARY} !important;
    }}

    section[data-testid="stSidebar"] [data-baseweb="select"] svg {{
        color: {PROTECTOR_PRIMARY} !important;
        fill: {PROTECTOR_PRIMARY} !important;
    }}

    .block-container {{
        padding-top: 1.1 rem;
    }}

    main [data-testid="stMetric"] {{
        background-color: #F5F6F8;
        border-left: 4px solid {PROTECTOR_ACCENT};
        padding: 10px;
        border-radius: 8px;
    }}

    button[data-baseweb="tab"],
    button[data-baseweb="tab"] p {{
        color: {PROTECTOR_PRIMARY} !important;
        font-weight: 600;
        background-color: transparent;
    }}

    button[data-baseweb="tab"][aria-selected="true"],
    button[data-baseweb="tab"][aria-selected="true"] p {{
        color: {PROTECTOR_ACCENT} !important;
        font-weight: 700;
    }}

    div[data-baseweb="tab-highlight"] {{
        background-color: {PROTECTOR_ACCENT} !important;
    }}

    .stButton button[kind="primary"] {{
        background-color: {PROTECTOR_ACCENT} !important;
        border-color: {PROTECTOR_ACCENT} !important;
        color: white !important;
    }}

    .stButton button[kind="primary"]:hover {{
        background-color: #C56E24 !important;
        border-color: #C56E24 !important;
        color: white !important;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)


def style_plot(fig):
    fig.update_layout(
        plot_bgcolor="white",
        paper_bgcolor="white",
        font=dict(color=PROTECTOR_PRIMARY),
    )
    return fig


def format_number(value):
    return f"{value:,.0f}"


def load_data():
    objects_df = pd.read_csv("data/processed/objects_final.csv")
    claims_df = pd.read_excel(
        "data/raw/Case - Datasett -Analytics and AI Solutions Engineer.xlsx",
        sheet_name="Claims",
        header=2,
    )

    objects_df["Client"] = objects_df["Client"].astype(str).str.strip()
    objects_df["Uwcategory"] = objects_df["Uwcategory"].fillna("Unknown")
    objects_df["Arsmodell"] = pd.to_numeric(objects_df["Arsmodell"], errors="coerce")

    claims_df["CLIENT"] = claims_df["CLIENT"].astype(str).str.strip()
    claims_df["Incurred adj"] = pd.to_numeric(claims_df["Incurred adj"], errors="coerce")
    claims_df["CLAIM_YEAR"] = pd.to_numeric(claims_df["CLAIM_YEAR"], errors="coerce")

    return objects_df, claims_df


def build_client_summary(objects_df, claims_df):
    fleet_summary = (
        objects_df.groupby("Client")
        .agg(
            vehicle_count=("Client", "size"),
            number_of_categories=("Uwcategory", "nunique"),
            avg_model_year=("Arsmodell", "mean"),
        )
        .reset_index()
    )

    claim_summary = (
        claims_df.groupby("CLIENT")
        .agg(
            claim_count=("Incurred adj", "count"),
            total_claim_cost=("Incurred adj", "sum"),
        )
        .reset_index()
        .rename(columns={"CLIENT": "Client"})
    )

    summary = fleet_summary.merge(claim_summary, on="Client", how="left")
    summary[["claim_count", "total_claim_cost"]] = summary[["claim_count", "total_claim_cost"]].fillna(0)

    summary["claim_frequency"] = summary["claim_count"] / summary["vehicle_count"]
    summary["average_claim_cost"] = summary["total_claim_cost"] / summary["claim_count"].replace(0, pd.NA)
    summary["average_claim_cost"] = summary["average_claim_cost"].fillna(0)
    summary["loss_per_vehicle"] = summary["total_claim_cost"] / summary["vehicle_count"]
    summary["estimated_premium"] = summary["total_claim_cost"] * 1.20
    summary["client_group"] = summary["Client"].apply(lambda x: "Client 18" if x == "Client - 18" else "Others")

    return summary


def make_ranking_chart(client_summary, metric_col, label_col, title, number_format, avg_label):
    rank_col = f"{metric_col}_rank"
    client_summary[rank_col] = client_summary[metric_col].rank(method="min", ascending=False)

    client_18_rank = int(client_summary.loc[client_summary["Client"] == "Client - 18", rank_col].iloc[0])
    rank_min = max(1, client_18_rank - 7)
    rank_max = client_18_rank + 7

    ranking_data = client_summary[client_summary[rank_col].between(rank_min, rank_max)].sort_values(
        metric_col,
        ascending=True,
    )
    ranking_data = ranking_data.copy()
    ranking_data["bar_label"] = ranking_data[metric_col].map(number_format)
    portfolio_avg = client_summary[metric_col].mean()

    fig = px.bar(
        ranking_data,
        x=metric_col,
        y="Client",
        orientation="h",
        color="client_group",
        color_discrete_map=COLOR_MAP,
        text="bar_label",
        title=title,
        labels={metric_col: label_col, "Client": "Client", "client_group": "Group"},
    )

    fig.update_traces(textposition="outside")
    fig.update_yaxes(
        categoryorder="array",
        categoryarray=ranking_data.sort_values(metric_col, ascending=True)["Client"].tolist(),
    )
    fig.update_layout(xaxis_range=[0, max(ranking_data[metric_col].max(), portfolio_avg) * 1.15])
    fig.add_vline(
        x=portfolio_avg,
        line_dash="dash",
        line_color=PROTECTOR_ACCENT,
        annotation_text=f"{avg_label} ({number_format(portfolio_avg)})",
        annotation_position="top",
    )

    return style_plot(fig)


objects, claims = load_data()
client_summary = build_client_summary(objects, claims)

# -----------------------------
# Sidebar
# -----------------------------
st.sidebar.markdown("<h2 style='margin-top: 0; margin-bottom: 0.25rem;'>PROTECTOR</h2>", unsafe_allow_html=True)
st.sidebar.caption("We are the Challenger")
st.sidebar.markdown("<div style='height: 0.5rem;'></div>", unsafe_allow_html=True)
st.sidebar.subheader("Client Search")

client_options = sorted(client_summary["Client"].dropna().tolist())
client_select_container = st.sidebar.container()

st.sidebar.markdown("<div style='height: 0.5rem;'></div>", unsafe_allow_html=True)

min_premium = float(client_summary["estimated_premium"].min())
max_premium = float(client_summary["estimated_premium"].max())

premium_range = st.sidebar.slider(
    "Pricing Range",
    min_value=min_premium,
    max_value=max_premium,
    value=(min_premium, max_premium),
    step=10000.0,
    format="NOK %.0f",
)

status_filter = st.sidebar.selectbox(
    "Decision Status",
    ["All", "Reviewing", "Confirmed", "Flagged"],
)

filtered_clients = client_summary[client_summary["estimated_premium"].between(premium_range[0], premium_range[1])].copy()

if status_filter != "All":
    filtered_clients = filtered_clients[
        filtered_clients["Client"].apply(
            lambda client: st.session_state.get(f"decision_status_{client}", "Reviewing") == status_filter
        )
    ]

filtered_client_options = filtered_clients["Client"].tolist()

if not filtered_client_options:
    st.sidebar.warning("No clients match the selected filters. Showing all clients instead.")
    filtered_client_options = client_options

if "selected_client" not in st.session_state:
    st.session_state["selected_client"] = (
        "Client - 18" if "Client - 18" in filtered_client_options else filtered_client_options[0]
    )

if st.session_state["selected_client"] not in filtered_client_options:
    st.session_state["selected_client"] = filtered_client_options[0]

selected_client_index = filtered_client_options.index(st.session_state["selected_client"])
selected_client = client_select_container.selectbox(
    "Current Selected Client",
    filtered_client_options,
    index=selected_client_index,
    key="selected_client",
)

st.sidebar.caption(f"Showing {len(filtered_client_options)} of {len(client_options)} clients")

# -----------------------------
# Selected client data
# -----------------------------
client_objects = objects[objects["Client"] == selected_client].copy()
client_claims = claims[claims["CLIENT"] == selected_client].copy()

fleet_size = len(client_objects)
total_claim_count = len(client_claims)
total_historical_loss = client_claims["Incurred adj"].sum()

historical_claim_frequency = total_claim_count / fleet_size if fleet_size else 0
historical_average_claim_cost = total_historical_loss / total_claim_count if total_claim_count else 0

tab_client, tab_benchmark = st.tabs(["Client Overview", "Portfolio Benchmark"])

with tab_client:
    st.header("Fleet Overview")

    avg_vehicle_age = 2026 - client_objects["Arsmodell"].mean()
    category_distribution = client_objects["Uwcategory"].value_counts(normalize=True)
    top_category = category_distribution.index[0]

    col1, col2, col3 = st.columns(3)
    col1.metric("Fleet Size", f"{fleet_size:,.0f}")
    col2.metric("Average Vehicle Age", f"{avg_vehicle_age:.1f} Y")
    col3.metric("Top Vehicle Category", top_category)

    vehicle_by_category = client_objects.groupby("Uwcategory").size().reset_index(name="vehicle_count")
    vehicle_by_category["percentage"] = vehicle_by_category["vehicle_count"] / vehicle_by_category["vehicle_count"].sum()
    vehicle_by_category = vehicle_by_category.sort_values("percentage", ascending=True)

    fig_vehicle = px.bar(
        vehicle_by_category,
        x="percentage",
        y="Uwcategory",
        orientation="h",
        title="Vehicle Composition (%)",
        text=vehicle_by_category["percentage"].map(lambda x: f"{x:.0%}"),
    )
    fig_vehicle.update_xaxes(tickformat=".0%")
    fig_vehicle.update_traces(textposition="outside", marker_color=PROTECTOR_PRIMARY)
    st.plotly_chart(style_plot(fig_vehicle), use_container_width=True)

    st.header("Historical Claims Overview")

    col1, col2, col3 = st.columns(3)
    col1.metric("Claim Frequency", f"{historical_claim_frequency:.2f}")
    col2.metric("Average Claim Cost", f"{historical_average_claim_cost:,.0f}")
    col3.metric("Total Historical Loss", f"{total_historical_loss:,.0f}")

    claim_trend = (
        client_claims.groupby("CLAIM_YEAR")
        .agg(total_incurred=("Incurred adj", "sum"), claim_count=("Incurred adj", "count"))
        .reset_index()
        .sort_values("CLAIM_YEAR")
    )

    fig_trend = make_subplots(specs=[[{"secondary_y": True}]])
    fig_trend.add_trace(
        go.Scatter(
            x=claim_trend["CLAIM_YEAR"],
            y=claim_trend["total_incurred"],
            name="Total Incurred adj",
            mode="lines+markers",
            line=dict(color=PROTECTOR_PRIMARY, width=3),
        ),
        secondary_y=False,
    )
    fig_trend.add_trace(
        go.Scatter(
            x=claim_trend["CLAIM_YEAR"],
            y=claim_trend["claim_count"],
            name="Claim Count",
            mode="lines+markers",
            line=dict(color=PROTECTOR_ACCENT, width=3),
        ),
        secondary_y=True,
    )
    fig_trend.update_layout(title="Claims Trend Over Time")
    fig_trend.update_xaxes(title_text="Claim Year")
    fig_trend.update_yaxes(title_text="Total Incurred adj", secondary_y=False)
    fig_trend.update_yaxes(title_text="Claim Count", secondary_y=True)
    st.plotly_chart(style_plot(fig_trend), use_container_width=True)

with tab_benchmark:
    st.header("Fleet Overview Benchmark")

    fig_fleet_ranking = make_ranking_chart(
        client_summary=client_summary,
        metric_col="vehicle_count",
        label_col="Number of Vehicles",
        title="Fleet Size Ranking",
        number_format=format_number,
        avg_label="Portfolio Avg Fleet Size",
    )
    st.plotly_chart(fig_fleet_ranking, use_container_width=True)

    top_clients = client_summary.sort_values("vehicle_count", ascending=False).head(5)["Client"].tolist()
    comparison_clients = sorted(set(top_clients + ["Client - 18"]))

    composition = (
        objects[objects["Client"].isin(comparison_clients)]
        .groupby(["Client", "Uwcategory"])
        .size()
        .reset_index(name="vehicle_count")
    )
    composition["category_share"] = composition["vehicle_count"] / composition.groupby("Client")["vehicle_count"].transform("sum")

    fig_composition = px.bar(
        composition,
        x="Client",
        y="category_share",
        color="Uwcategory",
        color_discrete_sequence=px.colors.qualitative.T10,
        title="Vehicle Composition by Client",
        labels={"Client": "Client", "category_share": "Share of Fleet", "Uwcategory": "Vehicle Category"},
    )
    fig_composition.update_yaxes(tickformat=".0%")
    st.plotly_chart(style_plot(fig_composition), use_container_width=True)

    st.header("Claims Benchmark")

    fig_claims_scatter = px.scatter(
        client_summary,
        x="claim_frequency",
        y="average_claim_cost",
        size="vehicle_count",
        color="client_group",
        color_discrete_map=COLOR_MAP,
        hover_data=["Client", "vehicle_count", "claim_count", "total_claim_cost", "loss_per_vehicle"],
        title="Claims Benchmark: Frequency vs Severity",
        labels={
            "claim_frequency": "Claim Frequency",
            "average_claim_cost": "Average Claim Cost",
            "vehicle_count": "Fleet Size",
            "client_group": "Group",
        },
    )

    fig_claims_scatter.add_vline(
        x=client_summary["claim_frequency"].mean(),
        line_dash="dash",
        line_color=PROTECTOR_ACCENT,
        annotation_text="Portfolio Avg Frequency",
    )
    fig_claims_scatter.add_hline(
        y=client_summary["average_claim_cost"].mean(),
        line_dash="dash",
        line_color=PROTECTOR_ACCENT,
        annotation_text="Portfolio Avg Severity",
    )
    st.plotly_chart(style_plot(fig_claims_scatter), use_container_width=True)

st.divider()

# -----------------------------
# Pricing Engine
# -----------------------------
st.header("Pricing Engine")

col1, col2, col3 = st.columns(3)

assumed_claim_frequency = col1.number_input(
    "Assumed Claim Frequency",
    min_value=0.0,
    value=float(historical_claim_frequency),
    step=0.01,
    help="""Expected number of claims per vehicle
    = total_claim_count / fleet_size""",
    key=f"claim_frequency_{selected_client}",
)

assumed_average_claim_cost = col2.number_input(
    "Assumed Average Claim Cost",
    min_value=0.0,
    value=float(historical_average_claim_cost),
    step=1000.0,
    help="""Expected average cost per claim
    = total_claim_cost(Incurred adjusted) / total_claim_count""",
    key=f"average_claim_cost_{selected_client}",
)

profit_margin = col3.number_input(
    "Desired Profit Margin",
    min_value=0,
    max_value=100,
    value=20,
    step=1,
    help="""Target profit margin added on top of expected claim cost
    = (Fleet Premium - Expected Loss) / Expected Loss""",
    key=f"profit_margin_{selected_client}",
)

expected_claim_count = fleet_size * assumed_claim_frequency
expected_claim_cost = expected_claim_count * assumed_average_claim_cost
recommended_fleet_premium = expected_claim_cost * (1 + profit_margin / 100)
recommended_premium_per_vehicle = recommended_fleet_premium / fleet_size if fleet_size else 0

col1, col2 = st.columns(2)
col1.metric("Expected Claims", f"{expected_claim_count:,.1f}")
col2.metric("Expected Loss", f"{expected_claim_cost:,.0f}")

col3, col4 = st.columns(2)
col3.metric("Fleet Premium", f"{recommended_fleet_premium:,.0f}")
col4.metric("Premium per Vehicle", f"{recommended_premium_per_vehicle:,.0f}")

with st.expander("Show raw formula text"):
    st.info(f"""
        **Pricing Formula**

        Expected Claims = Fleet Size * Assumed Claim Frequency
        = {fleet_size:,.0f} × {assumed_claim_frequency:.2f} = {expected_claim_count:,.1f} NOK

        Expected Loss = Fleet Size * Assumed Average Claim Cost
        = {expected_claim_count:,.1f} × {assumed_average_claim_cost:,.0f} = {expected_claim_cost:,.0f} NOK

        Fleet Premium = Expected Loss × (1 + Profit Margin)
        = {expected_claim_cost:,.0f} × (1 + {profit_margin}%) = {recommended_fleet_premium:,.0f} NOK

        Premium per Vehicle = Fleet Premium / Fleet Size = {recommended_fleet_premium:,.0f} / {fleet_size:,.0f} = {recommended_premium_per_vehicle:,.0f} NOK
        """)

decision_key = f"decision_status_{selected_client}"
st.session_state.setdefault(decision_key, "Reviewing")

decision_col1, decision_col2 = st.columns(2)

with decision_col1:
    if st.button("Confirm Price", type="primary", use_container_width=True):
        st.session_state[decision_key] = "Confirmed"
        st.rerun()

with decision_col2:
    if st.button("Flag for Review", use_container_width=True):
        st.session_state[decision_key] = "Flagged"
        st.rerun()

current_status = st.session_state[decision_key]

if current_status == "Confirmed":
    st.success(f"Status: Confirmed — {selected_client} premium set at {recommended_fleet_premium:,.0f}")
elif current_status == "Flagged":
    st.warning(f"Status: Flagged — {selected_client} requires further review")
else:
    st.info("Status: Reviewing")
