"""
Darwin Pipeline — Logique coeur du Text-to-Cypher + Reformulation
==================================================================

Ce fichier contient le pipeline complet pour interroger la taxonomie
SCADA Darwin en langage naturel. Il est independant de Gradio et peut
etre importe dans n'importe quel contexte (MCP, API, CLI...).

Architecture (2 appels au meme modele vLLM) :

    Question du technicien
            |
            v
    [Appel 1] request_llm(question)
        -> Modele fine-tune genere du JSON :
           {"cypher": [...], "answer": "...", "entities": [...]}
        -> Le champ "cypher" contient des requetes Neo4j valides
        -> Le champ "entities" identifie les equipements (GENERATOR, etc.)
        -> Le champ "answer" est inutile (reponse generique du dataset)
            |
            v
    [Execution] run_cypher(query)
        -> Execute le Cypher sur Neo4j
        -> Retourne les records bruts
            |
            v
    [Appel 2] reformuler_resultats(question, records, cypher)
        -> Meme modele vLLM, mais prompt DIFFERENT (generaliste)
        -> Recoit la question + les resultats Neo4j
        -> Genere une vraie reponse en francais

    Resultat : reponse naturelle + donnees structurees

Points techniques importants :
    - Le modele est Qwen3-8B fine-tune sur le schema Darwin
    - Il FAUT utiliser le SYSTEM_PROMPT exact ci-dessous (= celui du fine-tuning)
    - Il FAUT desactiver le thinking mode (enable_thinking: False)
      sinon Qwen3 ajoute <think>...</think> avant le JSON
    - Le modele tourne sur vLLM, port 8200, GPU 1
    - Le modele de base (4B non fine-tune) est sur le port 8100 (collegues)

Config reseau :
    - vLLM 8B fine-tune : http://192.168.80.211:8200/v1
    - Neo4j : bolt://192.168.80.211:7687 (user: neo4j, pass: darwin2026)
    - Modele : /models/darwin_text2cypher_D_qwen3_8b_merged_v5

Dependances :
    pip install openai neo4j
"""

import json
import os
import re

