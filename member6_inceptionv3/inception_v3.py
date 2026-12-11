"""FruitVision AI - Member 5: InceptionV3 (transfer learning + fine-tuning).

Location in the repo: ``member6_inceptionv3/inception_v3.py``

Framework decision (PyTorch)
----------------------------
The Project Guide (Section 10) and the Food-101 / InceptionV3 course notebook
are PyTorch based, so this model is PyTorch (torchvision) and its checkpoint is
a PyTorch ``state_dict`` saved as ``inception_v3_best.pt``. A PyTorch state dict
cannot be loaded by Keras. If the API (Member 6) is Keras-only, it must either
add a PyTorch serving path for this model or convert it to ONNX. One-line export:

    torch.onnx.export(model.eval(), torch.randn(1, 3, 299, 299), "inception_v3.onnx",
                      input_names=["image"], output_names=["logits"], opset_version=17)

Contract (same names as the other members)
------------------------------------------
    build_model()       -> nn.Module (frozen backbone + new heads)
    train_model()       -> Phase 1: head only
    fine_tune()         -> Phase 2: unfreeze last Inception blocks, differential LR
    evaluate_model()    -> metrics dict (accuracy, macro P/R/F1, per-class, ...)
    get_target_layer()  -> ``model.Mixed_7c`` (an nn.Module, for Grad-CAM)

Requirements: torch >= 2.3, torchvision >= 0.16, scikit-learn, numpy, pillow.

Techniques used (and why) - sources are in the REFERENCES block below
-------------------------------------------------------------------
A. Auxiliary classifier, loss = main + 0.4 * aux. Szegedy et al. [1] report that
   the aux head acts mainly as a regularizer late in training. The 0.4 weight is
   the common convention (course notebook, PyTorch fine-tuning recipes);
   GoogLeNet [2] used 0.3. Training only; in eval() the model returns logits.
B. AMP (autocast fp16 + GradScaler) on CUDA [5]: faster, less memory (Colab T4).
C. Selective unfreezing: only the last Inception blocks + heads are trained in
   Phase 2. Rationale: lower layers hold general features, upper layers are more
   task specific [6][7]; small datasets overfit when everything is unfrozen.
   An InceptionV3 study on a small medical dataset also fine-tuned from the
   second-last Inception block [8]. (Default here: Mixed_7a/7b/7c, as in the
   course notebook and the team guide; Mixed_7b/7c only is the conservative option.)
D. AdamW [4] with small LRs in fine-tuning (head 1e-4, backbone 1e-5 = 0.1x).
   The exact values are standard practice and the course notebook's recipe,
   not a result from a specific paper.
E. Label smoothing 0.1: introduced in the InceptionV3 paper, Section 7 [1];
   see also [9] for when it helps.
F. Early stopping on validation accuracy + best-checkpoint saving.
G. Frozen BatchNorm layers stay in eval mode so the pretrained running
   statistics are not overwritten by this small dataset (common practice, also
   used in detection frameworks; the course notebook does the same).
H. Optional ``splits.json`` (Member 1) so every model uses the same images.
I. Augmentation: RandomResizedCrop(299, scale 0.7-1), flip, rotation 15,
   ColorJitter. Eval: Resize(342) + CenterCrop(299) (the 0.875 crop ratio).
J. Grad-CAM [10]: ``Mixed_7c`` outputs [B, 2048, 8, 8] for a 299x299 input.
K. Optional gradient clipping that is AMP-safe (unscale_ before clipping) [5].
L. Seeds for random / numpy / torch (+ cuda); cudnn.benchmark=True for speed
   (it can make runs slightly non-reproducible).
M. The course notebook ran Optuna on a Food-101 subset (3 epochs per trial).
   Its best head-only setting: AdamW, lr 7.5e-4, weight_decay 6e-5, dropout 0.2
   (49.9% val acc on that subset). Different dataset, so use as a starting
   point only; ``dropout`` is exposed in ``build_model`` and LRs are CLI args.

Normalization (important)
-------------------------
The input is normalized with ImageNet mean/std (NOT manually to [-1, 1]).
torchvision's pretrained InceptionV3 weights were ported from TensorFlow and
expect [-1, 1] inputs; with ``transform_input=True`` the model converts
ImageNet-normalized inputs to that range internally. This file therefore keeps
``model.transform_input = True``. (The course notebook set it to False, which
feeds the pretrained weights a slightly different input distribution.)

Input size must be 299x299 while the auxiliary classifier is active (the aux
head needs a 17x17 feature map). Use ``--no-aux`` for smaller inputs (>= 139).

REFERENCES
----------
[1] Szegedy, Vanhoucke, Ioffe, Shlens, Wojna. Rethinking the Inception
    Architecture for Computer Vision. CVPR 2016. arXiv:1512.00567
    (label smoothing: Sec. 7; auxiliary classifiers: Sec. 4)
[2] Szegedy et al. Going Deeper with Convolutions (GoogLeNet). CVPR 2015.
    arXiv:1409.4842
[3] torchvision ``inception_v3`` source/docs: pretrained weights are ported from
    TensorFlow; ``transform_input=True`` is set when weights are loaded, and it
    converts ImageNet-normalized input to the (-1, 1) range those weights expect.
    https://docs.pytorch.org/vision/stable/models/inception.html
[4] Loshchilov, Hutter. Decoupled Weight Decay Regularization (AdamW).
    ICLR 2019. arXiv:1711.05101
[5] Micikevicius et al. Mixed Precision Training. ICLR 2018. arXiv:1710.03740
    PyTorch AMP docs: https://docs.pytorch.org/docs/stable/amp.html
[6] Yosinski, Clune, Bengio, Lipson. How transferable are features in deep
    neural networks? NeurIPS 2014. arXiv:1411.1792
[7] Kornblith, Shlens, Le. Do Better ImageNet Models Transfer Better? CVPR 2019.
    arXiv:1805.08974
[8] Welikala et al. Fine-Tuning Deep Learning Architectures for Early Detection
    of Oral Cancer. 2020. doi:10.1007/978-3-030-64511-3_3
[9] Muller, Kornblith, Hinton. When Does Label Smoothing Help? NeurIPS 2019.
    arXiv:1906.02629
[10] Selvaraju et al. Grad-CAM: Visual Explanations from Deep Networks via
     Gradient-based Localization. ICCV 2017. arXiv:1610.02391
[11] Course material: "Food101_InceptionV3_Transfer_Learning.ipynb" (Week 10).
     Source of: aux weight 0.4, AMP, frozen-BN helper, head -> fine-tune
     schedule, Optuna search, augmentation and Resize(342)/CenterCrop(299).

Usage
-----
    python inception_v3.py --data-dir data/fruits-100 --mode full \
        --epochs 8 --ft-epochs 10 --batch-size 32
    # data layout: data/train/<class>/*.jpg, data/val/..., data/test/...
    # or: --splits-json splits.json  (see ``SplitImageDataset``)

Integration notes for Member 6 and Member 3 are at the bottom of this file.
"""

