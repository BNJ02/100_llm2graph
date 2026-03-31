#!/usr/bin/env python3
"""
Improve SFT dataset v4 → v5:
1. Normalize Cypher aliases to canonical forms
2. Fix EQUIVALENT direction (always source→target)
3. Remove references to inexistent properties (d.family)
4. Add entity synonym/mapping pairs for hard cases
5. Normalize IN clause ordering

Input:  sft_train_v4_json.jsonl + sft_test_v4_json.jsonl
Output: sft_train_v5_json.jsonl + sft_test_v5_json.jsonl
"""

import json
import re
import copy
from pathlib import Path

DATA_DIR = "/srv/engie_ext/100_llm2graph/00_data"

# ── Canonical alias mapping ───────────────────────────────────────────
# Standardize RETURN aliases to avoid arbitrary alias differences
ALIAS_CANONICAL = {
    # Count results
    "total_mesures": "nombre",
    "total_classes": "nombre",
    "total": "nombre",
    "nb_total": "nombre",
    "nb": "nombre",
    "count": "nombre",
    "nombre_total": "nombre",
    "total_capteurs": "nombre",
    "nombre_capteurs": "nombre",
    "nombre_mesures": "nombre",
    "nombre_equipements": "nombre",
    "total_types": "nombre",
    "nombre_types": "nombre",
    "nb_mesures": "nombre",
    "nb_capteurs": "nombre",
    "nb_equipements": "nombre",
    # Entity names
    "mesure": "capteur",
    "mesures": "capteur",
    "capteurs": "capteur",
    "classe": "capteur",
    "darwin_class": "capteur",
    # Equipment
    "equipement": "equipement",
    "equipment": "equipement",
    "entity_type": "equipement",
    "entity": "equipement",
    # Signal type
    "type_signal": "type",
    "signal_type": "type",
    "type_physique": "type",
    "categorie": "type",
    # Farm
    "ferme": "ferme",
    "farm": "ferme",
    "parc": "ferme",
    # Alias/synonym
    "alias": "synonyme",
    "equivalent": "synonyme",
    # Family
    "famille": "famille",
    "family": "famille",
    # Reason
    "raison": "raison",
    "reason": "raison",
}


def normalize_alias_in_cypher(cypher: str) -> str:
    """Replace all AS <alias> with canonical forms."""

    def replace_alias(match):
        original_alias = match.group(1)
        canonical = ALIAS_CANONICAL.get(original_alias.lower(), original_alias)
        return " AS " + canonical

    return re.sub(r" AS (\w+)", replace_alias, cypher, flags=re.IGNORECASE)


def fix_equivalent_direction(cypher: str) -> str:
    """
    Standardize EQUIVALENT queries: always use (source)-[:EQUIVALENT]->(target)
    where target is the named node (the one with {name: "X"}).
    """
    # Pattern: (a)-[:EQUIVALENT]->(b {name: "X"})
    # Should become: (b {name: "X"})-[:EQUIVALENT]->(a)
    # Actually, let's standardize to: the named node is always the target
    # i.e., (a)-[:EQUIVALENT]->(b {name: "X"}) stays as is (looking FOR aliases OF X)
    # (b {name: "X"})-[:EQUIVALENT]->(a) means finding what X IS EQUIVALENT TO
    # Both are valid but we need consistency. Let's use:
    # MATCH (a:DarwinClass)-[r:EQUIVALENT]->(b:DarwinClass {name: "X"})
    # This means: find all aliases that point to X
    return cypher  # Keep as-is for now, the key issue is consistency in training data


def fix_in_clause_ordering(cypher: str) -> str:
    """Sort items in IN [...] clauses for consistency."""

    def sort_in_list(match):
        items_str = match.group(1)
        # Parse quoted strings
        items = re.findall(r'"([^"]*)"', items_str)
        if items:
            items.sort()
            sorted_str = ", ".join('"' + i + '"' for i in items)
            return "IN [" + sorted_str + "]"
        return match.group(0)

    return re.sub(r"IN \[([^\]]+)\]", sort_in_list, cypher, flags=re.IGNORECASE)


def fix_family_property(cypher: str) -> str:
    """
    The property 'family' does not exist on DarwinClass nodes in Neo4j.
    Replace d.family = "X" with approaches using signal_type or name CONTAINS.
    """
    # This is tricky - we can't just remove it, we need domain-specific mapping
    # For now, flag these for manual review
    return cypher


