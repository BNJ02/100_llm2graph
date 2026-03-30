# Mode operatoire Langfuse -- Evaluation des LLMs Text-to-Cypher

## C'est quoi Langfuse ?

Langfuse est une plateforme d'observabilite LLM open-source. Elle permet de :
- **Tracer** chaque appel LLM (question envoyee, reponse recue, latence, tokens)
- **Evaluer** la qualite des reponses avec des scores
- **Comparer** plusieurs modeles sur le meme jeu de test, cote a cote

Dans notre projet : on fine-tune 3 LLMs pour interroger la taxonomie Darwin
via Neo4j. Langfuse sert a mesurer lequel est le meilleur.

---

## Acces

| | Valeur |
|---|---|
| **URL depuis le reseau** | http://192.168.0.203:3001 |
| **URL depuis l'incus engie** | http://127.0.0.1:3001 |
| **Email** | dataia25@lafrance.io |
| **Password** | proj@engie |
| **API Public Key** | pk-lf-darwin-2026 |
| **API Secret Key** | sk-lf-darwin-2026 |

---

## Le pipeline Text-to-Cypher (ce qu'on evalue)

Le LLM ne genere pas juste du Cypher -- il **repond en langage naturel** apres
avoir interroge Neo4j. Et il peut faire **plusieurs requetes** pour trouver la
bonne reponse (comme un agent avec des outils).

```
Technicien : "J'ai un probleme de roulement sur le generateur, quoi surveiller ?"
                                    |
                                    v
                          LLM (fine-tune Qwen)
                            |           ^
                            v           |
                    Cypher #1           |  resultat #1 (vide ou partiel)
                    MATCH (e:EntityType {name: "GENERATOR"})-[:HAS_CLASS]->(d)
                    WHERE d.name CONTAINS "Bearing"
                            |           ^
                            v           |
                         Neo4j          |
                            |           |
                            v           |
                    Cypher #2           |  resultat #2 (trouve !)
                    MATCH (d:DarwinClass)
                    WHERE d.name CONTAINS "Bearing" AND d.signal_type = "temperature"
                            |
                            v
                   Reponse finale en francais :
                   "Pour surveiller les roulements du generateur, vous disposez
                    de 8 capteurs de temperature :
                    - BearingShellTemperatureGenerator
                    - BearingShellOilTemperatureLower/UpperGenerator
                    - ...
                    Ces capteurs permettent de detecter une surchauffe precoce."
```

### Exemple avec requete Farm

```
Technicien : "Quelles mesures de temperature sur la ferme WIF_CAPLA ?"
                                    |
                                    v
                          LLM (fine-tune Qwen)
                            |           ^
                            v           |
                    Cypher #1           |  resultat #1 (les classes de la ferme)
                    MATCH (f:Farm {name: "WIF_CAPLA"})-[:HAS_TAG]->(d:DarwinClass)
                    RETURN f.technology, f.n_tags, f.n_classes
                            |           ^
                            v           |
                         Neo4j          |  -> {technology: "WIND", n_tags: 312, n_classes: 87}
                            |           |
                            v           |
                    Cypher #2           |  resultat #2 (filtre par signal_type)
                    MATCH (f:Farm {name: "WIF_CAPLA"})-[:HAS_TAG]->(d:DarwinClass)
                    WHERE d.signal_type = "temperature"
                    RETURN d.name, d.family ORDER BY d.family, d.name
                            |
                            v
                   Reponse finale en francais :
                   "La ferme eolienne WIF_CAPLA dispose de 23 mesures de
                    temperature reparties sur :
                    - Generateur : BearingShellTemperatureGenerator, ...
                    - Nacelle : NacelleTemperature, OutdoorTemperature
                    - Huile : OilTemperatureGearbox, ...
                    Au total, 312 tags mappes sur 87 classes Darwin."
```

---

## Ce qu'on mesure (3 axes)

