# ⚡ Quick Start Guide

## 🚀 تشغيل المشروع في 3 خطوات

### 1️⃣ Backend Setup & EDA

```powershell
# تفعيل البيئة الافتراضية
.\backend\.venv\Scripts\Activate.ps1

# تشغيل EDA (أول مرة فقط)
python backend/scripts/eda.py

# تشغيل FastAPI Backend
uvicorn backend.api:app --reload --host 0.0.0.0 --port 8000
```

### 2️⃣ Frontend Setup

```powershell
# في terminal جديد
cd frontend
npm run dev
```

### 3️⃣ افتح المتصفح

- **Frontend:** http://localhost:5173
- **API Docs:** http://localhost:8000/docs

---

## 🧪 اختبار API سريع

```powershell
# اختبار EDA
Invoke-RestMethod -Uri "http://localhost:8000/eda" -Method Get

# اختبار Models
Invoke-RestMethod -Uri "http://localhost:8000/models" -Method Get

# اختبار Health
Invoke-RestMethod -Uri "http://localhost:8000/health" -Method Get
```

---

## 📊 عرض الرسوم البيانية

افتح في المتصفح:
- http://localhost:8000/eda-files/class_distribution.png
- http://localhost:8000/eda-files/sample_grid.png

---

## 🏋️ تدريب النماذج (اختياري)

```powershell
# التدريب (يستغرق 60-90 دقيقة)
python backend/scripts/train_models.py

# التقييم
python backend/scripts/evaluate_models.py
```

---

## ✅ ما تم إنجازه

- ✅ EDA كامل مع رسوم بيانية
- ✅ Backend API كامل (6 endpoints)
- ✅ Preprocessing موحد
- ✅ Frontend structure جاهز
- ⏳ يبقى: إكمال مكونات Frontend

---

## 📝 الملفات المهمة

```
backend/
  ├── eda_output/eda_summary.json     ← إحصائيات Dataset
  ├── config.py                        ← الإعدادات
  ├── api.py                           ← FastAPI Backend
  └── scripts/
      ├── eda.py                       ← EDA Script
      └── preprocessing.py             ← Data Processing

frontend/
  └── src/
      └── App.tsx                      ← المكون الرئيسي
```

---

للتفاصيل الكاملة، راجع: **COMPLETE_PROJECT_GUIDE.md**
