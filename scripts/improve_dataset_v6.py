#!/usr/bin/env python3
"""
improve_dataset_v6.py — Upgrade v5 dataset for Qwen3-4B-Instruct-2507 fine-tuning.

Changes from v5:
1. Replace 99.6% generic "Executez la requete Cypher" answers with contextual descriptions
2. Add ~40 Type C error recovery pairs (FR->EN entity mapping, typos, vague questions)

Output: sft_train_v6_json.jsonl (same test set as v5)
"""

import json
import re
import random
import copy
from pathlib import Path

random.seed(42)

# ─── Paths ───
DATA_DIR = Path("/srv/engie_ext/100_llm2graph/00_data")
INPUT_FILE = DATA_DIR / "sft_train_v5_json.jsonl"
OUTPUT_FILE = DATA_DIR / "sft_train_v6_json.jsonl"

# ─── System prompt (same as v5, reused for Type C pairs) ───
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

# ─── Signal type French labels ───
SIGNAL_FR = {
    "temperature": "temperature",
    "voltage": "tension",
    "current": "courant",
    "power_active": "puissance active",
    "power_reactive": "puissance reactive",
    "energy": "energie",
    "status": "statut",
    "alarm": "alarme",
    "angle": "angle",
    "wind_speed": "vitesse de vent",
    "wind_direction": "direction du vent",
    "frequency": "frequence",
    "irradiance": "irradiance",
    "other": "autre",
}

# ─── Entity French labels for readable answers ───
ENTITY_FR = {
    "WIND_TURBINE": "eolienne",
    "INVERTER": "onduleur",
    "GENERATOR": "generateur",
    "TRANSFORMER": "transformateur",
    "WEATHER_STATION": "station meteo",
    "GRID_STATION": "poste de livraison",
    "BATTERY_BANK": "banc de batteries",
    "SUBSTATION": "sous-station",
    "TRACKER": "tracker solaire",
    "SOLARFARM": "ferme solaire",
    "WINDFARM": "parc eolien",
    "POWERBLOCK": "bloc de puissance",
    "TURBINE": "turbine",
    "UNIT_GENERATOR": "groupe generateur",
    "PROTECTION": "systeme de protection",
    "ITS": "systeme ITS",
    "PYRANOMETER": "pyranometre",
    "FEEDER": "depart electrique",
    "STRING": "string photovoltaique",
    "RACK": "rack de batteries",
    "HYDRAULIC_GROUP": "groupe hydraulique",
    "DAM": "barrage",
    "PLANT": "centrale",
    "MOTOR": "moteur",
}


# ─── Helper: extract info from Cypher query ───
def extract_entity_from_cypher(cypher: str) -> str | None:
    """Extract EntityType name from Cypher query."""
    m = re.search(r':EntityType\s*\{name:\s*"([^"]+)"', cypher)
    return m.group(1) if m else None


def extract_farm_from_cypher(cypher: str) -> str | None:
    """Extract Farm name from Cypher query."""
    m = re.search(r':Farm\s*\{name:\s*"([^"]+)"', cypher)
    return m.group(1) if m else None


def extract_signal_from_cypher(cypher: str) -> str | None:
    """Extract SignalType name from Cypher query."""
    m = re.search(r':SignalType\s*\{name:\s*"([^"]+)"', cypher)
    return m.group(1) if m else None


def extract_class_from_cypher(cypher: str) -> str | None:
    """Extract DarwinClass name from Cypher query."""
    m = re.search(r':DarwinClass\s*\{name:\s*"([^"]+)"', cypher)
    return m.group(1) if m else None


def classify_query(cypher: str) -> str:
    """Classify Cypher query into a pattern category."""
    c_upper = cypher.upper()
    if "EQUIVALENT" in c_upper:
        return "equivalent"
    if "COUNT(" in c_upper:
        return "count"
    if ":Farm" in cypher and ":EntityType" in cypher:
        return "farm_entity"
    if ":Farm" in cypher and ":DarwinClass" in cypher and ":SignalType" in cypher:
        return "farm_class_signal"
    if ":Farm" in cypher and ":DarwinClass" in cypher:
        return "farm_class"
    if ":Farm" in cypher:
        return "farm_other"
    if ":EntityType" in cypher and ":DarwinClass" in cypher and ":SignalType" in cypher:
        return "entity_class_signal"
    if ":EntityType" in cypher and ":DarwinClass" in cypher:
        return "entity_class"
    if ":EntityType" in cypher:
        return "entity_other"
    if ":DarwinClass" in cypher and ":SignalType" in cypher:
        return "class_signal"
    if ":DarwinClass" in cypher:
        return "class_other"
    if ":SignalType" in cypher:
        return "signal_other"
    return "other"


def entity_label(entity: str) -> str:
    """Get French readable label for an entity."""
    return ENTITY_FR.get(entity, entity)


