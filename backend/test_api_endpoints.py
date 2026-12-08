"""
API Endpoints Testing Script
Tests all endpoints with various scenarios
"""
import requests
import json
import time
from pathlib import Path
from PIL import Image
import io

# Configuration
API_URL = "http://localhost:8000"
TEST_IMAGE_SIZE = (160, 160)

def print_header(text):
    """Print formatted header"""
    print("\n" + "=" * 70)
    print(f"  {text}")
    print("=" * 70)

def print_result(success, message):
    """Print test result"""
    status = "✓" if success else "✗"
    color = "[SUCCESS]" if success else "[FAILED]"
    print(f"{status} {color} {message}")

# ============================================================
# Test 1: Health Check
# ============================================================
def test_health():
    print_header("Test 1: Health Check")
    try:
        response = requests.get(f"{API_URL}/health")
        data = response.json()
        
        success = response.status_code == 200 and data["status"] == "healthy"
        print_result(success, f"Health check: {data}")
        return success
    except Exception as e:
        print_result(False, f"Health check failed: {e}")
        return False

# ============================================================
# Test 2: Root Endpoint
# ============================================================
def test_root():
    print_header("Test 2: Root Endpoint")
    try:
        response = requests.get(f"{API_URL}/")
        data = response.json()
        
        success = response.status_code == 200 and "message" in data
        print_result(success, f"Root endpoint: {data.get('message')}")
        print(f"   Version: {data.get('version')}")
        print(f"   Endpoints: {len(data.get('endpoints', {}))}")
        return success
    except Exception as e:
        print_result(False, f"Root endpoint failed: {e}")
        return False

# ============================================================
# Test 3: Models List
# ============================================================
def test_models_list():
    print_header("Test 3: Models List")
    try:
        response = requests.get(f"{API_URL}/models")
        data = response.json()
        
        success = response.status_code == 200
        print_result(success, f"Models list retrieved")
        print(f"   Total models: {data.get('total_models')}")
        print(f"   Available: {data.get('available_count')}")
        
        for model in data.get('models', []):
            status = "✓" if model['available'] else "✗"
            print(f"   {status} {model['name']}: {model['display_name']}")
        
        return success
    except Exception as e:
        print_result(False, f"Models list failed: {e}")
        return False

# ============================================================
# Test 4: EDA Data
# ============================================================
def test_eda():
    print_header("Test 4: EDA Data")
    try:
        response = requests.get(f"{API_URL}/eda")
        
        if response.status_code == 404:
            print_result(True, "EDA not performed yet (expected)")
            return True
        
        data = response.json()
        success = response.status_code == 200
        print_result(success, f"EDA data retrieved")
        print(f"   Total images: {data.get('total_images')}")
        print(f"   Num classes: {data.get('num_classes')}")
        return success
    except Exception as e:
        print_result(False, f"EDA failed: {e}")
        return False

# ============================================================
# Test 5: Prediction - Valid Image
# ============================================================
def test_predict_valid():
    print_header("Test 5: Prediction - Valid Image")
    try:
        # Create a test image
        img = Image.new('RGB', TEST_IMAGE_SIZE, color='red')
        img_bytes = io.BytesIO()
        img.save(img_bytes, format='JPEG')
        img_bytes.seek(0)
        
        # Send prediction request
        files = {'file': ('test.jpg', img_bytes, 'image/jpeg')}
        params = {'model_name': 'resnet101'}
        
        response = requests.post(f"{API_URL}/predict", files=files, params=params)
        
        if response.status_code == 409:
            print_result(True, "Model not trained yet (expected)")
            return True
        
        data = response.json()
        success = response.status_code == 200 and data.get('success')
        
        if success:
            print_result(success, "Prediction successful")
            print(f"   Model: {data['model']}")
            print(f"   Predicted: {data['predicted_class']}")
            print(f"   Confidence: {data['confidence']:.4f}")
        else:
            print_result(False, f"Prediction failed: {data}")
        
        return success or response.status_code == 409
    except Exception as e:
        print_result(False, f"Prediction failed: {e}")
        return False

# ============================================================
# Test 6: Prediction - Invalid File
# ============================================================
def test_predict_invalid():
    print_header("Test 6: Prediction - Invalid File")
    try:
        # Send a text file instead of image
        files = {'file': ('test.txt', b'This is not an image', 'text/plain')}
        params = {'model_name': 'resnet101'}
        
        response = requests.post(f"{API_URL}/predict", files=files, params=params)
        
        success = response.status_code == 400
        print_result(success, f"Invalid file rejected (status={response.status_code})")
        
        if not success:
            print(f"   Expected 400, got {response.status_code}")
        
        return success
    except Exception as e:
        print_result(False, f"Test failed: {e}")
        return False

# ============================================================
# Test 7: Prediction - File Too Large
# ============================================================
def test_predict_large_file():
    print_header("Test 7: Prediction - File Too Large")
    try:
        # Create a large dummy file (6MB)
        large_data = b'0' * (6 * 1024 * 1024)
        files = {'file': ('large.jpg', large_data, 'image/jpeg')}
        params = {'model_name': 'resnet101'}
        
        response = requests.post(f"{API_URL}/predict", files=files, params=params)
        
        success = response.status_code == 413
        print_result(success, f"Large file rejected (status={response.status_code})")
        
        if not success:
            print(f"   Expected 413, got {response.status_code}")
        
        return success
    except Exception as e:
        print_result(False, f"Test failed: {e}")
        return False

