#!/usr/bin/env python3
"""
V8 Dataset Generator — Multi-tool distillation for Darwin Text-to-Cypher
=========================================================================

Generates a v8 tool-calling dataset with 3 tools:
  1. execute_cypher  — free-form Cypher query
  2. get_farm_info   — structured farm metadata
  3. search_entity   — fuzzy search for EntityType/Farm names

Example types:
  A: Single execute_cypher      (from existing v7, updated system prompt)
  B: Comparison                 (2× get_farm_info)
  C: Diagnostic multi-step      (search_entity → execute_cypher)
  D: Error recovery             (search_entity for typos → execute_cypher)
  E: Farm exploration           (get_farm_info → execute_cypher)
  F: Retry after Cypher error   (bad execute_cypher → error → corrected)

Requires: neo4j driver, access to Neo4j at bolt://localhost:7687
"""

import json
import os
import random
import sys
from pathlib import Path

from neo4j import GraphDatabase

# ── Config ──────────────────────────────────────────────────
NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASS = "darwin2026"
DATA_DIR = "/srv/engie_ext/100_llm2graph/00_data"
V7_TRAIN = os.path.join(DATA_DIR, "sft_train_v7_toolcall.jsonl")
V7_TEST = os.path.join(DATA_DIR, "sft_test_v7_toolcall.jsonl")
V8_TRAIN_OUT = os.path.join(DATA_DIR, "sft_train_v8_toolcall.jsonl")
V8_TEST_OUT = os.path.join(DATA_DIR, "sft_test_v8_toolcall.jsonl")

random.seed(42)

# ── System prompt with 3 tools ──────────────────────────────

SYSTEM_PROMPT_V8 = """Tu es un assistant expert en taxonomie SCADA Darwin pour les energies renouvelables. Tu aides les techniciens terrain a interroger la base de donnees Neo4j Darwin.

Schema du graphe :
(:Farm {{name, technology, n_tags, n_classes}}) -[:HAS_TAG {{n_tags}}]-> (:DarwinClass {{name, signal_type, family}})
(:EntityType {{name}}) -[:HAS_CLASS {{signal_type}}]-> (:DarwinClass)
(:DarwinClass) -[:IS_TYPE]-> (:SignalType {{name}})
(:DarwinClass) -[:EQUIVALENT {{reason}}]-> (:DarwinClass)

Nodes :
- Farm (788) : parc eolien/solaire/hydro/batterie. Proprietes: name (ex: WIF_CAPLA), technology (WIND/SOLAR/HYDRO/BATTERY/OTHER), n_tags, n_classes.
  Prefixes: WIF_=eolien, SOF_=solaire, GPH_=hydro, BAF_=batterie.
- EntityType (170) : type d'equipement (WIND_TURBINE, INVERTER, GENERATOR...).
- DarwinClass (1007) : mesure/capteur (ActivePower, BearingTemperature...).
- SignalType (14) : categorie physique (temperature, voltage, alarm...).

Relations :
- (:Farm)-[:HAS_TAG]->(:DarwinClass) : la ferme a des tags de cette mesure. n_tags = nombre de tags.
- (:EntityType)-[:HAS_CLASS]->(:DarwinClass) : l'equipement peut avoir cette mesure.
- (:DarwinClass)-[:IS_TYPE]->(:SignalType) : la mesure est de ce type physique.
- (:DarwinClass)-[:EQUIVALENT]->(:DarwinClass) : synonyme/alias.

Utilise les outils disponibles pour interroger la base. Analyse les resultats et formule une reponse claire et utile pour un technicien terrain. Reponds toujours en francais.
# Tools

You may call one or more functions to assist with the user query.

You are provided with function signatures within <tools></tools> XML tags:
<tools>
{"type": "function", "function": {"name": "execute_cypher", "description": "Execute une requete Cypher sur la base Neo4j Darwin SCADA. Le graphe contient: Farm (788 sites eolien/solaire/hydro), EntityType (170 types d equipements), DarwinClass (1007 classes de mesures/capteurs), SignalType (14 types de signaux physiques). Relations: Farm-[:HAS_TAG]->DarwinClass, EntityType-[:HAS_CLASS]->DarwinClass, DarwinClass-[:IS_TYPE]->SignalType, DarwinClass-[:EQUIVALENT]->DarwinClass.", "parameters": {"type": "object", "properties": {"query": {"type": "string", "description": "La requete Cypher a executer"}}, "required": ["query"]}}}
{"type": "function", "function": {"name": "get_farm_info", "description": "Recupere les informations detaillees d une ferme: technologie, nombre de tags, mesures disponibles groupees par type de signal. Recherche partielle insensible a la casse.", "parameters": {"type": "object", "properties": {"farm_name": {"type": "string", "description": "Nom ou partie du nom de la ferme (ex: WIF_CAPLA, SOF_PEINT)"}}, "required": ["farm_name"]}}}
{"type": "function", "function": {"name": "search_entity", "description": "Recherche floue sur les noms d EntityType ou de Farm. Utile pour trouver le nom exact avant de faire une requete precise.", "parameters": {"type": "object", "properties": {"keyword": {"type": "string", "description": "Mot-cle de recherche (insensible a la casse)"}}, "required": ["keyword"]}}}
</tools>

For each function call, return a json object with function name and arguments within <tool_call></tool_call> XML tags:
<tool_call>
{"name": <function-name>, "arguments": <args-json-object>}
</tool_call>"""

# ── Neo4j helpers ───────────────────────────────────────────

driver = None