def signal_label(signal: str) -> str:
    """Get French readable label for a signal type."""
    return SIGNAL_FR.get(signal, signal)


def farm_tech(farm: str) -> str:
    """Guess technology from farm prefix."""
    if farm.startswith("WIF_"):
        return "eolien"
    if farm.startswith("SOF_"):
        return "solaire"
    if farm.startswith("GPH_"):
        return "hydraulique"
    if farm.startswith("BAF_"):
        return "batterie"
    return "energie"


# ─── Answer generators (multiple templates per pattern for diversity) ───
def gen_answer_entity_class(entity: str, user_q: str) -> str:
    """EntityType -> DarwinClass lookup."""
    label = entity_label(entity)
    templates = [
        f"Voici la liste des capteurs et mesures disponibles pour un(e) {label} ({entity}). "
        f"Le tableau affiche le nom de chaque capteur et son type de signal.",
        f"Je liste toutes les mesures associees au type d'equipement {entity} ({label}). "
        f"Ces capteurs permettent de superviser l'etat et les performances de cet equipement.",
        f"Les capteurs ci-dessous sont associes a {entity} dans la taxonomie Darwin. "
        f"Chaque mesure est classee par type de signal (temperature, courant, alarme, etc.).",
        f"Voici l'ensemble des mesures SCADA disponibles pour {entity}. "
        f"Cette liste aide a identifier les capteurs a verifier lors de la maintenance.",
    ]
    return random.choice(templates)


def gen_answer_entity_class_signal(entity: str, signal: str, user_q: str) -> str:
    """EntityType -> DarwinClass filtered by SignalType."""
    label = entity_label(entity)
    sig_label = signal_label(signal)
    templates = [
        f"Voici les capteurs de type {sig_label} disponibles pour {entity} ({label}). "
        f"Ces mesures permettent de surveiller les grandeurs de {sig_label} sur cet equipement.",
        f"Je filtre les mesures de type {sig_label} associees a {entity}. "
        f"Le tableau liste les capteurs correspondants.",
        f"Les mesures de {sig_label} ci-dessous sont liees a l'equipement {entity} ({label}). "
        f"Elles sont utiles pour diagnostiquer les problemes lies a la {sig_label}.",
    ]
    return random.choice(templates)


def gen_answer_farm_class(farm: str, user_q: str) -> str:
    """Farm -> DarwinClass lookup."""
    tech = farm_tech(farm)
    templates = [
        f"Voici les mesures enregistrees sur le parc {farm} (site {tech}). "
        f"Le tableau montre les capteurs actifs et le nombre de tags associes.",
        f"Je consulte les capteurs disponibles sur le parc {farm}. "
        f"Ces donnees indiquent quelles mesures sont instrumentees sur ce site.",
        f"Les mesures ci-dessous sont celles que le parc {farm} remonte dans Darwin. "
        f"Le nombre de tags indique combien de points de mesure existent pour chaque capteur.",
    ]
    return random.choice(templates)


def gen_answer_farm_class_signal(farm: str, signal: str, user_q: str) -> str:
    """Farm -> DarwinClass filtered by SignalType."""
    sig_label = signal_label(signal)
    templates = [
        f"Voici les capteurs de {sig_label} presents sur le parc {farm}. "
        f"Ces mesures sont utiles pour le diagnostic {sig_label} du site.",
        f"Je filtre les mesures de type {sig_label} sur le parc {farm}. "
        f"Le nombre de tags indique la couverture de chaque capteur.",
    ]
    return random.choice(templates)


def gen_answer_count(user_q: str, cypher: str) -> str:
    """Count/aggregation queries."""
    q_lower = user_q.lower()
    entity = extract_entity_from_cypher(cypher)
    farm = extract_farm_from_cypher(cypher)

    if "combien" in q_lower and entity:
        label = entity_label(entity)
        return (
            f"Le decompte ci-dessous montre le nombre de mesures pour {entity} ({label}). "
            f"Ce chiffre aide a evaluer la couverture d'instrumentation de cet equipement."
        )
    if "combien" in q_lower and farm:
        return (
            f"Le decompte ci-dessous concerne le parc {farm}. "
            f"Il indique le volume de mesures disponibles sur ce site."
        )
    if "repartition" in q_lower or "distribution" in q_lower:
        return (
            "Le tableau montre la repartition des mesures par categorie. "
            "Cela permet d'identifier les types de signaux les plus instrumentes."
        )
    if "top" in q_lower or "plus" in q_lower or "classement" in q_lower:
        return (
            "Voici le classement demande. "
            "Les resultats sont tries par ordre decroissant."
        )
    if "combien" in q_lower:
        return (
            "Le decompte ci-dessous repond a votre question. "
            "Ce chiffre reflete l'etat actuel de la taxonomie Darwin."
        )

    templates = [
        "Voici le resultat du decompte. Ce chiffre permet de quantifier les elements demandes.",
        "Le resultat ci-dessous montre le nombre d'elements correspondant a votre recherche.",
    ]
    return random.choice(templates)


