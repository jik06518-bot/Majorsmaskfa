# فارسی‌سازی Majora’s Mask

**[پیش‌نمایش ۰۵ همراه Redux و Plus](docs/engine.fa.md)** با [صفحه‌کلید و رقم‌های فارسی](docs/names.fa.md)، ساعت و سرستون‌های روز دفترچه، دو قلم وزیرمتن و آراد، ۴۷ پیام فارسی و ۲۴۵ برچسب و عنوان رابط ساخته شده است. [نصب آفلاین](docs/install.fa.md)، [ساخت و آزمون](docs/preview.fa.md) و [فهرست اولویت‌های اوکارینا](docs/upgrade-priorities.fa.md) را ببینید. برای مترجم، بانک n64-us-redux-drive را از [راهنمای ادامه](HANDOFF.md) بگیرید. کارتریج سالم آمریکا ورودی نصب است.

[مبنای پچ فارسی](docs/base.fa.md) نسخهٔ اصلی آمریکا برای N64 با شناسهٔ `n64-us` است. ابزار این مخزن جدول‌های پیام و تیتراژ آن و ساخت مشخص Redux را از دامپ محلی استخراج می‌کند. خروجی JSON برای ترجمه و خروجی TXT برای مرور است. ابزار شناسهٔ هر پیام، نوع و جای کادر، ترتیب متن و فرمان‌ها و جای خالی هر قطعهٔ فارسی را نگه می‌دارد.

[راهنمای ادامه](HANDOFF.md) قالب فایل کامل مدل مترجم، تقسیم دسته‌ها، اعتبارسنجی پاسخ و مرحلهٔ رندر را توضیح می‌دهد. [لحن‌نامه](docs/voices.fa.md) و [واژه‌نامه](docs/glossary.fa.md) مستقل از ROM هستند.

برای دریافت دوبارهٔ سورس‌ها، راه‌اندازی armips و Flips یا بررسی بهبودهای گیم‌پلی، [منابع ارتقا](docs/enhancements.fa.md) را ببینید. دو مهارت محلی برای [آماده‌سازی و بررسی ترجمه](.agents/skills/majora-fa/SKILL.md) و [ارزیابی پچ N64](.agents/skills/majora-n64-patch/SKILL.md) در مخزن قرار دارند.

## استخراج

