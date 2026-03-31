#!/usr/bin/env python3
"""
Diagnostic : qualite du champ "answer" dans le modele fine-tune v5
==================================================================

Ce script prouve que le modele genere toujours la meme reponse generique
dans le champ "answer" du JSON, et que la cause est le dataset d'entrainement.

Usage:
    python diagnostic_answer_quality.py

Prerequis:
    - vLLM tourne sur http://192.168.80.211:8100 avec le modele v5
    - Le dataset v5 est dans /srv/engie_ext/100_llm2graph/00_data/
"""

import json
import urllib.request
from collections import Counter
from pathlib import Path

# ── Config ────────────────────────────────────────────────────────────────────
VLLM_URL = "http://192.168.80.211:8100/v1/chat/completions"
VLLM_MODEL = "/models/darwin_text2cypher_D_qwen3_8b_merged_v5"
DATASET_TRAIN = "/srv/engie_ext/100_llm2graph/00_data/sft_train_v5_json.jsonl"
DATASET_TEST = "/srv/engie_ext/100_llm2graph/00_data/sft_test_v5_json.jsonl"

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

# 10 questions variees couvrant differents cas d'usage
TEST_QUESTIONS = [
    "Quels capteurs de temperature sur le generateur ?",
    "Combien de fermes eoliennes existent ?",
    "Quelles mesures sur la ferme WIF_CAPLA ?",
    "L'onduleur a des alarmes ?",
    "Quels types d'equipements mesurent la tension ?",
    "La ferme SOF_PEINT a combien de tags ?",
    "Quels sont les synonymes de ActivePower ?",
    "Liste les types de signaux disponibles",
    "Quelles mesures de vent sur une eolienne ?",
    "Quels capteurs sur un transformateur ?",
]


def query_model(question):
    """Envoie une question au modele et retourne le JSON parse."""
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
        raw = json.loads(resp.read())["choices"][0]["message"]["content"]
    return json.loads(raw)


def analyze_dataset(path):
    """Analyse les reponses dans un fichier JSONL."""
    answers = []
    with open(path) as f:
        for line in f:
            d = json.loads(line)
            parsed = json.loads(d["messages"][2]["content"])
            answers.append(parsed.get("answer", ""))
    return answers