def gen_answer_equivalent(cypher: str, user_q: str) -> str:
    """EQUIVALENT relation queries."""
    cls = extract_class_from_cypher(cypher)
    q_lower = user_q.lower()

    if cls:
        templates = [
            f"Je verifie les equivalences (synonymes) de {cls} dans la taxonomie Darwin. "
            f"Les mesures equivalentes representent la meme grandeur physique sous des noms differents selon les constructeurs.",
            f"Voici les synonymes de {cls}. "
            f"Ces equivalences sont importantes pour unifier les noms de capteurs entre differents fabricants.",
        ]
        return random.choice(templates)

    if "combien" in q_lower:
        return (
            "Le nombre total de relations d'equivalence dans la taxonomie Darwin "
            "reflete la richesse des correspondances entre noms de capteurs de differents constructeurs."
        )

    return (
        "Les relations d'equivalence (EQUIVALENT) dans Darwin indiquent les mesures "
        "qui representent la meme grandeur physique sous des noms differents."
    )


def gen_answer_farm_other(farm: str | None, user_q: str) -> str:
    """Farm queries without DarwinClass."""
    q_lower = user_q.lower()
    if farm:
        tech = farm_tech(farm)
        return (
            f"Voici les informations sur le parc {farm} (site {tech}). "
            f"Les proprietes incluent la technologie, le nombre de tags et de classes."
        )
    if "technologie" in q_lower or "type" in q_lower:
        return (
            "Le tableau montre la repartition des parcs par technologie "
            "(WIND, SOLAR, HYDRO, BATTERY). Cela donne une vue d'ensemble du portefeuille."
        )
    if "combien" in q_lower or "nombre" in q_lower:
        return (
            "Le decompte des parcs ci-dessous donne une vue d'ensemble "
            "du portefeuille d'actifs dans Darwin."
        )
    return (
        "Voici les informations demandees sur les parcs. "
        "Les resultats incluent les proprietes cles de chaque site."
    )


def gen_answer_class_other(cypher: str, user_q: str) -> str:
    """DarwinClass queries without EntityType or Farm."""
    cls = extract_class_from_cypher(cypher)
    q_lower = user_q.lower()

    if cls:
        return (
            f"Voici les informations sur la mesure {cls} dans la taxonomie Darwin. "
            f"Cette mesure est utilisee par differents types d'equipements."
        )
    if "commenc" in q_lower or "starts" in q_lower:
        return (
            "Voici les mesures correspondant au filtre de nom demande. "
            "Chaque mesure est associee a un type de signal."
        )
    if "contien" in q_lower or "contains" in q_lower:
        return (
            "Les mesures ci-dessous correspondent au critere de recherche. "
            "Le type de signal indique la nature physique de chaque capteur."
        )

    templates = [
        "Voici les mesures trouvees dans la taxonomie Darwin. "
        "Chaque mesure est classee par type de signal.",
        "Les capteurs ci-dessous correspondent a votre recherche dans Darwin. "
        "Le type de signal aide a identifier la nature de chaque mesure.",
    ]
    return random.choice(templates)


def gen_answer_class_signal(signal: str | None, user_q: str) -> str:
    """DarwinClass + SignalType queries."""
    if signal:
        sig_label = signal_label(signal)
        return (
            f"Voici tous les capteurs de type {sig_label} dans la taxonomie Darwin. "
            f"Ces mesures sont communes a plusieurs types d'equipements."
        )
    return (
        "Voici les mesures filtrees par type de signal. "
        "Chaque capteur est associe a une categorie physique specifique."
    )


def gen_answer_entity_other(entity: str | None, user_q: str) -> str:
    """EntityType queries without DarwinClass."""
    if entity:
        label = entity_label(entity)
        return (
            f"Voici les informations sur le type d'equipement {entity} ({label}). "
            f"Cet equipement est reference dans la taxonomie Darwin."
        )
    return (
        "Voici les types d'equipements trouves dans la taxonomie. "
        "Chaque EntityType regroupe un ensemble de capteurs associes."
    )


def gen_answer_generic(user_q: str) -> str:
    """Fallback for unclassified queries."""
    templates = [
        "Voici les resultats de la recherche dans la taxonomie Darwin.",
        "Le tableau ci-dessous presente les donnees demandees.",
        "Les resultats ci-dessous repondent a votre question sur la taxonomie Darwin.",
    ]
    return random.choice(templates)


