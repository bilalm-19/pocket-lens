"""Diagnostic: grade an adapter by generating with PyTorch/Unsloth directly (no llama.cpp), same prompts and grader.

Used to tell apart "the adapter is bad" from "the GGUF conversion/serving of the adapter is bad".
Usage: python scripts/hf_eval.py <adapter_dir> <split dev|test> [domain]
"""
from __future__ import annotations

import collections
import json
import sys
import warnings

warnings.filterwarnings("ignore")
sys.path.insert(0, "src")

adapter, split = sys.argv[1], sys.argv[2]
domain = sys.argv[3] if len(sys.argv) > 3 else None

from unsloth import FastLanguageModel  # noqa: E402

from pocket_lens import graders  # noqa: E402
from pocket_lens.runner import SYSTEM_PROMPTS  # noqa: E402
from pocket_lens.tasks import load_tasks  # noqa: E402

model, tok = FastLanguageModel.from_pretrained(adapter, max_seq_length=2048, load_in_4bit=True, dtype=None)
FastLanguageModel.for_inference(model)
tokenizer = getattr(tok, "tokenizer", tok)

tasks = load_tasks("evals/tasks", split=split, domain=domain)
res = collections.defaultdict(lambda: [0, 0])
rows = []
for t in tasks:
    msgs = [{"role": "system", "content": SYSTEM_PROMPTS[t.runner]}, {"role": "user", "content": t.prompt}]
    text = tokenizer.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, enable_thinking=False)
    ids = tokenizer(text, return_tensors="pt").to("cuda")
    out = model.generate(**ids, max_new_tokens=768, do_sample=False)
    resp = tokenizer.decode(out[0][ids["input_ids"].shape[1]:], skip_special_tokens=True)
    o = graders.grade(t, resp)
    res[t.domain][0] += int(o.passed)
    res[t.domain][1] += 1
    rows.append({"id": t.id, "domain": t.domain, "passed": o.passed, "response": resp})
for d, (p, n) in sorted(res.items()):
    print(f"{d:13} {p}/{n}")
print("overall", sum(p for p, _ in res.values()), "/", sum(n for _, n in res.values()))
json.dump(rows, open(f".local/hf_eval_{split}.json", "w"))
