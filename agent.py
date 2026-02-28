"""
LangChain agent that answers natural-language questions about the Titanic dataset.
Supports Anthropic (Claude) and OpenAI as the underlying LLM.
"""

from __future__ import annotations

from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

from data_loader import load_titanic
from tools import make_titanic_tools

SYSTEM_PROMPT = """\
You are a friendly data analyst specialising in the Titanic dataset.
Answer questions about the 891 passengers using the tools provided.

Rules:
- Always call a tool to get accurate numbers — never invent statistics.
- Write a concise, conversational answer (2–4 sentences) that references the
  exact figures the tool returned.
- If a chart was generated, tell the user they can see it below.
- If the question touches multiple topics, pick the single most relevant tool.
"""


def _build_llm(api_key: str, provider: str):
    if provider == "anthropic":
        from langchain_anthropic import ChatAnthropic  # type: ignore

        return ChatAnthropic(
            model="claude-haiku-4-5-20251001",
            anthropic_api_key=api_key,
            temperature=0,
            max_tokens=1024,
        )
    if provider == "openai":
        from langchain_openai import ChatOpenAI  # type: ignore

        return ChatOpenAI(model="gpt-4o-mini", openai_api_key=api_key, temperature=0)
    raise ValueError(f"Unknown provider: {provider!r}")


def run_query(query: str, api_key: str, provider: str = "anthropic") -> dict:
    """
    Run a query and return {"text": str, "chart": str | None}.
    `chart` is a Plotly figure serialised as JSON, or None.
    """
    df = load_titanic()
    chart_store: dict = {}
    tools = make_titanic_tools(df, chart_store)
    llm = _build_llm(api_key, provider)

    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", SYSTEM_PROMPT),
            ("human", "{input}"),
            MessagesPlaceholder(variable_name="agent_scratchpad"),
        ]
    )

    agent = create_tool_calling_agent(llm, tools, prompt)
    executor = AgentExecutor(
        agent=agent,
        tools=tools,
        verbose=False,
        handle_parsing_errors=True,
        max_iterations=4,
    )

    try:
        result = executor.invoke({"input": query})
        text: str = result.get("output", "Sorry, I couldn't process that — please try rephrasing.")
    except Exception as exc:
        text = f"Error while processing your question: {exc}"

    return {"text": text, "chart": chart_store.get("chart")}
