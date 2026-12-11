"""Dataset preparation and EDA for FruitVision."""

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from member6_inceptionv3.inception_v3 import build_dataloaders


def load_and_clean_data(data_dir=ROOT / "data"):
    data_dir = Path(data_dir)
    classes = sorted(p.name for p in (data_dir / "train").iterdir() if p.is_dir())
    return {"data_dir": data_dir, "classes": classes, "class_count": len(classes)}


def split_train_val_test(data_dir=ROOT / "data", manifest=None):
    path = Path(manifest or Path(data_dir) / "splits.json")
    return json.loads(path.read_text(encoding="utf-8"))


def create_dataloaders(data_dir=ROOT, batch_size=16, image_size=160, splits_json=ROOT / "data/splits.json"):
    return build_dataloaders(data_dir, batch_size, num_workers=0, image_size=image_size, splits_json=splits_json)


def run_eda(data_dir=ROOT / "data", output_dir=ROOT / "outputs/eda"):
    import matplotlib.pyplot as plt

    splits = split_train_val_test(data_dir)
    classes = load_and_clean_data(data_dir)["classes"]
    counts = {split: dict(Counter(Path(p).parent.name for p in paths)) for split, paths in splits.items()}

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    summary = {"classes": classes, "class_count": len(classes), "counts": counts}
    (output_dir / "eda_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    totals = [sum(counts[split].get(name, 0) for split in counts) for name in classes]
    figure, axis = plt.subplots(figsize=(10, 4))
    axis.bar(classes, totals)
    axis.tick_params(axis="x", rotation=35)
    axis.set_ylabel("Images")
    figure.tight_layout()
    figure.savefig(output_dir / "class_distribution.png")
    plt.close(figure)

    return {"classes": classes, "counts": counts}