def generate_contextual_answer(
    pattern: str, cypher: str, user_q: str, entities: list[str]
) -> str:
    """Generate a contextual, descriptive answer based on query pattern."""
    entity = extract_entity_from_cypher(cypher)
    farm = extract_farm_from_cypher(cypher)
    signal = extract_signal_from_cypher(cypher)

    match pattern:
        case "entity_class":
            if entity:
                return gen_answer_entity_class(entity, user_q)
            return gen_answer_generic(user_q)
        case "entity_class_signal":
            if entity and signal:
                return gen_answer_entity_class_signal(entity, signal, user_q)
            return gen_answer_generic(user_q)
        case "count":
            return gen_answer_count(user_q, cypher)
        case "farm_class":
            if farm:
                return gen_answer_farm_class(farm, user_q)
            return gen_answer_farm_other(farm, user_q)
        case "farm_class_signal":
            if farm and signal:
                return gen_answer_farm_class_signal(farm, signal, user_q)
            if farm:
                return gen_answer_farm_class(farm, user_q)
            return gen_answer_generic(user_q)
        case "equivalent":
            return gen_answer_equivalent(cypher, user_q)
        case "farm_other":
            return gen_answer_farm_other(farm, user_q)
        case "farm_entity":
            if farm and entity:
                label = entity_label(entity)
                return (
                    f"Je recherche les mesures liees a {entity} ({label}) "
                    f"sur le parc {farm}. Cela permet de verifier l'instrumentation specifique a ce site."
                )
            return gen_answer_generic(user_q)
        case "class_other":
            return gen_answer_class_other(cypher, user_q)
        case "class_signal":
            return gen_answer_class_signal(signal, user_q)
        case "entity_other":
            return gen_answer_entity_other(entity, user_q)
        case "signal_other":
            return gen_answer_class_signal(signal, user_q)
        case _:
            return gen_answer_generic(user_q)


# ─── Type C: Error recovery pairs ───
# French -> English entity mapping, typos, vague questions

