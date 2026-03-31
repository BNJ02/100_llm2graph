#!/bin/bash
# Pipeline v5: improve dataset → train E+D → merge → deploy → eval
set -e

export HF_HOME=/srv/engie_ext/92-models-gp/hf_cache
export MLFLOW_TRACKING_URI=sqlite:////home/dataia25/mlflow.db
export CUDA_VISIBLE_DEVICES=0

SCRIPTS=/srv/engie_ext/100_llm2graph/scripts
MODELS_92=/srv/engie_ext/92-models-gp
MODELS_90=/srv/engie_ext/100_llm2graph/90_models

cd $SCRIPTS
source /srv/engie_ext/.venv_cuda/bin/activate

echo '=========================================='
echo '[1/8] Generate v5 dataset (normalize + enrich)...'
echo '=========================================='
python3 improve_dataset_v5.py 2>&1
echo ''

echo '=========================================='
echo '[2/8] Train E v5 (Qwen3-4B LoRA) ~35 min...'
echo '=========================================='
python3 finetune_E_qwen3_4b_v5.py 2>&1
echo ''

echo '=========================================='
echo '[3/8] Merge E v5 LoRA...'
echo '=========================================='
python3 merge_lora_E_v5.py 2>&1
echo ''

echo '=========================================='
echo '[4/8] Deploy E v5 to 90_models...'
echo '=========================================='
rm -rf "$MODELS_90/darwin_text2cypher_E_qwen3_4b_merged_v5" 2>/dev/null || true
mv "$MODELS_92/darwin_text2cypher_E_qwen3_4b_merged_v5" "$MODELS_90/"
rm -rf "$MODELS_92/darwin_text2cypher_E_qwen3_4b_lora_v5"
echo "E v5 deployed and LoRA cleaned"
echo ''

echo '=========================================='
echo '[5/8] Train D v5 (Qwen3-8B LoRA) ~55 min...'
echo '=========================================='
python3 finetune_D_qwen3_8b_v5.py 2>&1
echo ''

echo '=========================================='
echo '[6/8] Merge D v5 LoRA...'
echo '=========================================='
python3 merge_lora_D_v5.py 2>&1
echo ''

echo '=========================================='
echo '[7/8] Deploy D v5 to 90_models...'
echo '=========================================='
rm -rf "$MODELS_90/darwin_text2cypher_D_qwen3_8b_merged_v5" 2>/dev/null || true
mv "$MODELS_92/darwin_text2cypher_D_qwen3_8b_merged_v5" "$MODELS_90/"
rm -rf "$MODELS_92/darwin_text2cypher_D_qwen3_8b_lora_v5"
echo "D v5 deployed and LoRA cleaned"
echo ''

echo '=========================================='
echo '[8/8] Eval all models...'
echo '=========================================='
echo '--- E v5 ---'
python3 eval_inference_v4_json.py \
    --model "$MODELS_90/darwin_text2cypher_E_qwen3_4b_merged_v5" \
    --tag ft_E_v5 --format json --gpu 0 2>&1
echo ''

echo '--- D v5 ---'
python3 eval_inference_v4_json.py \
    --model "$MODELS_90/darwin_text2cypher_D_qwen3_8b_merged_v5" \
    --tag ft_D_v5 --format json --gpu 0 2>&1
echo ''

echo '=========================================='
echo 'ALL DONE!'
echo '=========================================='
df -h /srv/engie_ext/
ls -la "$MODELS_90/"
