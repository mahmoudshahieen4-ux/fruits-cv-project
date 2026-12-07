# 🍎 Fruits CV Classification Project

Computer Vision project for classifying 9 fruit types using Transfer Learning with 4 architectures (VGG16, ResNet101, DenseNet121, InceptionV3) + FastAPI Backend + React Frontend.

## 🎯 Project Overview

- **Backend:** FastAPI with full EDA and prediction support
- **Frontend:** React + TypeScript + Tailwind CSS (Dark Mode)
- **Models:** 4 Transfer Learning architectures
- **Dataset:** 4,050 images across 9 fruit classes
- **Classes:** Abiu, Acai, Acerola, Ackee, Ambarella, Apple, Apricot, Avocado, Banana

---

## 🚀 Quick Start

### Prerequisites

- Python 3.8+
- Node.js 16+
- Virtual environment activated in `backend/.venv`

### 1. Setup Backend

```powershell
# Activate virtual environment
.\backend\.venv\Scripts\Activate.ps1

# Run EDA (first time only)
python backend/scripts/eda.py

# Start FastAPI server
uvicorn backend.api:app --reload --host 0.0.0.0 --port 8000
```

The backend will be available at http://localhost:8000
API documentation at http://localhost:8000/docs

### 2. Setup Frontend

```powershell
# In a new terminal
cd frontend

# Install dependencies (first time only)
npm install

# Start dev server
npm run dev
```

The frontend will be available at http://localhost:5173

### 3. Open in Browser

Navigate to http://localhost:5173 and use the three tabs:

- **Live Classifier** - Upload images and get predictions
- **EDA & Preprocessing** - View dataset statistics and visualizations
- **Models Comparison** - Compare all 4 model architectures

---

## 🧪 Training Models

### Train All Models

```powershell
# Activate backend environment
.\backend\.venv\Scripts\Activate.ps1

# Train all 4 models (VGG16, ResNet101, DenseNet121, InceptionV3)
python backend/scripts/train_models.py
```

Training parameters:

- **Epochs:** 8 (with early stopping)
- **Batch Size:** 16
- **Image Size:** 160×160
- **Data Split:** 80% train, 20% validation
- **Data Augmentation:** RandomFlip, RandomRotation(20%), RandomZoom(20%)

Expected training time (CPU):

- VGG16: ~30-40 minutes
- ResNet101: ~40-50 minutes
- DenseNet121: ~20-30 minutes
- InceptionV3: ~35-45 minutes

Trained models are saved in `backend/saved_models/`:

- `vgg16_best.keras`
- `resnet101_best.keras`
- `densenet121_best.keras`
- `inception_v3_best.keras`

---

## 📊 Currently Trained Models

| Model           | Val Accuracy | Train Accuracy | Training Time |
| --------------- | ------------ | -------------- | ------------- |
| **ResNet101**   | 93.33%       | 95.69%         | 41.0 min      |
| **DenseNet121** | 90.00%       | 89.28%         | 12.2 min      |
| VGG16           | Not trained  | -              | -             |
| InceptionV3     | Not trained  | -              | -             |

---

## 🗂️ Project Structure

```
fruits-cv-project/
├── backend/
│   ├── .venv/                    # Python virtual environment
│   ├── api.py                    # FastAPI application
│   ├── config.py                 # Central configuration
│   ├── scripts/
│   │   ├── eda.py               # Exploratory Data Analysis
│   │   ├── preprocessing.py     # Data preprocessing utilities
│   │   ├── train_models.py      # Training script for all models
│   │   └── evaluate_models.py   # Model evaluation script
│   ├── saved_models/            # Trained model files (.keras)
│   ├── eda_output/              # EDA visualizations and summaries
│   └── .env.example             # Environment variables template
├── frontend/
│   ├── src/
│   │   ├── api.ts               # Centralized API client
│   │   ├── App.tsx              # Main app component
│   │   ├── components/
│   │   │   ├── LiveClassifier.tsx      # Prediction interface
│   │   │   ├── EDASection.tsx          # Dataset visualization
│   │   │   └── ModelsComparison.tsx    # Model comparison
│   │   └── index.css            # Tailwind styles
│   ├── .env.example             # Frontend env template
│   └── package.json             # Node dependencies
├── data/                         # Dataset (train/val/test)
│   ├── train/                   # Training images by class
│   ├── validation/              # Validation images by class
│   └── test/                    # Test images by class
└── README.md                     # This file
```

---

## 🔌 API Endpoints

### GET /

Root endpoint with API information

### GET /health

Health check endpoint

### GET /eda

Get EDA summary with dataset statistics and visualization links

### GET /models

Get list of available models with training metrics

### POST /predict

Predict fruit class from uploaded image

**Parameters:**

- `file`: Image file (multipart/form-data)
- `model_name`: Model to use (vgg16, resnet101, densenet121, inception_v3)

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

- `400`: Invalid image or model name
- `409`: Model not trained yet
- `413`: File too large (max 5MB)

---

## 🛠️ Development

### Backend Development

```powershell
# Run with auto-reload
uvicorn backend.api:app --reload

# Run tests (if available)
pytest backend/tests/

# Type check
mypy backend/
```

### Frontend Development

```powershell
cd frontend

# Dev server with HMR
npm run dev

# Type check
npm run lint

# Build for production
npm run build

# Preview production build
npm run preview
```

---

## 🔧 Configuration

### Backend Environment Variables

Create `backend/.env`:

```
CORS_ORIGINS=http://localhost:5173,http://localhost:3000
```

### Frontend Environment Variables

Create `frontend/.env`:

```
VITE_API_URL=http://localhost:8000
```

---

## 📈 Model Architectures

### VGG16

- **Layers:** 16 deep convolutional layers
- **Parameters:** ~138M
- **Year:** 2014

### ResNet101

- **Layers:** 101 layers with residual connections
- **Parameters:** ~45M
- **Year:** 2015
- **Status:** ✅ Trained (93.33% accuracy)

### DenseNet121

- **Layers:** 121 layers with dense connections
- **Parameters:** ~8M
- **Year:** 2016
- **Status:** ✅ Trained (90.00% accuracy)

### InceptionV3

- **Layers:** 48 layers with inception modules
- **Parameters:** ~24M
- **Year:** 2015

---

## 🧹 Maintenance

### Clean build artifacts

```powershell
# Frontend
cd frontend
rm -r dist/ node_modules/.vite

# Backend
rm -r backend/__pycache__ backend/**/__pycache__
```

### Update dependencies

```powershell
# Frontend
cd frontend
npm update

# Backend (activate venv first)
pip list --outdated
pip install --upgrade <package>
```

---

## 🐛 Troubleshooting

### Backend won't start

- Ensure virtual environment is activated
- Check Python version: `python --version` (requires 3.8+)
- Verify TensorFlow installation: `python -c "import tensorflow as tf; print(tf.__version__)"`

### Frontend shows blank page

- Check console for errors (F12)
- Verify backend is running on port 8000
- Clear browser cache and reload

### Model prediction fails

- Ensure the model is trained (check `backend/saved_models/`)
- Verify image format (JPEG, PNG)
- Check file size (max 5MB)
- Confirm backend logs for detailed error

### CORS errors

- Check `CORS_ORIGINS` in backend/.env
- Verify frontend URL matches allowed origin
- Restart backend after changing .env

---

## 📝 License

This project is for educational purposes.

## 👤 Author

Mahmoud Shaheen

---

## 🎉 Acknowledgments

- TensorFlow team for pre-trained models
- FastAPI for the excellent framework
- React and Vite teams for modern frontend tools
