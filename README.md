# 🤖 Emoji Extractor Bot — دليل الإعداد

## ⚡ المتطلبات
- Python 3.10+
- حساب على Discord Developer Portal

---

## 🚀 خطوات الإعداد

### 1️⃣ إنشاء البوت على ديسكورد

1. روح على: https://discord.com/developers/applications
2. اضغط **New Application** واختار اسم
3. من القائمة الجانبية اختر **Bot**
4. اضغط **Reset Token** وانسخ الـ Token
5. فعّل الـ Intents التالية:
   - ✅ `MESSAGE CONTENT INTENT`
   - ✅ `SERVER MEMBERS INTENT`
   - ✅ `PRESENCE INTENT`

### 2️⃣ دعوة البوت للسيرفر

في **OAuth2 → URL Generator** اختر:
- Scopes: `bot`, `applications.commands`
- Bot Permissions:
  - ✅ Read Messages
  - ✅ Send Messages
  - ✅ Attach Files
  - ✅ Embed Links
  - ✅ Manage Emojis and Stickers

انسخ الرابط وافتحه لدعوة البوت.

### 3️⃣ تثبيت المكتبات

```bash
pip install -r requirements.txt
```

### 4️⃣ إضافة التوكن

افتح `bot.py` وعدّل السطر:
```python
TOKEN = "YOUR_BOT_TOKEN_HERE"
```
**أو** استخدم متغير بيئي (أفضل وأأمن):
```bash
# على Linux/Mac
export DISCORD_TOKEN="توكنك_هنا"

# على Windows
set DISCORD_TOKEN=توكنك_هنا
```

### 5️⃣ تشغيل البوت

```bash
python bot.py
```

---

## 🎮 كيف تستخدمه؟

| الإجراء | الطريقة |
|---------|---------|
| استخراج إيموجيات | ابعت أي صورة في أي قناة |
| إضافة للسيرفر | اضغط زر "➕ أضف الإيموجيات" |
| تحميل ZIP | اضغط زر "📦 حمّل ZIP" |
| المساعدة | اكتب `!help` |

---

## 📝 ملاحظات مهمة

- **الخلفية:** البوت يشتغل أحسن مع خلفيات موحدة (سوداء، بيضاء، رمادية)
- **حجم الإيموجيات:** يُصدَر بـ 128×128 px (الحجم المثالي لديسكورد)
- **حد الإيموجيات في السيرفر:** ديسكورد يسمح بـ 50 إيموجي عادي، و100 مع Nitro Boost
- **الصلاحيات:** لإضافة إيموجيات للسيرفر تحتاج صلاحية "Manage Emojis"

---

## 🛠️ استكشاف الأخطاء

| المشكلة | الحل |
|---------|------|
| ما يتعرف على الإيموجيات | تأكد أن الصورة ذات دقة عالية وخلفية واضحة |
| خطأ في إضافة للسيرفر | تحقق من صلاحيات البوت والمستخدم |
| البوت ما يرد | تحقق من تفعيل Message Content Intent |

---

## 🔒 نصيحة أمان

**لا تشارك التوكن أبداً!** استخدم ملف `.env`:
```bash
pip install python-dotenv
```
```python
# في أول bot.py
from dotenv import load_dotenv
load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")
```
ملف `.env`:
```
DISCORD_TOKEN=توكنك_هنا
```