### Axe 1 : Qualite de la reponse finale (NL)
- La reponse est-elle **correcte** ? (contient les bonnes informations)
- La reponse est-elle **complete** ? (rien d'important manquant)
- La reponse est-elle **claire** ? (comprehensible par un technicien)

### Axe 2 : Qualite technique du Cypher
- Le Cypher genere est-il **syntaxiquement valide** ?
- Neo4j peut-il l'**executer sans erreur** ?
- Le resultat contient-il les **bonnes donnees** ?

### Axe 3 : Efficacite
- **Nombre d'appels Neo4j** pour trouver la reponse (moins = mieux)
- **Latence totale** (temps entre la question et la reponse finale)
- **Tokens consommes** (cout)

---

## Principe : les Datasets Langfuse

Un **Dataset** = un jeu de test avec des questions et reponses attendues.
On lance chaque modele dessus, Langfuse trace tout, et on compare.

```
Dataset "eval_text_to_cypher" (50-100 questions)
  |-- Item 1: {question, reponse_attendue}
  |-- Item 2: {question, reponse_attendue}
  |-- ...

Run "A-qwen-1.5B"  --> repond a chaque question --> scores
Run "B-qwen-7B"    --> repond a chaque question --> scores
Run "C-qwen-14B"   --> repond a chaque question --> scores

--> Comparaison dans l'UI Langfuse
```

---

## Installation du SDK Python

```bash
source /srv/engie_ext/100_llm2graph/.venv/bin/activate
pip install langfuse openai neo4j
```

---

## Etape 1 : Creer le dataset d'evaluation

Chaque item contient la **question** et la **reponse attendue en langage naturel**
(pas le Cypher -- le Cypher est un moyen, pas une fin).

```python
import os
os.environ["LANGFUSE_PUBLIC_KEY"] = "pk-lf-darwin-2026"
os.environ["LANGFUSE_SECRET_KEY"] = "sk-lf-darwin-2026"
os.environ["LANGFUSE_HOST"] = "http://127.0.0.1:3001"

from langfuse import Langfuse

langfuse = Langfuse()
langfuse.create_dataset(name="eval_text_to_cypher")

# Questions test (DIFFERENTES du jeu d'entrainement !)
questions_test = [
    {
        "question": "Quels capteurs de temperature existent sur le generateur ?",
        "reponse_attendue": "Le generateur dispose de capteurs de temperature sur les paliers (BearingShellTemperature), l'huile (OilTemperatureGenerator), et les enroulements. Il y a environ 15 capteurs de temperature au total.",
        "cypher_reference": 'MATCH (e:EntityType {name: "GENERATOR"})-[:HAS_CLASS]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType {name: "temperature"})\nRETURN d.name ORDER BY d.name;',
        "difficulte": "facile"
    },
    {
        "question": "J'ai des vibrations anormales sur la turbine, quels capteurs je regarde ?",
        "reponse_attendue": "Pour les vibrations sur la turbine, vous disposez de capteurs de position radiale (VibrationsPositionRadialTurbine) et de vitesse axiale (VibrationsSpeedAxialTurbineBearing). Ces capteurs mesurent les vibrations sur les paliers et le support de la turbine.",
        "cypher_reference": 'MATCH (e:EntityType {name: "TURBINE"})-[:HAS_CLASS]->(d:DarwinClass)\nWHERE d.name CONTAINS "Vibration"\nRETURN d.name ORDER BY d.name;',
        "difficulte": "moyen"
    },
    {
        "question": "Quels equipements partagent la mesure ActivePower ?",
        "reponse_attendue": "La mesure ActivePower est presente sur de nombreux equipements : WIND_TURBINE, INVERTER, GRID_STATION, SOLARFARM, POWERBLOCK, et d'autres. C'est l'une des mesures les plus universelles dans la taxonomie Darwin.",
        "cypher_reference": 'MATCH (e:EntityType)-[:HAS_CLASS]->(d:DarwinClass {name: "ActivePower"})\nRETURN e.name ORDER BY e.name;',
        "difficulte": "moyen"
    },
    {
        "question": "Quelles mesures de temperature sur la ferme WIF_CAPLA ?",
        "reponse_attendue": "La ferme eolienne WIF_CAPLA dispose de mesures de temperature sur le generateur (BearingShellTemperatureGenerator), la nacelle (NacelleTemperature, OutdoorTemperature), l'huile (OilTemperatureGearbox) et d'autres composants.",
        "cypher_reference": 'MATCH (f:Farm {name: "WIF_CAPLA"})-[:HAS_TAG]->(d:DarwinClass)\nWHERE d.signal_type = "temperature"\nRETURN d.name, d.family ORDER BY d.family, d.name;',
        "difficulte": "moyen"
    },
    {
        "question": "L'eolienne SOF_PEINT ne produit pas, quels capteurs verifier ?",
        "reponse_attendue": "SOF_PEINT est une ferme solaire. Pour un probleme de production, verifier les capteurs ActivePower, ReactivePower sur les onduleurs (INVERTER), l'irradiance (Irradiance), la temperature des modules (ModuleTemperature) et l'etat du grid (GridFrequency, GridVoltage).",
        "cypher_reference": 'MATCH (f:Farm {name: "SOF_PEINT"})-[:HAS_TAG]->(d:DarwinClass)\nWHERE d.signal_type IN ["power_active", "power_reactive", "radiation", "temperature"]\nRETURN d.name, d.signal_type ORDER BY d.signal_type, d.name;',
        "difficulte": "complexe"
    },
    {
        "question": "Compare les mesures entre WIF_CAPLA et WIF_BRCAM",
        "reponse_attendue": "Les deux fermes eoliennes partagent un noyau commun de mesures (ActivePower, WindSpeed, RotorSpeed, etc.). Les differences portent sur les capteurs specifiques a chaque modele de turbine, par exemple les capteurs de vibration ou de temperature additionnels.",
        "cypher_reference": 'MATCH (f1:Farm {name: "WIF_CAPLA"})-[:HAS_TAG]->(d1:DarwinClass)\nWITH collect(DISTINCT d1.name) AS classes1\nMATCH (f2:Farm {name: "WIF_BRCAM"})-[:HAS_TAG]->(d2:DarwinClass)\nWITH classes1, collect(DISTINCT d2.name) AS classes2\nRETURN [x IN classes1 WHERE NOT x IN classes2] AS only_capla, [x IN classes2 WHERE NOT x IN classes1] AS only_brcam, [x IN classes1 WHERE x IN classes2] AS shared;',
        "difficulte": "complexe"
    },
    # ... ajouter 44-94 autres questions
]

for i, item in enumerate(questions_test):
    langfuse.create_dataset_item(
        dataset_name="eval_text_to_cypher",
        input={"question": item["question"]},
        expected_output={
            "reponse": item["reponse_attendue"],
            "cypher_reference": item["cypher_reference"]
        },
        metadata={"index": i, "difficulte": item["difficulte"]}
    )

print(f"{len(questions_test)} items crees")
```

---

## Etape 2 : Le pipeline agent (LLM + Neo4j en boucle)

Le LLM agit comme un **agent** qui peut appeler Neo4j autant de fois
que necessaire pour repondre a la question.

```python
from langfuse import Langfuse
from langfuse.decorators import observe
from openai import OpenAI
from neo4j import GraphDatabase
import time
import json

langfuse = Langfuse()

# Connexion au LLM (vLLM sert une API OpenAI-compatible)
llm = OpenAI(
    base_url="http://192.168.80.211:8100/v1",
    api_key="dummy"
)

# Connexion Neo4j
driver = GraphDatabase.driver(
    "bolt://192.168.80.211:7687",
    auth=("neo4j", "darwin2026")
)

SYSTEM_PROMPT = """Tu es un assistant expert de la taxonomie Darwin SCADA pour
les techniciens d'energie renouvelable. Tu as acces a une base Neo4j.

Schema du graphe :
(:EntityType {name}) -[:HAS_CLASS {signal_type}]-> (:DarwinClass {name, signal_type, family})
(:DarwinClass) -[:IS_TYPE]-> (:SignalType {name})
(:DarwinClass) -[:EQUIVALENT {reason}]-> (:DarwinClass)
(:Farm {name, technology, n_tags, n_classes}) -[:HAS_TAG {n_tags}]-> (:DarwinClass)

~170 EntityTypes (ex: WIND_TURBINE, INVERTER, GENERATOR)
~1007 DarwinClass (ex: ActivePower, BearingTemperature)
~14 SignalTypes (ex: temperature, voltage, power_active)
788 farms (452 WIND, 289 SOLAR, 28 HYDRO). Farm names: WIF_xxx = wind, SOF_xxx = solar, GPH_xxx = hydro.

Pour repondre aux questions :
1. Genere une requete Cypher entre balises ```cypher ... ```
2. Je vais executer la requete et te donner le resultat
3. Tu peux faire plusieurs requetes si necessaire
4. Quand tu as assez d'info, reponds en francais clair au technicien
"""

MAX_ITERATIONS = 5  # max d'appels Neo4j par question


def execute_cypher(cypher):
    """Execute une requete Cypher sur Neo4j."""
    try:
        with driver.session() as session:
            result = session.run(cypher)
            records = [dict(r) for r in result]
            return {"success": True, "records": records[:50], "count": len(records)}
    except Exception as e:
        return {"success": False, "error": str(e)}


def extract_cypher(text):
    """Extrait le Cypher des balises ```cypher ... ```."""
    if "```cypher" in text:
        parts = text.split("```cypher")
        if len(parts) > 1:
            cypher = parts[1].split("```")[0].strip()
            return cypher
    if "```" in text:
        parts = text.split("```")
        if len(parts) > 1:
            cypher = parts[1].strip()
            if cypher.upper().startswith("MATCH") or cypher.upper().startswith("RETURN"):
                return cypher
    return None


@observe()
def run_agent(question, model_name):
    """Execute le pipeline agent : LLM <-> Neo4j en boucle."""
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": question}
    ]

    n_cypher_calls = 0
    cypher_queries = []
    final_answer = None

    for iteration in range(MAX_ITERATIONS):
        # Appel LLM
        response = llm.chat.completions.create(
            model=model_name,
            messages=messages,
            temperature=0,
            max_tokens=1024
        )
        assistant_msg = response.choices[0].message.content
        messages.append({"role": "assistant", "content": assistant_msg})

        # Extraire le Cypher (s'il y en a)
        cypher = extract_cypher(assistant_msg)

        if cypher:
            # Executer sur Neo4j
            n_cypher_calls += 1
            result = execute_cypher(cypher)
            cypher_queries.append({
                "cypher": cypher,
                "success": result["success"],
                "n_records": result.get("count", 0)
            })

            # Renvoyer le resultat au LLM
            if result["success"]:
                result_text = json.dumps(result["records"][:20], indent=2, default=str)
                messages.append({
                    "role": "user",
                    "content": f"Resultat ({result['count']} lignes) :\n{result_text}"
                })
            else:
                messages.append({
                    "role": "user",
                    "content": f"Erreur Neo4j : {result['error']}\nCorrige ta requete."
                })
        else:
            # Pas de Cypher = reponse finale
            final_answer = assistant_msg
            break

    if final_answer is None:
        final_answer = assistant_msg  # derniere reponse si max iterations

    return {
        "answer": final_answer,
        "n_cypher_calls": n_cypher_calls,
        "cypher_queries": cypher_queries
    }
