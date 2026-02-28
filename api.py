"""
FastAPI backend for the Titanic Chat Agent.

Can be run standalone:
    uvicorn api:app --reload --port 8000

Or started automatically by app.py (Streamlit) as a background thread.
"""

from __future__ import annotations

import os
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import agent as agent_module

load_dotenv()

app = FastAPI(title="Titanic Chat Agent API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    message: str
    api_key: Optional[str] = None
    provider: str = "anthropic"  # "anthropic" | "openai"


class ChatResponse(BaseModel):
    text: str
    chart: Optional[str] = None  # Plotly figure JSON


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    api_key = (
        request.api_key
        or os.getenv("ANTHROPIC_API_KEY")
        or os.getenv("OPENAI_API_KEY")
    )
    if not api_key:
        raise HTTPException(
            status_code=400,
            detail="No API key provided. Add it in the sidebar or set ANTHROPIC_API_KEY in .env",
        )

    result = agent_module.run_query(
        query=request.message,
        api_key=api_key,
        provider=request.provider,
    )
    return ChatResponse(text=result["text"], chart=result.get("chart"))
