#!/usr/bin/env python3
"""
Evaluation via vLLM API (OpenAI-compatible) with zero-shot / few-shot comparison.
Traces results to Langfuse.

Usage:
  python eval_vllm_fewshot.py --mode zero-shot --tag D_v5_zero --test-file sft_test_v5_json.jsonl
  python eval_vllm_fewshot.py --mode few-shot --tag D_v5_few --test-file sft_test_v5_json.jsonl
"""

import argparse
import json
import os
import re
import time
import statistics
from pathlib import Path

import requests
from neo4j import GraphDatabase

# ── Config ──────────────────────────────────────────────────
VLLM_BASE = "http://localhost:8100/v1"
DATA_DIR = "/srv/engie_ext/100_llm2graph/00_data"
RESULTS_DIR = f"{DATA_DIR}/eval_results"
Path(RESULTS_DIR).mkdir(exist_ok=True)

NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASS = "darwin2026"

# Langfuse config
LANGFUSE_HOST = "http://127.0.0.1:3001"
LANGFUSE_PK = "pk-lf-darwin-2026"
LANGFUSE_SK = "sk-lf-darwin-2026"

# ── System Prompt ───────────────────────────────────────────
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

# ── Few-shot examples ──────────────────────────────────────
FEW_SHOT_EXAMPLES = [
    {
        "user": "Quels capteurs sont disponibles sur un groupe hydraulique ?",
        "assistant": json.dumps({
            "cypher": ["MATCH (e:EntityType {name: \"HYDRAULIC_GROUP\"})-[:HAS_CLASS]->(d:DarwinClass)\nRETURN d.name AS capteur, d.signal_type AS type\nORDER BY d.signal_type, d.name;"],
            "answer": "Voici les resultats de la recherche concernant HYDRAULIC_GROUP. Executez la requete Cypher pour obtenir les donnees detaillees.",
            "entities": ["HYDRAULIC_GROUP"]
        }, ensure_ascii=False)
    },
    {
        "user": "Combien de fermes par technologie ?",
        "assistant": json.dumps({
            "cypher": ["MATCH (f:Farm)\nRETURN f.technology AS technologie, count(f) AS nombre\nORDER BY nombre DESC;"],
            "answer": "Voici le decompte demande. Executez la requete Cypher pour obtenir les donnees detaillees.",
            "entities": []
        }, ensure_ascii=False)
    },
    {
        "user": "Combien de synonymes (relations EQUIVALENT) existent dans Darwin ?",
        "assistant": json.dumps({
            "cypher": ["MATCH ()-[r:EQUIVALENT]->()\nRETURN count(r) AS n_synonymes;"],
            "answer": "Voici le decompte demande. Executez la requete Cypher pour obtenir les donnees detaillees.",
            "entities": []
        }, ensure_ascii=False)
    },
]


def normalize_cypher_relaxed(cypher: str) -> str:
    """Relaxed normalization: ignore aliases, variable names, IN-clause order."""
    c = cypher.strip().rstrip(";").strip()
    c = re.sub(r'\bAS\s+\w+', '', c)
    c = re.sub(r'\(\s*([a-zA-Z_]\w*)\s*:', '(:', c)
    c = re.sub(r'\[\s*([a-zA-Z_]\w*)\s*:', '[:', c)

    def sort_in_clause(m):
        items = [x.strip().strip('"').strip("'") for x in m.group(1).split(',')]
        items.sort()
        return 'IN [' + ', '.join(f'"{i}"' for i in items) + ']'

    c = re.sub(r'IN\s*\[([^\]]+)\]', sort_in_clause, c)
    c = ' '.join(c.split())
    return c.upper()


def validate_neo4j(cypher: str) -> bool:
    """Execute cypher against Neo4j and return True if it runs without error."""
    try:
        driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASS))
        with driver.session() as session:
            result = session.run(cypher)
            result.consume()
        driver.close()
        return True
    except Exception:
        return False


