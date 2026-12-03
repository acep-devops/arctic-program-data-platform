"""
File: streamlit/pages/arctic_data.py
Purpose: Stakeholder BI view of cleaned ARCTIC project data from gold_project_intelligence.
"""
import pandas as pd
import streamlit as st
from google.api_core.exceptions import GoogleAPIError
from google.cloud import bigquery

PROJECT_ID = "acep-devops-2022"
GOLD_TABLE = f"{PROJECT_ID}.gold.gold_project_intelligence"
bq: bigquery.Client = st.session_state["bq_client"]

st.title("ARCTIC Project Intelligence")
st.caption("Cleaned Gold analytical mart (`gold_project_intelligence`) for ACEP research projects.")


@st.cache_data(ttl=300)
def load_gold_projects() -> tuple[pd.DataFrame, str | None]:
    query = f"""
    SELECT *
    FROM `{GOLD_TABLE}`
    LIMIT 2000
    """
    try:
        return bq.query(query).to_dataframe(), None
    except GoogleAPIError as exc:
        return pd.DataFrame(), str(exc)


df, err = load_gold_projects()

if err:
    st.info(
        f"Gold table `{GOLD_TABLE}` is not available yet. Run your Silver/Gold SQL pipelines "
        "in BigQuery to populate this dashboard."
    )
    with st.expander("BigQuery diagnostic details"):
        st.code(err)
    st.stop()

if df.empty:
    st.info(f"`{GOLD_TABLE}` exists but currently contains 0 rows.")
    st.stop()

# Dynamically adapt to columns present in gold_project_intelligence
status_col = next((c for c in ["status", "project_status"] if c in df.columns), None)
budget_col = next((c for c in ["total_budget", "funding_amount", "budget"] if c in df.columns), None)
lead_col = next((c for c in ["principal_investigator", "pi_name", "lead"] if c in df.columns), None)

filtered = df.copy()
if status_col:
    statuses = sorted(filtered[status_col].dropna().unique().tolist())
    chosen_statuses = st.sidebar.multiselect("Project Status", statuses, default=statuses)
    if chosen_statuses:
        filtered = filtered[filtered[status_col].isin(chosen_statuses)]

search_term = st.sidebar.text_input("Search Projects")
if search_term:
    mask = filtered.astype(str).apply(lambda col: col.str.contains(search_term, case=False, na=False)).any(axis=1)
    filtered = filtered[mask]

tab_summary, tab_explorer = st.tabs(["Executive Summary", "Project Explorer"])

with tab_summary:
    c1, c2, c3 = st.columns(3)
    c1.metric("Total Projects", f"{len(filtered):,}")
    if budget_col:
        c2.metric("Total Funding", f"${pd.to_numeric(filtered[budget_col], errors='coerce').sum():,.0f}")
    if lead_col:
        c3.metric("Unique PIs / Leads", f"{filtered[lead_col].nunique():,}")

    if status_col:
        st.subheader("Projects by Status")
        status_counts = filtered[status_col].value_counts().reset_index()
        status_counts.columns = [status_col, "project_count"]
        st.bar_chart(status_counts, x=status_col, y="project_count")

with tab_explorer:
    st.dataframe(filtered, use_container_width=True, hide_index=True)
