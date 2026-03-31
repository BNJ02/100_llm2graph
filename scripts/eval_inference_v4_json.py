#!/usr/bin/env python3
"""
Inference evaluation for v4 JSON-format models (Qwen3-8B, Qwen3-4B).

The v4 fine-tuned models output JSON: {"cypher": [...], "answer": "...", "entities": [...]}
This script parses the JSON, extracts cypher queries, and evaluates them.

Also evaluates v3 Cypher-brut models using the same test set for fair comparison.

Usage:
  # v3 models (Cypher brut output)
  python eval_inference_v4_json.py --model /srv/engie_ext/100_llm2graph/90_models/darwin_text2cypher_A_qwen25_15b_full_v3 \
      --tag ft_A_v3 --format cypher --gpu 0
  python eval_inference_v4_json.py --model /srv/engie_ext/100_llm2graph/90_models/darwin_text2cypher_B_qwen25_7b_merged_v3 \
      --tag ft_B_v3 --format cypher --gpu 0

  # v4 models (JSON structured output)
  python eval_inference_v4_json.py --model /srv/engie_ext/100_llm2graph/90_models/darwin_text2cypher_D_qwen3_8b_merged_v4 \
      --tag ft_D_v4 --format json --gpu 0
  python eval_inference_v4_json.py --model /srv/engie_ext/100_llm2graph/90_models/darwin_text2cypher_E_qwen3_4b_full_v4 \
      --tag ft_E_v4 --format json --gpu 0
"""

import argparse
import json
import os
import re
import time
import statistics
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

# ── Config ──────────────────────────────────────────────────
# Test sets: v3 for Cypher-brut models, v5 for JSON models (v4 normalized)
TEST_V3_JSONL = "/srv/engie_ext/100_llm2graph/00_data/sft_test_v3.jsonl"
TEST_V4_JSONL = "/srv/engie_ext/100_llm2graph/00_data/sft_test_v4_json.jsonl"
TEST_V5_JSONL = "/srv/engie_ext/100_llm2graph/00_data/sft_test_v5_json.jsonl"
RESULTS_DIR = "/srv/engie_ext/100_llm2graph/00_data/eval_results"
Path(RESULTS_DIR).mkdir(exist_ok=True)

HF_CACHE = os.environ.get("HF_HOME", "/srv/engie_ext/92-models-gp/hf_cache")

NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASS = "darwin2026"

# ── System Prompts ──────────────────────────────────────────

SYSTEM_PROMPT_V3 = (
    "Tu es un assistant expert en taxonomie SCADA Darwin pour les energies "
    "renouvelables. Tu traduis les questions en langage naturel en requetes "
    "Cypher sur un graphe Neo4j.\n\n"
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
    "mesure. La relation a une propriete n_tags (nombre de tags de ce type "
    "sur la ferme).\n"
    "- (:EntityType)-[:HAS_CLASS]->(:DarwinClass) : l'equipement peut avoir "
    "cette mesure.\n"
    "- (:DarwinClass)-[:IS_TYPE]->(:SignalType) : la mesure est de ce type "
    "physique.\n"
    "- (:DarwinClass)-[:EQUIVALENT]->(:DarwinClass) : synonyme/alias.\n\n"
    "Reponds UNIQUEMENT avec la requete Cypher, sans explication."
)