def get_driver():
    global driver
    if driver is None:
        driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASS))
    return driver


def _serialize_records(records: list) -> list:
    """Serialize Neo4j record dicts to JSON-safe dicts."""
    clean = []
    for rec in records:
        clean_rec = {}
        for k, v in rec.items():
            if hasattr(v, "items"):
                clean_rec[k] = dict(v)
            elif isinstance(v, list):
                clean_rec[k] = [dict(x) if hasattr(x, "items") else x for x in v]
            else:
                clean_rec[k] = v
        clean.append(clean_rec)
    return clean


def run_cypher(query: str, limit: int = 50) -> dict:
    """Execute Cypher, return {"status": "ok"/"error", ...}."""
    try:
        with get_driver().session() as s:
            result = s.run(query)
            records = [dict(r) for r in result]
            clean = _serialize_records(records)
            return {"status": "ok", "count": len(clean), "records": clean[:limit]}
    except Exception as e:
        return {"status": "error", "error": str(e)[:300]}


def run_cypher_all(query: str) -> list:
    """Execute Cypher, return all records (no limit, for reference data)."""
    with get_driver().session() as s:
        result = s.run(query)
        return _serialize_records([dict(r) for r in result])


def get_farm_info_real(farm_name: str) -> dict:
    """Simulate the get_farm_info tool against Neo4j."""
    q1 = f"""
    MATCH (f:Farm)
    WHERE toLower(f.name) CONTAINS toLower("{farm_name}")
    RETURN f.name AS farm, f.technology AS technology,
           f.n_tags AS n_tags, f.n_classes AS n_classes
    LIMIT 5
    """
    q2 = f"""
    MATCH (f:Farm)-[r:HAS_TAG]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType)
    WHERE toLower(f.name) CONTAINS toLower("{farm_name}")
    WITH f, s.name AS signal_type, collect(d.name) AS measures, count(d) AS n
    RETURN f.name AS farm, signal_type, measures, n
    ORDER BY f.name, n DESC
    """
    try:
        meta = run_cypher(q1)
        measures = run_cypher(q2)
        if meta["status"] == "error":
            return {"error": f"Farm '{farm_name}' not found."}
        if not meta["records"]:
            return {"error": f"No farm matching '{farm_name}'."}

        farms = []
        for m in meta["records"]:
            signals = {}
            for rec in measures.get("records", []):
                if rec["farm"] == m["farm"]:
                    signals[rec["signal_type"]] = {
                        "count": rec["n"],
                        "measures": rec["measures"][:10],
                    }
            farms.append(
                {
                    "farm": m["farm"],
                    "technology": m["technology"],
                    "n_tags": m["n_tags"],
                    "n_classes": m["n_classes"],
                    "signals_by_type": signals,
                }
            )
        return {"status": "ok", "farms": farms}
    except Exception as e:
        return {"error": str(e)[:200]}


def search_entity_real(keyword: str) -> dict:
    """Simulate the search_entity tool against Neo4j."""
    q = f"""
    CALL {{
        MATCH (e:EntityType)
        WHERE toLower(e.name) CONTAINS toLower("{keyword}")
        OPTIONAL MATCH (e)-[:HAS_CLASS]->(dc:DarwinClass)
        RETURN 'EntityType' AS label, e.name AS name,
               count(dc) AS n_classes, null AS technology
        ORDER BY name LIMIT 15
      UNION ALL
        MATCH (f:Farm)
        WHERE toLower(f.name) CONTAINS toLower("{keyword}")
        RETURN 'Farm' AS label, f.name AS name,
               null AS n_classes, f.technology AS technology
        ORDER BY name LIMIT 15
    }}
    RETURN label, name, n_classes, technology
    """
    try:
        result = run_cypher(q)
        if result["status"] == "error":
            return {"results": [], "message": f"Error searching '{keyword}'."}
        items = []
        for rec in result["records"]:
            item = {"label": rec["label"], "name": rec["name"]}
            if rec.get("n_classes") is not None:
                item["n_classes"] = rec["n_classes"]
            if rec.get("technology") is not None:
                item["technology"] = rec["technology"]
            items.append(item)
        if not items:
            return {"results": [], "message": f"Nothing found for '{keyword}'."}
        return {"results": items}
    except Exception as e:
        return {"results": [], "message": str(e)[:200]}


# ── Message formatting helpers ──────────────────────────────


def make_tool_call(name: str, arguments: dict) -> str:
    """Format a <tool_call> string."""
    return f'<tool_call>\n{{"name": "{name}", "arguments": {json.dumps(arguments, ensure_ascii=False)}}}\n</tool_call>'


def make_tool_response(data: dict) -> str:
    """Format a <tool_response> string."""
    return f"<tool_response>\n{json.dumps(data, ensure_ascii=False, default=str)}\n</tool_response>"


def make_conversation(system: str, turns: list[dict]) -> dict:
    """Build a messages list. turns is a list of {role, content}."""
    messages = [{"role": "system", "content": system}]
    messages.extend(turns)
    return {"messages": messages}


# ── Load reference data from Neo4j ──────────────────────────


