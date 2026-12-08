"""
vgg16.py
========
Train a VGG16 transfer-learning model on the 9-class fruits dataset.

Place at : backend/scripts/vgg16.py
Run from : the project root (fruits-cv-project/)

    python backend/scripts/vgg16.py

Output (inside backend/saved_models/):
    vgg16_best.keras      -> best model (by val_accuracy)
    vgg16_metrics.json    -> accuracy / loss / training time
    vgg16_classes.json    -> class names in the exact order used by the model

IMPORTANT: preprocessing
------------------------
Images are fed to the model through `vgg16.preprocess_input`
(RGB -> BGR + ImageNet mean subtraction), NOT through `/255`.
At prediction time (backend/api.py) you must apply the same
`tf.keras.applications.vgg16.preprocess_input` to the image
before calling model.predict(...).
"""

import json
import time
from pathlib import Path

import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers
from tensorflow.keras.applications import VGG16
from tensorflow.keras.applications.vgg16 import preprocess_input

# --------------------------------------------------------------------------
# Configuration (matches the values documented in the project README)
# --------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parents[2]      # fruits-cv-project/
DATA_DIR = BASE_DIR / "data"
TRAIN_DIR = DATA_DIR / "train"
VAL_DIR = DATA_DIR / "validation"
TEST_DIR = DATA_DIR / "test"
SAVE_DIR = BASE_DIR / "backend" / "saved_models"

IMG_SIZE = (160, 160)
BATCH_SIZE = 16
EPOCHS_HEAD = 8          # phase 1: train only the new classifier head
EPOCHS_FINE = 4          # phase 2: fine-tune the last conv block
LR_HEAD = 1e-3
LR_FINE = 1e-5
VAL_SPLIT = 0.2          # used only if data/validation does not exist
SEED = 42

MODEL_PATH = SAVE_DIR / "vgg16_best.keras"
METRICS_PATH = SAVE_DIR / "vgg16_metrics.json"
CLASSES_PATH = SAVE_DIR / "vgg16_classes.json"

AUTOTUNE = tf.data.AUTOTUNE


# --------------------------------------------------------------------------
# Data
# --------------------------------------------------------------------------
def _prep(images, labels):
    """VGG16-specific preprocessing."""
    return preprocess_input(tf.cast(images, tf.float32)), labels


def load_datasets():
    """Load train / val (/ test) datasets from data/."""
    if not TRAIN_DIR.exists():
        raise FileNotFoundError(f"Training folder not found: {TRAIN_DIR}")

    common = dict(
        image_size=IMG_SIZE,
        batch_size=BATCH_SIZE,
        label_mode="categorical",
        seed=SEED,
    )

    if VAL_DIR.exists():
        train_ds = keras.utils.image_dataset_from_directory(
            TRAIN_DIR, shuffle=True, **common
        )
        val_ds = keras.utils.image_dataset_from_directory(
            VAL_DIR, shuffle=False, **common
        )
    else:
        print(f"[info] {VAL_DIR} not found -> using {int(VAL_SPLIT * 100)}% "
              f"of train as validation")
        train_ds = keras.utils.image_dataset_from_directory(
            TRAIN_DIR, validation_split=VAL_SPLIT, subset="training",
            shuffle=True, **common
        )
        val_ds = keras.utils.image_dataset_from_directory(
            TRAIN_DIR, validation_split=VAL_SPLIT, subset="validation",
            shuffle=False, **common
        )

    class_names = train_ds.class_names

    test_ds = None
    if TEST_DIR.exists():
        test_ds = keras.utils.image_dataset_from_directory(
            TEST_DIR, shuffle=False, class_names=class_names, **common
        )

    train_ds = train_ds.map(_prep, num_parallel_calls=AUTOTUNE).prefetch(AUTOTUNE)
    val_ds = val_ds.map(_prep, num_parallel_calls=AUTOTUNE).prefetch(AUTOTUNE)
    if test_ds is not None:
        test_ds = test_ds.map(_prep, num_parallel_calls=AUTOTUNE).prefetch(AUTOTUNE)

    return train_ds, val_ds, test_ds, class_names


