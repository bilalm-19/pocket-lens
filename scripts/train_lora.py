"""QLoRA training with Unsloth, driven entirely by a config + the shared recipe.

Usage: python scripts/train_lora.py configs/train/mixed.yaml [--dry-run]
Loss is computed on the assistant answer only. The prompt is rendered with the model's own chat template in
non-thinking mode, i.e. exactly what the eval/serving path sends. Writes the adapter to output_dir and a run record
(config, data hash, losses, VRAM, versions) to lenses/<name>/run.json.
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import sys
import time
import warnings

import yaml

warnings.filterwarnings("ignore")


def sha(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()[:16]


def main():
    cfg = yaml.safe_load(pathlib.Path(sys.argv[1]).read_text())
    dry = "--dry-run" in sys.argv
    rec = yaml.safe_load(pathlib.Path(cfg["recipe"]).read_text())
    name = cfg["name"]

    import torch
    from unsloth import FastLanguageModel

    t0 = time.time()
    model, tok = FastLanguageModel.from_pretrained(
        rec["base_model"], max_seq_length=rec["max_length"], load_in_4bit=rec["load_in_4bit"], dtype=None)
    tokenizer = getattr(tok, "tokenizer", tok)

    def load(path):
        rows = []
        for line in open(path):
            if not line.strip():
                continue
            m = json.loads(line)["messages"]
            prompt = tokenizer.apply_chat_template(
                m[:-1], tokenize=False, add_generation_prompt=True, enable_thinking=rec["enable_thinking"])
            rows.append({"prompt": prompt, "completion": m[-1]["content"] + "<|im_end|>"})
        return rows

    train_rows, val_rows = load(cfg["train_data"]), load(cfg["val_data"])
    lens = [len(tokenizer(r["prompt"] + r["completion"])["input_ids"]) for r in train_rows]
    keep = [r for r, n in zip(train_rows, lens) if n <= rec["max_length"]]
    print(f"train {len(train_rows)} (kept {len(keep)} within {rec['max_length']} tokens), val {len(val_rows)}; "
          f"token length median {sorted(lens)[len(lens)//2]}, max {max(lens)}")
    print("--- rendered example (prompt | completion) ---")
    print(train_rows[0]["prompt"] + "|||" + train_rows[0]["completion"])
    if dry:
        return
    train_rows = keep

    lc = rec["lora"]
    model = FastLanguageModel.get_peft_model(
        model, r=lc["r"], lora_alpha=lc["alpha"], lora_dropout=lc["dropout"], bias=lc["bias"],
        target_modules=lc["target_modules"], use_gradient_checkpointing="unsloth", random_state=rec["seed"])

    from datasets import Dataset
    from trl import SFTConfig, SFTTrainer

    tc = rec["train"]
    out = pathlib.Path(cfg["output_dir"])
    args = SFTConfig(
        output_dir=str(out / "_trainer"), num_train_epochs=tc["epochs"],
        per_device_train_batch_size=tc["per_device_batch_size"], per_device_eval_batch_size=tc["per_device_batch_size"],
        gradient_accumulation_steps=tc["gradient_accumulation_steps"], learning_rate=tc["learning_rate"],
        lr_scheduler_type=tc["lr_scheduler"], warmup_ratio=tc["warmup_ratio"], weight_decay=tc["weight_decay"],
        optim=tc["optim"], logging_steps=tc["logging_steps"], eval_strategy="epoch", save_strategy="no",
        report_to="none", seed=rec["seed"], bf16=True, max_length=rec["max_length"], completion_only_loss=True)
    trainer = SFTTrainer(model=model, processing_class=tok, train_dataset=Dataset.from_list(train_rows),
                         eval_dataset=Dataset.from_list(val_rows), args=args)
    t1 = time.time()
    result = trainer.train()
    secs = time.time() - t1
    final_eval = trainer.evaluate()
    out.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(str(out))
    log = [h for h in trainer.state.log_history]
    record = {
        "name": name, "config": cfg, "recipe": rec,
        "recipe_sha": sha(cfg["recipe"]), "train_data_sha": sha(cfg["train_data"]), "val_data_sha": sha(cfg["val_data"]),
        "train_examples": len(train_rows), "val_examples": len(val_rows), "steps": trainer.state.global_step,
        "train_loss": result.training_loss, "eval_loss": final_eval.get("eval_loss"),
        "eval_loss_by_epoch": [h["eval_loss"] for h in log if "eval_loss" in h],
        "train_seconds": round(secs, 1), "peak_vram_gib": round(torch.cuda.max_memory_allocated() / 2**30, 2),
        "versions": {"torch": torch.__version__},
    }
    pathlib.Path(f"lenses/{name}").mkdir(parents=True, exist_ok=True)
    pathlib.Path(f"lenses/{name}/run.json").write_text(json.dumps(record, indent=2))
    print(json.dumps({k: record[k] for k in ("steps", "train_loss", "eval_loss", "eval_loss_by_epoch", "train_seconds", "peak_vram_gib")}, indent=2))
    print("adapter saved to", out)


if __name__ == "__main__":
    main()