def load_reference_data():
    """Load farms, entity types, signal types for question generation."""
    data = {}

    # Farms by technology (ALL farms, no limit)
    records = run_cypher_all(
        "MATCH (f:Farm) RETURN f.name AS name, f.technology AS tech, "
        "f.n_tags AS n_tags, f.n_classes AS n_classes ORDER BY f.name"
    )
    farms_by_tech = {}
    for rec in records:
        farms_by_tech.setdefault(rec["tech"], []).append(rec)
    data["farms_by_tech"] = farms_by_tech
    data["all_farms"] = records

    # Entity types (ALL)
    records = run_cypher_all(
        "MATCH (e:EntityType)-[:HAS_CLASS]->(d) "
        "RETURN e.name AS name, count(d) AS n ORDER BY n DESC"
    )
    data["entity_types"] = records

    # Signal types
    records = run_cypher_all(
        "MATCH (s:SignalType)<-[:IS_TYPE]-(d) "
        "RETURN s.name AS name, count(d) AS n ORDER BY n DESC"
    )
    data["signal_types"] = records

    # Equivalences
    records = run_cypher_all(
        "MATCH (d1:DarwinClass)-[r:EQUIVALENT]->(d2:DarwinClass) "
        "RETURN d1.name AS from_class, d2.name AS to_class, r.reason AS reason LIMIT 50"
    )
    data["equivalences"] = records

    return data


# ── Type B: Comparison (2× get_farm_info) ───────────────────

COMPARISON_TEMPLATES = [
    "Compare les parcs {f1} et {f2}",
    "Quelle est la difference entre {f1} et {f2} ?",
    "Quels capteurs sont disponibles sur {f1} versus {f2} ?",
    "{f1} et {f2}, lequel est le mieux instrumente ?",
    "Peux-tu me donner les infos sur {f1} et {f2} ?",
    "Comparaison entre les fermes {f1} et {f2}",
    "Quelles mesures ont en commun {f1} et {f2} ?",
    "Montre-moi les differences d'instrumentation entre {f1} et {f2}",
]


