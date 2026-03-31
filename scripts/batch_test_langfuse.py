#!/usr/bin/env python3
"""Batch test: send N questions to agent API, log to Langfuse, save results."""

import json
import requests
import sys
import time
from datetime import datetime, timezone

AGENT_URL = "http://localhost:8200/ask"
LANGFUSE_HOST = "http://127.0.0.1:3001"
LANGFUSE_PK = "pk-lf-darwin-2026"
LANGFUSE_SK = "sk-lf-darwin-2026"
TEST_FILE = "/srv/engie_ext/100_llm2graph/00_data/sft_test_v7_toolcall.jsonl"
N = int(sys.argv[1]) if len(sys.argv) > 1 else 80
MODEL_TAG = sys.argv[2] if len(sys.argv) > 2 else "G_v7_baseline"
SESSION_ID = f"{MODEL_TAG}_{datetime.now().strftime('%H%M%S')}"

# Load questions + expected cypher
examples = []
with open(TEST_FILE) as f:
    for line in f:
        ex = json.loads(line)
        msgs = ex["messages"]
        question = None
        expected_cypher = None
        for m in msgs:
            if m["role"] == "user" and "tool_response" not in m["content"][:20]:
                question = m["content"]
            if m["role"] == "assistant" and "tool_call" in m["content"]:
                try:
                    tc_raw = m["content"]
                    tc_json = tc_raw.split('{"name"')[1]
                    tc_json = '{"name"' + tc_json.split("</tool_call>")[0]
                    parsed = json.loads(tc_json)
                    if parsed.get("name") == "execute_cypher":
                        expected_cypher = parsed["arguments"]["query"]
                except Exception:
                    pass
        if question:
            examples.append(
                {
                    "question": question,
                    "expected_cypher": expected_cypher,
                }
            )

examples = examples[:N]
print(f"Running {len(examples)} questions with model tag: {MODEL_TAG}")
print(f"Session: {SESSION_ID}")
print()

results = []
for i, ex in enumerate(examples):
    q = ex["question"]
    t0 = time.time()
    try:
        resp = requests.post(AGENT_URL, json={"question": q}, timeout=120)
        data = resp.json()
        elapsed = int((time.time() - t0) * 1000)

        actual_cypher = ""
        if data.get("cypher_queries"):
            actual_cypher = data["cypher_queries"][0]

        expected = (ex["expected_cypher"] or "").strip().rstrip(";")
        actual = actual_cypher.strip().rstrip(";")
        exact = actual == expected if expected else False

        has_error = (
            "error" in data["answer"].lower() or "erreur" in data["answer"].lower()
        )

        result = {
            "i": i,
            "question": q,
            "answer": data["answer"],
            "cypher": actual_cypher,
            "expected_cypher": ex["expected_cypher"],
            "exact_match": exact,
            "n_tool_calls": len(data.get("tool_calls", [])),
            "tool_names": [tc["name"] for tc in data.get("tool_calls", [])],
            "latency_ms": data.get("latency_ms", elapsed),
            "n_iterations": data.get("n_iterations", 0),
            "error": has_error,
        }
        results.append(result)

        status = "OK " if exact else "MISS"
        if has_error:
            status = "ERR"
        print(
            f"  [{i + 1:3d}/{len(examples)}] {status}  "
            f"{result['latency_ms']:5d}ms  {q[:60]}"
        )

    except Exception as e:
        print(f"  [{i + 1:3d}/{len(examples)}] FAIL  {q[:60]}  -> {e}")
        results.append(
            {
                "i": i,
                "question": q,
                "error": True,
                "exact_match": False,
            }
        )

# Stats
n = len(results)
exact_count = sum(1 for r in results if r.get("exact_match"))
error_count = sum(1 for r in results if r.get("error"))
avg_lat = sum(r.get("latency_ms", 0) for r in results) / max(n, 1)

print(f"\n{'=' * 60}")
print(f"RESULTS: {MODEL_TAG} ({n} questions)")
print(f"  Exact match:  {exact_count}/{n} = {100 * exact_count / n:.1f}%")
print(f"  Errors:       {error_count}/{n} = {100 * error_count / n:.1f}%")
print(f"  Avg latency:  {avg_lat:.0f}ms")
print(f"{'=' * 60}")

# Save results
out_file = f"/srv/engie_ext/100_llm2graph/00_data/eval_results/agent_{MODEL_TAG}.json"
with open(out_file, "w") as f:
    json.dump(
        {
            "model": MODEL_TAG,
            "session": SESSION_ID,
            "n": n,
            "exact_match_pct": round(100 * exact_count / n, 1),
            "error_pct": round(100 * error_count / n, 1),
            "avg_latency_ms": round(avg_lat),
            "results": results,
        },
        f,
        indent=2,
        ensure_ascii=False,
    )
print(f"Saved to {out_file}")
