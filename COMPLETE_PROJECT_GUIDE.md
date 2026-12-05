# 🍎 Fruits CV Classification Project - Complete Guide

مشروع كامل لتصنيف 9 أنواع من الفواكه باستخدام Transfer Learning مع 4 معماريات (VGG16, ResNet101, DenseNet121, InceptionV3)

## 📁 هيكل المشروع النهائي

```
fruits-cv-project/
├── backend/
│   ├── .venv/                     # البيئة الافتراضية
│   ├── eda_output/                # مخرجات EDA
│   │   ├── eda_summary.json
│   │   ├── class_distribution.png
│   │   └── sample_grid.png
│   ├── saved_models/              # النماذج المدربة
│   │   ├── classes.json
│   │   ├── models_comparison.json
│   │   └── *_best.keras
│   ├── scripts/
│   │   ├── __init__.py
│   │   ├── eda.py                # EDA و الإحصائيات
│   │   ├── preprocessing.py       # Data preprocessing موحد
│   │   ├── train_models.py       # تدريب النماذج
│   │   └── evaluate_models.py    # تقييم النماذج
│   ├── config.py                  # الإعدادات المركزية
│   ├── api.py                     # FastAPI backend
│   └── requirements.txt
│
├── data/                          # البيانات
│   ├── train/
│   ├── val/
│   └── test/
│
├── frontend/                      # React + TypeScript + Tailwind
│   ├── src/
│   │   ├── components/
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── public/
│   ├── package.json
│   └── tailwind.config.js
│
└── README.md
```

---

## ✅ ما تم إنجازه

### 1️⃣ Backend - EDA & Preprocessing

#### ✅ config.py
- مسارات موحدة باستخدام pathlib
- الثوابت: IMG_SIZE=(160,160), BATCH_SIZE=16, SEED=42
- دعم 9 فئات من الفواكه

#### ✅ scripts/eda.py
**المميزات:**
- فحص سلامة جميع الصور
- حساب عدد الصور في كل فئة
- تحليل أبعاد الصور الأكثر شيوعاً
- تحليل أنماط الألوان (RGB/RGBA)
- حفظ تقرير JSON شامل
- رسم توزيع الفئات (class_distribution.png)
- رسم عينات من كل فئة (sample_grid.png)

**كيفية التشغيل:**
```powershell
python backend/scripts/eda.py
```

**النتائج:**
- إجمالي الصور: 4,050 صورة
- Train: 3,600 | Val: 450 | Test: 0 (سنستخدم train/val split)
- أبعاد شائعة: 390x260, 300x300, 225x225
- جميع الصور RGB ماعدا صورة واحدة

#### ✅ scripts/preprocessing.py
**المميزات:**
- دالة موحدة `image_dataset_from_directory`
- دعم Data Augmentation: RandomFlip, RandomRotation, RandomZoom
- تقسيم 80% تدريب / 20% تحقق تلقائي
- دعم preprocessing خاص بكل model (VGG16, ResNet, etc.)
- حفظ classes.json تلقائياً
- تحسين الأداء مع prefetch

**الاستخدام:**
```python
from preprocessing import load_train_val_datasets

train_ds, val_ds = load_train_val_datasets(
    model_name='vgg16',
    use_augmentation=True
)
```

### 2️⃣ Backend - FastAPI

#### ✅ api.py
**Endpoints المتاحة:**