from __future__ import annotations

import argparse
import json
import random
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import torch
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    precision_recall_fscore_support,
)
from torch import nn
from torch.optim import AdamW
from torch.optim.lr_scheduler import ReduceLROnPlateau
from torch.utils.data import DataLoader, Dataset
from torchvision import datasets
from torchvision.datasets.folder import default_loader
from torchvision.models import Inception_V3_Weights, inception_v3
from torchvision.transforms import v2

MODEL_NAME = "inception_v3"
IMAGE_SIZE = 299
IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CHECKPOINT_DIR = PROJECT_ROOT / "outputs" / "models"
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "outputs" / "metrics"
DEFAULT_UNFREEZE: Tuple[str, ...] = ("Mixed_7a", "Mixed_7b", "Mixed_7c")

History = Dict[str, List[Any]]


# --------------------------------------------------------------------------- #
# Utilities
# --------------------------------------------------------------------------- #
def set_seed(seed: int = 42) -> None:
    """Seed python, numpy and torch (CPU + CUDA). cudnn.benchmark trades a bit
    of reproducibility for speed."""
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
        torch.backends.cudnn.benchmark = True


def _seed_worker(worker_id: int) -> None:
    worker_seed = torch.initial_seed() % 2**32
    np.random.seed(worker_seed)
    random.seed(worker_seed)


def get_device(name: str = "auto") -> torch.device:
    """Resolve 'auto' to CUDA when available, otherwise CPU."""
    if name == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    return torch.device(name)


def count_parameters(model: nn.Module) -> Tuple[int, int]:
    """Return (total, trainable) parameter counts."""
    total = sum(p.numel() for p in model.parameters())
    trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
    return total, trainable


def keep_frozen_batchnorm_in_eval(model: nn.Module) -> None:
    """Put every BatchNorm whose parameters are all frozen into eval mode.

    Call right after ``model.train()``. Otherwise frozen BN layers would still
    update their running mean/var from the small fruit dataset.
    """
    for module in model.modules():
        if isinstance(module, nn.modules.batchnorm._BatchNorm):
            params = list(module.parameters(recurse=False))
            if params and not any(p.requires_grad for p in params):
                module.eval()


def _split_outputs(outputs: Any) -> Tuple[torch.Tensor, Optional[torch.Tensor]]:
    """torchvision returns InceptionOutputs(logits, aux_logits) in train mode
    (when aux is enabled) and a plain tensor in eval mode."""
    if isinstance(outputs, torch.Tensor):
        return outputs, None
    return outputs.logits, outputs.aux_logits