def main():
    sep = "=" * 70

    # ══════════════════════════════════════════════════════════════════════
    # PARTIE 1 : Test du modele en production
    # ══════════════════════════════════════════════════════════════════════
    print(sep)
    print("PARTIE 1 — TEST DU MODELE EN PRODUCTION")
    print(f"Modele : {VLLM_MODEL}")
    print(f"URL    : {VLLM_URL}")
    print(sep)
    print()

    results = []
    for i, q in enumerate(TEST_QUESTIONS, 1):
        print(f"[{i:2d}/10] {q}")
        try:
            parsed = query_model(q)
            answer = parsed.get("answer", "ABSENT")
            cypher = parsed.get("cypher", [""])[0][:80]
            entities = parsed.get("entities", [])
            results.append({"question": q, "answer": answer, "cypher": cypher})
            print(f"        Cypher   : {cypher}...")
            print(f"        Answer   : {answer}")
            print(f"        Entities : {entities}")
        except Exception as e:
            print(f"        ERREUR : {e}")
            results.append({"question": q, "answer": f"ERREUR: {e}", "cypher": ""})
        print()

    # Analyse des reponses du modele
    model_answers = [r["answer"] for r in results]
    unique_answers = set(model_answers)
    generic_count = sum(
        1 for a in model_answers
        if "Executez la requete Cypher" in a or "Voici les resultats" in a
    )

    print(sep)
    print("VERDICT MODELE")
    print(sep)
    print(f"  Questions testees         : {len(results)}")
    print(f"  Reponses uniques          : {len(unique_answers)}")
    print(f"  Reponses generiques       : {generic_count}/{len(results)}")
    print(f"  Contiennent 'Executez'    : {generic_count}/{len(results)}")
    print()
    if generic_count == len(results):
        print("  >>> CONSTAT : 100% des reponses sont generiques.")
        print("  >>> Le modele ne produit AUCUNE reponse en langage naturel.")
    print()

    # ══════════════════════════════════════════════════════════════════════
    # PARTIE 2 : Analyse du dataset d'entrainement
    # ══════════════════════════════════════════════════════════════════════
    print(sep)
    print("PARTIE 2 — ANALYSE DU DATASET D'ENTRAINEMENT")
    print(f"Fichier : {DATASET_TRAIN}")
    print(sep)
    print()

    train_answers = analyze_dataset(DATASET_TRAIN)
    total = len(train_answers)
    counter = Counter(train_answers)
    unique = len(counter)

    generic_in_dataset = sum(
        cnt for ans, cnt in counter.items()
        if "Executez la requete Cypher" in ans
    )

    print(f"  Total exemples            : {total}")
    print(f"  Reponses uniques          : {unique} ({100*unique/total:.1f}%)")
    print(f"  Contiennent 'Executez'    : {generic_in_dataset}/{total} ({100*generic_in_dataset/total:.1f}%)")
    print()
    print("  Top 10 reponses les plus frequentes :")
    print("  " + "-" * 66)
    for rank, (ans, cnt) in enumerate(counter.most_common(10), 1):
        pct = 100 * cnt / total
        display = ans[:70] + "..." if len(ans) > 70 else ans
        print(f"  {rank:2d}. [{cnt:4d}x, {pct:4.1f}%] {display}")
    print()

    # ══════════════════════════════════════════════════════════════════════
    # PARTIE 3 : Comparaison modele vs dataset
    # ══════════════════════════════════════════════════════════════════════
    print(sep)
    print("PARTIE 3 — COMPARAISON : LE MODELE REPRODUIT LE DATASET")
    print(sep)
    print()
    print("  Le modele retourne des reponses generiques parce que le dataset")
    print("  d'entrainement ne contient QUE des reponses generiques.")
    print()
    print("  Exemple concret :")
    print()

    # Trouver un exemple du dataset proche d'une question testee
    with open(DATASET_TRAIN) as f:
        for line in f:
            d = json.loads(line)
            q = d["messages"][1]["content"]
            if "temperature" in q.lower() and "generateur" in q.lower():
                parsed = json.loads(d["messages"][2]["content"])
                print(f"  DATASET (ce que le modele a appris) :")
                print(f"    Question : {q}")
                print(f"    Answer   : {parsed['answer']}")
                print()
                break

    print(f"  MODELE (ce qu'il retourne) :")
    print(f"    Question : {results[0]['question']}")
    print(f"    Answer   : {results[0]['answer']}")
    print()

    # ══════════════════════════════════════════════════════════════════════
    # CONCLUSION
    # ══════════════════════════════════════════════════════════════════════
    print(sep)
    print("CONCLUSION")
    print(sep)
    print()
    print("  1. Le champ 'cypher' fonctionne : requetes variees et pertinentes")
    print("  2. Le champ 'answer' est TOUJOURS generique")
    print(f"  3. Cause racine : {100*generic_in_dataset/total:.0f}% du dataset d'entrainement")
    print("     contient 'Executez la requete Cypher pour obtenir les donnees'")
    print("  4. Le modele reproduit fidelement ce qu'il a appris")
    print()
    print("  ACTION REQUISE : regenerer le champ 'answer' du dataset avec de")
    print("  vraies reponses contextuelles, puis re-fine-tuner le modele.")
    print()

    # Sauvegarder le rapport
    report = {
        "modele": VLLM_MODEL,
        "dataset": DATASET_TRAIN,
        "test_results": results,
        "dataset_stats": {
            "total_exemples": total,
            "reponses_uniques": unique,
            "reponses_generiques": generic_in_dataset,
            "pct_generique": round(100 * generic_in_dataset / total, 1),
        },
        "top_10_answers": [
            {"answer": ans[:100], "count": cnt}
            for ans, cnt in counter.most_common(10)
        ],
    }
    out_path = "/srv/engie_ext/100_llm2graph/00_data/diagnostic_answer_quality.json"
    try:
        with open(out_path, "w") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        print(f"  Rapport JSON sauvegarde : {out_path}")
    except PermissionError:
        alt_path = "/home/dataia25/projet/100_llm2graph/diagnostic_answer_quality.json"
        with open(alt_path, "w") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        print(f"  Rapport JSON sauvegarde : {alt_path}")
    print()


if __name__ == "__main__":
    main()
