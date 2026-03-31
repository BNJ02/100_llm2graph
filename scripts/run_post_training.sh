#!/bin/bash
# Post-D-v4-training pipeline: merge, deploy, eval all 4 models, Langfuse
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
echo '[1/6] Merging D v4 LoRA adapter...'
echo '=========================================='
python3 merge_lora_D_v4.py 2>&1
echo ''

echo '=========================================='
echo '[2/6] Deploying D v4 to 90_models...'
echo '=========================================='
if [ -d "$MODELS_90/darwin_text2cypher_D_qwen3_8b_merged_v4" ]; then
    echo 'Already exists, removing old version...'
    rm -rf "$MODELS_90/darwin_text2cypher_D_qwen3_8b_merged_v4"
fi
mv "$MODELS_92/darwin_text2cypher_D_qwen3_8b_merged_v4" "$MODELS_90/"
echo "Deployed! Contents:"
ls -la "$MODELS_90/darwin_text2cypher_D_qwen3_8b_merged_v4/"
echo ''

# Clean LoRA adapter to save disk
echo 'Cleaning LoRA adapter from 92-models-gp...'
rm -rf "$MODELS_92/darwin_text2cypher_D_qwen3_8b_lora_v4"
echo ''

echo '=========================================='
echo '[3/6] Eval: A v3 (Qwen2.5-1.5B full)'
echo '=========================================='
python3 eval_inference_v4_json.py     --model "$MODELS_90/darwin_text2cypher_A_qwen25_15b_full_v3"     --tag ft_A_v3 --format cypher --gpu 0 2>&1
echo ''

echo '=========================================='
echo '[4/6] Eval: B v3 (Qwen2.5-7B LoRA)'
echo '=========================================='
python3 eval_inference_v4_json.py     --model "$MODELS_90/darwin_text2cypher_B_qwen25_7b_merged_v3"     --tag ft_B_v3 --format cypher --gpu 0 2>&1
echo ''

echo '=========================================='
echo '[5/6] Eval: E v4 (Qwen3-4B LoRA)'
echo '=========================================='
python3 eval_inference_v4_json.py     --model "$MODELS_90/darwin_text2cypher_E_qwen3_4b_merged_v4"     --tag ft_E_v4 --format json --gpu 0 2>&1
echo ''

echo '=========================================='
echo '[6/6] Eval: D v4 (Qwen3-8B LoRA)'
echo '=========================================='
python3 eval_inference_v4_json.py     --model "$MODELS_90/darwin_text2cypher_D_qwen3_8b_merged_v4"     --tag ft_D_v4 --format json --gpu 0 2>&1
echo ''

echo '=========================================='
echo '[BONUS] Generating Langfuse dataset...'
echo '=========================================='
python3 generate_langfuse_dataset.py 2>&1
echo ''

echo '=========================================='
echo '[BONUS] Uploading to Langfuse...'
echo '=========================================='
python3 upload_langfuse_dataset.py 2>&1
echo ''

echo '=========================================='
echo 'ALL DONE!'
echo '=========================================='
df -h /srv/engie_ext/
ls -la "$MODELS_90/"