def get_target_layer(model: nn.Module) -> nn.Module:
    """Grad-CAM target layer: the last Inception block, ``model.Mixed_7c``.

    Its output is [B, 2048, 8, 8] for a 299x299 input. Returns a module (not a
    string) so Member 3's Grad-CAM can register hooks directly.
    """
    return model.Mixed_7c


# --------------------------------------------------------------------------- #
# Model
# --------------------------------------------------------------------------- #
def build_model(
    num_classes: int = 100,
    dropout: float = 0.2,
    aux_logits: bool = True,
    pretrained: bool = True,
) -> nn.Module:
    """Build InceptionV3 with a frozen backbone and fresh classification heads.

    Args:
        num_classes: number of fruit classes.
        dropout: dropout before the final ``fc`` layer.
        aux_logits: keep the auxiliary classifier (used only while training).
        pretrained: load ImageNet weights (False is for offline smoke tests).
    """
    weights = Inception_V3_Weights.IMAGENET1K_V1 if pretrained else None
    # The ImageNet weights ship with aux_logits=True, so always build with it and
    # drop the aux branch afterwards if it is not wanted.
    model = inception_v3(weights=weights, aux_logits=True, dropout=dropout)
    # Inputs are ImageNet-normalized; transform_input=True maps them to the
    # [-1, 1] range the ported TF weights expect (see module docstring).
    model.transform_input = True

    for param in model.parameters():
        param.requires_grad = False

    model.fc = nn.Linear(model.fc.in_features, num_classes)
    if aux_logits:
        model.AuxLogits.fc = nn.Linear(model.AuxLogits.fc.in_features, num_classes)
    else:
        model.aux_logits = False
        model.AuxLogits = None
    return model


class InceptionV3Classifier:
    """Thin facade matching the UML class ``InceptionV3Classifier``.

    The functional API above is the real contract; this class only bundles it.
    The wrapped torchvision model is ``self.model`` (state-dict keys are the
    plain torchvision names, e.g. ``Mixed_7c...``).
    """

    def __init__(
        self,
        num_classes: int = 100,
        dropout: float = 0.2,
        aux_logits: bool = True,
        pretrained: bool = True,
    ) -> None:
        self.aux_logits = aux_logits
        self.model = build_model(num_classes, dropout, aux_logits, pretrained)

    def build_model(self, **kwargs: Any) -> nn.Module:
        self.model = build_model(**kwargs)
        return self.model

    def train_model(self, *args: Any, **kwargs: Any) -> History:
        return train_model(self.model, *args, **kwargs)

    def fine_tune(self, *args: Any, **kwargs: Any) -> History:
        return fine_tune(self.model, *args, **kwargs)

    def evaluate_model(self, *args: Any, **kwargs: Any) -> Dict[str, Any]:
        return evaluate_model(self.model, *args, **kwargs)

    def get_target_layer(self) -> nn.Module:
        return get_target_layer(self.model)


def load_for_inference(
    checkpoint_path: str | Path,
    num_classes: int = 100,
    device: str | torch.device = "cpu",
) -> nn.Module:
    """Load ``inception_v3_best.pt`` for PyTorch inference (eval mode).

    The checkpoint contains the auxiliary head, so the model is built with
    ``aux_logits=True``; in eval() it still returns plain logits.
    """
    device = torch.device(device)
    model = build_model(num_classes=num_classes, aux_logits=True, pretrained=False)
    state = torch.load(checkpoint_path, map_location=device, weights_only=True)
    model.load_state_dict(state)
    return model.to(device).eval()


# --------------------------------------------------------------------------- #
# Data
# --------------------------------------------------------------------------- #
def get_transforms(image_size: int = IMAGE_SIZE) -> Tuple[v2.Compose, v2.Compose]:
    """Return (train_transform, eval_transform). Use ``eval_transform`` in the API."""
    resize_size = 342 if image_size == IMAGE_SIZE else int(round(image_size / 0.875))
    train_tf = v2.Compose([
        v2.ToImage(),
        v2.RandomResizedCrop((image_size, image_size), scale=(0.7, 1.0), antialias=True),
        v2.RandomHorizontalFlip(p=0.5),
        v2.RandomRotation(degrees=15),
        v2.ColorJitter(brightness=0.2, contrast=0.2, saturation=0.2),
        v2.ToDtype(torch.float32, scale=True),
        v2.Normalize(IMAGENET_MEAN, IMAGENET_STD),
    ])
    eval_tf = v2.Compose([
        v2.ToImage(),
        v2.Resize(resize_size, antialias=True),
        v2.CenterCrop((image_size, image_size)),
        v2.ToDtype(torch.float32, scale=True),
        v2.Normalize(IMAGENET_MEAN, IMAGENET_STD),
    ])
    return train_tf, eval_tf


