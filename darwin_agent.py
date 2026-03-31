"""Darwin Agent — LLM + Neo4j tool calling loop.

Le LLM (vLLM/Qwen3) recoit une question, decide quels outils appeler,
le script execute, renvoie les resultats, et le LLM formule la reponse.

Usage:
    python darwin_agent.py "Quels capteurs de temperature sur le generateur ?"
    python darwin_agent.py  # mode interactif

Prerequis:
    pip install openai neo4j
"""
from __future__ import annotations

import json
import sys
from neo4j import GraphDatabase
from openai import OpenAI

# --- Configuration ---
VLLM_URL = "http://192.168.80.211:8100/v1"
VLLM_MODEL = "/models/qwen25-0.5b-instruct"  # a changer avec votre modele fine-tune
NEO4J_URI = "bolt://192.168.80.211:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "darwin2026"

# --- Connexions ---
llm = OpenAI(base_url=VLLM_URL, api_key="dummy")
driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))

# --- Les outils (tools) disponibles ---
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "execute_cypher",
            "description": (
                "Execute une requete Cypher sur la base Neo4j Darwin SCADA. "
                "Le graphe contient: Farm (788 sites), EntityType (170 equipements), "
                "DarwinClass (1007 mesures), SignalType (14 types de signaux). "
                "Relations: Farm-[:HAS_TAG]->DarwinClass, EntityType-[:HAS_CLASS]->DarwinClass, "
                "DarwinClass-[:IS_TYPE]->SignalType, DarwinClass-[:EQUIVALENT]->DarwinClass. "
                "Prefixes fermes: WIF_=eolien, SOF_=solaire, GPH_=hydro."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "La requete Cypher a executer sur Neo4j"
                    }
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "list_entity_types",
            "description": "Liste tous les types d'equipements (EntityType) disponibles dans la taxonomie Darwin.",
            "parameters": {
                "type": "object",
                "properties": {},
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "list_signal_types",
            "description": "Liste tous les types de signaux physiques (SignalType) avec le nombre de mesures associees.",
            "parameters": {
                "type": "object",
                "properties": {},
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_farm_info",
            "description": "Retourne les informations d'une ferme: technologie, nombre de tags, et les mesures disponibles groupees par type de signal.",
            "parameters": {
                "type": "object",
                "properties": {
                    "farm_name": {
                        "type": "string",
                        "description": "Nom de la ferme (ex: WIF_CAPLA, SOF_PEINT)"
                    }
                },
                "required": ["farm_name"]
            }
        }
    },
]

# --- Implementation des outils ---
def execute_cypher(query: str) -> str:
    """Execute une requete Cypher et retourne les resultats en JSON."""
    try:
        with driver.session() as session:
            result = session.run(query)
            records = [dict(r) for r in result]
            if not records:
                return json.dumps({"status": "ok", "count": 0, "records": []})
            return json.dumps({"status": "ok", "count": len(records), "records": records[:30]}, default=str)
    except Exception as e:
        return json.dumps({"status": "error", "error": str(e)})


def list_entity_types() -> str:
    return execute_cypher(
        "MATCH (e:EntityType)-[:HAS_CLASS]->(d) "
        "RETURN e.name AS entity_type, count(d) AS n_measures "
        "ORDER BY n_measures DESC"
    )


def list_signal_types() -> str:
    return execute_cypher(
        "MATCH (s:SignalType)<-[:IS_TYPE]-(d:DarwinClass) "
        "RETURN s.name AS signal_type, count(d) AS n_classes "
        "ORDER BY n_classes DESC"
    )


def get_farm_info(farm_name: str) -> str:
    meta = execute_cypher(
        f'MATCH (f:Farm {{name: "{farm_name}"}}) '
        f'RETURN f.name AS farm, f.technology AS technology, f.n_tags AS n_tags, f.n_classes AS n_classes'
    )
    measures = execute_cypher(
        f'MATCH (f:Farm {{name: "{farm_name}"}})-[r:HAS_TAG]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType) '
        f'RETURN s.name AS signal_type, collect(d.name) AS measures, count(d) AS n '
        f'ORDER BY n DESC'
    )
    return json.dumps({"meta": json.loads(meta), "measures": json.loads(measures)}, default=str)


