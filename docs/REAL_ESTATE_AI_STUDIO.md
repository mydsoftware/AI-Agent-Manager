# استودیوی هوش مصنوعی املاک

ماژول مستقل Real Estate AI Studio به هسته AI-Agent-Manager متصل است. نسخه اول تولید پوستر تبلیغاتی را پوشش می‌دهد.

## معماری

```text
AI-Agent-Manager / Flask API
  -> Real Estate Studio Blueprint
  -> RealEstateStudioRuntime (job queue)
  -> RealEstatePosterService
  -> ComfyUIClient (localhost)
  -> ComfyUI / Stable Diffusion 1.5
  -> Pillow poster composition
  -> data/real_estate_studio
```

## راه‌اندازی محلی

1. وابستگی‌ها: `pip install -r requirements.txt`
2. ComfyUI را روی همان سیستم اجرا کنید؛ آدرس پیش‌فرض `http://127.0.0.1:8188` است.
3. یک checkpoint سازگار با SD 1.5 نصب کنید. نام پیش‌فرض `v1-5-pruned-emaonly.safetensors` است.
4. در صورت تفاوت نام مدل، `COMFYUI_CHECKPOINT` را تنظیم کنید.
5. برای تغییر آدرس ComfyUI از `COMFYUI_BASE_URL` استفاده کنید.
6. فونت TTF فارسی را با `REAL_ESTATE_FONT` معرفی کنید؛ فونت Tahoma یا Arial ویندوز مناسب است.

متغیرهای اختیاری:
- `REAL_ESTATE_OUTPUT_DIR`: مسیر خروجی پوسترها
- `REAL_ESTATE_FONT`: مسیر فونت
- `COMFYUI_BASE_URL`: نشانی API محلی
- `COMFYUI_CHECKPOINT`: نام فایل checkpoint در ComfyUI

## API

- `GET /api/real-estate-studio/status`: وضعیت موتور ComfyUI
- `POST /api/real-estate-studio/posters`: ایجاد Job تولید پوستر؛ پاسخ 202
- `GET /api/real-estate-studio/jobs/{job_id}`: وضعیت Job و خروجی
- `GET /api/real-estate-studio/files/{filename}`: دریافت پوستر

نمونه ورودی:

```json
{
  "property_type": "آپارتمان سه‌خوابه",
  "location": "نوفرهنگ",
  "headline": "آماده تحویل",
  "details": "خوش‌نقشه و نورگیر",
  "price": "جهت اطلاع تماس بگیرید",
  "brand": "۲۴ ملک"
}
```

## محدودیت نسخه اول

- این نسخه از متن، تصویر پس‌زمینه می‌سازد و عکس واقعی ملک را هنوز ورودی نمی‌گیرد.
- متن فارسی بعد از تولید تصویر و به‌صورت گرافیکی روی پوستر قرار می‌گیرد.
- Jobها فعلاً در حافظه فرایند هستند و با راه‌اندازی مجدد سرور پاک می‌شوند.
- اجرای تولید به فعال بودن ComfyUI و نصب checkpoint وابسته است.
- رزولوشن پیش‌فرض 512×768 و 20 گام برای کاهش مصرف VRAM تنظیم شده است.

## امنیت

API از احراز هویت سراسری مسیرهای `/api/*` در Manager استفاده می‌کند. ComfyUI را مستقیماً روی اینترنت منتشر نکنید.