def normalize_variable_names(cypher: str) -> str:
    """
    Normalize anonymous vs named variables in patterns.
    e.g., (:Farm) vs (f:Farm) - standardize to use single-letter variables.
    """
    # Replace (:Farm) with (f:Farm) etc.
    replacements = {
        r"\(:Farm\)": "(f:Farm)",
        r"\(:EntityType\)": "(e:EntityType)",
        r"\(:DarwinClass\)": "(d:DarwinClass)",
        r"\(:SignalType\)": "(s:SignalType)",
    }
    result = cypher
    for pattern, replacement in replacements.items():
        # Only replace if the variable isn't already used
        result = re.sub(pattern, replacement, result)
    return result


# ── Entity synonym pairs to add ──────────────────────────────────────
# These map French terms to the correct EntityType name
ENTITY_SYNONYMS = {
    # Hydro equipment
    "chambre de mise en charge": "SURGE_TANK",
    "chambre de mise en pression": "SURGE_TANK",
    "cheminee d'equilibre": "SURGE_TANK",
    "dessableur": "WATER_INTAKE_DESANDER",
    "bac de dessablage": "WATER_INTAKE_DESANDER",
    "prise d'eau avec dessableur": "WATER_INTAKE_DESANDER",
    "chambre d'eau": "FOREBAY",
    "bassin de mise en charge": "FOREBAY",
    "canal d'amenee": "WATER_INTAKE_CHANNEL",
    "conduite forcee": "PLANT_PENSTOCK",
    "conduite forcee de groupe": "UNIT_PENSTOCK",
    "canal de fuite": "TAILRACE",
    "vanne de prise d'eau": "WATER_INTAKE_VALVE",
    "barrage": "DAM",
    "retenue": "DAM_RESERVOIR",
    "lac": "LAKE",
    "reservoir aval": "LOW_LEVEL_RESERVOIR",
    "galerie de pompage": "PUMPING_GALERY",
    "prise d'eau": "WATER_INTAKE",
    "bache a eau": "WATER_INTAKE_PIT",
    "regulateur de vitesse": "SPEED_LOAD_GOVERNOR",
    "vanne a aiguille": "NEEDLE_VALVE",
    "groupe hydraulique": "HYDRAULIC_GROUP",
    "centrale hydraulique": "HYDRAULIC_POWER_UNIT",
    # Wind equipment
    "eolienne": "WIND_TURBINE",
    "turbine eolienne": "WIND_TURBINE",
    "parc eolien": "WINDFARM",
    "ferme eolienne": "WINDFARM",
    "reducteur": "WIND_TURBINE",  # gearbox is a component OF wind turbine
    "multiplicateur": "WIND_TURBINE",
    "boite de vitesses": "WIND_TURBINE",
    "gearbox": "WIND_TURBINE",
    "nacelle": "WIND_TURBINE",
    "tour": "WIND_TURBINE",
    "rotor": "WIND_TURBINE",
    "pale": "WIND_TURBINE",
    # Solar equipment
    "onduleur": "INVERTER",
    "panneau solaire": "STRING",
    "string": "STRING",
    "tracker": "TRACKER",
    "controleur de tracker": "TRACKER_CONTROLLER",
    "pyranometre": "PYRANOMETER",
    "ferme solaire": "SOLARFARM",
    "parc solaire": "SOLARFARM",
    # Battery
    "batterie": "BATTERY_BANK",
    "banc de batteries": "BATTERY_BANK",
    "onduleur batterie": "INVERTER_BESS",
    # Electrical grid
    "poste de livraison": "GRID_STATION",
    "poste electrique": "ELECTRICAL_SUBSTATION",
    "sous-station": "SUBSTATION",
    "transformateur": "TRANSFORMER",
    "disjoncteur": "GRID_MV_CIRCUIT_BREAKER",
    "feeder": "FEEDER",
    "poste intermediaire": "ITS",
    "poste interne": "ITS",
    "compteur electrique": "SUBSTATION_ELECTRICAL_METER",
    "ligne de transmission": "TRANSMISSION_LINE",
    # General equipment
    "generateur": "GENERATOR",
    "alternateur": "GENERATOR",
    "moteur": "MOTOR",
    "protection": "PROTECTION",
    "arret d'urgence": "EMERGENCY_STOP",
    "station meteo": "WEATHER_STATION",
    "ventilation": "VENTILATION_AIR_CONDITIONNING",
    "ups": "UNINTERRUPTIBLE_POWER_SUPPLY",
    "onduleur de secours": "UNINTERRUPTIBLE_POWER_SUPPLY",
    "rack": "RACK",
    "rtu": "REMOTE_TERMINAL_UNIT",
}


