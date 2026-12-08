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
    """
    Generate Grad-CAM heatmap
    
    Args:
        img_array: Preprocessed image array
        model: Keras model
        last_conv_layer_name: Name of the last convolutional layer
        pred_index: Class index (if None, uses predicted class)
    
    Returns:
        Heatmap array and predicted class index
    """
    # First, we create a model that maps the input image to the activations
    # of the last conv layer as well as the output predictions
    
    # Handle nested models (e.g., Sequential with base model inside)
    try:
        # Try to get layer directly
        last_conv_layer = model.get_layer(last_conv_layer_name)
        last_conv_layer_model = keras.Model(model.inputs, last_conv_layer.output)
    except:
        # If not found, search in nested models
        last_conv_layer = None
        for layer in model.layers:
            if hasattr(layer, 'get_layer'):
                try:
                    last_conv_layer = layer.get_layer(last_conv_layer_name)
                    # Create model that outputs this layer
                    last_conv_layer_model = keras.Model(
                        model.inputs, 
                        layer.get_layer(last_conv_layer_name).output
                    )
                    break
                except:
                    continue
        
        if last_conv_layer is None:
            raise ValueError(f"Layer {last_conv_layer_name} not found in model")
    
    # Create full model
    classifier_input = keras.Input(shape=last_conv_layer.output.shape[1:])
    
    # Get all layers after the conv layer
    x = classifier_input
    found_conv_layer = False
    
    for layer in model.layers:
        if found_conv_layer:
            x = layer(x)
        if hasattr(layer, 'name') and last_conv_layer_name in layer.name:
            found_conv_layer = True
        elif hasattr(layer, 'get_layer'):
            try:
                layer.get_layer(last_conv_layer_name)
                found_conv_layer = True
            except:
                pass
    
    # If we're dealing with a nested model, handle it differently
    if not found_conv_layer:
        # Simple case: just use the remaining layers
        classifier_model = keras.Model(model.inputs, model.output)
    else:
        classifier_model = keras.Model(classifier_input, x)
    
    # Compute gradient
    with tf.GradientTape() as tape:
        # Get conv layer outputs
        last_conv_layer_output = last_conv_layer_model(img_array)
        tape.watch(last_conv_layer_output)
        
        # Get predictions
        preds = model(img_array)
        
        if pred_index is None:
            pred_index = tf.argmax(preds[0])
        
        class_channel = preds[:, pred_index]
    
    # Gradient of the predicted class with regard to the output feature map
    grads = tape.gradient(class_channel, last_conv_layer_output)
    
    # Mean intensity of the gradient over all feature map channels
    pooled_grads = tf.reduce_mean(grads, axis=(0, 1, 2))
    
    # Multiply each channel by importance
    last_conv_layer_output = last_conv_layer_output[0]
    heatmap = last_conv_layer_output @ pooled_grads[..., tf.newaxis]
    heatmap = tf.squeeze(heatmap)
    
    # Normalize heatmap
    heatmap = tf.maximum(heatmap, 0) / tf.math.reduce_max(heatmap)
    
    return heatmap.numpy(), int(pred_index.numpy() if isinstance(pred_index, tf.Tensor) else pred_index)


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
    img_array = get_img_array(image, size=img_size, model_name=model_name)
    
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
