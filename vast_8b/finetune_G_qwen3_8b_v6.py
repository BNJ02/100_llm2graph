#!/usr/bin/env python3
"""
Strategy G v6 — Qwen3-8B LoRA Fine-Tuning with tool calling (H100)
===================================================================
Method  : LoRA r=16, alpha=32
Model   : Qwen/Qwen3-8B (unified with thinking + tool calling)
GPU     : H100 80GB
Dataset : v6 enriched (single-tool + multi-tool + error recovery)
Format  : Multi-turn conversations with <tool_call> format
Est.    : ~20 min for 3 epochs on H100

Usage:
    pip install transformers>=4.57 peft>=0.18 "trl>=0.29" torch datasets
    python finetune_G_qwen3_8b_v6.py
"""

import os

import torch
from datasets import load_dataset
from peft import LoraConfig, TaskType, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer
from trl import SFTConfig, SFTTrainer

# ── Config ──────────────────────────────────────────────────
MODEL_NAME = "Qwen/Qwen3-8B"
DATASET_DIR = "./data"
OUTPUT_DIR = "./output/darwin_text2cypher_G_qwen3_8b_lora_v6"
RUN_NAME = "strategy_G_qwen3_8b_lora_r16_v6_toolcall"
GPU_ID = 0

LORA_R = 16
LORA_ALPHA = 32
LORA_DROPOUT = 0.05
LORA_TARGET = [
    "q_proj",
    "k_proj",
    "v_proj",
    "o_proj",
    "gate_proj",
    "up_proj",
    "down_proj",
]

os.environ["CUDA_VISIBLE_DEVICES"] = str(GPU_ID)
os.environ["TOKENIZERS_PARALLELISM"] = "false"

# ── Load dataset ────────────────────────────────────────────
print(f"[G v6] Loading enriched dataset from {DATASET_DIR}...")
dataset = load_dataset(
    "json",
    data_files={
        "train": f"{DATASET_DIR}/sft_train_v6_8b.jsonl",
        "test": f"{DATASET_DIR}/sft_test_v5_8b.jsonl",
    },
)
print(f"    Train: {len(dataset['train'])}  |  Test: {len(dataset['test'])}")

# ── Load model & tokenizer ─────────────────────────────────
print(f"[G v6] Loading {MODEL_NAME}...")
print("    (Downloading ~16 GB on first run)")
tokenizer = AutoTokenizer.from_pretrained(
    MODEL_NAME,
    trust_remote_code=True,
    padding_side="right",
)
if tokenizer.pad_token is None:
    tokenizer.pad_token = tokenizer.eos_token

model = AutoModelForCausalLM.from_pretrained(
    MODEL_NAME,
    torch_dtype=torch.bfloat16,
    device_map={"": 0},
    trust_remote_code=True,
)
model.config.use_cache = False

# ── Apply LoRA ──────────────────────────────────────────────
lora_config = LoraConfig(
    task_type=TaskType.CAUSAL_LM,
    r=LORA_R,
    lora_alpha=LORA_ALPHA,
    lora_dropout=LORA_DROPOUT,
    target_modules=LORA_TARGET,
    bias="none",
)
model = get_peft_model(model, lora_config)
model.print_trainable_parameters()

trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
total = sum(p.numel() for p in model.parameters())
print(
    f"    Trainable: {trainable / 1e6:.1f}M / {total / 1e6:.0f}M ({100 * trainable / total:.2f}%)"
)

# ── Training arguments (H100 optimized) ────────────────────
training_args = SFTConfig(
    output_dir=OUTPUT_DIR,
    run_name=RUN_NAME,
    # Training — H100 handles larger batches
    num_train_epochs=3,
    per_device_train_batch_size=8,
    gradient_accumulation_steps=2,  # effective batch = 16
    gradient_checkpointing=True,
    # Optimizer — full precision on H100
    learning_rate=2e-4,
    lr_scheduler_type="cosine",
    warmup_ratio=0.05,
    weight_decay=0.01,
    optim="adamw_torch",
    # Precision
    bf16=True,
    # Logging
    logging_steps=10,
    eval_strategy="epoch",
    save_strategy="epoch",
    save_total_limit=1,
    load_best_model_at_end=True,
    metric_for_best_model="eval_loss",
    # SFT — TRL 0.29: use max_length (NOT max_seq_length), no packing param
    max_length=1536,  # longer for multi-turn tool calling
    # No MLflow on vast.ai
    report_to="none",
)

# ── Trainer ─────────────────────────────────────────────────
trainer = SFTTrainer(
    model=model,
    args=training_args,
    train_dataset=dataset["train"],
    eval_dataset=dataset["test"],
    processing_class=tokenizer,
)

# ── Train ───────────────────────────────────────────────────
print("\n[G v6] Starting LoRA fine-tuning...")
print(f"    Model: {MODEL_NAME}")
print("    H100 config: batch=8, grad_accum=2, max_length=1536, optim=adamw_torch")
print("    Dataset: v6 enriched with multi-tool calling pairs")

train_result = trainer.train()

print(f"\n[G v6] Training loss: {train_result.training_loss:.4f}")
print(f"[G v6] Runtime: {train_result.metrics['train_runtime']:.0f}s")
print(f"[G v6] Samples/sec: {train_result.metrics['train_samples_per_second']:.1f}")

# ── Save LoRA adapter ──────────────────────────────────────
print(f"[G v6] Saving LoRA adapter to {OUTPUT_DIR}...")
model.save_pretrained(OUTPUT_DIR)
tokenizer.save_pretrained(OUTPUT_DIR)

# ── Merge (H100 has enough RAM) ────────────────────────────
print("\n[G v6] Merging LoRA into base model...")
del model, trainer
torch.cuda.empty_cache()

from peft import PeftModel

base = AutoModelForCausalLM.from_pretrained(
    MODEL_NAME,
    torch_dtype=torch.bfloat16,
    device_map="cpu",
    trust_remote_code=True,
)
lora_model = PeftModel.from_pretrained(base, OUTPUT_DIR)
merged = lora_model.merge_and_unload()

MERGED_DIR = "./output/darwin_text2cypher_G_qwen3_8b_merged_v6"
merged.save_pretrained(MERGED_DIR)
tokenizer.save_pretrained(MERGED_DIR)

import shutil

shutil.rmtree(OUTPUT_DIR, ignore_errors=True)

size_gb = sum(f.stat().st_size for f in os.scandir(MERGED_DIR) if f.is_file()) / 1e9
print(f"[G v6] Done! Merged model at {MERGED_DIR} ({size_gb:.1f} GB)")
print("\n    Pour recuperer le modele:")
print("    tar czf model_G_v6.tar.gz -C ./output darwin_text2cypher_G_qwen3_8b_merged_v6")
print("    # Puis scp vers corrin et copier dans l'incus")
