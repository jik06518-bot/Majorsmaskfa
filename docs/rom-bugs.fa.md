# باگ‌های Majora’s Mask روی N64 و Redux

این فهرست برای تصمیم‌گیری دربارهٔ پچ بعدی است. اولویت بر اساس خطر توقف پیشروی، اثر روی بازیکن و شواهد پروژه تعیین شده است. شمار گزارش‌ها نشان نمی‌دهد یک ایراد چقدر رایج است. نسخهٔ اصلی مورد بررسی، کارتریج آمریکا با MD5 برابر `2a0a8acb61538235bc1094d297fb6556` است. Redux پروژه MD5 برابر `823aa9d9fd94460cf62ecf3307ffe08b` دارد. نام Redux چند ساخت و ترکیب تنظیمات را پوشش می‌دهد. شمارهٔ انتشار Patcher64+ شمارهٔ نسخهٔ رام ما محسوب نمی‌شود.

از این ۱۹ مورد، 01 گزارش مستقیم کاربر است. برای 09، 10 و 15 بخشی از کد واقعی بازی را جداگانه اجرا کردیم. 07 و 17 در Reddit فقط از متن نمایه‌شده قابل بررسی بودند. 08، 18 و 19 را با توجه به پچ یا بستر گزارش‌شده پیگیری کن.

## اولویت اول، قفل بازی و توقف پیشروی

| شناسه | نسخه و نشانه | شواهد و اقدام بعدی |
|---|---|---|
| 01 | اصلی انگلیسی، قفل یا خروج هنگام پوشیدن نقاب سنگی و چند نقاب دیگر با C روی گوشی | گزارش مستقیم کاربر. در آزمایش لینوکس با ورودی C تکرار نشد. [گزارش نقاب‌ها](stone-mask.fa.md) شامل محل‌ها، نتیجه و روش بازتولید است. تا یافتن علت، تغییر مسیر بارگذاری نقاب توجیه ندارد. |
| 02 | اصلی، جان ویزروب در Secret Shrine به صفر می‌رسد اما نبرد پایان نمی‌یابد | [کد انتخاب سکو][wiz1] موقعیت و شمارهٔ سکو را هماهنگ نمی‌کند. اگر پیش از شروع صحنهٔ فاز دوم ضربهٔ کشنده وارد شود، [بررسی ارتفاع فرود][wiz2] ممکن است هیچ‌وقت موفق نشود. کد این دشمن در چهار رام عیناً یکسان است. برای پیشگیری موقت صبر کن صحنهٔ فاز دوم تمام شود. آزمون بعدی باید سکوهای هم‌ارتفاع و ناهم‌ارتفاع را پوشش دهد. |
| 03 | اصلی، وضعیت منطقه پس از باز کردن ذخیرهٔ جغد به قبل از شکست باس برمی‌گردد | [مستندات و اصلاح 2Ship][owl] خلیج بزرگ بعد از گیورگ را مثال می‌زند. [مسیر بازخوانی N64][sram] و [انتخاب وضعیت صحنه][scene] را بررسی کردیم. در همان چرخه ذخیره کن و با یک کپی، بعد از راه‌اندازی دوباره وضعیت ساحل را بسنج. هنوز بازتولید نشده و با بازگشت عادی زمان تفاوت دارد. |
| 04 | بعضی ساخت‌های Redux، بسته‌نشدن دفترچهٔ بمبرها یا کرش هنگام کار با آن | [یادداشت v23.3.1][notebook] اصلاح بسته‌نشدن را ثبت کرده. [پاسخ توسعه‌دهنده][hardware] از تأیید اصلاح کرش روی کنسول خبر می‌دهد. این دو علامت را جداگانه با L، B و Start، در روزهای مختلف و پس از درج رویداد تازه بررسی کن. وضعیت رام پروژه نامعلوم است. |
| 05 | Redux، معاملهٔ سند اقیانوس در ایکانا پیش نمی‌رود | [گزارش و پاسخ سازنده][deed] و [اصلاح v7.6.0][deedfix]. سند گرفته می‌شود ولی دکو در گل می‌ماند و پارهٔ قلب دور از دسترس می‌شود. در نسخهٔ پروژه دریافت پاداش، خالی‌شدن گل و دسترسی به پارهٔ قلب را کنترل کن. |
| 06 | Redux روی EverDrive، خروج پس از برخورد با اسکالتولا در مسیر رصدخانه یا شروع شمارش نهایی، حرکت اجباری منو به چپ | [گزارش سخت‌افزاری][hardware] بدون تأیید نهایی علت بسته شده. اصلاح دفترچه را به این سه علامت تعمیم نده. با کنترلر خنثی و بدون پچ اضافه هر سه را مستقل آزمایش کن. |
| 07 | Redux، کرش هنگام ورود به غرب شهر ساعت | [گزارش Reddit][west] فقط در نمایهٔ جست‌وجو در دسترس بود. نسخه و علت نامشخص است. ورود از دو جهت در روز و شب را با رام اصلی مقایسه کن. |
| 08 | Master Quest با Options یا Options + Redux، تکرار گفت‌وگوی بمب‌فروش و توقف بازی | [گزارش ۲۱۸][shop] به ترکیب مشخص پچ‌ها مربوط است. در صورت استفاده از Master Quest انتهای خرید را آزمایش کن. فعلاً پچ پایهٔ ما را به این علت تغییر نده. |

