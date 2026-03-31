#!/usr/bin/env python3
"""
Test direct du LLM Darwin — pose une question, vois la reponse JSON brute.

Usage:
    python test_llm.py "Quels capteurs de temperature sur le generateur ?"
    python test_llm.py "Combien de fermes eoliennes ?"
    python test_llm.py   (mode interactif)
"""

import json
import sys
import urllib.request

VLLM_URL = "http://192.168.80.211:8100/v1/chat/completions"
VLLM_MODEL = "/models/darwin_text2cypher_D_qwen3_8b_merged_v5"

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
    "Reponds TOUJOURS en JSON avec ce format exact :\n"
    '{"cypher": ["requete Cypher 1"], '
    '"answer": "Reponse en francais pour le technicien", '
    '"entities": ["ENTITY1", "FARM_NAME"]}\n\n'
    "Regles :\n"
    "- cypher : liste des requetes Cypher a executer\n"
    "- answer : explication claire et pratique pour un technicien terrain\n"
    "- entities : les EntityType ou Farm mentionnes"
)


def ask(question):
    body = json.dumps({
        "model": VLLM_MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": question},
        ],
        "temperature": 0,
        "max_tokens": 512,
        "chat_template_kwargs": {"enable_thinking": False},
    }).encode()
    req = urllib.request.Request(
        VLLM_URL, data=body, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read())["choices"][0]["message"]["content"]


def display(question, raw):
    print()
    print("=" * 60)
    print(f"Question : {question}")
    print("=" * 60)
    print()
    print("Reponse brute du LLM :")
    print(raw)
    print()
    try:
        parsed = json.loads(raw)
        print("-" * 60)
        print("Cypher :")
        for c in parsed.get("cypher", []):
            print(f"  {c}")
        print()
        print(f"Answer   : {parsed.get('answer', 'ABSENT')}")
        print(f"Entities : {parsed.get('entities', [])}")
    except json.JSONDecodeError:
        print("(reponse non-JSON)")
    print()


if __name__ == "__main__":
    if len(sys.argv) > 1:
        # Mode argument
        question = " ".join(sys.argv[1:])
        raw = ask(question)
        display(question, raw)
    else:
        # Mode interactif
        print(f"LLM : {VLLM_MODEL}")
        print(f"URL : {VLLM_URL}")
        print("Tapez une question (ou 'q' pour quitter)")
        print()
        while True:
            try:
                question = input(">>> ")
            except (EOFError, KeyboardInterrupt):
                break
            if question.strip().lower() in ("q", "quit", "exit", ""):
                break
            raw = ask(question)
            display(question, raw)
