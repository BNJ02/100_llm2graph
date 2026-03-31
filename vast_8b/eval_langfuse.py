#!/usr/bin/env python3
"""
Evaluation du modele G (Qwen3-8B v8 toolcall) via darwin_agent + Langfuse.

Lance chaque question du test set, trace dans Langfuse, mesure les metriques.
Appelle darwin_agent.ask() directement (pas besoin de FastAPI).

Usage:
    python eval_langfuse.py --tag eval_G_qwen3_8b_v8
    python eval_langfuse.py --tag eval_G_qwen3_8b_v8 --max-samples 10
"""

import argparse
import json
import os
import re
import sys
import time
import statistics
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from darwin_agent import ask as agent_ask

# Langfuse (optional)
try:
    from langfuse import Langfuse

    HAS_LANGFUSE = bool(os.environ.get("LANGFUSE_PUBLIC_KEY"))
except ImportError:
    HAS_LANGFUSE = False

# --- Config ---
TEST_FILE = os.environ.get(
    "TEST_FILE",
    "/srv/engie_ext/100_llm2graph/00_data/sft_test_v8_toolcall.jsonl",
)
NEO4J_URI = os.environ.get("NEO4J_URI", "bolt://192.168.80.211:7687")
NEO4J_USER = os.environ.get("NEO4J_USER", "neo4j")
NEO4J_PASS = os.environ.get("NEO4J_PASSWORD", "darwin2026")


def load_test_pairs(path: str) -> list[dict]:
    """Load test pairs. Extract expected cypher and final answer."""
    pairs = []
    with open(path) as f:
        for line in f:
            d = json.loads(line)
            msgs = d["messages"]
            question = msgs[1]["content"]

            # Extract expected cypher from first tool_call
            expected_cypher = ""
            for m in msgs:
                if m["role"] == "assistant" and "<tool_call>" in m["content"]:
                    match = re.search(r'"query":\s*"(.*?)"', m["content"], re.DOTALL)
                    if match:
                        expected_cypher = match.group(1).replace("\\n", "\n")
                    break

            # Extract expected final answer (last assistant without tool_call)
            expected_answer = ""
            for m in reversed(msgs):
                if m["role"] == "assistant" and "<tool_call>" not in m["content"]:
                    expected_answer = m["content"]
                    break

            pairs.append(
                {
                    "question": question,
                    "expected_cypher": expected_cypher,
                    "expected_answer": expected_answer,
                }
            )
    return pairs


def normalize_cypher(query: str) -> str:
    """Normalize for comparison."""
    return re.sub(r"\s+", " ", query.strip().upper())


def normalize_cypher_relaxed(query: str) -> str:
    """Relaxed: ignore aliases, variable names, IN-clause order."""
    q = query.strip().rstrip(";").strip()
    q = re.sub(r"\s+AS\s+\w+", "", q, flags=re.IGNORECASE)
    q = re.sub(r"\((\w+)(:\w+)", r"(\2", q)

    def sort_in(m):
        items = re.findall(r'"([^"]*)"', m.group(1))
        if items:
            items.sort()
            return "IN [" + ", ".join('"' + i + '"' for i in items) + "]"
        return m.group(0)

    q = re.sub(r"IN\s*\[([^\]]+)\]", sort_in, q, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", q).upper()


def validate_on_neo4j(query: str) -> tuple[bool, int]:
    """Execute query on Neo4j, return (success, row_count)."""
    try:
        from neo4j import GraphDatabase

        driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASS))
        with driver.session() as session:
            result = session.run(query)
            rows = len([dict(r) for r in result])
        driver.close()
        return True, rows
    except Exception:
        return False, 0


