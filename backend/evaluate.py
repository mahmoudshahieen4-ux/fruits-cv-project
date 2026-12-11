"""Evaluate PyTorch checkpoints and write a comparable JSON/CSV summary."""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import torch
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from torch.utils.data import DataLoader, Subset

BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BACKEND_DIR.parent
sys.path.insert(0, str(PROJECT_ROOT))
from backend.models import load_torch_checkpoint  # noqa: E402
from backend.config import MODEL_NAMES  # noqa: E402
from member6_inceptionv3.inception_v3 import build_dataloaders  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", nargs="+", choices=MODEL_NAMES + ["all"], default=["all"])
    parser.add_argument("--data-dir", type=Path, default=PROJECT_ROOT)
    parser.add_argument("--splits", type=Path, default=PROJECT_ROOT / "data" / "splits.json")
    parser.add_argument("--checkpoint-dir", type=Path, default=PROJECT_ROOT / "outputs" / "models")
    parser.add_argument("--output-dir", type=Path, default=PROJECT_ROOT / "outputs" / "metrics")
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--smoke", action="store_true", help="Evaluate one batch per checkpoint")
    args = parser.parse_args()
    args.smoke = args.smoke or os.getenv("FRUITS_SMOKE_RUN", "").lower() in {"1", "true", "yes"}

    class_file = args.checkpoint_dir / "classes.json"
    if class_file.is_file():
        loaded = json.loads(class_file.read_text(encoding="utf-8"))
        class_names = list(loaded.values()) if isinstance(loaded, dict) else loaded
    else:
        class_names = None
    checkpoints = sorted(
        path for path in args.checkpoint_dir.glob("*_best.pt")
        if path.name.removesuffix("_best.pt") in MODEL_NAMES
    )
    wanted = None if "all" in args.models else set(args.models)
    checkpoints = [p for p in checkpoints if wanted is None or p.name.removesuffix("_best.pt") in wanted]
    if not checkpoints:
        raise FileNotFoundError(f"No PyTorch checkpoints found under {args.checkpoint_dir}")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    rows = []
    for checkpoint_path in checkpoints:
        model_name = checkpoint_path.name.removesuffix("_best.pt")
        print(f"Evaluating {model_name} on {device}...", flush=True)
        image_size = 299 if model_name == "inception_v3" else 160
        _, _, test_loader, data_class_names = build_dataloaders(
            args.data_dir, args.batch_size, num_workers=0, image_size=image_size,
            splits_json=args.splits, seed=42, pin_memory=device.type == "cuda",
        )
        if args.smoke:
            dataset = Subset(test_loader.dataset, range(min(args.batch_size, len(test_loader.dataset))))
            test_loader = DataLoader(dataset, batch_size=args.batch_size, shuffle=False, num_workers=0)
        saved_names = class_names or data_class_names
        model, loaded_name, checkpoint_names = load_torch_checkpoint(
            checkpoint_path, device, saved_names
        )
        if checkpoint_names and checkpoint_names != data_class_names:
            raise ValueError(f"Class order mismatch for {checkpoint_path}")
        y_true, y_pred = [], []
        start = time.perf_counter()
        with torch.inference_mode():
            for images, labels in test_loader:
                logits = model(images.to(device))
                if hasattr(logits, "logits"):
                    logits = logits.logits
                y_true.extend(labels.tolist())
                y_pred.extend(logits.argmax(1).cpu().tolist())
        elapsed = time.perf_counter() - start
        metrics = {
            "model_name": model_name,
            "test_accuracy": float(accuracy_score(y_true, y_pred)),
            "macro_f1": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
            "test_samples": len(y_true),
            "inference_time_per_image": elapsed / max(len(y_true), 1),
            "smoke_run": args.smoke,
            "confusion_matrix": confusion_matrix(y_true, y_pred).tolist(),
        }
        rows.append(metrics)
        (args.output_dir / f"{model_name}_metrics.json").write_text(
            json.dumps(metrics, indent=2), encoding="utf-8"
        )
        print(f"{model_name}: accuracy={metrics['test_accuracy']:.3f} "
              f"macro-F1={metrics['macro_f1']:.3f} n={len(y_true)}", flush=True)
        del model

    rows.sort(key=lambda row: row["macro_f1"], reverse=True)
    (args.output_dir / "comparison.json").write_text(
        json.dumps({"framework": "pytorch", "smoke_run": args.smoke, "models": rows}, indent=2),
        encoding="utf-8",
    )
    columns = ["model_name", "test_accuracy", "macro_f1", "test_samples", "inference_time_per_image", "smoke_run"]
    with (args.output_dir / "comparison.csv").open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows({key: row.get(key) for key in columns} for row in rows)
    try:
        import matplotlib.pyplot as plt
        names = [row["model_name"] for row in rows]
        x = np.arange(len(names))
        width = 0.38
        fig, ax = plt.subplots(figsize=(12, 6))
        ax.bar(x - width / 2, [row["test_accuracy"] for row in rows], width, label="Accuracy")
        ax.bar(x + width / 2, [row["macro_f1"] for row in rows], width, label="Macro F1")
        ax.set_xticks(x, names, rotation=30, ha="right")
        ax.set_ylim(0, 1)
        ax.set_ylabel("Score")
        ax.set_title("PyTorch model comparison on the test split")
        ax.legend()
        fig.tight_layout()
        fig.savefig(args.output_dir / "comparison.png", dpi=160)
        plt.close(fig)
    except ImportError:
        print("matplotlib not installed; skipped comparison.png", flush=True)
    print("Saved comparison to", args.output_dir / "comparison.json", flush=True)


if __name__ == "__main__":
    main()
