#!/bin/bash
# =============================================================================
# run_overnight.sh — Complete overnight pipeline for Darwin Text-to-Cypher
# =============================================================================
# Chains ALL remaining tasks:
#   1. Train E v4 (Qwen3-4B LoRA) + merge + deploy
#   2. Train D v4 (Qwen3-8B LoRA) + merge + deploy
#   3. Evaluate ALL 4 models (A v3, B v3, D v4, E v4)
#   4. Generate Langfuse eval dataset + upload
#   5. Print summary
#
# Usage: bash run_overnight.sh 2>&1 | tee logs/run_overnight.log
# =============================================================================

set -euo pipefail

# ── Environment ─────────────────────────────────────────────
export HF_HOME="/srv/engie_ext/92-models-gp/hf_cache"
export CUDA_VISIBLE_DEVICES=0
export PYTORCH_CUDA_ALLOC_CONF="expandable_segments:True"
export TOKENIZERS_PARALLELISM=false
export MLFLOW_TRACKING_URI="sqlite:////home/dataia25/mlflow.db"

SCRIPTS_DIR="/srv/engie_ext/100_llm2graph/scripts"
MODELS_DIR="/srv/engie_ext/92-models-gp"
DEPLOY_DIR="/srv/engie_ext/100_llm2graph/90_models"
DATA_DIR="/srv/engie_ext/100_llm2graph/00_data"
VENV="/srv/engie_ext/.venv_cuda/bin/activate"

source "$VENV"

ts() { date "+%Y-%m-%d %H:%M:%S"; }

echo "============================================================"
echo "  OVERNIGHT PIPELINE — Darwin Text-to-Cypher"
echo "  Started: $(ts)"
echo "============================================================"

# ── Step 1: Train E v4 (Qwen3-4B LoRA) ─────────────────────
echo ""
echo "[$(ts)] STEP 1/5: Training Strategy E v4 (Qwen3-4B LoRA r=16)..."
rm -rf "$MODELS_DIR/darwin_text2cypher_E_qwen3_4b_lora_v4" 2>/dev/null || true
rm -rf "$MODELS_DIR/darwin_text2cypher_E_qwen3_4b_full_v4" 2>/dev/null || true
python3 "$SCRIPTS_DIR/finetune_E_qwen3_4b_v4.py"
echo "[$(ts)] E v4 training done. Merging LoRA..."
python3 "$SCRIPTS_DIR/merge_lora_E_v4.py"
echo "[$(ts)] E v4 merged. Deploying..."

E_SRC="$MODELS_DIR/darwin_text2cypher_E_qwen3_4b_merged_v4"
E_DST="$DEPLOY_DIR/darwin_text2cypher_E_qwen3_4b_merged_v4"
if [ -d "$E_SRC" ]; then
    mv "$E_SRC" "$E_DST"
    echo "  Deployed to $E_DST ($(du -sh "$E_DST" | cut -f1))"
fi
# Clean checkpoints + LoRA adapter
rm -rf "$MODELS_DIR/darwin_text2cypher_E_qwen3_4b_lora_v4" 2>/dev/null || true
echo "[$(ts)] STEP 1 COMPLETE"

# ── Step 2: Train D v4 (Qwen3-8B LoRA) ─────────────────────
echo ""
echo "[$(ts)] STEP 2/5: Training Strategy D v4 (Qwen3-8B LoRA r=16, OOM fix)..."
rm -rf "$MODELS_DIR/darwin_text2cypher_D_qwen3_8b_lora_v4" 2>/dev/null || true
rm -rf "$MODELS_DIR/darwin_text2cypher_D_qwen3_8b_merged_v4" 2>/dev/null || true
python3 "$SCRIPTS_DIR/finetune_D_qwen3_8b_v4.py"
echo "[$(ts)] D v4 training done. Merging LoRA..."
python3 "$SCRIPTS_DIR/merge_lora_D_v4.py"
echo "[$(ts)] D v4 merged. Deploying..."

D_SRC="$MODELS_DIR/darwin_text2cypher_D_qwen3_8b_merged_v4"
D_DST="$DEPLOY_DIR/darwin_text2cypher_D_qwen3_8b_merged_v4"
if [ -d "$D_SRC" ]; then
    mv "$D_SRC" "$D_DST"
    echo "  Deployed to $D_DST ($(du -sh "$D_DST" | cut -f1))"
fi
# Clean LoRA adapter
rm -rf "$MODELS_DIR/darwin_text2cypher_D_qwen3_8b_lora_v4" 2>/dev/null || true
echo "[$(ts)] STEP 2 COMPLETE"

# ── Step 3: Evaluate ALL models ─────────────────────────────
echo ""
echo "[$(ts)] STEP 3/5: Running inference evaluations..."

EVAL_SCRIPT="$SCRIPTS_DIR/eval_inference_v4_json.py"

# Model paths
MODEL_A_V3="$DEPLOY_DIR/darwin_text2cypher_A_qwen25_15b_full_v3"
MODEL_B_V3="$DEPLOY_DIR/darwin_text2cypher_B_qwen25_7b_merged_v3"
MODEL_D_V4="$DEPLOY_DIR/darwin_text2cypher_D_qwen3_8b_merged_v4"
MODEL_E_V4="$DEPLOY_DIR/darwin_text2cypher_E_qwen3_4b_merged_v4"

