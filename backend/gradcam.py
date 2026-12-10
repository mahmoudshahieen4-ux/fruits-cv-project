"""
Grad-CAM (Gradient-weighted Class Activation Mapping) implementation
For visualizing which parts of the image the model focuses on
"""
import base64
import io
import numpy as np
import tensorflow as tf
from tensorflow import keras
from PIL import Image
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.cm as cm


def get_img_array(img_path, size, model_name=None):
    """
    Load and preprocess image with model-specific preprocessing
    
    Args:
        img_path: Path to image or PIL Image
        size: Target size (height, width)
        model_name: Model name for specific preprocessing (optional)
    
    Returns:
        Preprocessed image array
    """
    if isinstance(img_path, str):
        img = keras.preprocessing.image.load_img(img_path, target_size=size)
    else:
        # Already a PIL Image
        img = img_path.resize(size)
    
    array = keras.preprocessing.image.img_to_array(img)
    array = np.expand_dims(array, axis=0)
    
    # Apply model-specific preprocessing if model_name is provided
    if model_name:
        try:
            from scripts.preprocessing import get_preprocessing_function
            prep_fn = get_preprocessing_function(model_name)
            array = prep_fn(array)
        except ImportError:
            # Fallback to basic preprocessing if import fails
            array = array / 255.0
    
    return array

def make_gradcam_heatmap(img_array, model, last_conv_layer_name, pred_index=None):
    """Grad-CAM for flat models and for models that wrap a pretrained base."""
    # Find the nested base model (e.g. 'vgg16') if the conv layer is inside it
    base_idx = None
    for i, layer in enumerate(model.layers):
        if isinstance(layer, keras.Model):
            if any(l.name == last_conv_layer_name for l in layer.layers):
                base_idx = i
                break

    x = tf.convert_to_tensor(img_array, dtype=tf.float32)

    with tf.GradientTape() as tape:
        if base_idx is None:
            conv = model.get_layer(last_conv_layer_name)
            grad_model = keras.Model(model.inputs, [conv.output, model.output])
            conv_out, preds = grad_model(x, training=False)
        else:
            base = model.layers[base_idx]
            conv = base.get_layer(last_conv_layer_name)
            base_model = keras.Model(base.inputs, [conv.output, base.output])
            conv_out, y = base_model(x, training=False)
            # Run the classification head that comes after the base
            for layer in model.layers[base_idx + 1:]:
                y = layer(y, training=False)
            preds = y

        if pred_index is None:
            pred_index = tf.argmax(preds[0])
        pred_index = int(pred_index)
        class_channel = preds[:, pred_index]

    grads = tape.gradient(class_channel, conv_out)
    pooled = tf.reduce_mean(grads, axis=(0, 1, 2))
    heatmap = tf.squeeze(conv_out[0] @ pooled[..., tf.newaxis])
    heatmap = tf.maximum(heatmap, 0) / (tf.reduce_max(heatmap) + 1e-8)

    return heatmap.numpy(), pred_index
    

def save_and_display_gradcam(img, heatmap, alpha=0.4):
    """
    Overlay heatmap on image
    
    Args:
        img: Original image (PIL Image or array)
        heatmap: Heatmap array
        alpha: Transparency of heatmap overlay
    
    Returns:
        Overlaid image as PIL Image
    """
    # Convert image to array if needed
    if isinstance(img, Image.Image):
        img = np.array(img)
    
    # Rescale heatmap to [0, 255]
    heatmap = np.uint8(255 * heatmap)
    
    # Use jet colormap to colorize heatmap
    jet = cm.get_cmap("jet")
    
    # Use RGB values of the colormap
    jet_colors = jet(np.arange(256))[:, :3]
    jet_heatmap = jet_colors[heatmap]
    
    # Create an image with RGB colorized heatmap
    jet_heatmap = keras.preprocessing.image.array_to_img(jet_heatmap)
    jet_heatmap = jet_heatmap.resize((img.shape[1], img.shape[0]))
    jet_heatmap = keras.preprocessing.image.img_to_array(jet_heatmap)
    
    # Superimpose the heatmap on original image
    superimposed_img = jet_heatmap * alpha + img
    superimposed_img = keras.preprocessing.image.array_to_img(superimposed_img)
    
    return superimposed_img


def generate_gradcam(model, image, layer_name, model_name=None, preprocessing_fn=None):
    """
    Generate Grad-CAM visualization
    
    Args:
        model: Keras model
        image: PIL Image
        layer_name: Target layer name for Grad-CAM
        model_name: Name of model (for preprocessing)
        preprocessing_fn: Optional preprocessing function (deprecated, use model_name instead)
    
    Returns:
        dict with predicted_class, confidence, overlay_base64
    """
    # Get image size from model
    img_size = model.input_shape[1:3]
    
    # Preprocess image with model-specific preprocessing
    # The get_img_array function now handles preprocessing internally
    from scripts.preprocessing import preprocess_single_image
    img_array = preprocess_single_image(image, model_name, (img_size[1], img_size[0]))
    
    # Get predictions
    preds = model.predict(img_array, verbose=0)
    pred_index = np.argmax(preds[0])
    confidence = float(preds[0][pred_index])
    
    # Generate heatmap
    try:
        heatmap, pred_class = make_gradcam_heatmap(
            img_array, model, layer_name, pred_index=pred_index
        )
        
        # Create overlay
        original_img = image.resize(img_size)
        overlay_img = save_and_display_gradcam(original_img, heatmap, alpha=0.4)
        
        # Convert to base64
        buffered = io.BytesIO()
        overlay_img.save(buffered, format="PNG")
        overlay_base64 = base64.b64encode(buffered.getvalue()).decode('utf-8')
        
        return {
            'success': True,
            'predicted_class': pred_class,
            'confidence': confidence,
            'overlay_base64': overlay_base64,
            'heatmap_generated': True
        }
        
    except Exception as e:
        # If Grad-CAM fails, still return prediction
        return {
            'success': True,
            'predicted_class': int(pred_index),
            'confidence': confidence,
            'overlay_base64': None,
            'heatmap_generated': False,
            'error': str(e)
        }


if __name__ == "__main__":
    # Test Grad-CAM
    print("="*70)
    print("GRAD-CAM TEST")
    print("="*70)
    
    from pathlib import Path
    from config import SAVED_MODELS_DIR, TARGET_CLASSES
    
    # Test with a trained model (if available)
    model_path = SAVED_MODELS_DIR / "custom_cnn_best.keras"
    
    if model_path.exists():
        print(f"\n[*] Loading model: {model_path}")
        model = keras.models.load_model(model_path)
        
        # Load a test image
        test_image_path = Path("../data/train/apple/0.jpg")
        if test_image_path.exists():
            print(f"[*] Loading test image: {test_image_path}")
            image = Image.open(test_image_path)
            
            print("[*] Generating Grad-CAM...")
            result = generate_gradcam(
                model, image, 
                layer_name="relu4",  # Custom CNN last conv layer
                model_name="custom_cnn"
            )
            
            if result['success']:
                pred_class = TARGET_CLASSES[result['predicted_class']]
                print(f"\n[+] Grad-CAM generated successfully!")
                print(f"    Predicted: {pred_class}")
                print(f"    Confidence: {result['confidence']:.4f}")
                print(f"    Heatmap: {'Generated' if result['heatmap_generated'] else 'Failed'}")
            else:
                print(f"\n[!] Grad-CAM failed: {result.get('error')}")
        else:
            print(f"[!] Test image not found: {test_image_path}")
    else:
        print(f"[!] Model not found: {model_path}")
        print("    Train a model first!")