class SplitImageDataset(Dataset):
    """Dataset built from Member 1's ``splits.json``.

    Paths are relative to ``root``. For example, the shared project manifest is::

        {"train": ["data/train/apple/img_001.jpg", ...], "val": [...], "test": [...]}

    The class is taken from each path's parent folder. ``class_to_idx`` must be
    the team-wide mapping (sorted class folder names).
    """

    def __init__(
        self,
        root: Path,
        relative_paths: Sequence[str],
        class_to_idx: Dict[str, int],
        transform: Optional[v2.Compose] = None,
    ) -> None:
        self.root = Path(root)
        self.paths = [str(p) for p in relative_paths]
        self.class_to_idx = class_to_idx
        self.transform = transform
        self.targets = [class_to_idx[Path(p).parent.name] for p in self.paths]

    def __len__(self) -> int:
        return len(self.paths)

    def __getitem__(self, index: int) -> Tuple[torch.Tensor, int]:
        image = default_loader(str(self.root / self.paths[index]))  # PIL RGB
        if self.transform is not None:
            image = self.transform(image)
        return image, self.targets[index]


def build_dataloaders(
    data_dir: str | Path,
    batch_size: int = 32,
    num_workers: int = 2,
    image_size: int = IMAGE_SIZE,
    splits_json: Optional[str | Path] = None,
    seed: int = 42,
    pin_memory: bool = False,
) -> Tuple[DataLoader, DataLoader, DataLoader, List[str]]:
    """Create (train, val, test) loaders and the class-name list.

    Without ``splits_json``: expects ``data_dir/{train,val,test}/<class>/*``.
    With ``splits_json``: expects ``data_dir/<class>/*`` plus the split file.
    Augmentation is applied to the train split only.
    """
    data_dir = Path(data_dir)
    train_tf, eval_tf = get_transforms(image_size)

    if splits_json is None:
        train_ds = datasets.ImageFolder(data_dir / "train", transform=train_tf)
        val_ds = datasets.ImageFolder(data_dir / "val", transform=eval_tf)
        test_ds = datasets.ImageFolder(data_dir / "test", transform=eval_tf)
        if not (train_ds.classes == val_ds.classes == test_ds.classes):
            raise ValueError("train/val/test folders must contain the same classes")
        class_names = list(train_ds.classes)
    else:
        with open(splits_json, "r", encoding="utf-8") as handle:
            splits = json.load(handle)
        relative_paths = [
            path
            for split_name in ("train", "val", "test")
            for path in splits[split_name]
        ]
        class_names = sorted({Path(path).parent.name for path in relative_paths})
        if not class_names:
            raise ValueError("The split manifest contains no image paths.")
        class_to_idx = {name: i for i, name in enumerate(class_names)}
        train_ds = SplitImageDataset(data_dir, splits["train"], class_to_idx, train_tf)
        val_ds = SplitImageDataset(data_dir, splits["val"], class_to_idx, eval_tf)
        test_ds = SplitImageDataset(data_dir, splits["test"], class_to_idx, eval_tf)

    generator = torch.Generator()
    generator.manual_seed(seed)
    common: Dict[str, Any] = dict(
        batch_size=batch_size,
        num_workers=num_workers,
        pin_memory=pin_memory,
        persistent_workers=num_workers > 0,
        worker_init_fn=_seed_worker,
        generator=generator,
    )
    train_loader = DataLoader(train_ds, shuffle=True, drop_last=True, **common)
    val_loader = DataLoader(val_ds, shuffle=False, **common)
    test_loader = DataLoader(test_ds, shuffle=False, **common)
    return train_loader, val_loader, test_loader, class_names


# --------------------------------------------------------------------------- #
# Training core
# --------------------------------------------------------------------------- #
def _run_epoch(
    model: nn.Module,
    loader: DataLoader,
    criterion: nn.Module,
    device: torch.device,
    optimizer: Optional[torch.optim.Optimizer] = None,
    scaler: Optional["torch.amp.GradScaler"] = None,
    aux_weight: float = 0.4,
    use_amp: bool = True,
    grad_clip: Optional[float] = None,
) -> Tuple[float, float]:
    """One pass over ``loader``. Returns (main_loss, accuracy).

    The reported loss is the main-head loss only, so train and validation
    numbers are comparable; the aux term is still used for the gradient.
    """
    training = optimizer is not None
    if training:
        model.train()
        keep_frozen_batchnorm_in_eval(model)  # trick G
    else:
        model.eval()

    total_loss, correct, seen = 0.0, 0, 0
    grad_context = torch.enable_grad() if training else torch.inference_mode()
    with grad_context:
        for images, labels in loader:
            images = images.to(device, non_blocking=True)
            labels = labels.to(device, non_blocking=True)

            with torch.autocast(device_type=device.type, dtype=torch.float16, enabled=use_amp):
                outputs = model(images)
                logits, aux = _split_outputs(outputs)
                main_loss = criterion(logits, labels)
                loss = main_loss
                if training and aux is not None:
                    loss = main_loss + aux_weight * criterion(aux, labels)  # trick A

            if training:
                optimizer.zero_grad(set_to_none=True)
                if scaler is not None:
                    scaler.scale(loss).backward()
                    if grad_clip is not None:  # trick K: unscale before clipping
                        scaler.unscale_(optimizer)
                        nn.utils.clip_grad_norm_(
                            [p for g in optimizer.param_groups for p in g["params"]], grad_clip
                        )
                    scaler.step(optimizer)
                    scaler.update()
                else:
                    loss.backward()
                    if grad_clip is not None:
                        nn.utils.clip_grad_norm_(
                            [p for g in optimizer.param_groups for p in g["params"]], grad_clip
                        )
                    optimizer.step()

            batch = labels.size(0)
            total_loss += main_loss.item() * batch
            correct += (logits.argmax(dim=1) == labels).sum().item()
            seen += batch

    return total_loss / max(seen, 1), correct / max(seen, 1)