# --------------------------------------------------------------------------
# Model
# --------------------------------------------------------------------------
def build_model(num_classes: int):
    augmentation = keras.Sequential(
        [
            layers.RandomFlip("horizontal"),
            layers.RandomRotation(0.2),
            layers.RandomZoom(0.2),
        ],
        name="augmentation",
    )

    base = VGG16(
        weights="imagenet",
        include_top=False,
        input_shape=IMG_SIZE + (3,),
    )
    base.trainable = False  # phase 1: frozen

    inputs = keras.Input(shape=IMG_SIZE + (3,))
    x = augmentation(inputs)          # active only during training
    x = base(x, training=False)
    x = layers.GlobalAveragePooling2D()(x)
    x = layers.Dense(256, activation="relu")(x)
    x = layers.Dropout(0.5)(x)
    outputs = layers.Dense(num_classes, activation="softmax")(x)

    model = keras.Model(inputs, outputs, name="vgg16_fruits")
    return model, base


def compile_model(model, lr):
    model.compile(
        optimizer=keras.optimizers.Adam(learning_rate=lr),
        loss="categorical_crossentropy",
        metrics=["accuracy"],
    )


def make_callbacks():
    return [
        keras.callbacks.ModelCheckpoint(
            str(MODEL_PATH),
            monitor="val_accuracy",
            save_best_only=True,
            verbose=1,
        ),
        keras.callbacks.EarlyStopping(
            monitor="val_accuracy",
            patience=3,
            restore_best_weights=True,
            verbose=1,
        ),
        keras.callbacks.ReduceLROnPlateau(
            monitor="val_loss", factor=0.5, patience=2, min_lr=1e-7, verbose=1
        ),
    ]


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------
def main():
    SAVE_DIR.mkdir(parents=True, exist_ok=True)
    tf.keras.utils.set_random_seed(SEED)

    train_ds, val_ds, test_ds, class_names = load_datasets()
    print(f"[info] classes ({len(class_names)}): {class_names}")

    model, base = build_model(len(class_names))
    callbacks = make_callbacks()
    start = time.time()

    # ---- Phase 1: train the classifier head only -------------------------
    print("\n===== Phase 1: training classifier head =====")
    compile_model(model, LR_HEAD)
    h1 = model.fit(
        train_ds, validation_data=val_ds,
        epochs=EPOCHS_HEAD, callbacks=callbacks,
    )

    # ---- Phase 2: fine-tune the last conv block (block5) -----------------
    print("\n===== Phase 2: fine-tuning block5 =====")
    base.trainable = True
    for layer in base.layers:
        layer.trainable = layer.name.startswith("block5")
    compile_model(model, LR_FINE)
    h2 = model.fit(
        train_ds, validation_data=val_ds,
        epochs=EPOCHS_FINE, callbacks=callbacks,
    )

    train_minutes = (time.time() - start) / 60

    # ---- Evaluate best model --------------------------------------------
    best = keras.models.load_model(MODEL_PATH)
    val_loss, val_acc = best.evaluate(val_ds, verbose=0)
    train_loss, train_acc = best.evaluate(train_ds, verbose=0)

    metrics = {
        "model": "vgg16",
        "val_accuracy": round(float(val_acc), 4),
        "val_loss": round(float(val_loss), 4),
        "train_accuracy": round(float(train_acc), 4),
        "train_loss": round(float(train_loss), 4),
        "training_time_minutes": round(train_minutes, 1),
        "epochs_run": len(h1.history["loss"]) + len(h2.history["loss"]),
        "image_size": list(IMG_SIZE),
        "batch_size": BATCH_SIZE,
        "preprocessing": "keras.applications.vgg16.preprocess_input",
    }

    if test_ds is not None:
        test_loss, test_acc = best.evaluate(test_ds, verbose=0)
        metrics["test_accuracy"] = round(float(test_acc), 4)
        metrics["test_loss"] = round(float(test_loss), 4)

    METRICS_PATH.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    CLASSES_PATH.write_text(json.dumps(class_names, indent=2), encoding="utf-8")

    print("\n===== Done =====")
    print(json.dumps(metrics, indent=2))
    print(f"Model   -> {MODEL_PATH}")
    print(f"Metrics -> {METRICS_PATH}")


if __name__ == "__main__":
    main()
