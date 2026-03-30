# Architecture du projet Text-to-Cypher

## Vue d'ensemble

```
                HOTE (corrin, 192.168.0.203)
                ┌──────────────────────────────┐
                │  Langfuse    :3001            │
                │  MLflow      :8050            │
                │  PostgreSQL  :5432            │
                └──────────────────────────────┘
                         |
                         | proxy incus
                         |
                INCUS engie (192.168.80.211)
                ┌──────────────────────────────┐
                │                              │
                │  [Docker]                    │
                │    Neo4j       :7474 :7687   │  ← graphe Darwin
                │    vLLM        :8100         │  ← LLM sur GPU 1
                │                              │
                │  [Python]                    │
                │    MCP Server                │  ← outils pour LLM externe
                │    Scripts eval              │  ← evaluation Langfuse
                │    Gradio                    │  ← interface web (jour J)
                │                              │
                │  [GPU]                       │
                │    GPU 0 : RTX 3090 (libre)  │
                │    GPU 1 : RTX 3090 (vLLM)   │
                │                              │
                └──────────────────────────────┘
```

---

## Composants sur l'HOTE (corrin)

### Langfuse (observabilite LLM)
| | |
|---|---|
| **URL** | http://192.168.0.203:3001 |
| **Acces depuis l'incus** | http://127.0.0.1:3001 (proxy) |
| **Login** | dataia25@lafrance.io / proj@engie |
| **API keys** | pk-lf-darwin-2026 / sk-lf-darwin-2026 |
| **Config** | `/home/docker/langfuse/docker-compose.yml` |
| **Base** | PostgreSQL (scada_postgres, DB `langfuse`) |
| **Demarrer** | `cd /home/docker/langfuse && docker compose up -d` |

### MLflow (tracking fine-tuning)
| | |
|---|---|
| **URL** | http://192.168.0.203:8050 |
| **Config** | `/home/docker/mlflow/docker-compose.yml` |
| **Demarrer** | `cd /home/docker/mlflow && docker compose up -d` |

### PostgreSQL (base partagee)
| | |
|---|---|
| **Port** | 5432 |
| **User/Pass** | julien / engie |
| **Databases** | scada_tag_mapping, langfuse, mlflow |
| **Config** | `/home/docker/postgresql/docker-compose.yml` |

---

## Composants dans l'INCUS engie

### Neo4j (graphe Darwin)
| | |
|---|---|
| **Browser** | http://192.168.80.211:7474 |
| **Bolt** | bolt://192.168.80.211:7687 (depuis l'incus) |
| **Login** | neo4j / darwin2026 |
| **Docker compose** | `/srv/engie_ext/100_llm2graph/50_docker/neo4j/docker-compose.yml` |
| **Donnees montees** | `/srv/engie_ext/100_llm2graph/00_data/` → `/import/` |
| **Demarrer** | `cd /srv/engie_ext/100_llm2graph/50_docker/neo4j && docker compose up -d` |
| **Cypher shell** | `docker exec -it neo4j-darwin cypher-shell -u neo4j -p darwin2026` |

Contenu du graphe :
- 788 Farm, 170 EntityType, 1007 DarwinClass, 14 SignalType
- 37580 HAS_TAG, 2136 HAS_CLASS, 1007 IS_TYPE, 24 EQUIVALENT

### vLLM (serveur d'inference LLM)
| | |
|---|---|
| **API** | http://192.168.80.211:8100/v1 (depuis l'incus) |
| **GPU** | GPU 1 (RTX 3090) |
| **Modele actuel** | Qwen2.5-0.5B-Instruct (test) |
| **Docker compose** | `/srv/engie_ext/100_llm2graph/50_docker/vllm/docker-compose.yml` |
| **Modeles** | `/srv/engie_ext/100_llm2graph/90_models/` → `/models/` |
| **Demarrer** | Voir MODOP_VLLM.md pour changer de modele |

### MCP Server (outils pour LLM externe)
| | |
|---|---|
| **Script** | `/srv/engie_ext/100_llm2graph/mcp_darwin_expert.py` |
| **Venv** | `/srv/engie_ext/100_llm2graph/.venv/` |
| **7 outils** | query_darwin, execute_cypher, list_entity_types, list_signal_types, get_equipment_measures, list_farms, get_farm_measures |
| **Lancer** | `cd /srv/engie_ext/100_llm2graph && .venv/bin/python mcp_darwin_expert.py` |

