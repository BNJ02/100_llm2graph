# Strategie de fine-tuning — LLM Text-to-Cypher Darwin

## Objectif

Fine-tuner un LLM capable de :
1. Comprendre une question de technicien en francais
2. Generer une ou plusieurs requetes Cypher sur le graphe Darwin
3. Interpreter les resultats
4. Formuler une reponse claire avec les entites concernees

Le LLM doit retourner un JSON structure :
```json
{
  "cypher": ["requete 1", "requete 2"],
  "answer": "Reponse en francais pour le technicien",
  "entities": ["GENERATOR", "WIF_CAPLA"]
}
```

---

## 1. Choix du modele

### Recommandation : Qwen3-8B

| Critere | Qwen3-8B | Qwen2.5-7B | Qwen3-4B | Phi-4-mini |
|---------|----------|-------------|----------|------------|
| Thinking natif | Oui (/think) | Non | Oui | Non |
| Tool use | Oui | Oui | Oui | Oui |
| Francais | Bon | Bon | Correct | Moyen |
| Taille bf16 | 16 GB | 14 GB | 8 GB | 8 GB |
| LoRA sur 3090 | Oui | Oui | Oui | Oui |
| Full FT sur 3090 | Non | Non | Oui | Oui |

**Qwen3-8B** est le meilleur choix : thinking integre, bon en francais,
tient en LoRA sur RTX 3090. Le thinking lui permet de raisonner sur
les resultats intermediaires sans entrainement supplementaire.

### Base model

Partir de **Qwen3-8B-Instruct** (pas la base). Le modele sait deja
suivre des instructions et generer du JSON. Le SFT lui apprend uniquement
le schema Darwin et le format de reponse.

### Plan B si Qwen3-8B est trop lent

Qwen3-4B en full fine-tuning sur RTX 3090 (~30 min).
Moins bon en raisonnement mais suffisant pour du single-turn.

---

## 2. Generation du dataset

### 2.1. Trois types de donnees

**Type A — Single-turn (60% du dataset, ~250 paires)**

Question simple → une seule requete Cypher → reponse.

```json
{"messages": [
  {"role": "system", "content": "SYSTEM_PROMPT"},
  {"role": "user", "content": "Quels capteurs de temperature sur le generateur ?"},
  {"role": "assistant", "content": "{\"cypher\": [\"MATCH (e:EntityType {name: \\\"GENERATOR\\\"})-[:HAS_CLASS]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType {name: \\\"temperature\\\"}) RETURN d.name AS mesure ORDER BY d.name;\"], \"answer\": \"Le generateur dispose de 13 capteurs de temperature, principalement sur les paliers (BearingShellTemperature) et l'huile (OilTemperature). Pour un diagnostic de surchauffe, commencez par BearingShellTemperatureGenerator.\", \"entities\": [\"GENERATOR\"]}"}
]}
```

**Type B — Multi-turn agentic (30% du dataset, ~120 paires)**

Question complexe → plusieurs requetes → raisonnement → reponse.
Inclut les balises `<think>` pour Qwen3.

