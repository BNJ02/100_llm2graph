#!/usr/bin/env python3
"""Benchmark the vast_8b agent with historical Darwin metrics.

Outputs the same core metrics as the older v2 benchmark:
  - cypher_valid_pct
  - exact_match_pct
  - neo4j_ok_pct
  - latency_p50_s

Works with either v2 Cypher-only test files or v7/v8 tool-calling datasets.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import statistics
import time

import requests

TEST_FILE = os.environ.get(
    "TEST_FILE",
    "/home/dataia25/projet/100_llm2graph/00_data/sft_test_v2.jsonl",
)
NEO4J_URI = os.environ.get("NEO4J_URI", "bolt://192.168.80.211:7687")
NEO4J_USER = os.environ.get("NEO4J_USER", "neo4j")
NEO4J_PASS = os.environ.get("NEO4J_PASSWORD", "darwin2026")


def load_test_pairs(path: str) -> list[dict]:
    """Load pairs from either Cypher-only or tool-calling datasets."""
    pairs: list[dict] = []
    with open(path) as handle:
        for line in handle:
            row = json.loads(line)
            messages = row["messages"]
            question = messages[1]["content"]

            expected_cypher = ""
            for message in messages:
                if message["role"] != "assistant":
                    continue
                content = message["content"].strip()
                if "<tool_call>" in content:
                    match = re.search(
                        r"<tool_call>\s*(\{.*?\})\s*</tool_call>",
                        content,
                        re.DOTALL,
                    )
                    if match:
                        try:
                            payload = json.loads(match.group(1))
                            expected_cypher = payload.get("arguments", {}).get("query", "")
                            break
                        except json.JSONDecodeError:
                            query_match = re.search(
                                r'"query"\s*:\s*"((?:[^"\\]|\\.)*)"',
                                content,
                                re.DOTALL,
                            )
                            if query_match:
                                expected_cypher = (
                                    query_match.group(1)
                                    .replace("\\n", "\n")
                                    .replace('\\"', '"')
                                )
                                break
                elif content.upper().startswith(("MATCH", "CALL", "WITH", "RETURN", "UNWIND")):
                    expected_cypher = content
                    break

            pairs.append(
                {
                    "question": question,
                    "expected_cypher": expected_cypher,
                }
            )
    return pairs


def normalize_cypher(query: str) -> str:
    return re.sub(r"\s+", " ", query.strip().upper())


def normalize_cypher_relaxed(query: str) -> str:
    query = query.strip().rstrip(";").strip()
    query = re.sub(r"\s+AS\s+\w+", "", query, flags=re.IGNORECASE)
    query = re.sub(r"\((\w+)(:\w+)", r"(\2", query)

    def sort_in(match: re.Match[str]) -> str:
        items = re.findall(r'"([^"]*)"', match.group(1))
        if not items:
            return match.group(0)
        items.sort()
        return "IN [" + ", ".join(f'\"{item}\"' for item in items) + "]"

    query = re.sub(r"IN\s*\[([^\]]+)\]", sort_in, query, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", query).upper()


def is_valid_cypher(query: str) -> bool:
    upper_query = query.strip().upper()
    if not upper_query:
        return False
    if not re.match(r"^\s*(MATCH|CALL|CREATE|MERGE|WITH|RETURN|UNWIND)", upper_query):
        return False
    if "RETURN" not in upper_query:
        return False
    return True


def validate_on_neo4j(query: str) -> tuple[bool, int]:
    try:
        from neo4j import GraphDatabase

        driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASS))
        with driver.session() as session:
            result = session.run(query)
            rows = len([dict(record) for record in result])
        driver.close()
        return True, rows
    except Exception:
        return False, 0


def ask_agent(api_url: str, question: str) -> dict:
    response = requests.post(
        f"{api_url}/ask",
        json={"question": question},
        timeout=300,
    )
    response.raise_for_status()
    return response.json()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--api-url", required=True, help="FastAPI agent URL")
    parser.add_argument("--test-file", default=TEST_FILE)
    parser.add_argument("--max-samples", type=int, default=None)
    parser.add_argument("--tag", default="vast8b_benchmark")
    args = parser.parse_args()

    pairs = load_test_pairs(args.test_file)
    if args.max_samples:
        pairs = pairs[: args.max_samples]

    print(f"Eval: {args.tag} | {len(pairs)} test pairs | API: {args.api_url}")

    results: list[dict] = []
    latencies: list[float] = []
    n_exact = 0
    n_fuzzy = 0
    n_valid = 0
    n_neo4j_ok = 0
    n_has_answer = 0
    n_tool_calls_total = 0

    for index, pair in enumerate(pairs, start=1):
        start = time.time()
        try:
            data = ask_agent(args.api_url, pair["question"])
            latency = time.time() - start
            latencies.append(latency)

            answer = data.get("answer", "")
            cypher_queries = data.get("cypher_queries", [])
            tool_calls = data.get("tool_calls", [])
            generated_cypher = cypher_queries[0] if cypher_queries else ""
            n_tool_calls_total += len(tool_calls)

            if answer:
                n_has_answer += 1

            valid = is_valid_cypher(generated_cypher)
            if valid:
                n_valid += 1

            exact = normalize_cypher(generated_cypher) == normalize_cypher(pair["expected_cypher"])
            fuzzy = (
                normalize_cypher_relaxed(generated_cypher)
                == normalize_cypher_relaxed(pair["expected_cypher"])
            )
            if exact:
                n_exact += 1
            if fuzzy:
                n_fuzzy += 1

            neo4j_ok = False
            if generated_cypher:
                neo4j_ok, _ = validate_on_neo4j(generated_cypher)
                if neo4j_ok:
                    n_neo4j_ok += 1

            status = "EXACT" if exact else ("FUZZY" if fuzzy else ("OK" if neo4j_ok else "FAIL"))
            print(
                f"  [{status:5s}] {index:3d}/{len(pairs)} ({latency:.1f}s, {len(tool_calls)} calls) "
                f"{pair['question'][:55]}"
            )

            results.append(
                {
                    "question": pair["question"],
                    "expected_cypher": pair["expected_cypher"],
                    "generated_cypher": generated_cypher,
                    "cypher_valid": valid,
                    "exact": exact,
                    "fuzzy": fuzzy,
                    "neo4j_ok": neo4j_ok,
                    "n_tool_calls": len(tool_calls),
                    "latency_s": round(latency, 2),
                }
            )
        except Exception as exc:
            latency = time.time() - start
            latencies.append(latency)
            print(f"  [ERROR] {index:3d}/{len(pairs)} {exc}")
            results.append({"question": pair["question"], "error": str(exc)})

    n = len(pairs)
    n_success = sum(1 for result in results if "error" not in result)
    summary = {
        "tag": args.tag,
        "n_samples": n,
        "n_success": n_success,
        "cypher_valid_pct": round(100 * n_valid / n, 1) if n else 0,
        "exact_match_pct": round(100 * n_exact / n, 1) if n else 0,
        "fuzzy_match_pct": round(100 * n_fuzzy / n, 1) if n else 0,
        "neo4j_ok_pct": round(100 * n_neo4j_ok / n, 1) if n else 0,
        "has_answer_pct": round(100 * n_has_answer / n, 1) if n else 0,
        "avg_tool_calls": round(n_tool_calls_total / n_success, 2) if n_success else 0,
        "latency_p50_s": round(statistics.median(latencies), 2) if latencies else 0,
        "latency_p95_s": round(sorted(latencies)[int(0.95 * len(latencies))], 2) if latencies else 0,
    }

    print(f"\n{'=' * 60}")
    print(f"Results: {args.tag}")
    print(f"{'=' * 60}")
    for key, value in summary.items():
        print(f"  {key:20s}: {value}")

    output_path = f"/tmp/eval_{args.tag}.json"
    with open(output_path, "w") as handle:
        json.dump({"summary": summary, "details": results}, handle, ensure_ascii=False, indent=2)
    print(f"\nSaved: {output_path}")


if __name__ == "__main__":
    main()