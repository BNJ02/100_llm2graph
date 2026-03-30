# Mode operatoire vLLM -- Servir un modele fine-tune

## C'est quoi vLLM ?

vLLM est un serveur d'inference LLM haute performance. Il charge un modele
et expose une API compatible OpenAI. N'importe quel client (Python, curl,
Gradio, MCP Server...) peut l'interroger.

```
[Votre code / Gradio / MCP Server]
        |
        | POST /v1/chat/completions
        v
    [vLLM sur GPU 1]
        |
        v
    [Modele fine-tune]
```

---

## Acces

| | Valeur |
|---|---|
| **URL depuis l'incus** | http://192.168.80.211:8100/v1 |
| **Modele actuel** | Qwen2.5-0.5B-Instruct (test) |
| **GPU** | GPU 1 (RTX 3090, 24 Go) |
| **Docker** | Container `vllm-darwin` dans l'incus engie |

---

## Tester que vLLM fonctionne

### Lister les modeles

```bash
curl http://192.168.80.211:8100/v1/models
```

### Envoyer une question

```bash
curl -s http://192.168.80.211:8100/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "/models/qwen25-0.5b-instruct",
    "messages": [
      {"role": "system", "content": "Tu generes du Cypher Neo4j."},
      {"role": "user", "content": "Quels capteurs sur une eolienne ?"}
    ],
    "temperature": 0,
    "max_tokens": 200
  }'
```

### Depuis Python

```python
from openai import OpenAI

client = OpenAI(base_url="http://192.168.80.211:8100/v1", api_key="dummy")

response = client.chat.completions.create(
    model="/models/qwen25-0.5b-instruct",
    messages=[
        {"role": "system", "content": "Tu generes du Cypher Neo4j."},
        {"role": "user", "content": "Quels capteurs sur une eolienne ?"}
    ],
    temperature=0,
    max_tokens=200,
)
print(response.choices[0].message.content)
```

---

## Charger VOTRE modele fine-tune

### Etape 1 : Preparer le modele

Le modele doit etre au format **Hugging Face** (dossier avec `config.json`,
`model.safetensors` ou `model-*.safetensors`, `tokenizer.json`, etc.).

Deux cas :

**Cas A -- Full fine-tuning (modele complet)**

Votre script d'entrainement a sauvegarde un dossier complet. Il est pret.
Exemple : `/srv/engie_ext/92-models-gp/darwin_text2cypher_A_qwen25_15b_full/`

```
darwin_text2cypher_A_qwen25_15b_full/
  config.json
  model.safetensors        (ou model-00001-of-00002.safetensors...)
  tokenizer.json
  tokenizer_config.json
  special_tokens_map.json
  generation_config.json
```

**Cas B -- LoRA fine-tuning (adaptateurs seulement)**

Votre script a sauvegarde des adaptateurs LoRA (quelques Mo).
Il faut les **merger** avec le modele de base avant de servir avec vLLM.

```python
# Merger LoRA avec le modele de base
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import PeftModel

base = AutoModelForCausalLM.from_pretrained("Qwen/Qwen2.5-7B-Instruct")
model = PeftModel.from_pretrained(base, "/chemin/vers/lora_adapter")
merged = model.merge_and_unload()

# Sauvegarder le modele merge
merged.save_pretrained("/srv/engie_ext/100_llm2graph/90_models/mon_modele_merged")
tokenizer = AutoTokenizer.from_pretrained("Qwen/Qwen2.5-7B-Instruct")
tokenizer.save_pretrained("/srv/engie_ext/100_llm2graph/90_models/mon_modele_merged")
```

OU servir directement le LoRA avec vLLM (sans merger) :
```
--model Qwen/Qwen2.5-7B-Instruct --enable-lora --lora-modules mon_lora=/chemin/lora
```

### Etape 2 : Copier le modele dans 90_models

```bash
# Depuis l'incus engie
cp -r /chemin/vers/mon_modele /srv/engie_ext/100_llm2graph/90_models/mon_modele
```

Le dossier `90_models/` est monte en lecture dans le container vLLM.
Tout modele place ici est accessible dans vLLM sous `/models/mon_modele`.

### Etape 3 : Relancer vLLM avec le nouveau modele

```bash
# Arreter le container actuel
docker stop vllm-darwin && docker rm vllm-darwin

# Relancer avec le nouveau modele
docker run -d \
  --name vllm-darwin \
  --runtime=nvidia \
  -e NVIDIA_VISIBLE_DEVICES=1 \
  --shm-size 4g \
  -p 8100:8000 \
  -v /srv/engie_ext/100_llm2graph/90_models:/models:ro \
  vllm/vllm-openai:latest \
  --model /models/mon_modele \
  --dtype auto \
  --gpu-memory-utilization 0.80 \
  --max-model-len 2048 \
  --max-num-seqs 32 \
  --port 8000 \
  --trust-remote-code
```

