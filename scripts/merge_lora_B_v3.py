#!/usr/bin/env python3
"""
Merge LoRA adapter B v3 into full model for vLLM serving.
Loads base Qwen2.5-7B + LoRA adapter, merges, saves as standalone model.
"""

import os
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import PeftModel

# ── Config ─────────────────────────────────────────────────────────────────────
BASE_MODEL = "Qwen/Qwen2.5-7B-Instruct"
ADAPTER_DIR = "/srv/engie_ext/92-models-gp/darwin_text2cypher_B_qwen25_7b_lora_v3"
MERGED_DIR = "/srv/engie_ext/92-models-gp/darwin_text2cypher_B_qwen25_7b_merged_v3"
GPU_ID = 0

os.environ["CUDA_VISIBLE_DEVICES"] = str(GPU_ID)

# ── Load base model ───────────────────────────────────────────────────────────
print(f"[merge] Loading base model {BASE_MODEL}...")
tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL, trust_remote_code=True)
model = AutoModelForCausalLM.from_pretrained(
    BASE_MODEL,
    torch_dtype=torch.bfloat16,
    device_map={"": 0},
    trust_remote_code=True,
)

# ── Load & merge LoRA adapter ─────────────────────────────────────────────────
print(f"[merge] Loading LoRA adapter from {ADAPTER_DIR}...")
model = PeftModel.from_pretrained(model, ADAPTER_DIR)

print("[merge] Merging LoRA weights into base model...")
model = model.merge_and_unload()

# ── Save merged model ─────────────────────────────────────────────────────────
print(f"[merge] Saving merged model to {MERGED_DIR}...")
model.save_pretrained(MERGED_DIR)
tokenizer.save_pretrained(MERGED_DIR)
print(f"[merge] Done! Merged model saved to {MERGED_DIR}")
print(f"    This model can be served directly by vLLM (no adapter needed)")
