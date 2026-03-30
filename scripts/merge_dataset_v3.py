"""
Merge v2 SFT dataset with business-logic pairs to create v3.

Reads:
  - sft_train_v2.jsonl (1036 pairs)
  - sft_test_v2.jsonl (116 pairs)
  - business_logic_pairs.jsonl (166 pairs)

Outputs:
  - sft_train_v3.jsonl
  - sft_test_v3.jsonl
  - sft_stats_v3.json

Deduplication: by normalized user question text.
New business-logic pairs go into training set (not test).
"""

import json
import hashlib
import random
from pathlib import Path

DATA_DIR = Path("/srv/engie_ext/100_llm2graph/00_data")
SEED = 42


def normalize_question(text: str) -> str:
    """Normalize question for dedup: lowercase, strip, collapse spaces."""
    return " ".join(text.lower().strip().split())


def load_jsonl(path: Path) -> list[dict]:
    """Load JSONL file."""
    pairs = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                pairs.append(json.loads(line))
    return pairs


def save_jsonl(pairs: list[dict], path: Path) -> None:
    """Save pairs to JSONL."""
    with open(path, "w", encoding="utf-8") as f:
        for p in pairs:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")


def get_user_question(pair: dict) -> str:
    """Extract user question from a chat pair."""
    for msg in pair["messages"]:
        if msg["role"] == "user":
            return msg["content"]
    return ""


def main():
    # Load existing v2 dataset
    train_v2 = load_jsonl(DATA_DIR / "sft_train_v2.jsonl")
    test_v2 = load_jsonl(DATA_DIR / "sft_test_v2.jsonl")
    business = load_jsonl(DATA_DIR / "business_logic_pairs.jsonl")

    print(
        f"Loaded: train_v2={len(train_v2)}, test_v2={len(test_v2)}, business={len(business)}"
    )

    # Build dedup set from existing questions
    existing_questions = set()
    for p in train_v2 + test_v2:
        q = normalize_question(get_user_question(p))
        existing_questions.add(q)

    # Filter business-logic pairs: remove duplicates
    new_pairs = []
    skipped = 0
    for p in business:
        q = normalize_question(get_user_question(p))
        if q in existing_questions:
            skipped += 1
        else:
            new_pairs.append(p)
            existing_questions.add(q)

    print(f"Business-logic: {len(new_pairs)} unique, {skipped} duplicates skipped")

    # Add all new pairs to training set (test set stays the same as v2)
    train_v3 = train_v2 + new_pairs
    test_v3 = test_v2  # keep same test set for comparability

    # Shuffle training set
    random.seed(SEED)
    random.shuffle(train_v3)

    print(f"v3 dataset: train={len(train_v3)}, test={len(test_v3)}")
    print(f"  Total: {len(train_v3) + len(test_v3)}")

    # Save
    save_jsonl(train_v3, DATA_DIR / "sft_train_v3.jsonl")
    save_jsonl(test_v3, DATA_DIR / "sft_test_v3.jsonl")

    # Stats
    stats = {
        "v2_train": len(train_v2),
        "v2_test": len(test_v2),
        "business_logic_total": len(business),
        "business_logic_unique": len(new_pairs),
        "business_logic_duplicates": skipped,
        "v3_train": len(train_v3),
        "v3_test": len(test_v3),
        "v3_total": len(train_v3) + len(test_v3),
    }

    with open(DATA_DIR / "sft_stats_v3.json", "w") as f:
        json.dump(stats, f, indent=2)

    print(f"\nSaved:")
    print(f"  {DATA_DIR / 'sft_train_v3.jsonl'}")
    print(f"  {DATA_DIR / 'sft_test_v3.jsonl'}")
    print(f"  {DATA_DIR / 'sft_stats_v3.json'}")

    return stats


if __name__ == "__main__":
    main()
