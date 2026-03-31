"""Tests pour l'API FastAPI agent.

Usage: uv run --with pytest --with httpx --with neo4j --with openai --with fastapi python -m pytest test_agent_api.py -v
"""

import json
import os
import pytest

os.environ.setdefault("NEO4J_URI", "bolt://192.168.80.211:7687")
os.environ.setdefault("NEO4J_USER", "neo4j")
os.environ.setdefault("NEO4J_PASSWORD", "darwin2026")
os.environ.setdefault("VLLM_BASE_URL", "http://192.168.80.211:8100/v1")

from agent_api import app

try:
    from httpx import AsyncClient, ASGITransport
    HAS_HTTPX = True
except ImportError:
    HAS_HTTPX = False


class TestDatasetFormat:
    """Verify the enriched dataset is valid."""

    def test_train_parseable(self):
        n = 0
        with open("data/sft_train_v6_8b.jsonl") as f:
            for line in f:
                d = json.loads(line)
                assert "messages" in d
                msgs = d["messages"]
                assert len(msgs) >= 3
                assert msgs[0]["role"] == "system"
                assert msgs[1]["role"] == "user"
                n += 1
        assert n == 1563, f"Expected 1563 train, got {n}"

    def test_test_parseable(self):
        n = 0
        with open("data/sft_test_v5_8b.jsonl") as f:
            for line in f:
                d = json.loads(line)
                assert "messages" in d
                n += 1
        assert n == 146, f"Expected 146 test, got {n}"

    def test_multi_tool_pairs_exist(self):
        """At least 200 pairs should have tool role messages."""
        n_multi = 0
        with open("data/sft_train_v6_8b.jsonl") as f:
            for line in f:
                d = json.loads(line)
                roles = [m["role"] for m in d["messages"]]
                if "tool" in roles:
                    n_multi += 1
        assert n_multi >= 200, f"Only {n_multi} multi-tool pairs (expected >= 200)"

    def test_tool_call_format(self):
        """Tool calls should be parseable JSON in <tool_call> tags."""
        with open("data/sft_train_v6_8b.jsonl") as f:
            for line in f:
                d = json.loads(line)
                for msg in d["messages"]:
                    if msg["role"] == "assistant" and "<tool_call>" in msg["content"]:
                        # Extract tool call JSON
                        content = msg["content"]
                        start = content.index("<tool_call>") + len("<tool_call>")
                        end = content.index("</tool_call>")
                        tc_json = content[start:end].strip()
                        parsed = json.loads(tc_json)
                        assert "name" in parsed
                        assert "arguments" in parsed
                        assert parsed["name"] in ("execute_cypher", "get_farm_info", "search_entity")

    def test_final_answers_in_french(self):
        """Last assistant message (without tool_call) should be in French."""
        n_checked = 0
        with open("data/sft_train_v6_8b.jsonl") as f:
            for line in f:
                d = json.loads(line)
                msgs = d["messages"]
                last_assistant = None
                for msg in reversed(msgs):
                    if msg["role"] == "assistant" and "<tool_call>" not in msg["content"]:
                        last_assistant = msg["content"]
                        break
                if last_assistant:
                    # Should contain French words
                    assert any(w in last_assistant.lower() for w in
                               ["les", "des", "sur", "pour", "est", "sont", "cette",
                                "cette", "vous", "votre", "je", "la", "le", "un", "une",
                                "cypher", "mesure", "capteur", "ferme", "equipement"]), \
                        f"Not French? {last_assistant[:100]}"
                    n_checked += 1
        assert n_checked > 100


class TestAgentApiStructure:
    """Test the FastAPI app structure without vLLM."""

    def test_app_has_routes(self):
        routes = [r.path for r in app.routes]
        assert "/ask" in routes
        assert "/health" in routes

    def test_pydantic_models(self):
        from agent_api import AskRequest, AskResponse
        req = AskRequest(question="test")
        assert req.question == "test"


@pytest.mark.skipif(not HAS_HTTPX, reason="httpx not installed")
class TestAgentApiHealth:
    """Test health endpoint (needs Neo4j but not vLLM)."""

    @pytest.mark.anyio
    async def test_health(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/health")
            assert resp.status_code == 200
            data = resp.json()
            assert data.get("neo4j_ok") is True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
