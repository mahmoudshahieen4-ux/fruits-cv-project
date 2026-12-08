"""
DenseNet121 transfer learning model
"""
import sys
import json
from pathlib import Path
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers, Model
from tensorflow.keras.applications import DenseNet121
from tensorflow.keras.callbacks import ModelCheckpoint, EarlyStopping

sys.path.append(str(Path(__file__).parent.parent))
from config import IMG_SIZE, NUM_CLASSES, SAVED_MODELS_DIR, EVAL_OUTPUT_DIR


class DenseNet121Model:
    """DenseNet121 with two-phase transfer learning"""
    
    def __init__(self, input_shape=(160, 160, 3), num_classes=9):
        self.input_shape = input_shape
        self.num_classes = num_classes
        self.model = None
        self.history_phase1 = None
        self.history_phase2 = None
        
    def build_model(self, trainable_base=False):
        """Build DenseNet121 model"""
        base_model = DenseNet121(
            include_top=False,
            weights='imagenet',
            input_shape=self.input_shape,
            pooling='avg'
        )
        
        base_model.trainable = trainable_base
        
        inputs = layers.Input(shape=self.input_shape)
        x = base_model(inputs, training=False)
        x = layers.Dropout(0.5)(x)
        outputs = layers.Dense(self.num_classes, activation='softmax')(x)
        
        self.model = Model(inputs=inputs, outputs=outputs, name='densenet121')
        return self.model
    
    def train_model(self, train_ds, val_ds, epochs_phase1=8, epochs_phase2=5):
        """Two-phase training"""
        model_path = SAVED_MODELS_DIR / "densenet121_best.keras"
        
        # Phase 1
        print("\n" + "="*70)
        print("PHASE 1: Feature Extraction")
        print("="*70)
        
        if self.model is None:
            self.build_model(trainable_base=False)
        
        self.model.compile(
            optimizer=keras.optimizers.Adam(0.001),
            loss='sparse_categorical_crossentropy',
            metrics=['accuracy']
        )
        
        history1 = self.model.fit(
            train_ds,
            validation_data=val_ds,
            epochs=epochs_phase1,
            callbacks=[
                ModelCheckpoint(str(model_path), monitor='val_loss', save_best_only=True, verbose=1),
                EarlyStopping(monitor='val_loss', patience=3, restore_best_weights=True, verbose=1)
            ],
            verbose=1
        )
        
        self.history_phase1 = history1.history
        
        # Phase 2
        print("\n" + "="*70)
        print("PHASE 2: Fine-Tuning")
        print("="*70)
        
        base_model = self.model.layers[1]
        base_model.trainable = True
        
        # Freeze all except last dense blocks
        for layer in base_model.layers:
            if 'conv5_block' in layer.name:
                layer.trainable = True
            elif isinstance(layer, layers.BatchNormalization):
                layer.trainable = False
            else:
                layer.trainable = False
        
        self.model.compile(
            optimizer=keras.optimizers.Adam(1e-5),
            loss='sparse_categorical_crossentropy',
            metrics=['accuracy']
        )
        
        history2 = self.model.fit(
            train_ds,
            validation_data=val_ds,
            epochs=epochs_phase2,
            callbacks=[
                ModelCheckpoint(str(model_path), monitor='val_loss', save_best_only=True, verbose=1),
                EarlyStopping(monitor='val_loss', patience=2, restore_best_weights=True, verbose=1)
            ],
            verbose=1
        )
        
        self.history_phase2 = history2.history
        
        # Save history
        with open(EVAL_OUTPUT_DIR / "densenet121_history.json", 'w') as f:
            json.dump({'phase1': self.history_phase1, 'phase2': self.history_phase2}, f, indent=2)
        
        print(f"[+] Training complete! Model: {model_path}")
        return {'phase1': self.history_phase1, 'phase2': self.history_phase2}
    
    def fine_tune(self, train_ds, val_ds, epochs=5):
        return self.train_model(train_ds, val_ds, epochs_phase1=0, epochs_phase2=epochs)
    
    def evaluate_model(self, test_ds):
        if self.model is None:
            raise ValueError("Model not trained")
        results = self.model.evaluate(test_ds, verbose=1)
        return {'test_loss': float(results[0]), 'test_accuracy': float(results[1])}
    
    def get_target_layer(self):
        return "relu"
    
    def load_model(self, model_path=None):
        if model_path is None:
            model_path = SAVED_MODELS_DIR / "densenet121_best.keras"
        self.model = keras.models.load_model(model_path)
        return self.model