# Dispatch table
TOOL_FUNCTIONS = {
    "execute_cypher": lambda args: execute_cypher(args["query"]),
    "list_entity_types": lambda args: list_entity_types(),
    "list_signal_types": lambda args: list_signal_types(),
    "get_farm_info": lambda args: get_farm_info(args["farm_name"]),
}

# --- System prompt ---
SYSTEM_PROMPT = """Tu es un assistant expert de la taxonomie Darwin SCADA pour
les techniciens d'energie renouvelable.

Tu as acces a une base Neo4j avec le graphe Darwin :
- 788 fermes (WIF_=eolien, SOF_=solaire, GPH_=hydro)
- 170 types d'equipements (WIND_TURBINE, INVERTER, GENERATOR...)
- 1007 classes de mesures (ActivePower, GearOilTemperature...)
- 14 types de signaux (temperature, voltage, status, alarm...)

Utilise les outils disponibles pour repondre aux questions.
Tu peux faire PLUSIEURS appels pour affiner ta reponse.
Reponds toujours en francais, de maniere claire et utile pour un technicien sur site."""

MAX_ITERATIONS = 5


# --- Boucle agent ---
def run_agent(question: str) -> str:
    """Execute la boucle agent: LLM <-> Tools."""
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": question},
    ]

    for iteration in range(MAX_ITERATIONS):
        print(f"\n--- Iteration {iteration + 1} ---")

        # Appel LLM avec les tools
        response = llm.chat.completions.create(
            model=VLLM_MODEL,
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
            temperature=0,
            max_tokens=2048,
        )

        msg = response.choices[0].message

        # Si le LLM veut appeler des outils
        if msg.tool_calls:
            # Ajouter le message assistant avec les tool_calls
            messages.append({
                "role": "assistant",
                "content": msg.content or "",
                "tool_calls": [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments,
                        }
                    }
                    for tc in msg.tool_calls
                ]
            })

            # Executer chaque outil
            for tc in msg.tool_calls:
                tool_name = tc.function.name
                try:
                    tool_args = json.loads(tc.function.arguments)
                except json.JSONDecodeError:
                    tool_args = {}

                print(f"  Tool: {tool_name}({json.dumps(tool_args, ensure_ascii=False)[:100]})")

                if tool_name in TOOL_FUNCTIONS:
                    result = TOOL_FUNCTIONS[tool_name](tool_args)
                else:
                    result = json.dumps({"error": f"Outil inconnu: {tool_name}"})

                # Tronquer si trop long
                if len(result) > 4000:
                    parsed = json.loads(result)
                    if "records" in parsed:
                        parsed["records"] = parsed["records"][:15]
                        parsed["truncated"] = True
                        result = json.dumps(parsed, default=str)

                print(f"  Result: {result[:200]}...")

                # Ajouter le resultat de l'outil
                messages.append({
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": result,
                })

        else:
            # Pas d'appel d'outil = reponse finale
            final = msg.content or ""
            print(f"\n--- Reponse finale ---")
            print(final)
            return final

    # Max iterations atteint
    return "Desolee, je n'ai pas reussi a trouver une reponse complete."


# --- Main ---
if __name__ == "__main__":
    if len(sys.argv) > 1:
        question = " ".join(sys.argv[1:])
        run_agent(question)
    else:
        print("Darwin Agent — Posez vos questions (Ctrl+C pour quitter)")
        print("=" * 60)
        while True:
            try:
                question = input("\n> ")
                if question.strip():
                    run_agent(question)
            except (KeyboardInterrupt, EOFError):
                print("\nAu revoir.")
                break

    driver.close()
