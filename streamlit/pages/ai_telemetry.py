"""
File: streamlit/pages/ai_telemetry.py
Purpose: Native Antigravity (agy) & Vertex AI telemetry viewer.
         Reads local SQLite (telemetry.db) populated by agy hooks at $0.00 GCP cost.
         Real GCP dollar spend is tracked in finops.py.
"""
import json
import os
import sqlite3
import pandas as pd
import streamlit as st

LOCAL_TELEMETRY_DB = "telemetry.db"

st.title("AI & Agent Telemetry")
st.caption(
    "Live Antigravity (`agy`) prompts, tool calls, work created, and estimated cost allocation. "
    "For actual billed GCP dollars, see the **FinOps** page."
)


def load_local_telemetry() -> pd.DataFrame:
    if not os.path.exists(LOCAL_TELEMETRY_DB):
        return pd.DataFrame()
    with sqlite3.connect(LOCAL_TELEMETRY_DB) as conn:
        return pd.read_sql_query(
            "SELECT * FROM agy_events ORDER BY timestamp DESC LIMIT 500", conn
        )


def parse_payload_fields(df: pd.DataFrame) -> pd.DataFrame:
    """Extract prompt text and concrete work details from payload_preview JSON."""
    prompts, work_items = [], []
    for raw in df["payload_preview"].fillna(""):
        prompt = ""
        work = ""
        try:
            data = json.loads(raw) if raw else {}
            prompt = str(
                data.get("lastUserInput")
                or data.get("prompt")
                or data.get("userPrompt")
                or ""
            ).strip()
            tc = data.get("toolCall") or data.get("tool_call") or {}
            args = tc.get("args") or {}
            if isinstance(args, dict):
                summary = (
                    args.get("toolSummary")
                    or args.get("CommandLine")
                    or args.get("DirectoryPath")
                    or args.get("TargetFile")
                    or args.get("AbsolutePath")
                    or ""
                )
                work = str(summary).strip()
        except Exception:
            pass
        prompts.append(prompt)
        work_items.append(work)

    out = df.copy()
    out["prompt_text"] = prompts
    out["work_detail"] = work_items
    out["event_date"] = pd.to_datetime(out["timestamp"], errors="coerce").dt.date
    return out


col_btn, col_note = st.columns([1, 3])
with col_btn:
    st.button("Refresh Local DB", type="primary", use_container_width=True)
with col_note:
    st.caption(
        "**Zero GCP cost:** Reads local `telemetry.db` written automatically by "
        "`~/.gemini/antigravity-cli/hooks.json`."
    )

df = load_local_telemetry()

if df.empty:
    st.info(
        "No `agy` events logged yet. Run `make agy-gcp` (or `agy`), send a prompt, "
        "and click **Refresh Local DB**."
    )
    st.stop()

df = parse_payload_fields(df)

# Sidebar filters & daily Vertex AI cost allocator
auth_modes = sorted(df["auth_mode"].dropna().unique().tolist())
selected_modes = st.sidebar.multiselect("Auth Mode", auth_modes, default=auth_modes)
filtered = df[df["auth_mode"].isin(selected_modes)] if selected_modes else df

st.sidebar.divider()
st.sidebar.subheader("Cost Allocation (Estimate)")
daily_gcp_spend = st.sidebar.number_input(
    "GCP Vertex AI Spend for Selected Day ($)",
    min_value=0.0,
    value=0.139,
    step=0.001,
    format="%.4f",
    help="Enter your GCP Billing Vertex AI total for that day to allocate cost across Vertex AI events.",
)

tab_prompts, tab_overview, tab_tools, tab_traces = st.tabs(
    ["Prompt & Work Explorer", "Session Overview", "Tool Activity", "Raw Event Inspector"]
)

