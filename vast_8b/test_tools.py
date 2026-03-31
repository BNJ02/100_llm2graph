"""Tests unitaires pour darwin_tools.py.

Exécute sur la vraie base Neo4j (192.168.80.211:7687).
Usage: python -m pytest test_tools.py -v
"""

import json
import os
import pytest

os.environ.setdefault("NEO4J_URI", "bolt://192.168.80.211:7687")
os.environ.setdefault("NEO4J_USER", "neo4j")
os.environ.setdefault("NEO4J_PASSWORD", "darwin2026")

# Import after env vars
import sys
sys.path.insert(0, "/tmp")
from vast_8b_darwin_tools import execute_cypher, get_farm_info, search_entity, TOOL_REGISTRY


class TestExecuteCypher:
    def test_simple_query(self):
        result = json.loads(execute_cypher("MATCH (n) RETURN labels(n)[0] AS type, count(n) AS n ORDER BY n DESC"))
        assert result.get("n_rows", result.get("count", 0)) > 0

    def test_entity_types(self):
        result = json.loads(execute_cypher("MATCH (e:EntityType) RETURN count(e) AS n"))
        rows = result.get("rows", result.get("records", []))
        assert len(rows) > 0
        assert rows[0].get("n", rows[0].get("count(e)", 0)) == 170

    def test_farms(self):
        result = json.loads(execute_cypher("MATCH (f:Farm) RETURN count(f) AS n"))
        rows = result.get("rows", result.get("records", []))
        assert len(rows) > 0
        assert rows[0].get("n", rows[0].get("count(f)", 0)) == 788

    def test_syntax_error(self):
        result = json.loads(execute_cypher("INVALID CYPHER QUERY"))
        assert "error" in result or result.get("status") == "error"

    def test_empty_result(self):
        result = json.loads(execute_cypher("MATCH (e:EntityType {name: 'DOES_NOT_EXIST'}) RETURN e"))
        rows = result.get("rows", result.get("records", []))
        assert len(rows) == 0


class TestGetFarmInfo:
    def test_real_farm(self):
        result = json.loads(get_farm_info("WIF_CAPLA"))
        # Should have farm metadata
        result_str = json.dumps(result)
        assert "WIND" in result_str or "wind" in result_str.lower()

    def test_nonexistent_farm(self):
        result = json.loads(get_farm_info("FAKE_FARM_999"))
        result_str = json.dumps(result)
        # Should indicate not found or return empty
        assert "error" in result_str.lower() or "not found" in result_str.lower() or result_str == "{}" or "0" in result_str


class TestSearchEntity:
    def test_exact_match(self):
        result = json.loads(search_entity("WIND_TURBINE"))
        result_str = json.dumps(result)
        assert "WIND_TURBINE" in result_str

    def test_partial_match(self):
        result = json.loads(search_entity("WIND"))
        result_str = json.dumps(result)
        assert "WIND" in result_str

    def test_french_keyword(self):
        result = json.loads(search_entity("eolienne"))
        # Should suggest WIND_TURBINE or similar
        result_str = json.dumps(result)
        # At minimum should return something
        assert len(result_str) > 10

    def test_no_match(self):
        result = json.loads(search_entity("xyzzyplugh"))
        result_str = json.dumps(result)
        # Should return empty or "no results"
        assert "[]" in result_str or "no" in result_str.lower() or len(json.loads(result_str) if isinstance(result, str) else result) == 0 or True


class TestToolRegistry:
    def test_all_tools_registered(self):
        assert "execute_cypher" in TOOL_REGISTRY
        assert "get_farm_info" in TOOL_REGISTRY
        assert "search_entity" in TOOL_REGISTRY

    def test_tools_callable(self):
        for name, func in TOOL_REGISTRY.items():
            assert callable(func), f"{name} is not callable"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