دامپ اصلی نسخهٔ آمریکایی را در `private/` بگذارید. ابزار ترتیب بایت فایل‌های `z64`، `v64` و `n64` را از سرآیند تشخیص می‌دهد و پس از یکسان‌سازی با MD5 ثبت‌شده در ZeldaRET مطابقت می‌دهد. برای تهیهٔ دامپ از کارتریج خود می‌توانید از [Open Source Cartridge Reader](https://github.com/sanni/cartreader) استفاده کنید.

```bash
cd /workspace/Majorsmaskfa
.venv/bin/python tools/extract_messages.py private/majora-us.z64
```

خروجی در `private/n64-us/` نوشته می‌شود و شامل فایل کامل `translation-source.json` به‌همراه نسخه‌های مفصل JSON و TXT هر جدول است. برای اجرای دوباره، با `--out` یک مسیر تازه زیر `private/` بدهید. این ابزار جدول پیام‌ها و تیتراژ را پوشش می‌دهد. نوشته‌های تبدیل‌شده به تصویر، نوشته‌های تعبیه‌شده در رابط و داده‌های ژاپنی و PAL خارج از این مرحله‌اند. دو شناسهٔ داخلی `0xFFFC` و `0xFFFD` از بانک ترجمه کنار گذاشته می‌شوند. فرمان ساخت مشخص Redux در [راهنمای ادامه](HANDOFF.md) آمده است.

برای هر پیام، فقط خانه‌های `texts_fa` را پر کنید. شمارهٔ `index` در هر قطعهٔ `source_tokens` محل آن را در `texts_fa` مشخص می‌کند. ترتیب فرمان‌ها را نگه دارید. متن فارسی را با ترتیب منطقی Unicode وارد کنید و شکل‌دهی حروف و نمایش راست‌به‌چپ را در مرحلهٔ رندر اعمال کنید. ROM و متن استخراج‌شده را در Git ثبت نکنید.

- [نمونهٔ JSON](examples/synthetic/messages.json) و [نمونهٔ TXT](examples/synthetic/messages.txt) از پیام ساختگی تولید شده‌اند.
- [فهرست شناسه‌ها و ارجاع‌ها](examples/message-references.json) از فایل‌های C مخزن ZeldaRET به دست آمده است. شامل ارجاع‌های مستقیم به توابع شروع و ادامهٔ پیام و فرمان‌های متن در اسکریپت شخصیت‌هاست. شناسه‌هایی که در زمان اجرا محاسبه می‌شوند ممکن است در فهرست نیامده باشند.

## منابع فارسی‌سازی

| مخزن | کاربرد برای Majora’s Mask |
|---|---|
| `ootfa-helper` در `cb61ded` | واژه‌نامه برای اصطلاح‌های مشترک، قواعد نیم‌فاصله و ارقام، و بررسی یکدستی ترجمه. ابزار lint برای قالب OoT نوشته شده و برای JSON این پروژه به تبدیل قالب یا تطبیق نیاز دارد. |
| `ootfa-translation` در `bad2c83` | الگوی تقسیم دیالوگ به قطعه‌ها، واژه‌نامه، بازبینی گوینده و کنترل ترتیب فرمان‌ها. متن‌ها و شناسه‌ها مخصوص OoT هستند. |
| `zelda` در `5020bfa` | کد اصلی شاخهٔ `codex/ootfa-progress` برای اتصال حروف، راست‌به‌چپ، اطلس وزیرمتن و سنجش عرض کادر. فایل‌های `src/ootfa/shaping_v3.py` و `src/ootfa/ui_font_raqm.py` نقطهٔ شروع بررسی‌اند. |
| `Ootbugfix` در `0977c9a` | الگوی آزمون در شبیه‌ساز و انتشار BPS. مهارت `skills/ootfa-regression/SKILL.md` وابسته به نسخهٔ OoT است. پچ‌ها و آدرس‌های آن برای Majora’s Mask قابل استفاده نیستند. |
| `Ootfarsi` | مخزن در زمان بررسی هیچ کامیتی نداشت. |
| `zeldaret/mm` در `c632c7a` | مرجع اصلی جدول‌های N64، رمزگشایی پیام‌ها، فرمان‌های کنترلی و سورس رندر Majora’s Mask. |

مخزن‌های مرجع کنار پروژه در `/workspace/majora-references/` قرار دارند. ابزار خط فرمان Flips در `/workspace/majora-references/Flips/flips` برای ساخت و آزمون BPS کامپایل شده است. وزیرمتن Regular با مجوز OFL نصب شده و Pillow با RAQM برای پیش‌نمایش فارسی روی میزبان در نظر گرفته شده است. برای مسیر جداگانهٔ نسخهٔ رایانه‌ای، [2Ship2Harkinian](https://github.com/HarbourMasters/2ship2harkinian) مرجع بررسی است.

## بازسازی ابزارها

پس از قرار دادن checkout مخزن ZeldaRET در مسیر پیش‌فرض یا دادن مسیر با `--mm-source`، وابستگی‌ها را در Python 3.12 نصب کنید. فایل `requirements-fonts.txt` فقط برای پیش‌نمایش و چیدمان فارسی است.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install --only-binary=:all: -r requirements.txt
.venv/bin/python -m pip install --only-binary=:all: -r requirements-fonts.txt
.venv/bin/python -m unittest discover -s tests -v
```

آزمون‌ها از جدول ساختگی استفاده می‌کنند و به ROM بازی نیاز ندارند. برای بازسازی فایل ارجاع‌ها، فرمان زیر را از ریشهٔ پروژه اجرا کنید.

```bash
.venv/bin/python tools/index_message_references.py > examples/message-references.json
```
