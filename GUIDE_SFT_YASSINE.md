# Guide SFT Text-to-Cypher — Darwin SCADA
## Pour toute l'equipe (Yassine, Sarah, et autres)

> Derniere mise a jour : 30 mars 2026 — v3

---

## 1. Ou sont les donnees ?

Tout est sur **corrin** (`dataia25@192.168.80.211`, pwd: `proj@engie`).

### Dataset SFT (paires question → Cypher)

```
/srv/engie_ext/100_llm2graph/00_data/
├── sft_train_v3.jsonl          # 1202 paires d'entrainement (UTILISER CELLE-CI)
├── sft_test_v3.jsonl           # 116 paires de test (identique a v2)
├── sft_stats_v3.json           # Stats du merge v3
├── business_logic_pairs.jsonl  # 166 paires diagnostiques ajoutees en v3
├── sft_text_to_cypher.jsonl    # 415 paires de Julien (source, ne pas utiliser directement)
├── farms_for_neo4j.json        # 788 fermes injectees dans Neo4j
└── eval_results/               # Resultats d'inference (JSON)
    ├── baseline_1.5B_v2.json
    ├── baseline_7B_v2.json
    ├── baseline_ctx_7B_v2.json # baseline 7B avec contexte riche
    ├── ft_A_1.5B_v2.json
    ├── ft_B_7B_v2.json
    └── ft_C_14B_v2.json
```

**Note** : les fichiers `sft_train_v2.jsonl` / `sft_test_v2.jsonl` existent encore mais v3 les remplace (v3 = v2 + 166 paires business-logic, meme test set).

### Format d'une paire SFT

Chaque ligne du JSONL est un objet avec 3 messages (system/user/assistant) :

```json
{
  "messages": [
    {"role": "system", "content": "Tu es un assistant expert en taxonomie SCADA Darwin..."},
    {"role": "user", "content": "Combien de fermes eoliennes y a-t-il ?"},
    {"role": "assistant", "content": "MATCH (f:Farm {technology: \"WIND\"})\nRETURN count(f) AS nombre_fermes;"}
  ]
}
```

Le system prompt inclut le schema Neo4j avec **Farm**, **EntityType**, **DarwinClass**, **SignalType**.

### Ou trouver le system prompt Darwin ?

```bash
# Extraire le system prompt depuis la 1ere paire :
head -1 /srv/engie_ext/100_llm2graph/00_data/sft_train_v3.jsonl | python3 -c "
import sys, json
d = json.load(sys.stdin)
print(d['messages'][0]['content'])
"
```

### Modeles fine-tunes

```
/srv/engie_ext/92-models-gp/
├── darwin_text2cypher_A_qwen25_15b_full_v2/   # Strategy A : Qwen2.5-1.5B full FT (COMPLET)
├── darwin_text2cypher_B_qwen25_7b_lora_v2/    # Strategy B : Qwen2.5-7B LoRA (MEILLEUR)
├── darwin_text2cypher_C_qwen25_14b_qlora_v2/  # Strategy C : Qwen2.5-14B QLoRA (decevant)
└── hf_cache/hub/                              # Cache HuggingFace
    ├── models--Qwen--Qwen2.5-1.5B-Instruct/   # 2.9 GB
    ├── models--Qwen--Qwen2.5-7B-Instruct/      # 15 GB
    └── models--Qwen--Qwen2.5-14B-Instruct/     # 28 GB
```

---

## 2. Resultats d'evaluation v2

Tous les modeles evalues sur le meme test set (116 paires, system prompt Farm-aware) :

| Modele | Exact Match | Neo4j OK | Cypher Valide | Latence P50 |
|--------|:-----------:|:--------:|:-------------:|:-----------:|
| Baseline 1.5B (zero-shot) | 0% | 81.0% | 97.4% | 1.14s |
| Baseline 7B (zero-shot) | 0% | 84.5% | 99.1% | 0.98s |
| Baseline 7B + rich context | 12.9% | 91.4% | 100% | 4.86s |
| **FT A v2 (1.5B full)** | **50.9%** | **95.7%** | **100%** | **1.11s** |
| **FT B v2 (7B LoRA)** | **65.5%** | **97.4%** | **100%** | **1.25s** |
| FT C v2 (14B QLoRA 4-bit) | 0% | 81.0% | 100% | 3.24s |

**Conclusion** : FT B (7B LoRA) est le meilleur. FT A (1.5B) est le plus leger et reste excellent.
Le 14B QLoRA a ete degrade par la quantification 4-bit.

---

## 3. Scripts disponibles

Tous dans `/srv/engie_ext/100_llm2graph/scripts/` :

| Script | Description |
|--------|-------------|
| `finetune_A_v2.py` | Qwen2.5-1.5B full fine-tuning, 3 epochs |
| `finetune_B_v2.py` | Qwen2.5-7B LoRA r=16, 3 epochs |
| `finetune_C_v2.py` | Qwen2.5-14B QLoRA 4-bit, 2 epochs |
| `eval_inference_v3.py` | Evaluation inference (baseline + FT), supporte `--context rich` |
| `merge_dataset_v3.py` | Merge v2 + business-logic → v3 |
| `generate_business_logic_pairs.py` | Generateur des 166 paires diagnostiques |
| `generate_langfuse_dataset.py` | Genere le dataset Langfuse (NL answers) |
| `upload_langfuse_dataset.py` | Upload vers Langfuse |

