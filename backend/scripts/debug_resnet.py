#!/usr/bin/env python3
"""Debug ResNet101 model to find the issue"""

import sys
from pathlib import Path
import numpy as np
import tensorflow as tf

sys.path.insert(0, str(Path(__file__).parent.parent))

from config import SAVED_MODELS_DIR
from scripts.preprocessing import create_dataloaders

print("="*70)
print("DEBUGGING RESNET101")
print("="*70)

# Load model
model_path = SAVED_MODELS_DIR / "resnet101_best.keras"
print(f"\n1. Loading model from: {model_path}")
model = tf.keras.models.load_model(model_path)

print(f"   Input shape: {model.input_shape}")
print(f"   Output shape: {model.output_shape}")
print(f"   Total layers: {len(model.layers)}")
print(f"   Final layer: {model.layers[-1].name} (units: {model.layers[-1].units})")

# Load test data
print(f"\n2. Loading test data...")
dataloaders = create_dataloaders('resnet101', batch_size=32)
test_ds = dataloaders['test']
class_names = dataloaders['class_names']

print(f"   Classes: {class_names}")
print(f"   Num samples: {dataloaders['num_samples']['test']}")

# Get predictions on first batch
print(f"\n3. Testing predictions on first batch...")
for images, labels in test_ds.take(1):
    print(f"   Batch shape: {images.shape}")
    print(f"   Labels shape: {labels.shape}")
    print(f"   Labels (first 10): {labels[:10].numpy()}")
    
    # Get predictions
    predictions = model.predict(images, verbose=0)
    print(f"   Predictions shape: {predictions.shape}")
    print(f"   Predictions sum (should be ~1): {predictions[0].sum():.6f}")
    
    # Get predicted classes
    pred_classes = np.argmax(predictions, axis=1)
    print(f"   Predicted classes (first 10): {pred_classes[:10]}")
    
    # Count unique predictions
    unique, counts = np.unique(pred_classes, return_counts=True)
    print(f"\n4. Prediction distribution in this batch:")
    for cls, count in zip(unique, counts):
        print(f"   Class {cls} ({class_names[cls]}): {count} predictions")

# Full test set evaluation
print(f"\n5. Evaluating on full test set...")
y_true = []
y_pred = []

for images, labels in test_ds:
    predictions = model.predict(images, verbose=0)
    y_pred.extend(np.argmax(predictions, axis=1))
    y_true.extend(labels.numpy())

y_true = np.array(y_true)
y_pred = np.array(y_pred)

print(f"   Total samples: {len(y_true)}")
print(f"   Accuracy: {np.mean(y_true == y_pred)*100:.2f}%")

# Check prediction distribution
unique_pred, counts_pred = np.unique(y_pred, return_counts=True)
print(f"\n6. Full test set prediction distribution:")
for cls, count in zip(unique_pred, counts_pred):
    print(f"   Class {cls} ({class_names[cls]}): {count}/{len(y_pred)} ({count/len(y_pred)*100:.1f}%)")

# Check true label distribution
unique_true, counts_true = np.unique(y_true, return_counts=True)
print(f"\n7. True label distribution:")
for cls, count in zip(unique_true, counts_true):
    print(f"   Class {cls} ({class_names[cls]}): {count}/{len(y_true)} ({count/len(y_true)*100:.1f}%)")

# Check confusion - what is model predicting?
print(f"\n8. Confusion analysis:")
print(f"   Model mostly predicts: Class {np.argmax(counts_pred)} ({class_names[np.argmax(counts_pred)]})")
print(f"   This happens {counts_pred[np.argmax(counts_pred)]}/{len(y_pred)} times ({counts_pred[np.argmax(counts_pred)]/len(y_pred)*100:.1f}%)")

# Check logits before softmax
print(f"\n9. Checking raw logits (before softmax)...")
for images, labels in test_ds.take(1):
    # Create a model that outputs pre-softmax logits
    logits_model = tf.keras.Model(inputs=model.input, outputs=model.layers[-1].output)
    # Need to check if final layer is softmax or not
    # Actually the final layer already has softmax, so we need to go one layer back
    
    # Let's check the layer before final
    print(f"   Layers around output:")
    for i, layer in enumerate(model.layers[-3:]):
        print(f"   [{i-3}] {layer.name}: {layer.__class__.__name__}")
    
    predictions = model.predict(images[:5], verbose=0)
    print(f"\n   First 5 predictions:")
    for i, pred in enumerate(predictions[:5]):
        pred_class = np.argmax(pred)
        print(f"   Sample {i}: Predicted {pred_class} ({class_names[pred_class]}), True: {labels[i].numpy()} ({class_names[labels[i].numpy()]})")
        print(f"             Confidence: {pred[pred_class]:.4f}, All probs: {pred}")
    break

print("\n" + "="*70)
print("DEBUG COMPLETE")
print("="*70)
