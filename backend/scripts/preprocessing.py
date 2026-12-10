"""Data preprocessing and splitting script for Fruits CV Project

This script handles:
- Collecting all images from train directory
- Splitting into train/val/test sets (70/15/15)
- Copying images to respective directories
- Saving split information to JSON with forward slashes for cross-platform compatibility
"""

import json
import shutil
from pathlib import Path
from sklearn.model_selection import train_test_split
import sys
import io

# Force UTF-8 encoding for stdout to handle special characters on Windows
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# Add backend directory to Python path
backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))

from config import (
    PROJECT_ROOT, DATA_DIR, TRAIN_DIR, VAL_DIR, TEST_DIR,
    TRAIN_SPLIT, VAL_SPLIT, TEST_SPLIT, SEED, SPLITS_FILE, TARGET_CLASSES
)


def clean_data():
    """Remove existing val and test directories and collect all training images"""
    print("=" * 60)
    print("STEP 1: Cleaning and Collecting Data")
    print("=" * 60)
    
    # Remove existing splits
    for dir_path in [VAL_DIR, TEST_DIR]:
        if dir_path.exists():
            print(f"Removing existing: {dir_path}")
            shutil.rmtree(dir_path)
    
    # Collect all training images with relative paths (using forward slashes)
    all_images = []
    for class_dir in TRAIN_DIR.iterdir():
        if class_dir.is_dir() and class_dir.name in TARGET_CLASSES:
            for img_path in class_dir.glob("*.jpg"):
                # Store relative path with forward slashes for cross-platform compatibility
                rel_path = img_path.relative_to(PROJECT_ROOT).as_posix()
                all_images.append((rel_path, class_dir.name))
    
    print(f"Found {len(all_images)} images across {len(TARGET_CLASSES)} classes")
    return all_images


def split_data(all_images):
    """Split data into train/val/test sets with stratification"""
    print("\n" + "=" * 60)
    print("STEP 2: Splitting Data")
    print("=" * 60)
    print(f"Split ratios: Train={TRAIN_SPLIT:.0%}, Val={VAL_SPLIT:.0%}, Test={TEST_SPLIT:.0%}")
    
    # Extract paths and labels
    image_paths = [img[0] for img in all_images]
    labels = [img[1] for img in all_images]
    
    # First split: separate train from (val + test)
    train_paths, temp_paths, train_labels, temp_labels = train_test_split(
        image_paths, labels,
        test_size=(VAL_SPLIT + TEST_SPLIT),
        stratify=labels,
        random_state=SEED
    )
    
    # Second split: separate val from test
    val_ratio = VAL_SPLIT / (VAL_SPLIT + TEST_SPLIT)
    val_paths, test_paths, val_labels, test_labels = train_test_split(
        temp_paths, temp_labels,
        test_size=(1 - val_ratio),
        stratify=temp_labels,
        random_state=SEED
    )
    
    print(f"Train set: {len(train_paths)} images ({len(train_paths)/len(image_paths):.1%})")
    print(f"Val set:   {len(val_paths)} images ({len(val_paths)/len(image_paths):.1%})")
    print(f"Test set:  {len(test_paths)} images ({len(test_paths)/len(image_paths):.1%})")
    
    return {
        'train': train_paths,
        'val': val_paths,
        'test': test_paths
    }


def copy_images(splits):
    """Copy images to their respective directories"""
    print("\n" + "=" * 60)
    print("STEP 3: Copying Images")
    print("=" * 60)
    
    # Create directories
    VAL_DIR.mkdir(parents=True, exist_ok=True)
    TEST_DIR.mkdir(parents=True, exist_ok=True)
    
    for class_name in TARGET_CLASSES:
        (VAL_DIR / class_name).mkdir(exist_ok=True)
        (TEST_DIR / class_name).mkdir(exist_ok=True)
    
    # Copy validation images
    print("Copying validation images...")
    for rel_path in splits['val']:
        src = PROJECT_ROOT / rel_path
        class_name = src.parent.name
        dst = VAL_DIR / class_name / src.name
        if src.exists():
            shutil.copy2(src, dst)
    print(f"[OK] Copied {len(splits['val'])} validation images")
    
    # Copy test images
    print("Copying test images...")
    for rel_path in splits['test']:
        src = PROJECT_ROOT / rel_path
        class_name = src.parent.name
        dst = TEST_DIR / class_name / src.name
        if src.exists():
            shutil.copy2(src, dst)
    print(f"[OK] Copied {len(splits['test'])} test images")


