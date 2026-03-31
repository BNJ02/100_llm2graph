#!/usr/bin/env python3
"""
Convert v6 JSON dataset to v7 tool-calling format.

Reads each v6 example, executes the Cypher query against Neo4j to get real results,
and restructures as multi-turn tool-calling conversation:
  system (with tool defs) -> user question -> assistant tool_call -> tool_response -> assistant final answer

Usage:
    python convert_dataset_v7_toolcall.py

Requires: neo4j running on localhost:7687
"""

import json
import os
import time
from neo4j import GraphDatabase

INPUT_TRAIN = "/srv/engie_ext/100_llm2graph/00_data/sft_train_v6_json.jsonl"
INPUT_TEST = "/srv/engie_ext/100_llm2graph/00_data/sft_test_v5_json.jsonl"
OUTPUT_TRAIN = "/srv/engie_ext/100_llm2graph/00_data/sft_train_v7_toolcall.jsonl"
OUTPUT_TEST = "/srv/engie_ext/100_llm2graph/00_data/sft_test_v7_toolcall.jsonl"

NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "darwin2026"

# Tool definitions block (Qwen3 format, embedded in system prompt)
TOOL_DEFS_BLOCK = """
# Tools

You may call one or more functions to assist with the user query.

You are provided with function signatures within <tools></tools> XML tags:
<tools>
{"type": "function", "function": {"name": "execute_cypher", "description": "Execute une requete Cypher sur la base Neo4j Darwin SCADA.", "parameters": {"type": "object", "properties": {"query": {"type": "string", "description": "La requete Cypher a executer"}}, "required": ["query"]}}}
</tools>

For each function call, return a json object with function name and arguments within <tool_call></tool_call> XML tags:
<tool_call>
{"name": <function-name>, "arguments": <args-json-object>}
</tool_call>"""

print("Script saved as reference. Run the inline version for actual conversion.")
