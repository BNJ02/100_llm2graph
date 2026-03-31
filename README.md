# Darwin Text-to-Cypher — Assistant SCADA agentique

Assistant conversationnel permettant a un technicien terrain de poser des questions en francais
et d'obtenir des reponses depuis le graphe Darwin, sans connaitre Cypher.

Le LLM agit comme un **agent** : il enchaine plusieurs requetes Neo4j,
explique en langage naturel le probleme et affiche le graphe des capteurs pertinents.

```
"J'arrive sur WIF_CAPLA, l'eolienne ne produit pas, quoi verifier ?"
-> Le LLM genere les requetes Cypher, verifie WindSpeed, ActivePower,
   alarmes, et repond avec un plan de diagnostic.
```

## Donnees

Le graphe Neo4j Darwin contient :

| Noeud | Nombre | Description |
|-------|--------|-------------|
| **Farm** | 788 | Parcs : 452 eoliens, 289 solaires, 28 hydro, 19 batteries |
| **EntityType** | 170 | Types d'equipements (WIND_TURBINE, GENERATOR, INVERTER...) |
| **DarwinClass** | 1007 | Capteurs/mesures (GearOilTemperature, ActivePower...) |
| **SignalType** | 14 | Categories physiques (temperature, voltage, alarm...) |

Relations : `Farm -[:HAS_TAG]-> DarwinClass -[:IS_TYPE]-> SignalType`,
`EntityType -[:HAS_CLASS]-> DarwinClass`, `DarwinClass -[:EQUIVALENT]-> DarwinClass`.

## Architecture

```
┌───────────┐     ┌─────────────────────────────┐     ┌──────┐
│  Gradio   │────>│                             │────>│ vLLM │
│  (FE)     │<────│   FastAPI Agent             │<────│(LLM) │
└───────────┘     │   POST /ask                 │     └──────┘
                  │                             │
┌───────────┐     │   Boucle :                  │     ┌──────┐
│  MCP      │────>│   1. Envoie question+tools  │────>│Neo4j │
│  Server   │<────│      a vLLM                 │<────│      │
└───────────┘     │   2. LLM retourne tool_call │     └──────┘
                  │   3. Execute le tool (Neo4j) │
                  │   4. Renvoie resultat a LLM  │
                  │   5. Repete ou reponse finale│
                  └─────────────────────────────┘
```

