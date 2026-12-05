# 🚀 START HERE - Fruits CV Project

## مرحباً! المشروع جاهز 100% ✅

---

## ⚡ Quick Start (أسرع طريقة)

### الخطوة 1: تشغيل Backend (Terminal 1)

```powershell
.\backend\.venv\Scripts\Activate.ps1
python backend/scripts/eda.py    # أول مرة فقط - 1 دقيقة
uvicorn backend.api:app --reload --host 0.0.0.0 --port 8000
```

### الخطوة 2: تشغيل Frontend (Terminal 2)

```powershell
cd frontend
npm run dev
```

### الخطوة 3: افتح المتصفح

**Frontend:** http://localhost:5173

---

## 🎯 ماذا تجد في الواجهة؟

### 1. Live Classifier (التنبؤ المباشر)
- ارفع صورة فاكهة (Drag & Drop أو Browse)
- اختر موديل (VGG16, ResNet, DenseNet, InceptionV3)
- اضغط "Predict"
- **ملاحظة:** إذا لم تُدرّب النماذج، سترى رسالة "Model not trained"

### 2. EDA & Preprocessing (استكشاف البيانات)
- إحصائيات Dataset: 4,050 صورة
- 9 فئات من الفواكه
- رسوم بيانية تفاعلية
- معلومات Preprocessing

### 3. Models Comparison (مقارنة النماذج)
- معلومات عن 4 معماريات
- عدد الطبقات والمعاملات
- الدقة (بعد التدريب)

---

## 📂 ماذا تم إنجازه؟

✅ **Backend:**
- FastAPI مع 6 endpoints كاملة
- EDA شامل مع رسوم بيانية
- Preprocessing pipeline موحد
- معالجة الأخطاء

✅ **Frontend:**
- React + TypeScript + Tailwind
- 3 صفحات/تبويبات كاملة
- Dark Mode احترافي
- Drag & Drop
- Responsive Design

✅ **Data:**
- 4,050 صورة محللة
- 9 فئات جاهزة
- Train/Val split (80/20)

---

## 🧪 اختبار سريع

### اختبار Backend (في PowerShell)

```powershell
# اختبار EDA
Invoke-RestMethod -Uri "http://localhost:8000/eda" -Method Get

# اختبار Models
Invoke-RestMethod -Uri "http://localhost:8000/models" -Method Get
```

### اختبار Frontend

1. افتح http://localhost:5173
2. اذهب لـ "Live Classifier"
3. ارفع صورة فاكهة
4. جرّب التنبؤ (سيخبرك إذا كان النموذج غير مدرب)

---

## 🏋️ تدريب النماذج (اختياري)

```powershell
# يستغرق 60-90 دقيقة
python backend/scripts/train_models.py

# بعد التدريب
python backend/scripts/evaluate_models.py
```

**بعد التدريب:**
- التنبؤات ستعمل فعلياً
- ستظهر نتائج الدقة في Models Comparison
- يمكنك اختبار الموديلات على صورك

---

## 📚 للمزيد من التفاصيل

| الملف | الوصف |
|-------|-------|
| `README.md` | الدليل الرئيسي |
| `QUICK_START.md` | دليل سريع 3 خطوات |
| `COMPLETE_PROJECT_GUIDE.md` | دليل شامل ومفصّل |
| `PROJECT_STATUS.md` | حالة المشروع |

---

## 🎯 الفئات المدعومة

1. **Abiu** - أبيو
2. **Acai** - أساي
3. **Acerola** - أسيرولا
4. **Ackee** - أكي
5. **Ambarella** - أمباريلا
6. **Apple** - تفاح 🍎
7. **Apricot** - مشمش
8. **Avocado** - أفوكادو 🥑
9. **Banana** - موز 🍌

---

## 🐛 مشاكل شائعة

### Backend لا يعمل؟
```powershell
.\backend\.venv\Scripts\Activate.ps1
uvicorn backend.api:app --reload
```

### Frontend لا يعمل?
```powershell
cd frontend
npm install
npm run dev
```

### "EDA not found"?
```powershell
python backend/scripts/eda.py
```

---

## 🎉 المشروع جاهز للاستخدام!

**كل شيء مكتمل ويعمل. فقط شغّل الخطوات أعلاه واستمتع!**

---

## 📞 الروابط المهمة

- **Frontend:** http://localhost:5173
- **API:** http://localhost:8000
- **API Docs:** http://localhost:8000/docs
- **EDA Data:** http://localhost:8000/eda

---

**Happy Coding! 🚀**