## اولویت دوم، دکمه‌ها، نقاب‌ها و آیتم‌ها

| شناسه | نسخه و نشانه | شواهد و اقدام بعدی |
|---|---|---|
| 09 | اصلی، خالی‌شدن B بعد از سواری بدون کمان | [گزارش بازیکنان][blank] و [کد اصلی][epona]. در آزمون کد واقعی هر چهار رام، B با کمان مقدار ۱ و بدون کمان مقدار ۲۵۵ می‌گیرد. شبیه‌سازی تا تغییر B پیش رفته است. هنوز پیاده‌شدن و بازگشت شمشیر را در بازی کامل نسنجیده‌ایم. خالی‌شدن B به معنی پاک‌شدن دائمی شمشیر از موجودی نیست. |
| 10 | اصلی، Weird B و استفادهٔ ناخواسته از یک آیتم | [گزارش و جدول بازیکنان][weird] و [تابع اصلی][button]. اگر جای B خالی و فرمان ویژه فعال باشد، تابع شمارهٔ فرمان را به‌عنوان آیتم برمی‌گرداند. با انفجار، رقص و مارش به ترتیب شمارهٔ شیر، نصف شیر و ماهی برگشت. بازگشت شناسه در چهار رام آزموده شد. مصرف واقعی آیتم و روش خالی کردن B در بازی کامل بررسی نشده‌اند. این مشکل از فشردن C برای نقاب سنگی مجزاست. |
| 11 | اصلی، جایگزینی یک وسیله یا نقاب با بطری خالی | [Bottle Duplication][bottle] با تعویض سریع وسیله در زمان مشخص رخ می‌دهد. فروش در مغازهٔ کنجکاوی و تخلیهٔ بطری را با تعویض سریع و عادی مقایسه کن. برای آزمایش از ذخیرهٔ یک‌بارمصرف استفاده کن. |
| 12 | اصلی آمریکا، تداخل ذخیرهٔ جغد روی اپونا با تغییر فرم | [ZeldaSpeedRuns][weird] و [Zelda Wiki][zWiki] حالت‌های نامعتبر سواری و احتمال قفل هنگام پیاده‌شدن به شکل گورون را توصیف می‌کنند. این مسیر نادر است. قبل از ذخیره از اسب پیاده شو. |
| 13 | اصلی، استفاده از نقاب ایزد خشمگین یا غول خارج از مناطق مجاز می‌تواند بازی را قفل کند | [گزارش بازیکنان][zWiki] به دور زدن محدودیت‌های بازی مربوط است. با میان‌برهای Redux بررسی کن که محدودیت فرم و محل دور زده نشود. این گزارش دربارهٔ پوشیدن عادی نقاب سنگی نیست. |
| 14 | Redux، جهت‌نمای سمت راست، صندوق طولانی و گزینهٔ فریم | [یادداشت‌های v23.3.5 و v23.3.7][later]، [v19.1.6][fps] و [v20.4.1][time] اصلاحاتی در ابزار پچ ثبت کرده‌اند. جهت‌نمای سمت راست برای پروژه مهم است. مشکلات زمان وارونه با گزینهٔ ۳۰ فریم را تنها در ساخت دارای این گزینه بسنج. |

