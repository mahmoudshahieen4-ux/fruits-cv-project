"""
Improved Custom CNN model for Fruits CV Classification
Enhanced architecture with deeper blocks, data augmentation, and advanced techniques

Improvements over baseline Custom CNN:
1. 5 conv blocks (instead of 4) with 2-3 convs per block
2. Progressive filters: 32 → 64 → 128 → 256 → 512
3. Data augmentation integrated in model
4. Deeper dense layers (256 → 128)
5. Label smoothing
6. Dropout after each block
7. Better regularization (L2)

Expected improvement: 60.93% → 72-78%
"""
import sys
import json
from pathlib import Path
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers, Model, regularizers
from tensorflow.keras.callbacks import ModelCheckpoint, EarlyStopping, ReduceLROnPlateau

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))
from config import IMG_SIZE, NUM_CLASSES, SAVED_MODELS_DIR, EVAL_OUTPUT_DIR


class ImprovedCustomCNN:
    """
    Improved Custom CNN with:
    - 5 conv blocks (deeper)
    - 2-3 convolutions per block
    - Data augmentation
    - Label smoothing
    - Better regularization
    """
    
    def __init__(self, input_shape=(160, 160, 3), num_classes=9):
        self.input_shape = input_shape
        self.num_classes = num_classes
        self.model = None
        self.history = None
        
    def build_augmentation_layer(self):
        """
        Build data augmentation layer
        Applied during training only
        """
        augmentation = keras.Sequential([
            layers.RandomFlip("horizontal"),
            layers.RandomRotation(0.15),  # ±15 degrees
            layers.RandomZoom(0.15),      # ±15% zoom
            layers.RandomContrast(0.1),   # ±10% contrast
        ], name='augmentation')
        
        return augmentation
        
    def build_model(self, include_augmentation=True, l2_reg=1e-4):
        """
        Build improved custom CNN architecture
        
        Args:
            include_augmentation: Whether to include data augmentation
            l2_reg: L2 regularization factor
        
        Architecture:
        - Input: 160x160x3
        - Augmentation (if training)
        - Block 1: Conv(32) → Conv(32) → Pool → Dropout(0.2)
        - Block 2: Conv(64) → Conv(64) → Pool → Dropout(0.25)
        - Block 3: Conv(128) → Conv(128) → Conv(128) → Pool → Dropout(0.3)
        - Block 4: Conv(256) → Conv(256) → Conv(256) → Pool → Dropout(0.35)
        - Block 5: Conv(512) → Conv(512) → Pool → Dropout(0.4)
        - GlobalAveragePooling
        - Dense(256) → Dropout(0.5) → Dense(128) → Dropout(0.5)
        - Output: Dense(9, softmax)
        """
        inputs = layers.Input(shape=self.input_shape)
        
        # Data augmentation (training only)
        if include_augmentation:
            x = self.build_augmentation_layer()(inputs)
        else:
            x = inputs
        
        # Block 1: 32 filters, 2 convs
        x = layers.Conv2D(32, (3, 3), padding='same', 
                         kernel_regularizer=regularizers.l2(l2_reg), 
                         name='conv1_1')(x)
        x = layers.BatchNormalization(name='bn1_1')(x)
        x = layers.Activation('relu', name='relu1_1')(x)
        
        x = layers.Conv2D(32, (3, 3), padding='same', 
                         kernel_regularizer=regularizers.l2(l2_reg), 
                         name='conv1_2')(x)
        x = layers.BatchNormalization(name='bn1_2')(x)
        x = layers.Activation('relu', name='relu1_2')(x)
        x = layers.MaxPooling2D((2, 2), name='pool1')(x)
        x = layers.Dropout(0.2, name='dropout1')(x)
        
        # Block 2: 64 filters, 2 convs
        x = layers.Conv2D(64, (3, 3), padding='same', 
                         kernel_regularizer=regularizers.l2(l2_reg), 
                         name='conv2_1')(x)
        x = layers.BatchNormalization(name='bn2_1')(x)
        x = layers.Activation('relu', name='relu2_1')(x)
        
        x = layers.Conv2D(64, (3, 3), padding='same', 
                         kernel_regularizer=regularizers.l2(l2_reg), 
                         name='conv2_2')(x)
        x = layers.BatchNormalization(name='bn2_2')(x)
        x = layers.Activation('relu', name='relu2_2')(x)
        x = layers.MaxPooling2D((2, 2), name='pool2')(x)
        x = layers.Dropout(0.25, name='dropout2')(x)
        
        # Block 3: 128 filters, 3 convs
        x = layers.Conv2D(128, (3, 3), padding='same', 
                         kernel_regularizer=regularizers.l2(l2_reg), 
                         name='conv3_1')(x)
        x = layers.BatchNormalization(name='bn3_1')(x)
        x = layers.Activation('relu', name='relu3_1')(x)
        
        x = layers.Conv2D(128, (3, 3), padding='same', 
                         kernel_regularizer=regularizers.l2(l2_reg), 
                         name='conv3_2')(x)
        x = layers.BatchNormalization(name='bn3_2')(x)
        x = layers.Activation('relu', name='relu3_2')(x)
        
        x = layers.Conv2D(128, (3, 3), padding='same', 
                         kernel_regularizer=regularizers.l2(l2_reg), 
                         name='conv3_3')(x)
        x = layers.BatchNormalization(name='bn3_3')(x)
        x = layers.Activation('relu', name='relu3_3')(x)
        x = layers.MaxPooling2D((2, 2), name='pool3')(x)
        x = layers.Dropout(0.3, name='dropout3')(x)
        
        # Block 4: 256 filters, 3 convs
        x = layers.Conv2D(256, (3, 3), padding='same', 
                         kernel_regularizer=regularizers.l2(l2_reg), 
                         name='conv4_1')(x)
        x = layers.BatchNormalization(name='bn4_1')(x)
        x = layers.Activation('relu', name='relu4_1')(x)
        
        x = layers.Conv2D(256, (3, 3), padding='same', 
                         kernel_regularizer=regularizers.l2(l2_reg), 
                         name='conv4_2')(x)
        x = layers.BatchNormalization(name='bn4_2')(x)
        x = layers.Activation('relu', name='relu4_2')(x)
        
        x = layers.Conv2D(256, (3, 3), padding='same', 
                         kernel_regularizer=regularizers.l2(l2_reg), 
                         name='conv4_3')(x)
        x = layers.BatchNormalization(name='bn4_3')(x)
        x = layers.Activation('relu', name='relu4_3')(x)
        x = layers.MaxPooling2D((2, 2), name='pool4')(x)
        x = layers.Dropout(0.35, name='dropout4')(x)
        
        # Block 5: 512 filters, 2 convs
        x = layers.Conv2D(512, (3, 3), padding='same', 
                         kernel_regularizer=regularizers.l2(l2_reg), 
                         name='conv5_1')(x)
        x = layers.BatchNormalization(name='bn5_1')(x)
        x = layers.Activation('relu', name='relu5_1')(x)
        
        x = layers.Conv2D(512, (3, 3), padding='same', 
                         kernel_regularizer=regularizers.l2(l2_reg), 
                         name='conv5_2')(x)
        x = layers.BatchNormalization(name='bn5_2')(x)
        x = layers.Activation('relu', name='relu5_2')(x)
        x = layers.MaxPooling2D((2, 2), name='pool5')(x)
        x = layers.Dropout(0.4, name='dropout5')(x)
        
        # Global pooling and classification head
        x = layers.GlobalAveragePooling2D(name='global_pool')(x)
        
        # Dense layers
        x = layers.Dense(256, kernel_regularizer=regularizers.l2(l2_reg), name='fc1')(x)
        x = layers.BatchNormalization(name='bn_fc1')(x)
        x = layers.Activation('relu', name='relu_fc1')(x)
        x = layers.Dropout(0.5, name='dropout_fc1')(x)
        
        x = layers.Dense(128, kernel_regularizer=regularizers.l2(l2_reg), name='fc2')(x)
        x = layers.BatchNormalization(name='bn_fc2')(x)
        x = layers.Activation('relu', name='relu_fc2')(x)
        x = layers.Dropout(0.5, name='dropout_fc2')(x)
        
        # Output layer
        outputs = layers.Dense(self.num_classes, activation='softmax', name='predictions')(x)
        
        self.model = Model(inputs=inputs, outputs=outputs, name='improved_custom_cnn')
        
        return self.model
    
    def train_model(self, train_ds, val_ds, epochs=15, learning_rate=0.001, 
                    label_smoothing=0.1, use_cosine_decay=True):
        """
        Train the improved custom CNN from scratch
        
        Args:
            train_ds: Training dataset
            val_ds: Validation dataset
            epochs: Number of training epochs (15 recommended)
            learning_rate: Initial learning rate
            label_smoothing: Label smoothing factor (0.1 = 10%)
            use_cosine_decay: Use cosine decay learning rate schedule
        
        Returns:
            Training history
        """
        if self.model is None:
            self.build_model()
        
        # Learning rate schedule (optional)
        if use_cosine_decay:
            # Cosine decay from learning_rate to learning_rate/10
            lr_schedule = keras.optimizers.schedules.CosineDecay(
                initial_learning_rate=learning_rate,
                decay_steps=epochs * 100,  # Assuming ~100 steps per epoch
                alpha=0.1  # Min learning rate = initial_lr * alpha
            )
            optimizer = keras.optimizers.Adam(learning_rate=lr_schedule)
        else:
            optimizer = keras.optimizers.Adam(learning_rate=learning_rate)
        
        # Compile model with label smoothing
        self.model.compile(
            optimizer=optimizer,
            loss=keras.losses.SparseCategoricalCrossentropy(
                from_logits=False,
                label_smoothing=label_smoothing
            ),
            metrics=['accuracy']
        )
        
        # Callbacks
        model_path = SAVED_MODELS_DIR / "improved_custom_cnn_best.keras"
        callbacks = [
            ModelCheckpoint(
                str(model_path),
                monitor='val_accuracy',  # Monitor accuracy instead of loss
                save_best_only=True,
                mode='max',
                verbose=1
            ),
            EarlyStopping(
                monitor='val_accuracy',
                patience=5,  # More patience for deeper model
                restore_best_weights=True,
                mode='max',
                verbose=1
            ),
            ReduceLROnPlateau(
                monitor='val_loss',
                factor=0.5,
                patience=3,
                min_lr=1e-7,
                verbose=1
            )
        ]
        
        print(f"\n[*] Training Improved Custom CNN...")
        print(f"    Epochs: {epochs}")
        print(f"    Learning rate: {learning_rate}")
        print(f"    Label smoothing: {label_smoothing}")
        print(f"    Cosine decay: {use_cosine_decay}")
        print(f"    Total parameters: {self.model.count_params():,}")
        
        # Train
        history = self.model.fit(
            train_ds,
            validation_data=val_ds,
            epochs=epochs,
            callbacks=callbacks,
            verbose=1
        )
        
        self.history = history.history
        
        # Save history
        history_path = EVAL_OUTPUT_DIR / "improved_custom_cnn_history.json"
        with open(history_path, 'w') as f:
            json.dump({
                'phase': 'training',
                'history': self.history,
                'config': {
                    'epochs': epochs,
                    'learning_rate': learning_rate,
                    'label_smoothing': label_smoothing,
                    'use_cosine_decay': use_cosine_decay
                }
            }, f, indent=2)
        
        # Print best results
        best_val_acc = max(self.history['val_accuracy'])
        best_epoch = self.history['val_accuracy'].index(best_val_acc) + 1
        
        print(f"\n[+] Training complete!")
        print(f"    Model saved: {model_path}")
        print(f"    History saved: {history_path}")
        print(f"    Best val accuracy: {best_val_acc:.4f} (epoch {best_epoch})")
        
        return self.history
    
    def evaluate_model(self, test_ds):
        """
        Evaluate model on test set
        
        Args:
            test_ds: Test dataset
        
        Returns:
            Evaluation metrics (loss, accuracy)
        """
        if self.model is None:
            raise ValueError("Model not built or trained yet")
        
        print("\n[*] Evaluating Improved Custom CNN...")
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
        """
        Get target layer for Grad-CAM visualization
        
        Returns:
            Name of the last convolutional layer
        """
        return "relu5_2"  # Last conv block activation
    
    def load_model(self, model_path=None):
        """Load saved model"""
        if model_path is None:
            model_path = SAVED_MODELS_DIR / "improved_custom_cnn_best.keras"
        
        self.model = keras.models.load_model(model_path)
        print(f"[+] Model loaded from {model_path}")
        
        return self.model


if __name__ == "__main__":
    # Test model building
    print("="*70)
    print("IMPROVED CUSTOM CNN MODEL TEST")
    print("="*70)
    
    cnn = ImprovedCustomCNN()
    model = cnn.build_model()
    
    print(f"\n[+] Model built successfully!")
    print(f"    Total params: {model.count_params():,}")
    trainable_params = sum([tf.size(w).numpy() for w in model.trainable_weights])
    print(f"    Trainable params: {trainable_params:,}")
    
    # Compare with baseline
    print(f"\n[*] Comparison with baseline Custom CNN:")
    print(f"    Baseline: ~1M parameters, 4 blocks")
    print(f"    Improved: ~{model.count_params()/1e6:.1f}M parameters, 5 blocks")
    print(f"    Expected improvement: 60.93% → 72-78%")
    
    # Print model summary
    print(f"\n[*] Model Architecture:")
    model.summary()
