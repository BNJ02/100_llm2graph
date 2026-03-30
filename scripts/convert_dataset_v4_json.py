#!/usr/bin/env python3
"""
Convert existing SFT dataset (text → Cypher) to Julien's JSON format
(text → {cypher, answer, entities}).

Reads sft_train_v3.jsonl / sft_test_v3.jsonl and produces
sft_train_v4_json.jsonl / sft_test_v4_json.jsonl.

The answer field is a short French summary derived from the question.
The entities field is extracted by parsing Cypher for EntityType/Farm names.
"""

import json
import re
import sys
from pathlib import Path

DATASET_DIR = Path("/srv/engie_ext/100_llm2graph/00_data")

# New system prompt for JSON-structured output
SYSTEM_PROMPT_V4 = """Tu es un assistant expert en taxonomie SCADA Darwin pour les energies renouvelables. Tu traduis les questions de techniciens en requetes Cypher sur un graphe Neo4j et tu formules une reponse claire.

Schema du graphe :
(:Farm {name, technology, n_tags, n_classes}) -[:HAS_TAG {n_tags}]-> (:DarwinClass {name, signal_type, family})
(:EntityType {name}) -[:HAS_CLASS {signal_type}]-> (:DarwinClass)
(:DarwinClass) -[:IS_TYPE]-> (:SignalType {name})
(:DarwinClass) -[:EQUIVALENT {reason}]-> (:DarwinClass)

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

Reponds TOUJOURS en JSON avec ce format exact :
{
  "cypher": ["requete Cypher 1", "requete Cypher 2 (si necessaire)"],
  "answer": "Reponse en francais pour le technicien",
  "entities": ["ENTITY1", "FARM_NAME"]
}

Regles :
- cypher : liste des requetes Cypher a executer (une ou plusieurs)
- answer : explication claire et pratique pour un technicien terrain
- entities : les EntityType ou Farm mentionnes dans la requete"""


def extract_entities_from_cypher(cypher: str) -> list[str]:
    """Extract EntityType and Farm names from Cypher query."""
    entities = []

    # Extract EntityType names: {name: "XXX"} after EntityType
    et_pattern = r'EntityType\s*\{[^}]*name:\s*["\']([^"\']+)["\']'
    entities.extend(re.findall(et_pattern, cypher))

    # Extract Farm names: {name: "XXX"} after Farm
    farm_pattern = r'Farm\s*\{[^}]*name:\s*["\']([^"\']+)["\']'
    entities.extend(re.findall(farm_pattern, cypher))

    # Extract quoted farm-like names (WIF_, SOF_, GPH_, BAF_ prefixes)
    farm_prefix_pattern = r'["\']([A-Z]{2,3}F_[A-Z0-9_]+)["\']'
    for match in re.findall(farm_prefix_pattern, cypher):
        if match not in entities:
            entities.append(match)

    # Deduplicate while preserving order
    seen = set()
    unique = []
    for e in entities:
        if e not in seen:
            seen.add(e)
            unique.append(e)

    return unique


def generate_answer(question: str, cypher: str, entities: list[str]) -> str:
    """Generate a short French answer based on the question and context."""
    q_lower = question.lower()

    # Determine what type of query this is
    if any(w in q_lower for w in ["combien", "nombre", "count"]):
        base = "Voici le decompte demande"
    elif any(w in q_lower for w in ["quels", "quelles", "liste", "donne"]):
        base = "Voici les resultats de la recherche"
    elif any(w in q_lower for w in ["compare", "comparaison", "difference"]):
        base = "Voici la comparaison demandee"
    elif any(
        w in q_lower
        for w in ["diagnostic", "probleme", "panne", "verifier", "surveiller"]
    ):
        base = "Pour ce diagnostic, voici les capteurs a surveiller"
    elif any(w in q_lower for w in ["temperature", "capteur", "mesure", "signal"]):
        base = "Voici les capteurs et mesures correspondants"
    elif any(w in q_lower for w in ["ferme", "parc", "farm", "site"]):
        base = "Voici les informations sur le(s) parc(s)"
    elif any(w in q_lower for w in ["alarme", "alarm", "defaut", "fault"]):
        base = "Voici les alarmes et indicateurs de defaut"
    else:
        base = "Voici le resultat de la requete"

    if entities:
        entity_str = ", ".join(entities)
        base += f" concernant {entity_str}"

    base += ". Executez la requete Cypher pour obtenir les donnees detaillees."
    return base


def convert_pair(pair: dict) -> dict:
    """Convert a single SFT pair from text→cypher to text→JSON format."""
    messages = pair["messages"]

    # Find system, user, assistant messages
    system_msg = None
    user_msg = None
    assistant_msg = None

    for msg in messages:
        if msg["role"] == "system":
            system_msg = msg
        elif msg["role"] == "user":
            user_msg = msg
        elif msg["role"] == "assistant":
            assistant_msg = msg

    if not all([system_msg, user_msg, assistant_msg]):
        return None

    cypher = assistant_msg["content"].strip()
    question = user_msg["content"]

    # Extract entities from Cypher
    entities = extract_entities_from_cypher(cypher)

    # Generate answer
    answer = generate_answer(question, cypher, entities)

    # Build JSON response
    response_json = {
        "cypher": [cypher],
        "answer": answer,
        "entities": entities,
    }

    return {
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT_V4},
            {"role": "user", "content": question},
            {
                "role": "assistant",
                "content": json.dumps(response_json, ensure_ascii=False),
            },
        ]
    }


def convert_file(input_path: Path, output_path: Path) -> int:
    """Convert an entire JSONL file."""
    converted = 0
    skipped = 0

    with open(input_path) as fin, open(output_path, "w") as fout:
        for line in fin:
            pair = json.loads(line.strip())
            result = convert_pair(pair)
            if result:
                fout.write(json.dumps(result, ensure_ascii=False) + "\n")
                converted += 1
            else:
                skipped += 1

    return converted, skipped


if __name__ == "__main__":
    print("[v4] Converting dataset to JSON structured format...")

    for split in ["train", "test"]:
        input_path = DATASET_DIR / f"sft_{split}_v3.jsonl"
        output_path = DATASET_DIR / f"sft_{split}_v4_json.jsonl"

        if not input_path.exists():
            print(f"  SKIP: {input_path} not found")
            continue

        converted, skipped = convert_file(input_path, output_path)
        print(f"  {split}: {converted} converted, {skipped} skipped → {output_path}")

    # Stats
    stats = {
        "version": "v4_json",
        "base": "v3",
        "format": "JSON structured (cypher + answer + entities)",
        "system_prompt": "v4 with JSON output instructions",
    }
    stats_path = DATASET_DIR / "sft_stats_v4.json"
    with open(stats_path, "w") as f:
        json.dump(stats, f, indent=2, ensure_ascii=False)
    print(f"  Stats → {stats_path}")

    # Show a sample
    sample_path = DATASET_DIR / "sft_train_v4_json.jsonl"
    if sample_path.exists():
        with open(sample_path) as f:
            sample = json.loads(f.readline())
        assistant_content = json.loads(sample["messages"][2]["content"])
        print(f"\n  Sample output:")
        print(f"    Question: {sample['messages'][1]['content']}")
        print(f"    Cypher:   {assistant_content['cypher'][0][:80]}...")
        print(f"    Answer:   {assistant_content['answer'][:80]}...")
        print(f"    Entities: {assistant_content['entities']}")

    print("\n[v4] Done!")