```json
{"messages": [
  {"role": "system", "content": "SYSTEM_PROMPT"},
  {"role": "user", "content": "J'arrive sur WIF_CAPLA, l'eolienne ne produit pas. Que verifier ?"},
  {"role": "assistant", "content": "<think>Je dois d'abord voir quels capteurs de production cette ferme a, puis les alarmes et le vent.</think>\n{\"cypher\": [\"MATCH (f:Farm {name: \\\"WIF_CAPLA\\\"})-[r:HAS_TAG]->(d:DarwinClass) WHERE d.signal_type IN ['power_active', 'status', 'wind_speed'] RETURN d.name, d.signal_type, r.n_tags ORDER BY d.signal_type\"], \"answer\": \"\", \"entities\": [\"WIF_CAPLA\"]}"},
  {"role": "user", "content": "Resultats: ActivePower (18 tags), ActiveStatusCodes (18), WindSpeed (18)"},
  {"role": "assistant", "content": "<think>OK j'ai les capteurs de production. Maintenant les alarmes pour voir s'il y a un defaut.</think>\n{\"cypher\": [\"MATCH (f:Farm {name: \\\"WIF_CAPLA\\\"})-[r:HAS_TAG]->(d:DarwinClass) WHERE d.signal_type = 'alarm' RETURN d.name, r.n_tags\"], \"answer\": \"\", \"entities\": []}"},
  {"role": "user", "content": "Resultats: TechnicalFault (18), TransformerOverTemperatureAlarm (18)"},
  {"role": "assistant", "content": "{\"cypher\": [], \"answer\": \"Sur la ferme eolienne WIF_CAPLA, pour diagnostiquer l'absence de production, verifiez dans l'ordre :\\n1. **WindSpeed** — y a-t-il du vent ? Si < 3 m/s, l'eolienne est en attente (normal).\\n2. **ActiveStatusCodes** — l'eolienne est-elle en marche ? Codes d'arret ?\\n3. **ActivePower** — si le vent est suffisant mais la puissance nulle, il y a un defaut.\\n4. **TechnicalFault** et **TransformerOverTemperatureAlarm** — ces alarmes peuvent bloquer la production.\\n\\nSi TransformerOverTemperatureAlarm est active, verifiez la temperature du transformateur avant de redemarrer.\", \"entities\": [\"WIF_CAPLA\"]}"}
]}
```

**Type C — Recuperation d'erreur (10% du dataset, ~40 paires)**

Le Cypher echoue ou retourne 0 resultats → le LLM corrige.

```json
{"messages": [
  {"role": "system", "content": "SYSTEM_PROMPT"},
  {"role": "user", "content": "Quels capteurs sur un MOTEUR ?"},
  {"role": "assistant", "content": "<think>MOTEUR n'existe pas dans la taxonomie Darwin. Les noms sont en anglais. Le plus proche serait GENERATOR ou TURBINE.</think>\n{\"cypher\": [\"MATCH (e:EntityType) WHERE e.name CONTAINS 'MOTOR' OR e.name CONTAINS 'GENERATOR' RETURN e.name\"], \"answer\": \"Le type d'equipement 'MOTEUR' n'existe pas dans la taxonomie Darwin (les noms sont en anglais). Voulez-vous dire GENERATOR (generateur electrique) ou TURBINE ?\", \"entities\": [\"GENERATOR\"]}"}
]}
```

### 2.2. Comment generer les paires

**Etape 1 : Generation automatique (Claude/GPT)**

Donner a Claude ou GPT :
- Le fichier TAXONOMIE_DARWIN_REFERENCE.md (toutes les entites/classes)
- Le MODOP_NEO4J.md (exemples Cypher)
- Le format JSON attendu
- 10-20 exemples manuels de chaque type (A, B, C)

Prompt :
```
Genere 50 paires d'entrainement de type [A/B/C] pour un LLM text-to-Cypher.
Utilise des vrais noms de fermes et d'equipements de la taxonomie.
Varie les difficultes, les formulations, le registre de langue.
Le LLM doit repondre en JSON avec cypher/answer/entities.
```

**Etape 2 : Validation automatique**

Script Python qui pour chaque paire :
1. Extrait le Cypher du JSON
2. L'execute sur Neo4j
3. Verifie que ca ne plante pas
4. Verifie que ca retourne des resultats (sauf paires Type C)
5. Marque les paires invalides

```python
import json
from neo4j import GraphDatabase

driver = GraphDatabase.driver("bolt://192.168.80.211:7687", auth=("neo4j", "darwin2026"))

with open("sft_text_to_cypher.jsonl") as f:
    for i, line in enumerate(f):
        data = json.loads(line)
        # Find the last assistant message
        for msg in reversed(data["messages"]):
            if msg["role"] == "assistant":
                try:
                    parsed = json.loads(msg["content"].split("</think>")[-1].strip())
                    for cypher in parsed.get("cypher", []):
                        with driver.session() as s:
                            result = list(s.run(cypher))
                            print(f"  Pair {i}: OK ({len(result)} rows)")
                except Exception as e:
                    print(f"  Pair {i}: FAIL - {e}")
                break
```