5 containers Docker (dans l'incus `engie`) :

| Container | Port | GPU | Role |
|-----------|------|-----|------|
| `neo4j-darwin` | 7687, 7474 | — | Base de donnees graphe |
| `vllm-darwin-8b-v8` | 8300 | GPU 1 | Inference LLM (Qwen3-8B fine-tune) |
| `vllm-darwin-G-v7` | 8100 | GPU 0 | Inference LLM (Qwen3-4B fine-tune) |
| `darwin-agent` | 8400 | — | Backend agent (FastAPI + boucle tool calling) |
| `gradio-darwin` | 7860 | — | Interface web |

Langfuse (observabilite) tourne sur l'hote, port 3001.

## Les 3 tools

Le LLM peut appeler ces fonctions via le tool calling :

| Tool | Arguments | Description |
|------|-----------|-------------|
| `execute_cypher` | `query: str` | Requete Cypher libre sur Neo4j |
| `get_farm_info` | `farm_name: str` | Info d'une ferme (techno, mesures par signal) |
| `search_entity` | `keyword: str` | Recherche floue EntityType/Farm (typos, noms francais) |

Le LLM choisit seul quels tools appeler et combien de fois (max 5 iterations).

## Arborescence

```
100_llm2graph/
├── .env                        # Secrets (gitignore)
├── 00_data/
│   ├── sft_train_v8_toolcall.jsonl   # 1471 paires train
│   └── sft_test_v8_toolcall.jsonl    # 128 paires test
├── 50_docker/
│   ├── agent/                  # Backend FastAPI
│   │   ├── Dockerfile
│   │   ├── docker-compose.yml
│   │   ├── darwin_tools.py     # Les 3 tools (Neo4j)
│   │   ├── darwin_agent.py     # Boucle tool calling (vLLM + tools)
│   │   └── agent_api.py        # FastAPI POST /ask + GET /health
│   ├── gradio/                 # Interface web
│   ├── neo4j/                  # Base de donnees graphe
│   └── vllm-*/                 # Serveurs d'inference
├── 90_models/
│   ├── darwin_text2cypher_G_qwen3_8b_merged_v6/   # Qwen3-8B fine-tune (16 Go)
│   ├── darwin_text2cypher_G_qwen3_4b_instruct_merged_v7/  # Qwen3-4B fine-tune (7.6 Go)
│   ├── Qwen3-8B/              # Modele de base
│   └── Qwen3-4B-Instruct-2507/  # Modele de base
├── scripts/
│   └── agent/                  # Scripts training, eval, tests
│       ├── finetune_G_qwen3_8b_v6.py
│       ├── eval_cypher_langfuse.py
│       ├── test_e2e_fastapi.py
│       └── ...
└── MODOP_FASTAPI.md            # Mode operatoire detaille
```

## Demarrage rapide

### Prerequis

- VM avec 2 GPUs (RTX 3090 24 Go)
- Docker + runtime nvidia
- Incus container `engie`

### Lancer la stack

```bash
# 1. Neo4j
cd /srv/engie_ext/100_llm2graph/50_docker/neo4j && docker compose up -d

# 2. vLLM (Qwen3-8B sur GPU 1)
cd /srv/engie_ext/100_llm2graph/50_docker/vllm-8b && docker compose up -d
# Attendre ~45s que le modele charge
# Verifier : curl http://localhost:8300/v1/models

# 3. FastAPI agent
cd /srv/engie_ext/100_llm2graph/50_docker/agent && docker compose up -d

# 4. Gradio
cd /srv/engie_ext/100_llm2graph/50_docker/gradio && docker compose up -d
```

### Tester

```bash
# Health check
curl http://localhost:8400/health

# Poser une question
curl -X POST http://localhost:8400/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "Quels capteurs de temperature sur le generateur ?"}'
```

Interface web : http://192.168.80.211:7860

## Fine-tuning

Le modele Qwen3-8B a ete fine-tune avec LoRA sur un H200 (vast.ai).

| Parametre | Valeur |
|-----------|--------|
| Modele de base | Qwen/Qwen3-8B |
| Methode | LoRA r=16, alpha=32 |
| Dataset | v8 toolcall (1471 train, 128 test) |
| Epochs | 3 |
| Batch size | 8 (grad accum 2, effective 16) |
| Max length | 1536 tokens |
| Training loss | 0.137 |
| Eval loss | 0.035 |
| Token accuracy | 99.1% |
| Duree | 20 min sur H200 |

Le dataset contient des conversations multi-tours avec tool calling :
system -> user -> assistant (`<tool_call>`) -> user (`<tool_response>`) -> assistant (reponse finale).

Script de training : `scripts/agent/finetune_G_qwen3_8b_v6.py`

## Evaluation

### Eval agentique (chaine complete : question -> tool calls -> Neo4j -> reponse)

Run `vast8b_v2_full` — 116 paires test, Qwen3-8B v8 :

| Metrique | Valeur |
|----------|--------|
| cypher_valid | 100% |
| neo4j_ok | 97.4% |
| fuzzy_match (Cypher) | 75.9% |
| exact_match (Cypher) | 41.4% |
| has_answer | 100% |
| Latence P50 | 1.81s |
| Latence P95 | 2.74s |

### Eval Cypher-only (1 seul appel LLM, pas de boucle agent)

Run `eval_G_qwen3_8b_v8_4096` — 133 paires test :

| Metrique | Valeur |
|----------|--------|
| valid_toolcall | 96.2% |
| correct_tool | 84.2% |
| fuzzy_match (Cypher) | 6.8% |
| exact_match (Cypher) | 4.5% |
| Latence P50 | 1.49s |

Note : l'ecart entre les deux evals s'explique par le fait que l'eval
agentique utilise le script `eval_inference_v4_json.py` (format JSON v5)
tandis que l'eval Cypher-only compare le premier `<tool_call>` brut.
Les metriques de la chaine complete sont plus representatives.

Les traces sont dans Langfuse : http://192.168.0.203:3001

Scripts d'eval : `scripts/agent/eval_cypher_langfuse.py`

## Tests

```bash
cd /srv/engie_ext/100_llm2graph/scripts/agent

# Tests unitaires tools (Neo4j)
uv run --no-project --with pytest --with neo4j python -m pytest test_tools.py -v

# Tests E2E FastAPI (necessite vLLM + Neo4j)
uv run --no-project --with pytest --with pytest-asyncio --with httpx \
  --with openai --with neo4j --with fastapi --with uvicorn \
  python -m pytest test_e2e_fastapi.py -v
```

## Planification de tournee (bonus)

L'onglet "Planification Tournee" dans Gradio utilise un agent
qui planifie la journee d'un technicien terrain en temps reel.
Il s'appuie sur le graphe Darwin (via MCP) et Google Maps
pour optimiser l'itineraire.

## Variables d'environnement

Toutes les variables sensibles sont dans `.env` (gitignore) :

| Variable | Description |
|----------|-------------|
| `NEO4J_URI` | URI Neo4j |
| `NEO4J_USER` | User Neo4j |
| `NEO4J_PASSWORD` | Password Neo4j |
| `VLLM_BASE_URL` | URL vLLM |
| `LANGFUSE_PUBLIC_KEY` | Cle publique Langfuse |
| `LANGFUSE_SECRET_KEY` | Cle secrete Langfuse |
| `LANGFUSE_HOST` | URL Langfuse |
| `GOOGLE_MAPS_API_KEY` | Cle API Google Maps |
