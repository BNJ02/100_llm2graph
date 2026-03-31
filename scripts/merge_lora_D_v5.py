#!/usr/bin/env python3
"""Merge LoRA adapter D v5 (Qwen3-8B) into full model for vLLM serving."""

import os
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import PeftModel

BASE_MODEL = "Qwen/Qwen3-8B"
ADAPTER_DIR = "/srv/engie_ext/92-models-gp/darwin_text2cypher_D_qwen3_8b_lora_v5"
MERGED_DIR = "/srv/engie_ext/92-models-gp/darwin_text2cypher_D_qwen3_8b_merged_v5"
GPU_ID = 0

os.environ["CUDA_VISIBLE_DEVICES"] = str(GPU_ID)

print(f"[merge D v5] Loading base model {BASE_MODEL}...")
tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL, trust_remote_code=True)
model = AutoModelForCausalLM.from_pretrained(
    BASE_MODEL,
    torch_dtype=torch.bfloat16,
    device_map={"": 0},
    trust_remote_code=True,
)

print(f"[merge D v5] Loading LoRA adapter from {ADAPTER_DIR}...")
model = PeftModel.from_pretrained(model, ADAPTER_DIR)

print("[merge D v5] Merging LoRA weights into base model...")
model = model.merge_and_unload()

print(f"[merge D v5] Saving merged model to {MERGED_DIR}...")
model.save_pretrained(MERGED_DIR)
tokenizer.save_pretrained(MERGED_DIR)
print(f"[merge D v5] Done! Merged model saved to {MERGED_DIR}")
