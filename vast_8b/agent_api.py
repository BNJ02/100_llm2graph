"""FastAPI wrapper for the Darwin agent.

Serves the agent on port 8200 with CORS enabled for Gradio.
Optional Langfuse tracing when LANGFUSE_PUBLIC_KEY is set.

Run:
    uvicorn vast_8b_agent_api:app --host 0.0.0.0 --port 8200
    # or
    python vast_8b_agent_api.py
"""

from __future__ import annotations

import logging
import os
import time
from typing import Any

import vast_8b_darwin_agent as darwin_agent
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Langfuse (optional)
# ---------------------------------------------------------------------------

_langfuse = None

if os.getenv("LANGFUSE_PUBLIC_KEY"):
    try:
        from langfuse import Langfuse

        _langfuse = Langfuse(
            public_key=os.environ["LANGFUSE_PUBLIC_KEY"],
            secret_key=os.environ.get("LANGFUSE_SECRET_KEY", ""),
            host=os.environ.get("LANGFUSE_HOST", "https://cloud.langfuse.com"),
        )
        logger.info("Langfuse tracing enabled.")
    except ImportError:
        logger.warning("LANGFUSE_PUBLIC_KEY is set but langfuse package is not installed.")
    except Exception as exc:
        logger.warning("Failed to initialize Langfuse: %s", exc)

# ---------------------------------------------------------------------------
# Pydantic models
# ---------------------------------------------------------------------------


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000, description="Question in French.")


class ToolCallRecord(BaseModel):
    name: str
    args: dict[str, Any]
    result: str


class AskResponse(BaseModel):
    answer: str
    cypher_queries: list[str] = []
    entities: list[str] = []
    tool_calls: list[ToolCallRecord] = []
    n_iterations: int = 0
    latency_ms: int = 0


class HealthResponse(BaseModel):
    status: str
    vllm_ok: bool
    neo4j_ok: bool
    latency_ms: int


# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Darwin Agent API",
    description="LLM agent with Neo4j tool calling for Darwin graph exploration.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@app.post("/ask", response_model=AskResponse)
async def ask_endpoint(request: AskRequest) -> AskResponse:
    """Send a question to the Darwin agent and get a structured answer."""
    trace = None
    if _langfuse:
        try:
            trace = _langfuse.trace(
                name="darwin_agent_ask",
                input={"question": request.question},
            )
        except Exception:
            pass

    result = darwin_agent.ask(request.question)

    if trace:
        try:
            trace.update(
                output={"answer": result["answer"]},
                metadata={
                    "n_iterations": result["n_iterations"],
                    "latency_ms": result["latency_ms"],
                    "n_tool_calls": len(result["tool_calls"]),
                    "cypher_queries": result["cypher_queries"],
                },
            )
        except Exception:
            pass

    return AskResponse(**result)


@app.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """Check vLLM and Neo4j connectivity."""
    t0 = time.perf_counter()
    vllm_ok = False
    neo4j_ok = False

    # Check vLLM
    try:
        from openai import OpenAI

        client = OpenAI(
            base_url=darwin_agent.VLLM_BASE_URL,
            api_key=darwin_agent.VLLM_API_KEY,
            timeout=5,
        )
        client.models.list()
        vllm_ok = True
    except Exception:
        pass

    # Check Neo4j
    try:
        from vast_8b_darwin_tools import execute_cypher

        result = execute_cypher("RETURN 1 AS ok")
        import json

        parsed = json.loads(result)
        neo4j_ok = "error" not in parsed
    except Exception:
        pass

    latency_ms = int((time.perf_counter() - t0) * 1000)
    status = "healthy" if (vllm_ok and neo4j_ok) else "degraded"

    return HealthResponse(
        status=status,
        vllm_ok=vllm_ok,
        neo4j_ok=neo4j_ok,
        latency_ms=latency_ms,
    )


# ---------------------------------------------------------------------------
# Run with python directly
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8200, log_level="info")