```

---

## Etape 3 : Lancer l'evaluation sur le dataset

```python
def run_evaluation(model_name, run_name):
    """Lance un modele sur tout le dataset et score les resultats."""
    dataset = langfuse.get_dataset("eval_text_to_cypher")

    for item in dataset.items:
        question = item.input["question"]
        expected = item.expected_output

        # Creer une trace Langfuse
        trace = langfuse.trace(
            name="eval-text-to-cypher",
            input={"question": question},
            metadata={"model": model_name, "run": run_name}
        )

        # Lancer l'agent
        t0 = time.time()
        result = run_agent(question, model_name)
        latency_ms = (time.time() - t0) * 1000

        # Mettre a jour la trace
        trace.update(output=result)

        # ── Axe 1 : Qualite de la reponse ──────────────────
        # Comparaison automatique simple : les entites attendues
        # sont-elles dans la reponse ?
        expected_keywords = extract_keywords(expected["reponse"])
        answer_lower = result["answer"].lower()
        keywords_found = sum(1 for kw in expected_keywords if kw.lower() in answer_lower)
        completeness = keywords_found / max(len(expected_keywords), 1)

        trace.score(name="completeness", value=round(completeness, 2),
                     comment=f"{keywords_found}/{len(expected_keywords)} mots-cles trouves")

        # ── Axe 2 : Qualite du Cypher ──────────────────────
        n_valid = sum(1 for q in result["cypher_queries"] if q["success"])
        n_total = len(result["cypher_queries"])
        cypher_success_rate = n_valid / max(n_total, 1)

        trace.score(name="cypher_success_rate", value=round(cypher_success_rate, 2),
                     comment=f"{n_valid}/{n_total} requetes reussies")

        all_executable = all(q["success"] for q in result["cypher_queries"])
        trace.score(name="all_cypher_valid", value=int(all_executable))

        # ── Axe 3 : Efficacite ─────────────────────────────
        trace.score(name="n_cypher_calls", value=result["n_cypher_calls"])
        trace.score(name="latency_ms", value=round(latency_ms))

        # Lier au dataset
        item.link(trace_or_observation=trace, run_name=run_name)

        status = "OK" if completeness > 0.5 else "PARTIAL" if completeness > 0 else "MISS"
        print(f"  [{status}] {question[:60]}... ({result['n_cypher_calls']} appels, {latency_ms:.0f}ms)")

    langfuse.flush()
    print(f"\nRun '{run_name}' termine.")


