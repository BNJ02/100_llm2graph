#!/usr/bin/env python3
"""MCP Server: Darwin Expert — LLM text-to-Cypher + Neo4j execution.

Exposes the Darwin taxonomy graph (Neo4j) to any MCP client (Claude Desktop,
Cursor, Claude Code, etc.) via seven tools:

  1. query_darwin        — Natural language -> Cypher -> Neo4j -> formatted results
  2. execute_cypher      — Raw Cypher execution (advanced)
  3. list_entity_types   — All EntityType names
  4. list_signal_types   — All SignalType names with counts
  5. get_equipment_measures — DarwinClass measures for an entity type
  6. list_farms          — All farms by technology
  7. get_farm_measures   — DarwinClass measures observed on a specific farm

Requirements:
    pip install "mcp[cli]" neo4j httpx

Usage:
    python mcp_darwin_expert.py                  # stdio transport (default)
    python mcp_darwin_expert.py --transport sse   # SSE transport (HTTP)

Environment variables (all optional, with defaults):
    NEO4J_URI       bolt://192.168.80.211:7687
    NEO4J_USER      neo4j
    NEO4J_PASSWORD   darwin2026
    VLLM_BASE_URL   http://localhost:8100/v1
    VLLM_MODEL      /models/qwen3-scada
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
# Logging (stderr only — stdout is reserved for MCP JSON-RPC over stdio)
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    stream=sys.stderr,
)
log = logging.getLogger("darwin_expert")

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
NEO4J_URI = os.environ.get("NEO4J_URI", "bolt://192.168.80.211:7687")
NEO4J_USER = os.environ.get("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.environ.get("NEO4J_PASSWORD", "darwin2026")

VLLM_BASE_URL = os.environ.get("VLLM_BASE_URL", "http://192.168.80.211:8100/v1")
VLLM_MODEL = os.environ.get("VLLM_MODEL", "/models/qwen3-scada")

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
    """Execute a Cypher query and return records as list of dicts."""
    driver = _get_driver()
    with driver.session() as session:
        result = session.run(query, parameters=params or {})
        records = []
        for record in result:
            row = {}
            for key in record.keys():
                val = record[key]
                # Convert Neo4j Node/Relationship objects to dicts
                if hasattr(val, "items"):
                    row[key] = dict(val.items())
                elif hasattr(val, "_properties"):
                    row[key] = dict(val._properties)
                else:
                    row[key] = val
            records.append(row)
        return records


# ---------------------------------------------------------------------------
# LLM — text-to-Cypher
# ---------------------------------------------------------------------------
TEXT_TO_CYPHER_SYSTEM = """\
Tu es un expert Neo4j Cypher pour le graphe de taxonomie Darwin (SCADA / energies renouvelables).

## Schema du graphe

Nodes:
  - (:Farm {name, technology, n_tags, n_classes})  — site physique (788 fermes)
  - (:EntityType {name})        — type d'equipement (170, ex: WIND_TURBINE, INVERTER, GENERATOR)
  - (:DarwinClass {name, signal_type, family}) — classe de mesure Darwin (1007)
  - (:SignalType {name})         — type de signal (14, ex: temperature, voltage, status)

Edges:
  - (Farm)-[:HAS_TAG {n_tags}]->(DarwinClass)       — mesures observees sur une ferme
  - (EntityType)-[:HAS_CLASS {signal_type}]->(DarwinClass)
  - (DarwinClass)-[:IS_TYPE]->(SignalType)
  - (DarwinClass)-[:EQUIVALENT {reason}]->(DarwinClass)

Technologie des fermes (prefixe du nom) :
  WIF_ = eolien (452), SOF_ = solaire (289), GPH_ = hydro (28), BAF_ = batteries

