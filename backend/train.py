"""Train and export project classifiers with PyTorch/torchvision."""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import torch
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from torch import nn
from torch.utils.data import DataLoader, Subset

BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BACKEND_DIR.parent
sys.path.insert(0, str(PROJECT_ROOT))
from backend.models import (  # noqa: E402
    build_torch_model, checkpoint_payload, set_fine_tune_layers,
)
from backend.config import MODEL_NAMES  # noqa: E402
from member6_inceptionv3.inception_v3 import build_dataloaders  # noqa: E402

DEFAULT_MODELS = MODEL_NAMES


def limit_loader(loader: DataLoader, count: int) -> DataLoader:
    dataset = Subset(loader.dataset, range(min(count, len(loader.dataset))))
    return DataLoader(dataset, batch_size=loader.batch_size, shuffle=False, num_workers=0)


def run_epoch(model, loader, device, optimizer=None):
    training = optimizer is not None
    model.train(training)
    inception = getattr(model, "AuxLogits", None) is not None
    if training and inception:
        for module in model.modules():
            if isinstance(module, nn.modules.batchnorm._BatchNorm):
                parameters = list(module.parameters(recurse=False))
                if parameters and not any(parameter.requires_grad for parameter in parameters):
                    module.eval()
    criterion = nn.CrossEntropyLoss(label_smoothing=0.1 if inception else 0.0)
    total_loss = 0.0
    labels_all, predictions_all = [], []
    for images, labels in loader:
        images = images.to(device)
        labels = labels.to(device, dtype=torch.long)
        if training:
            optimizer.zero_grad(set_to_none=True)
        with torch.set_grad_enabled(training):
            output = model(images)
            aux_logits = getattr(output, "aux_logits", None)
            logits = output.logits if hasattr(output, "logits") else output
            main_loss = criterion(logits, labels)
            loss = main_loss
            if training and aux_logits is not None:
                # The auxiliary head regularizes intermediate features; report
                # the main-head loss so training/validation curves are comparable.
                loss = main_loss + 0.4 * criterion(aux_logits, labels)
            if training:
                loss.backward()
                optimizer.step()
        total_loss += main_loss.item() * labels.size(0)
        labels_all.extend(labels.detach().cpu().tolist())
        predictions_all.extend(logits.argmax(dim=1).detach().cpu().tolist())
    if not labels_all:
        raise RuntimeError("The selected data split contains no batches.")
    return {
        "loss": total_loss / len(labels_all),
        "accuracy": float(accuracy_score(labels_all, predictions_all)),
        "macro_f1": float(f1_score(labels_all, predictions_all, average="macro", zero_division=0)),
        "labels": labels_all,
        "predictions": predictions_all,
    }


