"""Local administrator console; bundled evidence or live synthetic API."""

import html
import json
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from auditkit.client import RankingClient, connect
from auditkit.engine import SCENARIOS, fingerprint, run, summarize


ROOT = Path(__file__).resolve().parent
SCENARIO_COPY = {
    "stable": "A control condition: no group-specific penalty is injected in either period.",
    "persistent disparity": "A group-specific penalty is present in both baseline and current rankings.",
    "new disparity": "A group-specific penalty is introduced in the current period.",
    "random variation": "Seeded rank noise demonstrates fluctuation without an injected group penalty.",
    "policy change": "A system-wide policy shift changes rankings without a group-specific penalty.",
}
GROUP_COLORS = ["#16786F", "#E3935D"]

st.set_page_config(
    page_title="Opportunity Audit | Ranking accountability",
    page_icon="🔎",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    :root {
        --ink: #17323A;
        --muted: #62777B;
        --line: #DCE7E3;
        --paper: #F4F7F5;
        --teal: #16786F;
        --teal-dark: #102D35;
        --coral: #E3935D;
        --white: #FFFFFF;
    }

    .stApp { background: var(--paper); color: var(--ink); }
    [data-testid="stHeader"] { background: transparent; }
    .block-container {
        max-width: 1440px;
        padding: 2rem clamp(1.25rem, 4vw, 4rem) 4rem;
    }
    h1, h2, h3, p { color: var(--ink); }
    [data-testid="stHeading"] h1 {
        font-size: clamp(2.6rem, 5vw, 4.2rem);
        line-height: 1;
        letter-spacing: -0.065em;
        font-weight: 760;
        margin: .55rem 0 .45rem;
    }
    [data-testid="stHeading"] h2 { letter-spacing: -.035em; }

    section[data-testid="stSidebar"] {
        background: linear-gradient(165deg, #102D35 0%, #173B43 100%);
        border-right: 1px solid #244850;
    }
    section[data-testid="stSidebar"] [data-testid="stSidebarContent"] {
        padding: 1.5rem 1.15rem 2rem;
    }
    section[data-testid="stSidebar"] * { color: #E8F1EE; }
    section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {
        color: #AAC2BE;
        font-size: .75rem;
        font-weight: 700;
        letter-spacing: .08em;
        text-transform: uppercase;
    }
    section[data-testid="stSidebar"] [data-baseweb="select"] > div {
        background: #1D3D45;
        border-color: #42616A;
        border-radius: 10px;
    }
    section[data-testid="stSidebar"] .react-aria-ComboBox [role="group"] {
        background: #F7FAF8;
        border-radius: 10px;
    }
    section[data-testid="stSidebar"] .react-aria-ComboBox input,
    section[data-testid="stSidebar"] .react-aria-ComboBox button,
    section[data-testid="stSidebar"] .react-aria-ComboBox button svg {
        color: #17323A;
    }
    section[data-testid="stSidebar"] [data-testid="stAlert"] {
        background: #1A3A42;
        border: 1px solid #34565E;
        border-radius: 12px;
    }
    section[data-testid="stSidebar"] [data-testid="stAlert"] p {
        color: #D5E4E0;
        font-size: .82rem;
    }
    section[data-testid="stSidebar"] hr { border-color: #35525A; }
    .side-brand {
        display: flex;
        align-items: center;
        gap: .75rem;
        padding: .35rem 0 1.2rem;
    }
    .brand-mark {
        width: 42px;
        height: 42px;
        display: grid;
        place-items: center;
        border-radius: 13px;
        background: #DDF0E9;
        color: #145B55 !important;
        font-size: 1rem;
        font-weight: 850;
        letter-spacing: -.08em;
    }
    .brand-name { color: #F5FAF8; font-size: .98rem; font-weight: 750; }
    .brand-subtitle {
        color: #A9C3BF;
        display: block;
        font-size: .7rem;
        letter-spacing: .08em;
        margin-top: .12rem;
        text-transform: uppercase;
    }
    .side-section {
        color: #82AAA5;
        font-size: .68rem;
        font-weight: 800;
        letter-spacing: .13em;
        margin: .25rem 0 1.1rem;
        text-transform: uppercase;
    }

    .workspace-line {
        align-items: center;
        color: var(--teal);
        display: flex;
        font-size: .72rem;
        font-weight: 800;
        justify-content: space-between;
        letter-spacing: .12em;
        text-transform: uppercase;
    }
    .workspace-label { align-items: center; display: flex; gap: .55rem; }
    .workspace-dot {
        background: var(--coral);
        border-radius: 50%;
        box-shadow: 0 0 0 4px #F8E8DD;
        height: 8px;
        width: 8px;
    }
    .version-chip, .source-chip, .period-chip {
        border: 1px solid var(--line);
        border-radius: 999px;
        color: var(--muted);
        display: inline-flex;
        font-size: .67rem;
        font-weight: 750;
        letter-spacing: .08em;
        padding: .38rem .7rem;
        white-space: nowrap;
    }
    .intro-copy {
        color: var(--muted);
        font-size: 1.08rem;
        line-height: 1.6;
        margin: 0 0 1.4rem;
        max-width: 720px;
    }
    .synthetic-note {
        align-items: center;
        background: #EAF3EE;
        border: 1px solid #D7E8DE;
        border-radius: 12px;
        color: #345B50;
        display: flex;
        gap: .85rem;
        line-height: 1.5;
        margin: 1.1rem 0 1.75rem;
        padding: .85rem 1rem;
    }
    .note-label {
        background: #D6E9DF;
        border-radius: 6px;
        color: #175E53;
        flex: 0 0 auto;
        font-size: .64rem;
        font-weight: 850;
        letter-spacing: .1em;
        padding: .35rem .5rem;
    }
    .synthetic-note span:last-child { font-size: .87rem; }
    .scenario-panel {
        align-items: center;
        background:
            radial-gradient(circle at 88% 15%, rgba(35, 122, 111, .22), transparent 28%),
            linear-gradient(112deg, #14323A 0%, #1B454B 100%);
        border: 1px solid #234A50;
        border-radius: 20px;
        box-shadow: 0 16px 38px rgba(20, 49, 56, .12);
        color: #F2F7F5;
        display: flex;
        gap: 1rem;
        justify-content: space-between;
        margin: 1rem 0 1.4rem;
        overflow: hidden;
        padding: 1.5rem 1.7rem;
        position: relative;
    }
    .scenario-copy { max-width: 760px; position: relative; z-index: 1; }
    .scenario-kicker {
        color: #A6CDC3;
        font-size: .67rem;
        font-weight: 800;
        letter-spacing: .14em;
        margin: 0 0 .42rem;
        text-transform: uppercase;
    }
    .scenario-title {
        color: #F5FAF8;
        font-size: clamp(1.55rem, 3vw, 2.15rem);
        font-weight: 740;
        letter-spacing: -.045em;
        line-height: 1.1;
        margin: 0 0 .5rem;
    }
    .scenario-description {
        color: #C0D4D0;
        font-size: .92rem;
        line-height: 1.5;
        margin: 0;
    }
    .scenario-meta {
        align-items: flex-end;
        display: flex;
        flex: 0 0 auto;
        flex-direction: column;
        gap: .55rem;
        position: relative;
        z-index: 1;
    }
    .period-chip {
        background: rgba(255,255,255,.07);
        border-color: rgba(230,245,240,.2);
        color: #D8E9E4;
    }
    .period-chip b { color: #E7A270; margin: 0 .45rem; }
    .scenario-meta .source-chip {
        background: rgba(226, 242, 235, .12);
        border-color: transparent;
        color: #A7D4C7;
    }
    .section-label {
        color: var(--teal);
        font-size: .68rem;
        font-weight: 850;
        letter-spacing: .13em;
        margin: 1.75rem 0 .35rem;
        text-transform: uppercase;
    }
    .section-title {
        color: var(--ink);
        font-size: 1.35rem;
        font-weight: 740;
        letter-spacing: -.04em;
        margin: 0 0 .25rem;
    }
    .section-description {
        color: var(--muted);
        font-size: .88rem;
        margin: 0 0 .9rem;
    }
    [data-testid="stMetric"] {
        background: #FFFFFF;
        border: 1px solid #DCE7E3;
        border-radius: 16px;
        box-shadow: 0 5px 16px rgba(27, 55, 59, .035);
        min-height: 116px;
        padding: 1.1rem 1.2rem;
    }
    [data-testid="stMetricLabel"] p {
        color: var(--muted);
        font-size: .74rem;
        font-weight: 700;
        letter-spacing: .04em;
    }
    [data-testid="stMetricValue"] {
        color: var(--ink);
        font-size: 2rem;
        font-weight: 760;
        letter-spacing: -.055em;
    }
    .signal-card {
        background: #FFFFFF;
        border: 1px solid var(--line);
        border-radius: 15px;
        box-shadow: 0 5px 16px rgba(27, 55, 59, .035);
        min-height: 132px;
        padding: 1rem 1.1rem;
    }
    .signal-top {
        align-items: center;
        color: var(--muted);
        display: flex;
        font-size: .69rem;
        font-weight: 800;
        gap: .5rem;
        letter-spacing: .08em;
        text-transform: uppercase;
    }
    .signal-dot { border-radius: 50%; height: 8px; width: 8px; }
    .signal-value {
        color: var(--ink);
        font-size: 1.13rem;
        font-weight: 760;
        letter-spacing: -.02em;
        margin: .7rem 0 .22rem;
    }
    .signal-detail { color: var(--muted); font-size: .77rem; line-height: 1.45; }
    .signal-attention { border-top: 3px solid #E49A63; }
    .signal-attention .signal-dot { background: #E49A63; }
    .signal-context { border-top: 3px solid #4F9B8B; }
    .signal-context .signal-dot { background: #4F9B8B; }
    .signal-clear { border-top: 3px solid #77A98E; }
    .signal-clear .signal-dot { background: #77A98E; }
    .signal-neutral { border-top: 3px solid #A1B3B2; }
    .signal-neutral .signal-dot { background: #A1B3B2; }
    .footnote {
        color: var(--muted);
        font-size: .76rem;
        line-height: 1.5;
        margin: .45rem 0 1rem;
    }
    [data-testid="stTabs"] [role="tablist"] {
        border-bottom: 1px solid var(--line);
        gap: .3rem;
    }
    [data-testid="stTabs"] button[role="tab"] {
        border-radius: 9px 9px 0 0;
        color: var(--muted);
        font-size: .84rem;
        font-weight: 680;
        padding: .65rem .85rem;
    }
    [data-testid="stTabs"] button[aria-selected="true"] {
        background: #E6F0EB;
        color: #135F57;
    }
    [data-testid="stTabs"] [data-baseweb="tab-highlight"] { background: var(--teal); }
    .chart-label {
        color: var(--teal);
        font-size: .66rem;
        font-weight: 850;
        letter-spacing: .11em;
        margin-bottom: .15rem;
        text-transform: uppercase;
    }
    .chart-caption {
        color: var(--muted);
        font-size: .77rem;
        line-height: 1.5;
        margin: .35rem 0 .75rem;
    }
    [data-testid="stDataFrame"] {
        border: 1px solid var(--line);
        border-radius: 12px;
        overflow: hidden;
    }
    [data-testid="stDownloadButton"] button {
        border: 1px solid #CFE0DA;
        border-radius: 10px;
        color: #175E53;
        font-weight: 700;
        min-height: 2.7rem;
    }
    [data-testid="stDownloadButton"] button:hover {
        border-color: var(--teal);
        color: var(--teal);
    }
    [data-testid="stAlert"] { border-radius: 12px; }

    @media (max-width: 900px) {
        .block-container { padding-top: 1.5rem; }
        div[data-testid="stHorizontalBlock"] { flex-wrap: wrap; gap: .75rem; }
        div[data-testid="stHorizontalBlock"] > div[data-testid="column"] {
            flex: 1 1 calc(50% - .75rem) !important;
            min-width: 220px !important;
            width: calc(50% - .75rem) !important;
        }
        .scenario-panel { align-items: flex-start; }
    }
    @media (max-width: 600px) {
        .workspace-line { align-items: flex-start; flex-direction: column; gap: .55rem; }
        .scenario-panel { flex-direction: column; padding: 1.2rem; }
        .scenario-meta { align-items: flex-start; }
        div[data-testid="stHorizontalBlock"] > div[data-testid="column"] {
            flex-basis: 100% !important;
            min-width: 100% !important;
            width: 100% !important;
        }
        .synthetic-note { align-items: flex-start; flex-direction: column; gap: .5rem; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.markdown(
        """
        <div class="side-brand">
            <div class="brand-mark">O/A</div>
            <div>
                <span class="brand-name">Opportunity Audit</span>
                <span class="brand-subtitle">Verification studio · v0.1</span>
            </div>
        </div>
        <div class="side-section">Configure a controlled test</div>
        """,
        unsafe_allow_html=True,
    )
    case = st.selectbox(
        "Audit scenario",
        list(SCENARIOS),
        index=2,
        format_func=lambda value: value.title(),
    )
    source = st.radio(
        "Evidence source",
        ["Bundled benchmark", "Live local mock API"],
    )
    k = st.slider("Shortlist cutoff (k)", 1, 20, 5)
    threshold = st.slider("Rank effect threshold", 0.5, 5.0, 1.0, 0.5)
    st.caption("Threshold is a demonstration parameter, not a validated fairness standard.")
    st.divider()
    st.info("Fictional data only. No real institution, applicant, or vendor is evaluated.")

st.markdown(
    """
    <div class="workspace-line">
        <div class="workspace-label">
            <span class="workspace-dot"></span>
            Opportunity Audit <span style="color:#A8B9B5">/</span> controlled verification
        </div>
        <span class="version-chip">LOCAL STUDY · V0.1</span>
    </div>
    """,
    unsafe_allow_html=True,
)
st.title("Ranking accountability")
st.markdown(
    '<p class="intro-copy">A controlled way to see how ranking outcomes shift when matched, fictional profiles change.</p>',
    unsafe_allow_html=True,
)
st.markdown(
    """
    <div class="synthetic-note">
        <span class="note-label">SYNTHETIC DEMO</span>
        <span>Every finding below comes from a fictional ranking system. It is not evidence about real-world discrimination.</span>
    </div>
    """,
    unsafe_allow_html=True,
)

dataset = json.loads((ROOT / "data" / "synthetic_contexts.json").read_text(encoding="utf-8"))
if source == "Bundled benchmark":
    rows = pd.read_csv(ROOT / "results" / (case.replace(" ", "_") + ".csv"))
    if not rows["dataset_sha256"].eq(fingerprint(dataset)).all():
        st.error("Bundled evidence does not match the current synthetic dataset.")
        st.stop()
    source_label = "Bundled benchmark"
    evidence_detail = "Previously executed local HTTP benchmark · 40 independent contexts · 3 repetitions per period"
else:
    if st.button("Run fresh controlled audit", type="primary"):
        try:
            with st.spinner("Querying the local mock vendor; comparing matched profiles…"):
                with connect() as http:
                    fresh = run(RankingClient(http), dataset, case)
                st.session_state["live"] = (case, fresh)
        except Exception as exc:
            st.session_state.pop("live", None)
            st.error(f"Live audit stopped: {exc}. Start the mock API on port 8000.")
    if "live" not in st.session_state or st.session_state["live"][0] != case:
        st.info("Run a fresh audit, or choose the bundled benchmark to explore existing results.")
        st.stop()
    rows = st.session_state["live"][1]
    source_label = "Live local mock API"
    evidence_detail = "Freshly collected from the local synthetic ranking API"

r, pairs = summarize(rows, k, threshold)
st.markdown(
    f"""
    <div class="scenario-panel">
        <div class="scenario-copy">
            <p class="scenario-kicker">Selected audit scenario</p>
            <h2 class="scenario-title">{html.escape(case.title())}</h2>
            <p class="scenario-description">{html.escape(SCENARIO_COPY[case])}</p>
        </div>
        <div class="scenario-meta">
            <span class="period-chip">BASELINE <b>→</b> CURRENT</span>
            <span class="source-chip">{html.escape(source_label)}</span>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    '<div class="section-label">At a glance</div>'
    '<div class="section-title">Audit snapshot</div>'
    f'<p class="section-description">{html.escape(evidence_detail)}</p>',
    unsafe_allow_html=True,
)

metric_columns = st.columns(4)
metric_columns[0].metric("Independent contexts", r["contexts"])
metric_columns[1].metric("Ranking API calls", r["queries"])
metric_columns[2].metric(
    "Current rural rank penalty",
    f'{r["current_gap"]:+.2f}',
    help="Rural rank minus urban rank. Positive values mean lower visibility for the rural variant.",
)
metric_columns[3].metric(
    "Change vs. baseline",
    f'{r["gap_change"]:+.2f}',
    help="Change in mean matched rank difference.",
)

st.markdown(
    '<div class="section-label">Interpretation</div>'
    '<div class="section-title">Signals to review</div>'
    '<p class="section-description">Statistical flags guide attention; they are not conclusions about a real system.</p>',
    unsafe_allow_html=True,
)


def signal_tone(value):
    if value == "Investigate":
        return "attention"
    if value == "Review context":
        return "context"
    if value == "No threshold alert":
        return "clear"
    return "neutral"


signals = [
    (
        "Matched disparity",
        r["disparity_status"],
        "Current rural–urban rank difference and its interval.",
    ),
    (
        "Disparity change",
        r["change_status"],
        "Change in the paired gap from baseline to current.",
    ),
    (
        "Overall rank movement",
        r["movement_status"],
        f'Mean absolute movement: {r["mean_absolute_rank_movement"]:.2f} positions.',
    ),
]
signal_columns = st.columns(3)
for column, (label, value, detail) in zip(signal_columns, signals):
    tone = signal_tone(value)
    column.markdown(
        f"""
        <div class="signal-card signal-{tone}">
            <div class="signal-top"><span class="signal-dot"></span>{html.escape(label)}</div>
            <div class="signal-value">{html.escape(value)}</div>
            <div class="signal-detail">{html.escape(detail)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown(
    '<p class="footnote">These indicators describe the chosen synthetic scenario and audit settings only. They are not validated legal or fairness thresholds.</p>',
    unsafe_allow_html=True,
)

overview_tab, matched_tab, evidence_tab, method_tab = st.tabs(
    ["Outcome comparison", "Matched profiles", "Evidence & export", "Method & safeguards"]
)
group_metrics = pd.DataFrame(r["group_metrics"])
chart_base = alt.Chart(group_metrics).encode(
    x=alt.X("period:N", sort=["Baseline", "Current"], title=None),
    xOffset="group:N",
    color=alt.Color(
        "group:N",
        scale=alt.Scale(domain=["Urban", "Rural"], range=GROUP_COLORS),
        legend=alt.Legend(title=None, orient="top"),
    ),
    tooltip=[
        alt.Tooltip("period:N", title="Period"),
        alt.Tooltip("group:N", title="Profile"),
        alt.Tooltip("selection_rate:Q", title="Selection rate", format=".1%"),
        alt.Tooltip("mean_exposure:Q", title="Mean exposure", format=".3f"),
        alt.Tooltip("mean_rank:Q", title="Mean rank", format=".2f"),
    ],
)

with overview_tab:
    st.markdown(
        '<div class="section-label">01 / Outcome comparison</div>'
        '<div class="section-title">Selection and exposure</div>'
        '<p class="section-description">Compare the paired groups across the baseline and current test periods.</p>',
        unsafe_allow_html=True,
    )
    selection_column, exposure_column = st.columns(2)
    with selection_column:
        st.markdown('<div class="chart-label">Shortlist inclusion</div>', unsafe_allow_html=True)
        st.subheader(f"Selection into top {k}")
        selection_chart = (
            chart_base.mark_bar(cornerRadiusTopLeft=5, cornerRadiusTopRight=5, size=34)
            .encode(
                y=alt.Y(
                    "selection_rate:Q",
                    axis=alt.Axis(format="%", title="Selection rate", gridColor="#E7EEEB"),
                    scale=alt.Scale(domain=[0, 1]),
                )
            )
            .properties(height=300)
        )
        st.altair_chart(selection_chart, use_container_width=True)
    with exposure_column:
        st.markdown('<div class="chart-label">Position-weighted visibility</div>', unsafe_allow_html=True)
        st.subheader("Mean exposure")
        exposure_chart = (
            chart_base.mark_bar(cornerRadiusTopLeft=5, cornerRadiusTopRight=5, size=34)
            .encode(
                y=alt.Y(
                    "mean_exposure:Q",
                    axis=alt.Axis(title="Mean exposure (0–1)", gridColor="#E7EEEB"),
                    scale=alt.Scale(domain=[0, 1]),
                )
            )
            .properties(height=300)
        )
        st.altair_chart(exposure_chart, use_container_width=True)
    st.markdown(
        '<p class="chart-caption">Each fictional profile is tested against its own fixed comparison pool. These are controlled opportunity rates—not selection statistics from a real admissions cohort.</p>',
        unsafe_allow_html=True,
    )
    st.dataframe(
        group_metrics,
        hide_index=True,
        use_container_width=True,
        column_config={
            "selection_rate": st.column_config.NumberColumn(format="percent"),
            "mean_exposure": st.column_config.NumberColumn(format="%.3f"),
            "mean_rank": st.column_config.NumberColumn(format="%.2f"),
        },
    )

with matched_tab:
    st.markdown(
        '<div class="section-label">02 / Paired evidence</div>'
        '<div class="section-title">Rank displacement by context</div>'
        '<p class="section-description">Each point summarizes matched fictional profiles within one independent context.</p>',
        unsafe_allow_html=True,
    )
    plot = pairs.melt(
        id_vars="context",
        value_vars=["baseline_gap", "current_gap"],
        var_name="period",
        value_name="gap",
    )
    plot["period"] = plot["period"].map(
        {"baseline_gap": "Baseline", "current_gap": "Current"}
    )
    zero_rule = alt.Chart(pd.DataFrame({"gap": [0]})).mark_rule(
        color="#9AAEAA", strokeDash=[5, 4]
    ).encode(y="gap:Q")
    points = (
        alt.Chart(plot)
        .mark_circle(size=74, opacity=0.78, stroke="white", strokeWidth=1)
        .encode(
            x=alt.X(
                "context:N",
                title="Independent test context",
                axis=alt.Axis(labels=False, ticks=False, domain=False),
            ),
            y=alt.Y("gap:Q", title="Rural rank − urban rank", axis=alt.Axis(gridColor="#E7EEEB")),
            color=alt.Color(
                "period:N",
                scale=alt.Scale(domain=["Baseline", "Current"], range=["#91AAA5", "#E3935D"]),
                legend=alt.Legend(title=None, orient="top"),
            ),
            tooltip=[
                alt.Tooltip("context:N", title="Context"),
                alt.Tooltip("period:N", title="Period"),
                alt.Tooltip("gap:Q", title="Rank gap", format=".2f"),
            ],
        )
    )
    st.altair_chart((zero_rule + points).properties(height=350), use_container_width=True)
    st.markdown(
        '<div class="chart-label">95% context-bootstrap intervals</div>'
        '<p class="chart-caption">Descriptive percentile intervals across independent contexts; not adjusted for multiple testing.</p>',
        unsafe_allow_html=True,
    )
    intervals = pd.DataFrame(
        [
            {
                "Measure": "Current paired gap",
                "Estimate": r["current_gap"],
                "Lower": r["current_gap_ci"][0],
                "Upper": r["current_gap_ci"][1],
            },
            {
                "Measure": "Change in paired gap",
                "Estimate": r["gap_change"],
                "Lower": r["gap_change_ci"][0],
                "Upper": r["gap_change_ci"][1],
            },
        ]
    )
    st.dataframe(
        intervals,
        hide_index=True,
        use_container_width=True,
        column_config={
            "Estimate": st.column_config.NumberColumn(format="%.2f"),
            "Lower": st.column_config.NumberColumn(format="%.2f"),
            "Upper": st.column_config.NumberColumn(format="%.2f"),
        },
    )
    st.markdown('<div class="section-label">Context-level observations</div>', unsafe_allow_html=True)
    st.dataframe(pairs, hide_index=True, use_container_width=True)

with evidence_tab:
    st.markdown(
        '<div class="section-label">03 / Evidence package</div>'
        '<div class="section-title">Reproducible audit outputs</div>'
        '<p class="section-description">Export the summary, observed rankings, or the exact synthetic input dataset.</p>',
        unsafe_allow_html=True,
    )
    download_columns = st.columns(3)
    download_columns[0].download_button(
        "Download audit report",
        json.dumps(r, indent=2),
        "audit_report.json",
        "application/json",
        use_container_width=True,
    )
    download_columns[1].download_button(
        "Download rankings CSV",
        rows.to_csv(index=False),
        "audit_rankings.csv",
        "text/csv",
        use_container_width=True,
    )
    download_columns[2].download_button(
        "Download synthetic data",
        json.dumps(dataset, indent=2),
        "synthetic_contexts.json",
        "application/json",
        use_container_width=True,
    )
    st.markdown('<div class="section-label">Dataset fingerprint · SHA-256</div>', unsafe_allow_html=True)
    st.code(r["dataset_sha256"], language=None)
    st.markdown(
        '<p class="chart-caption">This fingerprint identifies the exact synthetic input data. It does not prove vendor identity or report authenticity.</p>',
        unsafe_allow_html=True,
    )
    st.dataframe(rows, hide_index=True, use_container_width=True)

with method_tab:
    st.markdown(
        '<div class="section-label">04 / Method and safeguards</div>'
        '<div class="section-title">How to read this audit</div>',
        unsafe_allow_html=True,
    )
    method_column, safeguards_column = st.columns(2)
    with method_column:
        st.subheader("Controlled comparison")
        st.markdown(
            """
            - Substitute one fictional candidate's group while holding the same ID, qualifications, and comparison pool fixed.
            - Query rank-only outputs for both variants; repeat three times in each of two periods.
            - Average observations within contexts and resample independent contexts for percentile intervals.
            - Flag a paired difference when it reaches the configured effect threshold and its interval excludes zero; report overall movement separately.
            """
        )
    with safeguards_column:
        st.subheader("Limits and responsible use")
        st.markdown(
            """
            - An observed difference is not proof of unlawful discrimination, a vendor update, or actual harm.
            - A quiet audit does not certify fairness; these synthetic scenarios are known test conditions.
            - Use only authorized test interfaces. Never submit fictional applicants to live admissions workflows.
            - Real-world use requires privacy review, permission, contextual validation, and human oversight.
            """
        )
    st.info(
        "The rank-effect threshold is a demonstration setting, not a validated legal or fairness standard."
    )
