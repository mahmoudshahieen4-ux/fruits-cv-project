"""
vgg16.py
========
Train a VGG16 transfer-learning model on the 9-class fruits dataset, using the
SAME splits produced by backend/scripts/preprocessing.py (splits.json).

Place at : backend/scripts/vgg16.py
Run from : the project root (fruits-cv-project/)

    python backend/scripts/preprocessing.py     # once: builds splits.json
    python backend/scripts/vgg16.py

Outputs (inside backend/saved_models/):
    vgg16_best.keras          best model (by val_accuracy)
    models_comparison.json    "vgg16" entry added/updated -> served by /models
                              -> shown in the frontend (Models Comparison tab)
Also writes backend/eval_output/vgg16_history.json

Preprocessing
-------------
Images go through tf.keras.applications.vgg16.preprocess_input
(RGB -> BGR + ImageNet mean subtraction), NOT /255. The API must apply the
same function at predict time: add 'vgg16' to get_preprocessing_function() in
scripts/preprocessing.py (see the note at the bottom of this file).
"""
import json
import sys
import time
from pathlib import Path

import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers, Model
from tensorflow.keras.applications import VGG16
from tensorflow.keras.applications.vgg16 import preprocess_input
from tensorflow.keras.callbacks import ModelCheckpoint, EarlyStopping, ReduceLROnPlateau

# Make backend/ importable (config.py) and backend/scripts/ (preprocessing.py)
BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import (  # noqa: E402
    IMG_SIZE, BATCH_SIZE, SEED, NUM_CLASSES,
    SAVED_MODELS_DIR, EVAL_OUTPUT_DIR, COMPARISON_FILE,
)
from preprocessing import load_splits, get_class_names  # noqa: E402

# --------------------------------------------------------------------------
# Settings
# --------------------------------------------------------------------------
EPOCHS_HEAD = 8      # phase 1: train only the new classifier head
EPOCHS_FINE = 5      # phase 2: fine-tune block5
LR_HEAD = 1e-3
LR_FINE = 1e-5

MODEL_NAME = "vgg16"
MODEL_PATH = SAVED_MODELS_DIR / "vgg16_best.keras"
HISTORY_PATH = EVAL_OUTPUT_DIR / "vgg16_history.json"

AUTOTUNE = tf.data.AUTOTUNE


# --------------------------------------------------------------------------
# Data (same splits.json + same 9 classes as every other model)
# --------------------------------------------------------------------------
def load_datasets(batch_size=BATCH_SIZE):
    splits = load_splits()                       # absolute paths from splits.json
    class_names = get_class_names()              # the 9 TARGET_CLASSES, fixed order
    label_map = {c: i for i, c in enumerate(class_names)}

    def read_and_prep(path, label):
        img = tf.io.read_file(path)
        img = tf.image.decode_jpeg(img, channels=3)
        img = tf.image.resize(img, IMG_SIZE)
        img = preprocess_input(img)              # VGG16-specific
        return img, label

    def make_ds(paths, shuffle):
        labels = [label_map[Path(p).parent.name] for p in paths]
        ds = tf.data.Dataset.from_tensor_slices((paths, labels))
        if shuffle:
            ds = ds.shuffle(len(paths), seed=SEED, reshuffle_each_iteration=True)
        ds = ds.map(read_and_prep, num_parallel_calls=AUTOTUNE)
        return ds.batch(batch_size).prefetch(AUTOTUNE)

    train_ds = make_ds(splits["train"], shuffle=True)
    val_ds = make_ds(splits["val"], shuffle=False)
    test_ds = make_ds(splits["test"], shuffle=False)
    return train_ds, val_ds, test_ds, class_names


# --------------------------------------------------------------------------
# Model
# --------------------------------------------------------------------------
def build_model(num_classes=NUM_CLASSES):
    augmentation = keras.Sequential(
        [
            layers.RandomFlip("horizontal"),
            layers.RandomRotation(0.2),
            layers.RandomZoom(0.2),
        ],
        name="augmentation",
    )

    base = VGG16(weights="imagenet", include_top=False, input_shape=IMG_SIZE + (3,))
    base.trainable = False                       # phase 1: frozen

    inputs = keras.Input(shape=IMG_SIZE + (3,))
    x = augmentation(inputs)                     # active only during training
    x = base(x, training=False)
    x = layers.GlobalAveragePooling2D()(x)
    x = layers.Dense(256, activation="relu")(x)
    x = layers.Dropout(0.5)(x)
    outputs = layers.Dense(num_classes, activation="softmax")(x)

    model = Model(inputs, outputs, name="vgg16_fruits")
    return model, base


def compile_model(model, lr):
    # Labels are integer class ids -> sparse loss (same as the other models)
    model.compile(
        optimizer=keras.optimizers.Adam(learning_rate=lr),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )


def make_callbacks(patience, lr_patience):
    return [
        EarlyStopping(monitor="val_accuracy", mode="max", patience=patience,
                      restore_best_weights=True, verbose=1),
        ReduceLROnPlateau(monitor="val_loss", factor=0.5, patience=lr_patience,
                          min_lr=1e-7, verbose=1),
    ]


# --------------------------------------------------------------------------
# Save numbers where the backend/frontend read them
# --------------------------------------------------------------------------
def read_json_any_encoding(path):
    """models_comparison.json may be UTF-16 (PowerShell) or UTF-8."""
    raw = Path(path).read_bytes()
    for enc in ("utf-8-sig", "utf-16"):
        try:
            return json.loads(raw.decode(enc))
        except (UnicodeDecodeError, json.JSONDecodeError):
            continue
    raise ValueError(f"Could not decode JSON file: {path}")


def save_comparison_entry(entry):
    comparison = []
    if COMPARISON_FILE.exists():
        comparison = read_json_any_encoding(COMPARISON_FILE)
    comparison = [c for c in comparison if c.get("model_name") != MODEL_NAME]
    comparison.append(entry)
    COMPARISON_FILE.write_text(json.dumps(comparison, indent=2), encoding="utf-8")


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------
def main():
    SAVED_MODELS_DIR.mkdir(parents=True, exist_ok=True)
    EVAL_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    tf.keras.utils.set_random_seed(SEED)

    train_ds, val_ds, test_ds, class_names = load_datasets()
    print(f"[info] classes ({len(class_names)}): {class_names}")

    model, base = build_model(len(class_names))

    # One checkpoint shared by both phases: phase 2 can never overwrite a
    # better phase-1 model.
    checkpoint = ModelCheckpoint(
        str(MODEL_PATH), monitor="val_accuracy", mode="max",
        save_best_only=True, verbose=1,
    )
    start = time.time()

    # ---- Phase 1: classifier head only -----------------------------------
    print("\n===== Phase 1: training classifier head =====")
    compile_model(model, LR_HEAD)
    h1 = model.fit(
        train_ds, validation_data=val_ds, epochs=EPOCHS_HEAD,
        callbacks=[checkpoint] + make_callbacks(patience=3, lr_patience=2),
    )

    # ---- Phase 2: fine-tune block5 ---------------------------------------
    print("\n===== Phase 2: fine-tuning block5 =====")
    base.trainable = True
    for layer in base.layers:
        layer.trainable = layer.name.startswith("block5")
    compile_model(model, LR_FINE)               # recompile after changing trainable
    h2 = model.fit(
        train_ds, validation_data=val_ds, epochs=EPOCHS_FINE,
        callbacks=[checkpoint] + make_callbacks(patience=2, lr_patience=1),
    )

    train_minutes = (time.time() - start) / 60

    # ---- Evaluate the BEST saved checkpoint ------------------------------
    best = keras.models.load_model(MODEL_PATH)
    val_loss, val_acc = best.evaluate(val_ds, verbose=0)
    test_loss, test_acc = best.evaluate(test_ds, verbose=0)

    all_val = h1.history.get("val_accuracy", []) + h2.history.get("val_accuracy", [])
    all_train = h1.history.get("accuracy", []) + h2.history.get("accuracy", [])
    best_epoch = max(range(len(all_val)), key=lambda i: all_val[i])

    entry = {
        "model_name": MODEL_NAME,                # key the frontend looks for
        "best_epoch": best_epoch + 1,
        "train_accuracy": float(all_train[best_epoch]),
        "val_accuracy": float(val_acc),
        "val_loss": float(val_loss),
        "test_accuracy": float(test_acc),
        "test_loss": float(test_loss),
        "training_time_minutes": float(train_minutes),
    }
    save_comparison_entry(entry)

    HISTORY_PATH.write_text(
        json.dumps({"phase1": h1.history, "phase2": h2.history}, indent=2),
        encoding="utf-8",
    )

    print("\n===== Done =====")
    print(json.dumps(entry, indent=2))
    print(f"Model   -> {MODEL_PATH}")
    print(f"Metrics -> {COMPARISON_FILE}")


if __name__ == "__main__":
    main()


# --------------------------------------------------------------------------
# Needed OUTSIDE this file so the backend/frontend show VGG16
# --------------------------------------------------------------------------
# 1) backend/config.py
#        MODEL_NAMES = ["custom_cnn", "vgg16", "resnet101", "densenet121", "inception_v3"]
#
# 2) backend/scripts/preprocessing.py  -> get_preprocessing_function():
#        if model_name in ['vgg16', 'vgg19']:
#            return tf.keras.applications.vgg16.preprocess_input
#        elif model_name in ['resnet101', ...   (existing branches unchanged)
#
# 3) backend/api.py  -> in /models replace
#        with open(COMPARISON_FILE, 'r') as f: comparison_data = json.load(f)
#    by a reader that accepts UTF-16 (read_json_any_encoding above), because
#    models_comparison.json in the repo is UTF-16.
