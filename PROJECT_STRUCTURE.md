# هيكل المشروع - Fruits CV Project

## 📁 البنية الكاملة

```
fruits-cv-project/
│
├── 📂 data/                           # البيانات (غير مرفوع على Git)
│   ├── train/                         # بيانات التدريب
│   ├── val/                           # بيانات التحقق
│   ├── test/                          # بيانات الاختبار
│   └── classname.txt                  # أسماء الفئات
│
├── 📂 backend/
│   ├── 📂 .venv/                      # البيئة الافتراضية (Python packages)
│   │
│   ├── 📂 saved_models/               # النماذج المدربة (يُنشأ تلقائياً)
│   │   ├── classes.json               # أسماء الفئات المستخدمة
│   │   ├── models_comparison.json     # نتائج مقارنة النماذج
│   │   ├── vgg16_best.keras          # نموذج VGG16
│   │   ├── resnet101_best.keras      # نموذج ResNet101
│   │   ├── densenet121_best.keras    # نموذج DenseNet121
│   │   ├── inception_v3_best.keras   # نموذج InceptionV3
│   │   ├── *_classification_report.txt    # تقارير التصنيف
│   │   └── *_confusion_matrix.png         # مصفوفات الارتباك
│   │
│   ├── 📂 scripts/                    # سكريبتات التدريب والتقييم
│   │   ├── __init__.py
│   │   ├── check_dataset.py          # فحص البيانات
│   │   ├── train_models.py           # تدريب النماذج
│   │   └── evaluate_models.py        # تقييم النماذج
│   │
│   ├── __init__.py
│   ├── config.py                      # الإعدادات المشتركة
│   ├── api.py                         # FastAPI backend
│   └── requirements.txt               # المكتبات المطلوبة
│
├── .gitignore                         # ملفات Git المستبعدة
├── README.md                          # الدليل الرئيسي
├── run_commands.md                    # الأوامر السريعة
├── run.ps1                            # سكريبت تشغيل سريع
├── test_api.ps1                       # اختبار API
└── PROJECT_STRUCTURE.md               # هذا الملف
```

---

## 🎯 الملفات الرئيسية

### 1. `backend/config.py` ⚙️
**الغرض:** تجميع جميع الإعدادات والثوابت في مكان واحد

**المحتوى:**
- `DATA_DIR` - مسار البيانات
- `SAVED_MODELS_DIR` - مسار حفظ النماذج
- `IMG_SIZE` - حجم الصورة (160×160)
- `BATCH_SIZE` - حجم الدفعة (16)
- `EPOCHS` - عدد الحقب (8)
- `SEED` - للتكرارية (42)
- `NUM_CLASSES` - عدد الفئات (9)

**متى تعدّله:**
- لتغيير عدد الفئات المراد تدريبها
- لتعديل معاملات التدريب
- لتغيير حجم الصورة

---

### 2. `backend/scripts/check_dataset.py` 🔍
**الغرض:** فحص سلامة البيانات قبل التدريب

**ماذا يفعل:**
- يفحص جميع الصور في train/val/test
- يعرض عدد الصور لكل فئة
- يكتشف الصور التالفة أو غير القابلة للقراءة

**متى تستخدمه:**
- أول خطوة قبل البدء بالتدريب
- بعد إضافة بيانات جديدة
- للتأكد من توزيع البيانات

**الأمر:**
```powershell
python backend/scripts/check_dataset.py
```

---

### 3. `backend/scripts/train_models.py` 🏋️
**الغرض:** تدريب النماذج الأربعة باستخدام Transfer Learning

**ماذا يفعل:**
1. يحمل النماذج المُدربة مسبقاً (ImageNet weights)
2. يُجمد الطبقات الأساسية (base layers)
3. يضيف طبقات التصنيف الجديدة
4. يطبق Data Augmentation على التدريب
5. يستخدم callbacks (ModelCheckpoint, EarlyStopping, ReduceLROnPlateau)
6. يحفظ أفضل نموذج لكل architecture

**النماذج المدعومة:**
- VGG16
- ResNet101
- DenseNet121
- InceptionV3

