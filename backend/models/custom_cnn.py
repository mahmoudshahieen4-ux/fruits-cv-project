"""
Custom CNN model for Fruits CV Classification
Baseline model with 4 conv blocks
"""
import sys
import json
from pathlib import Path
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers, Model
from tensorflow.keras.callbacks import ModelCheckpoint, EarlyStopping, ReduceLROnPlateau

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))
from config import IMG_SIZE, NUM_CLASSES, SAVED_MODELS_DIR, EVAL_OUTPUT_DIR


class CustomCNN:
    """Custom CNN with 4 convolutional blocks"""
    
    def __init__(self, input_shape=(160, 160, 3), num_classes=9):
        self.input_shape = input_shape
        self.num_classes = num_classes
        self.model = None
        self.history = None
        
    def build_model(self):
        """
        Build custom CNN architecture:
        4 conv blocks (Conv-BN-ReLU-MaxPool) + GlobalAveragePooling + Dropout + Dense
        """
        inputs = layers.Input(shape=self.input_shape)
        
        # Block 1
        x = layers.Conv2D(32, (3, 3), padding='same', name='conv1_1')(inputs)
        x = layers.BatchNormalization(name='bn1')(x)
        x = layers.Activation('relu', name='relu1')(x)
        x = layers.MaxPooling2D((2, 2), name='pool1')(x)
        
        # Block 2
        x = layers.Conv2D(64, (3, 3), padding='same', name='conv2_1')(x)
        x = layers.BatchNormalization(name='bn2')(x)
        x = layers.Activation('relu', name='relu2')(x)
        x = layers.MaxPooling2D((2, 2), name='pool2')(x)
        
        # Block 3
        x = layers.Conv2D(128, (3, 3), padding='same', name='conv3_1')(x)
        x = layers.BatchNormalization(name='bn3')(x)
        x = layers.Activation('relu', name='relu3')(x)
        x = layers.MaxPooling2D((2, 2), name='pool3')(x)
        
        # Block 4
        x = layers.Conv2D(256, (3, 3), padding='same', name='conv4_1')(x)
        x = layers.BatchNormalization(name='bn4')(x)
        x = layers.Activation('relu', name='relu4')(x)
        x = layers.MaxPooling2D((2, 2), name='pool4')(x)
        
        # Global pooling and classification head
        x = layers.GlobalAveragePooling2D(name='global_pool')(x)
        x = layers.Dropout(0.5, name='dropout')(x)
        outputs = layers.Dense(self.num_classes, activation='softmax', name='predictions')(x)
        
        self.model = Model(inputs=inputs, outputs=outputs, name='custom_cnn')
        
        return self.model
    
    def train_model(self, train_ds, val_ds, epochs=8, learning_rate=0.001):
        """
        Train the custom CNN from scratch
        
        Args:
            train_ds: Training dataset
            val_ds: Validation dataset
            epochs: Number of training epochs
            learning_rate: Initial learning rate
        
        Returns:
            Training history
        """
        if self.model is None:
            self.build_model()
        
        # Compile model
        self.model.compile(
            optimizer=keras.optimizers.Adam(learning_rate=learning_rate),
            loss='sparse_categorical_crossentropy',
            metrics=['accuracy']
        )
        
        # Callbacks
        model_path = SAVED_MODELS_DIR / "custom_cnn_best.keras"
        callbacks = [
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
            ),
            ReduceLROnPlateau(
                monitor='val_loss',
                factor=0.5,
                patience=2,
                min_lr=1e-7,
                verbose=1
            )
        ]
        
        print(f"\n[*] Training Custom CNN...")
        print(f"    Epochs: {epochs}")
        print(f"    Learning rate: {learning_rate}")
        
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
        history_path = EVAL_OUTPUT_DIR / "custom_cnn_history.json"
        with open(history_path, 'w') as f:
            json.dump({
                'phase': 'training',
                'history': self.history
            }, f, indent=2)
        
        print(f"[+] Training complete!")
        print(f"    Model saved: {model_path}")
        print(f"    History saved: {history_path}")
        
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
        
        print("\n[*] Evaluating Custom CNN...")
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
        return "relu4"  # Last conv block activation
    
    def load_model(self, model_path=None):
        """Load saved model"""
        if model_path is None:
            model_path = SAVED_MODELS_DIR / "custom_cnn_best.keras"
        
        self.model = keras.models.load_model(model_path)
        print(f"[+] Model loaded from {model_path}")
        
        return self.model


if __name__ == "__main__":
    # Test model building
    print("="*70)
    print("CUSTOM CNN MODEL TEST")
    print("="*70)
    
    cnn = CustomCNN()
    model = cnn.build_model()
    
    print(f"\n[+] Model built successfully!")
    print(f"    Total params: {model.count_params():,}")
    print(f"    Trainable params: {sum([tf.size(w).numpy() for w in model.trainable_weights]):,}")
    
    # Print model summary
    model.summary()