def _new_history() -> History:
    return {k: [] for k in
            ("stage", "epoch", "train_loss", "val_loss", "train_acc", "val_acc", "lr", "epoch_sec")}


def _fit(
    model: nn.Module,
    train_loader: DataLoader,
    val_loader: DataLoader,
    optimizer: torch.optim.Optimizer,
    epochs: int,
    stage: str,
    device: torch.device,
    checkpoint_path: Path,
    aux_weight: float,
    label_smoothing: float,
    patience: int,
    use_amp: bool,
    grad_clip: Optional[float],
    best_val_acc: float,
) -> History:
    """Shared loop: AMP, aux loss, early stopping, best-checkpoint saving."""
    criterion = nn.CrossEntropyLoss(label_smoothing=label_smoothing)  # trick E
    scaler = torch.amp.GradScaler(device.type, enabled=use_amp)  # created once
    scheduler = ReduceLROnPlateau(optimizer, mode="min", factor=0.5, patience=1, min_lr=1e-7)
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)

    history = _new_history()
    epochs_without_improvement = 0
    for epoch in range(1, epochs + 1):
        start = time.perf_counter()
        train_loss, train_acc = _run_epoch(
            model, train_loader, criterion, device, optimizer, scaler,
            aux_weight, use_amp, grad_clip,
        )
        val_loss, val_acc = _run_epoch(
            model, val_loader, criterion, device, use_amp=use_amp
        )
        scheduler.step(val_loss)

        history["stage"].append(stage)
        history["epoch"].append(epoch)
        history["train_loss"].append(train_loss)
        history["val_loss"].append(val_loss)
        history["train_acc"].append(train_acc)
        history["val_acc"].append(val_acc)
        history["lr"].append(max(g["lr"] for g in optimizer.param_groups))
        history["epoch_sec"].append(time.perf_counter() - start)
        print(
            f"[{stage}] epoch {epoch}/{epochs} | train loss {train_loss:.4f} acc {train_acc:.4f} "
            f"| val loss {val_loss:.4f} acc {val_acc:.4f} | {history['epoch_sec'][-1]:.0f}s"
        )

        if val_acc > best_val_acc + 1e-4:
            best_val_acc = val_acc
            epochs_without_improvement = 0
            torch.save(model.state_dict(), checkpoint_path)
        else:
            epochs_without_improvement += 1
            if epochs_without_improvement >= patience:  # trick F
                print(f"[{stage}] early stopping at epoch {epoch}")
                break

    if checkpoint_path.exists():
        model.load_state_dict(torch.load(checkpoint_path, map_location=device, weights_only=True))
    return history


def train_model(
    model: nn.Module,
    train_loader: DataLoader,
    val_loader: DataLoader,
    epochs: int = 8,
    lr: float = 3e-4,
    weight_decay: float = 1e-4,
    aux_weight: float = 0.4,
    device: str | torch.device = "cuda",
    label_smoothing: float = 0.1,
    patience: int = 3,
    checkpoint_path: str | Path = DEFAULT_CHECKPOINT_DIR / f"{MODEL_NAME}_best.pt",
    use_amp: Optional[bool] = None,
    grad_clip: Optional[float] = None,
) -> History:
    """Phase 1: train only the new heads (backbone frozen).

    Returns a history dict of per-epoch lists: stage, epoch, train_loss,
    val_loss, train_acc, val_acc, lr, epoch_sec. On return the model holds the
    best-validation weights, also saved at ``checkpoint_path``.
    """
    device = torch.device(device)
    use_amp = (device.type == "cuda") if use_amp is None else use_amp
    model.to(device)

    trainable = [p for p in model.parameters() if p.requires_grad]
    if not trainable:
        raise RuntimeError("No trainable parameters; build the model with build_model().")
    optimizer = AdamW(trainable, lr=lr, weight_decay=weight_decay)  # trick D
    return _fit(
        model, train_loader, val_loader, optimizer, epochs, "head", device,
        Path(checkpoint_path), aux_weight, label_smoothing, patience, use_amp,
        grad_clip, best_val_acc=-1.0,
    )


