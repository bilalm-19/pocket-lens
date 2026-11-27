"""Reinforcement learning on pass/fail (GRPO): the REWARD is whether the model's answer passes its test.

No reference text is compared anywhere. For each prompt the model writes G answers; each is run through the same
graders as the eval; passing = reward 1, failing = 0. The model is pushed toward whatever passes more often.
Trains only on "learnable" prompts (some of the base's attempts passed, some failed): all-pass and all-fail prompts
give no signal. Usage: python scripts/train_grpo.py configs/train/grpo.yaml [--max-steps N] [--no-save]
"""
from __future__ import annotations

import collections
import concurrent.futures as cf
import json
import pathlib
import sys
import time
import warnings

import yaml

warnings.filterwarnings("ignore")
sys.path.insert(0, "src")

cfg = yaml.safe_load(pathlib.Path(sys.argv[1]).read_text())
rec = yaml.safe_load(pathlib.Path(cfg["recipe"]).read_text())
max_steps = int(sys.argv[sys.argv.index("--max-steps") + 1]) if "--max-steps" in sys.argv else -1
save = "--no-save" not in sys.argv

from unsloth import FastLanguageModel  # noqa: E402

import torch  # noqa: E402
from datasets import Dataset  # noqa: E402
from trl import GRPOConfig, GRPOTrainer  # noqa: E402

from pocket_lens import graders  # noqa: E402
from pocket_lens.runner import SYSTEM_PROMPTS  # noqa: E402
from pocket_lens.tasks import Task  # noqa: E402

RUNNER = {"data-science": "python", "sql": "sql", "shell": "shell"}
tests = {t["id"]: t for t in map(json.loads, open("data/train_tests/tests.jsonl"))}

# learnable prompts: at least one sampled attempt passed and at least one failed
res = collections.defaultdict(list)
for f in cfg["attempt_files"]:
    for r in map(json.loads, open(f)):
        if r["attempt"] > 0:
            res[r["id"]].append(r["passed"])
learn = sorted(i for i, v in res.items() if 0 < sum(v) < len(v))
print(f"learnable prompts: {len(learn)} of {len(res)}", flush=True)

model, tok = FastLanguageModel.from_pretrained(
    rec["base_model"], max_seq_length=rec["max_length"], load_in_4bit=rec["load_in_4bit"], dtype=None)
tokenizer = getattr(tok, "tokenizer", tok)
lc = rec["lora"]
model = FastLanguageModel.get_peft_model(
    model, r=lc["r"], lora_alpha=lc["alpha"], lora_dropout=lc["dropout"], bias=lc["bias"],
    target_modules=lc["target_modules"], use_gradient_checkpointing="unsloth", random_state=rec["seed"])

rows = []
for i in learn:
    t = tests[i]
    msgs = [{"role": "system", "content": SYSTEM_PROMPTS[RUNNER[t["domain"]]]}, {"role": "user", "content": t["prompt"]}]
    prompt = tokenizer.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, enable_thinking=False)
    rows.append({"prompt": prompt, "tid": i})
ds = Dataset.from_list(rows).shuffle(seed=rec["seed"])


def task_of(t):
    return Task(id=t["id"], domain=t["domain"], split="dev", prompt=t["prompt"], reference="", broken="",
                files=t.get("files", {}), db_setup=t.get("db_setup", ""), test=t.get("test", ""),
                expect=t.get("expect", {}), timeout=20.0)


pool = cf.ThreadPoolExecutor(8)


def reward(completions, tid=None, **kw):
    def one(c, i):
        text = c if isinstance(c, str) else c[0]["content"]
        return 1.0 if graders.grade(task_of(tests[i]), text).passed else 0.0

    return list(pool.map(one, completions, tid))


g = cfg["grpo"]
args = GRPOConfig(
    output_dir=cfg["output_dir"] + "/_trainer", num_generations=g["num_generations"],
    per_device_train_batch_size=g["num_generations"], gradient_accumulation_steps=g["prompts_per_step"],
    learning_rate=g["learning_rate"], lr_scheduler_type="constant_with_warmup", warmup_ratio=0.1, weight_decay=0.0,
    optim=rec["train"]["optim"], max_completion_length=g["max_completion_length"], temperature=g["temperature"],
    beta=g["beta"], num_train_epochs=g["epochs"], max_steps=max_steps, logging_steps=1, save_strategy="no",
    report_to="none", seed=rec["seed"], bf16=True)
trainer = GRPOTrainer(model=model, processing_class=tok, reward_funcs=[reward], args=args, train_dataset=ds)
t0 = time.time()
trainer.train()
secs = time.time() - t0
log = [h for h in trainer.state.log_history if "reward" in h]
summary = {"steps": trainer.state.global_step, "seconds": round(secs, 1), "sec_per_step": round(secs / max(1, trainer.state.global_step), 1),
           "peak_vram_gib": round(torch.cuda.max_memory_allocated() / 2**30, 2),
           "reward_by_step": [round(h["reward"], 3) for h in log]}
print(json.dumps(summary), flush=True)
if save:
    out = pathlib.Path(cfg["output_dir"])
    out.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(str(out))
    pathlib.Path(f"lenses/{cfg['name']}").mkdir(parents=True, exist_ok=True)
    pathlib.Path(f"lenses/{cfg['name']}/run.json").write_text(json.dumps({"config": cfg, "recipe": rec, "learnable_prompts": len(learn), **summary}, indent=2))
    print("adapter saved to", out)
