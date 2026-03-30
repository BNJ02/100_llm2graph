#!/usr/bin/env python3
"""
Zero-shot and fine-tuned inference evaluation on the test set (v3 - Farm-aware).

Supports two context modes:
  --context minimal : system prompt with Farm schema (from training data)
  --context rich    : full taxonomy (EntityTypes, DarwinClasses, schema mapping,
                      Farm stats) + few-shot examples injected in the system prompt

Usage:
  # Zero-shot baselines with Farm-aware system prompt
  python eval_inference_v3.py --model Qwen/Qwen2.5-1.5B-Instruct --tag baseline_1.5B_v2 --gpu 0
  python eval_inference_v3.py --model Qwen/Qwen2.5-7B-Instruct --tag baseline_7B_v2 --gpu 0

  # Zero-shot WITH full context (fair comparison vs fine-tuning)
  python eval_inference_v3.py --model Qwen/Qwen2.5-1.5B-Instruct --tag baseline_ctx_1.5B_v2 --gpu 0 --context rich
  python eval_inference_v3.py --model Qwen/Qwen2.5-7B-Instruct --tag baseline_ctx_7B_v2 --gpu 0 --context rich

  # Fine-tuned models v2
  python eval_inference_v3.py --model /srv/engie_ext/92-models-gp/darwin_text2cypher_A_qwen25_15b_full_v2 --tag ft_A_1.5B_v2 --gpu 0
  python eval_inference_v3.py --model Qwen/Qwen2.5-7B-Instruct --adapter /srv/engie_ext/92-models-gp/darwin_text2cypher_B_qwen25_7b_lora_v2 --tag ft_B_7B_v2 --gpu 0
  python eval_inference_v3.py --model Qwen/Qwen2.5-14B-Instruct --adapter /srv/engie_ext/92-models-gp/darwin_text2cypher_C_qwen25_14b_qlora_v2 --tag ft_C_14B_v2 --gpu 0 --load-4bit

  # Other models with context (4-bit for large ones)
  python eval_inference_v3.py --model Qwen/Qwen2.5-Coder-14B-Instruct --tag coder_ctx_14B --gpu 0 --load-4bit --context rich
"""

import argparse
import json
import os
import re
import time
import statistics
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

# ── Config ──────────────────────────────────────────────────
TEST_JSONL = "/srv/engie_ext/100_llm2graph/00_data/sft_test_v2.jsonl"
RESULTS_DIR = "/srv/engie_ext/100_llm2graph/00_data/eval_results"
Path(RESULTS_DIR).mkdir(exist_ok=True)

HF_CACHE = os.environ.get("HF_HOME", "/srv/engie_ext/92-models-gp/hf_cache")

NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASS = "darwin2026"

# ── System Prompts ──────────────────────────────────────────