def fine_tune(
    model: nn.Module,
    train_loader: DataLoader,
    val_loader: DataLoader,
    epochs: int = 10,
    lr: float = 1e-4,
    weight_decay: float = 1e-4,
    aux_weight: float = 0.4,
    unfreeze_blocks: Sequence[str] = DEFAULT_UNFREEZE,
    device: str | torch.device = "cuda",
    backbone_lr_mult: float = 0.1,
    label_smoothing: float = 0.1,
    patience: int = 4,
    checkpoint_path: str | Path = DEFAULT_CHECKPOINT_DIR / f"{MODEL_NAME}_best.pt",
    best_val_acc: float = -1.0,
    use_amp: Optional[bool] = None,
    grad_clip: Optional[float] = None,
) -> History:
    """Phase 2: unfreeze the last Inception blocks and fine-tune.

    Differential learning rates: the unfrozen backbone blocks use
    ``lr * backbone_lr_mult`` (default 1e-5) and the heads (``fc`` and
    ``AuxLogits.fc``) use ``lr`` (default 1e-4). Pass ``best_val_acc`` from
    Phase 1 so the checkpoint is only overwritten if fine-tuning really
    improves validation accuracy.

    Default blocks are Mixed_7a/7b/7c (course notebook and team guide). For a
    more conservative run use ``unfreeze_blocks=("Mixed_7b", "Mixed_7c")``.
    """
    device = torch.device(device)
    use_amp = (device.type == "cuda") if use_amp is None else use_amp
    model.to(device)

    backbone_params: List[nn.Parameter] = []
    for name in unfreeze_blocks:
        if not hasattr(model, name):
            raise ValueError(f"InceptionV3 has no block named '{name}'")
        block = getattr(model, name)
        for param in block.parameters():
            param.requires_grad = True
        backbone_params.extend(block.parameters())

    head_params = list(model.fc.parameters())
    if getattr(model, "AuxLogits", None) is not None:
        head_params.extend(model.AuxLogits.fc.parameters())
    for param in head_params:
        param.requires_grad = True

    optimizer = AdamW(
        [
            {"params": backbone_params, "lr": lr * backbone_lr_mult},
            {"params": head_params, "lr": lr},
        ],
        weight_decay=weight_decay,
    )
    return _fit(
        model, train_loader, val_loader, optimizer, epochs, "fine_tune", device,
        Path(checkpoint_path), aux_weight, label_smoothing, patience, use_amp,
        grad_clip, best_val_acc=best_val_acc,
    )


# --------------------------------------------------------------------------- #
# Evaluation
# --------------------------------------------------------------------------- #
def evaluate_model(
    model: nn.Module,
    test_loader: DataLoader,
    device: str | torch.device = "cuda",
    class_names: Optional[Sequence[str]] = None,
    use_amp: bool = False,
) -> Dict[str, Any]:
    """Evaluate on a loader (use the TEST split) and return a JSON-ready dict.

    Keys: accuracy, precision_macro, recall_macro, f1_macro (plus the team
    contract aliases macro_precision / macro_recall / macro_f1), per_class,
    confusion_matrix, inference_ms (per image), params_m, num_samples.
    """
    device = torch.device(device)
    model.to(device).eval()
    num_classes = model.fc.out_features
    names = list(class_names) if class_names is not None else [str(i) for i in range(num_classes)]
    if len(names) != num_classes:
        raise ValueError(f"class_names has {len(names)} entries but the model has {num_classes}")

    all_true: List[int] = []
    all_pred: List[int] = []
    forward_seconds = 0.0
    with torch.inference_mode():
        for images, labels in test_loader:
            images = images.to(device, non_blocking=True)
            if device.type == "cuda":
                torch.cuda.synchronize()
            start = time.perf_counter()
            with torch.autocast(device_type=device.type, dtype=torch.float16, enabled=use_amp):
                logits = model(images)  # eval mode: plain tensor, no unpacking
            if device.type == "cuda":
                torch.cuda.synchronize()
            forward_seconds += time.perf_counter() - start
            all_pred.extend(logits.argmax(dim=1).cpu().tolist())
            all_true.extend(labels.tolist())

    label_ids = list(range(num_classes))
    p, r, f1, support = precision_recall_fscore_support(
        all_true, all_pred, labels=label_ids, zero_division=0
    )
    p_macro, r_macro, f1_macro, _ = precision_recall_fscore_support(
        all_true, all_pred, labels=label_ids, average="macro", zero_division=0
    )
    per_class = {
        names[i]: {
            "precision": float(p[i]),
            "recall": float(r[i]),
            "f1": float(f1[i]),
            "support": int(support[i]),
        }
        for i in label_ids
    }
    total_params, _ = count_parameters(model)
    return {
        "accuracy": float(accuracy_score(all_true, all_pred)),
        "precision_macro": float(p_macro),
        "recall_macro": float(r_macro),
        "f1_macro": float(f1_macro),
        "macro_precision": float(p_macro),
        "macro_recall": float(r_macro),
        "macro_f1": float(f1_macro),
        "per_class": per_class,
        "confusion_matrix": confusion_matrix(all_true, all_pred, labels=label_ids).tolist(),
        "inference_ms": 1000.0 * forward_seconds / max(len(all_true), 1),
        "params_m": total_params / 1e6,
        "num_samples": len(all_true),
    }


