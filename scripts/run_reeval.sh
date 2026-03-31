#!/bin/bash
set -e
export HF_HOME=/srv/engie_ext/92-models-gp/hf_cache
export MLFLOW_TRACKING_URI=sqlite:////home/dataia25/mlflow.db
export CUDA_VISIBLE_DEVICES=0
source /srv/engie_ext/.venv_cuda/bin/activate
cd /srv/engie_ext/100_llm2graph/scripts

MODELS_90=/srv/engie_ext/100_llm2graph/90_models
V5_TEST=/srv/engie_ext/100_llm2graph/00_data/sft_test_v5_json.jsonl

echo '=========================================='
echo '[1/4] Re-eval E v5 with v5 test set'
echo '=========================================='
python3 eval_inference_v4_json.py     --model "$MODELS_90/darwin_text2cypher_E_qwen3_4b_merged_v5"     --tag ft_E_v5_testv5 --format json --gpu 0     --test-file "$V5_TEST" 2>&1
echo ''

echo '=========================================='
echo '[2/4] Re-eval D v5 with v5 test set'
echo '=========================================='
python3 eval_inference_v4_json.py     --model "$MODELS_90/darwin_text2cypher_D_qwen3_8b_merged_v5"     --tag ft_D_v5_testv5 --format json --gpu 0     --test-file "$V5_TEST" 2>&1
echo ''

echo '=========================================='
echo '[3/4] Re-eval E v4 (fuzzy_match)'
echo '=========================================='
python3 eval_inference_v4_json.py     --model "$MODELS_90/darwin_text2cypher_E_qwen3_4b_merged_v4"     --tag ft_E_v4_fuzzy --format json --gpu 0 2>&1
echo ''

echo '=========================================='
echo '[4/4] Re-eval D v4 (fuzzy_match)'
echo '=========================================='
python3 eval_inference_v4_json.py     --model "$MODELS_90/darwin_text2cypher_D_qwen3_8b_merged_v4"     --tag ft_D_v4_fuzzy --format json --gpu 0 2>&1
echo ''

echo '=========================================='
echo 'ALL RE-EVALS DONE!'
echo '=========================================='
