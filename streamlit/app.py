"""
File: streamlit/app.py
Purpose: Multi-page DataOps & BI Router for ARCTIC PoC (acep-devops-2022)
"""
import streamlit as st
from google.cloud import bigquery

st.set_page_config(
    page_title="ARCTIC DataOps & Intelligence",
    page_icon=":material/monitoring:",
    layout="wide",
)


@st.cache_resource
def get_bq_client() -> bigquery.Client:
    return bigquery.Client(project="acep-devops-2022")


st.session_state["bq_client"] = get_bq_client()

with st.sidebar:
    st.caption("GCP Project: `acep-devops-2022`")
    if st.button("Refresh BigQuery Cache", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

pg = st.navigation(
    {
        "DataOps & Observability": [
            st.Page("pages/finops.py", title="GCP FinOps", icon=":material/payments:"),
            st.Page("pages/ai_telemetry.py", title="AI & Agent Telemetry", icon=":material/monitoring:"),
        ],
        "ARCTIC Gold Marts": [
            st.Page("pages/arctic_data.py", title="Project Intelligence", icon=":material/analytics:"),
        ],
    }
)
pg.run()