def save_splits(splits):
    """Save splits to JSON file with forward slashes for cross-platform compatibility"""
    print("\n" + "=" * 60)
    print("STEP 4: Saving Splits")
    print("=" * 60)
    
    # Ensure all paths use forward slashes (should already be, but double-check)
    cleaned_splits = {
        split_name: [path.replace('\\', '/') for path in paths]
        for split_name, paths in splits.items()
    }
    
    # Create output directory if needed
    SPLITS_FILE.parent.mkdir(parents=True, exist_ok=True)
    
    # Save to JSON
    with open(SPLITS_FILE, 'w', encoding='utf-8') as f:
        json.dump(cleaned_splits, f, indent=2)
    
    print(f"[OK] Splits saved to: {SPLITS_FILE}")
    print(f"  Train: {len(cleaned_splits['train'])} paths")
    print(f"  Val:   {len(cleaned_splits['val'])} paths")
    print(f"  Test:  {len(cleaned_splits['test'])} paths")
    
    # Verify no backslashes
    all_paths = cleaned_splits['train'] + cleaned_splits['val'] + cleaned_splits['test']
    has_backslash = any('\\' in p for p in all_paths)
    if has_backslash:
        print("  [WARNING] Some paths still contain backslashes!")
    else:
        print("  [OK] All paths use forward slashes")


def load_splits():
    """Load splits from JSON file and convert to absolute paths
    
    This function is used by other scripts (eda.py, train_models.py)
    to load the saved splits.
    """
    if not SPLITS_FILE.exists():
        raise FileNotFoundError(
            f"Splits file not found: {SPLITS_FILE}\n"
            f"Please run preprocessing.py first to generate splits."
        )
    
    with open(SPLITS_FILE, 'r', encoding='utf-8') as f:
        splits = json.load(f)
    
    # Convert relative paths to absolute paths
    absolute_splits = {}
    for split_name, paths in splits.items():
        absolute_splits[split_name] = [
            str(PROJECT_ROOT / path.replace('\\', '/'))
            for path in paths
        ]
    
    return absolute_splits


def get_class_names():
    """Get list of target class names
    
    Returns:
        list: Class names in order
    """
    return list(TARGET_CLASSES)


def get_preprocessing_function(model_name):
    """Get model-specific preprocessing function
    
    Args:
        model_name: Name of the model
        
    Returns:
        Preprocessing function
    """
    import tensorflow as tf
    
    if model_name in ['vgg16', 'vgg19']:
        # VGG: RGB -> BGR + ImageNet mean subtraction (NOT /255)
        return tf.keras.applications.vgg16.preprocess_input
    elif model_name in ['resnet101', 'resnet50', 'resnet152']:
        return tf.keras.applications.resnet.preprocess_input
    elif model_name in ['densenet121', 'densenet169', 'densenet201']:
        return tf.keras.applications.densenet.preprocess_input
    elif model_name in ['inception_v3', 'inception_resnet_v2']:
        return tf.keras.applications.inception_v3.preprocess_input
    else:
        # Custom CNN and others: simple [0, 1] normalization
        def simple_preprocess(img_array):
            return img_array.astype('float32') / 255.0
        return simple_preprocess


def preprocess_single_image(image, model_name, target_size=(160, 160)):
    """Preprocess a single image for model prediction with model-specific preprocessing
    
    Args:
        image: PIL Image object or image bytes
        model_name: Name of the model (affects preprocessing)
        target_size: Target image size (width, height)
        
    Returns:
        Preprocessed image as numpy array ready for model input
    """
    from PIL import Image
    import io
    import numpy as np
    
    # Handle both PIL Image and bytes
    if isinstance(image, bytes):
        img = Image.open(io.BytesIO(image))
    elif isinstance(image, Image.Image):
        img = image
    else:
        raise ValueError(f"Unsupported image type: {type(image)}")
    
    # Convert to RGB if needed (handles P, L, RGBA modes)
    if img.mode != 'RGB':
        img = img.convert('RGB')
    
    # Convert to numpy array at the ORIGINAL size
    img_array = np.array(img, dtype=np.float32)

    # Resize with tf.image.resize (bilinear) -- exactly what create_dataloaders()
    # uses during training. PIL's resize (bicubic/antialias) gives different
    # pixels (train/serve skew). target_size is (width, height); tf wants (h, w).
    import tensorflow as tf
    img_array = tf.image.resize(img_array, (target_size[1], target_size[0])).numpy()

    # Add batch dimension
    img_array = np.expand_dims(img_array, axis=0)
    
    # Apply model-specific preprocessing
    prep_fn = get_preprocessing_function(model_name)
    img_array = prep_fn(img_array)
    
    return img_array


