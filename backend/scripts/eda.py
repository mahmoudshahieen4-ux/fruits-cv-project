"""
Exploratory Data Analysis (EDA) Script
Analyzes the fruit dataset and generates visualizations
"""
import sys
import json
from pathlib import Path
from collections import Counter, defaultdict
import numpy as np
import matplotlib.pyplot as plt
from PIL import Image

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from config import (
    TRAIN_DIR, VAL_DIR, TEST_DIR, TARGET_CLASSES,
    EDA_SUMMARY_FILE, CLASS_DISTRIBUTION_PLOT, SAMPLE_GRID_PLOT,
    SEED
)

np.random.seed(SEED)


def check_image_integrity(image_path):
    """Check if image is valid and return its properties"""
    try:
        img = Image.open(image_path)
        img.verify()  # Verify it's actually an image
        
        # Reopen to get properties (verify closes the file)
        img = Image.open(image_path)
        width, height = img.size
        mode = img.mode
        
        return {
            'valid': True,
            'width': width,
            'height': height,
            'mode': mode,
            'path': str(image_path)
        }
    except Exception as e:
        return {
            'valid': False,
            'error': str(e),
            'path': str(image_path)
        }


def analyze_dataset_split(split_dir, split_name, target_classes):
    """Analyze images in a dataset split"""
    print(f"\n{'='*60}")
    print(f"Analyzing {split_name} set...")
    print(f"{'='*60}")
    
    class_counts = Counter()
    dimensions = Counter()
    modes = Counter()
    corrupted_images = []
    sample_images = defaultdict(list)
    
    if not split_dir.exists():
        print(f"  Directory not found: {split_dir}")
        return None
    
    # Get class directories
    class_dirs = [d for d in split_dir.iterdir() if d.is_dir()]
    
    # Filter to target classes if specified
    if target_classes:
        class_dirs = [d for d in class_dirs if d.name in target_classes]
    
    class_dirs = sorted(class_dirs)
    
    total_images = 0
    total_valid = 0
    
    for class_dir in class_dirs:
        class_name = class_dir.name
        image_files = list(class_dir.glob("*.jpg")) + list(class_dir.glob("*.png"))
        
        class_valid = 0
        for img_path in image_files:
            result = check_image_integrity(img_path)
            
            if result['valid']:
                class_valid += 1
                total_valid += 1
                dimensions[(result['width'], result['height'])] += 1
                modes[result['mode']] += 1
                
                # Collect sample images (up to 3 per class)
                if len(sample_images[class_name]) < 3:
                    sample_images[class_name].append(str(img_path))
            else:
                corrupted_images.append(result)
        
        class_counts[class_name] = class_valid
        total_images += len(image_files)
        
        print(f"  {class_name:25s}: {class_valid:4d} valid images")
    
    print(f"\n  {'Total':25s}: {total_valid:4d} / {total_images} images")
    
    if corrupted_images:
        print(f"\n    Found {len(corrupted_images)} corrupted images")
    
    return {
        'split_name': split_name,
        'class_counts': dict(class_counts),
        'total_images': total_valid,
        'corrupted_images': corrupted_images,
        'dimensions': dict(dimensions),
        'modes': dict(modes),
        'sample_images': dict(sample_images)
    }


def plot_class_distribution(train_data, val_data, test_data):
    """Plot class distribution across splits"""
    classes = sorted(train_data['class_counts'].keys())
    
    train_counts = [train_data['class_counts'].get(c, 0) for c in classes]
    val_counts = [val_data['class_counts'].get(c, 0) for c in classes] if val_data else [0] * len(classes)
    test_counts = [test_data['class_counts'].get(c, 0) for c in classes] if test_data else [0] * len(classes)
    
    x = np.arange(len(classes))
    width = 0.25
    
    fig, ax = plt.subplots(figsize=(14, 6))
    
    bars1 = ax.bar(x - width, train_counts, width, label='Train', color='#3b82f6')
    bars2 = ax.bar(x, val_counts, width, label='Validation', color='#10b981')
    bars3 = ax.bar(x + width, test_counts, width, label='Test', color='#f59e0b')
    
    ax.set_xlabel('Fruit Classes', fontsize=12, fontweight='bold')
    ax.set_ylabel('Number of Images', fontsize=12, fontweight='bold')
    ax.set_title('Class Distribution Across Dataset Splits', fontsize=14, fontweight='bold', pad=20)
    ax.set_xticks(x)
    ax.set_xticklabels(classes, rotation=45, ha='right')
    ax.legend()
    ax.grid(axis='y', alpha=0.3)
    
    # Add value labels on bars
    def add_labels(bars):
        for bar in bars:
            height = bar.get_height()
            if height > 0:
                ax.text(bar.get_x() + bar.get_width()/2., height,
                       f'{int(height)}',
                       ha='center', va='bottom', fontsize=8)
    
    add_labels(bars1)
    add_labels(bars2)
    add_labels(bars3)
    
    plt.tight_layout()
    plt.savefig(CLASS_DISTRIBUTION_PLOT, dpi=150, bbox_inches='tight')
    print(f"\n Class distribution plot saved: {CLASS_DISTRIBUTION_PLOT}")
    plt.close()