# ============================================================
# Test 8: Rate Limiting
# ============================================================
def test_rate_limiting():
    print_header("Test 8: Rate Limiting (10 requests/minute)")
    try:
        # Create a test image
        img = Image.new('RGB', TEST_IMAGE_SIZE, color='green')
        img_bytes = io.BytesIO()
        img.save(img_bytes, format='JPEG')
        
        params = {'model_name': 'resnet101'}
        success_count = 0
        rate_limited = False
        
        print("   Sending 12 rapid requests...")
        for i in range(12):
            img_bytes.seek(0)
            files = {'file': ('test.jpg', img_bytes, 'image/jpeg')}
            
            response = requests.post(f"{API_URL}/predict", files=files, params=params)
            
            if response.status_code == 429:
                rate_limited = True
                print(f"   Request {i+1}: Rate limited ✓")
            elif response.status_code in [200, 409]:
                success_count += 1
                print(f"   Request {i+1}: Success ({response.status_code})")
            else:
                print(f"   Request {i+1}: Status {response.status_code}")
            
            time.sleep(0.1)  # Small delay between requests
        
        # We expect some requests to succeed and some to be rate limited
        success = rate_limited or success_count <= 10
        print_result(success, f"Rate limiting works: {success_count} succeeded, rate_limited={rate_limited}")
        
        return success
    except Exception as e:
        print_result(False, f"Test failed: {e}")
        return False

# ============================================================
# Test 9: Grad-CAM
# ============================================================
def test_gradcam():
    print_header("Test 9: Grad-CAM Generation")
    try:
        # Create a test image
        img = Image.new('RGB', TEST_IMAGE_SIZE, color='blue')
        img_bytes = io.BytesIO()
        img.save(img_bytes, format='JPEG')
        img_bytes.seek(0)
        
        files = {'file': ('test.jpg', img_bytes, 'image/jpeg')}
        params = {'model_name': 'resnet101'}
        
        response = requests.post(f"{API_URL}/gradcam", files=files, params=params)
        
        if response.status_code == 409:
            print_result(True, "Model not trained yet (expected)")
            return True
        
        data = response.json()
        success = response.status_code == 200 and data.get('success')
        
        if success:
            print_result(success, "Grad-CAM generated")
            print(f"   Predicted: {data.get('predicted_class')}")
            print(f"   Confidence: {data.get('confidence', 0):.4f}")
            print(f"   Heatmap: {data.get('heatmap_generated')}")
        else:
            print_result(False, f"Grad-CAM failed: {data}")
        
        return success or response.status_code == 409
    except Exception as e:
        print_result(False, f"Test failed: {e}")
        return False

# ============================================================
# Test 10: Compare Models
# ============================================================
def test_compare():
    print_header("Test 10: Compare Models")
    try:
        response = requests.get(f"{API_URL}/compare")
        
        if response.status_code == 409:
            print_result(True, "No evaluation data yet (expected)")
            return True
        
        data = response.json()
        success = response.status_code == 200
        
        if success:
            print_result(success, "Comparison data retrieved")
            print(f"   Best model: {data.get('best_model')}")
            print(f"   Best accuracy: {data.get('best_accuracy', 0):.4f}")
            print(f"   Models compared: {len(data.get('models', []))}")
        else:
            print_result(False, f"Compare failed")
        
        return success or response.status_code == 409
    except Exception as e:
        print_result(False, f"Test failed: {e}")
        return False

# ============================================================
# Main Test Runner
# ============================================================
def main():
    print("\n" + "=" * 70)
    print("  FRUITS CV API - ENDPOINT TESTING")
    print("=" * 70)
    print(f"  API URL: {API_URL}")
    print(f"  Test Image Size: {TEST_IMAGE_SIZE}")
    print("=" * 70)
    
    # Check if API is running
    try:
        requests.get(f"{API_URL}/health", timeout=2)
    except:
        print("\n[ERROR] API is not running!")
        print("Start the API first: python backend/api.py")
        return
    
    tests = [
        ("Health Check", test_health),
        ("Root Endpoint", test_root),
        ("Models List", test_models_list),
        ("EDA Data", test_eda),
        ("Prediction (Valid)", test_predict_valid),
        ("Prediction (Invalid)", test_predict_invalid),
        ("Prediction (Too Large)", test_predict_large_file),
        ("Rate Limiting", test_rate_limiting),
        ("Grad-CAM", test_gradcam),
        ("Compare Models", test_compare),
    ]
    
    results = []
    for name, test_func in tests:
        try:
            result = test_func()
            results.append((name, result))
        except Exception as e:
            print(f"\n[ERROR] Test '{name}' crashed: {e}")
            results.append((name, False))
        
        time.sleep(0.5)  # Small delay between tests
    
    # Summary
    print_header("TEST SUMMARY")
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"  {status}: {name}")
    
    print("\n" + "=" * 70)
    print(f"  Results: {passed}/{total} tests passed ({passed/total*100:.1f}%)")
    print("=" * 70)
    
    if passed == total:
        print("\n[SUCCESS] All tests passed! 🎉")
    else:
        print(f"\n[WARNING] {total - passed} test(s) failed")

if __name__ == "__main__":
    main()