## اولویت سوم، تصویر و صدا

- **15 — ساعت نیمه‌شب.** [کد ساعت][clock] درست پیش از نیمه‌شب برای ۲۴ تصویر، اندیس ۲۵ را به دست می‌آورد. برای زمان داخلی `FFFE / FFFF / 0000` در هر چهار رام به ترتیب `23 / 25 / 0` به دست آمد. [استفاده از تصویر][digit] ممکن است نمایش لحظه‌ای رقم را خراب کند. این نتیجه تغییر سرعت چرخه را نشان نمی‌دهد. [نقطهٔ سفید پایین ساعت ساعات پایانی][border] علت جداگانه‌ای دارد.
- **16 — پیشکار دکو.** پس از آزاد شدن شاهدخت، انیمیشن تعجب ممکن است از نو آغاز شود. [کد اصلی][butler] در هر چهار رام یکسان است. [اصلاح مرجع][butlerfix] باید در خود N64 آزموده شود.
- **17 — سیاهی صحنه‌های Redux با ادامهٔ صدا.** [گزارش Reddit][black] به شروع بازی و نفرین لینک اشاره دارد. فقط متن نمایه‌شده در دسترس بود. [خرابی تصویر در ترکیب عریض و Redux][wide] گزارش جداگانه‌ای است. اول با نسبت ۴ به ۳ و بدون پچ عریض بررسی کن.
- **18 — مکث کوتاه هنگام عبور از درها.** [گزارش مخزن Redux][doors] دربارهٔ Virtual Console روی Dolphin است و [گزارش مرتبط][dor] هم همین محیط را نام می‌برد. برای کاربران این بستر پیگیری شود.
- **19 — بعضی صداهای دیالوگ.** [گزارش جامعهٔ 2Ship][sfx] رفتار نسخهٔ اصلی را مطرح می‌کند. قبل از اصلاح، همان پیام را در رام آمریکا پخش کن و ترتیب صدای پیام و فرمان‌های متن را بسنج.

## پنج تغییر موجود در رام پروژه

ابزار [probe_game_bugs.py](../tools/probe_game_bugs.py) پس از باز کردن بخش‌های فشرده، پنج تغییر را در Redux و هر دو خروجی ۰۵ نسبت به نسخهٔ اصلی آمریکا تأیید کرد. این بررسی حضور اصلاح‌ها در فایل است. صحت همهٔ صحنه‌ها در بازی کامل هنوز سنجیده نشده است.

| مورد | نشانی VROM در دادهٔ بازشده |
|---|---|
| [صحنهٔ گوت][reduxdoc] | `0xF6DE89` |
| [صدای چهارمین پارهٔ قلب][reduxdoc] | `0xBA94C8` |
| [ارجاع اشتباه بطری قارچ جادویی][reduxdoc] | `0xCD7C44` |
| [رنگ چشمهٔ پری بزرگ ایکانا][reduxdoc] | `0xB9133E` |
| [رنگ تعداد آیتم‌ها و فرمان‌های B و C پیش از گرفتن جادو][hud] | `0xBB6754` و `0xBB675C` |

## شیوهٔ ادامه

در محیط آمادهٔ مخزن `.venv/bin/python tools/probe_game_bugs.py` را اجرا کن. این ابزار فقط چهار فایل شناخته‌شده را می‌خواند و در حافظهٔ مجازی Unicorn سه قطعهٔ کد MIPS را با ورودی کنترل‌شده اجرا می‌کند. تست برای ثبت رفتار قدیمی است. پس از ساخت اصلاحیه، آزمون مقایسه‌ای جداگانه برای رفتار جدید اضافه کن. پیش از هر تغییر در ROM، شناسهٔ باگ، ورودی، محل، روز، فرم، کلیدها و نتیجهٔ قبل و بعد را ثبت کن. اولویت اجرای بعدی با 01 تا 05 است.

