#!/bin/bash
# Runner script: A v3 training → B v3 training → LoRA merge → copy to 90_models
# Launch in tmux on GPU 0:
#   tmux new-session -d -s training 'bash /srv/engie_ext/100_llm2graph/scripts/run_v3_pipeline.sh'
# Monitor:
#   tmux attach -t training

set -e

export HF_HOME=/srv/engie_ext/92-models-gp/hf_cache
export CUDA_VISIBLE_DEVICES=0
VENV="/srv/engie_ext/.venv_cuda/bin/activate"
SCRIPTS="/srv/engie_ext/100_llm2graph/scripts"
MODELS="/srv/engie_ext/92-models-gp"
DEPLOY="/srv/engie_ext/100_llm2graph/90_models"
LOGS="/srv/engie_ext/100_llm2graph/scripts/logs"

source "$VENV"
mkdir -p "$LOGS"

echo "============================================="
echo "[$(date)] Starting v3 training pipeline"
echo "============================================="

# ── Step 1: Fine-tune A v3 (1.5B full FT, ~10 min) ────────────────────────────
echo ""
echo "[$(date)] Step 1/4: Fine-tuning A v3 (Qwen2.5-1.5B full FT)..."
python "$SCRIPTS/finetune_A_v3.py" 2>&1 | tee "$LOGS/finetune_A_v3.log"
echo "[$(date)] Step 1/4 complete!"

# ── Step 2: Fine-tune B v3 (7B LoRA, ~30 min) ─────────────────────────────────
echo ""
echo "[$(date)] Step 2/4: Fine-tuning B v3 (Qwen2.5-7B LoRA)..."
python "$SCRIPTS/finetune_B_v3.py" 2>&1 | tee "$LOGS/finetune_B_v3.log"
echo "[$(date)] Step 2/4 complete!"

# ── Step 3: Merge B v3 LoRA into full model (~5 min) ──────────────────────────
echo ""
echo "[$(date)] Step 3/4: Merging B v3 LoRA adapter into full model..."
python "$SCRIPTS/merge_lora_B_v3.py" 2>&1 | tee "$LOGS/merge_lora_B_v3.log"
echo "[$(date)] Step 3/4 complete!"

# ── Step 4: Copy to deployment dir ────────────────────────────────────────────
echo ""
echo "[$(date)] Step 4/4: Copying models to $DEPLOY..."
mkdir -p "$DEPLOY"

# A v3 — full model, serve directly
echo "  Copying A v3 (1.5B full FT)..."
cp -r "$MODELS/darwin_text2cypher_A_qwen25_15b_full_v3" "$DEPLOY/"

# B v3 — merged model, serve directly
echo "  Copying B v3 (7B merged)..."
cp -r "$MODELS/darwin_text2cypher_B_qwen25_7b_merged_v3" "$DEPLOY/"

echo "[$(date)] Step 4/4 complete!"

echo ""
echo "============================================="
echo "[$(date)] v3 pipeline complete!"
echo "============================================="
echo "Models ready for vLLM serving in: $DEPLOY"
echo "  - darwin_text2cypher_A_qwen25_15b_full_v3"
echo "  - darwin_text2cypher_B_qwen25_7b_merged_v3"
ls -lh "$DEPLOY/"