def call_vllm(messages: list[dict], model: str = "") -> tuple[str, float]:
    """Call vLLM OpenAI-compatible API. Returns (response_text, latency_s)."""
    # Discover model name if not provided
    if not model:
        resp = requests.get(f"{VLLM_BASE}/models")
        model = resp.json()["data"][0]["id"]

    t0 = time.time()
    resp = requests.post(
        f"{VLLM_BASE}/chat/completions",
        json={
            "model": model,
            "messages": messages,
            "max_tokens": 512,
            "temperature": 0.0,
        },
        timeout=60,
    )
    latency = time.time() - t0
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"], latency


def build_messages(question: str, mode: str) -> list[dict]:
    """Build message list for zero-shot or few-shot."""
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    if mode == "few-shot":
        for ex in FEW_SHOT_EXAMPLES:
            messages.append({"role": "user", "content": ex["user"]})
            messages.append({"role": "assistant", "content": ex["assistant"]})

    messages.append({"role": "user", "content": question})
    return messages


def load_test_pairs(path: str) -> list[dict]:
    pairs = []
    with open(path) as f:
        for line in f:
            d = json.loads(line)
            question = d["messages"][1]["content"]
            raw_expected = d["messages"][2]["content"].strip()
            try:
                parsed = json.loads(raw_expected)
                cypher_list = parsed.get("cypher", [])
                expected_cypher = cypher_list[0] if cypher_list else ""
            except json.JSONDecodeError:
                expected_cypher = raw_expected
            pairs.append({"question": question, "expected_cypher": expected_cypher})
    return pairs


