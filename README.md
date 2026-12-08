# Fruits Computer Vision Classification Project

**🎉 المشروع مُحدّث ومُحسّن! Code Quality: 88/100 ⭐⭐⭐⭐☆**

---

## 📖 للدليل الكامل الشامل

**اقرأ:** [`PROJECT_COMPLETE_GUIDE.md`](PROJECT_COMPLETE_GUIDE.md) - يحتوي على كل شيء!

**يتضمن:**

- ✅ جميع نتائج النماذج (ResNet101: 96.67%)
- ✅ جميع المشاكل المُصلحة
- ✅ جميع التحسينات المُطبقة
- ✅ دليل تحسين Custom CNN (60.93% → 72-78%)
- ✅ دليل التشغيل الكامل
- ✅ استكشاف الأخطاء
- ✅ دليل النشر في الإنتاج

---

# Fruits Computer Vision Classification Project (Original README)

This project is a computer vision study on the classification of nine fruit types using transfer learning with four architectures (VGG16, ResNet101, DenseNet121, and InceptionV3), integrated with a FastAPI backend and a React frontend.

## 1. Project Overview

The principal components of the project are as follows:

- **Backend:** A FastAPI service providing full support for exploratory data analysis (EDA) and prediction.
- **Frontend:** A user interface developed with React, TypeScript, and Tailwind CSS (Dark Mode).
- **Models:** Four transfer learning architectures.
- **Dataset:** 4,050 images distributed across nine fruit classes.
- **Classes:** Abiu, Acai, Acerola, Ackee, Ambarella, Apple, Apricot, Avocado, and Banana.

---

## 2. Quick Start

### 2.1 Prerequisites

The following are required:

- Python 3.8+
- Node.js 16+
- An activated virtual environment located in `backend/.venv`

### 2.2 Backend Setup

```powershell
# Activate the virtual environment
.\backend\.venv\Scripts\Activate.ps1

# Perform exploratory data analysis (first execution only)
python backend/scripts/eda.py

# Launch the FastAPI server
uvicorn backend.api:app --reload --host 0.0.0.0 --port 8000
```

Upon execution, the backend is accessible at http://localhost:8000, and the API documentation is available at http://localhost:8000/docs.

### 2.3 Frontend Setup

```powershell
# Open a new terminal
cd frontend

# Install dependencies (first execution only)
npm install

# Launch the development server
npm run dev
```

The frontend is accessible at http://localhost:5173.

### 2.4 Accessing the Application

Navigate to http://localhost:5173 in a web browser. The interface is organized into three tabs:

- **Live Classifier:** Permits the upload of images and returns the corresponding predictions.
- **EDA & Preprocessing:** Presents dataset statistics and visualizations.
- **Models Comparison:** Provides a comparison of all four model architectures.

---

## 3. Model Training

### 3.1 Training All Models

```powershell
# Activate the backend environment
.\backend\.venv\Scripts\Activate.ps1

# Train all four models (VGG16, ResNet101, DenseNet121, InceptionV3)
python backend/scripts/train_models.py
```

### 3.2 Training Parameters

| Parameter         | Value                                              |
| ----------------- | -------------------------------------------------- |
| Epochs            | 8 (with early stopping)                            |
| Batch Size        | 16                                                 |
| Image Size        | 160×160                                            |
| Data Split        | 80% training, 20% validation                       |
| Data Augmentation | RandomFlip, RandomRotation (20%), RandomZoom (20%) |

### 3.3 Expected Training Time (CPU)

| Model       | Expected Duration |
| ----------- | ----------------- |
| VGG16       | ~30-40 minutes    |
| ResNet101   | ~40-50 minutes    |
| DenseNet121 | ~20-30 minutes    |
| InceptionV3 | ~35-45 minutes    |

### 3.4 Model Persistence

Trained models are stored in the `backend/saved_models/` directory under the following filenames:

- `vgg16_best.keras`
- `resnet101_best.keras`
- `densenet121_best.keras`
- `inception_v3_best.keras`

---

## 4. Current Training Results

The following table summarizes the present training status of each model.

| Model           | Validation Accuracy | Training Accuracy | Training Time |
| --------------- | ------------------- | ----------------- | ------------- |
| **ResNet101**   | 93.33%              | 95.69%            | 41.0 min      |
| **DenseNet121** | 90.00%              | 89.28%            | 12.2 min      |
| VGG16           | Not trained         | -                 | -             |
| InceptionV3     | Not trained         | -                 | -             |

---

## 5. Project Structure

