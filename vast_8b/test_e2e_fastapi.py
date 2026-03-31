#!/usr/bin/env python3
"""
Tests E2E FastAPI agent.

Lance FastAPI en ASGI, envoie des questions, verifie la chaine complete :
question -> FastAPI -> vLLM (tool_call) -> Neo4j -> vLLM (reponse) -> FastAPI

Prerequis: vLLM sur port 8300, Neo4j sur port 7687.

Usage:
    uv run --no-project --with pytest --with httpx --with openai --with neo4j \
        --with fastapi --with uvicorn python -m pytest test_e2e_fastapi.py -v
"""

import json
import os
import sys

import pytest

os.environ["VLLM_BASE_URL"] = "http://localhost:8300/v1"
os.environ["NEO4J_URI"] = "bolt://localhost:7687"
os.environ["NEO4J_USER"] = "neo4j"
os.environ["NEO4J_PASSWORD"] = "darwin2026"

sys.path.insert(0, os.path.dirname(__file__))

from httpx import ASGITransport, AsyncClient
from agent_api import app


@pytest.fixture
def client():
    transport = ASGITransport(app=app)
    return AsyncClient(transport=transport, base_url="http://test", timeout=120)


class TestHealth:
    @pytest.mark.asyncio
    async def test_health_ok(self, client):
        resp = await client.get("/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["neo4j_ok"] is True
        assert data["vllm_ok"] is True

    @pytest.mark.asyncio
    async def test_health_has_latency(self, client):
        resp = await client.get("/health")
        data = resp.json()
        assert "latency_ms" in data
        assert data["latency_ms"] > 0


class TestAskSimple:
    @pytest.mark.asyncio
    async def test_returns_answer(self, client):
        resp = await client.post("/ask", json={"question": "Combien de fermes ?"})
        assert resp.status_code == 200
        data = resp.json()
        assert "answer" in data
        assert len(data["answer"]) > 10

    @pytest.mark.asyncio
    async def test_returns_cypher(self, client):
        resp = await client.post(
            "/ask",
            json={"question": "Combien de fermes eoliennes ?"},
        )
        data = resp.json()
        assert "cypher_queries" in data
        assert len(data["cypher_queries"]) >= 1
        assert "MATCH" in data["cypher_queries"][0].upper()

    @pytest.mark.asyncio
    async def test_returns_tool_calls(self, client):
        resp = await client.post(
            "/ask",
            json={"question": "Quels capteurs de temperature sur le generateur ?"},
        )
        data = resp.json()
        assert "tool_calls" in data
        assert len(data["tool_calls"]) >= 1
        assert data["tool_calls"][0]["name"] in (
            "execute_cypher",
            "get_farm_info",
            "search_entity",
        )

    @pytest.mark.asyncio
    async def test_returns_iterations(self, client):
        resp = await client.post(
            "/ask",
            json={"question": "Liste les types de signaux"},
        )
        data = resp.json()
        assert "n_iterations" in data
        assert data["n_iterations"] >= 1

    @pytest.mark.asyncio
    async def test_latency_field(self, client):
        resp = await client.post(
            "/ask",
            json={"question": "Combien de DarwinClass au total ?"},
        )
        data = resp.json()
        assert "latency_ms" in data
        assert data["latency_ms"] > 0
        assert data["latency_ms"] < 60000  # < 60s


class TestAskFarmSpecific:
    @pytest.mark.asyncio
    async def test_wind_farm(self, client):
        resp = await client.post(
            "/ask",
            json={"question": "Quels capteurs sur WIF_CAPLA ?"},
        )
        data = resp.json()
        assert data["answer"]
        # Should mention wind or capteurs
        answer_lower = data["answer"].lower()
        assert any(w in answer_lower for w in ["capteur", "mesure", "wind", "eol"])

    @pytest.mark.asyncio
    async def test_solar_farm(self, client):
        resp = await client.post(
            "/ask",
            json={"question": "Combien de tags sur SOF_PEINT ?"},
        )
        data = resp.json()
        assert data["answer"]


class TestAskErrorHandling:
    @pytest.mark.asyncio
    async def test_empty_question(self, client):
        resp = await client.post("/ask", json={"question": ""})
        # Should not crash
        assert resp.status_code in (200, 400, 422)

    @pytest.mark.asyncio
    async def test_nonsense_question(self, client):
        resp = await client.post(
            "/ask",
            json={"question": "xyzzy plugh blah blah"},
        )
        # Should return something without crashing
        assert resp.status_code == 200
        data = resp.json()
        assert "answer" in data


class TestAskMultiTool:
    @pytest.mark.asyncio
    async def test_comparison_triggers_multiple_calls(self, client):
        resp = await client.post(
            "/ask",
            json={
                "question": "Compare les capteurs de WIF_CAPLA et SOF_PEINT"
            },
        )
        data = resp.json()
        assert data["answer"]
        # May or may not use multiple tools, but should not crash


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
