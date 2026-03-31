#!/usr/bin/env python3
"""
Strategy H v8 — Qwen3-4B-Instruct-2507 LoRA Fine-Tuning on v8 Multi-Tool dataset
==================================================================================
Method  : LoRA r=16, alpha=32
Model   : Qwen/Qwen3-4B-Instruct-2507 (non-thinking instruct model)
GPU     : GPU 0 (RTX 3090 24GB)
Dataset : v8 multi-tool (3 tools: execute_cypher, get_farm_info, search_entity)
Format  : Qwen3 native tool calling (<tool_call>/<tool_response> tags)
Filter  : Only examples <= 1280 tokens (54% of v8 > 1280, OOM at 1536 on 3090)
Est.    : ~30-40 min for 3 epochs
"""

import os
import json
import mlflow
import torch
from datasets import load_dataset, Dataset
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import LoraConfig, get_peft_model, TaskType
from trl import SFTTrainer, SFTConfig

# ── Config ─────────────────────────────────────────────────────────────────────
MODEL_NAME = "Qwen/Qwen3-4B-Instruct-2507"
DATASET_DIR = "/srv/engie_ext/100_llm2graph/00_data"
OUTPUT_DIR = (
    "/srv/engie_ext/92-models-gp/darwin_text2cypher_H_qwen3_4b_instruct_lora_v8"
)
RUN_NAME = "strategy_H_qwen3_4b_instruct_2507_lora_r16_v8_toolcall"
STRATEGY = "H_v8"
GPU_ID = 0

MAX_LENGTH = 1280  # Same as G v7 — safe on RTX 3090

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

# ── Load model & tokenizer (needed for filtering) ─────────────────────────────
print(f"[H v8] Loading tokenizer from {MODEL_NAME}...")
tokenizer = AutoTokenizer.from_pretrained(
    MODEL_NAME,
    trust_remote_code=True,
    padding_side="right",
)
if tokenizer.pad_token is None:
    tokenizer.pad_token = tokenizer.eos_token


# ── Load and filter dataset ───────────────────────────────────────────────────
def count_tokens(example: dict) -> int:
    """Count tokens for a single example using chat template."""
    text = tokenizer.apply_chat_template(example["messages"], tokenize=False)
    return len(tokenizer.encode(text))


print(f"[H v8] Loading v8 multi-tool dataset from {DATASET_DIR}...")
dataset = load_dataset(
    "json",
    data_files={
        "train": f"{DATASET_DIR}/sft_train_v8_toolcall.jsonl",
        "test": f"{DATASET_DIR}/sft_test_v8_toolcall.jsonl",
    },
)
print(f"    Full train: {len(dataset['train'])}  |  Full test: {len(dataset['test'])}")

# Filter train examples that exceed max_length
print(f"[H v8] Filtering train examples to <= {MAX_LENGTH} tokens...")
train_data = []
skipped = 0
for i, example in enumerate(dataset["train"]):
    n_tokens = count_tokens(example)
    if n_tokens <= MAX_LENGTH:
        train_data.append(example)
    else:
        skipped += 1

# Filter test too (for consistent eval)
test_data = []
test_skipped = 0
for example in dataset["test"]:
    n_tokens = count_tokens(example)
    if n_tokens <= MAX_LENGTH:
        test_data.append(example)
    else:
        test_skipped += 1

train_dataset = Dataset.from_list(train_data)
test_dataset = Dataset.from_list(test_data)

print(f"    Filtered train: {len(train_dataset)} (skipped {skipped} too long)")
print(f"    Filtered test:  {len(test_dataset)} (skipped {test_skipped} too long)")

# ── Load model ─────────────────────────────────────────────────────────────────
print(f"[H v8] Loading {MODEL_NAME}...")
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
    per_device_train_batch_size=1,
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
    max_length=MAX_LENGTH,
    # Reporting
    report_to="mlflow",
)

# ── Trainer ────────────────────────────────────────────────────────────────────
trainer = SFTTrainer(
    model=model,
    args=training_args,
    train_dataset=train_dataset,
    eval_dataset=test_dataset,
    processing_class=tokenizer,
)

# ── Train ──────────────────────────────────────────────────────────────────────
print(
    f"\n[H v8] Starting LoRA fine-tuning on v8-light (filtered <= {MAX_LENGTH} tokens)..."
)
print("    Model: Qwen3-4B-Instruct-2507 (non-thinking)")
print(
    "    Dataset: v8 multi-tool (3 tools: execute_cypher, get_farm_info, search_entity)"
)
print(f"    Train: {len(train_dataset)} examples | Test: {len(test_dataset)} examples")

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
            "max_length": MAX_LENGTH,
            "dataset_version": "v8_multitool_3tools_filtered",
            "base_model_variant": "Instruct-2507 (non-thinking)",
            "output_format": "tool_call + natural language answer",
            "train_size_full": len(dataset["train"]),
            "train_size_filtered": len(train_dataset),
            "train_skipped": skipped,
            "test_size_filtered": len(test_dataset),
            "n_tools": 3,
            "tools": "execute_cypher,get_farm_info,search_entity",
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
    print(f"\n[H v8] Run ID: {run.info.run_id}")

# ── Save LoRA adapter ──────────────────────────────────────────────────────────
print(f"[H v8] Saving LoRA adapter to {OUTPUT_DIR}...")
model.save_pretrained(OUTPUT_DIR)
tokenizer.save_pretrained(OUTPUT_DIR)
print(f"[H v8] Done! LoRA adapter saved to {OUTPUT_DIR}")
