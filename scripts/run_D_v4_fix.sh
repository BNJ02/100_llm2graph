#!/bin/bash
# =============================================================================
# run_D_v4_fix.sh — Re-run D v4 after OOM fix
# =============================================================================
# Run AFTER overnight pipeline completes.
# Chains: D v4 training -> merge LoRA -> deploy -> eval D v4
# =============================================================================

set -euo pipefail

export HF_HOME="/srv/engie_ext/92-models-gp/hf_cache"
export CUDA_VISIBLE_DEVICES=0
export PYTORCH_CUDA_ALLOC_CONF="expandable_segments:True"
export TOKENIZERS_PARALLELISM=false
export MLFLOW_TRACKING_URI="sqlite:////home/dataia25/mlflow.db"

SCRIPTS_DIR="/srv/engie_ext/100_llm2graph/scripts"
MODELS_DIR="/srv/engie_ext/92-models-gp"
DEPLOY_DIR="/srv/engie_ext/100_llm2graph/90_models"

source /srv/engie_ext/.venv_cuda/bin/activate

ts() { date "+%Y-%m-%d %H:%M:%S"; }

echo "============================================================"
echo "  D v4 FIX — Qwen3-8B LoRA (OOM fix: max_length=768, adamw_8bit)"
echo "  Started: $(ts)"
echo "============================================================"

# ── Clean failed D v4 artifacts ─────────────────────────────
echo ""
echo "[$(ts)] Cleaning previous failed D v4 artifacts..."
rm -rf "$MODELS_DIR/darwin_text2cypher_D_qwen3_8b_lora_v4" 2>/dev/null || true
rm -rf "$MODELS_DIR/darwin_text2cypher_D_qwen3_8b_merged_v4" 2>/dev/null || true
echo "  Cleaned."

# ── Step 1: Train D v4 ─────────────────────────────────────
echo ""
echo "[$(ts)] STEP 1/4: Training D v4 (Qwen3-8B LoRA, max_length=768)..."
python3 "$SCRIPTS_DIR/finetune_D_qwen3_8b_v4.py"
echo "[$(ts)] STEP 1 COMPLETE: D v4 training done"

# ── Step 2: Merge LoRA ──────────────────────────────────────
echo ""
echo "[$(ts)] STEP 2/4: Merging D v4 LoRA adapter..."
python3 "$SCRIPTS_DIR/merge_lora_D_v4.py"
echo "[$(ts)] STEP 2 COMPLETE: D v4 merged"

# ── Step 3: Deploy ──────────────────────────────────────────
echo ""
echo "[$(ts)] STEP 3/4: Deploying D v4 to $DEPLOY_DIR..."
D_SRC="$MODELS_DIR/darwin_text2cypher_D_qwen3_8b_merged_v4"
D_DST="$DEPLOY_DIR/darwin_text2cypher_D_qwen3_8b_merged_v4"

if [ -d "$D_SRC" ]; then
    mv "$D_SRC" "$D_DST"
    echo "  Moved to $D_DST (saves disk space vs cp)"
    echo "  Size: $(du -sh "$D_DST" | cut -f1)"
else
    echo "  ERROR: $D_SRC not found!"
    exit 1
fi

# Clean LoRA checkpoints to save disk
rm -rf "$MODELS_DIR/darwin_text2cypher_D_qwen3_8b_lora_v4/checkpoint-"* 2>/dev/null || true
echo "[$(ts)] STEP 3 COMPLETE"

# ── Step 4: Eval D v4 ──────────────────────────────────────
echo ""
echo "[$(ts)] STEP 4/4: Evaluating D v4..."
python3 "$SCRIPTS_DIR/eval_inference_v4_json.py" --model "$D_DST" --tag ft_D_v4 --format json --gpu 0
echo "[$(ts)] STEP 4 COMPLETE"

# ── Summary ─────────────────────────────────────────────────
echo ""
echo "============================================================"
echo "  D v4 FIX COMPLETE — $(ts)"
echo "============================================================"

# Print ALL results (including what overnight pipeline produced)
echo ""
echo "=== ALL EVALUATION RESULTS ==="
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
echo "D v4 fix pipeline finished at $(ts). ALL models ready for morning review!"