**Etape 3 : Enrichissement manuel**

Relire les paires generees et :
- Corriger les reponses approximatives
- Ajouter des conseils pratiques realistes dans les `answer`
- Verifier que les `entities` sont correctes
- Ajouter des questions "betes" ou ambigues (robustesse)

### 2.3. Volume recommande

| Type | Nombre | Description |
|------|--------|-------------|
| A — Single-turn | 250 | Lookup, filtrage, comparaison, statistiques |
| B — Multi-turn | 120 | Diagnostic, exploration, questions complexes |
| C — Error recovery | 40 | Entites inexistantes, typos, questions vagues |
| **Total** | **410** | |

Plus de donnees = mieux, mais 400 paires bien ecrites suffisent pour
un LoRA sur un modele deja instruct.

### 2.4. Split train/test

- **Train** : 360 paires (88%)
- **Test** : 50 paires (12%) — reservees pour Langfuse, JAMAIS vues en training

Le test doit couvrir les 3 types (A, B, C) proportionnellement.

---

## 3. Fine-tuning

### 3.1. Infrastructure

| Option | GPU | Cout | Temps Qwen3-8B LoRA |
|--------|-----|------|---------------------|
| **Corrin RTX 3090** | 24 GB | Gratuit | ~1h30 |
| **vast.ai H100** | 80 GB | ~$2.50/h | ~15 min |
| **RunPod H100** | 80 GB | ~$3/h | ~15 min |

Recommandation : commencer sur le RTX 3090 (gratuit). Si trop lent, louer un H100.

### 3.2. Configuration LoRA

```python
from peft import LoraConfig

lora_config = LoraConfig(
    r=16,                    # rang LoRA
    lora_alpha=32,           # scaling
    target_modules="all-linear",  # toutes les couches lineaires
    lora_dropout=0.05,
    task_type="CAUSAL_LM",
)
```

### 3.3. Configuration training

```python
from transformers import TrainingArguments

training_args = TrainingArguments(
    output_dir="./output",
    num_train_epochs=3,
    per_device_train_batch_size=2,     # 3090 : batch 2
    gradient_accumulation_steps=8,      # effective batch = 16
    learning_rate=2e-5,
    warmup_ratio=0.1,
    lr_scheduler_type="cosine",
    bf16=True,
    logging_steps=10,
    save_strategy="epoch",
    eval_strategy="epoch",
    load_best_model_at_end=True,
    metric_for_best_model="eval_loss",
    max_seq_length=2048,
    gradient_checkpointing=True,        # economise la VRAM
)
```

### 3.4. Script d'entrainement minimal

```python
from datasets import load_dataset
from transformers import AutoModelForCausalLM, AutoTokenizer
from trl import SFTTrainer, SFTConfig
from peft import LoraConfig

# Charger modele
model_name = "Qwen/Qwen3-8B-Instruct"  # ou le path local
tokenizer = AutoTokenizer.from_pretrained(model_name)
model = AutoModelForCausalLM.from_pretrained(
    model_name, torch_dtype="auto", device_map="auto"
)

# Charger dataset
dataset = load_dataset("json", data_files={
    "train": "sft_train.jsonl",
    "test": "sft_test.jsonl",
})

# Config
lora_config = LoraConfig(
    r=16, lora_alpha=32,
    target_modules="all-linear",
    lora_dropout=0.05,
    task_type="CAUSAL_LM",
)

sft_config = SFTConfig(
    output_dir="./qwen3-8b-darwin-cypher",
    num_train_epochs=3,
    per_device_train_batch_size=2,
    gradient_accumulation_steps=8,
    learning_rate=2e-5,
    warmup_ratio=0.1,
    bf16=True,
    logging_steps=10,
    save_strategy="epoch",
    eval_strategy="epoch",
    load_best_model_at_end=True,
    max_seq_length=2048,
    gradient_checkpointing=True,
    packing=False,
)

# Trainer
trainer = SFTTrainer(
    model=model,
    args=sft_config,
    train_dataset=dataset["train"],
    eval_dataset=dataset["test"],
    peft_config=lora_config,
)

trainer.train()
trainer.save_model()
```

