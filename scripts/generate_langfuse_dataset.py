#!/usr/bin/env python3
"""
Generate Langfuse evaluation dataset from sft_test_v3.jsonl.

For each test pair:
1. Execute the reference Cypher on Neo4j to get actual results
2. Generate a natural language expected answer in French
3. Output a langfuse_eval_dataset.jsonl with {question, reponse_attendue, cypher_reference, difficulte}
"""

import json
import re
from pathlib import Path
from neo4j import GraphDatabase

# ── Config ──────────────────────────────────────────────────
TEST_JSONL = "/srv/engie_ext/100_llm2graph/00_data/sft_test_v3.jsonl"
OUTPUT_JSONL = "/srv/engie_ext/100_llm2graph/00_data/langfuse_eval_dataset.jsonl"

NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASS = "darwin2026"

# ── Neo4j connection ───────────────────────────────────────
driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASS))


def execute_cypher(cypher: str) -> dict:
    """Execute Cypher on Neo4j, return results or error."""
    try:
        with driver.session() as session:
            result = session.run(cypher)
            records = [dict(r) for r in result]
            return {"success": True, "records": records, "count": len(records)}
    except Exception as e:
        return {"success": False, "error": str(e), "records": [], "count": 0}


def classify_difficulty(cypher: str, question: str) -> str:
    """Heuristic difficulty classification."""
    cypher_upper = cypher.upper()
    complexity = 0
    if "WHERE" in cypher_upper:
        complexity += 1
    if "COUNT" in cypher_upper or "SUM" in cypher_upper:
        complexity += 1
    if "WITH" in cypher_upper:
        complexity += 1
    if "COLLECT" in cypher_upper:
        complexity += 1
    if cypher_upper.count("MATCH") > 1:
        complexity += 1
    if "EQUIVALENT" in cypher_upper:
        complexity += 2
    if "CONTAINS" in cypher_upper or "STARTS WITH" in cypher_upper:
        complexity += 1

    if complexity <= 1:
        return "facile"
    elif complexity <= 3:
        return "moyen"
    else:
        return "complexe"


def generate_nl_answer(question: str, cypher: str, result: dict) -> str:
    """Generate a natural language answer in French from Neo4j results."""
    records = result["records"]
    count = result["count"]

    if not result["success"]:
        return f"Erreur lors de l'execution de la requete : {result.get('error', 'inconnue')}"

    if count == 0:
        return "Aucun resultat trouve pour cette requete dans la base Darwin."

    # Detect what kind of query this is based on RETURN clause
    return_match = re.search(r"RETURN\s+(.+?)(?:ORDER|LIMIT|;|$)", cypher, re.IGNORECASE | re.DOTALL)
    if not return_match:
        return_match = re.search(r"RETURN\s+(.+?)$", cypher, re.IGNORECASE | re.DOTALL)

    return_clause = return_match.group(1).strip() if return_match else ""

    # Get column names from first record
    if not records:
        return "Aucun resultat."

    columns = list(records[0].keys())

    # ── Strategy: build answer based on result structure ──

    # Case 1: Single count result
    if len(columns) == 1 and "count" in columns[0].lower():
        val = records[0][columns[0]]
        return f"Il y a {val} resultats pour cette requete."

    # Case 2: Single column list (e.g., list of equipment names)
    if len(columns) == 1:
        col = columns[0]
        values = [str(r[col]) for r in records]
        if count <= 10:
            items_str = ", ".join(values)
            return f"Voici les {count} resultats : {items_str}."
        else:
            first_items = ", ".join(values[:10])
            return f"Il y a {count} resultats. Parmi eux : {first_items}, et {count - 10} autres."

    # Case 3: Two columns (typical: name + type, or equipment + measure)
    if len(columns) == 2:
        col1, col2 = columns
        if count <= 15:
            lines = []
            for r in records:
                v1 = r[col1]
                v2 = r[col2]
                if isinstance(v2, list):
                    v2 = ", ".join(str(x) for x in v2)
                lines.append(f"- {v1} : {v2}")
            body = "\n".join(lines)
            return f"Voici les {count} resultats :\n{body}"
        else:
            lines = []
            for r in records[:10]:
                v1 = r[col1]
                v2 = r[col2]
                if isinstance(v2, list):
                    v2 = ", ".join(str(x) for x in v2)
                lines.append(f"- {v1} : {v2}")
            body = "\n".join(lines)
            return f"Il y a {count} resultats. En voici un extrait :\n{body}\n... et {count - 10} autres."

    # Case 4: Three or more columns
    if count <= 10:
        lines = []
        for r in records:
            parts = []
            for c in columns:
                v = r[c]
                if isinstance(v, list):
                    v = ", ".join(str(x) for x in v)
                parts.append(f"{c}={v}")
            lines.append("- " + ", ".join(parts))
        body = "\n".join(lines)
        return f"Voici les {count} resultats :\n{body}"
    else:
        lines = []
        for r in records[:10]:
            parts = []
            for c in columns:
                v = r[c]
                if isinstance(v, list):
                    v = ", ".join(str(x) for x in v)
                parts.append(f"{c}={v}")
            lines.append("- " + ", ".join(parts))
        body = "\n".join(lines)
        return f"Il y a {count} resultats. En voici un extrait :\n{body}\n... et {count - 10} autres."