**1. GET /**
```json
{
  "message": "Fruits CV API",
  "version": "2.0.0",
  "endpoints": {...}
}
```

**2. GET /eda**
يعيد:
- إحصائيات Dataset الكاملة
- توزيع الفئات
- روابط الرسوم البيانية
- معلومات Preprocessing والـ Augmentation

```json
{
  "target_classes": ["abiu", "acai", ...],
  "num_classes": 9,
  "train": {...},
  "validation": {...},
  "visualizations": {
    "class_distribution": "/eda-files/class_distribution.png",
    "sample_grid": "/eda-files/sample_grid.png"
  },
  "preprocessing": {
    "target_size": [160, 160],
    "augmentation": {...}
  }
}
```

**3. GET /models**
يعيد قائمة النماذج مع:
- حالة توفر كل نموذج (trained/not trained)
- معلومات المعمارية (عدد الطبقات، المعاملات، السنة)
- نتائج المقارنة إن وُجدت
- أسماء الفئات

```json
{
  "models": [
    {
      "name": "vgg16",
      "display_name": "Vgg16",
      "available": true,
      "architecture": {
        "layers": 16,
        "params": "~138M",
        "year": 2014
      }
    },
    ...
  ],
  "num_classes": 9,
  "classes": ["abiu", "acai", ...]
}
```

**4. POST /predict**
يستقبل:
- `file`: صورة (jpg/png)
- `model_name`: اسم النموذج

يعيد:
```json
{
  "success": true,
  "model_trained": true,
  "model_used": "vgg16",
  "predicted_class": "apple",
  "confidence": 0.9876,
  "confidence_percentage": "98.76%",
  "top_5_predictions": {...},
  "preprocessing_steps": [
    "Original image: 1024x768 (RGB)",
    "Converted to RGB",
    "Resized to 160x160",
    "Applied VGG16-specific normalization",
    "Added batch dimension for model input"
  ],
  "original_image_size": "1024x768",
  "processed_image_size": "160x160"
}
```

**إذا لم يكن النموذج مدرباً:**
```json
{
  "success": false,
  "model_trained": false,
  "message": "Model 'vgg16' has not been trained yet...",
  "available_models": [...]
}
```

**5. GET /health**
فحص صحة API

**6. Static Files**
الوصول للرسوم البيانية:
- `/eda-files/class_distribution.png`
- `/eda-files/sample_grid.png`

### 3️⃣ Frontend - React + TypeScript + Tailwind

#### ✅ تم إنشاء:
- مشروع Vite + React + TypeScript
- تثبيت Tailwind CSS
- تثبيت lucide-react للأيقونات
- هيكل أساسي مع 3 تبويبات

#### المكونات المطلوبة (تحتاج إكمال):
1. **LiveClassifier** - رفع الصور والتنبؤ
2. **EDASection** - عرض إحصائيات وRسوم بيانية
3. **ModelsComparison** - مقارنة النماذج

---

## 🚀 أوامر التشغيل

### Backend

#### 1. تفعيل البيئة الافتراضية
```powershell
.\backend\.venv\Scripts\Activate.ps1
```

#### 2. تشغيل EDA (ضروري أولاً)
```powershell
python backend/scripts/eda.py
```

#### 3. تشغيل FastAPI
```powershell
uvicorn backend.api:app --reload --host 0.0.0.0 --port 8000
```

**أو باستخدام السكريبت السريع:**
```powershell
.\run.ps1 api
```

**الوصول:**
- API: http://localhost:8000
- API Docs: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

#### 4. تدريب النماذج (بعد EDA)
```powershell
python backend/scripts/train_models.py
```

#### 5. تقييم النماذج
```powershell
python backend/scripts/evaluate_models.py
```

### Frontend

#### 1. الدخول لمجلد frontend
```powershell
cd frontend
```

#### 2. تشغيل Development Server
```powershell
npm run dev
```

**الوصول:**
- Frontend: http://localhost:5173

---

## 🧪 اختبار API

### باستخدام PowerShell

#### اختبار Root
```powershell
Invoke-RestMethod -Uri "http://localhost:8000/" -Method Get
```

#### اختبار EDA
```powershell
Invoke-RestMethod -Uri "http://localhost:8000/eda" -Method Get | ConvertTo-Json -Depth 5
```

#### اختبار Models
```powershell
Invoke-RestMethod -Uri "http://localhost:8000/models" -Method Get | ConvertTo-Json -Depth 3
```

#### اختبار Prediction
```powershell
$imagePath = "path/to/fruit/image.jpg"
curl -X POST "http://localhost:8000/predict?model_name=vgg16" `
  -F "file=@$imagePath"
```

---

## 📊 نتائج EDA الفعلية

### الإحصائيات
- **إجمالي الصور:** 4,050
- **عدد الفئات:** 9
- **التقسيم:**
  - Train: 3,600 صورة (400 لكل فئة)
  - Validation: 450 صورة (50 لكل فئة)

### الفئات التسع
1. **abiu** - أبيو
2. **acai** - أساي
3. **acerola** - أسيرولا
4. **ackee** - أكي
5. **ambarella** - أمباريلا
6. **apple** - تفاح
7. **apricot** - مشمش
8. **avocado** - أفوكادو
9. **banana** - موز

### أبعاد الصور الشائعة
- 390x260: 237 صورة
- 300x300: 122 صورة
- 225x225: 109 صورة
- 120x120: 96 صورة
- 275x183: 78 صورة

### أنماط الألوان
- RGB: 4,049 صورة
- P (Palette): 1 صورة

---

## 🔧 Preprocessing Pipeline

### للتدريب
1. تحميل الصور من مجلد train
2. تقسيم 80/20 (train/val)
3. Resize إلى 160x160
4. Data Augmentation على التدريب فقط:
   - RandomFlip (horizontal)
   - RandomRotation (20%)
   - RandomZoom (20%)
5. Model-specific preprocessing (VGG16, ResNet, etc.)
6. Batch size: 16

### للتنبؤ
1. تحميل الصورة
2. تحويل إلى RGB
3. Resize إلى 160x160
4. Model-specific preprocessing
5. Add batch dimension
6. Predict

---

## 📝 الخطوات التالية

### للإكمال:

#### Frontend Components (محتاجة كود كامل):

**1. LiveClassifier Component**
- منطقة Drag & Drop لرفع الصورة
- معاينة الصورة
- اختيار النموذج (dropdown)
- عرض خطوات Preprocessing
- عرض النتيجة:
  - الفئة المتوقعة
  - نسبة الثقة (progress bar)
  - Top 5 predictions
- معالجة حالة "model not trained"

**2. EDASection Component**
- عرض إحصائيات من `/eda` endpoint
- عرض الرسوم البيانية:
  - Class distribution
  - Sample grid
- جدول بالإحصائيات
- شرح Preprocessing steps
- شرح Augmentation techniques

**3. ModelsComparison Component**
- جدول مقارنة النماذج
- بطاقات لكل نموذج:
  - الاسم
  - المعمارية
  - عدد المعاملات
  - الدقة (إن توفرت)
  - وقت التدريب
  - حالة التوفر
- رسم بياني للمقارنة

### التدريب:
1. تشغيل `train_models.py` لتدريب النماذج الأربعة
2. تشغيل `evaluate_models.py` للتقييم
3. سيتم حفظ النتائج تلقائياً

### التحسينات المقترحة:
- إضافة loading states في Frontend
- إضافة error boundaries
- إضافة image preview قبل الرفع
- إضافة drag & drop للصور
- إضافة animations
- إضافة toast notifications
- Responsive design للموبايل
- Dark/Light mode toggle
- إضافة webcam support للتصوير المباشر

---

## 🎯 الملخص

### ✅ تم إنجازه بنجاح:

1. **Backend Config & Structure** ✅
   - config.py مع جميع الثوابت
   - هيكل مجلدات منظم

2. **EDA Complete** ✅
   - فحص شامل للبيانات
   - تقرير JSON
   - رسوم بيانية (2)
   - إحصائيات تفصيلية

3. **Preprocessing Module** ✅
   - دوال موحدة
   - Data Augmentation
   - Model-specific preprocessing
   - train/val split تلقائي

4. **FastAPI Complete** ✅
   - 6 endpoints كاملة
   - دعم EDA data
   - دعم التنبؤ مع preprocessing
   - معالجة حالات الخطأ
   - CORS enabled
   - Static files للرسوم

5. **Frontend Structure** ✅
   - React + TypeScript + Vite
   - Tailwind CSS
   - lucide-react icons
   - هيكل الت بويبات

### ⏳ يحتاج إكمال:

1. **Frontend Components** (3 مكونات)
   - LiveClassifier
   - EDASection
   - ModelsComparison

2. **Model Training** (وقت التنفيذ: 60-90 دقيقة)
   - تدريب النماذج الأربعة
   - التقييم والمقارنة

---

## 📞 للمساعدة

### تشغيل Backend:
```powershell
# Terminal 1
.\backend\.venv\Scripts\Activate.ps1
uvicorn backend.api:app --reload --host 0.0.0.0 --port 8000
```

### تشغيل Frontend:
```powershell
# Terminal 2
cd frontend
npm run dev
```

### تشغيل EDA:
```powershell
python backend/scripts/eda.py
```

---

## 🔗 الروابط السريعة

- **API Backend:** http://localhost:8000
- **API Docs:** http://localhost:8000/docs
- **Frontend:** http://localhost:5173
- **EDA Summary:** `backend/eda_output/eda_summary.json`
- **Class Distribution:** http://localhost:8000/eda-files/class_distribution.png
- **Sample Grid:** http://localhost:8000/eda-files/sample_grid.png

---

تم إنجاز الجزء الأكبر من المشروع! Backend كامل والبنية التحتية جاهزة. يبقى فقط إكمال مكونات Frontend الثلاثة وتدريب النماذج. 🎉
