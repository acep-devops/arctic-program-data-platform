import streamlit as st
from pages.arctic_components import data, ml_spotlight, overview, spatial_map, tables

st.set_page_config(page_title="ARCTIC Program Data Demo", layout="wide")
st.session_state["bq_client"] = data.get_bq_client()

st.title("ARCTIC Program Data & PDF ML Demo")
st.caption(
    "Clean BigQuery views for ARCTIC Programs, Status Updates, Publications, and PDF ML Extractions."
)

# Sidebar
st.sidebar.header("Filters")
selected_cohort = st.sidebar.selectbox("ARCTIC Cohort", ["All"] + data.COHORTS, index=0)
if st.sidebar.button("Refresh Data"):
    st.cache_data.clear()
    st.rerun()

# Load data
programs_df = data.load_table("arctic_programs", "proj_acronym, program_name")
status_df = data.load_table("status_updates_clean")
pubs_df = data.load_table("publications_clean")
ml_df = data.load_table("pdf_report_ml_extractions", "extracted_at DESC")
spatial_df = data.load_table("subtasks_spatial")

filtered_programs = data.filter_by_cohort(programs_df, selected_cohort)

# Render sections
overview.render_metrics_and_charts(
    programs_df, filtered_programs, status_df, pubs_df, ml_df
)
st.divider()
spatial_map.render(spatial_df)
overview.render_cohort_cards(filtered_programs)
st.divider()
tables.render_programs(filtered_programs)
st.divider()
ml_spotlight.render(ml_df)
st.divider()
tables.render_status_and_pubs(status_df, pubs_df)
