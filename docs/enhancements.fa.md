# منابع ارتقای Majora’s Mask

نسخهٔ پایه برای سخت‌افزار N64 و پچ BPS همان [نسخهٔ اصلی آمریکا](base.fa.md) است. سورس‌های این فهرست در `/workspace/majora-references/` قرار دارند. برای بازیابی در محیط دیگر، فرمان نخست را اجرا کنید. فرمان دوم شناسهٔ کامیت هر منبع را با فهرست ثبت‌شده مقایسه می‌کند. ابزار فقط مخزن‌های غایب را دریافت می‌کند. شناسه‌های دقیق و گزینهٔ انتخاب موردی در [ابزار دریافت منابع](../tools/references.py) آمده‌اند.

```bash
python3 tools/references.py --fetch
python3 tools/references.py
```

## مراجع مخصوص N64

| پروژه | برای کدام کار | نقطهٔ شروع |
|---|---|---|
| [ZeldaRET](https://github.com/zeldaret/mm) | تشخیص نسخه، رمزگشایی متن، جدول داده و نحوهٔ رسم کادر | `mm/src/code/z_message_nes.c`، `mm/tools/text/msgdis.py` |
| [Redux](https://github.com/Maroc-rh/Majora-s-Mask-REDUX) | میان‌برهای نقاب و اوکارینا، تعویض نوع تیر و سرعت هل‌دادن | `c/dpad.c`، `c/arrow_cycle.c`، `c/misc.c` و `src/hooks/` |
| [مستندات Redux](https://github.com/ShadowOne333/Zelda64-Redux-Documentation) | مقایسهٔ اصلاحات موضعی صدا، صحنه‌ها، محل شخصیت و اشیای بازی | `Majora's Mask/MMRedux.txt` |
| [MM Randomizer](https://github.com/ZoeyZolotova/mm-rando) | مطالعهٔ سازندهٔ پیام، چینش دکمه‌ها و رنگ‌های رابط | `MMR.Randomizer/Models/Rom/MessageEntryBuilder.cs`، `assembly/c/Dpad.c` |
| [kz](https://github.com/krimtonz/kz) | الگوی آزمون رفتن به صحنه، انتخاب زمان و مشاهدهٔ وضعیت بازی در نسخهٔ آزمایشی | `USAGE.md`، بخش‌های Warps و States |
| [glankk/n64](https://github.com/glankk/n64) | سورس ابزار کامپایل، بافت‌ها و بررسی فهرست فرمان‌های گرافیکی | `README.md`، ابزارهای `gfxdis` و `grc` |
| [armips](https://github.com/Kingcom/armips) | مونتاژ دستورهای MIPS برای نقاط اتصال کد N64 | `armips-build/armips` |
| [Flips](https://github.com/Alcaro/Flips) | تولید BPS و مقایسهٔ خروجی بازسازی‌شده با نسخهٔ هدف | `Flips/flips` |

## مراجع رایانه‌ای و فارسی

- برای طراحی گزینه‌های مستقل کنترل و ذخیره، پیاده‌سازی‌های `ArrowCycle.cpp`، `FasterPushAndPull.cpp`، `PauseSave.cpp` و `BetterSongOfDoubleTime.cpp` را در پورت رایانه‌ای ببینید. اجرای هر ایده روی کنسول به تطبیق با حافظه، کنترلر و موتور همان نسخه نیاز دارد. [2Ship2Harkinian](https://github.com/HarbourMasters/2ship2harkinian/tree/develop/mm/2s2h/Enhancements)
- برای بررسی صفحهٔ عریض، نرخ فریم و نصب ماد در مسیر رایانه‌ای، مستندات RT64 و پورت بازکامپایل‌شده را ببینید. هر دو مخزن رایانه‌ای به‌صورت سورس دریافت شده‌اند. [Zelda64Recomp](https://github.com/Zelda64Recomp/Zelda64Recomp)
- برای فارسی، حروف و اندازه‌گیری متن را در شاخهٔ پیشرفت Zelda بررسی کنید. آزمون انتشار OoT نمونه‌ای برای سازمان‌دهی آزمون‌هاست و به فایل‌ها و آدرس‌های همان بازی وابسته است. [وزیرمتن](https://github.com/rastikerdar/vazirmatn) · [شکل‌دهی فارسی](https://github.com/Haj-amirreza/zelda/tree/codex/ootfa-progress/src/ootfa) · [مهارت آزمون Ootbugfix](https://github.com/jik06518-bot/Ootbugfix/tree/main/skills/ootfa-regression)
- معیار واژه و لحن و روش بازبینی دسته‌ها از پروژه‌های فارسی قبلی آمده است. [راهنماهای فارسی](https://github.com/Haj-amirreza/ootfa-helper) · [گردش کار ترجمه](https://github.com/Haj-amirreza/ootfa-translation)

## ابزارهای ساخته‌شده در محیط

برای بازسازی armips و Flips از ریشهٔ مخزن، پس از ساخت `.venv` و دریافت منابع، فرمان‌های زیر را اجرا کنید. این ساخت از فایل‌سیستم استاندارد C++17 استفاده می‌کند.

```bash
.venv/bin/python -m pip install cmake==3.31.10 ninja==1.13.2
.venv/bin/cmake -S ../majora-references/armips -B ../majora-references/armips-build \
  -G Ninja -DCMAKE_MAKE_PROGRAM="$PWD/.venv/bin/ninja" \
  -DARMIPS_USE_STD_FILESYSTEM=ON -DCMAKE_BUILD_TYPE=Release
.venv/bin/cmake --build ../majora-references/armips-build --parallel 3
.venv/bin/ctest --test-dir ../majora-references/armips-build --output-on-failure
make -C ../majora-references/Flips -j2 TARGET=cli
```

آزمون داخلی armips و مونتاژ سه دستور نمونهٔ N64 موفق بود. در آزمون موقت Flips، پچ آزمایشی روی نسخهٔ USA بایت‌به‌بایت بازسازی شد و ورودی Redux رد شد. پیاده‌سازی قابلیت‌های بازی و ارزیابی آن‌ها در شبیه‌ساز مراحل جداگانه‌اند.

## ترتیب پیشنهادی برای ارتقا

۱. ابتدا عرض سطر، تراز راست، نام بازیکن و جای نشانگر گزینه‌ها را در یک صحنهٔ کوتاه بسنجید. ۲. میان‌برهای نقاب را با بررسی تداخل با رابط و مینی‌گیم‌ها مستقل آزمایش کنید. ۳. تعویض تیر و سرعت حرکت اشیا را با آزمون مصرف جادو و زمان‌بندی معماها بسنجید. ۴. تغییر در ذخیره یا ساعت بازی را با نمونهٔ ذخیرهٔ سه روز و رویدادهای آنجو و کافئی بررسی کنید. برای هر گزینه مبدأ پچ، تغییرهای فعال و نتیجهٔ آزمون را ثبت کنید.
