"""
Streamlit frontend for the Titanic Chat Agent.

Launch with:
    streamlit run app.py

This file automatically starts the FastAPI server on port 8000 in a
background thread, so a single command is all you need.
"""

from __future__ import annotations

import json
import os
import threading
import time

import httpx
import plotly.graph_objects as go
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------------------------
# Start FastAPI server once per Python process (survives Streamlit reruns)
# ---------------------------------------------------------------------------

_API_HOST = "127.0.0.1"
_API_PORT = 8000
_API_BASE = f"http://{_API_HOST}:{_API_PORT}"

_server_lock = threading.Lock()
_server_started = False


def _run_uvicorn() -> None:
    import uvicorn
    from api import app as fastapi_app

    uvicorn.run(fastapi_app, host=_API_HOST, port=_API_PORT, log_level="error")


def _ensure_api_running() -> None:
    global _server_started
    with _server_lock:
        if _server_started:
            return
        threading.Thread(target=_run_uvicorn, daemon=True).start()
        _server_started = True

    # Poll until the server accepts connections (max ~15 s)
    for _ in range(30):
        try:
            httpx.get(f"{_API_BASE}/health", timeout=1)
            return
        except Exception:
            time.sleep(0.5)


_ensure_api_running()

# ---------------------------------------------------------------------------
# Page config  — must be the very first Streamlit call
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="Titanic Chat Agent",
    page_icon="🚢",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Custom CSS
# ---------------------------------------------------------------------------

st.markdown(
    """
    <style>
    #MainMenu, footer {visibility: hidden;}

    /* Sidebar quick-question buttons: left-aligned, multi-line */
    div[data-testid="stSidebar"] .stButton > button {
        text-align: left !important;
        white-space: normal !important;
        height: auto !important;
        padding: 6px 10px !important;
        font-size: 0.82rem !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Session state initialisation
# ---------------------------------------------------------------------------

if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": (
                "👋 Welcome to the **Titanic Data Explorer**!\n\n"
                "I can answer questions about the 891 passengers on the RMS Titanic. "
                "Ask me anything in plain English and I'll reply with insights and interactive charts.\n\n"
                "**Try one of the example questions in the sidebar, or type your own below.**"
            ),
            "chart": None,
        }
    ]

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------

with st.sidebar:
    st.title("🚢 Titanic Chat Agent")
    st.caption("FastAPI · LangChain · Streamlit")
    st.divider()

    # LLM provider
    provider = st.selectbox(
        "LLM Provider",
        options=["anthropic", "openai"],
        format_func=lambda x: "Anthropic (Claude Haiku)" if x == "anthropic" else "OpenAI (GPT-4o-mini)",
    )

    env_key = (
        os.getenv("ANTHROPIC_API_KEY") if provider == "anthropic" else os.getenv("OPENAI_API_KEY")
    )
    api_key = st.text_input(
        f"{'Anthropic' if provider == 'anthropic' else 'OpenAI'} API Key",
        value=env_key or "",
        type="password",
        placeholder="Paste your API key here",
        help="Sent only to the local FastAPI server — never stored.",
    )

    st.divider()

    # Example questions
    st.markdown("**💡 Example Questions**")
    EXAMPLES = [
        "What percentage of passengers were male on the Titanic?",
        "Show me a histogram of passenger ages",
        "What was the average ticket fare?",
        "How many passengers embarked from each port?",
        "What was the survival rate by class?",
        "Show passenger class distribution",
        "How did gender affect survival?",
        "Give me an overview of the dataset",
    ]
    for q in EXAMPLES:
        if st.button(q, key=f"ex_{q[:28]}", use_container_width=True):
            st.session_state["pending"] = q

    st.divider()

    # Clear chat
    if st.button("🗑️ Clear Chat", use_container_width=True):
        st.session_state.messages = st.session_state.messages[:1]
        st.rerun()

    st.divider()

    # Quick dataset stats
    st.markdown("**📊 Dataset at a glance**")
    try:
        from data_loader import load_titanic

        _df = load_titanic()
        col1, col2 = st.columns(2)
        col1.metric("Passengers", len(_df))
        col2.metric("Survived", f"{_df['Survived'].mean()*100:.1f}%")
        col1.metric("Avg age", f"{_df['Age'].mean():.1f} yrs")
        col2.metric("Avg fare", f"£{_df['Fare'].mean():.2f}")
    except Exception:
        st.caption("Loading dataset…")

# ---------------------------------------------------------------------------
# Main content
# ---------------------------------------------------------------------------

st.title("🚢 Titanic Dataset Chat Agent")
st.markdown(
    "Ask me questions about the Titanic passengers in plain English. "
    "I'll analyse the real dataset and show interactive charts where relevant."
)
st.divider()


def _render_msg(msg: dict) -> None:
    with st.chat_message(msg["role"], avatar="🧑" if msg["role"] == "user" else "🤖"):
        st.markdown(msg["content"])
        if msg.get("chart"):
            try:
                fig = go.Figure(json.loads(msg["chart"]))
                fig.update_layout(margin=dict(l=20, r=20, t=40, b=20))
                st.plotly_chart(fig, use_container_width=True)
            except Exception:
                pass


# Render history
for msg in st.session_state.messages:
    _render_msg(msg)

# ---------------------------------------------------------------------------
# Resolve user input (sidebar button OR chat input)
# ---------------------------------------------------------------------------

user_input: str | None = st.session_state.pop("pending", None)
typed = st.chat_input("Ask about the Titanic passengers…")
if typed:
    user_input = typed

# ---------------------------------------------------------------------------
# Call the API and stream the response
# ---------------------------------------------------------------------------

if user_input:
    st.session_state.messages.append({"role": "user", "content": user_input, "chart": None})
    with st.chat_message("user", avatar="🧑"):
        st.markdown(user_input)

    with st.chat_message("assistant", avatar="🤖"):
        if not api_key:
            msg = "⚠️ No API key found — please enter it in the sidebar."
            st.warning(msg)
            st.session_state.messages.append({"role": "assistant", "content": msg, "chart": None})
        else:
            with st.spinner("Analysing the data…"):
                try:
                    resp = httpx.post(
                        f"{_API_BASE}/chat",
                        json={"message": user_input, "api_key": api_key, "provider": provider},
                        timeout=90,
                    )
                    if resp.status_code == 200:
                        data = resp.json()
                        text = data.get("text", "")
                        chart_json = data.get("chart")
                    else:
                        text = f"❌ API error {resp.status_code}: {resp.json().get('detail', resp.text)}"
                        chart_json = None
                except httpx.TimeoutException:
                    text = "⏱️ The request timed out — please try again."
                    chart_json = None
                except Exception as exc:
                    text = f"❌ Could not reach the backend: {exc}"
                    chart_json = None

            st.markdown(text)
            if chart_json:
                try:
                    fig = go.Figure(json.loads(chart_json))
                    fig.update_layout(margin=dict(l=20, r=20, t=40, b=20))
                    st.plotly_chart(fig, use_container_width=True)
                except Exception:
                    pass

            st.session_state.messages.append(
                {"role": "assistant", "content": text, "chart": chart_json}
            )