with tab_prompts:
    # Fill missing prompt text within the same session using the session's known prompt
    session_prompts = (
        filtered[filtered["prompt_text"] != ""]
        .groupby("session_id")["prompt_text"]
        .first()
        .to_dict()
    )
    work_df = filtered.copy()
    work_df["session_prompt"] = work_df["session_id"].map(session_prompts).fillna("(No prompt captured in payload)")

    # Group by session/prompt
    sessions = (
        work_df.groupby(["session_id", "session_prompt", "auth_mode", "model", "event_date"], as_index=False)
        .agg(
            events=("id", "count"),
            tool_calls=("tool_name", lambda s: (s.fillna("") != "").sum()),
            started_at=("timestamp", "min"),
        )
        .sort_values("started_at", ascending=False)
    )

    # Allocate daily_gcp_spend proportionally across Vertex AI events on the same date
    vertex_events_by_date = (
        work_df[work_df["auth_mode"] == "vertex-ai-adc"]
        .groupby("event_date")["id"]
        .count()
        .to_dict()
    )

    def estimate_cost(row) -> float:
        if row["auth_mode"] != "vertex-ai-adc":
            return 0.0
        total_day_events = vertex_events_by_date.get(row["event_date"], 0)
        if total_day_events == 0:
            return 0.0
        return daily_gcp_spend * (row["events"] / total_day_events)

    sessions["est_cost_usd"] = sessions.apply(estimate_cost, axis=1)

    selected_session = st.selectbox(
        "Select a prompt / session to inspect",
        options=sessions["session_id"].tolist(),
        format_func=lambda sid: (
            f"{sessions.loc[sessions['session_id'] == sid, 'event_date'].iloc[0]} | "
            f"${sessions.loc[sessions['session_id'] == sid, 'est_cost_usd'].iloc[0]:.4f} | "
            f"{sessions.loc[sessions['session_id'] == sid, 'session_prompt'].iloc[0][:80]}"
        ),
    )

    s_row = sessions[sessions["session_id"] == selected_session].iloc[0]
    s_events = work_df[work_df["session_id"] == selected_session].sort_values("timestamp")

    st.markdown("#### Prompt")
    st.info(s_row["session_prompt"])

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Allocated Cost (Est.)", f"${s_row['est_cost_usd']:.4f}")
    m2.metric("Total Events", f"{int(s_row['events'])}")
    m3.metric("Tool Calls", f"{int(s_row['tool_calls'])}")
    m4.metric("Model", str(s_row["model"]))

    st.markdown("#### Events & Work Created")
    st.dataframe(
        s_events[["timestamp", "event_type", "tool_name", "work_detail", "status"]],
        use_container_width=True,
        hide_index=True,
        column_config={
            "timestamp": "Time (UTC)",
            "event_type": "Event",
            "tool_name": "Tool",
            "work_detail": st.column_config.TextColumn("Work / Command / Target", width="large"),
            "status": "Status",
        },
    )

with tab_overview:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Events", f"{len(filtered):,}")
    c2.metric("Vertex AI (ADC) Events", f"{(filtered['auth_mode'] == 'vertex-ai-adc').sum():,}")
    c3.metric("Unique Sessions", f"{filtered['session_id'].nunique():,}")
    err_rate = (filtered["status"].str.upper() != "OK").mean() * 100 if len(filtered) else 0.0
    c4.metric("Error Rate", f"{err_rate:.1f}%")

    st.subheader("Events by Auth Mode & Model")
    summary = (
        filtered.groupby(["auth_mode", "model", "event_type"], as_index=False)
        .size()
        .rename(columns={"size": "events"})
        .sort_values("events", ascending=False)
    )
    st.dataframe(summary, use_container_width=True, hide_index=True)

with tab_tools:
    tool_df = filtered[filtered["tool_name"].fillna("") != ""]
    if tool_df.empty:
        st.info("No tool calls recorded yet.")
    else:
        counts = tool_df["tool_name"].value_counts().reset_index()
        counts.columns = ["tool_name", "calls"]
        st.subheader("Most Used Agent Tools")
        st.bar_chart(counts, x="tool_name", y="calls")
        st.dataframe(counts, use_container_width=True, hide_index=True)

with tab_traces:
    display_cols = ["timestamp", "auth_mode", "event_type", "model", "tool_name", "status"]
    st.dataframe(filtered[display_cols], use_container_width=True, hide_index=True)

    st.subheader("Inspect Event Payload")
    row_idx = st.selectbox(
        "Select event",
        options=filtered.index.tolist(),
        format_func=lambda i: (
            f"{filtered.loc[i, 'timestamp']} | {filtered.loc[i, 'auth_mode']} | "
            f"{filtered.loc[i, 'event_type']} | {filtered.loc[i, 'tool_name'] or '-'}"
        ),
    )
    with st.expander("Raw Hook JSON Payload", expanded=True):
        st.code(str(filtered.loc[row_idx, "payload_preview"] or "{}"), language="json")
