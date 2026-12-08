"""
Script to check dataset integrity and display class distribution
"""
import sys
from pathlib import Path
from collections import Counter

# Add parent directory to path to import config
sys.path.append(str(Path(__file__).parent.parent))

from config import DATA_DIR, NUM_CLASSES
from PIL import Image


def check_images(directory):
    """Check images in a directory for corruption and count per class"""
    class_counts = Counter()
    corrupted_images = []
    
    if not directory.exists():
        print(f"ΓÜá∩╕Å  Directory not found: {directory}")
        return class_counts, corrupted_images
    
    # Get all subdirectories (classes)
    class_dirs = [d for d in directory.iterdir() if d.is_dir()]
    
    # Sort and limit to NUM_CLASSES if specified
    class_dirs = sorted(class_dirs)[:NUM_CLASSES] if NUM_CLASSES else sorted(class_dirs)
    
    print(f"\n{'='*60}")
    print(f"Checking: {directory.name}")
    print(f"{'='*60}")
    
    for class_dir in class_dirs:
        class_name = class_dir.name
        image_files = list(class_dir.glob("*.jpg")) + list(class_dir.glob("*.png"))
        
        valid_count = 0
        for img_path in image_files:
            try:
                img = Image.open(img_path)
                img.verify()  # Verify that it's actually an image
                valid_count += 1
            except Exception as e:
                corrupted_images.append((img_path, str(e)))
        
        class_counts[class_name] = valid_count
    
    return class_counts, corrupted_images


def main():
    """Main function to check all dataset splits"""
    print("\n" + "="*60)
    print("FRUITS CV PROJECT - DATASET CHECKER")
    print("="*60)
    
    # Check train, validation, and test sets
    splits = ['train', 'val', 'test']
    all_corrupted = []
    
    for split in splits:
        split_dir = DATA_DIR / split
        counts, corrupted = check_images(split_dir)
        all_corrupted.extend(corrupted)
        
        if counts:
            print(f"\n≡ƒôè Class distribution ({split}):")
            for class_name, count in sorted(counts.items()):
                print(f"  {class_name:25s}: {count:4d} images")
            print(f"\n  {'Total':25s}: {sum(counts.values()):4d} images")
        else:
            print(f"\nΓÜá∩╕Å  No classes found in {split}")
    
    # Report corrupted images
    if all_corrupted:
        print(f"\n{'='*60}")
        print(f"ΓÜá∩╕Å  CORRUPTED IMAGES FOUND: {len(all_corrupted)}")
        print(f"{'='*60}")
        for img_path, error in all_corrupted:
            print(f"  {img_path}: {error}")
    else:
        print(f"\n{'='*60}")
        print("Γ£à All images are valid!")
        print(f"{'='*60}")
    
    print()


if __name__ == "__main__":
    main()
