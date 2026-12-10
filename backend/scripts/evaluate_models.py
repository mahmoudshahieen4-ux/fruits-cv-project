"""
Evaluation script for all trained models
Computes metrics on test set and generates visualizations
"""
import sys
import json
import time
import argparse
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics import (
    accuracy_score, precision_recall_fscore_support,
    confusion_matrix, classification_report
)

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from config import (
    MODEL_NAMES, SAVED_MODELS_DIR, EVAL_OUTPUT_DIR,
    NUM_CLASSES, SPLITS_FILE
)
from scripts.preprocessing import create_dataloaders, get_class_names
from config import COMPARISON_FILE
from json_utils import read_json_any_encoding, write_json_utf8
from models import CustomCNN, VGG16Model, ResNet101Model, DenseNet121Model, InceptionV3Model


def get_model_class(model_name):
    """Get model class by name"""
    models_map = {
        'custom_cnn': CustomCNN,
        'vgg16': VGG16Model,
        'resnet101': ResNet101Model,
        'densenet121': DenseNet121Model,
        'inception_v3': InceptionV3Model
    }
    return models_map.get(model_name)


def evaluate_single_model(model_name):
    """
    Evaluate a single model on test set
    
    Args:
        model_name: Name of model to evaluate
    
    Returns:
        dict with metrics and predictions
    """
    print("\n" + "="*70)
    print(f"EVALUATING: {model_name.upper()}")
    print("="*70)
    
    # Check if model exists
    model_path = SAVED_MODELS_DIR / f"{model_name}_best.keras"
    if not model_path.exists():
        print(f"[!] Model not found: {model_path}")
        return None
    
    # Load data
    print(f"\n[*] Loading test data for {model_name}...")
    try:
        dataloaders = create_dataloaders(model_name=model_name, batch_size=32)
    except Exception as e:
        print(f"[!] Error loading data: {e}")
        return None
    
    test_ds = dataloaders['test']
    class_names = dataloaders['class_names']
    num_test_samples = dataloaders['num_samples']['test']
    
    # Load model
    print(f"[*] Loading model from {model_path}...")
    ModelClass = get_model_class(model_name)
    model_instance = ModelClass()
    model = model_instance.load_model(model_path)
    
    # Get predictions
    print(f"[*] Running predictions on {num_test_samples} test images...")
    start_time = time.time()
    
    y_true = []
    y_pred = []
    
    for images, labels in test_ds:
        predictions = model.predict(images, verbose=0)
        y_pred.extend(np.argmax(predictions, axis=1))
        y_true.extend(labels.numpy())
    
    inference_time = time.time() - start_time
    time_per_image = inference_time / len(y_true)
    
    # Convert to numpy arrays
    y_true = np.array(y_true)
    y_pred = np.array(y_pred)
    
    # Compute metrics
    print(f"[*] Computing metrics...")
    
    accuracy = accuracy_score(y_true, y_pred)
    
    # Per-class and macro metrics
    precision, recall, f1, support = precision_recall_fscore_support(
        y_true, y_pred, average=None, labels=range(NUM_CLASSES), zero_division=0
    )
    
    precision_macro, recall_macro, f1_macro, _ = precision_recall_fscore_support(
        y_true, y_pred, average='macro', zero_division=0
    )
    
    # Confusion matrix
    cm = confusion_matrix(y_true, y_pred, labels=range(NUM_CLASSES))
    
    # Create metrics dict
    metrics = {
        'model_name': model_name,
        'test_accuracy': float(accuracy),
        'macro_precision': float(precision_macro),
        'macro_recall': float(recall_macro),
        'macro_f1': float(f1_macro),
        'inference_time_total': float(inference_time),
        'inference_time_per_image': float(time_per_image),
        'num_test_samples': int(num_test_samples),
        'per_class_metrics': {}
    }
    
    # Per-class metrics
    for idx, class_name in enumerate(class_names):
        metrics['per_class_metrics'][class_name] = {
            'precision': float(precision[idx]),
            'recall': float(recall[idx]),
            'f1': float(f1[idx]),
            'support': int(support[idx])
        }
    
    # Save metrics
    metrics_path = EVAL_OUTPUT_DIR / f"{model_name}_metrics.json"
    with open(metrics_path, 'w') as f:
        json.dump(metrics, f, indent=2)
    
    print(f"[+] Metrics saved to {metrics_path}")
    
    # Plot confusion matrix
    plot_confusion_matrix(
        cm, class_names, model_name,
        save_path=EVAL_OUTPUT_DIR / f"{model_name}_confusion_matrix.png"
    )
    
    # Plot training curves if history exists
    history_path = EVAL_OUTPUT_DIR / f"{model_name}_history.json"
    if history_path.exists():
        plot_training_curves(
            model_name,
            history_path,
            save_path=EVAL_OUTPUT_DIR / f"{model_name}_curves.png"
        )
    
    # Print summary
    print(f"\n[+] Evaluation complete!")
    print(f"    Accuracy: {accuracy:.4f}")
    print(f"    Macro F1: {f1_macro:.4f}")
    print(f"    Inference time: {time_per_image*1000:.2f} ms/image")
    
    return metrics