TYPE_C_PAIRS = [
    # --- C1: French entity names → English mapping ---
    {
        "user": "Quels capteurs sur le convertisseur ?",
        "cypher": [
            'MATCH (e:EntityType {name: "INVERTER"})-[:HAS_CLASS]->(d:DarwinClass)\nRETURN d.name AS capteur, d.signal_type AS type\nORDER BY d.signal_type, d.name;'
        ],
        "answer": "Le terme 'convertisseur' correspond a l'EntityType INVERTER dans la taxonomie Darwin. Voici les capteurs associes a cet equipement.",
        "entities": ["INVERTER"],
    },
    {
        "user": "Les mesures du transfo ?",
        "cypher": [
            'MATCH (e:EntityType {name: "TRANSFORMER"})-[:HAS_CLASS]->(d:DarwinClass)\nRETURN d.name AS capteur, d.signal_type AS type\nORDER BY d.signal_type, d.name;'
        ],
        "answer": "Le terme 'transfo' designe le TRANSFORMER dans la taxonomie Darwin. Voici toutes les mesures associees a ce type d'equipement.",
        "entities": ["TRANSFORMER"],
    },
    {
        "user": "Capteurs de la station meteo ?",
        "cypher": [
            'MATCH (e:EntityType {name: "WEATHER_STATION"})-[:HAS_CLASS]->(d:DarwinClass)\nRETURN d.name AS capteur, d.signal_type AS type\nORDER BY d.signal_type, d.name;'
        ],
        "answer": "La 'station meteo' correspond a WEATHER_STATION dans Darwin. Voici les capteurs disponibles, incluant vent, temperature, irradiance et autres grandeurs meteorologiques.",
        "entities": ["WEATHER_STATION"],
    },
    {
        "user": "Montre les capteurs du poste de livraison.",
        "cypher": [
            'MATCH (e:EntityType {name: "GRID_STATION"})-[:HAS_CLASS]->(d:DarwinClass)\nRETURN d.name AS capteur, d.signal_type AS type\nORDER BY d.signal_type, d.name;'
        ],
        "answer": "Le 'poste de livraison' est reference comme GRID_STATION dans Darwin. Voici les mesures associees a cet equipement.",
        "entities": ["GRID_STATION"],
    },
    {
        "user": "Quelles mesures sur un groupe electrogene ?",
        "cypher": [
            'MATCH (e:EntityType {name: "UNIT_GENERATOR"})-[:HAS_CLASS]->(d:DarwinClass)\nRETURN d.name AS capteur, d.signal_type AS type\nORDER BY d.signal_type, d.name;'
        ],
        "answer": "Un 'groupe electrogene' correspond a UNIT_GENERATOR dans la taxonomie Darwin. Voici les mesures disponibles pour ce type d'equipement.",
        "entities": ["UNIT_GENERATOR"],
    },
    {
        "user": "Les alarmes du panneau solaire ?",
        "cypher": [
            'MATCH (e:EntityType {name: "SOLARFARM"})-[:HAS_CLASS]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType {name: "alarm"})\nRETURN d.name AS capteur\nORDER BY d.name;'
        ],
        "answer": "Le terme 'panneau solaire' se rapproche de SOLARFARM dans Darwin. Voici les alarmes associees a cet equipement.",
        "entities": ["SOLARFARM"],
    },
    {
        "user": "Capteurs du mât de mesure ?",
        "cypher": [
            'MATCH (e:EntityType {name: "WEATHER_STATION"})-[:HAS_CLASS]->(d:DarwinClass)\nRETURN d.name AS capteur, d.signal_type AS type\nORDER BY d.signal_type, d.name;'
        ],
        "answer": "Un 'mat de mesure' correspond generalement a WEATHER_STATION dans Darwin. Voici les capteurs meteorologiques disponibles.",
        "entities": ["WEATHER_STATION"],
    },
    {
        "user": "Les mesures de la vanne ?",
        "cypher": [
            'MATCH (e:EntityType {name: "NEEDLE_VALVE"})-[:HAS_CLASS]->(d:DarwinClass)\nRETURN d.name AS capteur, d.signal_type AS type\nORDER BY d.signal_type, d.name;'
        ],
        "answer": "Le terme 'vanne' correspond a NEEDLE_VALVE dans la taxonomie Darwin (vanne a aiguille pour les centrales hydrauliques). Voici les mesures associees.",
        "entities": ["NEEDLE_VALVE"],
    },
    {
        "user": "Les capteurs de la pile de batteries ?",
        "cypher": [
            'MATCH (e:EntityType {name: "BATTERY_BANK"})-[:HAS_CLASS]->(d:DarwinClass)\nRETURN d.name AS capteur, d.signal_type AS type\nORDER BY d.signal_type, d.name;'
        ],
        "answer": "Une 'pile de batteries' correspond a BATTERY_BANK dans Darwin. Voici tous les capteurs disponibles pour superviser l'etat des batteries.",
        "entities": ["BATTERY_BANK"],
    },
    {
        "user": "Montre les mesures de la turbine hydraulique.",
        "cypher": [
            'MATCH (e:EntityType {name: "TURBINE"})-[:HAS_CLASS]->(d:DarwinClass)\nRETURN d.name AS capteur, d.signal_type AS type\nORDER BY d.signal_type, d.name;'
        ],
        "answer": "La 'turbine hydraulique' correspond a l'EntityType TURBINE dans Darwin. Voici les mesures de supervision disponibles.",
        "entities": ["TURBINE"],
    },
    {
        "user": "Quels capteurs sur la grille electrique ?",
        "cypher": [
            'MATCH (e:EntityType {name: "GRID_STATION"})-[:HAS_CLASS]->(d:DarwinClass)\nRETURN d.name AS capteur, d.signal_type AS type\nORDER BY d.signal_type, d.name;'
        ],
        "answer": "La 'grille electrique' correspond au GRID_STATION (poste de livraison) dans la taxonomie Darwin. Voici les capteurs disponibles.",
        "entities": ["GRID_STATION"],
    },
    {
        "user": "Les mesures de l'alternateur ?",
        "cypher": [
            'MATCH (e:EntityType {name: "GENERATOR"})-[:HAS_CLASS]->(d:DarwinClass)\nRETURN d.name AS capteur, d.signal_type AS type\nORDER BY d.signal_type, d.name;'
        ],
        "answer": "Un 'alternateur' correspond a GENERATOR dans Darwin. Voici les mesures de supervision disponibles pour le generateur.",
        "entities": ["GENERATOR"],
    },
    # --- C2: Farm name typos / approximations ---
    {
        "user": "Mesures de la ferme WIF CAPLA ?",
        "cypher": [
            'MATCH (f:Farm {name: "WIF_CAPLA"})-[r:HAS_TAG]->(d:DarwinClass)\nRETURN d.name AS capteur, d.signal_type AS type, r.n_tags AS nb_tags\nORDER BY d.signal_type, d.name;'
        ],
        "answer": "J'ai interprete 'WIF CAPLA' comme le parc WIF_CAPLA (les noms de parcs utilisent des underscores). Voici les mesures disponibles sur ce site eolien.",
        "entities": ["WIF_CAPLA"],
    },
    {
        "user": "Capteurs sur la ferme wif_capla ?",
        "cypher": [
            'MATCH (f:Farm {name: "WIF_CAPLA"})-[r:HAS_TAG]->(d:DarwinClass)\nRETURN d.name AS capteur, d.signal_type AS type, r.n_tags AS nb_tags\nORDER BY d.signal_type, d.name;'
        ],
        "answer": "Le nom du parc est WIF_CAPLA (en majuscules). Voici les mesures enregistrees sur ce site eolien.",
        "entities": ["WIF_CAPLA"],
    },
    {
        "user": "Que mesure-t-on sur le site de Capla ?",
        "cypher": [
            'MATCH (f:Farm {name: "WIF_CAPLA"})-[r:HAS_TAG]->(d:DarwinClass)\nRETURN d.name AS capteur, d.signal_type AS type, r.n_tags AS nb_tags\nORDER BY d.signal_type, d.name;'
        ],
        "answer": "Le site de Capla correspond au parc eolien WIF_CAPLA dans Darwin. Voici les mesures disponibles sur ce site.",
        "entities": ["WIF_CAPLA"],
    },
    {
        "user": "Infos sur le parc solaire de Peint ?",
        "cypher": [
            'MATCH (f:Farm {name: "SOF_PEINT"})-[r:HAS_TAG]->(d:DarwinClass)\nRETURN d.name AS capteur, d.signal_type AS type, r.n_tags AS nb_tags\nORDER BY d.signal_type, d.name;'
        ],
        "answer": "Le parc solaire de Peint correspond a SOF_PEINT dans Darwin (prefixe SOF_ pour solaire). Voici les mesures instrumentees.",
        "entities": ["SOF_PEINT"],
    },
    {
        "user": "Les capteurs sur sof peint ?",
        "cypher": [
            'MATCH (f:Farm {name: "SOF_PEINT"})-[r:HAS_TAG]->(d:DarwinClass)\nRETURN d.name AS capteur, d.signal_type AS type, r.n_tags AS nb_tags\nORDER BY d.signal_type, d.name;'
        ],
        "answer": "Le nom correct du parc est SOF_PEINT (en majuscules avec underscore). Voici les mesures disponibles.",
        "entities": ["SOF_PEINT"],
    },
    # --- C3: Non-existent or ambiguous EntityTypes ---
    {
        "user": "Les capteurs du climatiseur ?",
        "cypher": [
            'MATCH (e:EntityType {name: "VENTILATION_AIR_CONDITIONNING"})-[:HAS_CLASS]->(d:DarwinClass)\nRETURN d.name AS capteur, d.signal_type AS type\nORDER BY d.signal_type, d.name;'
        ],
        "answer": "Le terme 'climatiseur' correspond a VENTILATION_AIR_CONDITIONNING dans Darwin. Cet equipement gere la ventilation et la climatisation des locaux techniques.",
        "entities": ["VENTILATION_AIR_CONDITIONNING"],
    },
    {
        "user": "Quels capteurs pour le systeme anti-incendie ?",
        "cypher": [
            'MATCH (e:EntityType {name: "FIRE_PROTECTION_ROOM"})-[:HAS_CLASS]->(d:DarwinClass)\nRETURN d.name AS capteur, d.signal_type AS type\nORDER BY d.signal_type, d.name;'
        ],
        "answer": "Le systeme anti-incendie correspond a FIRE_PROTECTION_ROOM dans Darwin. Voici les capteurs de protection incendie disponibles.",
        "entities": ["FIRE_PROTECTION_ROOM"],
    },
    {
        "user": "Les mesures du réservoir d'eau ?",
        "cypher": [
            'MATCH (e:EntityType {name: "DAM_RESERVOIR"})-[:HAS_CLASS]->(d:DarwinClass)\nRETURN d.name AS capteur, d.signal_type AS type\nORDER BY d.signal_type, d.name;'
        ],
        "answer": "Le 'reservoir d'eau' correspond a DAM_RESERVOIR dans la taxonomie Darwin. Voici les mesures de supervision du reservoir.",
        "entities": ["DAM_RESERVOIR"],
    },
    {
        "user": "Capteurs de la conduite forcée ?",
        "cypher": [
            'MATCH (e:EntityType {name: "PLANT_PENSTOCK"})-[:HAS_CLASS]->(d:DarwinClass)\nRETURN d.name AS capteur, d.signal_type AS type\nORDER BY d.signal_type, d.name;'
        ],
        "answer": "La 'conduite forcee' correspond a PLANT_PENSTOCK dans Darwin. Voici les capteurs disponibles pour surveiller la conduite.",
        "entities": ["PLANT_PENSTOCK"],
    },
    {
        "user": "Les mesures sur l'arrivée d'eau ?",
        "cypher": [
            'MATCH (e:EntityType {name: "WATER_INTAKE"})-[:HAS_CLASS]->(d:DarwinClass)\nRETURN d.name AS capteur, d.signal_type AS type\nORDER BY d.signal_type, d.name;'
        ],
        "answer": "L'arrivee d'eau correspond a WATER_INTAKE dans la taxonomie Darwin. Voici les mesures de supervision de la prise d'eau.",
        "entities": ["WATER_INTAKE"],
    },
    # --- C4: Vague / ambiguous questions ---
    {
        "user": "C'est quoi ActivePower ?",
        "cypher": [
            'MATCH (d:DarwinClass {name: "ActivePower"})-[:IS_TYPE]->(s:SignalType)\nOPTIONAL MATCH (e:EntityType)-[:HAS_CLASS]->(d)\nRETURN d.name AS mesure, d.signal_type AS type, s.name AS signal_type, collect(e.name) AS equipements;'
        ],
        "answer": "ActivePower est une mesure de puissance active dans la taxonomie Darwin. Le resultat montre son type de signal et les equipements qui utilisent cette mesure.",
        "entities": [],
    },
    {
        "user": "Explique la différence entre ActivePower et ReactivePower.",
        "cypher": [
            'MATCH (d:DarwinClass)\nWHERE d.name IN ["ActivePower", "ReactivePower"]\nRETURN d.name AS mesure, d.signal_type AS type, d.family AS famille;'
        ],
        "answer": "ActivePower mesure la puissance active (en kW, l'energie reellement consommee/produite) tandis que ReactivePower mesure la puissance reactive (en kVAR, l'energie echangee avec le reseau). Les deux sont essentielles pour le suivi de production.",
        "entities": [],
    },
    {
        "user": "Quels sont les types de signaux disponibles ?",
        "cypher": [
            "MATCH (s:SignalType)\nRETURN s.name AS type_signal\nORDER BY s.name;"
        ],
        "answer": "Voici les 14 types de signaux dans Darwin : temperature, voltage, current, power_active, power_reactive, energy, status, alarm, angle, wind_speed, wind_direction, frequency, irradiance et other. Chaque type regroupe des capteurs de meme nature physique.",
        "entities": [],
    },
    {
        "user": "Combien d'équipements différents existent dans Darwin ?",
        "cypher": [
            "MATCH (e:EntityType)\nRETURN count(e) AS nombre_types_equipements;"
        ],
        "answer": "La taxonomie Darwin contient 170 types d'equipements (EntityType). Chacun regroupe un ensemble de capteurs et mesures specifiques a ce type de materiel.",
        "entities": [],
    },
    {
        "user": "Quels types d'éoliennes existent ?",
        "cypher": [
            'MATCH (e:EntityType)\nWHERE e.name CONTAINS "WIND" OR e.name CONTAINS "TURBINE"\nRETURN e.name AS type_equipement\nORDER BY e.name;'
        ],
        "answer": "Dans Darwin, les equipements lies a l'eolien incluent WIND_TURBINE (l'eolienne elle-meme), WINDFARM (le parc eolien), et TURBINE (la turbine generique). Voici la liste complete des types contenant WIND ou TURBINE.",
        "entities": ["WIND_TURBINE"],
    },
    {
        "user": "Je cherche des informations sur la production.",
        "cypher": [
            'MATCH (d:DarwinClass)-[:IS_TYPE]->(s:SignalType)\nWHERE s.name IN ["power_active", "energy"]\nRETURN d.name AS mesure, s.name AS type_signal\nORDER BY s.name, d.name;'
        ],
        "answer": "Pour les informations de production, les mesures pertinentes sont celles de type power_active (puissance instantanee) et energy (production cumulee). Voici les capteurs correspondants dans Darwin.",
        "entities": [],
    },
    {
        "user": "Quels capteurs vérifier en cas de panne ?",
        "cypher": [
            'MATCH (d:DarwinClass)-[:IS_TYPE]->(s:SignalType)\nWHERE s.name IN ["alarm", "status"]\nRETURN d.name AS capteur, s.name AS type_signal\nORDER BY s.name, d.name;'
        ],
        "answer": "En cas de panne, les capteurs les plus pertinents sont ceux de type alarm (alarmes actives) et status (etats de fonctionnement). Voici la liste de ces capteurs dans Darwin. Precisez le type d'equipement pour une liste plus ciblee.",
        "entities": [],
    },
    {
        "user": "C'est quoi un EQUIVALENT dans Darwin ?",
        "cypher": [
            "MATCH (d1:DarwinClass)-[r:EQUIVALENT]->(d2:DarwinClass)\nRETURN d1.name AS mesure_1, d2.name AS mesure_2, r.reason AS raison\nORDER BY d1.name\nLIMIT 20;"
        ],
        "answer": "Une relation EQUIVALENT dans Darwin relie deux mesures (DarwinClass) qui representent la meme grandeur physique sous des noms differents. Cela arrive quand differents constructeurs nomment le meme capteur differemment. La propriete 'reason' explique pourquoi elles sont equivalentes.",
        "entities": [],
    },
    {
        "user": "Montre-moi un apercu de la base Darwin.",
        "cypher": [
            "MATCH (f:Farm)\nRETURN f.technology AS technologie, count(f) AS nb_parcs, sum(f.n_tags) AS total_tags\nORDER BY nb_parcs DESC;"
        ],
        "answer": "Voici un apercu de la base Darwin par technologie. La taxonomie couvre 788 parcs repartis entre eolien (WIND), solaire (SOLAR), hydraulique (HYDRO), batterie (BATTERY) et autres (OTHER).",
        "entities": [],
    },
    # --- C5: Mixed language / informal queries ---
    {
        "user": "Les sensors de temp sur le wind turbine ?",
        "cypher": [
            'MATCH (e:EntityType {name: "WIND_TURBINE"})-[:HAS_CLASS]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType {name: "temperature"})\nRETURN d.name AS capteur\nORDER BY d.name;'
        ],
        "answer": "Je comprends que vous cherchez les capteurs de temperature sur une eolienne (WIND_TURBINE). Voici les sondes de temperature disponibles pour cet equipement.",
        "entities": ["WIND_TURBINE"],
    },
    {
        "user": "Donne le nombre de tags sur les fermes wind.",
        "cypher": [
            'MATCH (f:Farm)\nWHERE f.technology = "WIND"\nRETURN f.name AS ferme, f.n_tags AS nb_tags, f.n_classes AS nb_classes\nORDER BY f.n_tags DESC;'
        ],
        "answer": "Voici le nombre de tags pour chaque parc eolien (technology = WIND). Le nombre de tags indique le volume de points de mesure sur chaque site.",
        "entities": [],
    },
    {
        "user": "Y a quoi comme alarmes sur l'inverter ?",
        "cypher": [
            'MATCH (e:EntityType {name: "INVERTER"})-[:HAS_CLASS]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType {name: "alarm"})\nRETURN d.name AS capteur\nORDER BY d.name;'
        ],
        "answer": "Voici les alarmes disponibles pour l'onduleur (INVERTER). Ces alarmes permettent de detecter les defauts et anomalies sur l'equipement.",
        "entities": ["INVERTER"],
    },
]