**الملفات الناتجة:**
- `{model_name}_best.keras` - النموذج المدرب
- `classes.json` - أسماء الفئات
- `models_comparison.json` - نتائج المقارنة

**الأمر:**
```powershell
python backend/scripts/train_models.py
```

**الوقت المتوقع:** 60-90 دقيقة

---

### 4. `backend/scripts/evaluate_models.py` 📊
**الغرض:** تقييم النماذج المدربة على test set

**ماذا يفعل:**
1. يحمل النماذج المدربة
2. يختبرها على test set
3. يُنشئ Classification Report
4. يرسم Confusion Matrix
5. يعرض أفضل نموذج

**الملفات الناتجة:**
- `{model_name}_classification_report.txt`
- `{model_name}_confusion_matrix.png`

**الأمر:**
```powershell
python backend/scripts/evaluate_models.py
```

**الوقت المتوقع:** 5-10 دقائق

---

### 5. `backend/api.py` 🌐
**الغرض:** FastAPI backend للتنبؤات

**Endpoints:**

#### `GET /`
- معلومات عامة عن API

#### `GET /models`
- قائمة النماذج المتاحة
- نتائج المقارنة

#### `POST /predict`
- **Parameters:**
  - `file`: صورة (jpg/png)
  - `model_name`: اسم النموذج
- **Response:**
  - `predicted_class`: الفئة المتوقعة
  - `confidence`: نسبة الثقة
  - `all_probabilities`: جميع الاحتمالات
  - `top_5_predictions`: أعلى 5 توقعات

#### `GET /health`
- فحص صحة API

**الأمر:**
```powershell
uvicorn backend.api:app --reload --host 0.0.0.0 --port 8000
```

**الوصول:**
- API: http://localhost:8000
- Docs: http://localhost:8000/docs

---

## 🔄 تسلسل العمل

```
1. فحص البيانات
   ↓
2. تدريب النماذج (60-90 دقيقة)
   ↓
3. تقييم النماذج
   ↓
4. تشغيل API
   ↓
5. اختبار التنبؤات
```

---

## 🚀 أوامر سريعة

### استخدام `run.ps1`

```powershell
# فحص البيانات
.\run.ps1 check

# تدريب النماذج
.\run.ps1 train

# تقييم النماذج
.\run.ps1 evaluate

# تشغيل API
.\run.ps1 api

# عرض المساعدة
.\run.ps1 help
```

---

## 📦 الملفات المُنتجة

### بعد التدريب (train_models.py):
```
backend/saved_models/
├── classes.json
├── models_comparison.json
├── vgg16_best.keras
├── resnet101_best.keras
├── densenet121_best.keras
└── inception_v3_best.keras
```

### بعد التقييم (evaluate_models.py):
```
backend/saved_models/
├── vgg16_classification_report.txt
├── vgg16_confusion_matrix.png
├── resnet101_classification_report.txt
├── resnet101_confusion_matrix.png
├── (نفس الشيء للنماذج الأخرى...)
```

---

## ⚠️ ملاحظات مهمة

1. **NUM_CLASSES في config.py:**
   - حالياً مضبوط على 9
   - البيانات تحتوي على ~100 فئة
   - إذا أردت جميع الفئات، عدّل `NUM_CLASSES` وأعد التدريب

2. **GPU Acceleration:**
   - TensorFlow يستخدم GPU تلقائياً إذا كان متوفراً
   - للتحقق: `nvidia-smi` في terminal

3. **الذاكرة:**
   - يُفضل 8GB+ RAM
   - إذا واجهت مشاكل ذاكرة، قلّل `BATCH_SIZE`

4. **المسارات:**
   - جميع المسارات تستخدم `pathlib`
   - تعمل من أي موقع تشغيل

---

## 🎯 الخطوات التالية

- [ ] بناء React Frontend
- [ ] إضافة WebSocket support
- [ ] Fine-tuning النماذج
- [ ] Docker containerization
- [ ] Cloud deployment

---

## 📞 المساعدة

للمزيد من التفاصيل، راجع:
- `README.md` - الدليل الشامل
- `run_commands.md` - الأوامر التفصيلية
- `backend/api.py` - API documentation
