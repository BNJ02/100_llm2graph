#!/usr/bin/env python3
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