SYSTEM_PROMPT_V4 = (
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


def load_test_pairs(path: str, fmt: str) -> list[dict]:
    """Load test pairs from JSONL. Extracts the expected Cypher for comparison."""
    pairs = []
    with open(path) as f:
        for line in f:
            d = json.loads(line)
            question = d["messages"][1]["content"]
            raw_expected = d["messages"][2]["content"].strip()

            if fmt == "json":
                # v4 format: expected is a JSON string
                try:
                    parsed = json.loads(raw_expected)
                    # Extract the first (or only) cypher query for comparison
                    cypher_list = parsed.get("cypher", [])
                    expected_cypher = cypher_list[0] if cypher_list else ""
                    expected_json = parsed
                except json.JSONDecodeError:
                    expected_cypher = raw_expected
                    expected_json = None
            else:
                # v3 format: expected is raw Cypher
                expected_cypher = raw_expected
                expected_json = None

            pairs.append(
                {
                    "question": question,
                    "expected_cypher": expected_cypher,
                    "expected_raw": raw_expected,
                    "expected_json": expected_json,
                }
            )
    return pairs


def is_valid_cypher(query: str) -> bool:
    """Heuristic syntactic validation."""
    q = query.strip().upper()
    if not q:
        return False
    if not re.match(r"^\s*(MATCH|CALL|CREATE|MERGE|WITH|RETURN|UNWIND)", q):
        return False
    if "RETURN" not in q:
        return False
    return True


def normalize_cypher(query: str) -> str:
    """Normalize for exact-match comparison (strict)."""
    return re.sub(r"\s+", " ", query.strip().upper())


def normalize_cypher_relaxed(query: str) -> str:
    """Normalize for relaxed comparison: ignore alias names, variable names,
    IN-clause ordering, and trailing semicolons."""
    q = query.strip()
    # Remove trailing semicolons
    q = q.rstrip(";").strip()
    # Remove all AS <alias> clauses
    q = re.sub(r"\s+AS\s+\w+", "", q, flags=re.IGNORECASE)
    # Normalize variable names in patterns: (x:Label) -> (:Label)
    # But keep property filters like {name: "X"}
    q = re.sub(r"\((\w+)(:\w+)", r"(\2", q)

    # Sort items in IN [...] clauses
    def sort_in(m):
        items = re.findall(r'"([^"]*)"', m.group(1))
        if items:
            items.sort()
            return "IN [" + ", ".join('"' + i + '"' for i in items) + "]"
        return m.group(0)

    q = re.sub(r"IN\s*\[([^\]]+)\]", sort_in, q, flags=re.IGNORECASE)
    # Collapse whitespace and uppercase
    q = re.sub(r"\s+", " ", q).upper()
    return q


def execute_on_neo4j(query: str) -> tuple:
    """Try to run the query on Neo4j, return (success, error_msg, row_count)."""
    try:
        from neo4j import GraphDatabase

        driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASS))
        with driver.session() as session:
            result = session.run(query)
            records = [dict(r) for r in result]
            driver.close()
            return True, "", len(records)
    except Exception as e:
        return False, str(e)[:200], 0


def load_model(model_id: str, gpu: int = 0):
    """Load model directly (merged or full FT models)."""
    device = f"cuda:{gpu}"
    print(f"Loading model: {model_id}")

    tokenizer = AutoTokenizer.from_pretrained(
        model_id,
        cache_dir=HF_CACHE,
        trust_remote_code=True,
    )
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    model = AutoModelForCausalLM.from_pretrained(
        model_id,
        cache_dir=HF_CACHE,
        trust_remote_code=True,
        torch_dtype=torch.bfloat16,
        device_map={"": gpu},
    )
    model.eval()
    n_params = sum(p.numel() for p in model.parameters()) / 1e9
    print(f"  Model loaded on {device}, {n_params:.1f}B params")
    return model, tokenizer, device


def clean_response_cypher(response: str) -> str:
    """Remove markdown fences and extra text from Cypher-brut model response."""
    clean = response.strip()
    if "```cypher" in clean:
        parts = clean.split("```cypher", 1)
        if len(parts) > 1:
            clean = parts[1].split("```")[0].strip()
    elif "```" in clean:
        parts = clean.split("```")
        if len(parts) >= 3:
            clean = parts[1].strip()
        elif len(parts) == 2:
            clean = parts[1].strip()
    # Remove leading language tag
    if clean and clean.split("\n")[0].strip().lower() in ("sql", "cypher"):
        clean = "\n".join(clean.split("\n")[1:]).strip()
    return clean