### Etape 4 : Verifier

```bash
# Attendre ~30 secondes que le modele se charge
docker logs -f vllm-darwin
# Quand vous voyez "Started server process" c'est pret

# Tester
curl http://192.168.80.211:8100/v1/models
```

---

## Changer de modele rapidement

Pour switcher entre les 3 modeles fine-tunes (A, B, C) :

```bash
# Modele A (Qwen2.5-1.5B full)
docker stop vllm-darwin && docker rm vllm-darwin
docker run -d --name vllm-darwin --runtime=nvidia -e NVIDIA_VISIBLE_DEVICES=1 \
  --shm-size 4g -p 8100:8000 -v /srv/engie_ext/100_llm2graph/90_models:/models:ro \
  vllm/vllm-openai:latest \
  --model /models/darwin_text2cypher_A_qwen25_15b_full \
  --dtype auto --gpu-memory-utilization 0.80 --max-model-len 2048 \
  --max-num-seqs 32 --port 8000 --trust-remote-code

# Modele B (Qwen2.5-7B LoRA merge)
docker stop vllm-darwin && docker rm vllm-darwin
docker run -d --name vllm-darwin --runtime=nvidia -e NVIDIA_VISIBLE_DEVICES=1 \
  --shm-size 4g -p 8100:8000 -v /srv/engie_ext/100_llm2graph/90_models:/models:ro \
  vllm/vllm-openai:latest \
  --model /models/darwin_text2cypher_B_qwen25_7b_lora \
  --dtype auto --gpu-memory-utilization 0.90 --max-model-len 2048 \
  --max-num-seqs 16 --port 8000 --trust-remote-code

# Modele C (Qwen2.5-14B)
docker stop vllm-darwin && docker rm vllm-darwin
docker run -d --name vllm-darwin --runtime=nvidia -e NVIDIA_VISIBLE_DEVICES=1 \
  --shm-size 8g -p 8100:8000 -v /srv/engie_ext/100_llm2graph/90_models:/models:ro \
  vllm/vllm-openai:latest \
  --model /models/darwin_text2cypher_C_qwen25_14b_qlora \
  --dtype auto --gpu-memory-utilization 0.95 --max-model-len 1024 \
  --max-num-seqs 8 --port 8000 --trust-remote-code
```

**Attention a la VRAM** (GPU 1 = 24 Go) :

| Modele | Taille | VRAM estimee | max-num-seqs |
|--------|--------|-------------|--------------|
| Qwen2.5-0.5B | 1 Go | ~2 Go | 32 |
| Qwen2.5-1.5B | 3 Go | ~5 Go | 32 |
| Qwen2.5-7B | 14 Go | ~18 Go | 16 |
| Qwen2.5-14B (4bit) | 8 Go | ~12 Go | 8 |
| Qwen2.5-14B (bf16) | 28 Go | NE TIENT PAS | - |

Pour le 14B, il faut quantizer en 4-bit (GPTQ ou AWQ) ou utiliser
`--quantization awq` si le modele est au format AWQ.

---

## Ou placer les modeles

```
/srv/engie_ext/100_llm2graph/90_models/
  qwen25-0.5b-instruct/            <-- modele test (deja la)
  darwin_text2cypher_A_qwen25_15b_full/   <-- vos modeles fine-tunes ici
  darwin_text2cypher_B_qwen25_7b_lora/
  darwin_text2cypher_C_qwen25_14b_qlora/
```

Les modeles deja fine-tunes par l'equipe sont aussi dans :
`/srv/engie_ext/92-models-gp/` — vous pouvez les copier ou creer un symlink.

---

## Logs et debug

```bash
# Logs en temps reel
docker logs -f vllm-darwin

# Verifier la VRAM
nvidia-smi

# Si le modele ne charge pas (OOM)
# → Reduire --gpu-memory-utilization (ex: 0.70)
# → Reduire --max-model-len (ex: 1024)
# → Reduire --max-num-seqs (ex: 4)
# → Quantizer le modele

# Redemarrer
docker restart vllm-darwin
```

---

## API Reference rapide

L'API est 100% compatible OpenAI. Tout client OpenAI fonctionne.

### Chat completions (principal)
```
POST http://192.168.80.211:8100/v1/chat/completions
{
  "model": "/models/nom_du_modele",
  "messages": [{"role": "user", "content": "..."}],
  "temperature": 0,
  "max_tokens": 512
}
```

### Completions (texte brut)
```
POST http://192.168.80.211:8100/v1/completions
{
  "model": "/models/nom_du_modele",
  "prompt": "MATCH (e:EntityType",
  "max_tokens": 200
}
```

### Lister les modeles
```
GET http://192.168.80.211:8100/v1/models
```
