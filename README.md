# 🍎 Fruits CV Classification Project

مشروع كامل لتصنيف 9 أنواع من الفواكه باستخدام Transfer Learning مع 4 معماريات (VGG16, ResNet101, DenseNet121, InceptionV3) + FastAPI Backend + React Frontend

## ✨ المميزات

- **Backend:** FastAPI مع دعم كامل للـ EDA والتنبؤ
- **Frontend:** React + TypeScript + Tailwind CSS (Dark Mode)
- **Models:** 4 معماريات Transfer Learning
- **Data:** 4,050 صورة موزعة على 9 فئات من الفواكه

---

## 🚀 Quick Start (3 خطوات)

### 1️⃣ Backend + EDA

```powershell
# تفعيل البيئة الافتراضية
.\backend\.venv\Scripts\Activate.ps1

# تشغيل EDA (أول مرة فقط)
python backend/scripts/eda.py

# تشغيل FastAPI
uvicorn backend.api:app --reload --host 0.0.0.0 --port 8000
```

### 2️⃣ Frontend

```powershell
# في terminal جديد
cd frontend
npm run dev
```

### 3️⃣ افتح المتصفح

- **Frontend:** http://localhost:5173
- **API Docs:** http://localhost:8000/docs
- **Backend:** http://localhost:8000

---

## 📊 ما تم إنجازه

### ✅ Backend (كامل 100%)

1. **config.py** - الإعدادات المركزية
2. **scripts/eda.py** - EDA كامل مع رسوم بيانية
3. **scripts/preprocessing.py** - Data preprocessing موحد
4. **api.py** - 6 endpoints كاملة:
   - `GET /` - معلومات API
   - `GET /eda` - إحصائيات Dataset
   - `GET /models` - قائمة النماذج
   - `POST /predict` - التنبؤ
   - `GET /health` - فحص صحة API
   - `/eda-files/*` - الرسوم البيانية

### ✅ Frontend (كامل 100%)

1. **App.tsx** - المكون الرئيسي مع التبويبات
2. **LiveClassifier** - رفع الصور والتنبؤ المباشر
3. **EDASection** - عرض إحصائيات وRسوم بيانية
4. **ModelsComparison** - مقارنة النماذج
5. **Dark Mode** - تصميم عصري

### ⏳ يحتاج تدريب (اختياري)

- تدريب النماذج الأربعة (60-90 دقيقة)
- التقييم والمقارنة

---

## 📂 هيكل المشروع

```
fruits-cv-project/
├── backend/
│   ├── .venv/
│   ├── eda_output/
│   │   ├── eda_summary.json ✅
│   │   ├── class_distribution.png ✅
│   │   └── sample_grid.png ✅
│   ├── saved_models/
│   ├── scripts/
│   │   ├── eda.py ✅
│   │   ├── preprocessing.py ✅
│   │   ├── train_models.py
│   │   └── evaluate_models.py
│   ├── config.py ✅
│   ├── api.py ✅
│   └── requirements.txt ✅
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── LiveClassifier.tsx ✅
│   │   │   ├── EDASection.tsx ✅
│   │   │   └── ModelsComparison.tsx ✅
│   │   ├── App.tsx ✅
│   │   ├── main.tsx ✅
│   │   └── index.css ✅
│   ├── package.json ✅
│   ├── tailwind.config.js ✅
│   └── vite.config.ts ✅
│
├── data/
│   ├── train/ (3,600 صورة)
│   └── val/ (450 صورة)
│
├── COMPLETE_PROJECT_GUIDE.md ✅
├── QUICK_START.md ✅
└── README.md ✅
```

---

## 🎯 المميزات الرئيسية

### Backend API

#### Endpoint: `GET /eda`

يعيد إحصائيات كاملة:

- عدد الصور لكل فئة
- أبعاد الصور الشائعة
- أنماط الألوان
- روابط الرسوم البيانية
- معلومات Preprocessing

#### Endpoint: `POST /predict`

يستقبل صورة ويعيد:

- الفئة المتوقعة
- نسبة الثقة
- Top 5 predictions
- خطوات Preprocessing المطبقة
- معالجة حالة "model not trained"

### Frontend Features

#### 1. Live Classifier

- Drag & Drop لرفع الصور
- معاينة فورية
- اختيار النموذج
- عرض خطوات Preprocessing
- نسبة الثقة (progress bar)
- Top 5 predictions

#### 2. EDA Section

- إحصائيات Dataset
- رسوم بيانية تفاعلية
- توزيع الفئات
- معلومات Augmentation

#### 3. Models Comparison

- مقارنة 4 نماذج
- معلومات المعمارية
- الدقة والأداء
- وقت التدريب

---

## 🧪 اختبار المشروع