def parse_json_response(response: str) -> dict | None:
    """Parse a JSON response from a v4 model. Handles thinking tokens."""
    clean = response.strip()

    # Remove Qwen3 thinking tokens if present
    # Pattern: <think>...</think> followed by the actual response
    think_pattern = re.search(r"</think>\s*(.*)", clean, re.DOTALL)
    if think_pattern:
        clean = think_pattern.group(1).strip()

    # Try direct JSON parse
    try:
        return json.loads(clean)
    except json.JSONDecodeError:
        pass

    # Try to extract JSON from markdown code block
    json_block = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", clean, re.DOTALL)
    if json_block:
        try:
            return json.loads(json_block.group(1))
        except json.JSONDecodeError:
            pass

    # Try to find any JSON object in the response
    json_match = re.search(r"\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}", clean, re.DOTALL)
    if json_match:
        try:
            return json.loads(json_match.group(0))
        except json.JSONDecodeError:
            pass

    return None


def extract_cypher_from_response(response: str, fmt: str) -> tuple[str, dict | None]:
    """
    Extract the Cypher query from the model response.
    Returns (cypher_string, parsed_json_or_None).
    """
    if fmt == "json":
        parsed = parse_json_response(response)
        if parsed and "cypher" in parsed:
            cypher_list = parsed["cypher"]
            if isinstance(cypher_list, list) and cypher_list:
                return cypher_list[0], parsed
            elif isinstance(cypher_list, str):
                return cypher_list, parsed
        # Fallback: try to extract Cypher directly
        return clean_response_cypher(response), None
    else:
        return clean_response_cypher(response), None


def generate_response(
    model,
    tokenizer,
    device,
    question: str,
    system_prompt: str,
    max_new_tokens: int = 768,
) -> tuple[str, float]:
    """Generate response from a question."""
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": question},
    ]

    if hasattr(tokenizer, "apply_chat_template"):
        text = tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True
        )
    else:
        text = (
            f"<|system|>\n{system_prompt}<|end|>\n"
            f"<|user|>\n{question}<|end|>\n"
            f"<|assistant|>\n"
        )

    inputs = tokenizer(text, return_tensors="pt").to(device)

    t0 = time.time()
    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            max_new_tokens=max_new_tokens,
            temperature=0.0,
            do_sample=False,
            pad_token_id=tokenizer.pad_token_id,
        )
    latency = time.time() - t0

    new_tokens = outputs[0][inputs["input_ids"].shape[1] :]
    response = tokenizer.decode(new_tokens, skip_special_tokens=True).strip()

    return response, latency