[wiz1]: https://github.com/zeldaret/mm/blob/c632c7afa7c1501e44cff42e5f45f8ef14d40b69/src/overlays/actors/ovl_En_Wiz/z_en_wiz.c#L606-L611
[wiz2]: https://github.com/zeldaret/mm/blob/c632c7afa7c1501e44cff42e5f45f8ef14d40b69/src/overlays/actors/ovl_En_Wiz/z_en_wiz.c#L1128-L1143
[owl]: https://github.com/HarbourMasters/2ship2harkinian/blob/99a989d7a697ee551b2ba8bcc12f6624ad2eabf0/mm/src/code/z_sram_NES.c#L1399-L1405
[sram]: https://github.com/zeldaret/mm/blob/c632c7afa7c1501e44cff42e5f45f8ef14d40b69/src/code/z_sram_NES.c#L1292-L1324
[scene]: https://github.com/zeldaret/mm/blob/c632c7afa7c1501e44cff42e5f45f8ef14d40b69/src/code/z_play.c#L2105-L2147
[notebook]: https://github.com/Admentus64/Patcher64Plus-Tool/releases/tag/v23.3.1
[hardware]: https://github.com/ShadowOne333/Zelda64-Redux-Documentation/issues/1
[deed]: https://github.com/Admentus64/Patcher64Plus-Tool/issues/2
[deedfix]: https://github.com/Admentus64/Patcher64Plus-Tool/releases/tag/v7.6.0
[west]: https://www.reddit.com/r/Roms/comments/wq0774/majoras_mask_redux_crashes_everytime_i_go_to_west/
[shop]: https://github.com/Admentus64/Patcher64Plus-Tool/issues/218
[blank]: https://www.zeldaspeedruns.com/mm/misc/b-button-item-glitches
[epona]: https://github.com/zeldaret/mm/blob/c632c7afa7c1501e44cff42e5f45f8ef14d40b69/src/code/z_parameter.c#L2201-L2275
[weird]: https://www.zeldaspeedruns.com/mm/misc/weird-b
[button]: https://github.com/zeldaret/mm/blob/c632c7afa7c1501e44cff42e5f45f8ef14d40b69/src/code/z_inventory.c#L485-L500
[bottle]: https://www.zeldaspeedruns.com/mm/tech/bottle-duplication
[zWiki]: https://zeldawiki.wiki/wiki/Glitches_in_Majora%27s_Mask
[later]: https://github.com/Admentus64/Patcher64Plus-Tool/releases/tag/v23.4.0
[fps]: https://github.com/Admentus64/Patcher64Plus-Tool/releases/tag/v19.1.7
[time]: https://github.com/Admentus64/Patcher64Plus-Tool/releases/tag/v20.4.2
[clock]: https://github.com/zeldaret/mm/blob/c632c7afa7c1501e44cff42e5f45f8ef14d40b69/src/code/z_parameter.c#L4813-L4823
[digit]: https://github.com/zeldaret/mm/blob/c632c7afa7c1501e44cff42e5f45f8ef14d40b69/src/code/z_parameter.c#L4878-L4887
[border]: https://github.com/zeldaret/mm/blob/c632c7afa7c1501e44cff42e5f45f8ef14d40b69/src/code/z_parameter.c#L4645-L4650
[butler]: https://github.com/zeldaret/mm/blob/c632c7afa7c1501e44cff42e5f45f8ef14d40b69/src/overlays/actors/ovl_En_Dno/z_en_dno.c#L952-L990
[butlerfix]: https://github.com/HarbourMasters/2ship2harkinian/blob/99a989d7a697ee551b2ba8bcc12f6624ad2eabf0/mm/2s2h/Enhancements/Fixes/FixDekuButlerShockLoopAnimation.cpp
[black]: https://www.reddit.com/r/Roms/comments/ttfrqn/majoras_mask_redux_black_cutscenes/
[wide]: https://github.com/gonetz/GLideN64/issues/2437
[doors]: https://github.com/Maroc-rh/Majora-s-Mask-REDUX/issues/1
[dor]: https://github.com/ZoeyZolotova/mm-rando/issues/133
[sfx]: https://github.com/2ship2harkinian/2ship2harkinian/issues/1046
[reduxdoc]: https://github.com/ShadowOne333/Zelda64-Redux-Documentation/blob/4ff5f2f8dc24cef117f25bea6aa055b4f9698cbc/Majora%27s%20Mask/MMRedux.txt
[hud]: https://github.com/Maroc-rh/Majora-s-Mask-REDUX/blob/ce57d0cbd0c3493e7cabc8fcd1bbaf9f65f373e7/src/hacks.asm#L27-L44
