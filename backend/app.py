"""
FastAPI backend for Fruits CV Project
Provides endpoints for model prediction, EDA data, and model information
"""
import json
import sys
import os
from pathlib import Path
from typing import Optional, Dict, Any
from contextlib import asynccontextmanager
import numpy as np
import torch
from PIL import Image
import io

# Add backend to path
backend_dir = Path(__file__).parent
sys.path.insert(0, str(backend_dir))

from fastapi import FastAPI, File, UploadFile, HTTPException, Query, Request, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.concurrency import run_in_threadpool
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from config import (
    SAVED_MODELS_DIR, IMG_SIZE, MODEL_NAMES,
    CLASSES_FILE, COMPARISON_FILE, EDA_SUMMARY_FILE,
    CLASS_DISTRIBUTION_PLOT, SAMPLE_GRID_PLOT, EDA_OUTPUT_DIR, EVAL_OUTPUT_DIR,
    TARGET_CLASSES,
)

# Import the shared PyTorch model registry, Grad-CAM, and Inception preprocessing.
project_root = backend_dir.parent
sys.path.insert(0, str(project_root))
from backend.models import load_torch_checkpoint
from backend.gradcam import generate_gradcam
from member5_inceptionv3.inception_v3 import get_transforms
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")


# Global variables for caching models and classes
loaded_models = {}
class_names = None

# Maximum upload file size (5 MB)
MAX_FILE_SIZE = 5 * 1024 * 1024

# Allowed image extensions and MIME types
ALLOWED_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp'}
ALLOWED_MIME_TYPES = {'image/jpeg', 'image/png', 'image/gif', 'image/webp', 'image/bmp'}

