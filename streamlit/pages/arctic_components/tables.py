import pandas as pd
import streamlit as st


def render_programs(filtered_programs: pd.DataFrame) -> None:
    st.subheader("1. Cleaned ARCTIC Programs (`arctic_programs`)")
    st.write(
        "Filtered to ARCTIC 1–3 with normalized `program_id`, official `program_name`, "
        "and A1/A2 subtasks (`projects_subtasks_a1_a2`)."
    )
    if not filtered_programs.empty:
        st.dataframe(filtered_programs, use_container_width=True, hide_index=True)
    else:
        st.info("No program rows to display for this filter.")


def render_status_and_pubs(status_df: pd.DataFrame, pubs_df: pd.DataFrame) -> None:
    st.subheader("3. Status Updates & Publications")
    tab1, tab2 = st.tabs(
        ["Status Updates (`status_updates_clean`)", "Publications (`publications_clean`)"]
    )

    with tab1:
        if not status_df.empty:
            view_status = status_df
            if "arctic_funding" in status_df.columns:
                if st.checkbox("Only ARCTIC-funded status updates", value=False):
                    view_status = status_df[
                        status_df["arctic_funding"].fillna(False).astype(bool)
                    ]
            st.dataframe(view_status, use_container_width=True, hide_index=True)
        else:
            st.info("No status updates to display.")

    with tab2:
        if not pubs_df.empty:
            view_pubs = pubs_df
            if "year_yyyy" in pubs_df.columns and pubs_df["year_yyyy"].notna().any():
                years = sorted(
                    pubs_df["year_yyyy"].dropna().astype(int).unique().tolist()
                )
                selected_year = st.selectbox(
                    "Filter by Year", ["All"] + [str(y) for y in years]
                )
                if selected_year != "All":
                    view_pubs = pubs_df[pubs_df["year_yyyy"] == int(selected_year)]
            st.dataframe(view_pubs, use_container_width=True, hide_index=True)
        else:
            st.info("No publications to display.")
