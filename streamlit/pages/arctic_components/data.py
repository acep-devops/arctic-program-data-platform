import json
import pandas as pd
import streamlit as st
from google.cloud import bigquery

PROJECT_ID = "acep-devops-2022"
DATASET = "acep_arctic"
COHORTS = ["ARCTIC 1", "ARCTIC 2", "ARCTIC 3"]


@st.cache_resource
def get_bq_client() -> bigquery.Client:
    return bigquery.Client(project=PROJECT_ID, location="us-west1")


@st.cache_data(ttl=300)
def load_table(table_name: str, order_by: str | None = None) -> pd.DataFrame:
    client = get_bq_client()
    order_clause = f" ORDER BY {order_by}" if order_by else ""
    sql = f"SELECT * FROM `{PROJECT_ID}.{DATASET}.{table_name}`{order_clause}"
    try:
        return pd.DataFrame([dict(row) for row in client.query(sql).result()])
    except Exception as exc:
        st.warning(f"Could not load `{table_name}`: {exc}")
        return pd.DataFrame()


def filter_by_cohort(programs_df: pd.DataFrame, selected_cohort: str) -> pd.DataFrame:
    if (
        not programs_df.empty
        and "proj_acronym" in programs_df.columns
        and selected_cohort != "All"
    ):
        return programs_df[programs_df["proj_acronym"] == selected_cohort]
    return programs_df


def parse_json_field(raw_val):
    if raw_val is None or (isinstance(raw_val, float) and pd.isna(raw_val)):
        return None
    if isinstance(raw_val, (list, dict)):
        return raw_val
    try:
        return json.loads(str(raw_val))
    except Exception:
        return str(raw_val)
