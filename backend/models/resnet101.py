"""
ResNet101 transfer learning model for Fruits CV Classification
Two-phase training: feature extraction + fine-tuning
"""
import sys
import json
from pathlib import Path
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers, Model
from tensorflow.keras.applications import ResNet101
from tensorflow.keras.callbacks import ModelCheckpoint, EarlyStopping, ReduceLROnPlateau

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))
from config import IMG_SIZE, NUM_CLASSES, SAVED_MODELS_DIR, EVAL_OUTPUT_DIR


class ResNet101Model:
    """ResNet101 with two-phase transfer learning"""
    
    def __init__(self, input_shape=(160, 160, 3), num_classes=9):
        self.input_shape = input_shape
        self.num_classes = num_classes
        self.model = None
        self.history_phase1 = None
        self.history_phase2 = None
        
    def build_model(self, trainable_base=False):
        """
        Build ResNet101 model with custom head
        
        Args:
            trainable_base: Whether base model is trainable
        """
        # Load pre-trained ResNet101 without top
        base_model = ResNet101(
            include_top=False,
            weights='imagenet',
            input_shape=self.input_shape,
            pooling='avg'
        )
        
        base_model.trainable = trainable_base
        
        # Custom classification head
        inputs = layers.Input(shape=self.input_shape)
        x = base_model(inputs, training=False)
        x = layers.Dropout(0.5)(x)
        outputs = layers.Dense(self.num_classes, activation='softmax')(x)
        
        self.model = Model(inputs=inputs, outputs=outputs, name='resnet101')
        
        return self.model
    
    def train_model(self, train_ds, val_ds, epochs_phase1=8, epochs_phase2=5):
        """
        Two-phase training:
        Phase 1: Feature extraction (base frozen)
        Phase 2: Fine-tuning (last block unfrozen)
        
        Args:
            train_ds: Training dataset
            val_ds: Validation dataset
            epochs_phase1: Epochs for phase 1
            epochs_phase2: Epochs for phase 2
        
        Returns:
            Combined history from both phases
        """
        model_path = SAVED_MODELS_DIR / "resnet101_best.keras"
        
        # Phase 1: Feature extraction
        print("\n"+ "="*70)
        print("PHASE 1: Feature Extraction (base frozen)")
        print("="*70)
        
        if self.model is None:
            self.build_model(trainable_base=False)
        
        self.model.compile(
            optimizer=keras.optimizers.Adam(learning_rate=0.001),
            loss='sparse_categorical_crossentropy',
            metrics=['accuracy']
        )
        
        callbacks_phase1 = [
            ModelCheckpoint(
                str(model_path),
                monitor='val_loss',
                save_best_only=True,
                mode='min',
                verbose=1
            ),
            EarlyStopping(
                monitor='val_loss',
                patience=3,
                restore_best_weights=True,
                verbose=1
            )
        ]
        
        history1 = self.model.fit(
            train_ds,
            validation_data=val_ds,
            epochs=epochs_phase1,
            callbacks=callbacks_phase1,
            verbose=1
        )
        
        self.history_phase1 = history1.history
        
        # Phase 2: Fine-tuning
        print("\n"+ "="*70)
        print("PHASE 2: Fine-Tuning (last blocks unfrozen)")
        print("="*70)
        
        # Unfreeze the last convolutional block (conv5_block3)
        base_model = self.model.layers[1]
        base_model.trainable = True
        
        # Freeze all layers except the last block
        for layer in base_model.layers:
            if 'conv5_block3' in layer.name:
                layer.trainable = True
            elif isinstance(layer, layers.BatchNormalization):
                # Keep BatchNorm layers frozen
                layer.trainable = False
            else:
                layer.trainable = False
        
        # Recompile with lower learning rate
        self.model.compile(
            optimizer=keras.optimizers.Adam(learning_rate=1e-5),
            loss='sparse_categorical_crossentropy',
            metrics=['accuracy']
        )
        
        callbacks_phase2 = [
            ModelCheckpoint(
                str(model_path),
                monitor='val_loss',
                save_best_only=True,
                mode='min',
                verbose=1
            ),
            EarlyStopping(
                monitor='val_loss',
                patience=2,
                restore_best_weights=True,
                verbose=1
            )
        ]
        
        history2 = self.model.fit(
            train_ds,
            validation_data=val_ds,
            epochs=epochs_phase2,
            callbacks=callbacks_phase2,
            verbose=1
        )
        
        self.history_phase2 = history2.history
        
        # Save combined history
        history_path = EVAL_OUTPUT_DIR / "resnet101_history.json"
        with open(history_path, 'w') as f:
            json.dump({
                'phase1': self.history_phase1,
                'phase2': self.history_phase2
            }, f, indent=2)
        
        print(f"\n[+] Training complete!")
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
        
        print("\n[*] Evaluating ResNet101...")
        results = self.model.evaluate(test_ds, verbose=1)
        
        metrics = {
            'test_loss': float(results[0]),
            'test_accuracy': float(results[1])
        }
        
        print(f"[+] Evaluation complete!")
        print(f"    Test Loss: {metrics['test_loss']:.4f}")
        print(f"    Test Accuracy: {metrics['test_accuracy']:.4f}")
        
        return metrics
    
    def get_target_layer(self):
        """Get target layer for Grad-CAM"""
        return "conv5_block3_out"
    
    def load_model(self, model_path=None):
        """Load saved model"""
        if model_path is None:
            model_path = SAVED_MODELS_DIR / "resnet101_best.keras"
        
        self.model = keras.models.load_model(model_path)
        print(f"[+] Model loaded from {model_path}")
        
        return self.model
