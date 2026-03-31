"""Neo4j tool functions for the Darwin agent.

Each function executes a query on Neo4j and returns a JSON string.
Connection is configurable via environment variables:
    NEO4J_URI      (default: bolt://192.168.80.211:7687)
    NEO4J_USER     (default: neo4j)
    NEO4J_PASSWORD (default: darwin2026)
"""

from __future__ import annotations

import json
import os
from contextlib import contextmanager
from typing import Any

from neo4j import GraphDatabase
from neo4j.exceptions import (
    AuthError,
    CypherSyntaxError,
    ServiceUnavailable,
)

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://192.168.80.211:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "darwin2026")

_driver = None


def _get_driver():
    global _driver
    if _driver is None:
        _driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
    return _driver


@contextmanager
def _session():
    driver = _get_driver()
    session = driver.session()
    try:
        yield session
    finally:
        session.close()


def _serialize(value: Any) -> Any:
    """Make Neo4j result values JSON-serializable."""
    if hasattr(value, "items"):  # Node or dict-like
        return dict(value)
    if isinstance(value, (list, tuple)):
        return [_serialize(v) for v in value]
    return value


# ---------------------------------------------------------------------------
# Tool 1: execute_cypher
# ---------------------------------------------------------------------------


def execute_cypher(query: str) -> str:
    """Execute a Cypher query on Neo4j. Returns JSON results.

    Parameters
    ----------
    query : str
        A valid Cypher query. READ-ONLY queries are recommended.

    Returns
    -------
    str
        JSON string with keys ``columns``, ``rows``, ``n_rows``
        or ``error`` on failure.
    """
    try:
        with _session() as session:
            result = session.run(query)
            records = list(result)
            if not records:
                return json.dumps({"columns": [], "rows": [], "n_rows": 0})
            columns = list(records[0].keys())
            rows = [{k: _serialize(record[k]) for k in columns} for record in records]
            return json.dumps(
                {"columns": columns, "rows": rows, "n_rows": len(rows)},
                ensure_ascii=False,
                default=str,
            )
    except CypherSyntaxError as exc:
        return json.dumps({"error": f"Cypher syntax error: {exc}"}, ensure_ascii=False)
    except ServiceUnavailable:
        return json.dumps({"error": "Neo4j is unreachable. Check connection."})
    except AuthError:
        return json.dumps({"error": "Neo4j authentication failed."})
    except Exception as exc:
        return json.dumps(
            {"error": f"Unexpected error: {type(exc).__name__}: {exc}"}, ensure_ascii=False
        )


# ---------------------------------------------------------------------------
# Tool 2: get_farm_info
# ---------------------------------------------------------------------------


def get_farm_info(farm_name: str) -> str:
    """Get farm info: technology, n_tags, measures grouped by signal type.

    Parameters
    ----------
    farm_name : str
        Exact or partial farm name (case-insensitive CONTAINS match).

    Returns
    -------
    str
        JSON string with farm metadata and signal breakdown, or ``error``.
    """
    cypher = """
    MATCH (f:Farm)
    WHERE toLower(f.name) CONTAINS toLower($farm_name)
    OPTIONAL MATCH (f)-[:HAS_TAG]->(dc:DarwinClass)
    OPTIONAL MATCH (dc)-[:IS_TYPE]->(st:SignalType)
    WITH f,
         count(DISTINCT dc) AS n_tags,
         st.name AS signal_type,
         count(dc) AS n_per_signal
    RETURN f.name AS farm,
           f.technology AS technology,
           n_tags,
           collect({signal_type: signal_type, count: n_per_signal}) AS signals
    ORDER BY farm
    LIMIT 10
    """
    try:
        with _session() as session:
            result = session.run(cypher, farm_name=farm_name)
            records = list(result)
            if not records:
                return json.dumps(
                    {"error": f"No farm found matching '{farm_name}'."}, ensure_ascii=False
                )
            farms = []
            for rec in records:
                signals = {
                    s["signal_type"]: s["count"]
                    for s in rec["signals"]
                    if s["signal_type"] is not None
                }
                farms.append(
                    {
                        "farm": rec["farm"],
                        "technology": rec["technology"],
                        "n_tags": rec["n_tags"],
                        "signals_by_type": signals,
                    }
                )
            return json.dumps(farms, ensure_ascii=False, default=str)
    except ServiceUnavailable:
        return json.dumps({"error": "Neo4j is unreachable."})
    except Exception as exc:
        return json.dumps({"error": f"{type(exc).__name__}: {exc}"}, ensure_ascii=False)


# ---------------------------------------------------------------------------
# Tool 3: search_entity
# ---------------------------------------------------------------------------


def search_entity(keyword: str) -> str:
    """Fuzzy search for EntityType or Farm names matching keyword.

    Parameters
    ----------
    keyword : str
        Search term (case-insensitive CONTAINS match on names).

    Returns
    -------
    str
        JSON string with matched entities and farms, or ``error``.
    """
    cypher = """
    CALL {
        MATCH (e:EntityType)
        WHERE toLower(e.name) CONTAINS toLower($kw)
        OPTIONAL MATCH (e)-[:HAS_CLASS]->(dc:DarwinClass)
        RETURN 'EntityType' AS label, e.name AS name,
               count(dc) AS n_classes, null AS technology
        ORDER BY name
        LIMIT 20
      UNION ALL
        MATCH (f:Farm)
        WHERE toLower(f.name) CONTAINS toLower($kw)
        RETURN 'Farm' AS label, f.name AS name,
               null AS n_classes, f.technology AS technology
        ORDER BY name
        LIMIT 20
    }
    RETURN label, name, n_classes, technology
    """
    try:
        with _session() as session:
            result = session.run(cypher, kw=keyword)
            records = list(result)
            if not records:
                return json.dumps(
                    {"results": [], "message": f"Nothing found for '{keyword}'."},
                    ensure_ascii=False,
                )
            items = []
            for rec in records:
                item = {"label": rec["label"], "name": rec["name"]}
                if rec["n_classes"] is not None:
                    item["n_classes"] = rec["n_classes"]
                if rec["technology"] is not None:
                    item["technology"] = rec["technology"]
                items.append(item)
            return json.dumps({"results": items}, ensure_ascii=False, default=str)
    except ServiceUnavailable:
        return json.dumps({"error": "Neo4j is unreachable."})
    except Exception as exc:
        return json.dumps({"error": f"{type(exc).__name__}: {exc}"}, ensure_ascii=False)


# ---------------------------------------------------------------------------
# Registry for the agent
# ---------------------------------------------------------------------------

TOOL_REGISTRY: dict[str, callable] = {
    "execute_cypher": execute_cypher,
    "get_farm_info": get_farm_info,
    "search_entity": search_entity,
}
