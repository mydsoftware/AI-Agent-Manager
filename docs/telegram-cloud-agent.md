# راه‌اندازی ایجنت برنامه‌نویس تلگرامی

این معماری کنترل پروژه را از تلگرام می‌گیرد و اجرای واقعی کد را به GitHub Actions در مخزن عمومی mydsoftware/GitHub-Autonomous-Agent می‌سپارد. لپ‌تاپ کاربر لازم نیست روشن باشد.

## معماری

Telegram → Cloudflare Worker → GitHub API → GitHub Actions → Gemini API → Build/Test/Repair → Commit/Push → /status در تلگرام

## محدودیت‌های شفاف

- پلن رایگان Cloudflare Workers برای Webhook و کنترل فرمان‌ها استفاده می‌شود؛ Worker محل اجرای کدنویسی نیست.
- اجرای کد روی GitHub Actions در مخزن عمومی انجام می‌شود. Runner استاندارد برای مخازن عمومی رایگان است.
- مدل پیش‌فرض gemini-3.1-flash-lite از سهمیه رایگان Gemini API استفاده می‌کند. سهمیه و دسترسی مدل ممکن است تغییر کند.
- برای Gemini API باید یک کلید رایگان Google AI Studio بسازید. در سطح رایگان، Google ممکن است از محتوای ارسالی برای بهبود محصولاتش استفاده کند؛ اطلاعات محرمانه یا داده شخصی وارد نکنید.
- مخزن‌های پروژه عمومی ساخته می‌شوند؛ تمام کد و مستندات قابل مشاهده عمومی خواهند بود.

## پیش‌نیازهای یک‌باره

### ۱. ساخت ربات تلگرام
1. در تلگرام به @BotFather پیام بدهید.
2. دستور /newbot را اجرا کنید.
3. توکن ربات را دریافت کنید.
4. شناسه عددی حساب خود را از یک ربات نمایش‌دهنده شناسه کاربری دریافت کنید.

### ۲. کلید Gemini رایگان
از Google AI Studio یک API Key بسازید:
https://aistudio.google.com/apikey

کلید را فقط در Secrets مخزن mydsoftware/GitHub-Autonomous-Agent ذخیره کنید.

### ۳. دسترسی GitHub
یک Fine-grained Personal Access Token بسازید که به هر دو مخزن زیر دسترسی داشته باشد:
- mydsoftware/AI-Agent-Manager
- mydsoftware/GitHub-Autonomous-Agent

مجوزهای لازم:
- Repository access: All repositories (برای دسترسی به مخزن‌های پروژه‌ای که بعداً ساخته می‌شوند)
- Repository permissions: Contents = Read and write
- Repository permissions: Actions = Read and write
- Repository permissions: Repository creation = Read and write (برای POST /user/repos)
- Metadata: Read

اگر گزینه Repository creation در رابط توکن موجود نبود، Administration = Read and write جایگزین آن است. این مجوز فقط برای ساخت مخزن لازم است.

## Secrets مخزن AI-Agent-Manager
در Settings → Secrets and variables → Actions:
- GH_PAT: توکن GitHub
- CLOUDFLARE_API_TOKEN: توکن Cloudflare برای Deploy Worker
- CLOUDFLARE_ACCOUNT_ID: شناسه حساب Cloudflare
- MCP_ACCESS_TOKEN: رمز تصادفی بلند برای MCP موجود
- TELEGRAM_BOT_TOKEN: توکن BotFather
- TELEGRAM_WEBHOOK_SECRET: رشته تصادفی ۳۲ تا ۶۴ کاراکتری
- TELEGRAM_ALLOWED_CHAT_ID: شناسه عددی حساب تلگرام

## Secrets مخزن GitHub-Autonomous-Agent
در Settings → Secrets and variables → Actions:
- GH_PAT: توکن GitHub با دسترسی مخزن‌های مقصد
- GEMINI_API_KEY: کلید رایگان Google AI Studio

مخزن Agent باید Public بماند تا اجرای Runner استاندارد در Actions مشمول سهمیه رایگان مخزن عمومی شود.

## استقرار
1. تغییرات شاخه feature/telegram-cloud-autonomous-agent را پس از بازبینی در main ادغام کنید.
2. در مخزن AI-Agent-Manager به Actions → Deploy Global ChatGPT MCP بروید و Run workflow را اجرا کنید.
3. Workflow، Worker را Deploy و Webhook تلگرام را ثبت می‌کند.
4. شاخه feature/telegram-gemini-runner از مخزن GitHub-Autonomous-Agent را پس از بازبینی در main ادغام کنید.
5. برای آزمایش، به ربات /start بفرستید.

## فرمان‌های تلگرام
ساخت پروژه:
 /new نام-مخزن | توضیح کامل پروژه

پیگیری:
 /status owner/repository

توقف:
 /stop owner/repository

ادامه:
 /resume owner/repository

ارسال متن عادی نیز به‌عنوان درخواست ساخت پروژه تفسیر می‌شود.

## ادامه خودکار
Runner در هر اجرای Actions چند دور توسعه و تست انجام می‌دهد. وضعیت هر دور در agent/state.json مخزن پروژه ذخیره و Commit می‌شود. اگر سقف دور هر اجرای Actions تمام شود و پروژه هنوز کامل نباشد، Runner یک اجرای بعدی را خودش در صف قرار می‌دهد. سقف کل دورها و تشخیص عدم پیشرفت مانع حلقه بی‌نهایت می‌شوند. در صورت اتمام سهمیه مدل، وضعیت برای ادامه بعدی حفظ می‌شود.

## امنیت
- فقط شناسه تلگرام مجازشده می‌تواند ربات را کنترل کند.
- Webhook با secret_token تلگرام اعتبارسنجی می‌شود.
- توکن‌ها فقط در Secrets نگهداری می‌شوند.
- پروژه‌ها Public هستند؛ درخواست‌ها باید فاقد رمز، کلید API و داده محرمانه باشند.
- اجرای فرمان‌های مدل با allowlist و بدون shell=True انجام می‌شود.
- فایل‌های داخلی عامل و تنظیمات Workflow در برابر تغییر مدل محافظت می‌شوند.