# Minimal prompt: matches the training data system prompt (Farm-aware)
SYSTEM_PROMPT_MINIMAL = (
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


FEW_SHOT_EXAMPLES = """
Voici quelques exemples de questions et requetes Cypher attendues :

Q: Quels capteurs de temperature sont disponibles sur une eolienne ?
MATCH (e:EntityType {name: "WIND_TURBINE"})-[:HAS_CLASS]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType {name: "temperature"})
RETURN d.name AS capteur
ORDER BY d.name;

Q: Sur quels equipements trouve-t-on la mesure ActivePower ?
MATCH (e:EntityType)-[:HAS_CLASS]->(d:DarwinClass {name: "ActivePower"})
RETURN e.name AS equipement
ORDER BY e.name;

Q: Combien de capteurs a un onduleur ?
MATCH (e:EntityType {name: "INVERTER"})-[:HAS_CLASS]->(d:DarwinClass)
RETURN count(d) AS nombre_capteurs;

Q: Combien de fermes eoliennes y a-t-il ?
MATCH (f:Farm {technology: "WIND"})
RETURN count(f) AS nombre_fermes;

Q: Quelles mesures sont disponibles sur la ferme WIF_CAPLA ?
MATCH (f:Farm {name: "WIF_CAPLA"})-[:HAS_TAG]->(d:DarwinClass)
RETURN d.name AS mesure, d.signal_type AS type
ORDER BY d.name;

Q: Quels equipements mesurent de la puissance reactive ?
MATCH (e:EntityType)-[:HAS_CLASS]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType {name: "power_reactive"})
RETURN DISTINCT e.name AS equipement
ORDER BY e.name;
"""


def build_rich_system_prompt() -> str:
    """Build a system prompt with the full Darwin taxonomy + Farm stats."""
    from neo4j import GraphDatabase

    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASS))

    with driver.session() as s:
        # Get all EntityTypes
        r = s.run("MATCH (e:EntityType) RETURN e.name ORDER BY e.name")
        entity_types = [rec["e.name"] for rec in r]

        # Get all SignalTypes
        r2 = s.run("MATCH (s:SignalType) RETURN s.name ORDER BY s.name")
        signal_types = [rec["s.name"] for rec in r2]

        # Get full schema: EntityType -> [DarwinClass names]
        r3 = s.run(
            "MATCH (e:EntityType)-[:HAS_CLASS]->(d:DarwinClass) "
            "RETURN e.name AS et, collect(DISTINCT d.name) AS classes "
            "ORDER BY e.name"
        )
        schema_lines = []
        for rec in r3:
            classes_str = ", ".join(sorted(rec["classes"]))
            schema_lines.append(f"  {rec['et']}: {classes_str}")

        # Get Farm stats by technology
        r4 = s.run(
            "MATCH (f:Farm) "
            "RETURN f.technology AS tech, count(f) AS cnt "
            "ORDER BY cnt DESC"
        )
        farm_stats = [(rec["tech"], rec["cnt"]) for rec in r4]

        # Get a sample of Farm names per technology (first 10)
        r5 = s.run(
            "MATCH (f:Farm) "
            "WITH f.technology AS tech, collect(f.name) AS names "
            "RETURN tech, names[..10] AS sample_names "
            "ORDER BY tech"
        )
        farm_samples = {rec["tech"]: rec["sample_names"] for rec in r5}

    driver.close()

    farm_info_lines = []
    for tech, cnt in farm_stats:
        samples = farm_samples.get(tech, [])
        farm_info_lines.append(
            f"  {tech}: {cnt} fermes (ex: {', '.join(samples[:5])})"
        )

    prompt = (
        "Tu es un assistant expert en taxonomie SCADA Darwin pour les energies "
        "renouvelables. Tu traduis les questions en langage naturel en requetes "
        "Cypher sur un graphe Neo4j.\n\n"
        "Schema du graphe :\n"
        "(:Farm {name, technology, n_tags, n_classes}) -[:HAS_TAG {n_tags}]-> "
        "(:DarwinClass {name, signal_type, family})\n"
        "(:EntityType {name}) -[:HAS_CLASS {signal_type}]-> (:DarwinClass)\n"
        "(:DarwinClass) -[:IS_TYPE]-> (:SignalType {name})\n"
        "(:DarwinClass) -[:EQUIVALENT {reason}]-> (:DarwinClass)\n\n"
        "=== FERMES PAR TECHNOLOGIE ===\n"
        + "\n".join(farm_info_lines)
        + "\n  Prefixes: WIF_=eolien, SOF_=solaire, GPH_=hydro, BAF_=batterie.\n\n"
        f"=== LISTE COMPLETE DES {len(entity_types)} EntityTypes ===\n"
        f"{', '.join(entity_types)}\n\n"
        f"=== LISTE DES {len(signal_types)} SignalTypes ===\n"
        f"{', '.join(signal_types)}\n\n"
        "=== SCHEMA COMPLET : EntityType -> DarwinClasses ===\n"
        + "\n".join(schema_lines)
        + "\n\n"
        "Les noms d'EntityType sont en UPPER_SNAKE_CASE anglais. "
        "Les noms de DarwinClass sont en CamelCase anglais.\n\n"
        + FEW_SHOT_EXAMPLES
        + "\n"
        "Reponds UNIQUEMENT avec la requete Cypher, sans explication."
    )
    return prompt


