"""
Agent de Planification de Tournée Terrain — ENGIE Darwin (v2)
==============================================================
Utilise `claude -p` (Claude Code CLI) avec un serveur MCP pour les tools.
Le SKILL.md est chargé comme system prompt.
Retourne un JSON structuré parsé par le rendu Gradio.

run_agent_stream() est un générateur qui yield les événements en temps réel.
"""

import json
import logging
import os
import subprocess
import tempfile
from pathlib import Path

# ─────────────────────────── Configuration ───────────────────────────

SKILL_PATH = Path(__file__).parent / "darwin-planning-agent" / "SKILL.md"
MCP_SERVER_PATH = Path(__file__).parent / "mcp_planning_tools.py"

CLAUDE_MODEL = os.environ.get("CLAUDE_MODEL", "opus")
CLAUDE_TIMEOUT = int(os.environ.get("CLAUDE_TIMEOUT", "300"))

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("darwin_agent")


# ─────────────────────────── System Prompt ───────────────────────────

FALLBACK_SYSTEM_PROMPT = """Tu es un agent de planification de tournée terrain pour ENGIE.
Retourne UNIQUEMENT un JSON structuré avec les clés: date, depart, nombre_interventions,
itineraire, interventions, timeline, resume. Pas de markdown, pas de texte autour."""


def load_system_prompt() -> str:
    try:
        raw = SKILL_PATH.read_text(encoding="utf-8")
        if raw.startswith("---"):
            end = raw.find("---", 3)
            if end > 0:
                raw = raw[end + 3:].strip()
        return raw
    except FileNotFoundError:
        logger.warning(f"SKILL.md non trouvé à {SKILL_PATH}")
        return FALLBACK_SYSTEM_PROMPT


# ─────────────────────────── MCP Config ───────────────────────────

def _build_mcp_config() -> dict:
    return {
        "mcpServers": {
            "planning": {
                "command": "python3",
                "args": [str(MCP_SERVER_PATH)],
            }
        }
    }


ALLOWED_TOOLS = ",".join([
    "mcp__planning__query_darwin_neo4j",
    "mcp__planning__get_farm_location",
    "mcp__planning__google_maps_distance_matrix",
    "mcp__planning__google_maps_directions",
])


# ─────────────────────────── Parsing d'un événement ───────────────────────────

def _parse_event(evt: dict) -> list[dict]:
    """Extrait les entrées de trace d'un événement claude verbose."""
    entries = []
    evt_type = evt.get("type", "")

    if evt_type == "assistant":
        msg = evt.get("message", {})
        for block in msg.get("content", []):
            if not isinstance(block, dict):
                continue
            if block.get("type") == "tool_use":
                entries.append({
                    "type": "tool_call",
                    "name": block.get("name", "?"),
                    "input": block.get("input", {}),
                })
            elif block.get("type") == "text":
                text = block.get("text", "").strip()
                if text:
                    entries.append({"type": "thinking", "text": text})

    elif evt_type == "user":
        msg = evt.get("message", {})
        for block in msg.get("content", []):
            if not isinstance(block, dict):
                continue
            if block.get("type") == "tool_result":
                content = block.get("content", "")
                entries.append({"type": "tool_result", "summary": _summarize_tool_result(content)})

    elif evt_type == "result":
        entries.append({
            "type": "result",
            "num_turns": evt.get("num_turns", 0),
            "duration_ms": evt.get("duration_ms", 0),
            "cost_usd": evt.get("total_cost_usd", 0),
            "text": evt.get("result", ""),
        })

    return entries


# ─────────────────────────── Streaming ───────────────────────────