for tag_model_fmt in \
    "ft_A_v3|$MODEL_A_V3|cypher" \
    "ft_B_v3|$MODEL_B_V3|cypher" \
    "ft_D_v4|$MODEL_D_V4|json" \
    "ft_E_v4|$MODEL_E_V4|json"; do

    IFS='|' read -r tag model fmt <<< "$tag_model_fmt"
    echo ""
    echo "  [$(ts)] Eval: $tag ($fmt)..."
    if [ -d "$model" ]; then
        python3 "$EVAL_SCRIPT" --model "$model" --tag "$tag" --format "$fmt" --gpu 0
        echo "  [$(ts)] $tag DONE"
    else
        echo "  WARNING: $model not found, skipping $tag"
    fi
done

echo "[$(ts)] STEP 3 COMPLETE"

# ── Step 4: Langfuse ────────────────────────────────────────
echo ""
echo "[$(ts)] STEP 4/5: Generating + uploading Langfuse dataset..."

python3 << PYEOF
import json
from neo4j import GraphDatabase

TEST_JSONL = "/srv/engie_ext/100_llm2graph/00_data/sft_test_v3.jsonl"
OUTPUT_JSONL = "/srv/engie_ext/100_llm2graph/00_data/langfuse_eval_dataset.jsonl"

driver = GraphDatabase.driver("bolt://localhost:7687", auth=("neo4j", "darwin2026"))

def execute_cypher(cypher):
    try:
        with driver.session() as session:
            result = session.run(cypher)
            records = [dict(r) for r in result]
            return {"success": True, "count": len(records)}
    except Exception as e:
        return {"success": False, "count": 0}

def classify_difficulty(cypher):
    c = cypher.upper()
    score = 0
    if "WHERE" in c: score += 1
    if "COUNT" in c or "SUM" in c: score += 1
    if "WITH" in c: score += 1
    if "COLLECT" in c: score += 1
    if c.count("MATCH") > 1: score += 1
    if "EQUIVALENT" in c: score += 2
    if "CONTAINS" in c or "STARTS WITH" in c: score += 1
    return "facile" if score <= 1 else ("moyen" if score <= 3 else "complexe")

pairs = []
with open(TEST_JSONL) as f:
    for line in f:
        d = json.loads(line)
        pairs.append({
            "question": d["messages"][1]["content"],
            "cypher": d["messages"][2]["content"].strip()
        })

print(f"Processing {len(pairs)} test pairs...")
items = []
for p in pairs:
    result = execute_cypher(p["cypher"])
    items.append({
        "question": p["question"],
        "cypher_reference": p["cypher"],
        "difficulte": classify_difficulty(p["cypher"]),
        "neo4j_result_count": result["count"],
        "neo4j_success": result["success"]
    })

with open(OUTPUT_JSONL, "w") as f:
    for item in items:
        f.write(json.dumps(item, ensure_ascii=False) + "\n")

driver.close()
print(f"Saved {len(items)} items to {OUTPUT_JSONL}")
PYEOF

echo "  Uploading to Langfuse..."
python3 << 'PYEOF'
import json, os

os.environ["LANGFUSE_PUBLIC_KEY"] = "pk-lf-darwin-2026"
os.environ["LANGFUSE_SECRET_KEY"] = "sk-lf-darwin-2026"
os.environ["LANGFUSE_HOST"] = "http://127.0.0.1:3001"

from langfuse import Langfuse
langfuse = Langfuse()

try:
    langfuse.create_dataset(name="eval_text_to_cypher_v3")
    print("  Created dataset: eval_text_to_cypher_v3")
except Exception as e:
    print(f"  Dataset may already exist: {e}")

with open("/srv/engie_ext/100_llm2graph/00_data/langfuse_eval_dataset.jsonl") as f:
    items = [json.loads(line) for line in f]

for i, item in enumerate(items):
    langfuse.create_dataset_item(
        dataset_name="eval_text_to_cypher_v3",
        input={"question": item["question"]},
        expected_output={"cypher_reference": item["cypher_reference"]},
        metadata={
            "index": i,
            "difficulte": item["difficulte"],
            "neo4j_result_count": item["neo4j_result_count"]
        }
    )

langfuse.flush()
print(f"  {len(items)} items uploaded to Langfuse")
PYEOF

echo "[$(ts)] STEP 4 COMPLETE"

# ── Step 5: Summary ─────────────────────────────────────────
echo ""
echo "============================================================"
echo "  OVERNIGHT PIPELINE COMPLETE — $(ts)"
echo "============================================================"
echo ""
echo "=== EVALUATION RESULTS ==="

python3 << 'PYEOF'
import json, os

results_dir = "/srv/engie_ext/100_llm2graph/00_data/eval_results"
tags = ["ft_A_v3", "ft_B_v3", "ft_D_v4", "ft_E_v4"]

header = f"{'Model':<20s} {'Exact%':>7s} {'Neo4jOK%':>9s} {'Valid%':>7s} {'P50(s)':>7s} {'JSONok%':>8s}"
print(header)
print("-" * 60)

for tag in tags:
    path = os.path.join(results_dir, f"{tag}.json")
    if not os.path.exists(path):
        print(f"{tag:<20s} -- NOT FOUND --")
        continue
    with open(path) as f:
        data = json.load(f)
    s = data["summary"]
    json_pct = s.get("json_valid_pct", "N/A")
    json_str = f"{json_pct:>7s}" if isinstance(json_pct, str) else f"{json_pct:>7.1f}"
    print(f"{tag:<20s} {s['exact_match_pct']:>7.1f} {s['neo4j_ok_pct']:>9.1f} {s['cypher_valid_pct']:>7.1f} {s['latency_p50_s']:>7.2f} {json_str}")
PYEOF

echo ""
echo "=== DISK USAGE ==="
df -h /srv/engie_ext | tail -1
echo ""
echo "=== DEPLOYED MODELS ==="
du -sh "$DEPLOY_DIR"/*/ 2>/dev/null
echo ""
echo "Pipeline finished at $(ts). Ready for morning review!"
