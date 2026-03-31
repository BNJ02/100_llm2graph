#!/usr/bin/env python3
"""MCP Server: Planning Tools — Outils de planification de tournée terrain.

Expose 4 outils pour l'agent de planification :
  1. query_darwin_neo4j   — Question NL → vLLM (Cypher) → Neo4j → résultats
  2. get_farm_location    — Code ferme → commune/adresse
  3. google_maps_distance_matrix — Matrice distances/durées
  4. google_maps_directions      — Itinéraire optimisé avec waypoints

Requirements:
    pip install "mcp[cli]" neo4j httpx

Usage:
    python mcp_planning_tools.py   # stdio transport (pour claude -p)
"""
from __future__ import annotations

import json
import logging
import os
import sys
from typing import Any

import httpx
from mcp.server.fastmcp import FastMCP
from neo4j import GraphDatabase

# ---------------------------------------------------------------------------
# Logging (stderr — stdout reserved for MCP JSON-RPC)
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    stream=sys.stderr,
)
log = logging.getLogger("planning_tools")

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
NEO4J_URI = os.environ.get("NEO4J_URI", "bolt://192.168.80.211:7687")
NEO4J_USER = os.environ.get("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.environ.get("NEO4J_PASSWORD", "darwin2026")

VLLM_BASE_URL = os.environ.get("VLLM_BASE_URL", "http://192.168.80.211:8100/v1")
VLLM_MODEL = os.environ.get("VLLM_MODEL", "/models/darwin_text2cypher_G_qwen3_4b_instruct_merged_v7")

GOOGLE_MAPS_API_KEY = os.environ.get("GOOGLE_MAPS_API_KEY", "")

# ---------------------------------------------------------------------------
# Neo4j driver (lazy singleton)
# ---------------------------------------------------------------------------
_driver = None


def _get_driver():
    global _driver
    if _driver is None:
        _driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
        _driver.verify_connectivity()
        log.info("Connected to Neo4j at %s", NEO4J_URI)
    return _driver


def _run_cypher(query: str, params: dict | None = None) -> list[dict[str, Any]]:
    driver = _get_driver()
    with driver.session() as session:
        result = session.run(query, parameters=params or {})
        records = []
        for record in result:
            row = {}
            for key in record.keys():
                val = record[key]
                if hasattr(val, "items"):
                    row[key] = dict(val.items())
                elif hasattr(val, "_properties"):
                    row[key] = dict(val._properties)
                else:
                    row[key] = val
            records.append(row)
        return records


# ---------------------------------------------------------------------------
# vLLM text-to-Cypher
# ---------------------------------------------------------------------------
TEXT_TO_CYPHER_SYSTEM = (
    "Convertis la question en Cypher Neo4j pour la taxonomie Darwin SCADA. "
    "Réponds en JSON: {\"cypher\": [\"...\"], \"answer\": \"...\", \"entities\": [\"...\"]}"
)


async def _text_to_cypher(question: str) -> dict:
    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(
            f"{VLLM_BASE_URL}/chat/completions",
            json={
                "model": VLLM_MODEL,
                "messages": [
                    {"role": "system", "content": TEXT_TO_CYPHER_SYSTEM},
                    {"role": "user", "content": question},
                ],
                "temperature": 0.1,
                "max_tokens": 1024,
            },
        )
        resp.raise_for_status()
        content = resp.json()["choices"][0]["message"]["content"]
        j_start = content.find("{")
        j_end = content.rfind("}") + 1
        if j_start >= 0 and j_end > j_start:
            return json.loads(content[j_start:j_end])
        return {"cypher": [], "answer": content, "entities": []}


# ---------------------------------------------------------------------------
# Farm locations (static mapping)
# ---------------------------------------------------------------------------
FARM_LOCATIONS = {
    "WIF_CAPLA": {"commune": "Capla", "departement": "Aude", "address": "Capla, Aude, France"},
    "SOF_PEINT": {"commune": "Peintres", "departement": "Drôme", "address": "Peintres, Drôme, France"},
    "WIF_LHERM": {"commune": "L'Herm", "departement": "Ariège", "address": "L'Herm, Ariège, France"},
}

# ---------------------------------------------------------------------------
# MCP Server
# ---------------------------------------------------------------------------
mcp = FastMCP(
    "Planning Tools",
    instructions=(
        "Outils pour la planification de tournée terrain ENGIE Darwin. "
        "Interrogation taxonomie SCADA, localisation fermes, calcul itinéraires."
    ),
)


@mcp.tool()
async def query_darwin_neo4j(question: str) -> str:
    """Interroge la taxonomie Darwin SCADA via vLLM (Qwen3-8B fine-tuné) puis Neo4j.

    Le modèle génère une requête Cypher à partir de la question en français,
    puis l'exécute sur le graphe Neo4j Darwin.

    Utiliser pour : lister les capteurs d'une ferme, trouver les capteurs pertinents
    pour un type de problème, explorer la taxonomie.

    Args:
        question: Question en français sur la taxonomie Darwin.
    """
    log.info(">>> query_darwin_neo4j appelé avec: %s", question)
    try:
        vllm_resp = await _text_to_cypher(question)
        log.info("<<< vLLM a répondu: cypher=%s", vllm_resp.get("cypher", "?"))
    except httpx.ConnectError:
        return json.dumps({"error": f"vLLM inaccessible à {VLLM_BASE_URL}"}, ensure_ascii=False)
    except httpx.TimeoutException:
        return json.dumps({"error": "vLLM timeout (60s)"}, ensure_ascii=False)
    except Exception as e:
        return json.dumps({"error": f"vLLM: {e}"}, ensure_ascii=False)

    if "error" in vllm_resp:
        return json.dumps(vllm_resp, ensure_ascii=False)

    queries = vllm_resp.get("cypher", [])
    if isinstance(queries, str):
        queries = [queries]

    results = []
    for q in queries:
        if q.strip():
            try:
                records = _run_cypher(q)[:50]
                results.append({"cypher": q, "results": records})
            except Exception as e:
                results.append({"cypher": q, "error": str(e)})

    return json.dumps({
        "answer": vllm_resp.get("answer", ""),
        "entities": vllm_resp.get("entities", []),
        "queries": results,
    }, ensure_ascii=False, default=str)


@mcp.tool()
async def get_farm_location(farm_code: str, location_hint: str = "") -> str:
    """Récupère la localisation géographique d'une ferme Darwin à partir de son code.

    Retourne le nom de la commune, le département et l'adresse pour Google Maps.
    Si la ferme n'est pas dans la table, utilise l'indication du technicien.

    Args:
        farm_code: Code ferme Darwin (ex: WIF_CAPLA, SOF_PEINT).
        location_hint: Indication optionnelle du technicien (ex: "Capla, Aude").
    """
    log.info(">>> get_farm_location appelé: %s (hint=%s)", farm_code, location_hint)
    code = farm_code.upper()
    if code in FARM_LOCATIONS:
        log.info("<<< Ferme trouvée: %s", FARM_LOCATIONS[code]["commune"])
        return json.dumps(FARM_LOCATIONS[code], ensure_ascii=False)

    if location_hint:
        return json.dumps({
            "commune": location_hint.split(",")[0].strip(),
            "address": f"{location_hint}, France",
        }, ensure_ascii=False)

    return json.dumps({
        "error": f"Ferme {code} non trouvée dans la table. Demander la localisation au technicien.",
    }, ensure_ascii=False)


@mcp.tool()
async def google_maps_distance_matrix(origins: list[str], destinations: list[str]) -> str:
    """Calcule les distances et durées entre plusieurs localisations via Google Maps Distance Matrix API.

    Args:
        origins: Liste des adresses/lieux de départ.
        destinations: Liste des adresses/lieux d'arrivée.
    """
    if not GOOGLE_MAPS_API_KEY:
        return json.dumps({"error": "GOOGLE_MAPS_API_KEY non configurée"}, ensure_ascii=False)

    try:
        async with httpx.AsyncClient(timeout=30.0) as c:
            r = await c.get(
                "https://maps.googleapis.com/maps/api/distancematrix/json",
                params={
                    "origins": "|".join(origins),
                    "destinations": "|".join(destinations),
                    "key": GOOGLE_MAPS_API_KEY,
                    "language": "fr",
                    "units": "metric",
                },
            )
            r.raise_for_status()
            d = r.json()

        if d.get("status") != "OK":
            return json.dumps({"error": f"Google Maps: {d.get('status')}"}, ensure_ascii=False)

        matrix = []
        for i, row in enumerate(d.get("rows", [])):
            for j, el in enumerate(row.get("elements", [])):
                if el.get("status") == "OK":
                    matrix.append({
                        "origin": origins[i],
                        "destination": destinations[j],
                        "distance": el["distance"]["text"],
                        "distance_m": el["distance"]["value"],
                        "duration": el["duration"]["text"],
                        "duration_s": el["duration"]["value"],
                    })
        return json.dumps({"matrix": matrix}, ensure_ascii=False)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


@mcp.tool()
async def google_maps_directions(
    origin: str,
    destination: str,
    waypoints: list[str],
    optimize_waypoints: bool = True,
) -> str:
    """Calcule l'itinéraire optimisé avec waypoints via Google Maps Directions API.

    Supporte l'optimisation automatique de l'ordre des étapes.

    Args:
        origin: Adresse de départ.
        destination: Adresse d'arrivée (souvent = origin pour retour).
        waypoints: Liste des étapes intermédiaires.
        optimize_waypoints: Si True, Google optimise l'ordre des étapes.
    """
    if not GOOGLE_MAPS_API_KEY:
        return json.dumps({"error": "GOOGLE_MAPS_API_KEY non configurée"}, ensure_ascii=False)

    try:
        wp = ("optimize:true|" if optimize_waypoints else "") + "|".join(waypoints)
        async with httpx.AsyncClient(timeout=30.0) as c:
            r = await c.get(
                "https://maps.googleapis.com/maps/api/directions/json",
                params={
                    "origin": origin,
                    "destination": destination,
                    "waypoints": wp,
                    "key": GOOGLE_MAPS_API_KEY,
                    "language": "fr",
                    "units": "metric",
                },
            )
            r.raise_for_status()
            d = r.json()

        if d.get("status") != "OK":
            return json.dumps({"error": f"Google Maps: {d.get('status')}"}, ensure_ascii=False)

        route = d["routes"][0]
        legs = []
        total_d, total_t = 0, 0
        for leg in route["legs"]:
            legs.append({
                "start": leg["start_address"],
                "end": leg["end_address"],
                "distance": leg["distance"]["text"],
                "distance_m": leg["distance"]["value"],
                "duration": leg["duration"]["text"],
                "duration_s": leg["duration"]["value"],
            })
            total_d += leg["distance"]["value"]
            total_t += leg["duration"]["value"]

        return json.dumps({
            "legs": legs,
            "optimized_order": route.get("waypoint_order", []),
            "total_distance_km": round(total_d / 1000, 1),
            "total_duration_min": round(total_t / 60),
            "total_duration_text": f"{total_t // 3600}h{(total_t % 3600) // 60:02d}",
        }, ensure_ascii=False)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    log.info(
        "Starting Planning Tools MCP server (neo4j=%s, vllm=%s, gmaps=%s)",
        NEO4J_URI, VLLM_BASE_URL, "configured" if GOOGLE_MAPS_API_KEY else "NOT configured",
    )
    mcp.run(transport="stdio")