def main():
    # Load test pairs
    test_pairs = []
    with open(TEST_JSONL) as f:
        for line in f:
            d = json.loads(line)
            question = d["messages"][1]["content"]
            cypher = d["messages"][2]["content"].strip()
            test_pairs.append({"question": question, "cypher": cypher})

    print(f"Loaded {len(test_pairs)} test pairs")

    # Process each pair
    langfuse_items = []
    stats = {"success": 0, "error": 0, "empty": 0}

    for i, pair in enumerate(test_pairs):
        result = execute_cypher(pair["cypher"])

        if result["success"]:
            if result["count"] > 0:
                stats["success"] += 1
            else:
                stats["empty"] += 1
        else:
            stats["error"] += 1

        nl_answer = generate_nl_answer(pair["question"], pair["cypher"], result)
        difficulty = classify_difficulty(pair["cypher"], pair["question"])

        item = {
            "question": pair["question"],
            "reponse_attendue": nl_answer,
            "cypher_reference": pair["cypher"],
            "difficulte": difficulty,
            "neo4j_result_count": result["count"],
            "neo4j_success": result["success"]
        }
        langfuse_items.append(item)

        status = "OK" if result["success"] and result["count"] > 0 else "EMPTY" if result["success"] else "ERR"
        print(f"  [{status}] {i+1:3d}/{len(test_pairs)} ({result['count']:3d} rows) {pair['question'][:60]}...")

    # Write output
    with open(OUTPUT_JSONL, "w") as f:
        for item in langfuse_items:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")

    print(f"\n=== Stats ===")
    print(f"  Success (with results): {stats['success']}")
    print(f"  Success (empty):        {stats['empty']}")
    print(f"  Errors:                 {stats['error']}")
    print(f"  Total:                  {len(test_pairs)}")
    print(f"\nOutput: {OUTPUT_JSONL}")

    # Also write a Langfuse-ready Python snippet
    snippet_path = "/srv/engie_ext/100_llm2graph/scripts/upload_langfuse_dataset.py"
    with open(snippet_path, "w") as f:
        f.write('''#!/usr/bin/env python3
"""Upload the eval dataset to Langfuse."""
import json
import os

os.environ["LANGFUSE_PUBLIC_KEY"] = "pk-lf-darwin-2026"
os.environ["LANGFUSE_SECRET_KEY"] = "sk-lf-darwin-2026"
os.environ["LANGFUSE_HOST"] = "http://127.0.0.1:3001"

from langfuse import Langfuse

langfuse = Langfuse()

# Create dataset
langfuse.create_dataset(name="eval_text_to_cypher")

# Load items
with open("/srv/engie_ext/100_llm2graph/00_data/langfuse_eval_dataset.jsonl") as f:
    items = [json.loads(line) for line in f]

for i, item in enumerate(items):
    langfuse.create_dataset_item(
        dataset_name="eval_text_to_cypher",
        input={"question": item["question"]},
        expected_output={
            "reponse": item["reponse_attendue"],
            "cypher_reference": item["cypher_reference"]
        },
        metadata={
            "index": i,
            "difficulte": item["difficulte"],
            "neo4j_result_count": item["neo4j_result_count"]
        }
    )

langfuse.flush()
print(f"{len(items)} items uploaded to Langfuse dataset eval_text_to_cypher")
''')

    print(f"Upload script: {snippet_path}")

    driver.close()


if __name__ == "__main__":
    main()
