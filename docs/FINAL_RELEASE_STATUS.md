# وضعیت نهایی انتشار

## وضعیت فعلی

- شاخه کاری: `feature/manager-core`
- CI آخرین commit: سبز
- احراز هویت API: `X-API-Key` و `Authorization: Bearer`
- Session Runtime: فعال
- Agentic Engineering Loop: فعال
- Failure Analysis و Repair Loop: فعال
- GitHub CI monitoring: فعال
- Android Build Agent: فعال
- WordPress Factory pipeline: فعال
- main: نباید توسط Agent تغییر کند

## قانون حلقه مهندسی

در هر خطا این چرخه باید بدون توقف و بدون نیاز به تأیید کاربر اجرا شود:

```text
Detect Failure
→ Collect Logs
→ Analyze Root Cause
→ Apply Minimal Repair
→ Commit
→ Run CI
→ Verify Same Commit
→ Repeat Until Green
```

## معیار FINAL GREEN

نسخه فقط زمانی FINAL GREEN محسوب می‌شود که:

1. آخرین commit روی `feature/manager-core` باشد.
2. GitHub Actions همان commit را با `success` تأیید کند.
3. هیچ تست شناخته‌شده‌ای شکست‌خورده نباشد.
4. main تغییر نکرده باشد.
5. خطاهای CI با Repair Loop بسته شده باشند.

## نکته انتشار

PR #2 همچنان برای ادغام با `main` استفاده می‌شود. تا زمانی که کاربر صراحتاً درخواست Merge ندهد، Agent نباید آن را merge کند.


## Real Estate AI Studio — نسخه آماده تست محلی

- تولید پوستر فارسی و سه طرح مفهومی از صفر: پیاده‌سازی شده
- اصلاح غیرمولد عکس واقعی: پیاده‌سازی شده
- ماسک ناحیه‌ای با قلم، پاک‌کن و تنظیم اندازه: پیاده‌سازی شده
- حذف/جایگزینی ناحیه‌ای و Virtual Staging: پیاده‌سازی شده
- presetهای فضا و سبک دکوراسیون: پیاده‌سازی شده
- تغییر رنگ دیوار، کف‌پوش، نورپردازی و متریال: پیاده‌سازی شده
- ترکیب خروجی با عکس اصلی و حفظ پیکسل‌های خارج از ماسک: پیاده‌سازی شده
- خروجی PNG و برچسب شفاف پیشنهاد هوش مصنوعی: پیاده‌سازی شده
- راه‌انداز Windows و راهنمای ComfyUI محلی: اضافه شده

## آخرین اعتبارسنجی
- Commit آزموده‌شده: `5b9ad3245cf063c626f648e13634a262bb081c2c`
- GitHub Actions: موفق
- آزمون‌ها: ۲۵۰ موفق
- بررسی نحو JavaScript با `node --check`: موفق
- اجرای واقعی مدل روی GPU و بررسی کیفیت خروجی: هنوز روی سیستم مقصد انجام نشده و نیازمند تست محلی ComfyUI است.

## انتشار
- PR #2 باز است.
- شاخه اصلی تغییر داده نشده است.
- به‌دلیل واگرایی تاریخی شاخه‌ها و وضعیت conflict در PR، ادغام خودکار انجام نمی‌شود؛ مطابق قانون بالا Merge فقط با درخواست صریح کاربر.
