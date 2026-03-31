"""Darwin agent: tool-calling loop over vLLM (OpenAI-compatible API).

The agent receives a technician's question in French, queries the Darwin
Neo4j graph via tools, and returns a structured answer.

Configuration via environment variables:
    VLLM_BASE_URL  (default: http://192.168.80.211:8100/v1)
    VLLM_MODEL     (default: auto-detected from /v1/models)
    VLLM_API_KEY   (default: EMPTY)
"""

from __future__ import annotations

import json
import logging
import os
import time
from typing import Any

from openai import APIConnectionError, APITimeoutError, OpenAI
from vast_8b_darwin_tools import TOOL_REGISTRY

logger = logging.getLogger(__name__)

VLLM_BASE_URL = os.getenv("VLLM_BASE_URL", "http://192.168.80.211:8100/v1")
VLLM_API_KEY = os.getenv("VLLM_API_KEY", "EMPTY")
VLLM_MODEL = os.getenv("VLLM_MODEL", "")

MAX_ITERATIONS = 5

# ---------------------------------------------------------------------------
# OpenAI client
# ---------------------------------------------------------------------------

_client = OpenAI(base_url=VLLM_BASE_URL, api_key=VLLM_API_KEY, timeout=120)


def _get_model() -> str:
    if VLLM_MODEL:
        return VLLM_MODEL
    try:
        models = _client.models.list()
        return models.data[0].id
    except Exception:
        return "default"


# ---------------------------------------------------------------------------
# System prompt
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """\
Tu es un expert technique en maintenance de parcs eoliens et solaires.
Tu reponds en francais, de maniere precise et technique.

## Schema du graphe Neo4j Darwin

Noeuds:
- Farm (788 noeuds) : proprietes name, technology
- EntityType (170 noeuds) : propriete name (ex: GENERATOR, GEARBOX, INVERTER)
- DarwinClass (1007 noeuds) : propriete name (ex: GEN_BEAR_DE_TEMP, WTR_NACELLE_TEMP)
- SignalType (14 noeuds) : propriete name (ex: TEMPERATURE, VIBRATION, ELECTRICAL)

Relations:
- (Farm)-[:HAS_TAG]->(DarwinClass) : le parc mesure ce signal
- (EntityType)-[:HAS_CLASS]->(DarwinClass) : le composant a cette classe de mesure
- (DarwinClass)-[:IS_TYPE]->(SignalType) : la classe est de ce type de signal

## Outils disponibles

1. **execute_cypher** : Execute une requete Cypher arbitraire sur Neo4j.
   Utilise-le pour les requetes complexes (agregations, chemins, etc.).
2. **get_farm_info** : Recupere les infos d'un parc (technologie, nombre de tags,
   repartition par type de signal). Prend un nom de parc (recherche partielle).
3. **search_entity** : Recherche floue sur les noms d'EntityType ou Farm.
   Utile pour trouver le bon nom avant de faire une requete precise.

## Regles
- Utilise les outils pour repondre aux questions factuelles.
- Commence par search_entity si le nom exact n'est pas connu.
- Ecris des requetes Cypher READ-ONLY (pas de CREATE/DELETE/SET).
- Reponds toujours en francais.
"""

# ---------------------------------------------------------------------------
# Tools definition (OpenAI function-calling format)
# ---------------------------------------------------------------------------

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "execute_cypher",
            "description": (
                "Execute a Cypher query on the Neo4j Darwin graph. "
                "Returns JSON with columns, rows, n_rows. Use for complex queries."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "A valid read-only Cypher query.",
                    }
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_farm_info",
            "description": (
                "Get farm metadata: technology, number of tags, measures grouped "
                "by signal type. Case-insensitive partial match on farm name."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "farm_name": {
                        "type": "string",
                        "description": "Farm name or partial name to search.",
                    }
                },
                "required": ["farm_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_entity",
            "description": (
                "Fuzzy search for EntityType or Farm names matching a keyword. "
                "Use this to discover correct names before querying."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "keyword": {
                        "type": "string",
                        "description": "Keyword to search (case-insensitive).",
                    }
                },
                "required": ["keyword"],
            },
        },
    },
]

# ---------------------------------------------------------------------------
# Tool execution
# ---------------------------------------------------------------------------


def _execute_tool_call(name: str, arguments: dict[str, Any]) -> str:
    """Execute a single tool call and return the result as a string."""
    fn = TOOL_REGISTRY.get(name)
    if fn is None:
        return json.dumps({"error": f"Unknown tool: {name}"})
    try:
        return fn(**arguments)
    except TypeError as exc:
        return json.dumps({"error": f"Invalid arguments for {name}: {exc}"})
    except Exception as exc:
        return json.dumps({"error": f"Tool {name} failed: {type(exc).__name__}: {exc}"})