def plot_confusion_matrix(cm, class_names, model_name, save_path):
    """Plot and save confusion matrix"""
    plt.figure(figsize=(10, 8))
    sns.heatmap(
        cm, annot=True, fmt='d', cmap='Blues',
        xticklabels=class_names,
        yticklabels=class_names
    )
    plt.title(f'Confusion Matrix - {model_name.upper()}')
    plt.ylabel('True Label')
    plt.xlabel('Predicted Label')
    plt.tight_layout()
    plt.savefig(save_path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"[+] Confusion matrix saved to {save_path}")


def plot_training_curves(model_name, history_path, save_path):
    """Plot training/validation curves"""
    with open(history_path, 'r') as f:
        history_data = json.load(f)
    
    # Handle both single-phase and two-phase training
    if 'phase1' in history_data:
        # Two-phase training
        phase1 = history_data['phase1']
        phase2 = history_data.get('phase2', {})
        
        fig, axes = plt.subplots(2, 2, figsize=(14, 10))
        
        # Phase 1 - Accuracy
        if 'accuracy' in phase1:
            axes[0, 0].plot(phase1['accuracy'], label='Train')
            axes[0, 0].plot(phase1['val_accuracy'], label='Val')
            axes[0, 0].set_title('Phase 1: Accuracy')
            axes[0, 0].set_xlabel('Epoch')
            axes[0, 0].set_ylabel('Accuracy')
            axes[0, 0].legend()
            axes[0, 0].grid(True)
        
        # Phase 1 - Loss
        if 'loss' in phase1:
            axes[0, 1].plot(phase1['loss'], label='Train')
            axes[0, 1].plot(phase1['val_loss'], label='Val')
            axes[0, 1].set_title('Phase 1: Loss')
            axes[0, 1].set_xlabel('Epoch')
            axes[0, 1].set_ylabel('Loss')
            axes[0, 1].legend()
            axes[0, 1].grid(True)
        
        # Phase 2 - Accuracy
        if phase2 and 'accuracy' in phase2:
            axes[1, 0].plot(phase2['accuracy'], label='Train')
            axes[1, 0].plot(phase2['val_accuracy'], label='Val')
            axes[1, 0].set_title('Phase 2: Accuracy (Fine-tuning)')
            axes[1, 0].set_xlabel('Epoch')
            axes[1, 0].set_ylabel('Accuracy')
            axes[1, 0].legend()
            axes[1, 0].grid(True)
        
        # Phase 2 - Loss
        if phase2 and 'loss' in phase2:
            axes[1, 1].plot(phase2['loss'], label='Train')
            axes[1, 1].plot(phase2['val_loss'], label='Val')
            axes[1, 1].set_title('Phase 2: Loss (Fine-tuning)')
            axes[1, 1].set_xlabel('Epoch')
            axes[1, 1].set_ylabel('Loss')
            axes[1, 1].legend()
            axes[1, 1].grid(True)
    else:
        # Single-phase training
        history = history_data.get('history', history_data)
        
        fig, axes = plt.subplots(1, 2, figsize=(14, 5))
        
        # Accuracy
        if 'accuracy' in history:
            axes[0].plot(history['accuracy'], label='Train')
            axes[0].plot(history['val_accuracy'], label='Val')
            axes[0].set_title('Training & Validation Accuracy')
            axes[0].set_xlabel('Epoch')
            axes[0].set_ylabel('Accuracy')
            axes[0].legend()
            axes[0].grid(True)
        
        # Loss
        if 'loss' in history:
            axes[1].plot(history['loss'], label='Train')
            axes[1].plot(history['val_loss'], label='Val')
            axes[1].set_title('Training & Validation Loss')
            axes[1].set_xlabel('Epoch')
            axes[1].set_ylabel('Loss')
            axes[1].legend()
            axes[1].grid(True)
    
    plt.suptitle(f'{model_name.upper()} - Training Curves')
    plt.tight_layout()
    plt.savefig(save_path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"[+] Training curves saved to {save_path}")


