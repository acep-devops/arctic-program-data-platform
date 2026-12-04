"""
File: streamlit/pages/finops.py
Purpose: Manual-fetch GCP FinOps dashboard showing all Cloud Billing export costs
         and every BigQuery job's exact bytes and rate visibility for acep-devops-2022.
"""
import pandas as pd
import streamlit as st
from google.api_core.exceptions import GoogleAPIError
from google.cloud import bigquery

PROJECT_ID = "acep-devops-2022"
# Standard US multi-region on-demand list rate ($6.25 per TiB = 1024^4 bytes)
BQ_LIST_RATE_PER_TIB = 6.25
@st.cache_resource
def get_bq_client() -> bigquery.Client:
    return bigquery.Client(project="acep-devops-2022", location="us-west1")

bq: bigquery.Client = st.session_state.get("bq_client") or get_bq_client()
st.session_state["bq_client"] = bq

st.title("GCP FinOps")
st.caption("Complete activity, billing export, and per-query BigQuery cost inspector for `acep-devops-2022`.")


@st.cache_data(ttl=None)
def fetch_billing_data() -> tuple[pd.DataFrame, str | None]:
    query = f"""
    SELECT
        DATE(usage_start_time) AS usage_date,
        service.description AS service_name,
        sku.description AS sku_name,
        currency,
        SUM(usage.amount) AS usage_amount,
        ANY_VALUE(usage.unit) AS usage_unit,
        SUM(cost) AS gross_cost,
        SUM(IFNULL((SELECT SUM(c.amount) FROM UNNEST(credits) c), 0)) AS credits,
        SUM(cost) + SUM(IFNULL((SELECT SUM(c.amount) FROM UNNEST(credits) c), 0)) AS net_cost
    FROM `{PROJECT_ID}.billing_export.gcp_billing_export_resource_v1_*`
    WHERE project.id = '{PROJECT_ID}'
      AND usage_start_time >= TIMESTAMP_TRUNC(CURRENT_TIMESTAMP(), MONTH)
    GROUP BY usage_date, service_name, sku_name, currency
    ORDER BY usage_date DESC, net_cost DESC
    """
    try:
        return bq.query(query).to_dataframe(), None
    except GoogleAPIError as exc:
        return pd.DataFrame(), str(exc)


@st.cache_data(ttl=None)
def fetch_bq_job_metrics() -> tuple[pd.DataFrame, str | None]:
    query = f"""
    SELECT
        creation_time,
        user_email,
        job_id,
        job_type,
        statement_type,
        referenced_tables,
        total_bytes_processed,
        total_bytes_billed,
        ROUND(total_bytes_billed / POW(1024, 2), 2) AS mib_billed,
        ROUND((total_bytes_billed / POW(1024, 4)) * {BQ_LIST_RATE_PER_TIB}, 6) AS list_rate_usd,
        SUBSTR(REGEXP_REPLACE(TRIM(COALESCE(query, '')), r'\\s+', ' '), 1, 120) AS query_summary,
        COALESCE(query, CONCAT('[', job_type, ' job]')) AS full_query
    FROM `{PROJECT_ID}`.`region-us`.INFORMATION_SCHEMA.JOBS_BY_PROJECT
    WHERE creation_time >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 30 DAY)
      AND state = 'DONE'
      AND COALESCE(statement_type, '') != 'SCRIPT'
    ORDER BY creation_time DESC
    LIMIT 200
    """
    try:
        return bq.query(query).to_dataframe(), None
    except GoogleAPIError as exc:
        return pd.DataFrame(), str(exc)


st.session_state.setdefault("finops_loaded", False)

ctrl_col, note_col = st.columns([1.2, 2.3])
with ctrl_col:
    if st.button("Fetch GCP Data", type="primary", use_container_width=True):
        fetch_billing_data.clear()
        fetch_bq_job_metrics.clear()
        st.session_state["finops_loaded"] = True

with note_col:
    st.caption(
        "**Zero background polling:** BigQuery is only queried when you click this button. "
        "Each fetch scans approx. 20–30 MiB ($0.00018 at $6.25/TiB list rate; $0.00 within GCP's 1 TiB/mo free tier)."
    )

if not st.session_state["finops_loaded"]:
    st.info("Click **Fetch GCP Data** above to pull current billing and query metrics from GCP.")
    st.stop()

billing_df, billing_err = fetch_billing_data()
jobs_df, jobs_err = fetch_bq_job_metrics()

tab_overview, tab_services, tab_bq = st.tabs(
    ["Actual Spend (MTD)", "Service & SKU Breakdown", "All BigQuery Activity & Costs"]
)

