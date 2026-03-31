#!/usr/bin/env python3
"""
Merge LoRA adapter for Strategy F v6 (Qwen3-4B-Instruct-2507)
and move the merged model to 90_models/ for vLLM serving.
"""

import os
import shutil
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import PeftModel

os.environ["HF_HOME"] = "/srv/engie_ext/92-models-gp/hf_cache"

BASE_MODEL = "Qwen/Qwen3-4B-Instruct-2507"
LORA_DIR = "/srv/engie_ext/92-models-gp/darwin_text2cypher_F_qwen3_4b_instruct_lora_v6"
MERGED_DIR = (
    "/srv/engie_ext/92-models-gp/darwin_text2cypher_F_qwen3_4b_instruct_merged_v6"
)
DEPLOY_DIR = "/srv/engie_ext/100_llm2graph/90_models/darwin_text2cypher_F_qwen3_4b_instruct_merged_v6"

print(f"[F v6] Loading base model {BASE_MODEL}...")
base_model = AutoModelForCausalLM.from_pretrained(
    BASE_MODEL,
    torch_dtype=torch.bfloat16,
    device_map="cpu",
    trust_remote_code=True,
)
tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL, trust_remote_code=True)

print(f"[F v6] Loading LoRA adapter from {LORA_DIR}...")
model = PeftModel.from_pretrained(base_model, LORA_DIR)

print("[F v6] Merging LoRA weights into base model...")
merged = model.merge_and_unload()

print(f"[F v6] Saving merged model to {MERGED_DIR}...")
merged.save_pretrained(MERGED_DIR)
tokenizer.save_pretrained(MERGED_DIR)

print(f"[F v6] Moving merged model to {DEPLOY_DIR}...")
if os.path.exists(DEPLOY_DIR):
    shutil.rmtree(DEPLOY_DIR)
shutil.move(MERGED_DIR, DEPLOY_DIR)

# Clean up LoRA adapter to save disk space
print(f"[F v6] Cleaning up LoRA adapter at {LORA_DIR}...")
shutil.rmtree(LORA_DIR, ignore_errors=True)

print(f"[F v6] Done! Merged model deployed to {DEPLOY_DIR}")
print(
    f"    Size: {sum(f.stat().st_size for f in os.scandir(DEPLOY_DIR) if f.is_file()) / 1e9:.1f} GB"
)
