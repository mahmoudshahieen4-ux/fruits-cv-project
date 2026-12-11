"""FruitVision AI, Member 5: InceptionV3 transfer learning (PyTorch).

Phase 1 trains the new heads while the backbone is frozen.
Phase 2 fine tunes the last Inception blocks with a smaller learning rate.
The source of each technique is in inception_v3_sources_and_fixes.md

Input is 299 by 299 and normalized with the ImageNet mean and std.
Use the eval transform from get_transforms so the API matches training.
The checkpoint is a PyTorch state dict at outputs/models/inception_v3_best.pt.
For GradCAM use get_target_layer() with model.eval() and gradients on.
"""

import json
import time
from pathlib import Path

import torch
from sklearn.metrics import accuracy_score, confusion_matrix, precision_recall_fscore_support
from torch import nn
from torch.optim import AdamW
from torch.utils.data import DataLoader, Dataset
from torchvision.datasets.folder import default_loader
from torchvision.models import Inception_V3_Weights, inception_v3
from torchvision.transforms import v2

IMAGE_SIZE = 299
IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)
AUX_WEIGHT = 0.4
SEED = 42
UNFREEZE_BLOCKS = ["Mixed_7a", "Mixed_7b", "Mixed_7c"]
IMAGE_TYPES = {".jpg", ".jpeg", ".png"}

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CHECKPOINT_PATH = PROJECT_ROOT / "outputs" / "models" / "inception_v3_best.pt"
METRICS_DIR = PROJECT_ROOT / "outputs" / "metrics"


def get_transforms(image_size=IMAGE_SIZE):
    train_transform = v2.Compose([
        v2.ToImage(),
        v2.RandomResizedCrop((image_size, image_size), scale=(0.7, 1.0), antialias=True),
        v2.RandomHorizontalFlip(p=0.5),
        v2.RandomRotation(degrees=15),
        v2.ColorJitter(brightness=0.2, contrast=0.2, saturation=0.2),
        v2.ToDtype(torch.float32, scale=True),
        v2.Normalize(IMAGENET_MEAN, IMAGENET_STD),
    ])
    eval_transform = v2.Compose([
        v2.ToImage(),
        v2.Resize(round(image_size / 0.875), antialias=True),
        v2.CenterCrop((image_size, image_size)),
        v2.ToDtype(torch.float32, scale=True),
        v2.Normalize(IMAGENET_MEAN, IMAGENET_STD),
    ])
    return train_transform, eval_transform


class ImageDataset(Dataset):
    # The class of an image is the name of its parent folder
    def __init__(self, root, paths, class_to_idx, transform):
        self.root = Path(root)
        self.paths = paths
        self.transform = transform
        self.targets = [class_to_idx[Path(path).parent.name] for path in paths]

    def __len__(self):
        return len(self.paths)

    def __getitem__(self, index):
        image = default_loader(str(self.root / self.paths[index]))
        return self.transform(image), self.targets[index]


def build_dataloaders(data_dir, batch_size=32, num_workers=2, image_size=IMAGE_SIZE, splits_json=None):
    data_dir = Path(data_dir)

    if splits_json is None:
        # Folders data_dir/train, data_dir/val and data_dir/test
        splits = {}
        for name in ["train", "val", "test"]:
            files = (data_dir / name).rglob("*")
            splits[name] = sorted(str(f.relative_to(data_dir)) for f in files if f.suffix.lower() in IMAGE_TYPES)
    else:
        # A splits.json file with image paths relative to data_dir
        splits = json.loads(Path(splits_json).read_text(encoding="utf-8"))

    all_paths = splits["train"] + splits["val"] + splits["test"]
    class_names = sorted({Path(path).parent.name for path in all_paths})
    class_to_idx = {name: index for index, name in enumerate(class_names)}
    train_transform, eval_transform = get_transforms(image_size)

    def make_loader(split, transform, training):
        dataset = ImageDataset(data_dir, splits[split], class_to_idx, transform)
        return DataLoader(
            dataset,
            batch_size=batch_size,
            shuffle=training,
            drop_last=training,
            num_workers=num_workers,
            pin_memory=torch.cuda.is_available(),
            generator=torch.Generator().manual_seed(SEED) if training else None,
        )

    train_loader = make_loader("train", train_transform, training=True)
    val_loader = make_loader("val", eval_transform, training=False)
    test_loader = make_loader("test", eval_transform, training=False)
    return train_loader, val_loader, test_loader, class_names


