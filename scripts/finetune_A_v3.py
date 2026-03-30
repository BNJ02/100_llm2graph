#!/usr/bin/env python3
"""
Strategy A v3 — Qwen2.5-1.5B Full Fine-Tuning on v3 dataset (1202 train pairs)
"""

import os
import mlflow
import torch
from datasets import load_dataset
from transformers import AutoModelForCausalLM, AutoTokenizer
from trl import SFTTrainer, SFTConfig

MODEL_NAME   = "Qwen/Qwen2.5-1.5B-Instruct"
DATASET_DIR  = "/srv/engie_ext/100_llm2graph/00_data"
OUTPUT_DIR   = "/srv/engie_ext/92-models-gp/darwin_text2cypher_A_qwen25_15b_full_v3"
RUN_NAME     = "strategy_A_qwen25_1.5b_full_ft_v3"
STRATEGY     = "A_v3"
GPU_ID       = 0

os.environ["CUDA_VISIBLE_DEVICES"] = str(GPU_ID)
os.environ["TOKENIZERS_PARALLELISM"] = "false"

MLFLOW_URI = os.environ.get("MLFLOW_TRACKING_URI", "sqlite:////home/dataia25/mlflow.db")
mlflow.set_tracking_uri(MLFLOW_URI)
mlflow.set_experiment("darwin-text-to-cypher-sft")

print(f"[A v3] Loading dataset from {DATASET_DIR}...")
dataset = load_dataset(
    "json",
    data_files={
        "train": f"{DATASET_DIR}/sft_train_v3.jsonl",
        "test":  f"{DATASET_DIR}/sft_test_v3.jsonl",
    },
)
print(f"    Train: {len(dataset['train'])}  |  Test: {len(dataset['test'])}")

print(f"[A v3] Loading {MODEL_NAME}...")
tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME, trust_remote_code=True, padding_side="right")
if tokenizer.pad_token is None:
    tokenizer.pad_token = tokenizer.eos_token

model = AutoModelForCausalLM.from_pretrained(
    MODEL_NAME, torch_dtype=torch.bfloat16, device_map={"":0}, trust_remote_code=True,
)
model.config.use_cache = False
print(f"    Parameters: {sum(p.numel() for p in model.parameters()) / 1e6:.0f}M")

training_args = SFTConfig(
    output_dir=OUTPUT_DIR, run_name=RUN_NAME,
    num_train_epochs=3, per_device_train_batch_size=4, gradient_accumulation_steps=2,
    gradient_checkpointing=True,
    learning_rate=2e-5, lr_scheduler_type="cosine", warmup_ratio=0.05, weight_decay=0.01,
    bf16=True,
    logging_steps=10, eval_strategy="epoch", save_strategy="epoch",
    load_best_model_at_end=True, metric_for_best_model="eval_loss",
    max_length=768, report_to="mlflow",
)

trainer = SFTTrainer(
    model=model, args=training_args,
    train_dataset=dataset["train"], eval_dataset=dataset["test"],
    processing_class=tokenizer,
)

print(f"\n[A v3] Starting full fine-tuning...")
with mlflow.start_run(run_name=RUN_NAME) as run:
    mlflow.log_params({
        "strategy": STRATEGY, "model": MODEL_NAME, "method": "full_fine_tuning",
        "epochs": 3, "batch_size": 4, "grad_accum": 2, "lr": 2e-5,
        "max_length": 768, "dataset_version": "v3",
        "train_size": len(dataset["train"]), "test_size": len(dataset["test"]),
        "gpu": f"RTX_3090_GPU{GPU_ID}",
    })
    train_result = trainer.train()
    mlflow.log_metrics({
        "train_loss": train_result.training_loss,
        "train_runtime_sec": train_result.metrics["train_runtime"],
        "train_samples_per_sec": train_result.metrics["train_samples_per_second"],
    })
    print(f"\n[A v3] Run ID: {run.info.run_id}")

print(f"[A v3] Saving model to {OUTPUT_DIR}...")
trainer.save_model(OUTPUT_DIR)
tokenizer.save_pretrained(OUTPUT_DIR)
print(f"[A v3] Done! Model saved to {OUTPUT_DIR}")