```
fruits-cv-project/
├── backend/
│   ├── .venv/                    # Python virtual environment
│   ├── api.py                    # FastAPI application
│   ├── config.py                 # Central configuration
│   ├── scripts/
│   │   ├── eda.py               # Exploratory data analysis
│   │   ├── preprocessing.py     # Data preprocessing utilities
│   │   ├── train_models.py      # Training script for all models
│   │   └── evaluate_models.py   # Model evaluation script
│   ├── saved_models/            # Trained model files (.keras)
│   ├── eda_output/              # EDA visualizations and summaries
│   └── .env.example             # Environment variables template
├── frontend/
│   ├── src/
│   │   ├── api.ts               # Centralized API client
│   │   ├── App.tsx              # Main application component
│   │   ├── components/
│   │   │   ├── LiveClassifier.tsx      # Prediction interface
│   │   │   ├── EDASection.tsx          # Dataset visualization
│   │   │   └── ModelsComparison.tsx    # Model comparison
│   │   └── index.css            # Tailwind styles
│   ├── .env.example             # Frontend environment template
│   └── package.json             # Node dependencies
├── data/                         # Dataset (train/val/test)
│   ├── train/                   # Training images by class
│   ├── validation/              # Validation images by class
│   └── test/                    # Test images by class
└── README.md                     # This document
```

---

## 6. API Endpoints

### 6.1 GET /

The root endpoint, which returns information about the API.

### 6.2 GET /health

The health check endpoint.

### 6.3 GET /eda

Returns the EDA summary, including dataset statistics and links to visualizations.

### 6.4 GET /models

Returns the list of available models together with their training metrics.

### 6.5 POST /predict

Predicts the fruit class of an uploaded image.

**Parameters:**

- `file`: Image file (multipart/form-data)
- `model_name`: The model to be used (`vgg16`, `resnet101`, `densenet121`, `inception_v3`)

**Response:**

```json
{
  "success": true,
  "model": "resnet101",
  "predicted_class": "apple",
  "confidence": 0.9823,
  "all_probabilities": {
    "apple": 0.9823,
    "banana": 0.0145,
    ...
  }
}
```

**Error Responses:**

| Status Code | Description                  |
| ----------- | ---------------------------- |
| `400`       | Invalid image or model name  |
| `409`       | Model not yet trained        |
| `413`       | File too large (maximum 5MB) |

---

## 7. Development

### 7.1 Backend Development

```powershell
# Run with automatic reloading
uvicorn backend.api:app --reload

# Execute tests (if available)
pytest backend/tests/

# Perform type checking
mypy backend/
```

### 7.2 Frontend Development

```powershell
cd frontend

# Development server with Hot Module Replacement (HMR)
npm run dev

# Type checking
npm run lint

# Build for production
npm run build

# Preview the production build
npm run preview
```

---

## 8. Configuration

### 8.1 Backend Environment Variables

Create the file `backend/.env` with the following content:

```
CORS_ORIGINS=http://localhost:5173,http://localhost:3000
```

### 8.2 Frontend Environment Variables

Create the file `frontend/.env` with the following content:

```
VITE_API_URL=http://localhost:8000
```

---

## 9. Model Architectures

### 9.1 VGG16

- **Layers:** 16 deep convolutional layers
- **Parameters:** ~138M
- **Year:** 2014

### 9.2 ResNet101

- **Layers:** 101 layers with residual connections
- **Parameters:** ~45M
- **Year:** 2015
- **Status:** Trained (93.33% accuracy)

### 9.3 DenseNet121

- **Layers:** 121 layers with dense connections
- **Parameters:** ~8M
- **Year:** 2016
- **Status:** Trained (90.00% accuracy)

### 9.4 InceptionV3

- **Layers:** 48 layers with inception modules
- **Parameters:** ~24M
- **Year:** 2015

---

## 10. Maintenance

### 10.1 Removal of Build Artifacts

```powershell
# Frontend
cd frontend
rm -r dist/ node_modules/.vite

# Backend
rm -r backend/__pycache__ backend/**/__pycache__
```

### 10.2 Dependency Updates

```powershell
# Frontend
cd frontend
npm update

# Backend (activate the virtual environment first)
pip list --outdated
pip install --upgrade <package>
```

---

## 11. Troubleshooting

### 11.1 Backend Fails to Start

- Ensure that the virtual environment is activated.
- Verify the Python version using `python --version` (version 3.8+ is required).
- Verify the TensorFlow installation using `python -c "import tensorflow as tf; print(tf.__version__)"`.

### 11.2 Frontend Displays a Blank Page

- Inspect the browser console for errors (F12).
- Verify that the backend is running on port 8000.
- Clear the browser cache and reload the page.

### 11.3 Model Prediction Failure

- Ensure that the model has been trained (inspect `backend/saved_models/`).
- Verify the image format (JPEG or PNG).
- Check the file size (maximum 5MB).
- Consult the backend logs for detailed error information.

### 11.4 CORS Errors

- Check the `CORS_ORIGINS` variable in `backend/.env`.
- Verify that the frontend URL matches an allowed origin.
- Restart the backend after modifying the `.env` file.

---

## 12. License

This project is intended for educational purposes.

## 13. Author

Mahmoud Shaheen

---

## 14. Acknowledgments

The author acknowledges:

- The TensorFlow team for providing pre-trained models.
- FastAPI for its excellent framework.
- The React and Vite teams for their modern frontend tools.