### 3.5. Merger le LoRA (pour vLLM)

```python
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

base = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3-8B-Instruct")
model = PeftModel.from_pretrained(base, "./qwen3-8b-darwin-cypher")
merged = model.merge_and_unload()

merged.save_pretrained("/srv/engie_ext/100_llm2graph/90_models/qwen3-8b-darwin-merged")
tokenizer = AutoTokenizer.from_pretrained("Qwen/Qwen3-8B-Instruct")
tokenizer.save_pretrained("/srv/engie_ext/100_llm2graph/90_models/qwen3-8b-darwin-merged")
```

---

## 4. Les 3 variantes a comparer

| Variante | Modele | Methode | GPU | Temps | Quand |
|----------|--------|---------|-----|-------|-------|
| **A** | Qwen3-4B | Full FT | RTX 3090 | ~30 min | En premier (rapide) |
| **B** | Qwen3-8B | LoRA r=16 | RTX 3090 | ~1h30 | Ensuite |
| **C** | Qwen3-8B | LoRA r=16 | H100 vast.ai | ~15 min | Si B trop lent |

Variante A sert de baseline rapide. Variante B est le favori.
Variante C = meme chose que B mais sur un meilleur GPU.

### Bonus : Qwen3-8B avec traces agentic

Si le temps le permet, fine-tuner une 4eme variante avec les paires
multi-turn (Type B) pour voir si le modele apprend le raisonnement
en boucle.

---

## 5. Evaluation avec Langfuse

### 5.1. Jeu de test

50 questions reservees (jamais vues en training), reparties :
- 30 single-turn (facile/moyen/complexe)
- 15 multi-turn (diagnostic, exploration)
- 5 edge cases (entites inexistantes, typos)

### 5.2. Metriques automatiques

| Metrique | Type | Comment la mesurer |
|----------|------|--------------------|
| **cypher_valid** | BOOLEAN | Le JSON contient un champ `cypher` non vide |
| **cypher_executable** | BOOLEAN | Neo4j execute sans erreur |
| **result_non_empty** | BOOLEAN | La requete retourne >= 1 resultat |
| **answer_complete** | NUMERIC 0-1 | % de mots-cles attendus dans la reponse |
| **entities_correct** | BOOLEAN | Les entites listees sont valides (existent dans Neo4j) |
| **n_cypher_calls** | NUMERIC | Nombre de requetes Cypher generees |
| **latency_ms** | NUMERIC | Temps total question → reponse |
| **json_valid** | BOOLEAN | La reponse est du JSON parsable |

### 5.3. Script d'evaluation

```python
from langfuse import Langfuse
import json

langfuse = Langfuse()
dataset = langfuse.get_dataset("eval_text_to_cypher")

for item in dataset.items:
    question = item.input["question"]
    expected = item.expected_output

    trace = langfuse.trace(name="eval", metadata={"model": MODEL_NAME})

    # Appel LLM
    response = llm.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": question}
        ],
        temperature=0,
    )
    raw = response.choices[0].message.content

    # Parse JSON
    try:
        parsed = json.loads(raw)
        trace.score(name="json_valid", value=1)
    except:
        trace.score(name="json_valid", value=0)
        continue

    # Execute Cypher
    cyphers = parsed.get("cypher", [])
    all_ok = True
    for cypher in cyphers:
        try:
            records = execute_on_neo4j(cypher)
            trace.score(name="cypher_executable", value=1)
        except:
            trace.score(name="cypher_executable", value=0)
            all_ok = False

    # Check entities
    entities = parsed.get("entities", [])
    entities_valid = all(
        entity_exists_in_neo4j(e) for e in entities
    )
    trace.score(name="entities_correct", value=int(entities_valid))

    # Check answer completeness
    answer = parsed.get("answer", "")
    # ... compare with expected ...

    item.link(trace_or_observation=trace, run_name=f"eval-{MODEL_NAME}")

langfuse.flush()
```