---

## 4. Comment lancer un fine-tuning

### Prerequis

```bash
ssh dataia25@192.168.80.211
export HF_HOME=/srv/engie_ext/92-models-gp/hf_cache
source /srv/engie_ext/.venv_cuda/bin/activate
```

### GPU : qui utilise quoi ?

| GPU | Personne | Usage |
|-----|----------|-------|
| GPU 0 | Gregoire (Personne 2) | Fine-tuning + eval |
| GPU 1 | Yassine / vLLM | Fine-tuning + eval + serving |

**Verifier avant de lancer :**
```bash
nvidia-smi --query-gpu=index,memory.used,memory.total,utilization.gpu --format=csv,noheader
```

### Lancer un fine-tuning (exemple : adapter pour GPU 1 + dataset v3)

1. **Copier le script** et modifier :
```bash
cp /srv/engie_ext/100_llm2graph/scripts/finetune_B_v2.py \
   /srv/engie_ext/100_llm2graph/scripts/finetune_B_v3_yassine.py
```

2. **Dans le script**, changer :
```python
GPU_ID = 1          # <-- GPU 1 pour Yassine
TRAIN_JSONL = "/srv/engie_ext/100_llm2graph/00_data/sft_train_v3.jsonl"  # <-- v3 !
TEST_JSONL  = "/srv/engie_ext/100_llm2graph/00_data/sft_test_v3.jsonl"
OUTPUT_DIR = "/srv/engie_ext/92-models-gp/darwin_text2cypher_B_v3_yassine"
RUN_NAME = "strategy_B_v3_yassine"
```

3. **Lancer dans tmux** :
```bash
export HF_HOME=/srv/engie_ext/92-models-gp/hf_cache
tmux new-session -d -s finetune_yassine \
  'source /srv/engie_ext/.venv_cuda/bin/activate && \
   export HF_HOME=/srv/engie_ext/92-models-gp/hf_cache && \
   python3 /srv/engie_ext/100_llm2graph/scripts/finetune_B_v3_yassine.py 2>&1 | \
   tee /srv/engie_ext/100_llm2graph/scripts/logs/finetune_B_v3_yassine.log'
```

4. **Suivre la progression** :
```bash
tmux capture-pane -t finetune_yassine -p | tail -15
nvidia-smi
```

### Parametres par taille de modele

| Modele | Methode | batch_size | grad_accum | GPU RAM ~|
|--------|---------|-----------|------------|---------|
| 1.5B | Full FT | 4 | 2 | ~18 GB |
| 7B | LoRA r=16 | 2 | 4 | ~19 GB |
| 14B | QLoRA 4-bit | 1 | 8 | ~20 GB |

---

## 5. Comment lancer une evaluation

```bash
export HF_HOME=/srv/engie_ext/92-models-gp/hf_cache
source /srv/engie_ext/.venv_cuda/bin/activate
cd /srv/engie_ext/100_llm2graph/scripts
```

### Baseline zero-shot
```bash
python3 eval_inference_v3.py \
  --model Qwen/Qwen2.5-7B-Instruct \
  --tag baseline_7B_v2 \
  --gpu 1
```

### Baseline avec contexte riche (full taxonomy injectee)
```bash
python3 eval_inference_v3.py \
  --model Qwen/Qwen2.5-7B-Instruct \
  --tag baseline_ctx_7B_v2 \
  --gpu 1 \
  --context rich
```

### Modele fine-tune complet (full FT)
```bash
python3 eval_inference_v3.py \
  --model /srv/engie_ext/92-models-gp/darwin_text2cypher_A_qwen25_15b_full_v2 \
  --tag ft_A_1.5B_v2 \
  --gpu 1
```

### Modele fine-tune LoRA (adapter + base)
```bash
python3 eval_inference_v3.py \
  --model Qwen/Qwen2.5-7B-Instruct \
  --adapter /srv/engie_ext/92-models-gp/darwin_text2cypher_B_qwen25_7b_lora_v2 \
  --tag ft_B_7B_v2 \
  --gpu 1
```

### Modele 14B en 4-bit
```bash
python3 eval_inference_v3.py \
  --model Qwen/Qwen2.5-14B-Instruct \
  --adapter /srv/engie_ext/92-models-gp/darwin_text2cypher_C_qwen25_14b_qlora_v2 \
  --tag ft_C_14B_v2 \
  --gpu 1 \
  --load-4bit
```

### Resultats

Sauvegardes dans `/srv/engie_ext/100_llm2graph/00_data/eval_results/<tag>.json`

---

## 6. Pour Sarah (Personne 4) — Integration Neo4j

### Pipeline a coder

