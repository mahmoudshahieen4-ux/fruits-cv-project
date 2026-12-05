# أوامر التشغيل السريعة - Fruits CV Project

## تفعيل البيئة الافتراضية (يجب تنفيذه دائماً أولاً)

```powershell
.\backend\.venv\Scripts\Activate.ps1
```

---

## 1️⃣ فحص البيانات

```powershell
python backend/scripts/check_dataset.py
```

**ماذا يفعل:**
- يفحص جميع الصور في train, val, test
- يعرض عدد الصور لكل فئة
- يكتشف الصور التالفة

**وقت التنفيذ:** ~1-2 دقيقة

---

## 2️⃣ تدريب النماذج الأربعة

```powershell
python backend/scripts/train_models.py
```

**ماذا يفعل:**
- يدرب VGG16, ResNet101, DenseNet121, InceptionV3
- يحفظ أفضل وزن لكل نموذج
- ينشئ classes.json و models_comparison.json

**وقت التنفيذ:** ~60-90 دقيقة للنماذج الأربعة

**الملفات المُنتجة:**
- `backend/saved_models/vgg16_best.keras`
- `backend/saved_models/resnet101_best.keras`
- `backend/saved_models/densenet121_best.keras`
- `backend/saved_models/inception_v3_best.keras`
- `backend/saved_models/classes.json`
- `backend/saved_models/models_comparison.json`

---

## 3️⃣ تقييم النماذج

```powershell
python backend/scripts/evaluate_models.py
```

**ماذا يفعل:**
- يختبر جميع النماذج على test set
- ينشئ Classification Report لكل نموذج
- يرسم Confusion Matrix لكل نموذج
- يعرض أفضل نموذج

**وقت التنفيذ:** ~5-10 دقائق

**الملفات المُنتجة:**
- `backend/saved_models/{model_name}_classification_report.txt`
- `backend/saved_models/{model_name}_confusion_matrix.png`

---

## 4️⃣ تشغيل FastAPI Backend

### الطريقة الأولى (مع auto-reload):
```powershell
uvicorn backend.api:app --reload --host 0.0.0.0 --port 8000
```

### الطريقة الثانية (بدون reload):
```powershell
python backend/api.py
```

**الروابط:**
- API: http://localhost:8000
- Interactive Docs: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

**لإيقاف الخادم:** `Ctrl+C`

---

## 🧪 اختبار API

### 1. الحصول على قائمة النماذج:

```powershell
curl http://localhost:8000/models
```

### 2. التنبؤ بصورة:

```powershell
curl -X POST "http://localhost:8000/predict?model_name=vgg16" `
  -F "file=@path/to/your/image.jpg"
```

استبدل `path/to/your/image.jpg` بمسار صورة حقيقية.

---

## 📝 أوامر إضافية

### تحديث المكتبات:
```powershell
pip install --upgrade -r backend/requirements.txt
```

### عرض المكتبات المثبتة:
```powershell
pip list
```

### فحص حالة Git:
```powershell
git status
```

---

## ⚙️ تخصيص الإعدادات

عدّل الملف `backend/config.py` لتغيير:

```python
IMG_SIZE = (160, 160)      # حجم الصورة
BATCH_SIZE = 16            # حجم دفعة التدريب
EPOCHS = 8                 # عدد الحقب
NUM_CLASSES = 9            # عدد الفئات المراد تدريبها
```

**ملاحظة:** بعد تعديل NUM_CLASSES، يجب إعادة تدريب النماذج.

---

## 🔄 تسلسل التنفيذ الصحيح

```
1. تفعيل البيئة الافتراضية
   ↓
2. فحص البيانات (check_dataset.py)
   ↓
3. تدريب النماذج (train_models.py)
   ↓
4. تقييم النماذج (evaluate_models.py)
   ↓
5. تشغيل API (api.py)
   ↓
6. اختبار API
```

---

## ⚠️ ملاحظات مهمة

1. **NUM_CLASSES**: حالياً مضبوط على 9 فئات. إذا أردت جميع الفئات (~100)، عدّل في `config.py`

2. **GPU**: إذا كان لديك GPU، TensorFlow سيستخدمه تلقائياً وسيكون التدريب أسرع بكثير

3. **الذاكرة**: تأكد من وجود ذاكرة كافية (8GB+ RAM)

4. **المسارات**: جميع المسارات في `config.py` تستخدم pathlib وتعمل من أي موقع

---

## 🎯 الأهداف التالية

- [ ] بناء React Frontend
- [ ] إضافة دعم WebSocket للتنبؤات المباشرة
- [ ] تحسين النماذج بـ Fine-tuning
- [ ] إضافة Docker configuration
- [ ] Deploy على Heroku أو AWS
