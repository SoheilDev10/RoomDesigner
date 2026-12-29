# Room Designer

نرم‌افزار دسکتاپ برای شبیه‌سازی رنگ‌آمیزی و کاغذ دیواری اتاق.

## پیش‌نیاز
- Windows 10/11
- Python 3.11 یا 3.12 و Python Launcher (`py`)

## راه‌اندازی
1. فایل `setup.bat` را اجرا کنید. این فایل محیط مجازی `.venv` را می‌سازد و وابستگی‌های `requirements.txt` را نصب می‌کند.
2. برای اجرای برنامه، `run.bat` را اجرا کنید.

یا از ترمینال:
```powershell
py -3.12 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

## نکته درباره محیط مجازی
پوشه `.venv` عمداً داخل فایل ZIP قرار داده نشده است؛ محیط مجازی به سیستم‌عامل، مسیر نصب Python و تنظیمات همان رایانه وابسته است. با اجرای `setup.bat`، محیط مجازی روی رایانه مقصد ساخته می‌شود.

## وضعیت توسعه
مرحله اول: زیرساخت اولیه و رابط کاربری بارگذاری تصویر.
