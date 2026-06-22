# سیستم مدیریت عواید لیلیه

وب‌اپلیکیشن حرفه‌ای برای ثبت محصلان، ثبت پرداخت‌ها، داشبورد درآمد، گزارش‌های PDF/Excel، مدیریت نقش‌ها و تاریخچه تغییرات.

## امکانات
- ورود و ثبت‌نام (ثبت‌نام عمومی فقط Accountant می‌سازد؛ Admin می‌تواند نقش‌ها را تغییر دهد)
- نقش‌های **Admin** و **Accountant**
- ثبت، ویرایش، حذف و جستجوی محصلان
- ثبت، ویرایش، حذف عواید همراه شماره رسید یکتا
- زمان افغانستان: `Asia/Kabul`
- داشبورد امروز، ماه و سال با نمودار درآمد
- گزارش فیلترشده و دانلود PDF/Excel
- Audit log برای عملیات کاربران
- پشتیبان‌گیری زمان‌بندی‌شده در پوشه `backups/`
- طراحی موبایل‌فرندلی و CSRF protection

## اجرای محلی
1. Python 3.12 و PostgreSQL/Supabase آماده باشد.
2. فایل محیط را بسازید:
   ```bash
   cp .env.example .env
   ```
3. در `.env` مقدار `DATABASE_URL`, `SECRET_KEY`, و حساب bootstrap را تنظیم کنید.
4. نصب و اجرا:
   ```bash
   python -m venv .venv
   source .venv/bin/activate      # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   flask --app wsgi:app init-db
   flask --app wsgi:app run --debug
   ```
5. مرورگر: `http://127.0.0.1:5000`

اولین Admin با `BOOTSTRAP_ADMIN_EMAIL` و `BOOTSTRAP_ADMIN_PASSWORD` ایجاد می‌شود.

## Supabase
در Supabase یک Project ایجاد کنید و از **Connect / URI**، connection string را بگیرید. آن را برای SQLAlchemy به شکل زیر تنظیم کنید:
```text
postgresql+psycopg://postgres:PASSWORD@HOST:5432/postgres?sslmode=require
```
در رمز عبور، کاراکترهای ویژه را URL-encode کنید.

## Deploy روی Render
1. پروژه را در GitHub push کنید.
2. در Render گزینه **New > Blueprint** را انتخاب و repository را وصل کنید.
3. مقدارهای `DATABASE_URL`, `BOOTSTRAP_ADMIN_EMAIL`, `BOOTSTRAP_ADMIN_PASSWORD` را در Environment وارد کنید.
4. Deploy کنید.

## Deploy روی Railway
1. GitHub repo را در Railway deploy کنید.
2. در Variables همان متغیرهای `.env.example` را اضافه کنید.
3. Railway به صورت خودکار `railway.toml` و فرمان Gunicorn را استفاده می‌کند.

## نکتهٔ پشتیبان‌گیری
Render/Railway دیسک دائمی را فقط در پلن/تنظیمات مشخص ارائه می‌کنند. فایل‌های local backup برای حفاظت واقعی باید روی Persistent Volume یا یک storage خارجی نگهداری شوند. دادهٔ اصلی همیشه در Supabase PostgreSQL باقی می‌ماند و Snapshotهای Supabase نیز باید فعال باشند.