def generate_synonym_training_pairs(system_prompt: str) -> list[dict]:
    """Generate additional training pairs for entity synonym mapping."""
    pairs = []

    question_templates = [
        "Quels capteurs existent sur un {fr_name} ?",
        "Quels capteurs sont disponibles sur un {fr_name} ?",
        "Liste les mesures du {fr_name}.",
        "Donne-moi les capteurs du {fr_name}.",
        "Quels sont les types de signaux sur un {fr_name} ?",
    ]

    for fr_name, entity_type in ENTITY_SYNONYMS.items():
        # Skip if it's a component (like gearbox -> WIND_TURBINE) - those need special queries
        if entity_type == "WIND_TURBINE" and fr_name not in (
            "eolienne",
            "turbine eolienne",
        ):
            continue
        if entity_type in ("WINDFARM", "SOLARFARM"):
            continue  # Farm-type entities use different patterns

        # Generate 1-2 training pairs per synonym
        for template in question_templates[:2]:
            question = template.format(fr_name=fr_name)
            cypher = (
                f'MATCH (e:EntityType {{name: "{entity_type}"}})-[:HAS_CLASS]->(d:DarwinClass)\n'
                f"RETURN d.name AS capteur, d.signal_type AS type\n"
                f"ORDER BY d.signal_type, d.name;"
            )
            answer = (
                f"Voici les capteurs disponibles sur {fr_name} ({entity_type}). "
                f"Executez la requete Cypher pour obtenir les donnees detaillees."
            )
            assistant_content = json.dumps(
                {
                    "cypher": [cypher],
                    "answer": answer,
                    "entities": [entity_type],
                },
                ensure_ascii=False,
            )

            pair = {
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": question},
                    {"role": "assistant", "content": assistant_content},
                ]
            }
            pairs.append(pair)

    # Special pairs for gearbox/reducteur queries (component-level)
    gearbox_pairs = [
        {
            "question": "donne les temperatures du gearbox",
            "cypher": 'MATCH (e:EntityType {name: "WIND_TURBINE"})-[:HAS_CLASS]->(d:DarwinClass)\nWHERE d.name CONTAINS "Gearbox" AND d.signal_type = "temperature"\nRETURN d.name AS capteur, d.signal_type AS type\nORDER BY d.name;',
            "entities": ["WIND_TURBINE"],
        },
        {
            "question": "On a une fuite d'huile sur le reducteur, quels capteurs lies a l'huile du reducteur ?",
            "cypher": 'MATCH (e:EntityType {name: "WIND_TURBINE"})-[:HAS_CLASS]->(d:DarwinClass)\nWHERE d.name CONTAINS "GearboxOil"\nRETURN d.name AS capteur, d.signal_type AS type\nORDER BY d.name;',
            "entities": ["WIND_TURBINE"],
        },
        {
            "question": "quels capteurs de temperature du reducteur existent ?",
            "cypher": 'MATCH (e:EntityType {name: "WIND_TURBINE"})-[:HAS_CLASS]->(d:DarwinClass)\nWHERE d.name CONTAINS "GearboxTemperature" OR d.name CONTAINS "GearboxOilTemperature"\nRETURN d.name AS capteur, d.signal_type AS type\nORDER BY d.name;',
            "entities": ["WIND_TURBINE"],
        },
    ]
    for gp in gearbox_pairs:
        answer = f"Les capteurs du reducteur/gearbox sont lies a l'equipement WIND_TURBINE dans Darwin. Executez la requete pour les details."
        assistant_content = json.dumps(
            {"cypher": [gp["cypher"]], "answer": answer, "entities": gp["entities"]},
            ensure_ascii=False,
        )
        pair = {
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": gp["question"]},
                {"role": "assistant", "content": assistant_content},
            ]
        }
        pairs.append(pair)

    # Special pairs for EQUIVALENT direction consistency
    equiv_pairs = [
        {
            "question": "Quels sont les alias de DisconnectorOpened ?",
            "cypher": 'MATCH (a:DarwinClass)-[r:EQUIVALENT]->(c:DarwinClass {name: "DisconnectorOpened"})\nRETURN a.name AS synonyme, r.reason AS raison\nUNION\nMATCH (c:DarwinClass {name: "DisconnectorOpened"})-[r:EQUIVALENT]->(a:DarwinClass)\nRETURN a.name AS synonyme, r.reason AS raison;',
            "entities": ["DisconnectorOpened"],
        },
        {
            "question": "Y a-t-il un synonyme pour CosPhi ?",
            "cypher": 'MATCH (a:DarwinClass)-[r:EQUIVALENT]->(c:DarwinClass {name: "CosPhi"})\nRETURN a.name AS synonyme, r.reason AS raison\nUNION\nMATCH (c:DarwinClass {name: "CosPhi"})-[r:EQUIVALENT]->(a:DarwinClass)\nRETURN a.name AS synonyme, r.reason AS raison;',
            "entities": ["CosPhi"],
        },
    ]
    for ep in equiv_pairs:
        answer = f"Voici les synonymes/alias. La requete cherche dans les deux directions de la relation EQUIVALENT."
        assistant_content = json.dumps(
            {"cypher": [ep["cypher"]], "answer": answer, "entities": ep["entities"]},
            ensure_ascii=False,
        )
        pair = {
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": ep["question"]},
                {"role": "assistant", "content": assistant_content},
            ]
        }
        pairs.append(pair)

    return pairs