def main():
    parser = argparse.ArgumentParser(
        description="Evaluate model inference (supports both v3 Cypher-brut and v4 JSON formats)"
    )
    parser.add_argument(
        "--model", required=True, help="Local model path (merged or full FT)"
    )
    parser.add_argument("--tag", required=True, help="Short name for this run")
    parser.add_argument("--gpu", type=int, default=0)
    parser.add_argument(
        "--format",
        choices=["cypher", "json"],
        required=True,
        help="Output format: cypher (v3 models) or json (v4 models)",
    )
    parser.add_argument("--max-samples", type=int, default=None)
    parser.add_argument("--test-file", default=None, help="Override test JSONL file path")
    args = parser.parse_args()

    print(f"\n{'=' * 60}")
    print(f"Eval: {args.tag} (format={args.format})")
    print(f"{'=' * 60}")

    # Select test set and system prompt based on format
    if args.test_file:
        test_jsonl = args.test_file
        system_prompt = SYSTEM_PROMPT_V4 if args.format == "json" else SYSTEM_PROMPT_V3
    elif args.format == "json":
        test_jsonl = TEST_V4_JSONL
        system_prompt = SYSTEM_PROMPT_V4
    else:
        test_jsonl = TEST_V3_JSONL
        system_prompt = SYSTEM_PROMPT_V3

    # Load test data
    pairs = load_test_pairs(test_jsonl, args.format)
    if args.max_samples:
        pairs = pairs[: args.max_samples]
    print(f"Test pairs: {len(pairs)} (from {test_jsonl})")

    # Load model
    model, tokenizer, device = load_model(args.model, args.gpu)

    # Run inference
    results = []
    latencies = []
    n_valid = 0
    n_exact = 0
    n_fuzzy = 0  # Relaxed match (ignoring aliases, variable names, IN order)
    n_neo4j_ok = 0
    n_json_valid = 0  # For JSON format: was JSON parseable?
    n_has_answer = 0  # For JSON format: has answer field?
    n_has_entities = 0  # For JSON format: has entities field?

    for i, pair in enumerate(pairs):
        response, latency = generate_response(
            model, tokenizer, device, pair["question"], system_prompt
        )
        latencies.append(latency)

        cypher, parsed_json = extract_cypher_from_response(response, args.format)

        # JSON format quality metrics
        if args.format == "json":
            if parsed_json:
                n_json_valid += 1
                if parsed_json.get("answer"):
                    n_has_answer += 1
                if parsed_json.get("entities"):
                    n_has_entities += 1

        valid = is_valid_cypher(cypher)
        if valid:
            n_valid += 1

        exact = normalize_cypher(cypher) == normalize_cypher(pair["expected_cypher"])
        if exact:
            n_exact += 1

        fuzzy = normalize_cypher_relaxed(cypher) == normalize_cypher_relaxed(
            pair["expected_cypher"]
        )
        if fuzzy:
            n_fuzzy += 1

        neo4j_ok = False
        neo4j_err = ""
        neo4j_rows = 0
        if valid:
            neo4j_ok, neo4j_err, neo4j_rows = execute_on_neo4j(cypher)
            if neo4j_ok:
                n_neo4j_ok += 1

        status = (
            "EXACT"
            if exact
            else (
                "FUZZY"
                if fuzzy
                else ("OK" if neo4j_ok else ("VALID" if valid else "FAIL"))
            )
        )
        print(
            f"  [{status:5s}] {i + 1:3d}/{len(pairs)} "
            f"({latency:.1f}s) {pair['question'][:55]}..."
        )

        result_entry = {
            "question": pair["question"],
            "expected_cypher": pair["expected_cypher"],
            "generated_cypher": cypher,
            "raw_response": response,
            "valid_cypher": valid,
            "exact_match": exact,
            "fuzzy_match": fuzzy,
            "neo4j_ok": neo4j_ok,
            "neo4j_error": neo4j_err,
            "neo4j_rows": neo4j_rows,
            "latency_s": round(latency, 3),
        }

        if args.format == "json":
            result_entry["json_valid"] = parsed_json is not None
            result_entry["parsed_json"] = parsed_json
            result_entry["has_answer"] = bool(parsed_json and parsed_json.get("answer"))
            result_entry["has_entities"] = bool(
                parsed_json and parsed_json.get("entities")
            )

        results.append(result_entry)

    # Summary
    n = len(pairs)
    summary = {
        "tag": args.tag,
        "model": args.model,
        "format": args.format,
        "n_samples": n,
        "cypher_valid_pct": round(100 * n_valid / n, 1),
        "exact_match_pct": round(100 * n_exact / n, 1),
        "fuzzy_match_pct": round(100 * n_fuzzy / n, 1),
        "neo4j_ok_pct": round(100 * n_neo4j_ok / n, 1),
        "latency_p50_s": round(statistics.median(latencies), 2),
        "latency_p95_s": round(sorted(latencies)[int(0.95 * len(latencies))], 2),
        "latency_mean_s": round(statistics.mean(latencies), 2),
    }

    if args.format == "json":
        summary["json_valid_pct"] = round(100 * n_json_valid / n, 1)
        summary["has_answer_pct"] = round(100 * n_has_answer / n, 1)
        summary["has_entities_pct"] = round(100 * n_has_entities / n, 1)

    print(f"\n{'=' * 60}")
    print(f"Results: {args.tag}")
    print(f"{'=' * 60}")
    for k, v in summary.items():
        print(f"  {k:20s}: {v}")

    # Save
    out_path = os.path.join(RESULTS_DIR, f"{args.tag}.json")
    with open(out_path, "w") as f:
        json.dump(
            {"summary": summary, "details": results}, f, ensure_ascii=False, indent=2
        )
    print(f"\nSaved: {out_path}")

    # Free GPU
    del model
    torch.cuda.empty_cache()
    print("GPU memory freed.")


if __name__ == "__main__":
    main()