def history_to_records(history: History) -> List[Dict[str, Any]]:
    """Convert dict-of-lists to a list of per-epoch dicts."""
    keys = list(history.keys())
    return [{k: history[k][i] for k in keys} for i in range(len(history["epoch"]))]


def merge_histories(*histories: History) -> History:
    """Concatenate histories of several stages (head, fine_tune)."""
    merged = _new_history()
    for hist in histories:
        for key in merged:
            merged[key].extend(hist[key])
    return merged


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="FruitVision AI - InceptionV3 (Member 5)")
    parser.add_argument("--data-dir", required=True, type=Path)
    parser.add_argument("--splits-json", type=Path, default=None,
                        help="shared split manifest with image paths relative to --data-dir")
    parser.add_argument("--class-names", type=Path, default=None,
                        help="optional class_names.json (list, same order as labels)")
    parser.add_argument("--mode", choices=["head", "full"], default="full",
                        help="head = Phase 1 only; full = Phase 1 + fine-tuning")
    parser.add_argument("--epochs", type=int, default=8, help="Phase 1 epochs")
    parser.add_argument("--ft-epochs", type=int, default=10, help="Phase 2 epochs")
    parser.add_argument("--lr", type=float, default=3e-4, help="Phase 1 learning rate")
    parser.add_argument("--ft-lr", type=float, default=1e-4, help="Phase 2 head LR (backbone = 0.1x)")
    parser.add_argument("--weight-decay", type=float, default=1e-4)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--num-workers", type=int, default=2)
    parser.add_argument("--device", default="auto")
    parser.add_argument("--image-size", type=int, default=IMAGE_SIZE)
    parser.add_argument("--dropout", type=float, default=0.2)
    parser.add_argument("--aux-weight", type=float, default=0.4)
    parser.add_argument("--label-smoothing", type=float, default=0.1)
    parser.add_argument("--patience", type=int, default=3)
    parser.add_argument("--unfreeze", default=",".join(DEFAULT_UNFREEZE),
                        help="comma-separated Inception blocks to unfreeze in Phase 2")
    parser.add_argument("--grad-clip", type=float, default=None, help="e.g. 1.0 (off by default)")
    parser.add_argument("--no-amp", action="store_true")
    parser.add_argument("--no-aux", action="store_true", help="disable the auxiliary classifier")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--checkpoint-dir", type=Path, default=DEFAULT_CHECKPOINT_DIR)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    return parser.parse_args()


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, ensure_ascii=False)


