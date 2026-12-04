import pandas as pd
import streamlit as st


def render_metrics_and_charts(
    programs_df: pd.DataFrame,
    filtered_programs: pd.DataFrame,
    status_df: pd.DataFrame,
    pubs_df: pd.DataFrame,
    ml_df: pd.DataFrame,
) -> None:
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("ARCTIC Programs", len(filtered_programs))
    m2.metric("Status Updates", len(status_df))
    m3.metric("Publications", len(pubs_df))
    m4.metric("PDF ML Extractions", len(ml_df))

    st.markdown("**Publications by Year**")
    if not pubs_df.empty and "year_yyyy" in pubs_df.columns:
        year_counts = (
            pubs_df["year_yyyy"].dropna().astype(int).value_counts().sort_index()
        )
        if not year_counts.empty:
            st.bar_chart(year_counts)
        else:
            st.info("No publication years populated yet.")
    else:
        st.info("No publication records available yet.")


def render_cohort_cards(filtered_programs: pd.DataFrame) -> None:
    st.subheader("Active Cohort Snapshot")
    if filtered_programs.empty:
        st.info("No cohort records to display.")
        return

    cols = st.columns(min(len(filtered_programs), 3))
    for i, (_, row) in enumerate(filtered_programs.head(3).iterrows()):
        with cols[i]:
            with st.container(border=True):
                st.markdown(f"### {row.get('proj_acronym')} — `{row.get('program_id')}`")
                st.caption(row.get("program_name") or "")
                st.write(f"**PI:** {row.get('principal_investigator') or 'N/A'}")
                st.write(f"**PM:** {row.get('program_manager') or 'N/A'}")
                st.write(f"**Health:** {row.get('health_check') or 'N/A'}")