## Regles
- Reponds UNIQUEMENT avec la requete Cypher, sans explication, sans markdown.
- Utilise RETURN avec des alias clairs.
- Les noms EntityType sont en UPPER_SNAKE_CASE (ex: 'WIND_TURBINE').
- Les noms DarwinClass sont en CamelCase (ex: 'ActivePower', 'GearOilTemperature').
- Les noms Farm sont en UPPER (ex: 'WIF_CAPLA', 'SOF_PEINT').
- Pour chercher par pattern, utilise CONTAINS ou =~ '(?i).*pattern.*'.
- LIMIT 50 par defaut sauf si l'utilisateur demande plus.
"""


async def _text_to_cypher(question: str) -> str:
    """Call the vLLM model to convert natural language to Cypher."""
    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(
            f"{VLLM_BASE_URL}/chat/completions",
            json={
                "model": VLLM_MODEL,
                "messages": [
                    {"role": "system", "content": TEXT_TO_CYPHER_SYSTEM},
                    {"role": "user", "content": question},
                ],
                "max_tokens": 512,
                "temperature": 0.0,
            },
        )
        resp.raise_for_status()
        data = resp.json()
        raw = data["choices"][0]["message"]["content"].strip()
        # Strip markdown code fences if the model wraps them
        if raw.startswith("```"):
            lines = raw.split("\n")
            # Remove first and last lines (``` markers)
            lines = [l for l in lines if not l.strip().startswith("```")]
            raw = "\n".join(lines).strip()
        return raw


def _format_results(records: list[dict[str, Any]], limit: int = 50) -> str:
    """Format Neo4j records into a readable text table."""
    if not records:
        return "Aucun resultat."

    records = records[:limit]
    keys = list(records[0].keys())

    # Compute column widths
    widths = {k: len(k) for k in keys}
    str_rows = []
    for rec in records:
        row = {}
        for k in keys:
            v = rec[k]
            if isinstance(v, dict):
                s = json.dumps(v, ensure_ascii=False)
            elif v is None:
                s = "null"
            else:
                s = str(v)
            row[k] = s
            widths[k] = max(widths[k], len(s))
        str_rows.append(row)

    # Build table
    header = " | ".join(k.ljust(widths[k]) for k in keys)
    sep = "-+-".join("-" * widths[k] for k in keys)
    lines = [header, sep]
    for row in str_rows:
        lines.append(" | ".join(row[k].ljust(widths[k]) for k in keys))

    result = "\n".join(lines)
    if len(records) == limit:
        result += f"\n\n... (limite a {limit} resultats)"
    return result


# ---------------------------------------------------------------------------
# MCP Server
# ---------------------------------------------------------------------------
mcp = FastMCP(
    "Darwin Expert",
    instructions=(
        "Expert SCADA Darwin taxonomy graph. "
        "Query the Neo4j graph with natural language or raw Cypher. "
        "Browse entity types, signal types, and equipment measures."
    ),
)


@mcp.tool()
async def query_darwin(question: str) -> str:
    """Ask a natural language question about the Darwin SCADA taxonomy.

    The question is converted to Cypher by the LLM, executed on Neo4j,
    and results are returned as a formatted table.

    Examples:
      - "Quelles classes Darwin existent pour un INVERTER ?"
      - "Quels types d'equipements mesurent la temperature ?"
      - "Quelles mesures sur la ferme WIF_CAPLA ?"
      - "L'eolienne WIF_CAPLA ne produit pas, quels capteurs verifier ?"
      - "Combien de fermes eoliennes ?"
      - "Quels sont les synonymes de DcVoltage ?"

    Args:
        question: Natural language question about the Darwin taxonomy.
    """
    try:
        cypher = await _text_to_cypher(question)
    except httpx.ConnectError:
        return (
            "Erreur: impossible de contacter le serveur vLLM a "
            f"{VLLM_BASE_URL}. Verifiez qu'il est demarre."
        )
    except Exception as e:
        return f"Erreur lors de la generation Cypher: {e}"

    log.info("Generated Cypher:\n%s", cypher)

    try:
        records = _run_cypher(cypher)
    except Exception as e:
        return (
            f"Cypher genere:\n```\n{cypher}\n```\n\n"
            f"Erreur d'execution Neo4j: {e}\n\n"
            "Vous pouvez corriger et re-executer avec l'outil execute_cypher."
        )

    table = _format_results(records)
    return f"Cypher:\n```\n{cypher}\n```\n\nResultats ({len(records)} lignes):\n{table}"


@mcp.tool()
async def execute_cypher(cypher: str) -> str:
    """Execute a raw Cypher query on the Darwin Neo4j graph.

    For advanced users who want to write their own Cypher.
    Returns results as a formatted table.

    Args:
        cypher: A valid Cypher query string.
    """
    try:
        records = _run_cypher(cypher)
    except Exception as e:
        return f"Erreur d'execution Neo4j: {e}"

    return _format_results(records)


@mcp.tool()
async def list_entity_types() -> str:
    """List all EntityType names in the Darwin taxonomy graph.

    Returns a sorted list of all equipment types (e.g. INVERTER, WTG,
    TRACKER, WEATHER_STATION, etc.).
    """
    records = _run_cypher(
        "MATCH (e:EntityType) RETURN e.name AS entity_type ORDER BY e.name"
    )
    if not records:
        return "Aucun EntityType trouve."

    names = [r["entity_type"] for r in records]
    return f"{len(names)} entity types:\n" + "\n".join(f"  - {n}" for n in names)


@mcp.tool()
async def list_signal_types() -> str:
    """List all SignalType names with their DarwinClass counts.

    Returns signal types sorted by number of associated classes (descending).
    """
    records = _run_cypher(
        "MATCH (s:SignalType)<-[:IS_TYPE]-(c:DarwinClass) "
        "RETURN s.name AS signal_type, count(c) AS n_classes "
        "ORDER BY n_classes DESC"
    )
    if not records:
        return "Aucun SignalType trouve."

    lines = [f"  - {r['signal_type']}: {r['n_classes']} classes" for r in records]
    return f"{len(records)} signal types:\n" + "\n".join(lines)


@mcp.tool()
async def get_equipment_measures(entity_type: str) -> str:
    """Get all DarwinClass measures for an entity type, grouped by signal type.

    Shows which measurements are expected for a given equipment type
    according to the Darwin taxonomy.

    Args:
        entity_type: Equipment type name (e.g. INVERTER, WTG, TRACKER).
                     Case-sensitive.
    """
    records = _run_cypher(
        "MATCH (e:EntityType {name: $et})-[r:HAS_CLASS]->(c:DarwinClass) "
        "RETURN r.signal_type AS signal_type, c.name AS darwin_class, "
        "       r.source AS source, r.count AS count "
        "ORDER BY r.signal_type, c.name",
        {"et": entity_type},
    )
    if not records:
        # Try case-insensitive fuzzy match to suggest correct name
        fuzzy = _run_cypher(
            "MATCH (e:EntityType) WHERE e.name =~ $pat "
            "RETURN e.name AS name ORDER BY e.name LIMIT 10",
            {"pat": f"(?i).*{entity_type}.*"},
        )
        if fuzzy:
            suggestions = ", ".join(r["name"] for r in fuzzy)
            return (
                f"Aucune mesure trouvee pour '{entity_type}'. "
                f"Suggestions: {suggestions}"
            )
        return f"EntityType '{entity_type}' non trouve dans le graphe."

    # Group by signal_type
    from collections import defaultdict

    groups: dict[str, list[str]] = defaultdict(list)
    for r in records:
        st = r["signal_type"] or "unknown"
        src = r.get("source", "")
        src_tag = f" [{src}]" if src else ""
        groups[st].append(f"{r['darwin_class']}{src_tag}")

    lines = [f"Mesures pour {entity_type} ({len(records)} classes):"]
    for st in sorted(groups.keys()):
        classes = groups[st]
        lines.append(f"\n  [{st}] ({len(classes)} classes):")
        for cls in sorted(classes):
            lines.append(f"    - {cls}")

    return "\n".join(lines)


@mcp.tool()
async def list_farms(technology: str = "") -> str:
    """List farms in the Darwin taxonomy graph, optionally filtered by technology.

    Args:
        technology: Filter by technology (WIND, SOLAR, HYDRO, BATTERY).
                    Empty string = all farms.
    """
    if technology:
        records = _run_cypher(
            "MATCH (f:Farm) WHERE toUpper(f.technology) = toUpper($tech) "
            "RETURN f.name AS farm, f.technology AS tech, "
            "f.n_tags AS n_tags, f.n_classes AS n_classes "
            "ORDER BY f.n_tags DESC",
            {"tech": technology},
        )
    else:
        records = _run_cypher(
            "MATCH (f:Farm) "
            "RETURN f.technology AS tech, count(f) AS n_farms, "
            "sum(f.n_tags) AS total_tags "
            "ORDER BY n_farms DESC"
        )
    if not records:
        return f"Aucune ferme trouvee{' pour ' + technology if technology else ''}."
    return _format_results(records)


@mcp.tool()
async def get_farm_measures(farm_name: str, signal_type: str = "") -> str:
    """Get all DarwinClass measures observed on a specific farm.

    Shows which measurements actually exist on this farm, optionally
    filtered by signal type. Useful for diagnostics: "J'arrive sur
    WIF_CAPLA, quels capteurs sont disponibles ?"

    Args:
        farm_name: Farm name (e.g. WIF_CAPLA, SOF_PEINT). Case-sensitive.
        signal_type: Optional filter (e.g. temperature, alarm, status).
    """
    if signal_type:
        records = _run_cypher(
            "MATCH (f:Farm {name: $farm})-[r:HAS_TAG]->(d:DarwinClass)"
            "-[:IS_TYPE]->(s:SignalType {name: $st}) "
            "RETURN d.name AS measure, d.signal_type AS type, "
            "r.n_tags AS n_tags "
            "ORDER BY d.name",
            {"farm": farm_name, "st": signal_type},
        )
    else:
        records = _run_cypher(
            "MATCH (f:Farm {name: $farm})-[r:HAS_TAG]->(d:DarwinClass) "
            "RETURN d.name AS measure, d.signal_type AS type, "
            "d.family AS family, r.n_tags AS n_tags "
            "ORDER BY d.signal_type, d.name",
            {"farm": farm_name},
        )

    if not records:
        # Fuzzy suggest
        fuzzy = _run_cypher(
            "MATCH (f:Farm) WHERE f.name =~ $pat "
            "RETURN f.name AS name, f.technology AS tech "
            "ORDER BY f.name LIMIT 10",
            {"pat": f"(?i).*{farm_name}.*"},
        )
        if fuzzy:
            suggestions = ", ".join(f"{r['name']} ({r['tech']})" for r in fuzzy)
            return (
                f"Aucune mesure trouvee pour la ferme '{farm_name}'. "
                f"Suggestions: {suggestions}"
            )
        return f"Ferme '{farm_name}' non trouvee dans le graphe."

    # Add farm metadata header
    meta = _run_cypher(
        "MATCH (f:Farm {name: $farm}) "
        "RETURN f.technology AS tech, f.n_tags AS n_tags, f.n_classes AS n_classes",
        {"farm": farm_name},
    )
    header = ""
    if meta:
        m = meta[0]
        header = (
            f"Ferme {farm_name} ({m['tech']}) — "
            f"{m['n_tags']} tags, {m['n_classes']} classes"
        )
        if signal_type:
            header += f" (filtre: {signal_type})"
        header += f"\n\n"

    return header + _format_results(records)


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------
def main():
    import argparse

    parser = argparse.ArgumentParser(description="Darwin Expert MCP Server")
    parser.add_argument(
        "--transport",
        choices=["stdio", "sse"],
        default="stdio",
        help="MCP transport (default: stdio)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8200,
        help="Port for SSE transport (default: 8200)",
    )
    args = parser.parse_args()

    log.info(
        "Starting Darwin Expert MCP server (transport=%s, neo4j=%s, vllm=%s)",
        args.transport,
        NEO4J_URI,
        VLLM_BASE_URL,
    )

    if args.transport == "sse":
        # FastMCP reads host/port from constructor; override them here
        mcp.settings.port = args.port
        mcp.settings.host = "0.0.0.0"
        mcp.run(transport="sse")
    else:
        mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
