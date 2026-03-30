#!/usr/bin/env python3
"""
Strategy A — Qwen2.5-1.5B Full Fine-Tuning
===========================================
Method  : Full parameter fine-tuning (no LoRA)
Model   : Qwen/Qwen2.5-1.5B-Instruct
GPU     : GPU 0 (RTX 3090 24GB)
Est.    : ~30 min for 3 epochs on 1036 pairs
"""

import os
import mlflow
import torch
from datasets import load_dataset
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    TrainingArguments,
)
from trl import SFTTrainer, SFTConfig

# ── Config ─────────────────────────────────────────────────────────────────────
MODEL_NAME   = "Qwen/Qwen2.5-1.5B-Instruct"
DATASET_DIR  = "/srv/engie_ext/100_llm2graph/00_data"
OUTPUT_DIR   = "/srv/engie_ext/92-models-gp/darwin_text2cypher_A_qwen25_15b_full_v2"
RUN_NAME     = "strategy_A_qwen25_1.5b_full_ft_v2"
STRATEGY     = "A"
GPU_ID       = 0

os.environ["CUDA_VISIBLE_DEVICES"] = str(GPU_ID)
os.environ["TOKENIZERS_PARALLELISM"] = "false"

# ── MLflow ─────────────────────────────────────────────────────────────────────
MLFLOW_URI = os.environ.get("MLFLOW_TRACKING_URI", "sqlite:////home/dataia25/mlflow.db")
mlflow.set_tracking_uri(MLFLOW_URI)
mlflow.set_experiment("darwin-text-to-cypher-sft")

# ── Load dataset ───────────────────────────────────────────────────────────────
print(f"[A] Loading dataset from {DATASET_DIR}...")
dataset = load_dataset(
    "json",
    data_files={
        "train": f"{DATASET_DIR}/sft_train_v2.jsonl",
        "test":  f"{DATASET_DIR}/sft_test_v2.jsonl",
    },
)
print(f"    Train: {len(dataset['train'])}  |  Test: {len(dataset['test'])}")

# ── Load model & tokenizer ─────────────────────────────────────────────────────
print(f"[A] Loading {MODEL_NAME}...")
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
model.config.use_cache = False  # Disable KV cache for training
print(f"    Parameters: {sum(p.numel() for p in model.parameters()) / 1e6:.0f}M")

# ── Training arguments ─────────────────────────────────────────────────────────
training_args = SFTConfig(
    output_dir=OUTPUT_DIR,
    run_name=RUN_NAME,
    # Training
    num_train_epochs=3,
    per_device_train_batch_size=4,
    gradient_accumulation_steps=2,
    gradient_checkpointing=True,
    # Optimizer
    learning_rate=2e-5,
    lr_scheduler_type="cosine",
    warmup_ratio=0.05,
    weight_decay=0.01,
    # Precision
    bf16=True,
    # Logging
    logging_steps=10,
    eval_strategy="epoch",
    save_strategy="epoch",
    load_best_model_at_end=True,
    metric_for_best_model="eval_loss",
    # SFT
    max_length=768,
    
    # Reporting
    report_to="mlflow",
)

# ── Trainer ────────────────────────────────────────────────────────────────────
trainer = SFTTrainer(
    model=model,
    args=training_args,
    train_dataset=dataset["train"],
    eval_dataset=dataset["test"],
    processing_class=tokenizer,
)

# ── Train ──────────────────────────────────────────────────────────────────────
print(f"\n[A] Starting full fine-tuning of {MODEL_NAME}...")
with mlflow.start_run(run_name=RUN_NAME) as run:
    mlflow.log_params({
        "strategy": STRATEGY,
        "model": MODEL_NAME,
        "method": "full_fine_tuning",
        "epochs": 3,
        "batch_size": 4,
        "grad_accum": 2,
        "lr": 2e-5,
        "max_length": 768,
        "train_size": len(dataset["train"]),
        "test_size": len(dataset["test"]),
        "gpu": f"RTX_3090_GPU{GPU_ID}",
    })

    train_result = trainer.train()

    mlflow.log_metrics({
        "train_loss": train_result.training_loss,
        "train_runtime_sec": train_result.metrics["train_runtime"],
        "train_samples_per_sec": train_result.metrics["train_samples_per_second"],
    })
    print(f"\n[A] Run ID: {run.info.run_id}")

# ── Save ───────────────────────────────────────────────────────────────────────
print(f"[A] Saving model to {OUTPUT_DIR}...")
trainer.save_model(OUTPUT_DIR)
tokenizer.save_pretrained(OUTPUT_DIR)
print(f"[A] Done! Model saved to {OUTPUT_DIR}")
