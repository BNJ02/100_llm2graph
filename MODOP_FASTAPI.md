# Mode operatoire FastAPI — Darwin Agent Backend

## C'est quoi ?

Le backend agent qui orchestre la boucle LLM + Neo4j.
Gradio et le MCP Server n'ont aucune logique — ils appellent FastAPI.

```
Gradio/MCP/curl
      |
      | POST /ask {"question": "..."}
      v
  FastAPI (darwin_agent)
      |         ^
      v         |
   vLLM  ------+  (le LLM demande des tool calls)
      |         ^
      v         |
   Neo4j ------+  (les tools executent les requetes)
      |
      v
  {"answer": "...", "entities": [...], "cypher_queries": [...]}
```

Le LLM decide quels outils appeler et combien de fois (max 5 iterations).
FastAPI execute les outils et renvoie les resultats au LLM jusqu'a la reponse finale.

---

## Acces

| | Valeur |
|---|---|
| **URL** | http://192.168.80.211:8200 |
| **Endpoint principal** | POST /ask |
| **Health check** | GET /health |
| **Docker** | Container `darwin-agent` dans l'incus engie |
| **Config** | `/srv/engie_ext/100_llm2graph/vast_8b/50_docker/agent/` |

---

## Les 3 tools

Le LLM peut appeler ces 3 fonctions via le tool calling :

| Tool | Arguments | Description |
|------|-----------|-------------|
| `execute_cypher` | `query: str` | Execute une requete Cypher libre sur Neo4j |
| `get_farm_info` | `farm_name: str` | Info complete d'une ferme (techno, mesures par signal) |
| `search_entity` | `keyword: str` | Recherche floue EntityType/Farm (pour typos, noms francais) |

Le LLM choisit seul quel tool appeler et avec quels arguments.

---

## Demarrer / Arreter

```bash
# Demarrer (Docker)
cd /srv/engie_ext/100_llm2graph/vast_8b/50_docker/agent
docker compose up -d --build

# Ou demarrer sans Docker (dev)
cd /srv/engie_ext/100_llm2graph/vast_8b
uvicorn agent_api:app --host 0.0.0.0 --port 8200

# Arreter
docker compose down

# Logs
docker logs darwin-agent -f

# Rebuild apres modif
docker compose up -d --build
```

---

## Tester

### Health check

```bash
curl http://192.168.80.211:8200/health
```

Reponse :
```json
{
  "status": "ok",
  "neo4j_ok": true,
  "vllm_ok": true,
  "latency_ms": 150
}
```

Si `vllm_ok: false` : vLLM n'est pas demarre. Lancer le container vLLM.
Si `neo4j_ok: false` : Neo4j est down. Verifier le container neo4j-darwin.

### Poser une question

```bash
curl -X POST http://192.168.80.211:8200/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "Quels capteurs de temperature sur le generateur ?"}'
```

Reponse :
```json
{
  "answer": "Le generateur dispose de 13 capteurs de temperature...",
  "cypher_queries": [
    "MATCH (e:EntityType {name: 'GENERATOR'})-[:HAS_CLASS]->(d)-[:IS_TYPE]->(s:SignalType {name: 'temperature'}) RETURN d.name ORDER BY d.name"
  ],
  "entities": ["GENERATOR"],
  "tool_calls": [
    {
      "name": "execute_cypher",
      "args": {"query": "MATCH ..."},
      "result": "[{\"name\": \"BearingShellTemperatureGenerator\"}, ...]"
    }
  ],
  "n_iterations": 1,
  "latency_ms": 2340
}
```

### Question complexe (multi-tool)

```bash
curl -X POST http://192.168.80.211:8200/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "L eolienne WIF_CAPLA ne produit pas, quels capteurs verifier ?"}'
```

Le LLM fait plusieurs appels :
1. `get_farm_info("WIF_CAPLA")` → info ferme
2. `execute_cypher("MATCH ... alarm ...")` → alarmes
3. Reponse finale avec diagnostic

