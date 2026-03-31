#!/usr/bin/env python3
"""
Inference evaluation for v7 tool-calling models.

The v7 fine-tuned models output <tool_call> XML tags containing a JSON object
with the Cypher query. This script parses the tool_call, extracts the Cypher,
and evaluates it against expected queries + Neo4j execution.

Metrics:
  - tool_call_valid: model produced a parseable <tool_call>...</tool_call>
  - exact_match:     normalized Cypher matches expected (strict)
  - fuzzy_match:     relaxed match (ignoring aliases, variable names, IN order)
  - neo4j_ok:        query executes successfully on Neo4j

Usage:
  python eval_inference_v7_toolcall.py \\
      --model /srv/engie_ext/100_llm2graph/90_models/darwin_text2cypher_G_qwen3_4b_instruct_merged_v7 \\
      --tag ft_G_v7 --gpu 0

  # With sample limit for quick test
  python eval_inference_v7_toolcall.py \\
      --model /srv/engie_ext/100_llm2graph/90_models/darwin_text2cypher_G_qwen3_4b_instruct_merged_v7 \\
      --tag ft_G_v7 --gpu 0 --max-samples 10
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
TEST_V7_JSONL = "/srv/engie_ext/100_llm2graph/00_data/sft_test_v7_toolcall.jsonl"
RESULTS_DIR = "/srv/engie_ext/100_llm2graph/00_data/eval_results"
Path(RESULTS_DIR).mkdir(exist_ok=True)

HF_CACHE = os.environ.get("HF_HOME", "/srv/engie_ext/92-models-gp/hf_cache")

NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASS = "darwin2026"

# ── System Prompt (same as v7 training data, with embedded tool defs) ────────

SYSTEM_PROMPT_V7 = (
    "Tu es un assistant expert en taxonomie SCADA Darwin pour les energies "
    "renouvelables. Tu aides les techniciens terrain a interroger la base de "
    "donnees Neo4j Darwin.\n\n"
    "Schema du graphe :\n"
    "(:Farm {{name, technology, n_tags, n_classes}}) -[:HAS_TAG {{n_tags}}]-> "
    "(:DarwinClass {{name, signal_type, family}})\n"
    "(:EntityType {{name}}) -[:HAS_CLASS {{signal_type}}]-> (:DarwinClass)\n"
    "(:DarwinClass) -[:IS_TYPE]-> (:SignalType {{name}})\n"
    "(:DarwinClass) -[:EQUIVALENT {{reason}}]-> (:DarwinClass)\n\n"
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
    "Utilise l'outil execute_cypher pour interroger la base. Analyse les "
    "resultats et formule une reponse claire et utile pour un technicien "
    "terrain. Reponds toujours en francais.\n"
    "# Tools\n\n"
    "You may call one or more functions to assist with the user query.\n\n"
    "You are provided with function signatures within <tools></tools> XML tags:\n"
    "<tools>\n"
    '{"type": "function", "function": {"name": "execute_cypher", '
    '"description": "Execute une requete Cypher sur la base Neo4j Darwin SCADA. '
    "Le graphe contient: Farm (788 sites eolien/solaire/hydro), EntityType "
    "(170 types d equipements), DarwinClass (1007 classes de mesures/capteurs), "
    "SignalType (14 types de signaux physiques). Relations: "
    "Farm-[:HAS_TAG]->DarwinClass, EntityType-[:HAS_CLASS]->DarwinClass, "
    "DarwinClass-[:IS_TYPE]->SignalType, DarwinClass-[:EQUIVALENT]->DarwinClass."
    '", "parameters": {"type": "object", "properties": {"query": {"type": '
    '"string", "description": "La requete Cypher a executer"}}, "required": '
    '["query"]}}}\n'
    "</tools>\n\n"
    "For each function call, return a json object with function name and "
    "arguments within <tool_call></tool_call> XML tags:\n"
    "<tool_call>\n"
    '{"name": <function-name>, "arguments": <args-json-object>}\n'
    "</tool_call>"
)


def load_test_pairs(path: str) -> list[dict]:
    """Load test pairs from v7 JSONL.

    v7 format has 5 messages:
      [0] system (with tool defs)
      [1] user question
      [2] assistant <tool_call>...</tool_call>  -> contains expected Cypher
      [3] user <tool_response>...</tool_response>  -> Neo4j results
      [4] assistant final answer

    We extract the expected Cypher from msg[2]'s <tool_call> content.
    """
    pairs = []
    with open(path) as f:
        for line_num, line in enumerate(f, 1):
            d = json.loads(line)
            question = d["messages"][1]["content"]
            tool_call_content = d["messages"][2]["content"]

            expected_cypher = parse_tool_call_cypher(tool_call_content)
            if not expected_cypher:
                print(
                    f"  WARNING: Could not parse expected Cypher from "
                    f"line {line_num}: {tool_call_content[:100]}..."
                )
                expected_cypher = ""

            pairs.append(
                {
                    "question": question,
                    "expected_cypher": expected_cypher,
                    "expected_raw": tool_call_content,
                }
            )
    return pairs


def parse_tool_call_cypher(response: str) -> str:
    """Extract the Cypher query from a <tool_call> response.

    Expected format:
      <tool_call>
      {"name": "execute_cypher", "arguments": {"query": "MATCH ..."}}
      </tool_call>

    Returns the extracted Cypher query string, or empty string on failure.
    """
    # Try to extract content between <tool_call> and </tool_call>
    match = re.search(r"<tool_call>\s*(.*?)\s*</tool_call>", response, re.DOTALL)
    if not match:
        # Fallback: maybe model didn't close the tag, try to find JSON after <tool_call>
        match = re.search(r"<tool_call>\s*(.*)", response, re.DOTALL)
        if not match:
            return ""

    json_str = match.group(1).strip()

    try:
        parsed = json.loads(json_str)
        if isinstance(parsed, dict):
            args = parsed.get("arguments", {})
            if isinstance(args, dict):
                return args.get("query", "")
            elif isinstance(args, str):
                # Sometimes arguments might be a JSON string itself
                try:
                    args_parsed = json.loads(args)
                    return args_parsed.get("query", "")
                except (json.JSONDecodeError, AttributeError):
                    return args
    except json.JSONDecodeError:
        # Try to extract query from malformed JSON using regex
        query_match = re.search(r'"query"\s*:\s*"((?:[^"\\]|\\.)*)"', json_str)
        if query_match:
            return query_match.group(1).replace('\\"', '"').replace("\\n", "\n")

    return ""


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
    """Load model directly (merged models only)."""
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


def generate_response(
    model,
    tokenizer,
    device,
    question: str,
    system_prompt: str,
    max_new_tokens: int = 512,
) -> tuple[str, float]:
    """Generate response from a question.

    For tool-calling eval, we only need the model's first response
    (the <tool_call> with the Cypher). We don't simulate the full
    multi-turn (tool_response -> final answer).

    max_new_tokens=512 is enough for a single <tool_call> with Cypher.
    """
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
        description="Evaluate v7 tool-calling model inference"
    )
    parser.add_argument("--model", required=True, help="Local model path (merged)")
    parser.add_argument("--tag", required=True, help="Short name for this run")
    parser.add_argument("--gpu", type=int, default=0)
    parser.add_argument("--max-samples", type=int, default=None)
    parser.add_argument(
        "--test-file", default=None, help="Override test JSONL file path"
    )
    args = parser.parse_args()

    print(f"\n{'=' * 60}")
    print(f"Eval: {args.tag} (format=toolcall)")
    print(f"{'=' * 60}")

    test_jsonl = args.test_file or TEST_V7_JSONL

    # Load test data
    pairs = load_test_pairs(test_jsonl)
    if args.max_samples:
        pairs = pairs[: args.max_samples]
    print(f"Test pairs: {len(pairs)} (from {test_jsonl})")

    # Load model
    model, tokenizer, device = load_model(args.model, args.gpu)

    # Run inference
    results = []
    latencies = []
    n_tool_call_valid = 0  # Produced a parseable <tool_call>
    n_valid_cypher = 0  # Extracted Cypher passes syntax check
    n_exact = 0
    n_fuzzy = 0
    n_neo4j_ok = 0

    for i, pair in enumerate(pairs):
        response, latency = generate_response(
            model, tokenizer, device, pair["question"], SYSTEM_PROMPT_V7
        )
        latencies.append(latency)

        # Parse tool_call from model output
        cypher = parse_tool_call_cypher(response)
        tool_call_valid = bool(cypher)
        if tool_call_valid:
            n_tool_call_valid += 1

        # Cypher quality metrics
        valid = is_valid_cypher(cypher) if cypher else False
        if valid:
            n_valid_cypher += 1

        exact = False
        fuzzy = False
        if cypher and pair["expected_cypher"]:
            exact = normalize_cypher(cypher) == normalize_cypher(
                pair["expected_cypher"]
            )
            fuzzy = normalize_cypher_relaxed(cypher) == normalize_cypher_relaxed(
                pair["expected_cypher"]
            )

        if exact:
            n_exact += 1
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
                else (
                    "OK"
                    if neo4j_ok
                    else (
                        "VALID"
                        if valid
                        else ("PARSE" if not tool_call_valid else "FAIL")
                    )
                )
            )
        )
        print(
            f"  [{status:5s}] {i + 1:3d}/{len(pairs)} "
            f"({latency:.1f}s) {pair['question'][:55]}..."
        )

        results.append(
            {
                "question": pair["question"],
                "expected_cypher": pair["expected_cypher"],
                "generated_cypher": cypher,
                "raw_response": response,
                "tool_call_valid": tool_call_valid,
                "valid_cypher": valid,
                "exact_match": exact,
                "fuzzy_match": fuzzy,
                "neo4j_ok": neo4j_ok,
                "neo4j_error": neo4j_err,
                "neo4j_rows": neo4j_rows,
                "latency_s": round(latency, 3),
            }
        )

    # Summary
    n = len(pairs)
    summary = {
        "tag": args.tag,
        "model": args.model,
        "format": "toolcall",
        "n_samples": n,
        "tool_call_valid_pct": round(100 * n_tool_call_valid / n, 1),
        "cypher_valid_pct": round(100 * n_valid_cypher / n, 1),
        "exact_match_pct": round(100 * n_exact / n, 1),
        "fuzzy_match_pct": round(100 * n_fuzzy / n, 1),
        "neo4j_ok_pct": round(100 * n_neo4j_ok / n, 1),
        "latency_p50_s": round(statistics.median(latencies), 2),
        "latency_p95_s": round(sorted(latencies)[int(0.95 * len(latencies))], 2),
        "latency_mean_s": round(statistics.mean(latencies), 2),
    }

    print(f"\n{'=' * 60}")
    print(f"Results: {args.tag}")
    print(f"{'=' * 60}")
    for k, v in summary.items():
        print(f"  {k:22s}: {v}")

    # Save
    out_path = os.path.join(RESULTS_DIR, f"{args.tag}.json")
    with open(out_path, "w") as f:
        json.dump(
            {"summary": summary, "details": results},
            f,
            ensure_ascii=False,
            indent=2,
        )
    print(f"\nSaved: {out_path}")

    # Free GPU
    del model
    torch.cuda.empty_cache()
    print("GPU memory freed.")


if __name__ == "__main__":
    main()