def keep_frozen_batchnorm_in_eval(model):
    # Frozen BatchNorm layers must not update their running statistics
    for module in model.modules():
        if isinstance(module, nn.BatchNorm2d):
            parameters = list(module.parameters(recurse=False))
            if parameters and not any(p.requires_grad for p in parameters):
                module.eval()


def train_one_epoch(model, loader, loss_function, optimizer, scaler, device):
    model.train()
    keep_frozen_batchnorm_in_eval(model)
    total_loss, correct, seen = 0.0, 0, 0

    for images, labels in loader:
        images = images.to(device, non_blocking=True)
        labels = labels.to(device, non_blocking=True)
        optimizer.zero_grad(set_to_none=True)
        with torch.autocast(device.type, dtype=torch.float16, enabled=device.type == "cuda"):
            outputs = model(images)
            # Train mode with the auxiliary head returns two outputs, otherwise one
            logits = getattr(outputs, "logits", outputs)
            aux_logits = getattr(outputs, "aux_logits", None)
            main_loss = loss_function(logits, labels)
            loss = main_loss
            if aux_logits is not None:
                loss = main_loss + AUX_WEIGHT * loss_function(aux_logits, labels)
        scaler.scale(loss).backward()
        scaler.step(optimizer)
        scaler.update()

        # The reported loss uses the main head only, so it matches validation
        total_loss += main_loss.item() * labels.size(0)
        correct += (logits.argmax(dim=1) == labels).sum().item()
        seen += labels.size(0)

    return total_loss / seen, correct / seen


@torch.inference_mode()
def validate_one_epoch(model, loader, loss_function, device):
    model.eval()
    total_loss, correct, seen = 0.0, 0, 0

    for images, labels in loader:
        images = images.to(device, non_blocking=True)
        labels = labels.to(device, non_blocking=True)
        with torch.autocast(device.type, dtype=torch.float16, enabled=device.type == "cuda"):
            logits = model(images)
        total_loss += loss_function(logits, labels).item() * labels.size(0)
        correct += (logits.argmax(dim=1) == labels).sum().item()
        seen += labels.size(0)

    return total_loss / seen, correct / seen