with tab_overview:
    if billing_err:
        st.info(
            "No `gcp_billing_export_resource_v1_*` table found in `acep-devops-2022.billing_export` yet. "
            "GCP populates this table within 24–48 hours after BigQuery billing export is enabled."
        )
        with st.expander("BigQuery diagnostic details"):
            st.code(billing_err)
    elif billing_df.empty:
        st.info("`billing_export` exists, but 0 month-to-date rows have been exported for `acep-devops-2022` yet.")
    else:
        currency = str(billing_df["currency"].iloc[0]) if "currency" in billing_df.columns else "USD"
        mtd_gross = float(billing_df["gross_cost"].sum())
        mtd_credits = float(billing_df["credits"].sum())
        mtd_net = float(billing_df["net_cost"].sum())

        c1, c2, c3 = st.columns(3)
        c1.metric(f"MTD Gross Cost ({currency})", f"${mtd_gross:.4f}")
        c2.metric(f"MTD GCP Credits ({currency})", f"${mtd_credits:.4f}")
        c3.metric(f"MTD Net Billed ({currency})", f"${mtd_net:.4f}")

        daily = billing_df.groupby("usage_date", as_index=False)[["gross_cost", "credits", "net_cost"]].sum()
        st.subheader(f"Daily Net Cost ({currency})")
        st.bar_chart(daily, x="usage_date", y="net_cost")

with tab_services:
    if billing_df.empty:
        st.info("Service and SKU breakdown will populate automatically once `billing_export` receives rows.")
    else:
        by_sku = (
            billing_df.groupby(["service_name", "sku_name", "usage_unit", "currency"], as_index=False)[
                ["usage_amount", "gross_cost", "credits", "net_cost"]
            ]
            .sum()
            .sort_values("net_cost", ascending=False)
        )
        st.dataframe(by_sku, use_container_width=True, hide_index=True)

with tab_bq:
    st.caption(
        "Every completed BigQuery job (`QUERY`, `LOAD`, `EXTRACT`, `COPY`) in the last 30 days—including "
        "dashboard checks, pipeline runs, and agent queries. `List Rate ($)` uses $6.25/TiB before monthly free-tier credits."
    )
    if jobs_err:
        st.warning("Unable to read `INFORMATION_SCHEMA.JOBS_BY_PROJECT` (requires `bigquery.jobs.listAll`).")
        with st.expander("BigQuery diagnostic details"):
            st.code(jobs_err)
    elif jobs_df.empty:
        st.info("No completed BigQuery jobs recorded in the last 30 days.")
    else:
        total_billed_mib = float(jobs_df["total_bytes_billed"].fillna(0).sum()) / (1024**2)
        total_list_usd = float(jobs_df["list_rate_usd"].fillna(0).sum())

        c1, c2, c3 = st.columns(3)
        c1.metric("Total Jobs Run (30d)", f"{len(jobs_df):,}")
        c2.metric("Total Data Billed", f"{total_billed_mib:.2f} MiB")
        c3.metric("Total List Rate Value", f"${total_list_usd:.4f}")

        st.subheader("Top Costliest Jobs (MiB Billed)")
        top_queries = jobs_df.nlargest(10, "mib_billed")[["query_summary", "mib_billed", "list_rate_usd"]]
        st.bar_chart(top_queries, x="query_summary", y="mib_billed")

        st.subheader("Complete Activity & Cost Log")
        display_cols = [
            "creation_time",
            "job_type",
            "statement_type",
            "mib_billed",
            "list_rate_usd",
            "query_summary",
            "user_email",
        ]
        st.dataframe(
            jobs_df[display_cols],
            use_container_width=True,
            hide_index=True,
            column_config={
                "creation_time": st.column_config.DatetimeColumn("Run Time", format="YYYY-MM-DD HH:mm:ss"),
                "job_type": st.column_config.TextColumn("Job Type"),
                "statement_type": st.column_config.TextColumn("Statement"),
                "mib_billed": st.column_config.NumberColumn("Billed (MiB)", format="%.2f MiB"),
                "list_rate_usd": st.column_config.NumberColumn("List Rate ($)", format="$%.6f"),
                "query_summary": st.column_config.TextColumn("Action / Query Preview", width="large"),
                "user_email": st.column_config.TextColumn("Runner"),
            },
        )

        st.subheader("Inspect Full SQL & Exact Bytes")
        selected_idx = st.selectbox(
            "Choose any job to inspect its SQL and exact byte counts",
            options=jobs_df.index.tolist(),
            format_func=lambda i: (
                f"{jobs_df.loc[i, 'creation_time']:%Y-%m-%d %H:%M:%S} | "
                f"{jobs_df.loc[i, 'mib_billed']:.2f} MiB (${jobs_df.loc[i, 'list_rate_usd']:.6f}) | "
                f"{jobs_df.loc[i, 'query_summary'][:60]}"
            ),
        )
        chosen = jobs_df.loc[selected_idx]
        with st.expander("Full Job & Exact GCP Byte Metrics", expanded=True):
            m1, m2, m3 = st.columns(3)
            m1.metric("Bytes Processed", f"{int(chosen['total_bytes_processed'] or 0):,}")
            m2.metric("Bytes Billed", f"{int(chosen['total_bytes_billed'] or 0):,}")
            m3.metric("List Rate Value", f"${chosen['list_rate_usd']:.6f}")
            st.code(chosen["full_query"], language="sql")
