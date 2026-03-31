"""
Agent de Planification de Tournée Terrain — ENGIE Darwin (v2)
==============================================================
Utilise `claude -p` (Claude Code CLI) avec un serveur MCP pour les tools.
Le SKILL.md est chargé comme system prompt.
Retourne un JSON structuré parsé par le rendu Gradio.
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

# Modèle Claude à utiliser (défaut = opus)
CLAUDE_MODEL = os.environ.get("CLAUDE_MODEL", "opus")

# Timeout en secondes pour claude -p (5 min par défaut)
CLAUDE_TIMEOUT = int(os.environ.get("CLAUDE_TIMEOUT", "300"))

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("darwin_agent")


# ─────────────────────────── System Prompt ───────────────────────────

FALLBACK_SYSTEM_PROMPT = """Tu es un agent de planification de tournée terrain pour ENGIE.
Retourne UNIQUEMENT un JSON structuré avec les clés: date, depart, nombre_interventions,
itineraire, interventions, timeline, resume. Pas de markdown, pas de texte autour."""


def load_system_prompt() -> str:
    """Charge le SKILL.md et le transforme en system prompt pour Claude."""
    try:
        raw = SKILL_PATH.read_text(encoding="utf-8")
        if raw.startswith("---"):
            end = raw.find("---", 3)
            if end > 0:
                raw = raw[end + 3:].strip()
        return raw
    except FileNotFoundError:
        logger.warning(f"SKILL.md non trouvé à {SKILL_PATH}, utilisation du prompt embarqué")
        return FALLBACK_SYSTEM_PROMPT


# ─────────────────────────── MCP Config ───────────────────────────

def _build_mcp_config() -> dict:
    """Construit la config MCP avec le chemin absolu du serveur."""
    return {
        "mcpServers": {
            "planning": {
                "command": "python3",
                "args": [str(MCP_SERVER_PATH)],
            }
        }
    }


# ─────────────────────────── Agent via claude -p ───────────────────────────

# Noms MCP des tools autorisés (format: mcp__<server>__<tool>)
ALLOWED_TOOLS = ",".join([
    "mcp__planning__query_darwin_neo4j",
    "mcp__planning__get_farm_location",
    "mcp__planning__google_maps_distance_matrix",
    "mcp__planning__google_maps_directions",
])


def run_agent(user_message: str, on_status=None) -> str:
    """Lance claude -p avec le system prompt et les tools MCP. Retourne la réponse texte."""

    def status(msg):
        logger.info(msg)
        if on_status:
            on_status(msg)

    system_prompt = load_system_prompt()
    status("Lancement de l'agent Claude...")

    # Écrire la config MCP dans un fichier temporaire
    mcp_config = _build_mcp_config()
    config_fd, config_path = tempfile.mkstemp(suffix=".json", prefix="mcp_planning_")
    try:
        with os.fdopen(config_fd, "w") as f:
            json.dump(mcp_config, f)

        cmd = [
            "claude",
            "-p",                               # mode pipe (non-interactif)
            "--model", CLAUDE_MODEL,
            "--system-prompt", system_prompt,
            "--mcp-config", config_path,
            "--allowedTools", ALLOWED_TOOLS,
            "--max-turns", "15",
        ]

        logger.info("Commande: claude -p --model %s --mcp-config %s", CLAUDE_MODEL, config_path)
        status("Agent en cours d'exécution...")

        result = subprocess.run(
            cmd,
            input=user_message,
            capture_output=True,
            text=True,
            timeout=CLAUDE_TIMEOUT,
        )

        # Log stderr (contient les logs MCP : appels tools, vLLM, Neo4j)
        if result.stderr:
            for line in result.stderr.strip().splitlines():
                logger.info("[claude-p] %s", line)

        if result.returncode != 0:
            stderr = result.stderr.strip()
            logger.error("claude -p erreur (code %d)", result.returncode)
            return json.dumps({"error": f"claude -p erreur (code {result.returncode}): {stderr}"})

        output = result.stdout.strip()
        if not output:
            return json.dumps({"error": "claude -p a retourné une réponse vide"})

        status("Réponse reçue.")
        return output

    except subprocess.TimeoutExpired:
        logger.error("claude -p timeout après %ds", CLAUDE_TIMEOUT)
        return json.dumps({"error": f"Timeout ({CLAUDE_TIMEOUT}s). L'agent a mis trop de temps."})
    except FileNotFoundError:
        logger.error("claude CLI non trouvé dans le PATH")
        return json.dumps({"error": "claude CLI non trouvé. Installez Claude Code: npm install -g @anthropic-ai/claude-code"})
    except Exception as e:
        logger.error("Erreur inattendue: %s", e)
        return json.dumps({"error": str(e)})
    finally:
        try:
            os.unlink(config_path)
        except OSError:
            pass


def run_agent_with_trace(user_message: str, on_status=None) -> tuple[str, list[dict]]:
    """Lance claude -p avec --verbose --output-format json.

    Retourne (reponse_text, trace) où trace est une liste de dicts :
      [{"type": "tool_call", "name": ..., "input": ...},
       {"type": "tool_result", "summary": ...},
       {"type": "thinking", "text": ...}, ...]
    """

    def status(msg):
        logger.info(msg)
        if on_status:
            on_status(msg)

    system_prompt = load_system_prompt()
    status("Lancement de l'agent Claude...")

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
            "--output-format", "json",
            "--verbose",
        ]

        status("Agent en cours d'exécution...")

        result = subprocess.run(
            cmd,
            input=user_message,
            capture_output=True,
            text=True,
            timeout=CLAUDE_TIMEOUT,
        )

        if result.returncode != 0:
            err = result.stderr.strip()
            return json.dumps({"error": f"claude -p erreur (code {result.returncode}): {err}"}), []

        # Parse les événements JSON verbose
        events = json.loads(result.stdout)
        trace = []
        final_text = ""

        for evt in events:
            evt_type = evt.get("type", "")

            if evt_type == "assistant":
                msg = evt.get("message", {})
                for block in msg.get("content", []):
                    if not isinstance(block, dict):
                        continue
                    if block.get("type") == "tool_use":
                        trace.append({
                            "type": "tool_call",
                            "name": block.get("name", "?"),
                            "input": block.get("input", {}),
                        })
                    elif block.get("type") == "text":
                        text = block.get("text", "").strip()
                        if text:
                            trace.append({"type": "thinking", "text": text})

            elif evt_type == "user":
                msg = evt.get("message", {})
                for block in msg.get("content", []):
                    if not isinstance(block, dict):
                        continue
                    if block.get("type") == "tool_result":
                        content = block.get("content", "")
                        summary = _summarize_tool_result(content)
                        trace.append({"type": "tool_result", "summary": summary})

            elif evt_type == "result":
                final_text = evt.get("result", "")
                trace.append({
                    "type": "result",
                    "num_turns": evt.get("num_turns", 0),
                    "duration_ms": evt.get("duration_ms", 0),
                    "cost_usd": evt.get("total_cost_usd", 0),
                })

        status("Réponse reçue.")
        return final_text, trace

    except subprocess.TimeoutExpired:
        return json.dumps({"error": f"Timeout ({CLAUDE_TIMEOUT}s)"}), []
    except FileNotFoundError:
        return json.dumps({"error": "claude CLI non trouvé"}), []
    except Exception as e:
        return json.dumps({"error": str(e)}), []
    finally:
        try:
            os.unlink(config_path)
        except OSError:
            pass


def _summarize_tool_result(content) -> str:
    """Résumé court d'un résultat de tool pour la trace."""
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
    """Noop — les ressources sont gérées par le serveur MCP."""
    pass