from neo4j import GraphDatabase
from openai import OpenAI


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
NEO4J_URI = os.getenv("NEO4J_URI", "bolt://192.168.80.211:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "darwin2026")
VLLM_URL = os.getenv("VLLM_URL", "http://192.168.80.211:8200/v1")
VLLM_MODEL = os.getenv("VLLM_MODEL", "/models/darwin_text2cypher_D_qwen3_8b_merged_v5")

driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
llm = OpenAI(base_url=VLLM_URL, api_key="dummy")


# ---------------------------------------------------------------------------
# SYSTEM PROMPT — C'est le prompt exact utilise pendant le fine-tuning.
# NE PAS MODIFIER sinon le modele ne reconnaitra pas le format et les
# resultats seront degrades.
# ---------------------------------------------------------------------------
SYSTEM_PROMPT = (
    "Tu es un assistant expert en taxonomie SCADA Darwin pour les energies "
    "renouvelables. Tu traduis les questions de techniciens en requetes "
    "Cypher sur un graphe Neo4j et tu formules une reponse claire.\n\n"
    "Schema du graphe :\n"
    "(:Farm {name, technology, n_tags, n_classes}) -[:HAS_TAG {n_tags}]-> "
    "(:DarwinClass {name, signal_type, family})\n"
    "(:EntityType {name}) -[:HAS_CLASS {signal_type}]-> (:DarwinClass)\n"
    "(:DarwinClass) -[:IS_TYPE]-> (:SignalType {name})\n"
    "(:DarwinClass) -[:EQUIVALENT {reason}]-> (:DarwinClass)\n\n"
    "Nodes :\n"
    "- Farm (788) : parc eolien/solaire/hydro/batterie. Proprietes: name "
    "(ex: WIF_CAPLA), technology (WIND/SOLAR/HYDRO/BATTERY/OTHER), n_tags, "
    "n_classes.\n"
    "  Prefixes: WIF_=eolien, SOF_=solaire, GPH_=hydro, BAF_=batterie.\n"
    "- EntityType (170) : type d'equipement (WIND_TURBINE, INVERTER, "
    "GENERATOR...).\n"
    "- DarwinClass (1007) : mesure/capteur (ActivePower, "
    "BearingTemperature...).\n"
    "- SignalType (14) : categorie physique (temperature, voltage, alarm...).\n\n"
    "Relations :\n"
    "- (:Farm)-[:HAS_TAG]->(:DarwinClass) : la ferme a des tags de cette "
    "mesure. n_tags = nombre de tags.\n"
    "- (:EntityType)-[:HAS_CLASS]->(:DarwinClass) : l'equipement peut avoir "
    "cette mesure.\n"
    "- (:DarwinClass)-[:IS_TYPE]->(:SignalType) : la mesure est de ce type "
    "physique.\n"
    "- (:DarwinClass)-[:EQUIVALENT]->(:DarwinClass) : synonyme/alias.\n\n"
    "Reponds TOUJOURS en JSON avec ce format exact :\n"
    "{\n"
    '  "cypher": ["requete Cypher 1", "requete Cypher 2 (si necessaire)"],\n'
    '  "answer": "Reponse en francais pour le technicien",\n'
    '  "entities": ["ENTITY1", "FARM_NAME"]\n'
    "}\n\n"
    "Regles :\n"
    "- cypher : liste des requetes Cypher a executer (une ou plusieurs)\n"
    "- answer : explication claire et pratique pour un technicien terrain\n"
    "- entities : les EntityType ou Farm mentionnes dans la requete"
)


# ===========================================================================
# ETAPE 1 — Appel LLM : question -> JSON {cypher, answer, entities}
# ===========================================================================

def parse_llm_json(raw):
    """Parse le JSON retourne par le modele.

    Gere 3 cas :
    - JSON propre
    - JSON precede de <think>...</think> (Qwen3 thinking mode)
    - JSON dans un bloc markdown ```json ... ```
    """
    clean = raw.strip()

    # Supprimer les tokens <think>...</think> de Qwen3
    think_match = re.search(r"</think>\s*(.*)", clean, re.DOTALL)
    if think_match:
        clean = think_match.group(1).strip()

    # Tentative directe
    try:
        return json.loads(clean)
    except json.JSONDecodeError:
        pass

    # Extraire depuis un bloc markdown ```json ... ```
    json_block = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", clean, re.DOTALL)
    if json_block:
        try:
            return json.loads(json_block.group(1))
        except json.JSONDecodeError:
            pass

    # Chercher n'importe quel objet JSON dans la reponse
    json_match = re.search(r"\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}", clean, re.DOTALL)
    if json_match:
        try:
            return json.loads(json_match.group(0))
        except json.JSONDecodeError:
            pass

    return None


def request_llm(question):
    """Appel 1 : envoie la question au modele fine-tune, retourne le JSON structure.

    Retourne (parsed_json, error_message).
    parsed_json = {"cypher": [...], "answer": "...", "entities": [...]}

    Le "answer" sera generique (limite du dataset d'entrainement).
    Utiliser reformuler_resultats() apres execution du Cypher pour avoir
    une vraie reponse.
    """
    try:
        response = llm.chat.completions.create(
            model=VLLM_MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": question},
            ],
            temperature=0,
            max_tokens=768,
            # IMPORTANT : desactive le thinking mode de Qwen3
            # sinon le modele genere <think>...</think> avant le JSON
            extra_body={"chat_template_kwargs": {"enable_thinking": False}},
        )
    except Exception as e:
        return None, f"Erreur vLLM : {e}"

    try:
        raw = response.choices[0].message.content.strip()
    except (IndexError, AttributeError):
        return None, "Reponse vide du LLM."

    if not raw:
        return None, "Le LLM a retourne une reponse vide."

    parsed = parse_llm_json(raw)
    if parsed and "cypher" in parsed:
        # Normaliser cypher en liste
        if isinstance(parsed["cypher"], str):
            parsed["cypher"] = [parsed["cypher"]]
        return parsed, None

    return None, "Le LLM n'a pas genere de JSON valide."


# ===========================================================================
# ETAPE 2 — Execution Cypher sur Neo4j
# ===========================================================================

def run_cypher(query, params=None):
    """Execute une requete Cypher et retourne une liste de dicts."""
    with driver.session() as session:
        result = session.run(query, parameters=params or {})
        return [dict(r) for r in result]


def execute_all_cypher(cypher_list):
    """Execute une liste de requetes Cypher, retourne (all_records, errors).

    all_records = liste de tous les records concatenes
    errors = liste des erreurs rencontrees (peut etre vide)
    """
    all_records = []
    errors = []
    for query in cypher_list:
        if not query.strip():
            continue
        try:
            records = run_cypher(query)
            all_records.extend(records)
        except Exception as e:
            errors.append({"cypher": query, "error": str(e)})
    return all_records, errors


