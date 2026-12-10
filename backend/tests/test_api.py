"""
API endpoint tests
"""
import pytest
import sys
from pathlib import Path
from io import BytesIO
from PIL import Image

# Add backend to path
backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))

from fastapi.testclient import TestClient
from api import app

client = TestClient(app)


def create_test_image(size=(160, 160), format='JPEG'):
    """Create a test image in memory"""
    img = Image.new('RGB', size, color='red')
    img_bytes = BytesIO()
    img.save(img_bytes, format=format)
    img_bytes.seek(0)
    return img_bytes


def create_corrupted_file():
    """Create a corrupted 'image' file"""
    return BytesIO(b"This is not an image")


def test_health_endpoint():
    """Test /health endpoint"""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert data["status"] == "healthy"
    assert "models_loaded" in data
    assert "classes_loaded" in data


def test_root_endpoint():
    """Test / root endpoint"""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "message" in data
    assert "endpoints" in data
    assert "predict" in data["endpoints"]
    assert "gradcam" in data["endpoints"]
    assert "compare" in data["endpoints"]


def test_models_endpoint():
    """Test /models endpoint"""
    response = client.get("/models")
    assert response.status_code == 200
    data = response.json()
    assert "models" in data
    assert "total_models" in data
    assert "available_count" in data
    assert len(data["models"]) == 5  # custom_cnn, vgg16, resnet101, densenet121, inception_v3
    
    # Check model structure
    for model in data["models"]:
        assert "name" in model
        assert "display_name" in model
        assert "available" in model


def test_predict_success():
    """Test /predict with valid image and trained model"""
    # This test requires a trained model
    # Check if any model is available
    models_response = client.get("/models")
    models_data = models_response.json()
    
    available_models = [m["name"] for m in models_data["models"] if m["available"]]
    
    if not available_models:
        pytest.skip("No trained models available")
    
    model_name = available_models[0]
    
    # Create test image
    img_bytes = create_test_image()
    
    response = client.post(
        f"/predict?model_name={model_name}",
        files={"file": ("test.jpg", img_bytes, "image/jpeg")}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["success"] == True
    assert "predicted_class" in data
    assert "confidence" in data
    assert "all_probabilities" in data
    assert data["model"] == model_name


def test_predict_untrained_model_409():
    """Test /predict with untrained model returns 409"""
    # Find an untrained model
    models_response = client.get("/models")
    models_data = models_response.json()
    
    untrained_models = [m["name"] for m in models_data["models"] if not m["available"]]
    
    if not untrained_models:
        pytest.skip("All models are trained")
    
    model_name = untrained_models[0]
    img_bytes = create_test_image()
    
    response = client.post(
        f"/predict?model_name={model_name}",
        files={"file": ("test.jpg", img_bytes, "image/jpeg")}
    )
    
    assert response.status_code == 409
    data = response.json()
    assert "detail" in data
    assert "error" in data["detail"]
    # Check for either old or new message format
    message = data["detail"]["message"]
    assert ("Model not trained" in message or "not been trained yet" in message)


def test_predict_corrupted_image_400():
    """Test /predict with corrupted image returns 400"""
    models_response = client.get("/models")
    models_data = models_response.json()
    
    available_models = [m["name"] for m in models_data["models"] if m["available"]]
    
    if not available_models:
        pytest.skip("No trained models available")
    
    model_name = available_models[0]
    corrupted_file = create_corrupted_file()
    
    response = client.post(
        f"/predict?model_name={model_name}",
        files={"file": ("test.jpg", corrupted_file, "image/jpeg")}
    )
    
    assert response.status_code == 400
    data = response.json()
    assert "Invalid or corrupted" in data["detail"]


def test_predict_large_file_413():
    """Test /predict with file >5MB returns 413"""
    models_response = client.get("/models")
    models_data = models_response.json()
    
    available_models = [m["name"] for m in models_data["models"] if m["available"]]
    
    if not available_models:
        pytest.skip("No trained models available")
    
    model_name = available_models[0]
    
    # Create a large file (6MB)
    large_data = b"x" * (6 * 1024 * 1024)
    large_file = BytesIO(large_data)
    
    response = client.post(
        f"/predict?model_name={model_name}",
        files={"file": ("test.jpg", large_file, "image/jpeg")}
    )
    
    assert response.status_code == 413
    data = response.json()
    assert "too large" in data["detail"].lower()


def test_gradcam_success():
    """Test /gradcam with valid image and trained model"""
    models_response = client.get("/models")
    models_data = models_response.json()
    
    available_models = [m["name"] for m in models_data["models"] if m["available"]]
    
    if not available_models:
        pytest.skip("No trained models available")
    
    model_name = available_models[0]
    img_bytes = create_test_image()
    
    response = client.post(
        f"/gradcam?model_name={model_name}",
        files={"file": ("test.jpg", img_bytes, "image/jpeg")}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["success"] == True
    assert "predicted_class" in data
    assert "confidence" in data
    # overlay_base64 might be None if Grad-CAM fails, but endpoint should still work
    assert "overlay_base64" in data


def test_gradcam_untrained_model_409():
    """Test /gradcam with untrained model returns 409"""
    models_response = client.get("/models")
    models_data = models_response.json()
    
    untrained_models = [m["name"] for m in models_data["models"] if not m["available"]]
    
    if not untrained_models:
        pytest.skip("All models are trained")
    
    model_name = untrained_models[0]
    img_bytes = create_test_image()
    
    response = client.post(
        f"/gradcam?model_name={model_name}",
        files={"file": ("test.jpg", img_bytes, "image/jpeg")}
    )
    
    assert response.status_code == 409


def test_compare_endpoint():
    """Test /compare endpoint"""
    response = client.get("/compare")
    
    # If no evaluation exists, should return 409
    # If evaluation exists, should return 200 with comparison data
    if response.status_code == 409:
        data = response.json()
        assert "detail" in data
        assert "error" in data["detail"]
    else:
        assert response.status_code == 200
        data = response.json()
        assert "models" in data
        assert "best_model" in data


def test_invalid_model_name():
    """Test with invalid model name"""
    img_bytes = create_test_image()
    
    response = client.post(
        "/predict?model_name=invalid_model",
        files={"file": ("test.jpg", img_bytes, "image/jpeg")}
    )
    
    assert response.status_code == 400
    data = response.json()
    assert "Invalid model name" in data["detail"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