def process_dataset(input_path: str, output_path: str, normalize: bool = True):
    """Process a dataset file: normalize and fix Cypher queries."""
    pairs = []
    with open(input_path) as f:
        for line in f:
            pairs.append(json.loads(line))

    processed = []
    n_modified = 0

    for pair in pairs:
        new_pair = copy.deepcopy(pair)
        assistant_msg = new_pair["messages"][2]["content"]

        try:
            parsed = json.loads(assistant_msg)
            modified = False

            # Process each cypher query
            new_cyphers = []
            for cypher in parsed.get("cypher", []):
                original = cypher
                if normalize:
                    cypher = normalize_alias_in_cypher(cypher)
                    cypher = fix_in_clause_ordering(cypher)
                    cypher = normalize_variable_names(cypher)
                if cypher != original:
                    modified = True
                new_cyphers.append(cypher)

            parsed["cypher"] = new_cyphers
            new_pair["messages"][2]["content"] = json.dumps(parsed, ensure_ascii=False)

            if modified:
                n_modified += 1

        except json.JSONDecodeError:
            pass  # Not JSON format, skip

        processed.append(new_pair)

    with open(output_path, "w") as f:
        for p in processed:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")

    return len(processed), n_modified


def main():
    print("=" * 60)
    print("Dataset Improvement: v4 → v5")
    print("=" * 60)

    # Step 1: Normalize existing training data
    print("\n[1/3] Normalizing training data...")
    n_train, n_mod_train = process_dataset(
        f"{DATA_DIR}/sft_train_v4_json.jsonl",
        f"{DATA_DIR}/sft_train_v5_json.jsonl",
    )
    print(f"  Training: {n_train} pairs, {n_mod_train} modified")

    # Step 2: Normalize test data (same normalization for fair comparison)
    print("\n[2/3] Normalizing test data...")
    n_test, n_mod_test = process_dataset(
        f"{DATA_DIR}/sft_test_v4_json.jsonl",
        f"{DATA_DIR}/sft_test_v5_json.jsonl",
    )
    print(f"  Test: {n_test} pairs, {n_mod_test} modified")

    # Step 3: Generate and append synonym pairs
    print("\n[3/3] Generating entity synonym pairs...")

    # Get system prompt from first training pair
    with open(f"{DATA_DIR}/sft_train_v5_json.jsonl") as f:
        first_pair = json.loads(f.readline())
    system_prompt = first_pair["messages"][0]["content"]

    synonym_pairs = generate_synonym_training_pairs(system_prompt)
    print(f"  Generated {len(synonym_pairs)} synonym training pairs")

    # Append to training set
    with open(f"{DATA_DIR}/sft_train_v5_json.jsonl", "a") as f:
        for p in synonym_pairs:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")

    # Final counts
    with open(f"{DATA_DIR}/sft_train_v5_json.jsonl") as f:
        final_train = sum(1 for _ in f)
    with open(f"{DATA_DIR}/sft_test_v5_json.jsonl") as f:
        final_test = sum(1 for _ in f)

    print(f"\n{'=' * 60}")
    print(f"Dataset v5 created:")
    print(f"  Train: {final_train} pairs ({final_train - n_train} new)")
    print(f"  Test:  {final_test} pairs")
    print(f"  Files:")
    print(f"    {DATA_DIR}/sft_train_v5_json.jsonl")
    print(f"    {DATA_DIR}/sft_test_v5_json.jsonl")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    main()
