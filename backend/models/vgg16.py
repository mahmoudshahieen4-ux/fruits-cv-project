"""
VGG16 transfer learning model for Fruits CV Classification
Two-phase training: feature extraction + fine-tuning (block5)

Follows the same interface as ResNet101Model / DenseNet121Model so it plugs
into train_models.py, evaluate_models.py and api.py.

Preprocessing: tf.keras.applications.vgg16.preprocess_input (RGB -> BGR + mean
subtraction). It is applied OUTSIDE the model (data pipeline in training,
preprocess_single_image() in the API), see scripts/preprocessing.py.
"""
import sys
import json
from pathlib import Path
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers, Model
from tensorflow.keras.applications import VGG16
from tensorflow.keras.callbacks import ModelCheckpoint, EarlyStopping, ReduceLROnPlateau

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))
from config import (
    IMG_SIZE, NUM_CLASSES, SAVED_MODELS_DIR, EVAL_OUTPUT_DIR, COMPARISON_FILE
)
from json_utils import read_json_any_encoding, write_json_utf8


class VGG16Model:
    """VGG16 with two-phase transfer learning"""

    def __init__(self, input_shape=(160, 160, 3), num_classes=NUM_CLASSES):
        self.input_shape = input_shape
        self.num_classes = num_classes
        self.model = None
        self.history_phase1 = None
        self.history_phase2 = None

    def build_model(self, trainable_base=False):
        """Build VGG16 model with custom head (GAP -> Dense 256 -> Dropout -> Softmax)"""
        base_model = VGG16(
            include_top=False,
            weights='imagenet',
            input_shape=self.input_shape,
        )
        base_model.trainable = trainable_base

        inputs = layers.Input(shape=self.input_shape)
        x = base_model(inputs, training=False)
        x = layers.GlobalAveragePooling2D()(x)
        x = layers.Dense(256, activation='relu')(x)
        x = layers.Dropout(0.5)(x)
        outputs = layers.Dense(self.num_classes, activation='softmax')(x)

        self.model = Model(inputs=inputs, outputs=outputs, name='vgg16_fruits')
        return self.model

    def _compile(self, learning_rate):
        # Labels come from create_dataloaders() as integer ids -> sparse loss
        self.model.compile(
            optimizer=keras.optimizers.Adam(learning_rate=learning_rate),
            loss='sparse_categorical_crossentropy',
            metrics=['accuracy']
        )

    def train_model(self, train_ds, val_ds, epochs_phase1=8, epochs_phase2=5):
        """
        Two-phase training:
        Phase 1: Feature extraction (base frozen)
        Phase 2: Fine-tuning (block5 unfrozen, low LR)
        """
        model_path = SAVED_MODELS_DIR / "vgg16_best.keras"

        # One checkpoint object for both phases so "best" carries over and
        # phase 2 can never overwrite a better phase-1 model.
        checkpoint = ModelCheckpoint(
            str(model_path),
            monitor='val_accuracy',
            save_best_only=True,
            mode='max',
            verbose=1
        )

        # ---- Phase 1 ----
        print("\n" + "=" * 70)
        print("PHASE 1: Feature Extraction (base frozen)")
        print("=" * 70)

        if self.model is None:
            self.build_model(trainable_base=False)

        self._compile(1e-3)

        history1 = self.model.fit(
            train_ds,
            validation_data=val_ds,
            epochs=epochs_phase1,
            callbacks=[
                checkpoint,
                EarlyStopping(monitor='val_accuracy', mode='max', patience=3,
                              restore_best_weights=True, verbose=1),
                ReduceLROnPlateau(monitor='val_loss', factor=0.5, patience=2,
                                  min_lr=1e-7, verbose=1),
            ],
            verbose=1
        )
        self.history_phase1 = history1.history

        # ---- Phase 2 ----
        print("\n" + "=" * 70)
        print("PHASE 2: Fine-Tuning (block5 unfrozen)")
        print("=" * 70)

        base_model = self.model.get_layer('vgg16')
        base_model.trainable = True
        for layer in base_model.layers:
            layer.trainable = layer.name.startswith('block5')

        # Recompile after changing trainable flags, lower LR
        self._compile(1e-5)

        history2 = self.model.fit(
            train_ds,
            validation_data=val_ds,
            epochs=epochs_phase2,
            callbacks=[
                checkpoint,
                EarlyStopping(monitor='val_accuracy', mode='max', patience=2,
                              restore_best_weights=True, verbose=1),
                ReduceLROnPlateau(monitor='val_loss', factor=0.5, patience=1,
                                  min_lr=1e-7, verbose=1),
            ],
            verbose=1
        )
        self.history_phase2 = history2.history

        history_path = EVAL_OUTPUT_DIR / "vgg16_history.json"
        with open(history_path, 'w', encoding='utf-8') as f:
            json.dump({
                'phase1': self.history_phase1,
                'phase2': self.history_phase2
            }, f, indent=2)

        print("\n[+] Training complete!")
        print(f"    Model saved: {model_path}")
        print(f"    History saved: {history_path}")

        return {'phase1': self.history_phase1, 'phase2': self.history_phase2}

    def fine_tune(self, train_ds, val_ds, epochs=5):
        """Alias for train_model phase 2"""
        return self.train_model(train_ds, val_ds, epochs_phase1=0, epochs_phase2=epochs)

    def evaluate_model(self, test_ds):
        """Evaluate model on test set"""
        if self.model is None:
            raise ValueError("Model not built or trained yet")

        print("\n[*] Evaluating VGG16...")
        results = self.model.evaluate(test_ds, verbose=1)

        metrics = {
            'test_loss': float(results[0]),
            'test_accuracy': float(results[1])
        }
        print("[+] Evaluation complete!")
        print(f"    Test Loss: {metrics['test_loss']:.4f}")
        print(f"    Test Accuracy: {metrics['test_accuracy']:.4f}")
        return metrics

    def save_comparison_entry(self, val_ds, test_ds=None,
                              training_time_minutes=None, history=None):
        """
        Evaluate the BEST saved checkpoint and upsert a "vgg16" entry into
        saved_models/models_comparison.json, which /models serves to the frontend.
        Keys match the other entries: model_name, train_accuracy, val_accuracy,
        val_loss, training_time_minutes (+ test_accuracy / test_loss).
        """
        best = self.load_model()

        val_loss, val_acc = best.evaluate(val_ds, verbose=0)
        entry = {
            'model_name': 'vgg16',
            'val_accuracy': float(val_acc),
            'val_loss': float(val_loss),
        }

        # Same convention as the other models: best epoch of the best phase.
        if history:
            all_val = (history['phase1'].get('val_accuracy', []) +
                       history['phase2'].get('val_accuracy', []))
            all_train = (history['phase1'].get('accuracy', []) +
                         history['phase2'].get('accuracy', []))
            if all_val:
                best_epoch = max(range(len(all_val)), key=lambda i: all_val[i])
                entry['best_epoch'] = best_epoch + 1
                if all_train:
                    entry['train_accuracy'] = float(all_train[best_epoch])

        if test_ds is not None:
            test_loss, test_acc = best.evaluate(test_ds, verbose=0)
            entry['test_loss'] = float(test_loss)
            entry['test_accuracy'] = float(test_acc)

        if training_time_minutes is not None:
            entry['training_time_minutes'] = float(training_time_minutes)

        comparison = []
        if COMPARISON_FILE.exists():
            comparison = read_json_any_encoding(COMPARISON_FILE)
        comparison = [c for c in comparison if c.get('model_name') != 'vgg16']
        comparison.append(entry)
        write_json_utf8(COMPARISON_FILE, comparison)

        print(f"[+] VGG16 metrics saved to {COMPARISON_FILE}")
        return entry

    def get_target_layer(self):
        """Get target layer for Grad-CAM"""
        return "block5_conv3"

    def load_model(self, model_path=None):
        """Load saved model"""
        if model_path is None:
            model_path = SAVED_MODELS_DIR / "vgg16_best.keras"

        self.model = keras.models.load_model(model_path)
        print(f"[+] Model loaded from {model_path}")
        return self.model
