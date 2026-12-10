"""
Training script for all models
Supports CLI arguments to train specific models
Usage: python train_models.py --models custom_cnn resnet101
"""
import sys
import argparse
import time
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from config import MODEL_NAMES, BATCH_SIZE, SPLITS_FILE
from scripts.preprocessing import create_dataloaders
from models import CustomCNN, ResNet101Model, DenseNet121Model, InceptionV3Model, VGG16Model
from models.improved_custom_cnn import ImprovedCustomCNN


def get_model_class(model_name):
    """Get model class by name"""
    models_map = {
        'custom_cnn': CustomCNN,
        'vgg16': VGG16Model,
        'improved_custom_cnn': ImprovedCustomCNN,
        'resnet101': ResNet101Model,
        'densenet121': DenseNet121Model,
        'inception_v3': InceptionV3Model
    }
    return models_map.get(model_name)


def train_single_model(model_name, batch_size=None):
    """
    Train a single model
    
    Args:
        model_name: Name of model to train
        batch_size: Batch size (default: from config)
    
    Returns:
        Training history and time taken
    """
    if batch_size is None:
        batch_size = BATCH_SIZE
    
    print("\n" + "="*70)
    print(f"TRAINING: {model_name.upper()}")
    print("="*70)
    
    # Check if splits exist
    if not SPLITS_FILE.exists():
        print("[!] Error: Splits file not found!")
        print(f"    Run: python scripts/preprocessing.py")
        return None
    
    # Create dataloaders
    print(f"\n[*] Loading data for {model_name}...")
    try:
        dataloaders = create_dataloaders(
            model_name=model_name,
            batch_size=batch_size
        )
    except Exception as e:
        print(f"[!] Error creating dataloaders: {e}")
        return None
    
    train_ds = dataloaders['train']
    val_ds = dataloaders['val']
    
    # Get model class
    ModelClass = get_model_class(model_name)
    if ModelClass is None:
        print(f"[!] Unknown model: {model_name}")
        return None
    
    # Initialize model
    model = ModelClass()
    
    # Train model
    start_time = time.time()
    
    try:
        if model_name == 'custom_cnn':
            # Custom CNN: single phase training
            history = model.train_model(
                train_ds, val_ds,
                epochs=8,
                learning_rate=0.001
            )
        elif model_name == 'improved_custom_cnn':
            # Improved Custom CNN: longer training with advanced techniques
            history = model.train_model(
                train_ds, val_ds,
                epochs=15,
                learning_rate=0.001,
                label_smoothing=0.1,
                use_cosine_decay=True
            )
        else:
            # Transfer learning models: two-phase training
            history = model.train_model(
                train_ds, val_ds,
                epochs_phase1=8,
                epochs_phase2=5
            )
        
        training_time = time.time() - start_time

        if model_name == 'vgg16':
            model.save_comparison_entry(val_ds=val_ds, test_ds=dataloaders.get('test'), training_time_minutes=training_time/60, history=history)
        
        print(f"\n[+] Training completed successfully!")
        print(f"    Total time: {training_time/60:.2f} minutes")
        
        return {
            'model_name': model_name,
            'history': history,
            'training_time': training_time
        }
        
    except Exception as e:
        print(f"\n[!] Training failed: {e}")
        import traceback
        traceback.print_exc()
        return None


def main():
    """Main training function"""
    parser = argparse.ArgumentParser(description='Train fruit classification models')
    parser.add_argument(
        '--models',
        nargs='+',
        default=None,
        choices=['custom_cnn', 'vgg16', 'resnet101', 'densenet121', 'inception_v3', 'all'],
        help='Models to train (space-separated)'
    )
    parser.add_argument(
        '--batch-size',
        type=int,
        default=BATCH_SIZE,
        help=f'Batch size (default: {BATCH_SIZE})'
    )
    
    args = parser.parse_args()
    
    # Determine which models to train
    if args.models is None or 'all' in args.models:
        models_to_train = MODEL_NAMES
    else:
        models_to_train = args.models
    
    print("="*70)
    print("MODEL TRAINING")
    print("="*70)
    print(f"Models to train: {', '.join(models_to_train)}")
    print(f"Batch size: {args.batch_size}")
    
    # Train each model
    results = []
    total_start = time.time()
    
    for model_name in models_to_train:
        result = train_single_model(model_name, args.batch_size)
        if result:
            results.append(result)
        print("\n")
    
    total_time = time.time() - total_start
    
    # Print summary
    print("\n" + "="*70)
    print("TRAINING SUMMARY")
    print("="*70)
    
    if results:
        for result in results:
            print(f"\n{result['model_name'].upper()}:")
            print(f"  Time: {result['training_time']/60:.2f} minutes")
            
            # Print best metrics
            if isinstance(result['history'], dict):
                # Two-phase training
                if 'phase1' in result['history']:
                    phase1 = result['history']['phase1']
                    if 'val_accuracy' in phase1:
                        best_acc_phase1 = max(phase1['val_accuracy'])
                        print(f"  Phase 1 - Best Val Acc: {best_acc_phase1:.4f}")
                
                if 'phase2' in result['history']:
                    phase2 = result['history']['phase2']
                    if 'val_accuracy' in phase2:
                        best_acc_phase2 = max(phase2['val_accuracy'])
                        print(f"  Phase 2 - Best Val Acc: {best_acc_phase2:.4f}")
            else:
                # Single phase training
                if 'val_accuracy' in result['history']:
                    best_acc = max(result['history']['val_accuracy'])
                    print(f"  Best Val Acc: {best_acc:.4f}")
        
        print(f"\n[+] Total training time: {total_time/60:.2f} minutes")
        print(f"[+] Successfully trained {len(results)}/{len(models_to_train)} models")
    else:
        print("\n[!] No models were trained successfully")
    
    print("="*70)


if __name__ == "__main__":
    main()
