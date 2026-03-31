# Fine-tuning Qwen3-8B pour Darwin Text-to-Cypher (vast.ai)

## Contenu

```
data/
  sft_train_v6_8b.jsonl    # ~1563 paires (1353 v6 + 210 multi-tool)
  sft_test_v5_8b.jsonl     # ~146 paires (116 v5 + 30 multi-tool)
finetune_G_qwen3_8b_v6.py  # script de training
darwin_tools.py             # les 3 tools Python (pour reference)
darwin_agent.py             # boucle agent tool calling (pour reference)
agent_api.py                # FastAPI backend (pour reference)
README.md                   # ce fichier
```

## Lancer le fine-tuning

```bash
# 1. Installer les dependances
pip install transformers>=4.57 peft>=0.18 "trl>=0.29" torch datasets

# 2. Lancer (le modele Qwen3-8B sera telecharge automatiquement ~16 GB)
python finetune_G_qwen3_8b_v6.py

# 3. Attendre ~20 min sur H100
# Le modele merge sera dans ./output/darwin_text2cypher_G_qwen3_8b_merged_v6/
```

## Recuperer le modele

```bash
# Compresser
tar czf model_G_v6.tar.gz -C ./output darwin_text2cypher_G_qwen3_8b_merged_v6

# Telecharger vers corrin
scp model_G_v6.tar.gz julien@corrin:/tmp/

# Sur corrin: copier dans l'incus
cd /tmp && tar xzf model_G_v6.tar.gz
incus file push -r darwin_text2cypher_G_qwen3_8b_merged_v6 engie/srv/engie_ext/100_llm2graph/90_models/
```

## Deployer sur vLLM (dans l'incus engie)

```bash
docker stop vllm-darwin && docker rm vllm-darwin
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

## Deployer le backend agent (dans l'incus engie)

```bash
cd /srv/engie_ext/100_llm2graph
pip install fastapi uvicorn neo4j openai langfuse
uvicorn agent_api:app --host 0.0.0.0 --port 8200
```

## Tester

```bash
# Test vLLM
curl http://192.168.80.211:8100/v1/models

# Test agent
curl -X POST http://192.168.80.211:8200/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "Quels capteurs de temperature sur le generateur ?"}'
```

## Dataset

Le dataset enrichi contient :
- 1353 paires single-tool (v6 original) : question → 1 tool call → reponse
- ~210 paires multi-tool (nouvelles) :
  - Type A (60) : Diagnostic — 2-3 tool calls pour investiguer un probleme
  - Type B (40) : Comparaison — 2 get_farm_info pour comparer fermes/equipements
  - Type C (30) : Error recovery — search_entity quand le nom est incorrect
  - Type D (40) : Agregation — GROUP BY, statistiques, KPI
  - Type E (40) : Raisonnement — reponse detaillee avec explication du raisonnement

Format : conversations multi-tours avec <tool_call> pour Qwen3.

## Les 3 tools

1. **execute_cypher(query)** : requete Cypher libre sur Neo4j
2. **get_farm_info(farm_name)** : info complete d'une ferme (techno, mesures par signal)
3. **search_entity(keyword)** : recherche floue EntityType/Farm

## Resultats attendus

| Metrique | E v5 (4B) | D v5 (8B) | G v6 (8B, cible) |
|----------|-----------|-----------|-------------------|
| exact_match | 73.3% | 71.6% | > 75% |
| fuzzy_match | 79.3% | 78.4% | > 82% |
| neo4j_ok | 96.6% | 95.7% | > 97% |