---

## Arborescence des fichiers

```
/srv/engie_ext/100_llm2graph/
│
├── 00_data/                                    DONNEES
│   ├── darwin_graph_v5d_completed.json           graphe taxonomie (source)
│   ├── darwin_synonym_equivalences_v5d.json      synonymes
│   ├── darwin_decomposition.json                 familles de mesures
│   ├── farms_for_neo4j.json                      788 fermes + classes
│   └── sft_text_to_cypher.jsonl                  415 paires SFT (entrainement)
│
├── 50_docker/                                  DOCKER COMPOSE
│   ├── neo4j/docker-compose.yml                  Neo4j
│   └── vllm/docker-compose.yml                   vLLM
│
├── 90_models/                                  MODELES LLM
│   └── qwen25-0.5b-instruct/                    modele test (a remplacer)
│
├── .venv/                                      ENVIRONNEMENT PYTHON
│                                                 neo4j, mcp, httpx, langfuse
│
├── mcp_darwin_expert.py                        MCP SERVER
│
├── DARWIN_POUR_LES_DUMMIES.md                  DOCUMENTATION
├── MODOP_NEO4J.md
├── MODOP_VLLM.md
├── MODOP_LANGFUSE.md
├── MODOP_MCP_SERVER.md
├── MODOP_ARCHITECTURE.md                         (ce fichier)
├── TAXONOMIE_DARWIN_REFERENCE.md
└── TRAINING_PAIRS_TEXT_TO_CYPHER.md
```

---

## Acces reseau

### Depuis l'incus engie (ou SSH sur engie)

| Service | URL |
|---------|-----|
| Neo4j Browser | http://192.168.80.211:7474 |
| Neo4j Bolt | bolt://192.168.80.211:7687 |
| vLLM API | http://192.168.80.211:8100/v1 |
| Langfuse | http://127.0.0.1:3001 (proxy) |

### Depuis le reseau campus (sans SSH)

| Service | URL |
|---------|-----|
| Neo4j Browser | http://192.168.80.211:7474 |
| vLLM API | http://192.168.80.211:8100/v1 |
| Langfuse | http://192.168.0.203:3001 |
| MLflow | http://192.168.0.203:8050 |

### Proxy incus (hote → container)

Les services de l'hote sont accessibles depuis l'incus via des proxys :

| Service | Port dans l'incus | Cible sur l'hote |
|---------|-------------------|------------------|
| Langfuse | 127.0.0.1:3001 | 192.168.0.203:3001 |
| PostgreSQL | 127.0.0.1:5432 | 192.168.0.203:5432 |
| Ollama | 127.0.0.1:11435 | 192.168.0.203:11435 |

---

## Connexion SSH a l'incus

```bash
ssh dataia25@192.168.80.211
# Password: proj@engie
```

L'utilisateur `dataia25` est dans les groupes `sudo`, `engie`, `docker`.

---

## Commandes utiles

### Verifier que tout tourne

```bash
# Dans l'incus engie
docker ps                          # Neo4j + vLLM
curl http://192.168.80.211:8100/v1/models  # vLLM OK ?
curl http://192.168.80.211:7474          # Neo4j OK ?
curl http://127.0.0.1:3001         # Langfuse OK ?
```

### Redemarrer un service

```bash
# Neo4j
cd /srv/engie_ext/100_llm2graph/50_docker/neo4j && docker compose restart

# vLLM (voir MODOP_VLLM.md pour changer de modele)
docker restart vllm-darwin

# Langfuse (depuis l'hote corrin, pas l'incus)
cd /home/docker/langfuse && docker compose restart
```

### Logs

```bash
docker logs neo4j-darwin -f       # Neo4j
docker logs vllm-darwin -f        # vLLM
```

---

## Jour J : checklist

1. SSH sur l'incus engie : `ssh dataia25@192.168.80.211`
2. Verifier Docker : `docker ps` (Neo4j + vLLM doivent tourner)
3. Charger le meilleur modele fine-tune dans vLLM (voir MODOP_VLLM.md)
4. Tester : `curl http://192.168.80.211:8100/v1/models`
5. Lancer Gradio (Personne 3)
6. Lancer l'eval Langfuse (Personne 5)
7. Demo live