### Depuis Python

```python
import requests

resp = requests.post(
    "http://192.168.80.211:8200/ask",
    json={"question": "Quelles fermes eoliennes ont des capteurs de vibration ?"}
)
data = resp.json()
print(data["answer"])
print(f"Tool calls: {data['n_iterations']}")
print(f"Latence: {data['latency_ms']}ms")
```

---

## Architecture des fichiers

```
vast_8b/
├── darwin_tools.py      ← les 3 fonctions Python (Neo4j)
├── darwin_agent.py      ← la boucle tool calling (vLLM + tools)
├── agent_api.py         ← FastAPI POST /ask + GET /health
└── 50_docker/agent/
    ├── Dockerfile
    └── docker-compose.yml
```

- `darwin_tools.py` : se connecte a Neo4j, execute les requetes
- `darwin_agent.py` : envoie les messages a vLLM avec les tools,
  execute les tool_calls, boucle jusqu'a la reponse finale
- `agent_api.py` : expose /ask et /health, gere CORS, Langfuse optionnel

---

## Variables d'environnement

| Variable | Defaut | Description |
|----------|--------|-------------|
| `NEO4J_URI` | bolt://192.168.80.211:7687 | URI Neo4j |
| `NEO4J_USER` | neo4j | User Neo4j |
| `NEO4J_PASSWORD` | darwin2026 | Password Neo4j |
| `VLLM_BASE_URL` | http://192.168.80.211:8100/v1 | URL vLLM |
| `LANGFUSE_PUBLIC_KEY` | (vide) | Si defini, active le tracing Langfuse |
| `LANGFUSE_SECRET_KEY` | (vide) | Secret key Langfuse |
| `LANGFUSE_HOST` | http://127.0.0.1:3001 | URL Langfuse |

---

## Prerequis

vLLM doit tourner avec le tool calling active :

```bash
docker run -d --name vllm-darwin --runtime=nvidia \
  -e NVIDIA_VISIBLE_DEVICES=1 --shm-size 4g -p 8100:8000 \
  -v /srv/engie_ext/100_llm2graph/90_models:/models:ro \
  vllm/vllm-openai:latest \
  --model /models/darwin_text2cypher_G_qwen3_8b_merged_v6 \
  --dtype auto --gpu-memory-utilization 0.90 \
  --max-model-len 2048 --max-num-seqs 16 \
  --port 8000 --trust-remote-code \
  --enable-auto-tool-choice --tool-call-parser hermes
```

Les flags importants :
- `--enable-auto-tool-choice` : active le tool calling
- `--tool-call-parser hermes` : format compatible Qwen3

---

## Comment Gradio s'y connecte

Gradio appelle simplement POST /ask :

```python
import requests

def traiter_question(question):
    resp = requests.post(
        "http://192.168.80.211:8200/ask",
        json={"question": question},
        timeout=60,
    )
    data = resp.json()
    return data["cypher_queries"], data["answer"], data["entities"]
```

Gradio n'a aucune logique agent — tout est dans FastAPI.

---

## Langfuse (observabilite)

Si les variables `LANGFUSE_PUBLIC_KEY` et `LANGFUSE_SECRET_KEY` sont definies,
chaque appel a /ask est trace dans Langfuse :
- La question du technicien
- Chaque tool call (nom, arguments, resultat)
- La reponse finale
- La latence totale

Visible dans Langfuse : http://192.168.0.203:3001

---

## Tests

```bash
cd /srv/engie_ext/100_llm2graph/vast_8b
uv run --with pytest --with httpx --with neo4j --with openai --with fastapi --with anyio --with uvicorn \
  python -m pytest test_tools.py test_agent_api.py -v
```

21 tests couvrent :
- Les 3 tools Neo4j (execute_cypher, get_farm_info, search_entity)
- Le format du dataset enrichi (1563 train, 146 test)
- La structure FastAPI (routes, modeles Pydantic)
- Le health check (Neo4j + vLLM)
