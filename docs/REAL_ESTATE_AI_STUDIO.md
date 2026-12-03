# استودیوی هوش مصنوعی املاک

ماژول مستقل Real Estate AI Studio به هسته AI-Agent-Manager متصل است. نسخه اول تولید پوستر با تصویر مفهومی تولیدشده از صفر را پوشش می‌دهد.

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

## تولید تصویر بدون عکس ملک

در نسخه فعلی، نبود عکس ورودی مانع تولید نیست. سرویس با Stable Diffusion محلی سه طرح متفاوت را به‌صورت ترتیبی تولید می‌کند تا مصرف VRAM کنترل شود. کاربر یکی از طرح‌ها را انتخاب می‌کند و سپس متن فارسی روی همان تصویر قرار می‌گیرد.

پارامترهای قابل انتخاب:
- نوع فضا: نمای بیرونی، پذیرایی، آشپزخانه، اتاق خواب و سرویس
- سبک: مدرن، لوکس، کلاسیک و مینیمال

خروجی به‌صورت پیش‌فرض تصویر مفهومی است و عبارت «تصویر مفهومی هوش مصنوعی» روی خود پوستر درج می‌شود. این تصویر نباید به‌عنوان عکس واقعی همان واحد معرفی شود؛ چیدمان و جزئیات تصویر ممکن است با ملک واقعی تفاوت داشته باشد.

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
- `POST /api/real-estate-studio/concepts`: ایجاد Job تولید گالری طرح‌ها؛ پاسخ 202؛ فیلد `count` بین ۲ تا ۴ (پیش‌فرض ۳)
- `POST /api/real-estate-studio/posters/from-concept`: ساخت پوستر از طرح انتخاب‌شده؛ پاسخ 201؛ ورودی شامل `candidate_id` و مشخصات ملک
- `POST /api/real-estate-studio/posters`: مسیر سازگاری برای تولید مستقیم پوستر؛ پاسخ 202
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
  "brand": "۲۴ ملک",
  "scene": "living_room",
  "style": "modern"
}
```

مقادیر معتبر `scene`: `exterior`, `living_room`, `kitchen`, `bedroom`, `bathroom`.
مقادیر معتبر `style`: `modern`, `luxury`, `classic`, `minimal`.

## محدودیت‌ها

- این نسخه از متن، تصویر پس‌زمینه تولید می‌کند و هنوز عکس واقعی ملک را برای ویرایش دریافت نمی‌کند.
- متن فارسی بعد از تولید تصویر و به‌صورت گرافیکی روی پوستر قرار می‌گیرد.
- Jobها فعلاً در حافظه فرایند هستند و با راه‌اندازی مجدد سرور پاک می‌شوند. فایل طرح‌ها و پوسترها در مسیر خروجی ذخیره می‌شوند.
- اجرای تولید به فعال بودن ComfyUI و نصب checkpoint وابسته است.
- رزولوشن پیش‌فرض 512×768 و 20 گام برای کاهش مصرف VRAM تنظیم شده است.

## امنیت

API از احراز هویت سراسری مسیرهای `/api/*` در Manager استفاده می‌کند. ComfyUI را مستقیماً روی اینترنت منتشر نکنید.