def main() -> None:
    args = _parse_args()
    if not args.no_aux and args.image_size < IMAGE_SIZE:
        raise SystemExit("The auxiliary classifier needs 299x299 input; use --no-aux for smaller sizes.")

    set_seed(args.seed)
    device = get_device(args.device)
    use_amp = device.type == "cuda" and not args.no_amp
    print(f"Device: {device} | AMP: {use_amp}")

    train_loader, val_loader, test_loader, class_names = build_dataloaders(
        args.data_dir, args.batch_size, args.num_workers, args.image_size,
        args.splits_json, args.seed, pin_memory=device.type == "cuda",
    )
    if args.class_names is not None:
        with open(args.class_names, "r", encoding="utf-8") as handle:
            saved_class_names = json.load(handle)
        if saved_class_names != class_names:
            raise ValueError(
                "The supplied class_names.json does not match the dataset label order."
            )
    num_classes = len(class_names)
    _write_json(args.output_dir / "class_names.json", class_names)
    print(f"Classes: {num_classes} | train {len(train_loader.dataset)} "
          f"| val {len(val_loader.dataset)} | test {len(test_loader.dataset)}")

    model = build_model(num_classes, args.dropout, aux_logits=not args.no_aux).to(device)
    total, trainable = count_parameters(model)
    print(f"Parameters: {total / 1e6:.2f}M total, {trainable / 1e6:.2f}M trainable (head only)")

    checkpoint_path = args.checkpoint_dir / f"{MODEL_NAME}_best.pt"
    start_time = time.perf_counter()

    head_history = train_model(
        model, train_loader, val_loader, epochs=args.epochs, lr=args.lr,
        weight_decay=args.weight_decay, aux_weight=args.aux_weight, device=device,
        label_smoothing=args.label_smoothing, patience=args.patience,
        checkpoint_path=checkpoint_path, use_amp=use_amp, grad_clip=args.grad_clip,
    )
    stage_results: Dict[str, Dict[str, float]] = {}
    head_val_metrics = evaluate_model(model, val_loader, device, class_names)
    stage_results["head_only"] = {
        "accuracy": head_val_metrics["accuracy"],
        "f1_macro": head_val_metrics["f1_macro"],
        "best_val_acc": max(head_history["val_acc"]),
    }

    histories = [head_history]
    if args.mode == "full":
        ft_history = fine_tune(
            model, train_loader, val_loader, epochs=args.ft_epochs, lr=args.ft_lr,
            weight_decay=args.weight_decay, aux_weight=args.aux_weight,
            unfreeze_blocks=[b.strip() for b in args.unfreeze.split(",") if b.strip()],
            device=device, label_smoothing=args.label_smoothing,
            patience=args.patience + 1, checkpoint_path=checkpoint_path,
            best_val_acc=max(head_history["val_acc"]), use_amp=use_amp,
            grad_clip=args.grad_clip,
        )
        histories.append(ft_history)

    train_time_sec = time.perf_counter() - start_time
    history = merge_histories(*histories)

    # The model now holds the best-validation weights (reloaded inside _fit).
    final_val_metrics = evaluate_model(model, val_loader, device, class_names)
    metrics = evaluate_model(model, test_loader, device, class_names)
    stage_results["final"] = {
        "accuracy": final_val_metrics["accuracy"],
        "f1_macro": final_val_metrics["f1_macro"],
        "best_val_acc": max(history["val_acc"]),
    }
    metrics.update({
        "model": MODEL_NAME,
        "train_time_sec": train_time_sec,
        "stage_comparison": stage_results,
        "history": history_to_records(history),
        "config": {
            "mode": args.mode, "image_size": args.image_size, "batch_size": args.batch_size,
            "head_epochs": args.epochs, "fine_tune_epochs": args.ft_epochs,
            "head_lr": args.lr, "fine_tune_lr": args.ft_lr, "weight_decay": args.weight_decay,
            "dropout": args.dropout, "aux_weight": args.aux_weight,
            "label_smoothing": args.label_smoothing, "optimizer": "AdamW",
            "unfrozen_blocks": args.unfreeze if args.mode == "full" else "",
            "amp": use_amp, "seed": args.seed, "splits_json": str(args.splits_json),
        },
    })

    _write_json(args.output_dir / f"{MODEL_NAME}_history.json", history)
    _write_json(args.output_dir / f"{MODEL_NAME}_metrics.json", metrics)
    print(f"Test accuracy {metrics['accuracy']:.4f} | macro-F1 {metrics['f1_macro']:.4f} "
          f"| {metrics['inference_ms']:.1f} ms/img | train time {train_time_sec / 60:.1f} min")
    print(f"Saved: {checkpoint_path}, {args.output_dir / (MODEL_NAME + '_history.json')}, "
          f"{args.output_dir / (MODEL_NAME + '_metrics.json')}")


if __name__ == "__main__":
    main()


# =========================================================================== #
# Integration Notes for Member 6 (API) and Member 3 (Grad-CAM)
# =========================================================================== #
# 1. Input: 299x299, ImageNet mean/std normalization (NOT [-1, 1]). Use
#    ``get_transforms()[1]`` (the eval transform) in the API so training and
#    serving preprocess identically: Resize(342) -> CenterCrop(299).
#    Do NOT normalize to [-1, 1] yourself: the model does that internally.
# 2. Checkpoint: PyTorch state dict at outputs/models/inception_v3_best.pt.
#    Load for a PyTorch inference endpoint or Grad-CAM with
#    ``load_for_inference(path, num_classes=100, device)`` or:
#        model = build_model(100, aux_logits=True, pretrained=False)
#        model.load_state_dict(torch.load(path, map_location=device, weights_only=True))
#        model.to(device).eval()
#    (Build with aux_logits=True: the checkpoint contains the aux head.)
#    Not loadable from Keras; serve it with PyTorch or export to ONNX.
# 3. Grad-CAM: ``get_target_layer(model)`` returns ``model.Mixed_7c``; output
#    [B, 2048, 8, 8]. Call it with model.eval() (then forward returns a plain
#    tensor) and with gradients enabled (no torch.no_grad / inference_mode).
# 4. JSON files in outputs/metrics/:
#      inception_v3_history.json  -> dict of lists: stage, epoch, train_loss,
#                                    val_loss, train_acc, val_acc, lr, epoch_sec
#      inception_v3_metrics.json  -> accuracy, precision_macro, recall_macro,
#                                    f1_macro (aliases: macro_precision,
#                                    macro_recall, macro_f1), per_class
#                                    {name: precision/recall/f1/support},
#                                    confusion_matrix, inference_ms, params_m,
#                                    train_time_sec, stage_comparison
#                                    (head_only vs final), config, and
#                                    history (list of per-epoch dicts).
# 5. Metrics are computed on the TEST split only; validation drives early
#    stopping and checkpoint choice.