def make_pair(
    user_msg: str, cypher: list[str], answer: str, entities: list[str]
) -> dict:
    """Create a training pair in the v5/v6 JSONL format."""
    assistant_content = json.dumps(
        {"cypher": cypher, "answer": answer, "entities": entities},
        ensure_ascii=False,
    )
    return {
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_msg},
            {"role": "assistant", "content": assistant_content},
        ]
    }


def main():
    print("=" * 60)
    print("improve_dataset_v6.py — Upgrade v5 to v6")
    print("=" * 60)

    # ─── Step 1: Rewrite v5 answers ───
    print("\n[1/3] Rewriting v5 answers...")
    improved_pairs = []
    stats = {"total": 0, "rewritten": 0, "kept": 0}

    with open(INPUT_FILE) as f:
        for line in f:
            stats["total"] += 1
            data = json.loads(line)
            user_msg = data["messages"][1]["content"]
            assistant_msg = data["messages"][-1]["content"]
            parsed = json.loads(assistant_msg)

            cypher_list = parsed.get("cypher", [])
            entities = parsed.get("entities", [])
            old_answer = parsed.get("answer", "")

            if not cypher_list:
                improved_pairs.append(data)
                stats["kept"] += 1
                continue

            cypher = cypher_list[0]
            pattern = classify_query(cypher)

            # Generate new contextual answer
            new_answer = generate_contextual_answer(pattern, cypher, user_msg, entities)

            # Replace the answer
            new_parsed = copy.deepcopy(parsed)
            new_parsed["answer"] = new_answer

            new_data = copy.deepcopy(data)
            new_data["messages"][-1]["content"] = json.dumps(
                new_parsed, ensure_ascii=False
            )
            improved_pairs.append(new_data)
            stats["rewritten"] += 1

    print(f"  Total v5 pairs: {stats['total']}")
    print(f"  Rewritten: {stats['rewritten']}")
    print(f"  Kept as-is: {stats['kept']}")

    # ─── Step 2: Add Type C pairs ───
    print(f"\n[2/3] Adding {len(TYPE_C_PAIRS)} Type C (error recovery) pairs...")
    type_c_formatted = []
    for tc in TYPE_C_PAIRS:
        pair = make_pair(tc["user"], tc["cypher"], tc["answer"], tc["entities"])
        type_c_formatted.append(pair)

    all_pairs = improved_pairs + type_c_formatted

    # ─── Step 3: Shuffle and write ───
    print(f"\n[3/3] Writing {len(all_pairs)} pairs to {OUTPUT_FILE}...")
    random.shuffle(all_pairs)

    with open(OUTPUT_FILE, "w") as f:
        for pair in all_pairs:
            f.write(json.dumps(pair, ensure_ascii=False) + "\n")

    print(f"\nDone!")
    print(f"  v5 pairs (rewritten): {len(improved_pairs)}")
    print(f"  Type C pairs (new):   {len(type_c_formatted)}")
    print(f"  Total v6 pairs:       {len(all_pairs)}")

    # ─── Sanity check: verify no generic answers remain ───
    generic_count = 0
    with open(OUTPUT_FILE) as f:
        for line in f:
            data = json.loads(line)
            assistant_msg = data["messages"][-1]["content"]
            parsed = json.loads(assistant_msg)
            if "Executez la requete Cypher" in parsed.get("answer", ""):
                generic_count += 1

    print(
        f"\n  Sanity check: {generic_count} generic answers remaining (was 1314 in v5)"
    )


if __name__ == "__main__":
    main()