### اختبار Backend

```powershell
# EDA
Invoke-RestMethod -Uri "http://localhost:8000/eda" -Method Get

# Models
Invoke-RestMethod -Uri "http://localhost:8000/models" -Method Get

# Prediction (مع مسار صورة)
curl -X POST "http://localhost:8000/predict?model_name=vgg16" `
  -F "file=@path/to/image.jpg"
```

### اختبار Frontend

1. افتح http://localhost:5173
2. اذهب لتبويب "Live Classifier"
3. ارفع صورة فاكهة
4. اختر نموذج (سيظهر "not trained" إن لم تُدرّب النماذج)
5. اضغط "Predict"

---

## 📊 نتائج EDA

### البيانات

- **إجمالي:** 4,050 صورة
- **Train:** 3,600 (400 لكل فئة)
- **Val:** 450 (50 لكل فئة)
- **الفئات:** 9 فئات

### الفئات التسع

1. Abiu - أبيو
2. Acai - أساي
3. Acerola - أسيرولا
4. Ackee - أكي
5. Ambarella - أمباريلا
6. Apple - تفاح
7. Apricot - مشمش
8. Avocado - أفوكادو
9. Banana - موز

### أبعاد الصور

- 390x260: 237 صورة
- 300x300: 122 صورة
- 225x225: 109 صورة

---

## 🏋️ تدريب النماذج (اختياري)

```powershell
# التدريب (60-90 دقيقة)
python backend/scripts/train_models.py

# التقييم
python backend/scripts/evaluate_models.py
```

**ملاحظة:** يمكنك استخدام المشروع بدون تدريب، سيظهر رسالة "Model not trained yet"

---

## 🔧 Preprocessing Pipeline

### للتدريب

1. Resize إلى 160×160
2. تقسيم 80/20 (train/val)
3. Data Augmentation:
   - RandomFlip (horizontal)
   - RandomRotation (20%)
   - RandomZoom (20%)
4. Model-specific normalization

### للتنبؤ

1. تحويل إلى RGB
2. Resize إلى 160×160
3. Model-specific preprocessing
4. Add batch dimension

---

## 📝 الملفات المهمة

| الملف                              | الوصف              | الحالة |
| ---------------------------------- | ------------------ | ------ |
| `backend/config.py`                | الإعدادات المركزية | ✅     |
| `backend/api.py`                   | FastAPI Backend    | ✅     |
| `backend/scripts/eda.py`           | EDA Script         | ✅     |
| `backend/scripts/preprocessing.py` | Data Processing    | ✅     |
| `frontend/src/App.tsx`             | المكون الرئيسي     | ✅     |
| `frontend/src/components/*`        | مكونات Frontend    | ✅     |
| `backend/eda_output/*`             | نتائج EDA          | ✅     |

---

## 🎨 التصميم

- **Dark Mode** - تصميم عصري
- **Tailwind CSS** - utility-first
- **Responsive** - يعمل على جميع الأجهزة
- **Icons** - lucide-react
- **Colors:** Blue, Green, Purple gradients

---

## 🐛 استكشاف الأخطاء

### Backend لا يعمل

```powershell
# تأكد من تفعيل البيئة
.\backend\.venv\Scripts\Activate.ps1

# أعد تشغيل
uvicorn backend.api:app --reload
```

### Frontend لا يعمل

```powershell
cd frontend
npm install
npm run dev
```

### EDA data not found

```powershell
python backend/scripts/eda.py
```

---

## 📚 المراجع والمستندات

- **COMPLETE_PROJECT_GUIDE.md** - الدليل الشامل
- **QUICK_START.md** - البدء السريع
- **API Docs:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc

---

## 🎯 الخطوات التالية (اختيارية)

1. ✅ تدريب النماذج الأربعة
2. ✅ إضافة المزيد من الفئات
3. ✅ Fine-tuning للنماذج
4. ✅ إضافة Webcam support
5. ✅ Docker containerization
6. ✅ Cloud deployment

---

## 📞 الدعم

للتفاصيل الكاملة والشروحات، راجع:

- **COMPLETE_PROJECT_GUIDE.md**
- **QUICK_START.md**

---

## 🎉 الملخص

### تم إنجازه بنجاح:

- ✅ Backend API كامل (6 endpoints)
- ✅ EDA كامل مع رسوم بيانية
- ✅ Preprocessing pipeline موحد
- ✅ Frontend كامل (3 صفحات)
- ✅ Dark Mode UI
- ✅ جميع المكونات جاهزة

### يمكن إضافته (اختياري):

- ⏳ تدريب النماذج
- ⏳ Fine-tuning
- ⏳ المزيد من الفئات

**المشروع جاهز للاستخدام والتطوير! 🚀**
