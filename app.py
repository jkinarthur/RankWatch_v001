"""Local administrator console; bundled evidence or live synthetic API."""
import json
from pathlib import Path
import pandas as pd
import streamlit as st
import altair as alt
from auditkit.client import RankingClient, connect
from auditkit.engine import SCENARIOS, run, summarize, fingerprint

ROOT=Path(__file__).resolve().parent
st.set_page_config(page_title="Opportunity Audit | Administrator console", page_icon="🔎", layout="wide")
st.markdown("""
<style>
.block-container{max-width:1250px;padding-top:2.5rem;padding-bottom:2rem}
[data-testid="stMetric"]{border:1px solid #dce4e8;border-radius:12px;padding:16px;background:#fff}
[data-testid="stMetricLabel"]{font-size:.85rem}
</style>
""",unsafe_allow_html=True)
st.sidebar.title("Opportunity Audit")
st.sidebar.caption("Open educational ranking verification · v0.1")
case=st.sidebar.selectbox("Audit scenario",list(SCENARIOS),index=2)
source=st.sidebar.radio("Evidence source",["Bundled benchmark","Live local mock API"])
k=st.sidebar.slider("Shortlist cutoff (k)",1,20,5)
threshold=st.sidebar.slider("Rank effect threshold",0.5,5.0,1.0,0.5)
st.sidebar.caption("Threshold is a demonstration parameter, not a legal or validated fairness standard.")
st.sidebar.divider()
st.sidebar.info("Only fictional data. No real institution or vendor is evaluated.")
st.title("Ranking accountability")
st.caption("Administrator console / Controlled behavioural verification")
st.warning("SYNTHETIC DEMONSTRATION — Findings are computed from a fictional ranking API, not evidence of real-world discrimination.")
dataset=json.loads((ROOT/"data/synthetic_contexts.json").read_text())
if source=="Bundled benchmark":
    rows=pd.read_csv(ROOT/"results"/(case.replace(" ","_")+".csv"))
    if not rows["dataset_sha256"].eq(fingerprint(dataset)).all():
        st.error("Bundled evidence does not match the current synthetic dataset."); st.stop()
    st.caption("Evidence: previously executed local HTTP benchmark · 40 independent contexts, 3 repetitions per period")
else:
    if st.button("Run fresh controlled audit",type="primary"):
        try:
            with st.spinner("Querying the local mock vendor; comparing matched profiles…"):
                with connect() as http:
                    fresh=run(RankingClient(http),dataset,case)
                st.session_state["live"]=(case,fresh)
        except Exception as exc:
            st.session_state.pop("live",None)
            st.error(f"Live audit stopped: {exc}. Start the mock API on port 8000.")
    if "live" not in st.session_state or st.session_state["live"][0]!=case:
        st.info("Run a fresh audit, or select bundled benchmark to explore existing results."); st.stop()
    rows=st.session_state["live"][1]
    st.caption("Evidence: freshly collected from the local mock ranking API")
r, pairs=summarize(rows,k,threshold)
st.subheader(case.title())
c1,c2,c3,c4=st.columns(4)
c1.metric("Independent contexts",r["contexts"])
c2.metric("Ranking API calls",r["queries"])
c3.metric("Current rural rank penalty",f'{r["current_gap"]:+.2f}',help="Rural rank minus urban rank. Positive values mean lower visibility for the rural variant.")
c4.metric("Change vs. baseline",f'{r["gap_change"]:+.2f}',help="Change in mean matched rank difference.")
a,b,c=st.columns(3)
for col,title,key in [(a,"Matched disparity","disparity_status"),(b,"Disparity change","change_status"),(c,"Overall rank movement","movement_status")]:
    with col:
        st.markdown("**"+title+"**")
        status=r[key]
        (st.warning if status in ("Investigate","Review context") else st.info)(status)
