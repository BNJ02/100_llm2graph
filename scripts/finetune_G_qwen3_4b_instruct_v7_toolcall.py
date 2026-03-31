#!/usr/bin/env python3
"""
Strategy G v7 — Qwen3-4B-Instruct-2507 LoRA Fine-Tuning on v7 Tool-Calling dataset
=====================================================================================
Method  : LoRA r=16, alpha=32
Model   : Qwen/Qwen3-4B-Instruct-2507 (non-thinking instruct model)
GPU     : GPU 0 (RTX 3090 24GB)
Dataset : v7 tool-calling (multi-turn: question -> tool_call -> tool_response -> answer)
Format  : Qwen3 native tool calling (<tool_call>/<tool_response> tags)
Est.    : ~50 min for 3 epochs (longer sequences)
"""

import os
import mlflow
import torch
from datasets import load_dataset
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import LoraConfig, get_peft_model, TaskType
from trl import SFTTrainer, SFTConfig

# ── Config ─────────────────────────────────────────────────────────────────────
MODEL_NAME = "Qwen/Qwen3-4B-Instruct-2507"
DATASET_DIR = "/srv/engie_ext/100_llm2graph/00_data"
OUTPUT_DIR = (
    "/srv/engie_ext/92-models-gp/darwin_text2cypher_G_qwen3_4b_instruct_lora_v7"
)
RUN_NAME = "strategy_G_qwen3_4b_instruct_2507_lora_r16_v7_toolcall"
STRATEGY = "G_v7"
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
os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"
os.environ["HF_HOME"] = "/srv/engie_ext/92-models-gp/hf_cache"

# ── MLflow ─────────────────────────────────────────────────────────────────────
MLFLOW_URI = os.environ.get("MLFLOW_TRACKING_URI", "sqlite:////home/dataia25/mlflow.db")
mlflow.set_tracking_uri(MLFLOW_URI)
mlflow.set_experiment("darwin-text-to-cypher-sft")

# ── Load dataset ───────────────────────────────────────────────────────────────
print(f"[G v7] Loading v7 tool-calling dataset from {DATASET_DIR}...")
dataset = load_dataset(
    "json",
    data_files={
        "train": f"{DATASET_DIR}/sft_train_v7_toolcall.jsonl",
        "test": f"{DATASET_DIR}/sft_test_v7_toolcall.jsonl",
    },
)
print(f"    Train: {len(dataset['train'])}  |  Test: {len(dataset['test'])}")

# ── Load model & tokenizer ─────────────────────────────────────────────────────
print(f"[G v7] Loading {MODEL_NAME}...")
print("    (This may download ~7.6 GB on first run)")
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

# ── Apply LoRA ─────────────────────────────────────────────────────────────────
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
    f"    Trainable: {trainable / 1e6:.1f}M / {total / 1e6:.0f}M"
    f" ({100 * trainable / total:.2f}%)"
)

# ── Training arguments ─────────────────────────────────────────────────────────
training_args = SFTConfig(
    output_dir=OUTPUT_DIR,
    run_name=RUN_NAME,
    # Training
    num_train_epochs=3,
    per_device_train_batch_size=1,  # Reduced: longer sequences
    gradient_accumulation_steps=8,  # Effective batch = 8
    gradient_checkpointing=True,
    # Optimizer
    learning_rate=2e-4,
    lr_scheduler_type="cosine",
    warmup_ratio=0.05,
    weight_decay=0.01,
    optim="adamw_8bit",
    # Precision
    bf16=True,
    # Logging
    logging_steps=10,
    eval_strategy="epoch",
    save_strategy="epoch",
    save_total_limit=1,
    load_best_model_at_end=True,
    metric_for_best_model="eval_loss",
    # SFT
    max_length=1280,  # Reduced from 1536 (OOM at step 170)  # v7 multi-turn: median=1074, P95=1401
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
print(f"\n[G v7] Starting LoRA fine-tuning of {MODEL_NAME} on v7 tool-calling dataset...")
print(
    "    Model: Qwen3-4B-Instruct-2507 (non-thinking, improved instruction following)"
)
print("    Dataset: v7 tool-calling (multi-turn with real Neo4j results)")
with mlflow.start_run(run_name=RUN_NAME) as run:
    mlflow.log_params(
        {
            "strategy": STRATEGY,
            "model": MODEL_NAME,
            "method": "lora",
            "lora_r": LORA_R,
            "lora_alpha": LORA_ALPHA,
            "lora_dropout": LORA_DROPOUT,
            "lora_targets": ",".join(LORA_TARGET),
            "epochs": 3,
            "batch_size": 1,
            "grad_accum": 8,
            "lr": 2e-4,
            "max_length": 1280,
            "dataset_version": "v7_toolcall_multiturn_real_neo4j",
            "base_model_variant": "Instruct-2507 (non-thinking)",
            "output_format": "tool_call + natural language answer",
            "train_size": len(dataset["train"]),
            "test_size": len(dataset["test"]),
            "gpu": f"RTX_3090_GPU{GPU_ID}",
            "trainable_params_M": round(trainable / 1e6, 1),
        }
    )

    train_result = trainer.train()

    mlflow.log_metrics(
        {
            "train_loss": train_result.training_loss,
            "train_runtime_sec": train_result.metrics["train_runtime"],
            "train_samples_per_sec": train_result.metrics["train_samples_per_second"],
        }
    )
    print(f"\n[G v7] Run ID: {run.info.run_id}")

# ── Save LoRA adapter ──────────────────────────────────────────────────────────
print(f"[G v7] Saving LoRA adapter to {OUTPUT_DIR}...")
model.save_pretrained(OUTPUT_DIR)
tokenizer.save_pretrained(OUTPUT_DIR)
print(f"[G v7] Done! LoRA adapter saved to {OUTPUT_DIR}")