def plot_sample_grid(sample_images, classes):
    """Plot a grid of sample images from each class"""
    n_classes = len(classes)
    n_samples = 3
    
    fig, axes = plt.subplots(n_classes, n_samples, figsize=(12, 3*n_classes))
    
    if n_classes == 1:
        axes = axes.reshape(1, -1)
    
    fig.suptitle('Sample Images from Each Fruit Class', fontsize=16, fontweight='bold', y=0.995)
    
    for i, class_name in enumerate(classes):
        samples = sample_images.get(class_name, [])
        
        for j in range(n_samples):
            ax = axes[i, j]
            
            if j < len(samples):
                try:
                    img = Image.open(samples[j])
                    ax.imshow(img)
                    ax.axis('off')
                    
                    if j == 0:
                        ax.set_title(f"{class_name}\n({img.size[0]}x{img.size[1]})", 
                                   fontsize=10, fontweight='bold')
                    else:
                        ax.set_title(f"({img.size[0]}x{img.size[1]})", fontsize=9)
                except Exception as e:
                    ax.text(0.5, 0.5, f'Error\n{str(e)}', 
                           ha='center', va='center', fontsize=8)
                    ax.axis('off')
            else:
                ax.axis('off')
    
    plt.tight_layout()
    plt.savefig(SAMPLE_GRID_PLOT, dpi=150, bbox_inches='tight')
    print(f" Sample grid saved: {SAMPLE_GRID_PLOT}")
    plt.close()


def get_most_common_dimensions_and_modes(data_splits):
    """Get most common dimensions and color modes across all splits"""
    all_dimensions = Counter()
    all_modes = Counter()
    
    for split_data in data_splits:
        if split_data and split_data['dimensions']:
            for dim, count in split_data['dimensions'].items():
                # Convert string key back to tuple if needed
                if isinstance(dim, str):
                    try:
                        dim = eval(dim)
                    except:
                        pass
                all_dimensions[dim] += count
            
            for mode, count in split_data['modes'].items():
                all_modes[mode] += count
    
    most_common_dim = all_dimensions.most_common(5)
    most_common_modes = all_modes.most_common()
    
    # Convert to JSON-serializable format
    return {
        'dimensions': [{"size": f"{w}x{h}", "count": count} for (w, h), count in most_common_dim],
        'modes': [{"mode": mode, "count": count} for mode, count in most_common_modes]
    }


def analyze_from_splits_file(split_name, image_paths):
    """Analyze images from splits.json paths"""
    print(f"\n{'='*60}")
    print(f"Analyzing {split_name} set from splits.json...")
    print(f"{'='*60}")
    
    class_counts = Counter()
    dimensions = Counter()
    modes = Counter()
    corrupted_images = []
    sample_images = defaultdict(list)
    
    total_images = len(image_paths)
    total_valid = 0
    
    from config import PROJECT_ROOT
    
    for img_path_str in image_paths:
        # Convert to absolute path
        if not Path(img_path_str).is_absolute():
            img_path = PROJECT_ROOT / img_path_str
        else:
            img_path = Path(img_path_str)
        
        if not img_path.exists():
            continue
            
        # Get class name from path
        class_name = img_path.parent.name
        
        # Skip if not in target classes
        if class_name not in TARGET_CLASSES:
            continue
        
        result = check_image_integrity(img_path)
        
        if result['valid']:
            total_valid += 1
            class_counts[class_name] += 1
            dimensions[(result['width'], result['height'])] += 1
            modes[result['mode']] += 1
            
            # Collect sample images (up to 3 per class)
            if len(sample_images[class_name]) < 3:
                sample_images[class_name].append(str(img_path))
        else:
            corrupted_images.append(result)
    
    # Print results
    for class_name in sorted(class_counts.keys()):
        print(f"  {class_name:25s}: {class_counts[class_name]:4d} valid images")
    
    print(f"\n  {'Total':25s}: {total_valid:4d} / {total_images} paths")
    
    if corrupted_images:
        print(f"\n    Found {len(corrupted_images)} corrupted images")
    
    return {
        'split_name': split_name,
        'class_counts': dict(class_counts),
        'total_images': total_valid,
        'corrupted_images': corrupted_images,
        'dimensions': dict(dimensions),
        'modes': dict(modes),
        'sample_images': dict(sample_images)
    }


