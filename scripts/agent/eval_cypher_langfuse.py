#!/usr/bin/env python3
"""
Eval Cypher-only via vLLM + Langfuse v4.

Usage:
    uv run --no-project --with langfuse --with openai --with neo4j \
        python eval_cypher_langfuse.py --tag eval_G_qwen3_8b_v8_cypher
"""

import argparse
import json
import os
import re
import time
import statistics

from openai import OpenAI

try:
    from langfuse import Langfuse

    HAS_LANGFUSE = bool(os.environ.get("LANGFUSE_PUBLIC_KEY"))
except ImportError:
    HAS_LANGFUSE = False

VLLM_URL = os.environ.get("VLLM_BASE_URL", "http://localhost:8300/v1")
TEST_FILE = os.environ.get(
    "TEST_FILE",
    "/srv/engie_ext/100_llm2graph/00_data/sft_test_v8_toolcall.jsonl",
)


def load_test_pairs(path: str) -> list[dict]:
    pairs = []
    with open(path) as f:
        for line in f:
            d = json.loads(line)
            msgs = d["messages"]
            question = msgs[1]["content"]
            system_prompt = msgs[0]["content"]
            expected_cypher = ""
            expected_tool = ""
            for m in msgs:
                if m["role"] == "assistant" and "<tool_call>" in m["content"]:
                    tc_match = re.search(
                        r"<tool_call>\s*(\{.*?\})\s*</tool_call>", m["content"], re.DOTALL
                    )
                    if tc_match:
                        try:
                            tc = json.loads(tc_match.group(1))
                            expected_tool = tc.get("name", "")
                            expected_cypher = tc.get("arguments", {}).get("query", "")
                        except json.JSONDecodeError:
                            pass
                    break
            pairs.append({
                "question": question,
                "system_prompt": system_prompt,
                "expected_cypher": expected_cypher,
                "expected_tool": expected_tool,
            })
    return pairs


def normalize_cypher(q: str) -> str:
    return re.sub(r"\s+", " ", q.strip().upper())


def normalize_relaxed(q: str) -> str:
    q = q.strip().rstrip(";").strip()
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


def extract_tool_call(text: str) -> tuple[str, str]:
    tc_match = re.search(r"<tool_call>\s*(\{.*?\})\s*</tool_call>", text, re.DOTALL)
    if tc_match:
        try:
            tc = json.loads(tc_match.group(1))
            return tc.get("name", ""), tc.get("arguments", {}).get("query", "")
        except json.JSONDecodeError:
            pass
    return "", ""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--test-file", default=TEST_FILE)
    parser.add_argument("--max-samples", type=int, default=None)
    parser.add_argument("--tag", default="eval_G_qwen3_8b_v8_cypher")
    args = parser.parse_args()

    client = OpenAI(base_url=VLLM_URL, api_key="dummy")
    model = client.models.list().data[0].id
    print(f"Model: {model}")

    pairs = load_test_pairs(args.test_file)
    if args.max_samples:
        pairs = pairs[: args.max_samples]
    print(f"Eval: {args.tag} | {len(pairs)} pairs")

    langfuse = None
    if HAS_LANGFUSE:
        langfuse = Langfuse()
        print("Langfuse tracing ON")

    latencies = []
    n_exact = 0
    n_fuzzy = 0
    n_tool_ok = 0
    n_valid_json = 0
    results = []

    for i, pair in enumerate(pairs):
        t0 = time.time()
        try:
            resp = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": pair["system_prompt"]},
                    {"role": "user", "content": pair["question"]},
                ],
                temperature=0,
                max_tokens=1024,
            )
            raw = resp.choices[0].message.content or ""
            latency = time.time() - t0
            latencies.append(latency)

            gen_tool, gen_cypher = extract_tool_call(raw)
            tool_ok = gen_tool == pair["expected_tool"]
            if tool_ok:
                n_tool_ok += 1
            if gen_tool or gen_cypher:
                n_valid_json += 1

            exact = normalize_cypher(gen_cypher) == normalize_cypher(pair["expected_cypher"])
            fuzzy = normalize_relaxed(gen_cypher) == normalize_relaxed(pair["expected_cypher"])
            if exact:
                n_exact += 1
            if fuzzy:
                n_fuzzy += 1

            status = "EXACT" if exact else ("FUZZY" if fuzzy else "FAIL")
            print(f"  [{status:5s}] {i + 1:3d}/{len(pairs)} ({latency:.1f}s) {pair['question'][:60]}")

            # Langfuse v2: trace + score
            if langfuse:
                trace = langfuse.trace(
                    name="eval_cypher",
                    input={"question": pair["question"]},
                    output={"raw": raw[:500], "cypher": gen_cypher, "tool": gen_tool},
                    metadata={"tag": args.tag, "index": i, "model": model},
                )
                trace.score(name="exact_match", value=1.0 if exact else 0.0)
                trace.score(name="fuzzy_match", value=1.0 if fuzzy else 0.0)
                trace.score(name="correct_tool", value=1.0 if tool_ok else 0.0)
                trace.score(name="valid_toolcall", value=1.0 if gen_tool else 0.0)
                trace.score(name="latency_s", value=latency)

            results.append({
                "question": pair["question"],
                "expected_cypher": pair["expected_cypher"],
                "generated_cypher": gen_cypher,
                "expected_tool": pair["expected_tool"],
                "generated_tool": gen_tool,
                "exact": exact,
                "fuzzy": fuzzy,
                "tool_ok": tool_ok,
                "latency_s": round(latency, 2),
            })
        except Exception as e:
            print(f"  [ERROR] {i + 1:3d}/{len(pairs)} {e}")
            results.append({"question": pair["question"], "error": str(e)})

    n = len(pairs)
    summary = {
        "tag": args.tag,
        "model": model,
        "n_samples": n,
        "exact_match_pct": round(100 * n_exact / n, 1) if n else 0,
        "fuzzy_match_pct": round(100 * n_fuzzy / n, 1) if n else 0,
        "correct_tool_pct": round(100 * n_tool_ok / n, 1) if n else 0,
        "valid_toolcall_pct": round(100 * n_valid_json / n, 1) if n else 0,
        "latency_p50_s": round(statistics.median(latencies), 2) if latencies else 0,
        "latency_p95_s": round(sorted(latencies)[int(0.95 * len(latencies))], 2) if latencies else 0,
    }

    print(f"\n{'=' * 60}")
    for k, v in summary.items():
        print(f"  {k:20s}: {v}")

    out_path = f"/tmp/eval_{args.tag}.json"
    with open(out_path, "w") as f:
        json.dump({"summary": summary, "details": results}, f, ensure_ascii=False, indent=2)
    print(f"\nSaved: {out_path}")

    if langfuse:
        langfuse.flush()
        print("Langfuse flushed")


if __name__ == "__main__":
    main()