def run_agent_stream(user_message: str):
    """Générateur : yield (trace_partielle, final_text_ou_None) à chaque événement.

    - Tant que l'agent travaille : yield (trace, None)
    - À la fin : yield (trace, final_text)
    - En cas d'erreur : yield (trace, '{"error": "..."}')
    """
    system_prompt = load_system_prompt()
    mcp_config = _build_mcp_config()
    config_fd, config_path = tempfile.mkstemp(suffix=".json", prefix="mcp_planning_")

    try:
        with os.fdopen(config_fd, "w") as f:
            json.dump(mcp_config, f)

        cmd = [
            "claude", "-p",
            "--model", CLAUDE_MODEL,
            "--system-prompt", system_prompt,
            "--mcp-config", config_path,
            "--allowedTools", ALLOWED_TOOLS,
            "--max-turns", "15",
            "--output-format", "stream-json",
            "--verbose",
        ]

        logger.info("Lancement claude -p --output-format stream-json")

        proc = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )

        # Envoyer le message et fermer stdin
        proc.stdin.write(user_message)
        proc.stdin.close()

        import select
        import time

        trace = []
        final_text = None
        buffer = ""
        HEARTBEAT_INTERVAL = 5  # yield un heartbeat toutes les 5s même sans événement
        last_yield = time.time()

        # Rendre stdout non-bloquant via select
        stdout_fd = proc.stdout.fileno()

        while True:
            # Attendre des données avec timeout pour pouvoir envoyer des heartbeats
            ready, _, _ = select.select([stdout_fd], [], [], HEARTBEAT_INTERVAL)

            if ready:
                chunk = os.read(stdout_fd, 8192)
                if not chunk:
                    # EOF — process terminé
                    break
                buffer += chunk.decode("utf-8", errors="replace")

                # Traiter toutes les lignes complètes dans le buffer
                while "\n" in buffer:
                    line, buffer = buffer.split("\n", 1)
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        evt = json.loads(line)
                    except json.JSONDecodeError:
                        continue

                    entries = _parse_event(evt)
                    for entry in entries:
                        trace.append(entry)
                        if entry.get("type") == "result":
                            final_text = entry.get("text", "")

                    if entries:
                        yield trace, final_text
                        last_yield = time.time()
            else:
                # Timeout select → heartbeat (yield la trace inchangée pour garder la connexion)
                if proc.poll() is not None:
                    break  # process terminé
                yield trace, None
                last_yield = time.time()

        proc.wait(timeout=10)

        if proc.returncode != 0 and final_text is None:
            stderr = proc.stderr.read()
            logger.error("claude -p erreur (code %d): %s", proc.returncode, stderr[:200])
            final_text = json.dumps({"error": f"claude -p erreur (code {proc.returncode})"})
            yield trace, final_text

        if final_text is None:
            final_text = json.dumps({"error": "Réponse vide de l'agent"})
            yield trace, final_text

    except FileNotFoundError:
        yield [], json.dumps({"error": "claude CLI non trouvé"})
    except Exception as e:
        logger.error("Erreur: %s", e)
        yield [], json.dumps({"error": str(e)})
    finally:
        try:
            os.unlink(config_path)
        except OSError:
            pass


# ─────────────────────────── Résumé tool result ───────────────────────────

def _summarize_tool_result(content) -> str:
    if not isinstance(content, str) or not content:
        return "(vide)"
    try:
        p = json.loads(content)
        if "queries" in p:
            parts = []
            for q in p["queries"]:
                cypher = q.get("cypher", "")[:80]
                nr = len(q.get("results", []))
                err = q.get("error", "")
                if err:
                    parts.append(f"Cypher: {cypher} → ERREUR: {err[:60]}")
                else:
                    parts.append(f"Cypher: {cypher} → {nr} résultats")
            return " | ".join(parts) if parts else p.get("answer", "")[:100]
        if "commune" in p:
            return f"Localisation: {p['commune']}, {p.get('departement', '')}"
        if "matrix" in p:
            return f"Matrice distances: {len(p['matrix'])} paires"
        if "legs" in p:
            return f"Itinéraire: {len(p['legs'])} étapes, {p.get('total_distance_km', '?')} km"
        if "error" in p:
            return f"Erreur: {p['error']}"
        return content[:100]
    except (json.JSONDecodeError, KeyError):
        return content[:100]


def cleanup():
    pass