def main():
    """Main EDA function"""
    print("\n" + "="*60)
    print("FRUITS CV PROJECT - EXPLORATORY DATA ANALYSIS")
    print("="*60)
    print(f"Target classes: {', '.join(TARGET_CLASSES)}")
    print(f"Output directory: {EDA_SUMMARY_FILE.parent}")
    print("="*60)
    
    # Try to load splits from splits.json
    from config import SPLITS_FILE
    
    if SPLITS_FILE.exists():
        print(f"\nLoading splits from {SPLITS_FILE}")
        with open(SPLITS_FILE, 'r') as f:
            splits = json.load(f)
        
        # Analyze from splits.json
        train_data = analyze_from_splits_file("Train", splits.get('train', []))
        val_data = analyze_from_splits_file("Validation", splits.get('val', []))
        test_data = analyze_from_splits_file("Test", splits.get('test', []))
    else:
        print(f"\nWARNING: splits.json not found, analyzing directories directly")
        # Analyze each split from directories
        train_data = analyze_dataset_split(TRAIN_DIR, "Train", TARGET_CLASSES)
        val_data = analyze_dataset_split(VAL_DIR, "Validation", TARGET_CLASSES)
        test_data = analyze_dataset_split(TEST_DIR, "Test", TARGET_CLASSES)
    
    # Get most common dimensions and modes
    common_stats = get_most_common_dimensions_and_modes([train_data, val_data, test_data])
    
    # Prepare summary with JSON-serializable data
    summary = {
        'target_classes': TARGET_CLASSES,
        'num_classes': len(TARGET_CLASSES),
        'train': {
            'split_name': train_data['split_name'] if train_data else 'train',
            'class_counts': train_data['class_counts'] if train_data else {},
            'total_images': train_data['total_images'] if train_data else 0,
            'corrupted_count': len(train_data['corrupted_images']) if train_data else 0
        },
        'validation': {
            'split_name': val_data['split_name'] if val_data else 'validation',
            'class_counts': val_data['class_counts'] if val_data else {},
            'total_images': val_data['total_images'] if val_data else 0,
            'corrupted_count': len(val_data['corrupted_images']) if val_data else 0
        },
        'test': {
            'split_name': test_data['split_name'] if test_data else 'test',
            'class_counts': test_data['class_counts'] if test_data else {},
            'total_images': test_data['total_images'] if test_data else 0,
            'corrupted_count': len(test_data['corrupted_images']) if test_data else 0
        },
        'common_dimensions': common_stats['dimensions'],
        'common_modes': common_stats['modes'],
        'total_images': sum([
            train_data['total_images'] if train_data else 0,
            val_data['total_images'] if val_data else 0,
            test_data['total_images'] if test_data else 0
        ])
    }
    
    # Save summary
    with open(EDA_SUMMARY_FILE, 'w', encoding='utf-8') as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    
    print(f"\n{'='*60}")
    print("SUMMARY")
    print(f"{'='*60}")
    print(f"Total images: {summary['total_images']}")
    print(f"Number of classes: {summary['num_classes']}")
    print(f"\nMost common dimensions:")
    for dim_info in common_stats['dimensions']:
        print(f"  {dim_info['size']}: {dim_info['count']} images")
    print(f"\nColor modes:")
    for mode_info in common_stats['modes']:
        print(f"  {mode_info['mode']}: {mode_info['count']} images")
    
    # Generate plots
    if train_data:
        plot_class_distribution(train_data, val_data, test_data)
        plot_sample_grid(train_data['sample_images'], TARGET_CLASSES)
    
    print(f"\n{'='*60}")
    print(f" EDA Summary saved: {EDA_SUMMARY_FILE}")
    print(f" Visualizations saved in: {EDA_SUMMARY_FILE.parent}")
    print("="*60)


if __name__ == "__main__":
    main()