# ---------------------------------------------------------------------------
# Main agent loop
# ---------------------------------------------------------------------------


def ask(question: str) -> dict:
    """Send question to LLM, execute tool calls in a loop, return final answer.

    Parameters
    ----------
    question : str
        The technician's question in French.

    Returns
    -------
    dict
        Keys: answer, cypher_queries, entities, tool_calls, n_iterations, latency_ms
    """
    t0 = time.perf_counter()

    model = _get_model()
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": question},
    ]

    all_tool_calls: list[dict] = []
    cypher_queries: list[str] = []
    entities: list[str] = []
    n_iterations = 0

    for _ in range(MAX_ITERATIONS):
        n_iterations += 1

        try:
            response = _client.chat.completions.create(
                model=model,
                messages=messages,
                tools=TOOLS,
                tool_choice="auto",
                temperature=0.1,
                max_tokens=2048,
            )
        except (APIConnectionError, APITimeoutError) as exc:
            latency_ms = int((time.perf_counter() - t0) * 1000)
            return {
                "answer": f"Erreur: le serveur LLM est injoignable ({type(exc).__name__}).",
                "cypher_queries": cypher_queries,
                "entities": entities,
                "tool_calls": all_tool_calls,
                "n_iterations": n_iterations,
                "latency_ms": latency_ms,
            }
        except Exception as exc:
            latency_ms = int((time.perf_counter() - t0) * 1000)
            return {
                "answer": f"Erreur LLM inattendue: {type(exc).__name__}: {exc}",
                "cypher_queries": cypher_queries,
                "entities": entities,
                "tool_calls": all_tool_calls,
                "n_iterations": n_iterations,
                "latency_ms": latency_ms,
            }

        choice = response.choices[0]
        assistant_message = choice.message

        # Append assistant message to history
        messages.append(assistant_message)

        # No tool calls -> final answer
        if not assistant_message.tool_calls:
            answer_text = assistant_message.content or ""
            latency_ms = int((time.perf_counter() - t0) * 1000)
            return {
                "answer": answer_text,
                "cypher_queries": cypher_queries,
                "entities": entities,
                "tool_calls": all_tool_calls,
                "n_iterations": n_iterations,
                "latency_ms": latency_ms,
            }

        # Execute each tool call
        for tc in assistant_message.tool_calls:
            fn_name = tc.function.name
            try:
                fn_args = json.loads(tc.function.arguments)
            except json.JSONDecodeError:
                fn_args = {}
                logger.warning("Failed to parse tool arguments: %s", tc.function.arguments)

            result_str = _execute_tool_call(fn_name, fn_args)

            # Track metadata
            call_record = {
                "name": fn_name,
                "args": fn_args,
                "result": result_str[:2000],  # Truncate for logging
            }
            all_tool_calls.append(call_record)

            if fn_name == "execute_cypher" and "query" in fn_args:
                cypher_queries.append(fn_args["query"])
            if fn_name == "search_entity":
                try:
                    parsed = json.loads(result_str)
                    for item in parsed.get("results", []):
                        entities.append(item.get("name", ""))
                except (json.JSONDecodeError, AttributeError):
                    pass
            if fn_name == "get_farm_info":
                try:
                    parsed = json.loads(result_str)
                    if isinstance(parsed, list):
                        for item in parsed:
                            entities.append(item.get("farm", ""))
                except (json.JSONDecodeError, AttributeError):
                    pass

            # Append tool result to messages
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": result_str,
                }
            )

    # Max iterations reached
    latency_ms = int((time.perf_counter() - t0) * 1000)
    last_content = (
        messages[-1].get("content", "")
        if isinstance(messages[-1], dict)
        else (getattr(messages[-1], "content", "") or "")
    )
    return {
        "answer": f"Nombre maximum d'iterations atteint ({MAX_ITERATIONS}). Derniere reponse partielle: {last_content}",
        "cypher_queries": cypher_queries,
        "entities": entities,
        "tool_calls": all_tool_calls,
        "n_iterations": n_iterations,
        "latency_ms": latency_ms,
    }


# ---------------------------------------------------------------------------
# CLI for quick testing
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import sys

    q = (
        " ".join(sys.argv[1:])
        if len(sys.argv) > 1
        else "Combien de parcs eoliens existent dans le graphe ?"
    )
    print(f"Question: {q}\n")
    result = ask(q)
    print(f"Reponse: {result['answer']}")
    print(f"\nCypher queries: {result['cypher_queries']}")
    print(f"Entities: {result['entities']}")
    print(f"Tool calls: {len(result['tool_calls'])}")
    print(f"Iterations: {result['n_iterations']}")
    print(f"Latency: {result['latency_ms']} ms")
