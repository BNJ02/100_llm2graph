"""FastAPI wrapper for the Darwin agent with Langfuse v2 REST tracing.

Serves the agent on port 8200 with CORS enabled for Gradio.
Uses Langfuse v2 ingestion REST API (compatible with server v2.x).

IMPORTANT: Monkey-patches darwin_agent.SYSTEM_PROMPT and darwin_agent.TOOLS
to align with the G v7 training prompt (single tool: execute_cypher).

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
# MONKEY-PATCH: Override agent system prompt & tools to match G v7 training
# ---------------------------------------------------------------------------
# The G v7 model was trained with a single tool (execute_cypher) and a specific
# system prompt. The original darwin_agent.py uses 3 tools and a prompt that
# says "Commence par search_entity" -- which causes 80% search_entity usage.
# We override to match what the model learned during fine-tuning.

_V7_SYSTEM_PROMPT = (
    "Tu es un assistant expert en taxonomie SCADA Darwin pour les energies "
    "renouvelables. Tu aides les techniciens terrain a interroger la base de "
    "donnees Neo4j Darwin.\n\n"
    "Schema du graphe :\n"
    "(:Farm {{name, technology, n_tags, n_classes}}) -[:HAS_TAG {{n_tags}}]-> "
    "(:DarwinClass {{name, signal_type, family}})\n"
    "(:EntityType {{name}}) -[:HAS_CLASS {{signal_type}}]-> (:DarwinClass)\n"
    "(:DarwinClass) -[:IS_TYPE]-> (:SignalType {{name}})\n"
    "(:DarwinClass) -[:EQUIVALENT {{reason}}]-> (:DarwinClass)\n\n"
    "Nodes :\n"
    "- Farm (788) : parc eolien/solaire/hydro/batterie. Proprietes: name "
    "(ex: WIF_CAPLA), technology (WIND/SOLAR/HYDRO/BATTERY/OTHER), n_tags, "
    "n_classes.\n"
    "  Prefixes: WIF_=eolien, SOF_=solaire, GPH_=hydro, BAF_=batterie.\n"
    "- EntityType (170) : type d'equipement (WIND_TURBINE, INVERTER, "
    "GENERATOR...).\n"
    "- DarwinClass (1007) : mesure/capteur (ActivePower, "
    "BearingTemperature...).\n"
    "- SignalType (14) : categorie physique (temperature, voltage, alarm...).\n\n"
    "Relations :\n"
    "- (:Farm)-[:HAS_TAG]->(:DarwinClass) : la ferme a des tags de cette "
    "mesure. n_tags = nombre de tags.\n"
    "- (:EntityType)-[:HAS_CLASS]->(:DarwinClass) : l'equipement peut avoir "
    "cette mesure.\n"
    "- (:DarwinClass)-[:IS_TYPE]->(:SignalType) : la mesure est de ce type "
    "physique.\n"
    "- (:DarwinClass)-[:EQUIVALENT]->(:DarwinClass) : synonyme/alias.\n\n"
    "Utilise l'outil execute_cypher pour interroger la base. Analyse les "
    "resultats et formule une reponse claire et utile pour un technicien "
    "terrain. Reponds toujours en francais."
)

_V7_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "execute_cypher",
            "description": (
                "Execute une requete Cypher sur la base Neo4j Darwin SCADA. "
                "Le graphe contient: Farm (788 sites eolien/solaire/hydro), "
                "EntityType (170 types d equipements), DarwinClass (1007 classes "
                "de mesures/capteurs), SignalType (14 types de signaux physiques). "
                "Relations: Farm-[:HAS_TAG]->DarwinClass, "
                "EntityType-[:HAS_CLASS]->DarwinClass, "
                "DarwinClass-[:IS_TYPE]->SignalType, "
                "DarwinClass-[:EQUIVALENT]->DarwinClass."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "La requete Cypher a executer",
                    }
                },
                "required": ["query"],
            },
        },
    },
]

darwin_agent.SYSTEM_PROMPT = _V7_SYSTEM_PROMPT
darwin_agent.TOOLS = _V7_TOOLS

logger.info(
    "Monkey-patched darwin_agent: SYSTEM_PROMPT (v7 training) + TOOLS (execute_cypher only)"
)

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
    version="0.3.0",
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
            "prompt_version": "v7_training_aligned",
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