def create_dataloaders(model_name, batch_size=16):
    """Create TensorFlow datasets for training/validation/testing
    
    Args:
        model_name: Name of the model (affects preprocessing)
        batch_size: Batch size for batching
        
    Returns:
        dict: {
            'train': train_dataset,
            'val': val_dataset, 
            'test': test_dataset,
            'class_names': list of class names,
            'num_samples': {'train': int, 'val': int, 'test': int}
        }
    """
    import tensorflow as tf
    from config import IMG_SIZE
    
    # Load splits
    splits = load_splits()
    
    # Get class names and create label mapping
    class_names = get_class_names()
    label_map = {cls: idx for idx, cls in enumerate(class_names)}
    
    def preprocess_image(path, label):
        """Load and preprocess a single image with model-specific preprocessing"""
        # Read image
        img = tf.io.read_file(path)
        img = tf.image.decode_jpeg(img, channels=3)
        img = tf.image.resize(img, IMG_SIZE)
        
        # Model-specific preprocessing
        if model_name in ['vgg16', 'vgg19']:
            # VGG: RGB -> BGR + ImageNet mean subtraction (same as API at predict time)
            img = tf.keras.applications.vgg16.preprocess_input(img)
        elif model_name in ['resnet101', 'resnet50', 'resnet152']:
            # ResNet models expect ImageNet preprocessing
            # Converts from RGB [0, 255] to caffe-style normalized
            img = tf.keras.applications.resnet.preprocess_input(img)
        elif model_name in ['densenet121', 'densenet169', 'densenet201']:
            # DenseNet preprocessing (similar to ResNet but torch-style)
            img = tf.keras.applications.densenet.preprocess_input(img)
        elif model_name in ['inception_v3', 'inception_resnet_v2']:
            # Inception preprocessing: scale to [-1, 1]
            img = tf.keras.applications.inception_v3.preprocess_input(img)
        else:
            # Custom CNN and others: simple [0, 1] normalization
            img = tf.cast(img, tf.float32) / 255.0
        
        return img, label
    
    def create_dataset(paths, shuffle=False):
        """Create a TensorFlow dataset from paths"""
        # Extract labels from paths
        labels = []
        for p in paths:
            class_name = Path(p).parent.name
            labels.append(label_map[class_name])
        
        # Create dataset
        ds = tf.data.Dataset.from_tensor_slices((paths, labels))
        ds = ds.map(preprocess_image, num_parallel_calls=tf.data.AUTOTUNE)
        
        if shuffle:
            ds = ds.cache()
            ds = ds.shuffle(buffer_size=1000)
        
        ds = ds.batch(batch_size)
        ds = ds.prefetch(tf.data.AUTOTUNE)
        
        return ds
    
    # Create datasets
    train_ds = create_dataset(splits['train'], shuffle=True)
    val_ds = create_dataset(splits['val'], shuffle=False)
    test_ds = create_dataset(splits['test'], shuffle=False)
    
    return {
        'train': train_ds,
        'val': val_ds,
        'test': test_ds,
        'class_names': class_names,
        'num_samples': {
            'train': len(splits['train']),
            'val': len(splits['val']),
            'test': len(splits['test'])
        }
    }


def main():
    """Main preprocessing pipeline"""
    print("\n" + "=" * 60)
    print("FRUITS CV PROJECT - DATA PREPROCESSING")
    print("=" * 60)
    print(f"Project Root: {PROJECT_ROOT}")
    print(f"Data Directory: {DATA_DIR}")
    print(f"Target Classes: {TARGET_CLASSES}")
    print(f"Random Seed: {SEED}")
    print("=" * 60)
    
    try:
        # Step 1: Clean and collect data
        all_images = clean_data()
        
        # Step 2: Split data
        splits = split_data(all_images)
        
        # Step 3: Copy images to val and test directories
        copy_images(splits)
        
        # Step 4: Save splits to JSON
        save_splits(splits)
        
        print("\n" + "=" * 60)
        print("[SUCCESS] PREPROCESSING COMPLETED SUCCESSFULLY")
        print("=" * 60)
        print("\nNext steps:")
        print("1. Run EDA: python backend/scripts/eda.py")
        print("2. Train models: python backend/scripts/train_models.py")
        
    except Exception as e:
        print("\n" + "=" * 60)
        print("[ERROR] PREPROCESSING FAILED")
        print("=" * 60)
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
