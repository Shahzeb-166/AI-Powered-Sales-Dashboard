"""
ai_agent.py - On-demand visual generation powered by Ollama (local LLM).

How it works:
1. User types a natural language prompt ("show me sales by country as a bar chart")
2. We send the prompt + full schema info to Ollama via its /api/chat endpoint
3. The model returns ONLY executable Python code using plotly + the variable `df`
4. We exec() the code in a sandboxed namespace and return the Figure

Ollama setup:
  - Install Ollama: https://ollama.com/download
  - Pull a model: `ollama pull codellama` or `ollama pull llama3.1`
  - Set OLLAMA_HOST and OLLAMA_MODEL in your .env (defaults below)
"""
import os
import re
import json
import traceback
import requests
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import numpy as np

from data_utils import get_schema_description

# ─── Config (override via .env) ───────────────────────────────────────────────
OLLAMA_HOST  = os.getenv("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "codellama")   # or llama3.1, mistral, etc.

# ─── System prompt ────────────────────────────────────────────────────────────
# Kept very explicit — smaller local models need tight constraints
SYSTEM_PROMPT = """You are a Python data visualization assistant. Your ONLY job is to write Plotly code.

STRICT RULES — follow every one:
1. Output ONLY raw Python code. No markdown, no backticks, no explanations, no comments.
2. A pandas DataFrame called `df` already exists. Never import pandas or read any file.
3. You MUST assign the final figure to a variable named exactly `fig`.
4. Use only: plotly.express as px, plotly.graph_objects as go, pandas as pd, numpy as np.
5. Dark theme for every chart — always include this at the end:
   fig.update_layout(paper_bgcolor="#1a1d27", plot_bgcolor="#0f1117", font=dict(family="IBM Plex Mono, monospace", color="#e8e9f0", size=12))
   fig.update_xaxes(gridcolor="#2a2d3a")
   fig.update_yaxes(gridcolor="#2a2d3a")
6. Always call .reset_index() after groupby and name columns clearly.
7. Never call fig.show().
8. If the request cannot be answered with the data, write:
   fig = go.Figure(); fig.add_annotation(text="Data not available", xref="paper", yref="paper", x=0.5, y=0.5, showarrow=False, font=dict(color="#ff6b6b", size=16))
   fig.update_layout(paper_bgcolor="#1a1d27", plot_bgcolor="#0f1117")
"""

# ─── Palette shared with charts.py ───────────────────────────────────────────
PALETTE = px.colors.qualitative.Bold


def _call_ollama(messages: list[dict], timeout: int = 120) -> str:
    """
    Call the Ollama /api/chat endpoint and return the assistant's reply as a string.
    Raises requests.RequestException on network failure.
    """
    url = f"{OLLAMA_HOST}/api/chat"
    payload = {
        "model":    OLLAMA_MODEL,
        "messages": messages,
        "stream":   False,
        "options": {
            "temperature": 0.1,   # low temp = more deterministic code
            "num_predict": 1024,
        },
    }
    resp = requests.post(url, json=payload, timeout=timeout)
    resp.raise_for_status()
    data = resp.json()
    return data["message"]["content"]


def check_ollama_connection() -> tuple[bool, str]:
    """
    Check whether Ollama is reachable and the configured model is available.
    Returns (ok: bool, message: str).
    """
    try:
        r = requests.get(f"{OLLAMA_HOST}/api/tags", timeout=5)
        r.raise_for_status()
        models = [m["name"].split(":")[0] for m in r.json().get("models", [])]
        base   = OLLAMA_MODEL.split(":")[0]
        if base not in models:
            return False, (
                f"Model '{OLLAMA_MODEL}' not found. "
                f"Available: {', '.join(models) or 'none'}. "
                f"Run: ollama pull {OLLAMA_MODEL}"
            )
        return True, f"Connected to Ollama · model: {OLLAMA_MODEL}"
    except requests.ConnectionError:
        return False, (
            f"Cannot reach Ollama at {OLLAMA_HOST}. "
            "Make sure Ollama is running (`ollama serve`) and OLLAMA_HOST is correct in .env"
        )
    except Exception as exc:
        return False, f"Ollama check failed: {exc}"


def generate_chart_from_prompt(
    prompt: str,
    df: pd.DataFrame,
    conversation_history: list[dict],
) -> tuple[go.Figure | None, str, list[dict]]:
    """
    Send user prompt to Ollama, get Plotly code back, execute it.

    Args:
        prompt:               User's natural language request
        df:                   The (filtered) sales DataFrame
        conversation_history: List of {role, content} dicts for multi-turn memory

    Returns:
        (figure_or_None, status_message, updated_history)
    """
    schema = get_schema_description(df)

    # System message is prepended every call (Ollama stateless)
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    # On first turn inject schema so the model knows the columns
    if not conversation_history:
        first_content = (
            f"Dataset schema (use ONLY these columns):\n{schema}\n\n"
            f"Request: {prompt}"
        )
        messages.append({"role": "user", "content": first_content})
    else:
        # Re-inject schema as a reminder on subsequent turns (local models forget fast)
        messages += conversation_history
        messages.append({"role": "user", "content": prompt})

    updated_history = (conversation_history or []) + [
        {"role": "user", "content": prompt}
    ]

    # ── Call Ollama ──────────────────────────────────────────────────────────
    try:
        raw_reply = _call_ollama(messages)
    except requests.ConnectionError:
        msg = (
            f"⚠️ Cannot reach Ollama at **{OLLAMA_HOST}**.\n\n"
            "Make sure `ollama serve` is running, then try again."
        )
        return _error_figure("Ollama not reachable"), msg, updated_history
    except requests.HTTPError as exc:
        return _error_figure(str(exc)), f"⚠️ Ollama HTTP error: {exc}", updated_history
    except Exception as exc:
        return _error_figure(str(exc)), f"⚠️ Unexpected error: {exc}", updated_history

    # Strip markdown fences if the model wraps code anyway
    raw_code = re.sub(r"```(?:python)?|```", "", raw_reply, flags=re.MULTILINE).strip()

    updated_history.append({"role": "assistant", "content": raw_code})

    # ── Execute code in sandboxed namespace ──────────────────────────────────
    local_ns = {
        "df":      df.copy(),
        "pd":      pd,
        "np":      np,
        "px":      px,
        "go":      go,
        "PALETTE": PALETTE,
    }

    try:
        exec(raw_code, {}, local_ns)  # noqa: S102
    except Exception as exc:
        err = traceback.format_exc()
        return (
            _error_figure(f"Code execution failed:\n{exc}", raw_code),
            f"⚠️ Execution error — see chart.\n\n```\n{err}\n```",
            updated_history,
        )

    fig = local_ns.get("fig")
    if not isinstance(fig, go.Figure):
        return (
            _error_figure("Model returned code but `fig` was not assigned.", raw_code),
            "⚠️ No figure produced. Try rephrasing your request.",
            updated_history,
        )

    return fig, f"✅ Chart generated via **{OLLAMA_MODEL}**.", updated_history


def _error_figure(message: str, code: str = "") -> go.Figure:
    """Return a readable error card as a Plotly figure."""
    display = f"{message}\n\n{'--- Code ---' if code else ''}\n{code[:600]}"
    fig = go.Figure()
    fig.add_annotation(
        text=display.replace("\n", "<br>").replace(" ", "&nbsp;"),
        xref="paper", yref="paper",
        x=0.05, y=0.95,
        xanchor="left", yanchor="top",
        showarrow=False,
        font=dict(size=12, color="#ff6b6b", family="IBM Plex Mono"),
        align="left",
    )
    fig.update_layout(
        paper_bgcolor="#1a1d27",
        plot_bgcolor="#0f1117",
        margin=dict(l=40, r=40, t=40, b=40),
    )
    return fig
