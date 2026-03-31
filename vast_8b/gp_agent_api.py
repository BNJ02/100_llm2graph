"""FastAPI wrapper for the Darwin agent with Langfuse v2 REST tracing.

Serves the agent on port 8200 with CORS enabled for Gradio.
Uses Langfuse v2 ingestion REST API (compatible with server v2.x).

Run:
    python gp_agent_api.py
"""

from __future__ import annotations

import json
import logging
import os
import time
import uuid
from datetime import datetime, timezone
from typing import Any

import requests
import vast_8b_darwin_agent as darwin_agent
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

# ---------------------------------------------------------------------------
# Langfuse v2 REST tracing
# ---------------------------------------------------------------------------

LANGFUSE_HOST = os.getenv("LANGFUSE_HOST", "http://127.0.0.1:3001")
LANGFUSE_PUBLIC_KEY = os.getenv("LANGFUSE_PUBLIC_KEY", "")
LANGFUSE_SECRET_KEY = os.getenv("LANGFUSE_SECRET_KEY", "")
LANGFUSE_ENABLED = bool(LANGFUSE_PUBLIC_KEY and LANGFUSE_SECRET_KEY)

if LANGFUSE_ENABLED:
    logger.info("Langfuse tracing enabled (REST v2) -> %s", LANGFUSE_HOST)
else:
    logger.warning("Langfuse tracing disabled (no keys set).")


def _send_trace(trace_id: str, name: str, input_data: dict, output_data: dict, metadata: dict):
    """Send a trace to Langfuse v2 via REST API."""
    if not LANGFUSE_ENABLED:
        return
    try:
        body = {
            "batch": [
                {
                    "id": str(uuid.uuid4()),
                    "type": "trace-create",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "body": {
                        "id": trace_id,
                        "name": name,
                        "input": input_data,
                        "output": output_data,
                        "metadata": metadata,
                    },
                }
            ]
        }
        resp = requests.post(
            f"{LANGFUSE_HOST}/api/public/ingestion",
            json=body,
            auth=(LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY),
            headers={"Content-Type": "application/json"},
            timeout=5,
        )
        if resp.status_code not in (200, 207):
            logger.warning("Langfuse ingestion failed: %s %s", resp.status_code, resp.text[:200])
    except Exception as exc:
        logger.warning("Langfuse tracing error: %s", exc)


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
    langfuse_ok: bool
    latency_ms: int


# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Darwin Agent API",
    description="LLM agent with Neo4j tool calling for Darwin graph exploration.",
    version="0.2.0",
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
    trace_id = str(uuid.uuid4())

    result = darwin_agent.ask(request.question)

    # Send trace to Langfuse
    _send_trace(
        trace_id=trace_id,
        name="darwin_agent_ask",
        input_data={"question": request.question},
        output_data={"answer": result["answer"]},
        metadata={
            "n_iterations": result["n_iterations"],
            "latency_ms": result["latency_ms"],
            "n_tool_calls": len(result["tool_calls"]),
            "cypher_queries": result["cypher_queries"],
            "entities": result["entities"],
            "tool_calls": [
                {"name": tc["name"], "args": tc["args"]}
                for tc in result["tool_calls"]
            ],
            "model": darwin_agent._get_model(),
        },
    )

    return AskResponse(**result)


@app.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """Check vLLM, Neo4j, and Langfuse connectivity."""
    t0 = time.perf_counter()
    vllm_ok = False
    neo4j_ok = False
    langfuse_ok = False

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
        parsed = json.loads(result)
        neo4j_ok = "error" not in parsed
    except Exception:
        pass

    # Check Langfuse
    if LANGFUSE_ENABLED:
        try:
            resp = requests.get(
                f"{LANGFUSE_HOST}/api/public/health",
                auth=(LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY),
                timeout=3,
            )
            langfuse_ok = resp.status_code == 200
        except Exception:
            pass

    latency_ms = int((time.perf_counter() - t0) * 1000)
    all_ok = vllm_ok and neo4j_ok and (langfuse_ok or not LANGFUSE_ENABLED)
    status = "healthy" if all_ok else "degraded"

    return HealthResponse(
        status=status,
        vllm_ok=vllm_ok,
        neo4j_ok=neo4j_ok,
        langfuse_ok=langfuse_ok,
        latency_ms=latency_ms,
    )


# ---------------------------------------------------------------------------
# Run
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8200, log_level="info")
