"""Shared paths and model names for the API and notebooks."""
from __future__ import annotations

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
TRAIN_DIR = DATA_DIR / "train"
VAL_DIR = DATA_DIR / "val"
TEST_DIR = DATA_DIR / "test"

OUTPUTS_DIR = PROJECT_ROOT / "outputs"
SAVED_MODELS_DIR = OUTPUTS_DIR / "models"
EDA_OUTPUT_DIR = OUTPUTS_DIR / "eda"
EVAL_OUTPUT_DIR = OUTPUTS_DIR / "metrics"
for directory in (SAVED_MODELS_DIR, EDA_OUTPUT_DIR, EVAL_OUTPUT_DIR):
    directory.mkdir(parents=True, exist_ok=True)

IMG_SIZE = (160, 160)
SEED = 42
MODEL_NAMES = [
    "custom_cnn", "vgg16", "resnet101", "densenet121", "inception_v3",
]

CLASSES_FILE = SAVED_MODELS_DIR / "classes.json"
CLASS_NAMES_FILE = SAVED_MODELS_DIR / "class_names.json"
COMPARISON_FILE = EVAL_OUTPUT_DIR / "comparison.json"
EDA_SUMMARY_FILE = EDA_OUTPUT_DIR / "eda_summary.json"
CLASS_DISTRIBUTION_PLOT = EDA_OUTPUT_DIR / "class_distribution.png"
SAMPLE_GRID_PLOT = EDA_OUTPUT_DIR / "sample_grid.png"
SPLITS_FILE = DATA_DIR / "splits.json"
COMPARISON_EVAL_FILE = COMPARISON_FILE


def _load_class_names() -> list[str]:
    names_file = DATA_DIR / "classname.txt"
    if names_file.is_file():
        names = [line.strip() for line in names_file.read_text(encoding="utf-8").splitlines() if line.strip()]
        if names:
            return sorted(names)
    return sorted(path.name for path in TRAIN_DIR.iterdir() if path.is_dir())


ALL_CLASSES = _load_class_names()
NUM_CLASSES = min(int(os.getenv("FRUITS_NUM_CLASSES", str(len(ALL_CLASSES)))), len(ALL_CLASSES))
TARGET_CLASSES = ALL_CLASSES[:NUM_CLASSES]
