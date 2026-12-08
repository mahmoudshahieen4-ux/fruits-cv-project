"""Data preprocessing and splitting script"""
import json
import shutil
from pathlib import Path
from sklearn.model_selection import train_test_split
import sys

backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))

from config import PROJECT_ROOT, DATA_DIR, TRAIN_DIR, VAL_DIR, TEST_DIR
from config import TRAIN_SPLIT, VAL_SPLIT, TEST_SPLIT, SEED, SPLITS_FILE, TARGET_CLASSES


def load_splits():
    if not SPLITS_FILE.exists():
        raise FileNotFoundError(f"Splits file not found: {SPLITS_FILE}")
    with open(SPLITS_FILE, 'r', encoding='utf-8') as f:
        splits = json.load(f)
    for split_name in splits:
        splits[split_name] = [str(PROJECT_ROOT / path.replace('\\', '/')) for path in splits[split_name]]
    return splits


def clean_data():
    print("=== Starting Data Cleaning ===")
    for dir_path in [VAL_DIR, TEST_DIR]:
        if dir_path.exists():
            print(f"Removing: {dir_path}")
            shutil.rmtree(dir_path)
    all_images = []
    for class_dir in TRAIN_DIR.iterdir():
        if class_dir.is_dir() and class_dir.name in TARGET_CLASSES:
            for img_path in class_dir.glob("*.jpg"):
                rel_path = img_path.relative_to(PROJECT_ROOT).as_posix()
                all_images.append((rel_path, class_dir.name))
    print(f"Found {len(all_images)} images")
    return all_images


if __name__ == "__main__":
    print("Preprocessing module loaded")