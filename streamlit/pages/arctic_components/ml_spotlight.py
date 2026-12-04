import pandas as pd
import streamlit as st
from .data import parse_json_field


def render_json_list(raw_val, empty_text: str = "None extracted.") -> None:
    parsed = parse_json_field(raw_val)
    if isinstance(parsed, list) and parsed:
        for item in parsed:
            st.markdown(f"- {item}")
    elif parsed:
        st.write(parsed)
    else:
        st.caption(empty_text)


def render(ml_df: pd.DataFrame) -> None:
    st.subheader("2. PDF Report ML Extraction (`pdf_report_ml_extractions`)")
    st.write(
        "Stored in a dedicated table separate from raw Airtable tables so ML runs stay reproducible."
    )

    if ml_df.empty:
        st.info("No rows in `pdf_report_ml_extractions` yet.")
        return

    records = ml_df.to_dict(orient="records")
    labels = [
        f"{r.get('source_pdf_name')} ({r.get('arctic_cohort') or 'N/A'}) — {r.get('extraction_id')}"
        for r in records
    ]
    selected_idx = st.selectbox(
        "Select processed PDF report",
        options=range(len(records)),
        format_func=lambda idx: labels[idx],
    )
    row = records[selected_idx]

    c1, c2, c3 = st.columns(3)
    c1.markdown(f"**Program / Report Ref:** `{row.get('report_or_program_ref') or 'N/A'}`")
    c2.markdown(f"**Cohort:** `{row.get('arctic_cohort') or 'N/A'}`")
    c3.markdown(f"**Model:** `{row.get('model_name') or 'N/A'}`")

    st.markdown("**Summary**")
    st.write(row.get("summary_text") or "No summary recorded.")

    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown("**Key Activities**")
        render_json_list(row.get("key_activities_json"))

    with col_b:
        st.markdown("**Major Accomplishments**")
        render_json_list(row.get("accomplishments_json"))

    entities = parse_json_field(row.get("entities_json"))
    if entities is not None:
        with st.expander("Extracted Entities / Metadata JSON"):
            st.json(entities)