def train_model(
    model_name: str,
    *,
    data_dir: Path,
    splits_json: Path,
    output_dir: Path,
    device: torch.device,
    batch_size: int,
    epochs: int,
    smoke: bool,
    pretrained: bool,
) -> dict:
    image_size = 299 if model_name == "inception_v3" else 160
    train_loader, val_loader, test_loader, class_names = build_dataloaders(
        data_dir=data_dir,
        batch_size=batch_size,
        num_workers=0,
        image_size=image_size,
        splits_json=splits_json,
        seed=42,
        pin_memory=device.type == "cuda",
    )
    if smoke:
        train_loader = limit_loader(train_loader, batch_size)
        val_loader = limit_loader(val_loader, batch_size)
        test_loader = limit_loader(test_loader, batch_size)

    model = build_torch_model(model_name, len(class_names), pretrained=pretrained).to(device)
    output_dir.mkdir(parents=True, exist_ok=True)
    checkpoint_path = output_dir / f"{model_name}_best.pt"
    start = time.perf_counter()

    def fit_phase(phase_epochs: int, lr: float, initial_best_score: float = -1.0,
                  fine_tuning: bool = False):
        if phase_epochs <= 0:
            return [], initial_best_score
        if model_name == "densenet121" and fine_tuning:
            optimizer = torch.optim.AdamW(
                [
                    {
                        "params": [p for p in model.features.parameters() if p.requires_grad],
                        "lr": lr,
                    },
                    {"params": model.classifier.parameters(), "lr": 3e-4},
                ],
                weight_decay=1e-4,
            )
        else:
            optimizer = torch.optim.AdamW(
                (p for p in model.parameters() if p.requires_grad), lr=lr, weight_decay=1e-4
            )
        history = []
        best_score = initial_best_score
        for epoch in range(phase_epochs):
            train_metrics = run_epoch(model, train_loader, device, optimizer)
            val_metrics = run_epoch(model, val_loader, device)
            row = {
                "epoch": epoch + 1,
                "train_loss": train_metrics["loss"],
                "train_accuracy": train_metrics["accuracy"],
                "train_macro_f1": train_metrics["macro_f1"],
                "val_loss": val_metrics["loss"],
                "val_accuracy": val_metrics["accuracy"],
                "val_macro_f1": val_metrics["macro_f1"],
            }
            history.append(row)
            print(f"{model_name} epoch {epoch + 1}/{phase_epochs}: "
                  f"train_acc={row['train_accuracy']:.3f} "
                  f"val_acc={row['val_accuracy']:.3f} "
                  f"val_macro_f1={row['val_macro_f1']:.3f}", flush=True)
            if val_metrics["macro_f1"] >= best_score:
                best_score = val_metrics["macro_f1"]
                torch.save(checkpoint_payload(model_name, model, class_names), checkpoint_path)
        return history, best_score

    if model_name in {"vgg16", "resnet101", "densenet121", "inception_v3"}:
        head_history, best_val_score = fit_phase(1 if smoke else epochs, 3e-4)
        set_fine_tune_layers(model_name, model)
        fine_tune_epochs = (
            0 if smoke else max(3, epochs) if model_name == "densenet121" else max(1, epochs // 2)
        )
        fine_history, _ = fit_phase(
            fine_tune_epochs,
            1e-5,
            initial_best_score=best_val_score,
            fine_tuning=True,
        )
        history = {"head": head_history, "fine_tune": fine_history}
    else:
        train_history, _ = fit_phase(1 if smoke else epochs, 1e-3)
        history = {"train": train_history}

    checkpoint = torch.load(checkpoint_path, map_location=device, weights_only=True)
    model.load_state_dict(checkpoint["state_dict"])
    test_metrics = run_epoch(model, test_loader, device)
    best_payload = checkpoint_payload(model_name, model, class_names)
    # Keep the requested pickle-named artifact loadable with torch.load too.
    torch.save(best_payload, checkpoint_path)
    torch.save(best_payload, output_dir / f"{model_name}_best.pkl")
    result = {
        "model_name": model_name,
        "class_names": class_names,
        "test_accuracy": test_metrics["accuracy"],
        "macro_f1": test_metrics["macro_f1"],
        "macro_precision": float(precision_score(
            test_metrics["labels"], test_metrics["predictions"], average="macro", zero_division=0
        )),
        "macro_recall": float(recall_score(
            test_metrics["labels"], test_metrics["predictions"], average="macro", zero_division=0
        )),
        "test_samples": len(test_metrics["labels"]),
        "smoke_run": smoke,
        "training_seconds": time.perf_counter() - start,
        "history": history,
    }
    (output_dir / f"{model_name}_metrics.json").write_text(
        json.dumps(result, indent=2), encoding="utf-8"
    )
    (output_dir / "class_names.json").write_text(json.dumps(class_names, indent=2), encoding="utf-8")
    print(f"Saved {checkpoint_path}; test accuracy={result['test_accuracy']:.3f}; "
          f"macro-F1={result['macro_f1']:.3f}; samples={result['test_samples']}", flush=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", nargs="+", choices=DEFAULT_MODELS + ["all"], default=["all"])
    parser.add_argument("--data-dir", type=Path, default=PROJECT_ROOT)
    parser.add_argument("--splits", type=Path, default=PROJECT_ROOT / "data" / "splits.json")
    parser.add_argument("--output-dir", type=Path, default=PROJECT_ROOT / "outputs" / "models")
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--epochs", type=int, default=5)
    parser.add_argument("--device", default="auto", choices=["auto", "cpu", "cuda"])
    parser.add_argument("--smoke", action="store_true", help="One batch, one epoch, no ImageNet download")
    args = parser.parse_args()

    device_name = "cuda" if args.device == "auto" and torch.cuda.is_available() else args.device
    if device_name == "auto":
        device_name = "cpu"
    if device_name == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA was requested but this PyTorch installation has no CUDA device.")
    device = torch.device(device_name)
    pretrained = not args.smoke
    models_to_train = DEFAULT_MODELS if "all" in args.models else args.models
    print(f"PyTorch {torch.__version__} | device={device} | smoke={args.smoke}", flush=True)
    results = []
    for model_name in models_to_train:
        results.append(train_model(
            model_name,
            data_dir=args.data_dir,
            splits_json=args.splits,
            output_dir=args.output_dir,
            device=device,
            batch_size=args.batch_size,
            epochs=args.epochs,
            smoke=args.smoke,
            pretrained=pretrained,
        ))
    if results:
        class_names = results[0]["class_names"]
        (args.output_dir / "classes.json").write_text(
            json.dumps({str(index): name for index, name in enumerate(class_names)}, indent=2),
            encoding="utf-8",
        )
    (args.output_dir / "comparison.json").write_text(json.dumps(results, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