### 5.4. Comparaison dans Langfuse

Apres avoir lance les 3 variantes (A, B, C) sur le meme dataset :

1. Ouvrir Langfuse → Datasets → eval_text_to_cypher
2. Onglet Runs → Compare
3. Comparer les scores moyens :
   - json_valid : le modele genere-t-il du JSON ?
   - cypher_executable : le Cypher fonctionne-t-il ?
   - answer_complete : la reponse est-elle bonne ?
   - latency : quel modele est le plus rapide ?

---

## 6. Deploiement du meilleur modele

1. Identifier le meilleur modele dans Langfuse (json_valid + cypher_executable + answer_complete)
2. Merger le LoRA (si LoRA) :
   ```bash
   python merge_lora.py
   ```
3. Copier dans 90_models :
   ```bash
   cp -r ./output/merged /srv/engie_ext/100_llm2graph/90_models/qwen3-8b-darwin-best
   ```
4. Relancer vLLM :
   ```bash
   docker stop vllm-darwin && docker rm vllm-darwin
   docker run -d --name vllm-darwin --runtime=nvidia \
     -e NVIDIA_VISIBLE_DEVICES=1 --shm-size 4g -p 8100:8000 \
     -v /srv/engie_ext/100_llm2graph/90_models:/models:ro \
     vllm/vllm-openai:latest \
     --model /models/qwen3-8b-darwin-best \
     --dtype auto --gpu-memory-utilization 0.90 \
     --max-model-len 2048 --max-num-seqs 16 \
     --port 8000 --trust-remote-code
   ```
5. Tester : `curl http://192.168.80.211:8100/v1/models`
6. Gradio se connecte automatiquement (meme port)

---

## 7. Timeline

```
PREPARATION (avant le jour J)
  [ ] Generer 410 paires (250 type A + 120 type B + 40 type C)
  [ ] Valider chaque paire sur Neo4j
  [ ] Split train (360) / test (50)
  [ ] Preparer les scripts de training
  [ ] Creer le dataset Langfuse (50 questions test)

JOUR J - MATIN
  09:00  Lancer variante A (Qwen3-4B full, ~30 min)
  09:30  Lancer variante B (Qwen3-8B LoRA, ~1h30) en parallele sur l'autre GPU
  10:00  Variante A terminee → merger → deployer → evaluer sur Langfuse
  11:00  Variante B terminee → merger → deployer → evaluer sur Langfuse
  11:30  Comparer A vs B dans Langfuse → choisir le meilleur

JOUR J - APRES-MIDI
  13:00  Deployer le meilleur modele
  13:30  Brancher Gradio + MCP Server
  14:00  Demo live
  15:00  Presentation
```

---

## 8. Risques et mitigations

| Risque | Mitigation |
|--------|-----------|
| Le modele ne genere pas de JSON valide | Fallback Gradio : accepte du Cypher brut |
| Le Cypher genere est invalide | Message d'erreur clair + fallback pattern matching |
| Pas assez de VRAM sur 3090 | QLoRA (4-bit) ou louer un H100 |
| Le training prend trop longtemps | Commencer par la variante A (30 min) |
| Le modele hallucine des entites | Validation Neo4j des entities dans le pipeline |
| Le multi-turn ne fonctionne pas | Revenir au single-turn (format JSON simple) |