# ===========================================================================
# ETAPE 3 — Reformulation : question + resultats -> reponse naturelle
# ===========================================================================

def reformuler_resultats(question, records, cypher_used):
    """Appel 2 : envoie la question + les resultats Neo4j au meme modele
    avec un prompt DIFFERENT (generaliste) pour obtenir une vraie reponse
    en francais.

    Retourne une string (la reponse) ou None en cas d'echec.
    """
    if not records:
        return "Aucun resultat trouve pour cette question."

    # Formater les resultats (max 30 lignes pour le contexte)
    sample = records[:30]
    results_text = json.dumps(sample, ensure_ascii=False, indent=2, default=str)
    if len(records) > 30:
        results_text += f"\n... ({len(records)} resultats au total)"

    prompt = (
        f"Tu es un assistant technique pour des techniciens terrain en energies renouvelables.\n\n"
        f"Le technicien a pose cette question :\n\"{question}\"\n\n"
        f"La requete Cypher executee :\n{cypher_used}\n\n"
        f"Resultats bruts de la base Neo4j :\n{results_text}\n\n"
        f"Donne une reponse claire, concise et utile en francais. "
        f"Resume les resultats de facon pratique pour un technicien terrain. "
        f"Mentionne les chiffres cles et les noms importants. "
        f"Ne dis pas 'Executez la requete Cypher'."
    )

    try:
        response = llm.chat.completions.create(
            model=VLLM_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=512,
            extra_body={"chat_template_kwargs": {"enable_thinking": False}},
        )
        raw = response.choices[0].message.content.strip()
        # Nettoyer les thinking tokens si presents
        think_match = re.search(r"</think>\s*(.*)", raw, re.DOTALL)
        if think_match:
            raw = think_match.group(1).strip()
        return raw if raw else None
    except Exception:
        return None


# ===========================================================================
# PIPELINE COMPLET — Combine les 3 etapes
# ===========================================================================

def query_darwin(question):
    """Pipeline complet : question -> reponse naturelle + donnees.

    Retourne un dict :
    {
        "reponse": "Le generateur dispose de 19 capteurs...",  # langage naturel
        "records": [...],         # resultats bruts Neo4j
        "cypher": ["MATCH ..."],  # requetes executees
        "entities": ["GENERATOR"],  # entites detectees
        "errors": []              # erreurs eventuelles
    }

    Exemple d'utilisation :
        result = query_darwin("Quels capteurs de temperature sur le generateur ?")
        print(result["reponse"])   # -> texte explicatif
        print(result["records"])   # -> donnees brutes
    """
    # Etape 1 : LLM -> JSON
    parsed, err = request_llm(question)
    if err:
        return {"reponse": err, "records": [], "cypher": [], "entities": [], "errors": [err]}

    cypher_list = parsed.get("cypher", [])
    entities = parsed.get("entities", [])

    # Etape 2 : Cypher -> Neo4j
    records, exec_errors = execute_all_cypher(cypher_list)

    # Etape 3 : Reformulation
    cypher_display = "\n\n".join(cypher_list)
    if records:
        reponse = reformuler_resultats(question, records, cypher_display)
        if not reponse:
            reponse = f"{len(records)} resultats trouves."
    else:
        reponse = "Aucun resultat. Essayez de reformuler."

    return {
        "reponse": reponse,
        "records": records,
        "cypher": cypher_list,
        "entities": entities,
        "errors": exec_errors,
    }


# ===========================================================================
# TEST — Lancer directement pour verifier que tout fonctionne
# ===========================================================================

if __name__ == "__main__":
    print("=" * 60)
    print("Test du pipeline Darwin")
    print(f"vLLM : {VLLM_URL} ({VLLM_MODEL})")
    print(f"Neo4j : {NEO4J_URI}")
    print("=" * 60)

    questions = [
        "Quels capteurs de temperature sur le generateur ?",
        "Combien de fermes eoliennes ?",
        "Quelles mesures sur la ferme WIF_CAPLA ?",
    ]

    for q in questions:
        print(f"\nQ: {q}")
        result = query_darwin(q)
        print(f"Reponse: {result['reponse'][:200]}")
        print(f"Records: {len(result['records'])}")
        print(f"Cypher: {result['cypher'][0][:80] if result['cypher'] else 'N/A'}")
        print(f"Entities: {result['entities']}")
        if result['errors']:
            print(f"Erreurs: {result['errors']}")
        print("-" * 60)
