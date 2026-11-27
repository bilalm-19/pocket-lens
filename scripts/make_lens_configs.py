"""Write the three lens training configs (same recipe, only the data differs) and eval configs."""
import pathlib

for d in ("data-science", "sql", "shell"):
    pathlib.Path(f"configs/train/lens-{d}.yaml").write_text(
        f"# Lens for {d}: the shared recipe, trained only on this domain's share of the frozen own-passing-answers set.\n"
        f"name: {d}\nrecipe: configs/train/recipe.yaml\n"
        f"train_data: data/splits_rft/lens-{d}.train.jsonl\n"
        f"val_data: data/splits/{d}.val.jsonl     # only for watching loss\n"
        f"output_dir: lenses/{d}/adapters\n")
    pathlib.Path(f"configs/eval/lens-{d}-q4km.yaml").write_text(
        f"name: lens-{d}-q4km\nsystem: routed\nendpoint: http://localhost:8099/v1\nmodel: qwen3.5-4b\n"
        "temperature: 0.0\nseed: 0\nmax_tokens: 1024\ntimeout_s: 300\nextra_body:\n  chat_template_kwargs:\n    enable_thinking: false\n")
print("written")