def extract_keywords(text):
    """Extrait les mots-cles importants (noms Darwin, equipements)."""
    import re
    # CamelCase words (DarwinClass names)
    camel = re.findall(r'[A-Z][a-z]+(?:[A-Z][a-z]+)+', text)
    # UPPER_SNAKE (EntityType names)
    upper = re.findall(r'[A-Z_]{3,}', text)
    return list(set(camel + upper))


# ── Lancer les 3 modeles ───────────────────────────────────
print("=== Modele A : Qwen 1.5B ===")
run_evaluation("qwen2.5-1.5b-cypher", "A-qwen-1.5B")

print("\n=== Modele B : Qwen 7B LoRA ===")
run_evaluation("qwen2.5-7b-cypher-lora", "B-qwen-7B-lora")

print("\n=== Modele C : Qwen 14B ===")
run_evaluation("qwen2.5-14b-cypher", "C-qwen-14B")

# Bonus : baseline zero-shot (sans fine-tuning)
print("\n=== Baseline : Qwen 7B zero-shot ===")
run_evaluation("qwen2.5-7b", "baseline-zero-shot")

driver.close()
```

---

## Etape 4 : Comparer dans l'UI Langfuse

1. Aller sur http://192.168.0.203:3001
2. Menu **Datasets** > `eval_text_to_cypher`
3. Onglet **Runs** : 4 runs (A, B, C, baseline)
4. **Compare** pour voir cote a cote :

| Metrique | A (1.5B) | B (7B LoRA) | C (14B) | Baseline |
|----------|----------|-------------|---------|----------|
| completeness (moy) | ? | ? | ? | ? |
| cypher_success_rate | ? | ? | ? | ? |
| n_cypher_calls (moy) | ? | ? | ? | ? |
| latency_ms (moy) | ? | ? | ? | ? |

5. Cliquer sur un item pour voir le detail :
   - La question du technicien
   - Les requetes Cypher generees (une ou plusieurs)
   - Les resultats Neo4j intermediaires
   - La reponse finale
   - Les scores

---

## Metriques d'evaluation

| Metrique | Type | Axe | Description |
|----------|------|-----|-------------|
| `completeness` | NUMERIC 0-1 | Reponse | % de mots-cles attendus presents dans la reponse |
| `all_cypher_valid` | BOOLEAN | Cypher | Toutes les requetes Cypher sont executables |
| `cypher_success_rate` | NUMERIC 0-1 | Cypher | % de requetes Cypher reussies |
| `n_cypher_calls` | NUMERIC | Efficacite | Nombre d'appels Neo4j (moins = mieux) |
| `latency_ms` | NUMERIC | Efficacite | Temps total question -> reponse |

Pour une evaluation encore plus fine (jour J ou apres) :
- **human_rating** : note manuelle 1-5 par un technicien
- **factual_accuracy** : les infos dans la reponse sont-elles factuellement correctes ?
- **hallucination** : la reponse contient-elle des capteurs qui n'existent pas ?

---

## Conseils

- **Separer train et test** : ne PAS reutiliser les 404 paires de `sft_text_to_cypher.jsonl`
- **50-100 questions test** : varier les difficultes (facile/moyen/complexe)
- **Toujours tester un baseline** : le meme LLM SANS fine-tuning, pour montrer le gain
- **temperature=0** : reproductibilite
- **Le LLM est un agent** : il peut faire plusieurs appels Neo4j, c'est normal et souhaitable
- **La reponse finale compte** : le Cypher intermediaire est un moyen, pas une fin

---

## Fichiers de reference

| Fichier | Usage |
|---------|-------|
| `TRAINING_PAIRS_TEXT_TO_CYPHER.md` | 62 exemples commentes (inspiration pour le jeu de test) |
| `TAXONOMIE_DARWIN_REFERENCE.md` | Liste complete EntityTypes, DarwinClass, SignalTypes |
| `00_data/sft_text_to_cypher.jsonl` | 404 paires d'entrainement (NE PAS utiliser pour le test) |
| `MODOP_NEO4J.md` | Acces et exemples Cypher Neo4j |
| `mcp_darwin_expert.py` | MCP Server (reference d'implementation agent) |
