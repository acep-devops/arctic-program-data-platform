import pandas as pd
import streamlit as st

STARTER_PROMPTS = [
    "Summarize the major accomplishments across all extracted reports.",
    "Which communities had microgrid or battery storage work?",
    "How many publications were produced in 2023?",
    "List the top partner organizations mentioned in ARCTIC 1.",
]


def ask_arctic_agent(
    prompt: str,
    programs_df: pd.DataFrame,
    pubs_df: pd.DataFrame,
    ml_df: pd.DataFrame,
) -> str:
    """
    TODO: Replace this stub with your repo's agent (SQL + Vector Search router).
    """
    return (
        f"**[Agent Stub]** Received: *{prompt}*\n\n"
        f"Currently connected to **{len(programs_df)}** programs, "
        f"**{len(pubs_df)}** publications, and **{len(ml_df)}** ML report extractions. "
        "Wire this function to your agent to return live answers."
    )


def render(
    programs_df: pd.DataFrame,
    pubs_df: pd.DataFrame,
    ml_df: pd.DataFrame,
) -> None:
    col_title, col_clear = st.columns([5, 1])
    with col_title:
        st.subheader("Ask ARCTIC AI")
    with col_clear:
        if st.button("Clear chat", use_container_width=True):
            st.session_state["arctic_chat_messages"] = []
            st.rerun()

    if "arctic_chat_messages" not in st.session_state:
        st.session_state["arctic_chat_messages"] = []

    messages = st.session_state["arctic_chat_messages"]

    # Show clickable starter prompts when chat is empty
    selected_starter = None
    if not messages:
        st.caption("Try a starter question or type your own below:")
        selected_starter = st.pills(
            "Starter prompts",
            STARTER_PROMPTS,
            selection_mode="single",
            label_visibility="collapsed",
        )

    # Render chat history
    for msg in messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # Accept either a clicked pill or typed input
    user_prompt = selected_starter or st.chat_input(
        "Ask about ARCTIC projects, publications, or PDF reports..."
    )

    if user_prompt:
        messages.append({"role": "user", "content": user_prompt})
        with st.chat_message("user"):
            st.markdown(user_prompt)

        with st.chat_message("assistant"):
            with st.spinner("Searching ARCTIC data..."):
                reply = ask_arctic_agent(user_prompt, programs_df, pubs_df, ml_df)
            st.markdown(reply)

        messages.append({"role": "assistant", "content": reply})
        if selected_starter:
            st.rerun()
