#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Simple evaluation script to generate unified comparison.json"""

import sys
import json
import time
from pathlib import Path
import numpy as np

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from config import SAVED_MODELS_DIR, EVAL_OUTPUT_DIR
from scripts.preprocessing import create_dataloaders

def evaluate_model(model_name, model_path):
    """Evaluate a single model and return metrics"""
    print(f"\n{'='*60}")
    print(f"Evaluating {model_name}...")
    print(f"{'='*60}")
    
    try:
        # Import tensorflow here to avoid loading it if not needed
        import tensorflow as tf
        
        # Load model
        print(f"Loading model from {model_path}...")
        model = tf.keras.models.load_model(model_path)
        
        # Get test data
        print("Loading test data...")
        dataloaders = create_dataloaders(model_name, batch_size=32)
        test_ds = dataloaders['test']
        num_samples = dataloaders['num_samples']['test']
        
        # Run predictions
        print(f"Running predictions on {num_samples} test samples...")
        start_time = time.time()
        
        y_true = []
        y_pred = []
        
        for images, labels in test_ds:
            predictions = model.predict(images, verbose=0)
            y_pred.extend(np.argmax(predictions, axis=1))
            y_true.extend(labels.numpy())
        
        inference_time = time.time() - start_time
        
        # Calculate metrics
        y_true = np.array(y_true)
        y_pred = np.array(y_pred)
        
        accuracy = np.mean(y_true == y_pred)
        
        # Per-class metrics for macro F1
        from sklearn.metrics import precision_recall_fscore_support
        precision, recall, f1, _ = precision_recall_fscore_support(
            y_true, y_pred, average='macro', zero_division=0
        )
        
        metrics = {
            'model_name': model_name,
            'accuracy': float(accuracy),
            'macro_f1': float(f1),
            'macro_precision': float(precision),
            'macro_recall': float(recall),
            'inference_time_ms': float(inference_time * 1000 / len(y_true))
        }
        
        print(f"[OK] {model_name}:")
        print(f"  Accuracy: {accuracy*100:.2f}%")
        print(f"  Macro F1: {f1:.4f}")
        print(f"  Inference: {metrics['inference_time_ms']:.2f} ms/image")
        
        return metrics
        
    except Exception as e:
        print(f"[ERROR] Failed to evaluate {model_name}: {e}")
        import traceback
        traceback.print_exc()
        return None


def main():
    """Main function"""
    print("\n" + "="*60)
    print("SIMPLE MODEL EVALUATION")
    print("="*60)
    
    # Find all trained models
    models = []
    for model_file in SAVED_MODELS_DIR.glob("*_best.keras"):
        model_name = model_file.stem.replace('_best', '')
        models.append((model_name, model_file))
    
    print(f"\nFound {len(models)} trained models:")
    for name, path in models:
        print(f"  - {name}")
    
    # Evaluate each model
    results = []
    for model_name, model_path in models:
        metrics = evaluate_model(model_name, model_path)
        if metrics:
            results.append(metrics)
    
    # Sort by accuracy
    results.sort(key=lambda x: x['accuracy'], reverse=True)
    
    # Create comparison data
    comparison = {
        'models': results,
        'best_model': results[0]['model_name'] if results else None,
        'best_accuracy': results[0]['accuracy'] if results else None
    }
    
    # Save to eval_output/comparison.json
    output_path = EVAL_OUTPUT_DIR / 'comparison.json'
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(comparison, f, indent=2)
    
    print(f"\n{'='*60}")
    print("[SUCCESS] Evaluation Complete!")
    print(f"{'='*60}")
    print(f"Results saved to: {output_path}")
    print(f"\nBest model: {comparison['best_model']} ({comparison['best_accuracy']*100:.2f}%)")
    print(f"\nAll models:")
    for m in results:
        print(f"  {m['model_name']:20s}: {m['accuracy']*100:.2f}% (F1: {m['macro_f1']:.4f})")


if __name__ == '__main__':
    main()