# Initialize rate limiter
limiter = Limiter(key_func=get_remote_address)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup and shutdown events"""
    # Startup
    global class_names
    try:
        class_names = load_class_names()
        print("API started successfully")
        print(f"   Available models: {', '.join(MODEL_NAMES)}")
        print(f"   Number of classes: {len(class_names) if class_names else 'Not loaded'}")
        print(f"   EDA output directory: {EDA_OUTPUT_DIR}")
    except Exception as e:
        print(f"Warning during startup: {str(e)}")
    
    yield
    
    # Shutdown
    print("Shutting down API...")


# Initialize FastAPI app
app = FastAPI(
    title="Fruits CV API",
    description="API for fruit classification using PyTorch CNNs with EDA support",
    version="2.0.0",
    lifespan=lifespan
)

# Configure rate limiter
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Get allowed CORS origins from env var
ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if origin.strip()
]

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False if "*" in ALLOWED_ORIGINS else True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files for EDA outputs
app.mount("/eda-files", StaticFiles(directory=str(EDA_OUTPUT_DIR)), name="eda-files")


def validate_image_file(file: UploadFile) -> None:
    """
    Validate uploaded file is a real image with proper checks
    
    Args:
        file: Uploaded file from FastAPI
    
    Raises:
        HTTPException: If validation fails
    """
    # Check if file exists
    if not file or not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")
    
    # Check MIME type
    if not file.content_type or file.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type. Allowed types: {', '.join(sorted(ALLOWED_MIME_TYPES))}"
        )
    
    # Check file extension
    file_ext = Path(file.filename).suffix.lower()
    if not file_ext or file_ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file extension. Allowed extensions: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
        )
    
    # Check file size
    file.file.seek(0, 2)  # Seek to end
    file_size = file.file.tell()
    file.file.seek(0)  # Reset to beginning
    
    if file_size == 0:
        raise HTTPException(status_code=400, detail="Empty file")
    
    if file_size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum size is {MAX_FILE_SIZE / (1024 * 1024):.1f}MB"
        )


def validate_and_load_image(contents: bytes) -> Image.Image:
    """
    Validate image contents and load as PIL Image
    
    Args:
        contents: Image file contents as bytes
    
    Returns:
        PIL Image object
    
    Raises:
        HTTPException: If image is invalid or corrupted
    """
    try:
        image = Image.open(io.BytesIO(contents))
        # Verify it's actually an image by trying to load it
        image.verify()
        # Reopen after verify (verify closes the image)
        image = Image.open(io.BytesIO(contents))
        
        # Check image dimensions (prevent extremely large images)
        max_dimension = 10000  # 10000x10000 max
        if image.width > max_dimension or image.height > max_dimension:
            raise HTTPException(
                status_code=400,
                detail=f"Image dimensions too large. Maximum: {max_dimension}x{max_dimension}px"
            )
        
        # Check if image has valid mode
        if image.mode not in ('RGB', 'RGBA', 'L', 'P'):
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported image mode: {image.mode}. Supported: RGB, RGBA, L, P"
            )
        
        # Convert to RGB if needed
        if image.mode != 'RGB':
            image = image.convert('RGB')
        
        return image
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid or corrupted image file: {str(e)}"
        )



def load_class_names():
    """Load class names from JSON file"""
    global class_names
    
    if class_names is None:
        if CLASSES_FILE.is_file():
            saved_classes = json.loads(CLASSES_FILE.read_text(encoding="utf-8"))
            if isinstance(saved_classes, list):
                names = saved_classes
            elif isinstance(saved_classes, dict):
                try:
                    names = [saved_classes[str(index)] for index in range(len(saved_classes))]
                except KeyError as exc:
                    raise ValueError(
                        f"Class names in {CLASSES_FILE} must use consecutive numeric keys"
                    ) from exc
            else:
                raise ValueError(f"Unsupported class-name format in {CLASSES_FILE}")

            if not names or not all(isinstance(name, str) and name for name in names):
                raise ValueError(f"Invalid class names in {CLASSES_FILE}")
            class_names = names
        else:
            class_names = list(TARGET_CLASSES)
    
    return class_names


def model_exists(model_name: str) -> bool:
    """Check for a PyTorch model checkpoint."""
    return (SAVED_MODELS_DIR / f"{model_name}_best.pt").is_file()


def load_model(model_name: str):
    """Load a model from disk or cache"""
    if not model_exists(model_name):
        return None
    
    if model_name not in loaded_models:
        model_path = SAVED_MODELS_DIR / f"{model_name}_best.pt"
        try:
            names = load_class_names()
            model, saved_name, saved_classes = load_torch_checkpoint(
                model_path, DEVICE, names
            )
            if saved_name != model_name:
                raise ValueError(f"Checkpoint contains {saved_name}, expected {model_name}")
            if saved_classes and saved_classes != names:
                raise ValueError("Checkpoint class order does not match classes.json")
            loaded_models[model_name] = model.to(DEVICE).eval()
            print(f"Loaded model: {model_name}")
        except Exception as e:
            print(f"Error loading model {model_name}: {str(e)}")
            return None
    
    return loaded_models[model_name]


def preprocess_image(image: Image.Image, model_name: str):
    """Prepare an RGB image as a normalized PyTorch batch."""
    image_size = 299 if model_name == "inception_v3" else IMG_SIZE[0]
    _, transform = get_transforms(image_size)
    return transform(image.convert("RGB")).unsqueeze(0).to(DEVICE)


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Fruits CV API",
        "version": "3.0.0",
        "endpoints": {
            "eda": "/eda - Get EDA summary and statistics",
            "eda_files": "/eda-files/* - Access EDA visualization files",
            "models": "/models - Get available models and comparison",
            "predict": "/predict - Predict fruit class from image",
            "gradcam": "/gradcam - Generate Grad-CAM visualization",
            "compare": "/compare - Compare all evaluated models",
            "health": "/health - Health check"
        }
    }


@app.get("/eda")
async def get_eda_data():
    """
    Get EDA (Exploratory Data Analysis) summary
    Returns dataset statistics, class distribution, and links to visualizations
    """
    try:
        # Check if EDA has been run
        if not EDA_SUMMARY_FILE.exists():
            return JSONResponse(
                status_code=404,
                content={
                    "error": "EDA not performed yet",
                    "message": "Run the dataset and EDA notebook first to generate EDA files."
                }
            )
        
        # Load EDA summary
        with open(EDA_SUMMARY_FILE, 'r', encoding='utf-8') as f:
            eda_data = json.load(f)
        
        # Add file URLs
        eda_data['visualizations'] = {
            "class_distribution": "/eda-files/class_distribution.png" if CLASS_DISTRIBUTION_PLOT.exists() else None,
            "sample_grid": "/eda-files/sample_grid.png" if SAMPLE_GRID_PLOT.exists() else None
        }
        
        # Add preprocessing info
        eda_data['preprocessing'] = {
            "target_size": IMG_SIZE,
            "target_size_by_model": {"inception_v3": [299, 299], "other_models": list(IMG_SIZE)},
            "color_mode": "RGB",
            "normalization": "ImageNet mean (0.485, 0.456, 0.406) and standard deviation (0.229, 0.224, 0.225)",
            "augmentation": {
                "enabled": True,
                "techniques": [
                    "Random resized crop (scale 0.7-1.0)",
                    "Random horizontal flip (p=0.5)",
                    "Random rotation (up to 15 degrees)",
                    "Brightness, contrast, and saturation jitter (0.2)",
                ]
            },
            "train_val_split": "70% training, 15% validation, 15% test",
        }
        
        return eda_data
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error loading EDA data: {str(e)}")


@app.get("/models")
async def get_models():
    """Get list of available models with their status and comparison results"""
    try:
        # Check which models are available
        models_status = []
        for model_name in MODEL_NAMES:
            model_available = model_exists(model_name)
            
            model_info = {
                "name": model_name,
                "display_name": model_name.replace('_', ' ').title(),
                "available": model_available,
                "file_path": f"{model_name}_best.pt" if model_available else None
            }
            
            # Add architecture info
            architecture_info = {
                "custom_cnn": {
                    "layers": 4, "params": "~0.4M",
                    "family": "From scratch",
                    "description": "Compact CNN trained from random initialization; retained as the learning baseline.",
                },
                "vgg16": {
                    "layers": 16, "params": "~15M (project head)",
                    "family": "ImageNet transfer learning",
                    "description": "Pretrained VGG16 feature extractor with a fruit-classification head.",
                },
                "resnet101": {
                    "layers": 101, "params": "~45M",
                    "family": "ImageNet transfer learning",
                    "description": "Residual network fine-tuned for the nine fruit classes.",
                },
                "densenet121": {
                    "layers": 121, "params": "~8M",
                    "family": "ImageNet transfer learning",
                    "description": "Dense connectivity with a fruit-classification head; retained for a tuned comparison.",
                },
                "inception_v3": {
                    "layers": 48, "params": "~24M",
                    "family": "ImageNet transfer learning",
                    "description": "Multi-branch Inception network with an auxiliary training head.",
                },
            }
            
            if model_name in architecture_info:
                model_info["architecture"] = architecture_info[model_name]
            
            models_status.append(model_info)
        
        # Load comparison results if available
        comparison_data = []
        evaluation_comparison = EVAL_OUTPUT_DIR / "comparison.json"
        if evaluation_comparison.exists():
            with open(evaluation_comparison, 'r', encoding='utf-8') as f:
                saved_comparison = json.load(f)
            if isinstance(saved_comparison, dict) and saved_comparison.get("framework") == "pytorch" and not saved_comparison.get("smoke_run", False):
                comparison_data = [
                    {
                        "model_name": row.get("name", row.get("model_name")),
                        "test_accuracy": row.get("accuracy", row.get("test_accuracy")),
                        "macro_f1": row.get("macro_f1"),
                        "inference_time_per_image": (
                            row["inference_time_per_image"]
                            if row.get("inference_time_per_image") is not None
                            else (
                                row["inference_time_ms"] / 1000
                                if row.get("inference_time_ms") is not None
                                else None
                            )
                        ),
                    }
                    for row in saved_comparison.get("models", [])
                    if row.get("name", row.get("model_name")) in MODEL_NAMES
                ]
        elif COMPARISON_FILE.exists():
            with open(COMPARISON_FILE, 'r', encoding='utf-8') as f:
                saved_comparison = json.load(f)
            if isinstance(saved_comparison, dict) and saved_comparison.get("framework") == "pytorch" and not saved_comparison.get("smoke_run", False):
                comparison_data = [
                    row for row in saved_comparison.get("models", [])
                    if row.get("name", row.get("model_name")) in MODEL_NAMES
                ]
        
        # Get class names
        try:
            classes = load_class_names()
            num_classes = len(classes)
        except:
            classes = []
            num_classes = 0
        
        return {
            "models": models_status,
            "total_models": len(MODEL_NAMES),
            "available_count": sum(1 for m in models_status if m["available"]),
            "comparison": comparison_data,
            "num_classes": num_classes,
            "classes": classes
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/predict")
@limiter.limit("10/minute")  # 10 predictions per minute per IP
def predict(
    request: Request,
    file: UploadFile = File(...),
    model_name: str = Form(..., description="Model to use for prediction")
):
    """
    Predict fruit class from uploaded image
    
    Rate limit: 10 requests per minute per IP
    
    Parameters:
    - file: Image file (jpg, png, webp, gif, bmp)
    - model_name: Name of the model to use (custom_cnn, resnet101, densenet121, inception_v3)
    
    Returns:
    - predicted_class: Name of predicted fruit class
    - confidence: Confidence score (0-1)
    - all_probabilities: Dictionary of all class probabilities
    - model_status: Whether model is trained and available
    """
    
    # Validate model name
    if model_name not in MODEL_NAMES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid model name. Choose from: {', '.join(MODEL_NAMES)}"
        )
    
    # Check if model is trained
    if not model_exists(model_name):
        raise HTTPException(
            status_code=409,
            detail={
                "error": "Model not trained",
                "message": f"Model '{model_name}' has not been trained yet. Please run training first.",
                "model_name": model_name,
                "available_models": [m for m in MODEL_NAMES if model_exists(m)]
            }
        )
    
    # Validate file
    validate_image_file(file)
    
    try:
        # Read and validate image
        contents = file.file.read()
        image = validate_and_load_image(contents)
        
        original_size = image.size
        original_mode = image.mode
        
        # Load model
        model = load_model(model_name)
        
        if model is None:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to load model '{model_name}'"
            )
        
        # Preprocess image
        processed_image = preprocess_image(image, model_name)
        
        # Make prediction
        with torch.inference_mode():
            logits = model(processed_image)
            if hasattr(logits, "logits"):
                logits = logits.logits
            predictions = torch.softmax(logits, dim=1)[0].cpu().numpy()
        predicted_class_idx = int(np.argmax(predictions))
        confidence = float(predictions[predicted_class_idx])
        
        # Get class names
        classes = load_class_names()
        predicted_class = classes[predicted_class_idx]
        
        # Create probabilities dictionary
        all_probabilities = {
            classes[i]: float(predictions[i])
            for i in range(len(classes))
        }
        
        return {
            "success": True,
            "model": model_name,
            "predicted_class": predicted_class,
            "confidence": confidence,
            "all_probabilities": all_probabilities,
            "image_info": {
                "original_size": original_size,
                "original_mode": original_mode
            }
        }
    
    except HTTPException:
        raise
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error during prediction: {str(e)}"
        )


@app.post("/gradcam")
@limiter.limit("5/minute")  # 5 Grad-CAM requests per minute per IP (more intensive)
def gradcam_visualization(
    request: Request,
    file: UploadFile = File(...),
    model_name: str = Query(..., description="Model to use for Grad-CAM")
):
    """
    Generate Grad-CAM visualization for uploaded image
    
    Rate limit: 5 requests per minute per IP
    
    Parameters:
    - file: Image file (jpg, png, webp, gif, bmp)
    - model_name: Name of the model to use
    
    Returns:
    - predicted_class: Name of predicted fruit class
    - confidence: Confidence score
    - overlay_base64: Base64-encoded PNG of Grad-CAM overlay
    """
    # Validate model name
    if model_name not in MODEL_NAMES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid model name. Choose from: {', '.join(MODEL_NAMES)}"
        )
    
    # Check if model is trained
    if not model_exists(model_name):
        raise HTTPException(
            status_code=409,
            detail={
                "error": "Model not trained",
                "message": f"Model '{model_name}' has not been trained yet.",
                "model_name": model_name,
                "available_models": [m for m in MODEL_NAMES if model_exists(m)]
            }
        )
    
    # Validate file
    validate_image_file(file)
    
    try:
        # Read and validate image
        contents = file.file.read()
        image = validate_and_load_image(contents)
        
        # Load model
        model = load_model(model_name)
        if model is None:
            raise HTTPException(status_code=500, detail=f"Failed to load model '{model_name}'")
        
        processed_image = preprocess_image(image, model_name)
        result = generate_gradcam(model, image, processed_image)
        
        # Get class names
        classes = load_class_names()
        predicted_class_name = classes[result['predicted_index']]
        
        return {
            "success": result['success'],
            "predicted_class": predicted_class_name,
            "confidence": result['confidence'],
            "overlay_base64": result['overlay_base64'],
            "heatmap_generated": result.get('heatmap_generated', False),
            "error": result.get('error')
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating Grad-CAM: {str(e)}")


@app.get("/compare")
async def compare_models():
    """
    Get comparison of all evaluated models
    
    Returns:
    - Comparison data from evaluation with metrics for all models
    """
    from config import EVAL_OUTPUT_DIR
    
    comparison_path = EVAL_OUTPUT_DIR / "comparison.json"
    
    if not comparison_path.exists():
        raise HTTPException(
            status_code=409,
            detail={
                "error": "No evaluation data available",
                "message": "Run notebook 07 or `python backend/evaluate.py` before comparing models.",
                "models_trained": [m for m in MODEL_NAMES if model_exists(m)]
            }
        )
    
    try:
        with open(comparison_path, 'r') as f:
            comparison_data = json.load(f)
        if not isinstance(comparison_data, dict) or comparison_data.get("framework") != "pytorch" or comparison_data.get("smoke_run", False):
            raise HTTPException(
                status_code=409,
                detail={
                    "error": "No full PyTorch evaluation available",
                    "message": "Run full PyTorch evaluation before reporting model comparisons.",
                    "smoke_run_metrics_hidden": True,
                },
            )
        comparison_data["models"] = [
            row for row in comparison_data.get("models", [])
            if row.get("name", row.get("model_name")) in MODEL_NAMES
        ]
        return comparison_data
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error loading comparison data: {str(e)}")


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "models_loaded": len(loaded_models),
        "classes_loaded": len(class_names) if class_names else 0
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