```
Question utilisateur
    ↓
Appel LLM (vLLM API, OpenAI-compatible)
    ↓
Cypher genere
    ↓
Execution Neo4j
    ↓
Formatage reponse
```

### Appel LLM via vLLM

```python
import requests

response = requests.post("http://localhost:8100/v1/chat/completions", json={
    "model": "VOTRE_MODELE",  # nom du modele charge dans vLLM
    "messages": [
        {"role": "system", "content": SYSTEM_PROMPT},  # voir section "system prompt" ci-dessus
        {"role": "user", "content": "Combien de fermes eoliennes existent ?"}
    ],
    "temperature": 0,
    "max_tokens": 512
})
cypher = response.json()["choices"][0]["message"]["content"]
```

### Execution Neo4j

```python
from neo4j import GraphDatabase

driver = GraphDatabase.driver("bolt://localhost:7687", auth=("neo4j", "darwin2026"))
with driver.session() as session:
    result = session.run(cypher)
    records = [dict(r) for r in result]
```

### Gestion d'erreur (retry)

Si Neo4j renvoie une erreur de syntaxe, renvoyer au LLM avec le message d'erreur :

```python
messages = [
    {"role": "system", "content": SYSTEM_PROMPT},
    {"role": "user", "content": question_originale},
    {"role": "assistant", "content": cypher_invalide},
    {"role": "user", "content": f"Cette requete a echoue avec l'erreur: {error_msg}. Corrige-la."}
]
```

### Modeles disponibles a charger dans vLLM

| Modele | Chemin | Type | Performance |
|--------|--------|------|-------------|
| FT A (1.5B) | `90_models/darwin_A_1.5b_full_v2` | Complet, directement servable | 95.7% Neo4j OK |
| FT B (7B) | `90_models/darwin_B_7b_merged_v2` | Doit etre merge d'abord (LoRA) | 97.4% Neo4j OK |

Pour charger dans vLLM (voir `MODOP_VLLM.md`) :
```bash
docker stop vllm-darwin && docker rm vllm-darwin
docker run -d --name vllm-darwin --runtime=nvidia \
  -e NVIDIA_VISIBLE_DEVICES=1 --shm-size 4g -p 8100:8000 \
  -v /srv/engie_ext/100_llm2graph/90_models:/models:ro \
  vllm/vllm-openai:latest \
  --model /models/VOTRE_MODELE --dtype auto \
  --gpu-memory-utilization 0.80 --max-model-len 2048 \
  --max-num-seqs 32 --port 8000 --trust-remote-code
```

---

## 7. Schema Neo4j (rappel)

```
(:Farm {name, technology, n_tags, n_classes}) -[:HAS_TAG {n_tags}]-> (:DarwinClass)
(:EntityType {name}) -[:HAS_CLASS {signal_type}]-> (:DarwinClass {name, signal_type, family})
(:DarwinClass) -[:IS_TYPE]-> (:SignalType {name})
(:DarwinClass) -[:EQUIVALENT {reason}]-> (:DarwinClass)
```

- **Farm** (788) : WIF_ = eolien, SOF_ = solaire, GPH_ = hydro, BAF_ = batterie
- **EntityType** (170) : equipements (WIND_TURBINE, INVERTER, GENERATOR...)
- **DarwinClass** (1007) : mesures (ActivePower, BearingTemperature...)
- **SignalType** (14) : temperature, voltage, current, power_active, power_reactive, energy, alarm, status, angle, irradiance, frequency, wind_speed, wind_direction, other

Neo4j : `bolt://localhost:7687` (user: `neo4j`, pass: `darwin2026`)
Web : `http://192.168.80.211:7474`

---

## 8. MLflow (tracking des entrainements)

```bash
mlflow ui --backend-store-uri sqlite:////home/dataia25/mlflow.db --port 5555 &
# Accessible sur http://192.168.80.211:5555
```

Experiment : `darwin-text-to-cypher-sft`

---

## 9. Documentation utile

Tout dans `/srv/engie_ext/100_llm2graph/` :

| Fichier | Contenu |
|---------|---------|
| `MODOP_ARCHITECTURE.md` | Vue d'ensemble, qui fait quoi |
| `MODOP_VLLM.md` | Charger un modele dans vLLM |
| `MODOP_NEO4J.md` | Acces Neo4j + exemples Cypher |
| `MODOP_LANGFUSE.md` | Evaluation avec Langfuse |
| `DARWIN_POUR_LES_DUMMIES.md` | Comprendre la taxonomie Darwin |
| `TAXONOMIE_DARWIN_REFERENCE.md` | Reference complete (1007 classes) |
| `TRAINING_PAIRS_TEXT_TO_CYPHER.md` | Exemples de paires manuelles |

---

## 10. Services qui tournent

| Service | URL | Credentials |
|---------|-----|-------------|
| Neo4j Browser | http://192.168.80.211:7474 | neo4j / darwin2026 |
| vLLM (API) | http://localhost:8100/v1 | — |
| Langfuse | http://192.168.0.203:3001 | dataia25@lafrance.io / proj@engie |
| MLflow | http://192.168.80.211:5555 | — (lancer manuellement) |