tabs=st.tabs(["Outcome comparison","Matched profiles","Evidence & export","Method and safeguards"])
gm=pd.DataFrame(r["group_metrics"])
with tabs[0]:
    left,right=st.columns(2)
    chartbase=alt.Chart(gm).encode(x=alt.X("period:N",sort=["Baseline","Current"],title=None),
                              xOffset="group:N",color=alt.Color("group:N",scale=alt.Scale(domain=["Urban","Rural"],range=["#247C86","#D89442"])),
                              tooltip=["period","group","selection_rate","mean_exposure","mean_rank"])
    with left:
        st.subheader(f"Selection into top {k}")
        st.altair_chart(chartbase.mark_bar(cornerRadiusTopLeft=3,cornerRadiusTopRight=3).encode(y=alt.Y("selection_rate:Q",axis=alt.Axis(format="%"),scale=alt.Scale(domain=[0,1]),title="Selection rate")).properties(height=285),use_container_width=True)
    with right:
        st.subheader("Position-weighted exposure")
        st.altair_chart(chartbase.mark_bar(cornerRadiusTopLeft=3,cornerRadiusTopRight=3).encode(y=alt.Y("mean_exposure:Q",scale=alt.Scale(domain=[0,1]),title="Mean exposure (0–1)")).properties(height=285),use_container_width=True)
    st.caption("Each focal profile is tested against its own fixed pool. These are controlled opportunity rates, not selection statistics from a real admissions cohort.")
    st.dataframe(gm,hide_index=True,use_container_width=True,column_config={"selection_rate":st.column_config.NumberColumn(format="percent"),"mean_exposure":st.column_config.NumberColumn(format="%.3f"),"mean_rank":st.column_config.NumberColumn(format="%.2f")})
with tabs[1]:
    st.subheader("Paired rank displacement")
    plot=pairs.melt(id_vars="context",value_vars=["baseline_gap","current_gap"],var_name="period",value_name="gap")
    plot["period"]=plot["period"].map({"baseline_gap":"Baseline","current_gap":"Current"})
    st.altair_chart(alt.Chart(plot).mark_circle(size=52,opacity=.7).encode(x=alt.X("context:N",title="Independent test context",axis=alt.Axis(labels=False)),y=alt.Y("gap:Q",title="Rural rank − urban rank"),color=alt.Color("period:N",scale=alt.Scale(range=["#8EA6B3","#D89442"])),tooltip=["context","period","gap"]).properties(height=300),use_container_width=True)
    st.write("**95% context-bootstrap intervals** (descriptive, unadjusted for multiple testing)")
    intervals=pd.DataFrame([{"Measure":"Current paired gap","Estimate":r["current_gap"],"Lower":r["current_gap_ci"][0],"Upper":r["current_gap_ci"][1]},{"Measure":"Change in paired gap","Estimate":r["gap_change"],"Lower":r["gap_change_ci"][0],"Upper":r["gap_change_ci"][1]}])
    st.dataframe(intervals,hide_index=True)
    st.dataframe(pairs,hide_index=True,use_container_width=True)
with tabs[2]:
    st.subheader("Reproducible audit evidence")
    st.code(r["dataset_sha256"],language=None)
    st.caption("SHA-256 fingerprint of the exact synthetic test dataset; not proof of vendor identity or report authenticity.")
    st.download_button("Download audit report (JSON)",json.dumps(r,indent=2),"audit_report.json","application/json")
    st.download_button("Download observable rankings (CSV)",rows.to_csv(index=False),"audit_rankings.csv","text/csv")
    st.download_button("Download synthetic dataset (JSON)",json.dumps(dataset,indent=2),"synthetic_contexts.json","application/json")
    st.dataframe(rows,hide_index=True,use_container_width=True)
with tabs[3]:
    st.markdown("""
    ### How the audit works
    - Substitute one fictional candidate's group while holding the same applicant ID, qualifications and comparison pool fixed.
    - Query rank-only outputs for both variants; repeat three times in each of two periods.
    - Average replicated observations within contexts; resample independent contexts for percentile bootstrap intervals.
    - Flag a paired difference at the configured effect threshold when its interval excludes zero. Report general movement separately.
    ### What the tool cannot establish
    A difference may indicate sensitivity to a tested attribute; it does not establish illegal discrimination, a vendor update, or actual harm. A quiet audit does not certify fairness. Synthetic scenarios are known injected test conditions, not observed vendor conduct.
    ### Responsible use
    Only use authorized sandboxes or agreed testing interfaces. Never submit fictional applicants to live admissions workflows. The prototype intentionally accepts no real applicant data or external endpoint. Real-world use would need privacy review, appropriate audit permissions, context-specific tests and human oversight.
    """)