class InceptionV3Classifier:
    def __init__(self, num_classes=100, device="auto"):
        self.num_classes = num_classes
        if device == "auto":
            device = "cuda" if torch.cuda.is_available() else "cpu"
        self.device = torch.device(device)
        self.model = None
        self.best_val_acc = -1.0

    def build_model(self, dropout=0.2, aux_logits=True, pretrained=True):
        weights = Inception_V3_Weights.IMAGENET1K_V1 if pretrained else None
        model = inception_v3(weights=weights, aux_logits=True, dropout=dropout)

        # The pretrained weights expect inputs from minus one to one.
        # This flag converts our ImageNet normalized input to that range.
        model.transform_input = True

        for parameter in model.parameters():
            parameter.requires_grad = False

        model.fc = nn.Linear(model.fc.in_features, self.num_classes)
        if aux_logits:
            model.AuxLogits.fc = nn.Linear(model.AuxLogits.fc.in_features, self.num_classes)
        else:
            model.aux_logits = False
            model.AuxLogits = None

        self.model = model.to(self.device)
        return self.model

    def fit(self, train_loader, val_loader, optimizer, epochs, stage):
        loss_function = nn.CrossEntropyLoss()
        scaler = torch.amp.GradScaler(self.device.type, enabled=self.device.type == "cuda")
        CHECKPOINT_PATH.parent.mkdir(parents=True, exist_ok=True)
        history = []

        for epoch in range(1, epochs + 1):
            train_loss, train_acc = train_one_epoch(
                self.model, train_loader, loss_function, optimizer, scaler, self.device)
            val_loss, val_acc = validate_one_epoch(self.model, val_loader, loss_function, self.device)
            history.append({"stage": stage, "epoch": epoch, "train_loss": train_loss,
                            "val_loss": val_loss, "train_acc": train_acc, "val_acc": val_acc})
            print(f"[{stage}] epoch {epoch}/{epochs} | train loss {train_loss:.4f} acc {train_acc:.4f} "
                  f"| val loss {val_loss:.4f} acc {val_acc:.4f}")

            # The best checkpoint is shared by both phases, so phase 2 cannot replace a better one
            if val_acc > self.best_val_acc:
                self.best_val_acc = val_acc
                torch.save(self.model.state_dict(), CHECKPOINT_PATH)

        if CHECKPOINT_PATH.exists():
            self.load_model()
        return history

    def train_model(self, train_loader, val_loader, epochs=8, lr=3e-4):
        # Phase 1, only the new heads are trained
        self.best_val_acc = -1.0
        parameters = [p for p in self.model.parameters() if p.requires_grad]
        optimizer = AdamW(parameters, lr=lr, weight_decay=1e-4)
        return self.fit(train_loader, val_loader, optimizer, epochs, "head")

    def fine_tune(self, train_loader, val_loader, epochs=10, lr=1e-4):
        # Phase 2, the last blocks learn ten times slower than the heads
        if self.best_val_acc < 0:
            self.best_val_acc = validate_one_epoch(
                self.model, val_loader, nn.CrossEntropyLoss(), self.device)[1]

        block_parameters = []
        for name in UNFREEZE_BLOCKS:
            block = getattr(self.model, name)
            for parameter in block.parameters():
                parameter.requires_grad = True
            block_parameters.extend(block.parameters())

        head_parameters = list(self.model.fc.parameters())
        if self.model.AuxLogits is not None:
            head_parameters.extend(self.model.AuxLogits.fc.parameters())

        optimizer = AdamW(
            [{"params": block_parameters, "lr": lr * 0.1}, {"params": head_parameters, "lr": lr}],
            weight_decay=1e-4,
        )
        return self.fit(train_loader, val_loader, optimizer, epochs, "fine_tune")

    def evaluate_model(self, loader):
        self.model.eval()
        true_labels, predicted_labels = [], []

        with torch.inference_mode():
            for images, labels in loader:
                logits = self.model(images.to(self.device))
                predicted_labels.extend(logits.argmax(dim=1).cpu().tolist())
                true_labels.extend(labels.tolist())

        label_ids = list(range(self.num_classes))
        precision, recall, f1, _ = precision_recall_fscore_support(
            true_labels, predicted_labels, labels=label_ids, average="macro", zero_division=0)
        return {
            "accuracy": float(accuracy_score(true_labels, predicted_labels)),
            "precision_macro": float(precision),
            "recall_macro": float(recall),
            "f1_macro": float(f1),
            "confusion_matrix": confusion_matrix(true_labels, predicted_labels, labels=label_ids).tolist(),
        }

    def get_target_layer(self):
        # Last Inception block, its output is 2048 by 8 by 8 for a 299 input
        return self.model.Mixed_7c

    def load_model(self, path=CHECKPOINT_PATH):
        # A model trained without the auxiliary head must be built the same way first
        if self.model is None:
            self.build_model(pretrained=False)
        state = torch.load(path, map_location=self.device, weights_only=True)
        self.model.load_state_dict(state)
        self.model.eval()
        return self.model


def save_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def run(data_dir=PROJECT_ROOT / "data", splits_json=None, epochs=8, fine_tune_epochs=10,
        batch_size=32, image_size=IMAGE_SIZE, num_workers=2):
    torch.manual_seed(SEED)
    train_loader, val_loader, test_loader, class_names = build_dataloaders(
        data_dir, batch_size, num_workers, image_size, splits_json)
    print(f"Classes {len(class_names)} | train {len(train_loader.dataset)} "
          f"| val {len(val_loader.dataset)} | test {len(test_loader.dataset)}")

    classifier = InceptionV3Classifier(len(class_names))
    # The auxiliary head only works with 299 by 299 images
    classifier.build_model(aux_logits=image_size >= IMAGE_SIZE)

    start_time = time.perf_counter()
    history = classifier.train_model(train_loader, val_loader, epochs)
    history += classifier.fine_tune(train_loader, val_loader, fine_tune_epochs)
    train_time_sec = time.perf_counter() - start_time

    metrics = classifier.evaluate_model(test_loader)
    metrics["train_time_sec"] = train_time_sec
    save_json(METRICS_DIR / "class_names.json", class_names)
    save_json(METRICS_DIR / "inception_v3_history.json", {key: [row[key] for row in history] for key in history[0]})
    save_json(METRICS_DIR / "inception_v3_metrics.json", metrics)
    print(f"Test accuracy {metrics['accuracy']:.4f} | macro F1 {metrics['f1_macro']:.4f}")


if __name__ == "__main__":
    run()