def main():
    parser = argparse.ArgumentParser(description="Eval via vLLM API (zero-shot / few-shot)")
    parser.add_argument("--mode", choices=["zero-shot", "few-shot"], required=True)
    parser.add_argument("--tag", required=True, help="Short name for this run")
    parser.add_argument("--test-file", required=True, help="Test JSONL file path")
    parser.add_argument("--max-samples", type=int, default=None)
    args = parser.parse_args()

    test_path = args.test_file
    if not os.path.isabs(test_path):
        test_path = os.path.join(DATA_DIR, test_path)

    pairs = load_test_pairs(test_path)
    if args.max_samples:
        pairs = pairs[:args.max_samples]

    print(f"\n{'=' * 60}")
    print(f"vLLM Eval: {args.tag} | mode={args.mode} | n={len(pairs)}")
    print(f"{'=' * 60}")

    # Discover vLLM model
    resp = requests.get(f"{VLLM_BASE}/models")
    model_name = resp.json()["data"][0]["id"]
    print(f"vLLM model: {model_name}")

    # Langfuse init (optional)
    langfuse = None
    try:
        from langfuse import Langfuse
        langfuse = Langfuse(
            public_key=LANGFUSE_PK,
            secret_key=LANGFUSE_SK,
            host=LANGFUSE_HOST,
        )
        print("Langfuse connected.")
    except Exception as e:
        print(f"Langfuse unavailable: {e}")

    results = []
    exact = fuzzy = valid_cypher = neo4j_ok = json_valid = 0
    latencies = []

    for i, pair in enumerate(pairs):
        q = pair["question"]
        expected = pair["expected_cypher"]

        messages = build_messages(q, args.mode)

        try:
            raw_output, latency = call_vllm(messages, model_name)
        except Exception as e:
            print(f"  [ERROR] {i+1}/{len(pairs)} ({e}) {q[:60]}...")
            results.append({"question": q, "error": str(e)})
            continue

        latencies.append(latency)

        # Parse JSON output
        predicted_cypher = ""
        is_json_valid = False
        try:
            parsed = json.loads(raw_output)
            is_json_valid = True
            cypher_list = parsed.get("cypher", [])
            predicted_cypher = cypher_list[0] if cypher_list else ""
        except json.JSONDecodeError:
            # Try to extract cypher from raw text
            m = re.search(r'"cypher"\s*:\s*\[\s*"(.*?)"', raw_output, re.DOTALL)
            if m:
                predicted_cypher = m.group(1).replace('\\n', '\n').replace('\\"', '"')

        if is_json_valid:
            json_valid += 1

        # Cypher validation
        is_valid = bool(predicted_cypher.strip())
        if is_valid:
            valid_cypher += 1

        # Exact match
        is_exact = predicted_cypher.strip().rstrip(';') == expected.strip().rstrip(';')
        if is_exact:
            exact += 1

        # Fuzzy match
        is_fuzzy = normalize_cypher_relaxed(predicted_cypher) == normalize_cypher_relaxed(expected)
        if is_fuzzy:
            fuzzy += 1

        # Neo4j validation
        is_neo4j_ok = False
        if predicted_cypher.strip():
            is_neo4j_ok = validate_neo4j(predicted_cypher)
            if is_neo4j_ok:
                neo4j_ok += 1

        # Status label
        if is_exact:
            label = "EXACT"
        elif is_fuzzy:
            label = "FUZZY"
        elif is_neo4j_ok:
            label = "OK   "
        elif is_valid:
            label = "VALID"
        else:
            label = "FAIL "

        print(f"  [{label}] {i+1}/{len(pairs)} ({latency:.1f}s) {q[:60]}...")

        # Langfuse trace
        if langfuse:
            try:
                trace = langfuse.trace(
                    name=f"eval_{args.tag}",
                    metadata={
                        "mode": args.mode,
                        "tag": args.tag,
                        "exact_match": is_exact,
                        "fuzzy_match": is_fuzzy,
                        "neo4j_ok": is_neo4j_ok,
                        "json_valid": is_json_valid,
                    },
                    input={"question": q},
                    output={"predicted": predicted_cypher, "expected": expected},
                )
                trace.score(name="exact_match", value=1.0 if is_exact else 0.0)
                trace.score(name="fuzzy_match", value=1.0 if is_fuzzy else 0.0)
                trace.score(name="neo4j_ok", value=1.0 if is_neo4j_ok else 0.0)
            except Exception:
                pass

        results.append({
            "question": q,
            "expected": expected,
            "predicted": predicted_cypher,
            "exact_match": is_exact,
            "fuzzy_match": is_fuzzy,
            "neo4j_ok": is_neo4j_ok,
            "json_valid": is_json_valid,
            "latency_s": latency,
        })

    n = len(pairs)
    summary = {
        "tag": args.tag,
        "mode": args.mode,
        "model": model_name,
        "n_samples": n,
        "exact_match_pct": round(exact / n * 100, 1),
        "fuzzy_match_pct": round(fuzzy / n * 100, 1),
        "neo4j_ok_pct": round(neo4j_ok / n * 100, 1),
        "json_valid_pct": round(json_valid / n * 100, 1),
        "cypher_valid_pct": round(valid_cypher / n * 100, 1),
        "latency_p50_s": round(statistics.median(latencies), 2) if latencies else 0,
        "latency_p95_s": round(sorted(latencies)[int(len(latencies) * 0.95)] if latencies else 0, 2),
        "latency_mean_s": round(statistics.mean(latencies), 2) if latencies else 0,
    }

    print(f"\n{'=' * 60}")
    print(f"Results: {args.tag}")
    print(f"{'=' * 60}")
    for k, v in summary.items():
        print(f"  {k:20s}: {v}")

    out_path = f"{RESULTS_DIR}/{args.tag}.json"
    with open(out_path, "w") as f:
        json.dump({"summary": summary, "results": results}, f, indent=2, ensure_ascii=False)
    print(f"\nSaved: {out_path}")

    if langfuse:
        langfuse.flush()
        print("Langfuse traces flushed.")


if __name__ == "__main__":
    main()
