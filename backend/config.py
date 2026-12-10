"""
Configuration file for the Fruits CV Project
Contains all shared constants and paths
"""
from pathlib import Path

# Project root directory
PROJECT_ROOT = Path(__file__).parent.parent.resolve()

# Data directory
DATA_DIR = PROJECT_ROOT / "data"

# Verify data directories exist
TRAIN_DIR = DATA_DIR / "train"
VAL_DIR = DATA_DIR / "val"
TEST_DIR = DATA_DIR / "test"

# Backend directories
BACKEND_DIR = PROJECT_ROOT / "backend"
SAVED_MODELS_DIR = BACKEND_DIR / "saved_models"
EDA_OUTPUT_DIR = BACKEND_DIR / "eda_output"
EVAL_OUTPUT_DIR = BACKEND_DIR / "eval_output"

# Create necessary directories
SAVED_MODELS_DIR.mkdir(parents=True, exist_ok=True)
EDA_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
EVAL_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Image settings
IMG_SIZE = (160, 160)

# Training settings
BATCH_SIZE = 16
EPOCHS = 8
SEED = 42
TRAIN_SPLIT = 0.70  # 70% train
VAL_SPLIT = 0.15    # 15% validation
TEST_SPLIT = 0.15   # 15% test

# Model names
MODEL_NAMES = ["custom_cnn", "vgg16", "resnet101", "densenet121", "inception_v3"]

# Class names file
CLASSES_FILE = SAVED_MODELS_DIR / "classes.json"
COMPARISON_FILE = SAVED_MODELS_DIR / "models_comparison.json"

# EDA output files
EDA_SUMMARY_FILE = EDA_OUTPUT_DIR / "eda_summary.json"
CLASS_DISTRIBUTION_PLOT = EDA_OUTPUT_DIR / "class_distribution.png"
SAMPLE_GRID_PLOT = EDA_OUTPUT_DIR / "sample_grid.png"

# Evaluation output files
SPLITS_FILE = EVAL_OUTPUT_DIR / "splits.json"
COMPARISON_EVAL_FILE = EVAL_OUTPUT_DIR / "comparison.json"

# Number of classes - Using first 9 classes
NUM_CLASSES = 9

# Target fruit classes (first 9 alphabetically from train)
TARGET_CLASSES = [
    "abiu", "acai", "acerola", "ackee", "ambarella",
    "apple", "apricot", "avocado", "banana"
]