def ask_agent(api_url: str, question: str) -> dict:
    """Call FastAPI agent."""
    resp = requests.post(
        f"{api_url}/ask",
        json={"question": question},
        timeout=120,
    )
    resp.raise_for_status()
    return resp.json()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--api-url", required=True, help="FastAPI agent URL")
    parser.add_argument("--test-file", default=TEST_FILE)
    parser.add_argument("--max-samples", type=int, default=None)
    parser.add_argument("--tag", default="eval_G_qwen3_8b_v8")
    args = parser.parse_args()

    pairs = load_test_pairs(args.test_file)
    if args.max_samples:
        pairs = pairs[: args.max_samples]

    print(f"Eval: {args.tag} | {len(pairs)} test pairs | API: {args.api_url}")

    # Langfuse
    langfuse = Langfuse() if HAS_LANGFUSE else None
    if langfuse:
        print("Langfuse tracing enabled")

    results = []
    latencies = []
    n_exact = 0
    n_fuzzy = 0
    n_neo4j_ok = 0
    n_has_answer = 0
    n_tool_calls_total = 0

    for i, pair in enumerate(pairs):
        t0 = time.time()

        # Langfuse trace
        trace = None
        if langfuse:
            trace = langfuse.trace(
                name="eval_question",
                input={"question": pair["question"]},
                metadata={"tag": args.tag, "index": i},
            )

        try:
            data = ask_agent(args.api_url, pair["question"])
            latency = time.time() - t0
            latencies.append(latency)

            answer = data.get("answer", "")
            cypher_queries = data.get("cypher_queries", [])
            n_iterations = data.get("n_iterations", 0)
            tool_calls = data.get("tool_calls", [])
            n_tool_calls_total += len(tool_calls)

            if answer:
                n_has_answer += 1

            # Compare cypher
            gen_cypher = cypher_queries[0] if cypher_queries else ""
            exact = normalize_cypher(gen_cypher) == normalize_cypher(pair["expected_cypher"])
            fuzzy = normalize_cypher_relaxed(gen_cypher) == normalize_cypher_relaxed(
                pair["expected_cypher"]
            )
            if exact:
                n_exact += 1
            if fuzzy:
                n_fuzzy += 1

            # Validate on Neo4j
            neo4j_ok = False
            if gen_cypher:
                neo4j_ok, _ = validate_on_neo4j(gen_cypher)
                if neo4j_ok:
                    n_neo4j_ok += 1

            status = "EXACT" if exact else ("FUZZY" if fuzzy else ("OK" if neo4j_ok else "FAIL"))
            print(
                f"  [{status:5s}] {i + 1:3d}/{len(pairs)} "
                f"({latency:.1f}s, {len(tool_calls)} calls) "
                f"{pair['question'][:55]}"
            )

            # Langfuse scoring
            if trace:
                trace.update(
                    output={"answer": answer, "cypher": gen_cypher},
                )
                trace.score(name="exact_match", value=1.0 if exact else 0.0)
                trace.score(name="fuzzy_match", value=1.0 if fuzzy else 0.0)
                trace.score(name="neo4j_ok", value=1.0 if neo4j_ok else 0.0)
                trace.score(name="has_answer", value=1.0 if answer else 0.0)
                trace.score(name="latency_s", value=latency)
                trace.score(name="n_tool_calls", value=float(len(tool_calls)))
                for tc in tool_calls:
                    trace.span(
                        name=f"tool:{tc.get('name', 'unknown')}",
                        input=tc.get("args", {}),
                        output=tc.get("result", "")[:500],
                    )

            results.append(
                {
                    "question": pair["question"],
                    "expected_cypher": pair["expected_cypher"],
                    "generated_cypher": gen_cypher,
                    "answer": answer,
                    "exact": exact,
                    "fuzzy": fuzzy,
                    "neo4j_ok": neo4j_ok,
                    "n_tool_calls": len(tool_calls),
                    "latency_s": round(latency, 2),
                }
            )

        except Exception as e:
            print(f"  [ERROR] {i + 1:3d}/{len(pairs)} {e}")
            latencies.append(time.time() - t0)
            results.append(
                {
                    "question": pair["question"],
                    "error": str(e),
                }
            )

    # Summary
    n = len(pairs)
    n_ok = len([r for r in results if "error" not in r])
    summary = {
        "tag": args.tag,
        "n_samples": n,
        "n_success": n_ok,
        "exact_match_pct": round(100 * n_exact / n, 1) if n else 0,
        "fuzzy_match_pct": round(100 * n_fuzzy / n, 1) if n else 0,
        "neo4j_ok_pct": round(100 * n_neo4j_ok / n, 1) if n else 0,
        "has_answer_pct": round(100 * n_has_answer / n, 1) if n else 0,
        "avg_tool_calls": round(n_tool_calls_total / n_ok, 2) if n_ok else 0,
        "latency_p50_s": round(statistics.median(latencies), 2) if latencies else 0,
        "latency_p95_s": (
            round(sorted(latencies)[int(0.95 * len(latencies))], 2) if latencies else 0
        ),
    }

    print(f"\n{'=' * 60}")
    print(f"Results: {args.tag}")
    print(f"{'=' * 60}")
    for k, v in summary.items():
        print(f"  {k:20s}: {v}")

    # Save
    out_path = f"/tmp/eval_{args.tag}.json"
    with open(out_path, "w") as f:
        json.dump({"summary": summary, "details": results}, f, ensure_ascii=False, indent=2)
    print(f"\nSaved: {out_path}")

    if langfuse:
        langfuse.flush()
        print("Langfuse traces flushed")


if __name__ == "__main__":
    main()