def create_comparison(all_metrics):
    """Create comparison.json with all models side by side"""
    comparison = {
        'models': [],
        'best_model': None,
        'best_accuracy': 0.0
    }
    
    for metrics in all_metrics:
        model_summary = {
            'name': metrics['model_name'],
            'accuracy': metrics['test_accuracy'],
            'macro_f1': metrics['macro_f1'],
            'macro_precision': metrics['macro_precision'],
            'macro_recall': metrics['macro_recall'],
            'inference_time_ms': metrics['inference_time_per_image'] * 1000
        }
        comparison['models'].append(model_summary)
        
        # Track best model
        if metrics['test_accuracy'] > comparison['best_accuracy']:
            comparison['best_accuracy'] = metrics['test_accuracy']
            comparison['best_model'] = metrics['model_name']
    
    # Sort by accuracy
    comparison['models'].sort(key=lambda x: x['accuracy'], reverse=True)
    
    # Save comparison
    comparison_path = EVAL_OUTPUT_DIR / "comparison.json"
    with open(comparison_path, 'w') as f:
        json.dump(comparison, f, indent=2)
    
    print(f"\n[+] Comparison saved to {comparison_path}")
    return comparison

def update_frontend_metrics(all_metrics):
    """Add test accuracy to models_comparison.json (served by /models)."""
    entries = []
    if COMPARISON_FILE.exists():
        entries = read_json_any_encoding(COMPARISON_FILE)
    by_name = {e['model_name']: e for e in entries}
    for m in all_metrics:
        entry = by_name.setdefault(m['model_name'], {'model_name': m['model_name']})
        entry['test_accuracy'] = m['test_accuracy']
    write_json_utf8(COMPARISON_FILE, list(by_name.values()))
    print(f"[+] Test accuracy written to {COMPARISON_FILE}")
    

def main():
    """Main evaluation function"""
    parser = argparse.ArgumentParser(description='Evaluate trained models')
    parser.add_argument(
        '--models',
        nargs='+',
        default=None,
        choices=['custom_cnn', 'vgg16', 'resnet101', 'densenet121', 'inception_v3', 'all'],
        help='Models to evaluate (space-separated)'
    )

    comparison = create_comparison(all_metrics)
    update_frontend_metrics(all_metrics)

    args = parser.parse_args()
    
    # Determine which models to evaluate
    if args.models is None or 'all' in args.models:
        # Evaluate all models that have been trained
        models_to_eval = [
            m for m in MODEL_NAMES
            if (SAVED_MODELS_DIR / f"{m}_best.keras").exists()
        ]
    else:
        models_to_eval = args.models
    
    if not models_to_eval:
        print("[!] No trained models found!")
        return
    
    print("="*70)
    print("MODEL EVALUATION")
    print("="*70)
    print(f"Models to evaluate: {', '.join(models_to_eval)}")
    
    # Evaluate each model
    all_metrics = []
    
    for model_name in models_to_eval:
        metrics = evaluate_single_model(model_name)
        if metrics:
            all_metrics.append(metrics)
    
    # Create comparison
    if all_metrics:
        comparison = create_comparison(all_metrics)
        
        # Print comparison
        print("\n" + "="*70)
        print("EVALUATION SUMMARY")
        print("="*70)
        
        print(f"\n{'Model':<20} {'Accuracy':<12} {'Macro F1':<12} {'Time (ms)':<12}")
        print("-"*70)
        for model in comparison['models']:
            print(f"{model['name']:<20} {model['accuracy']:<12.4f} "
                  f"{model['macro_f1']:<12.4f} {model['inference_time_ms']:<12.2f}")
        
        print(f"\n[+] Best model: {comparison['best_model']} "
              f"(Accuracy: {comparison['best_accuracy']:.4f})")
    
    print("="*70)


if __name__ == "__main__":
    main()