def load_test_pairs(path: str) -> list[dict]:
    """Load test pairs from JSONL."""
    pairs = []
    with open(path) as f:
        for line in f:
            d = json.loads(line)
            pairs.append(
                {
                    "question": d["messages"][1]["content"],
                    "expected_cypher": d["messages"][2]["content"].strip(),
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
    """Normalize for exact-match comparison."""
    return re.sub(r"\s+", " ", query.strip().upper())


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


def load_model(
    model_id: str, adapter_path: str = None, gpu: int = 0, load_4bit: bool = False
):
    """Load model (optionally with adapter and/or 4-bit quantization)."""
    device = f"cuda:{gpu}"
    print(f"Loading model: {model_id}")
    if adapter_path:
        print(f"  + adapter: {adapter_path}")
    if load_4bit:
        print(f"  + 4-bit quantization")

    tok_source = adapter_path or model_id
    tokenizer = AutoTokenizer.from_pretrained(
        tok_source,
        cache_dir=HF_CACHE,
        trust_remote_code=True,
    )
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    load_kwargs = {
        "cache_dir": HF_CACHE,
        "trust_remote_code": True,
        "torch_dtype": torch.float16,
    }

    if load_4bit:
        bnb_config = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.float16,
            bnb_4bit_use_double_quant=True,
        )
        load_kwargs["quantization_config"] = bnb_config
        load_kwargs["device_map"] = {"": gpu}
    else:
        load_kwargs["device_map"] = {"": gpu}

    if adapter_path and adapter_path != model_id:
        model = AutoModelForCausalLM.from_pretrained(model_id, **load_kwargs)
        from peft import PeftModel

        model = PeftModel.from_pretrained(model, adapter_path)
        model = model.merge_and_unload()
    else:
        model = AutoModelForCausalLM.from_pretrained(
            adapter_path or model_id, **load_kwargs
        )

    model.eval()
    n_params = sum(p.numel() for p in model.parameters()) / 1e9
    print(f"  Model loaded on {device}, {n_params:.1f}B params")
    return model, tokenizer, device


def clean_response(response: str) -> str:
    """Remove markdown fences and extra text from model response."""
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
    # Remove leading language tag if present
    if clean and clean.split("\n")[0].strip().lower() in ("sql", "cypher"):
        clean = "\n".join(clean.split("\n")[1:]).strip()
    return clean


def generate_cypher(
    model,
    tokenizer,
    device,
    question: str,
    system_prompt: str,
    max_new_tokens: int = 512,
) -> tuple:
    """Generate Cypher from a question."""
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
        description="Evaluate model inference on test set (v3 - Farm-aware)"
    )
    parser.add_argument(
        "--model", required=True, help="HuggingFace model ID or local path"
    )
    parser.add_argument("--adapter", default=None, help="LoRA/QLoRA adapter path")
    parser.add_argument("--tag", required=True, help="Short name for this run")
    parser.add_argument("--gpu", type=int, default=0)
    parser.add_argument("--load-4bit", action="store_true")
    parser.add_argument(
        "--context",
        choices=["minimal", "rich"],
        default="minimal",
        help="Context mode: minimal (training prompt) or rich (full taxonomy + few-shot)",
    )
    parser.add_argument("--max-samples", type=int, default=None)
    args = parser.parse_args()

    print(f"\n{'=' * 60}")
    print(f"Eval: {args.tag} (context={args.context})")
    print(f"{'=' * 60}")

    # Build system prompt
    if args.context == "rich":
        print("Building rich system prompt with full taxonomy + farms...")
        system_prompt = build_rich_system_prompt()
        print(
            f"  System prompt: {len(system_prompt)} chars, "
            f"~{len(system_prompt) // 4} tokens"
        )
    else:
        system_prompt = SYSTEM_PROMPT_MINIMAL

    # Load test data
    pairs = load_test_pairs(TEST_JSONL)
    if args.max_samples:
        pairs = pairs[: args.max_samples]
    print(f"Test pairs: {len(pairs)}")

    # Load model
    model, tokenizer, device = load_model(
        args.model, args.adapter, args.gpu, args.load_4bit
    )

    # Run inference
    results = []
    latencies = []
    n_valid = 0
    n_exact = 0
    n_neo4j_ok = 0

    for i, pair in enumerate(pairs):
        response, latency = generate_cypher(
            model, tokenizer, device, pair["question"], system_prompt
        )
        latencies.append(latency)

        clean = clean_response(response)

        valid = is_valid_cypher(clean)
        if valid:
            n_valid += 1

        exact = normalize_cypher(clean) == normalize_cypher(pair["expected_cypher"])
        if exact:
            n_exact += 1

        neo4j_ok = False
        neo4j_err = ""
        neo4j_rows = 0
        if valid:
            neo4j_ok, neo4j_err, neo4j_rows = execute_on_neo4j(clean)
            if neo4j_ok:
                n_neo4j_ok += 1

        status = (
            "EXACT" if exact else ("OK" if neo4j_ok else ("VALID" if valid else "FAIL"))
        )
        print(
            f"  [{status:5s}] {i + 1:3d}/{len(pairs)} "
            f"({latency:.1f}s) {pair['question'][:55]}..."
        )

        results.append(
            {
                "question": pair["question"],
                "expected": pair["expected_cypher"],
                "generated": clean,
                "raw_response": response,
                "valid_cypher": valid,
                "exact_match": exact,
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
        "adapter": args.adapter,
        "context_mode": args.context,
        "n_samples": n,
        "cypher_valid_pct": round(100 * n_valid / n, 1),
        "exact_match_pct": round(100 * n_exact / n, 1),
        "neo4j_ok_pct": round(100 * n_neo4j_ok / n, 1),
        "latency_p50_s": round(statistics.median(latencies), 2),
        "latency_p95_s": round(sorted(latencies)[int(0.95 * len(latencies))], 2),
        "latency_mean_s": round(statistics.mean(latencies), 2),
    }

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