def generate_comparison(ref_data: dict) -> list[dict]:
    """Generate Type B: comparison between 2 farms of same technology."""
    examples = []
    for tech, farms in ref_data["farms_by_tech"].items():
        if len(farms) < 2:
            continue
        # Pick pairs
        n_pairs = min(12, len(farms) // 2)
        sampled = random.sample(farms, min(n_pairs * 2, len(farms)))
        for i in range(0, len(sampled) - 1, 2):
            f1, f2 = sampled[i]["name"], sampled[i + 1]["name"]
            question = random.choice(COMPARISON_TEMPLATES).format(f1=f1, f2=f2)

            # Tool calls
            info1 = get_farm_info_real(f1)
            info2 = get_farm_info_real(f2)

            if "error" in info1 or "error" in info2:
                continue

            # Build answer from real data
            farm1_data = info1.get("farms", [{}])[0] if info1.get("farms") else {}
            farm2_data = info2.get("farms", [{}])[0] if info2.get("farms") else {}

            n1 = farm1_data.get("n_classes", "?")
            n2 = farm2_data.get("n_classes", "?")
            t1 = farm1_data.get("technology", "?")
            t2 = farm2_data.get("technology", "?")
            sig1 = set(farm1_data.get("signals_by_type", {}).keys())
            sig2 = set(farm2_data.get("signals_by_type", {}).keys())
            common = sig1 & sig2
            only1 = sig1 - sig2
            only2 = sig2 - sig1

            answer_parts = [
                f"Voici la comparaison entre {f1} et {f2} :",
                f"- {f1} ({t1}) : {n1} classes de mesures, {len(sig1)} types de signaux",
                f"- {f2} ({t2}) : {n2} classes de mesures, {len(sig2)} types de signaux",
            ]
            if common:
                answer_parts.append(
                    f"- Types de signaux en commun : {', '.join(sorted(common))}"
                )
            if only1:
                answer_parts.append(
                    f"- Specifiques a {f1} : {', '.join(sorted(only1))}"
                )
            if only2:
                answer_parts.append(
                    f"- Specifiques a {f2} : {', '.join(sorted(only2))}"
                )
            better = f1 if (n1 or 0) > (n2 or 0) else f2
            answer_parts.append(
                f"{better} est legerement mieux instrumente en nombre de classes."
            )

            turns = [
                {"role": "user", "content": question},
                {
                    "role": "assistant",
                    "content": make_tool_call("get_farm_info", {"farm_name": f1}),
                },
                {"role": "user", "content": make_tool_response(info1)},
                {
                    "role": "assistant",
                    "content": make_tool_call("get_farm_info", {"farm_name": f2}),
                },
                {"role": "user", "content": make_tool_response(info2)},
                {"role": "assistant", "content": "\n".join(answer_parts)},
            ]
            examples.append(make_conversation(SYSTEM_PROMPT_V8, turns))

    return examples


# ── Type C: Diagnostic multi-step (search → cypher) ─────────

DIAGNOSTIC_TEMPLATES = [
    (
        "Quels capteurs surveiller sur un {entity_fr} ?",
        "{keyword}",
        'MATCH (e:EntityType {{name: "{entity}"}})-[:HAS_CLASS]->(d:DarwinClass)\nRETURN d.name AS capteur, d.signal_type AS type\nORDER BY d.signal_type, d.name;',
    ),
    (
        "Comment monitorer la temperature d'un {entity_fr} ?",
        "{keyword}",
        'MATCH (e:EntityType {{name: "{entity}"}})-[:HAS_CLASS]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType {{name: "temperature"}})\nRETURN d.name AS capteur;',
    ),
    (
        "Quelles alarmes existent pour un {entity_fr} ?",
        "{keyword}",
        'MATCH (e:EntityType {{name: "{entity}"}})-[:HAS_CLASS]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType {{name: "alarm"}})\nRETURN d.name AS alarme;',
    ),
    (
        "Quels signaux de puissance mesure-t-on sur un {entity_fr} ?",
        "{keyword}",
        'MATCH (e:EntityType {{name: "{entity}"}})-[:HAS_CLASS]->(d:DarwinClass)\nWHERE d.signal_type IN ["power_active", "power_reactive"]\nRETURN d.name AS capteur, d.signal_type AS type;',
    ),
]

ENTITY_FR_MAP = {
    "WIND_TURBINE": ("eolienne", "turbine"),
    "GENERATOR": ("generateur", "generator"),
    "GEARBOX": ("multiplicateur", "gearbox"),
    "INVERTER": ("onduleur", "inverter"),
    "TRANSFORMER": ("transformateur", "transformer"),
    "GRID_STATION": ("poste de livraison", "grid"),
    "WEATHER_STATION": ("station meteo", "meteo"),
    "YAW_SYSTEM": ("systeme d'orientation", "yaw"),
    "PITCH_SYSTEM": ("systeme de pitch", "pitch"),
    "COOLING_SYSTEM": ("systeme de refroidissement", "cooling"),
    "HYDRAULIC_SYSTEM": ("systeme hydraulique", "hydraulic"),
    "LUBRICATION_SYSTEM": ("systeme de lubrification", "lubrication"),
    "BRAKE_SYSTEM": ("systeme de freinage", "brake"),
    "TOWER": ("tour", "tower"),
    "BLADE": ("pale", "blade"),
    "ROTOR": ("rotor", "rotor"),
    "NACELLE": ("nacelle", "nacelle"),
    "BEARING": ("palier", "bearing"),
    "SURGE_TANK": ("chambre de mise en charge", "surge"),
    "PENSTOCK": ("conduite forcee", "penstock"),
}


def generate_diagnostic(ref_data: dict) -> list[dict]:
    """Generate Type C: search_entity → execute_cypher diagnostic pairs."""
    examples = []
    entity_names = {e["name"] for e in ref_data["entity_types"]}

    for entity_name, (entity_fr, keyword) in ENTITY_FR_MAP.items():
        if entity_name not in entity_names:
            continue

        for tpl_q, tpl_kw, tpl_cypher in DIAGNOSTIC_TEMPLATES:
            question = tpl_q.format(entity_fr=entity_fr)
            search_kw = tpl_kw.format(keyword=keyword)
            cypher = tpl_cypher.format(entity=entity_name)

            # Execute search
            search_result = search_entity_real(search_kw)

            # Execute cypher
            cypher_result = run_cypher(cypher)

            if cypher_result["status"] == "error":
                continue

            n = cypher_result["count"]
            records = cypher_result["records"]

            # Build answer
            if n == 0:
                answer = f"Aucun capteur de ce type n'a ete trouve pour {entity_name} ({entity_fr})."
            else:
                items = []
                for rec in records[:8]:
                    parts = [f"{v}" for v in rec.values()]
                    items.append(", ".join(parts))
                answer = (
                    f"J'ai d'abord recherche le type d'equipement correspondant a \"{entity_fr}\" "
                    f"et trouve {entity_name}. "
                    f"La requete retourne {n} resultat(s) :\n"
                    + "\n".join(f"- {item}" for item in items)
                )
                if n > 8:
                    answer += f"\n... et {n - 8} autres."

            turns = [
                {"role": "user", "content": question},
                {
                    "role": "assistant",
                    "content": make_tool_call("search_entity", {"keyword": search_kw}),
                },
                {"role": "user", "content": make_tool_response(search_result)},
                {
                    "role": "assistant",
                    "content": make_tool_call("execute_cypher", {"query": cypher}),
                },
                {"role": "user", "content": make_tool_response(cypher_result)},
                {"role": "assistant", "content": answer},
            ]
            examples.append(make_conversation(SYSTEM_PROMPT_V8, turns))

    return examples


# ── Type D: Error recovery (typo → search → correct query) ──

TYPO_MAP = {
    # (typo_question, typo_keyword, correct_entity, correct_entity_fr)
    (
        "Mesures disponibles sur un generatrice ?",
        "generatrice",
        "GENERATOR",
        "generateur",
    ),
    ("Capteurs de l'eoliene", "eoliene", "WIND_TURBINE", "eolienne"),
    (
        "Quels signaux sur le transformeur ?",
        "transformeur",
        "TRANSFORMER",
        "transformateur",
    ),
    ("Infos sur la station meteo", "meteo", "WEATHER_STATION", "station meteo"),
    ("Que mesure-t-on sur un inverter ?", "inverter", "INVERTER", "onduleur"),
    ("Temperatures du gear box", "gear box", "GEARBOX", "multiplicateur"),
    ("Alertes du systeme de yaw", "yaw", "YAW_SYSTEM", "systeme d'orientation"),
    ("Capteurs du systeme de pitching", "pitching", "PITCH_SYSTEM", "pitch"),
    ("Mesures du circuit de cooling", "cooling", "COOLING_SYSTEM", "refroidissement"),
    ("Signaux du frein", "frein", "BRAKE_SYSTEM", "systeme de freinage"),
    ("Que peut-on monitorer sur un palier roulement ?", "bearing", "BEARING", "palier"),
    ("Capteurs sur les pales de l'eolienne", "pale", "BLADE", "pale"),
    ("Donnees du moyeu rotor", "rotor", "ROTOR", "rotor"),
    ("Capteurs nacelle disponibles", "nacelle", "NACELLE", "nacelle"),
    (
        "Quelle instrumentation pour la conduite force ?",
        "conduite",
        "PENSTOCK",
        "conduite forcee",
    ),
    (
        "Mesures de la chambre de mise en charge ?",
        "surge",
        "SURGE_TANK",
        "chambre de mise en charge",
    ),
    ("Signaux du poste livraison", "livraison", "GRID_STATION", "poste de livraison"),
    (
        "Capteurs du systeme de lubrification",
        "lubri",
        "LUBRICATION_SYSTEM",
        "lubrification",
    ),
    ("Infos systeme hydraulic", "hydraulic", "HYDRAULIC_SYSTEM", "systeme hydraulique"),
    ("Mesures de la tour eolienne", "tour", "TOWER", "tour"),
}


def generate_error_recovery(ref_data: dict) -> list[dict]:
    """Generate Type D: user makes typo/uses French → search → correct query."""
    examples = []
    entity_names = {e["name"] for e in ref_data["entity_types"]}

    for question, keyword, entity, entity_fr in TYPO_MAP:
        if entity not in entity_names:
            continue

        # Search
        search_result = search_entity_real(keyword)

        # Cypher with correct entity
        cypher = (
            f'MATCH (e:EntityType {{name: "{entity}"}})-[:HAS_CLASS]->(d:DarwinClass)\n'
            f"RETURN d.name AS capteur, d.signal_type AS type\n"
            f"ORDER BY d.signal_type, d.name;"
        )
        cypher_result = run_cypher(cypher)
        if cypher_result["status"] == "error":
            continue

        n = cypher_result["count"]
        records = cypher_result["records"]

        items = []
        for rec in records[:8]:
            items.append(f"{rec.get('capteur', '?')} ({rec.get('type', '?')})")

        answer = (
            f"J'ai recherche \"{keyword}\" et identifie le type d'equipement {entity}. "
            f"Voici les {n} capteurs disponibles :\n"
            + "\n".join(f"- {item}" for item in items)
        )
        if n > 8:
            answer += f"\n... et {n - 8} autres capteurs."

        turns = [
            {"role": "user", "content": question},
            {
                "role": "assistant",
                "content": make_tool_call("search_entity", {"keyword": keyword}),
            },
            {"role": "user", "content": make_tool_response(search_result)},
            {
                "role": "assistant",
                "content": make_tool_call("execute_cypher", {"query": cypher}),
            },
            {"role": "user", "content": make_tool_response(cypher_result)},
            {"role": "assistant", "content": answer},
        ]
        examples.append(make_conversation(SYSTEM_PROMPT_V8, turns))

    return examples


# ── Type E: Farm exploration (get_farm_info → follow-up cypher) ──

FARM_EXPLORE_TEMPLATES = [
    (
        "Donne-moi les infos sur le parc {farm}",
        "Quels capteurs de temperature specifiquement ?",
        'MATCH (f:Farm {{name: "{farm}"}})-[:HAS_TAG]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType {{name: "temperature"}})\nRETURN d.name AS capteur;',
    ),
    (
        "Que mesure-t-on sur {farm} ?",
        "Et les alarmes ?",
        'MATCH (f:Farm {{name: "{farm}"}})-[:HAS_TAG]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType {{name: "alarm"}})\nRETURN d.name AS alarme;',
    ),
    (
        "Informations sur la ferme {farm}",
        "Quels types d'equipement y sont lies ?",
        'MATCH (f:Farm {{name: "{farm}"}})-[:HAS_TAG]->(d:DarwinClass)<-[:HAS_CLASS]-(e:EntityType)\nRETURN DISTINCT e.name AS equipement, count(d) AS n_mesures\nORDER BY n_mesures DESC;',
    ),
]


def generate_farm_exploration(ref_data: dict) -> list[dict]:
    """Generate Type E: get_farm_info then follow-up execute_cypher."""
    examples = []
    all_farms = ref_data["all_farms"]
    sampled_farms = random.sample(all_farms, min(30, len(all_farms)))

    for farm_rec in sampled_farms:
        farm = farm_rec["name"]
        tpl = random.choice(FARM_EXPLORE_TEMPLATES)
        q1 = tpl[0].format(farm=farm)
        # No second user question in single-turn; we simulate model proactively
        # doing a follow-up query after seeing farm info
        cypher = tpl[2].format(farm=farm)

        info = get_farm_info_real(farm)
        if "error" in info:
            continue

        cypher_result = run_cypher(cypher)
        if cypher_result["status"] == "error":
            continue

        farm_data = info.get("farms", [{}])[0] if info.get("farms") else {}
        tech = farm_data.get("technology", "?")
        n_classes = farm_data.get("n_classes", "?")
        signals = farm_data.get("signals_by_type", {})

        # First answer summarizes farm info, then does follow-up
        mid_answer = (
            f"Le parc {farm} est de technologie {tech} avec {n_classes} classes de mesures "
            f"couvrant {len(signals)} types de signaux ({', '.join(sorted(signals.keys())[:5])}...). "
            f"Je vais chercher plus de details."
        )

        n = cypher_result["count"]
        records = cypher_result["records"]
        items = []
        for rec in records[:10]:
            parts = [f"{v}" for v in rec.values()]
            items.append(", ".join(parts))

        final_answer = (
            f"Pour le parc {farm} ({tech}, {n_classes} classes) :\n"
            + "\n".join(f"- {item}" for item in items)
        )
        if n > 10:
            final_answer += f"\n... et {n - 10} autres."
        if n == 0:
            final_answer = f"Aucun resultat pour cette requete sur {farm}."

        turns = [
            {"role": "user", "content": q1},
            {
                "role": "assistant",
                "content": make_tool_call("get_farm_info", {"farm_name": farm}),
            },
            {"role": "user", "content": make_tool_response(info)},
            {
                "role": "assistant",
                "content": mid_answer
                + "\n"
                + make_tool_call("execute_cypher", {"query": cypher}),
            },
            {"role": "user", "content": make_tool_response(cypher_result)},
            {"role": "assistant", "content": final_answer},
        ]
        examples.append(make_conversation(SYSTEM_PROMPT_V8, turns))

    return examples


# ── Type F: Retry after Cypher error ─────────────────────────

RETRY_SCENARIOS = [
    # (question, bad_cypher, good_cypher) — bad must produce a real Neo4j error
    # Using syntax errors: missing closing brackets, wrong keywords, typos in functions
    (
        "Combien de fermes eoliennes existent ?",
        "MATCH (f:Farm WHERE f.technology = 'WIND') RETURN count(f) AS nb;",  # Missing closing paren before WHERE
        "MATCH (f:Farm {technology: 'WIND'}) RETURN count(f) AS nb;",
    ),
    (
        "Quels sont les 5 plus gros parcs solaires ?",
        "MATCH (f:Farm {technology: 'SOLAR'}) RETURN f.name SORT BY f.n_tags DESC LIMIT 5;",  # SORT BY instead of ORDER BY
        "MATCH (f:Farm {technology: 'SOLAR'}) RETURN f.name AS ferme, f.n_tags AS n_tags ORDER BY f.n_tags DESC LIMIT 5;",
    ),
    (
        "Quels capteurs de temperature existent ?",
        "MATCH (d:DarwinClass)-[:IS_TYPE]->(s:SignalType) WHERE s.name == 'temperature' RETURN d.name;",  # == instead of =
        "MATCH (d:DarwinClass)-[:IS_TYPE]->(s:SignalType {name: 'temperature'}) RETURN d.name AS capteur ORDER BY d.name;",
    ),
    (
        "Liste les types d'equipement avec plus de 100 classes",
        "SELECT e.name, count(d) FROM EntityType e JOIN DarwinClass d ON e-[:HAS_CLASS]->d GROUP BY e.name HAVING count(d) > 100;",  # SQL syntax
        "MATCH (e:EntityType)-[:HAS_CLASS]->(d:DarwinClass) WITH e.name AS equipement, count(d) AS n WHERE n > 100 RETURN equipement, n ORDER BY n DESC;",
    ),
    (
        "Fermes avec des capteurs de vibration",
        "MATCH (f:Farm)-[:HAS_TAG]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType {name: 'vibration'}) RETURN UNIQUE f.name;",  # UNIQUE instead of DISTINCT
        "MATCH (f:Farm)-[:HAS_TAG]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType {name: 'vibration'}) RETURN DISTINCT f.name AS ferme;",
    ),
    (
        "Combien d'alarmes par ferme eolienne ?",
        "MATCH (f:Farm {technology: 'WIND'})-[:HAS_TAG]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType {name: 'alarm'}) RETURN f.name, COUNT(*) GROUP BY f.name;",  # GROUP BY is not Cypher
        "MATCH (f:Farm {technology: 'WIND'})-[:HAS_TAG]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType {name: 'alarm'}) RETURN f.name AS ferme, count(d) AS n_alarmes ORDER BY n_alarmes DESC;",
    ),
    (
        "Quels equipements mesurent la puissance active ?",
        "MATCH (e:EntityType)-[:HAS_CLASS]->(d:DarwinClass) WHERE d.signal_type LIKE '%power%' RETURN e.name;",  # LIKE is not Cypher
        "MATCH (e:EntityType)-[:HAS_CLASS]->(d:DarwinClass) WHERE d.signal_type = 'power_active' RETURN DISTINCT e.name AS equipement ORDER BY e.name;",
    ),
    (
        "Trouver les classes equivalentes a ActivePower",
        "MATCH (d1:DarwinClass {name: 'ActivePower'})-[EQUIVALENT]->(d2:DarwinClass) RETURN d2.name;",  # Missing colon before EQUIVALENT
        "MATCH (d1:DarwinClass {name: 'ActivePower'})-[:EQUIVALENT]->(d2:DarwinClass) RETURN d2.name AS classe_equivalente, d2.signal_type AS type;",
    ),
]


def generate_retry(ref_data: dict) -> list[dict]:
    """Generate Type F: model writes wrong Cypher, gets error, retries correctly."""
    examples = []

    for q, bad_cypher, good_cypher in RETRY_SCENARIOS:
        # Execute bad cypher → should give error
        bad_result = run_cypher(bad_cypher)
        if bad_result["status"] != "error":
            continue

        # Execute good cypher → should succeed
        good_result = run_cypher(good_cypher)
        if good_result["status"] != "ok":
            continue

        n = good_result["count"]
        records = good_result["records"]

        answer_parts = [
            "La premiere requete contenait une erreur. "
            "Apres correction, voici le resultat :"
        ]
        if n == 0:
            answer_parts.append("Aucun resultat trouve.")
        else:
            for rec in records[:5]:
                parts = [f"{k}: {v}" for k, v in rec.items()]
                answer_parts.append("- " + ", ".join(parts))
            if n > 5:
                answer_parts.append(f"... et {n - 5} autres resultats.")

        turns = [
            {"role": "user", "content": q},
            {
                "role": "assistant",
                "content": make_tool_call("execute_cypher", {"query": bad_cypher}),
            },
            {"role": "user", "content": make_tool_response(bad_result)},
            {
                "role": "assistant",
                "content": make_tool_call("execute_cypher", {"query": good_cypher}),
            },
            {"role": "user", "content": make_tool_response(good_result)},
            {"role": "assistant", "content": "\n".join(answer_parts)},
        ]
        examples.append(make_conversation(SYSTEM_PROMPT_V8, turns))

    return examples


# ── Type G: Simple get_farm_info (single tool) ──────────────

FARM_INFO_TEMPLATES = [
    "Infos sur le parc {farm}",
    "Donne-moi les details de {farm}",
    "Quelles mesures sont disponibles sur {farm} ?",
    "Quel type de technologie utilise {farm} ?",
    "Resume-moi l'instrumentation de {farm}",
    "Combien de capteurs a {farm} ?",
]


def generate_single_farm_info(ref_data: dict) -> list[dict]:
    """Generate single get_farm_info calls (no multi-step)."""
    examples = []
    all_farms = ref_data["all_farms"]
    sampled = random.sample(all_farms, min(40, len(all_farms)))

    for farm_rec in sampled:
        farm = farm_rec["name"]
        question = random.choice(FARM_INFO_TEMPLATES).format(farm=farm)

        info = get_farm_info_real(farm)
        if "error" in info:
            continue

        farm_data = info.get("farms", [{}])[0] if info.get("farms") else {}
        tech = farm_data.get("technology", "?")
        n_tags = farm_data.get("n_tags", "?")
        n_classes = farm_data.get("n_classes", "?")
        signals = farm_data.get("signals_by_type", {})

        answer_parts = [
            f"Voici les informations du parc {farm} :",
            f"- Technologie : {tech}",
            f"- Nombre de tags : {n_tags}",
            f"- Classes de mesures : {n_classes}",
            f"- Types de signaux ({len(signals)}) :",
        ]
        for sig_type, sig_info in sorted(signals.items()):
            cnt = sig_info.get("count", "?")
            measures = sig_info.get("measures", [])[:5]
            answer_parts.append(f"  - {sig_type} ({cnt}) : {', '.join(measures)}")

        turns = [
            {"role": "user", "content": question},
            {
                "role": "assistant",
                "content": make_tool_call("get_farm_info", {"farm_name": farm}),
            },
            {"role": "user", "content": make_tool_response(info)},
            {"role": "assistant", "content": "\n".join(answer_parts)},
        ]
        examples.append(make_conversation(SYSTEM_PROMPT_V8, turns))

    return examples


# ── Type H: Simple search_entity (single tool) ──────────────

SEARCH_TEMPLATES = [
    ("Existe-t-il un type d'equipement pour {keyword} ?", "{keyword}"),
    ("Cherche {keyword} dans les types d'equipement", "{keyword}"),
    ("Y a-t-il des fermes avec {keyword} dans le nom ?", "{keyword}"),
    ("Trouve-moi les entites liees a {keyword}", "{keyword}"),
]

SEARCH_KEYWORDS = [
    "turbine",
    "solar",
    "wind",
    "battery",
    "hydro",
    "generator",
    "inverter",
    "transformer",
    "weather",
    "cooling",
    "brake",
    "temperature",
    "voltage",
    "bearing",
    "gearbox",
    "pitch",
    "yaw",
    "rotor",
    "nacelle",
    "blade",
    "tower",
    "protection",
    "substation",
    "penstock",
    "surge",
    "valve",
    "pump",
]


def generate_single_search(ref_data: dict) -> list[dict]:
    """Generate simple search_entity calls."""
    examples = []

    for keyword in SEARCH_KEYWORDS:
        tpl = random.choice(SEARCH_TEMPLATES)
        question = tpl[0].format(keyword=keyword)

        result = search_entity_real(keyword)
        items = result.get("results", [])

        if not items:
            answer = f'Aucun resultat trouve pour "{keyword}" dans les types d\'equipement ou fermes.'
        else:
            answer_parts = [f'Recherche pour "{keyword}" — {len(items)} resultat(s) :']
            for item in items[:10]:
                label = item.get("label", "?")
                name = item.get("name", "?")
                extra = ""
                if item.get("n_classes") is not None:
                    extra = f", {item['n_classes']} classes"
                if item.get("technology") is not None:
                    extra = f", {item['technology']}"
                answer_parts.append(f"- {label}: {name}{extra}")
            if len(items) > 10:
                answer_parts.append(f"... et {len(items) - 10} autres.")
            answer = "\n".join(answer_parts)

        turns = [
            {"role": "user", "content": question},
            {
                "role": "assistant",
                "content": make_tool_call("search_entity", {"keyword": keyword}),
            },
            {"role": "user", "content": make_tool_response(result)},
            {"role": "assistant", "content": answer},
        ]
        examples.append(make_conversation(SYSTEM_PROMPT_V8, turns))

    return examples


# ── Update existing v7 examples ──────────────────────────────


def update_v7_system_prompt(v7_path: str) -> list[dict]:
    """Load v7 examples and replace system prompt with v8 (3 tools)."""
    examples = []
    with open(v7_path) as f:
        for line in f:
            d = json.loads(line)
            d["messages"][0]["content"] = SYSTEM_PROMPT_V8
            examples.append(d)
    return examples


# ── Main ─────────────────────────────────────────────────────


def main():
    print("[V8] Loading reference data from Neo4j...")
    ref_data = load_reference_data()
    print(f"    Farms: {len(ref_data['all_farms'])}")
    print(f"    EntityTypes: {len(ref_data['entity_types'])}")
    print(f"    SignalTypes: {len(ref_data['signal_types'])}")

    # 1. Update existing v7 train examples with new system prompt
    print("\n[V8] Updating v7 train examples with 3-tool system prompt...")
    v7_train = update_v7_system_prompt(V7_TRAIN)
    print(f"    Updated: {len(v7_train)} examples")

    # 2. Generate new multi-tool examples
    print("\n[V8] Generating Type B: Comparisons (2× get_farm_info)...")
    type_b = generate_comparison(ref_data)
    print(f"    Generated: {len(type_b)}")

    print("[V8] Generating Type C: Diagnostic (search_entity → execute_cypher)...")
    type_c = generate_diagnostic(ref_data)
    print(f"    Generated: {len(type_c)}")

    print("[V8] Generating Type D: Error recovery (typo → search → query)...")
    type_d = generate_error_recovery(ref_data)
    print(f"    Generated: {len(type_d)}")

    print("[V8] Generating Type E: Farm exploration (get_farm_info → cypher)...")
    type_e = generate_farm_exploration(ref_data)
    print(f"    Generated: {len(type_e)}")

    print("[V8] Generating Type F: Retry after Cypher error...")
    type_f = generate_retry(ref_data)
    print(f"    Generated: {len(type_f)}")

    print("[V8] Generating Type G: Single get_farm_info...")
    type_g = generate_single_farm_info(ref_data)
    print(f"    Generated: {len(type_g)}")

    print("[V8] Generating Type H: Single search_entity...")
    type_h = generate_single_search(ref_data)
    print(f"    Generated: {len(type_h)}")

    # 3. Merge all
    new_examples = type_b + type_c + type_d + type_e + type_f + type_g + type_h
    print(f"\n[V8] Total new multi-tool examples: {len(new_examples)}")

    all_train = v7_train + new_examples
    random.shuffle(all_train)
    print(f"[V8] Total train examples (v7 updated + new): {len(all_train)}")

    # 4. Update test set with new system prompt
    print("\n[V8] Updating v7 test examples with 3-tool system prompt...")
    v7_test = update_v7_system_prompt(V7_TEST)
    print(f"    Updated: {len(v7_test)} test examples")

    # Also add a few multi-tool test examples (10% of each type)
    test_new = []
    for type_list in [type_b, type_c, type_d, type_e, type_f, type_g, type_h]:
        n_test = max(1, len(type_list) // 10)
        # Take last n_test from each type (they were generated in order)
        test_new.extend(type_list[-n_test:])
        # Remove them from train
        for ex in type_list[-n_test:]:
            if ex in all_train:
                all_train.remove(ex)

    all_test = v7_test + test_new
    print(
        f"[V8] Total test examples: {len(all_test)} ({len(v7_test)} v7 + {len(test_new)} new)"
    )

    # 5. Token stats
    print("\n[V8] Computing token stats...")
    try:
        from transformers import AutoTokenizer

        tok = AutoTokenizer.from_pretrained(
            "Qwen/Qwen3-4B-Instruct-2507", trust_remote_code=True
        )
        lengths = []
        for ex in all_train:
            text = tok.apply_chat_template(ex["messages"], tokenize=False)
            n_tokens = len(tok.encode(text))
            lengths.append(n_tokens)
        lengths.sort()
        n = len(lengths)
        print(f"    Train token stats (n={n}):")
        print(
            f"      min={lengths[0]}, median={lengths[n // 2]}, "
            f"P90={lengths[int(0.9 * n)]}, P95={lengths[int(0.95 * n)]}, "
            f"P99={lengths[int(0.99 * n)]}, max={lengths[-1]}"
        )
        print(
            f"      >1024: {sum(1 for l in lengths if l > 1024)} ({100 * sum(1 for l in lengths if l > 1024) / n:.1f}%)"
        )
        print(
            f"      >1280: {sum(1 for l in lengths if l > 1280)} ({100 * sum(1 for l in lengths if l > 1280) / n:.1f}%)"
        )
        print(
            f"      >1536: {sum(1 for l in lengths if l > 1536)} ({100 * sum(1 for l in lengths if l > 1536) / n:.1f}%)"
        )
        print(
            f"      >2048: {sum(1 for l in lengths if l > 2048)} ({100 * sum(1 for l in lengths if l > 2048) / n:.1f}%)"
        )
    except Exception as e:
        print(f"    (Skipping token stats: {e})")

    # 6. Save
    print(f"\n[V8] Writing {V8_TRAIN_OUT}...")
    with open(V8_TRAIN_OUT, "w") as f:
        for ex in all_train:
            f.write(json.dumps(ex, ensure_ascii=False) + "\n")

    print(f"[V8] Writing {V8_TEST_OUT}...")
    with open(V8_TEST_OUT, "w") as f:
        for ex in all_test:
            f.write(json.dumps(ex, ensure_ascii=False) + "\n")

    train_size = os.path.getsize(V8_TRAIN_OUT) / 1024 / 1024
    test_size = os.path.getsize(V8_TEST_OUT) / 1024 / 1024
    print(f"\n[V8] Done!")
    print(f"    Train: {len(all_train)} examples ({train_size:.1f} MB)")
    print(f"    Test:  {len(all_test)} examples ({test_size:.1f} MB)")
    print(f"    New multi-tool in train: {len(new_examples) - len(test_new)}")
    print(f"    New multi-tool in test: {len(test_new)}")

    # Cleanup
    global driver
    if driver:
        driver.close()


if __name__ == "__main__":
    main()
