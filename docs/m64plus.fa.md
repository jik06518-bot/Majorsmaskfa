# اجرای Majora’s Mask نسخهٔ N64 روی گوشی

این یادداشت برای [M64Plus FZ اندروید](https://play.google.com/store/apps/details?id=org.mupen64plusae.v3.fzurita) و [پیش‌نمایش ۰۵](plus.fa.md) است. بررسی بر اساس گزارش‌های کاربران، پاسخ سازنده و سورس شاخهٔ fz-master-v335 انجام شد. تعداد گزارش‌ها معیار شیوع نیست. نتیجهٔ اجرای واقعی پچ روی گوشی هنوز ثبت نشده است.

## تنظیم شروع و حفظ پیشرفت

۱. قبل از تغییر رام، قلم یا تنظیمات از بخش Import/Export Data گزینهٔ Export Game Data را بزن و خروجی را خارج از پوشهٔ برنامه نگه دار. اگر بازی باز است، نخست ذخیرهٔ درون بازی را کامل کن. روی تنها نسخهٔ پیشرفت خود آزمایش نکن.

۲. فایل z64 حاصل از [نصب پچ](install.fa.md) را انتخاب کن. در Settings همان بازی، Emulation profile را روی **GlideN64-Medium** بگذار. در نام پروفایل به حرف N دقت کن. Glide64 از افزونهٔ دیگری استفاده می‌کند. در پروفایل سفارشی گزینهٔ Disable expansion pak باید خاموش باشد. برای شروع، نسبت ۴ به ۳، سرعت ۱۰۰٪، وضوح پایین و اجرای بدون چیت، پچ اضافه یا بستهٔ بافت را پیشنهاد می‌کنیم.

۳. بعد از هر تغییر با Start و ذخیرهٔ خود بازی امتحان کن. Resume ممکن است همان وضعیت خراب را از قبل برگرداند. هر بار یک متغیر را تغییر بده. اگر کندی یا تقطیع صدا داری، اول وضوح را کم کن و بعد GlideN64-Fast را بسنج. برای اشکال تصویری با توان کافی GlideN64-Accurate را هم امتحان کن. [پروفایل‌های FZ][profiles] و [حافظهٔ افزوده][expansion]

## گزارش‌های قابل پیگیری

| نشانه | شواهد و اقدام پیشنهادی |
|---|---|
| کرش هنگام استفاده از چشم حقیقت، به‌ویژه در مسیر گورون‌ها | [سازندهٔ FZ در گزارش ۸۰۸][lens] مشکل را به Glide64mk2 و بعضی درایورهای Adreno مربوط دانست و GlideN64-Medium را پیشنهاد کرد. گزارش مربوط به سال ۲۰۲۰ است. |
| نقش سنگ قبر دارمانی روی شخصیت می‌افتد | [گزارش ۹۹۹][darmani] مربوط به عمق تصویر است. [گزارش بالادستی][depth] پس از کار روی اصلاح بسته شد. در صورت بازگشت، از همان نقطه با دو پروفایل تصویر بگیر. برای مقایسه روی گوشی قوی، Software-Renderer را موقتاً امتحان کن. |
| حباب دکو، افت سرعت، فریز یا وارونگی تصویر بعد از افزودن بافت | [گزارش ۷۴۱][bubble] چند علامت را کنار هم آورده است. ابتدا بافت اضافه را بردار و GlideN64-Medium را امتحان کن. [Fix upside down screen][flip] در Settings → Display فقط برای وارونگی تصویر است. |
| فرمان هم‌زمان روی صفحهٔ لمسی سخت است | [پیشنهاد سازنده][hold] استفاده از Button auto-hold است. برای مشکل انتخاب ناخواسته یا تندخوانی، اول نگه‌داشتن خودکار A را خاموش کن. در Redux جهت‌نما میان‌بر نقاب‌ها و اوکارینا است. حرکت آنالوگ را جداگانه تنظیم کن. |
| بعد از چیت یا بارگذاری، مشکل تکرار می‌شود | [گزارش ۸۱۶][cheat] بازیابی یک ذخیرهٔ خودکار سالم مربوط به قبل از چیت را پیشنهاد می‌کند. بعد از تهیهٔ پشتیبان، چیت را غیرفعال کن و برای تشخیص، یک بار بازی را از ذخیرهٔ داخلی سالم با Start بالا بیاور. |
| دفترچهٔ بمبرها سیاه، مخدوش یا قفل می‌شود | [گزارش اندروید ۱۰۰۶][book] مربوط به نسخهٔ اروپایی GameCube با پچی دیگر بود و گزارش‌دهنده به ایراد همان پچ اشاره کرد. [کرش دفترچه در RetroArch][retro] هم گزارش جداگانه‌ای است. برای نسخهٔ فارسی آمریکا این مورد صرفاً اولویت آزمون است. |

## تفاوت‌هایی که در فایل‌های پروژه پیدا شد

### تغییر قلم و ذخیره

FZ در تنظیمات معمول، [پوشهٔ بازی و ترجیحات][paths] را با MD5 رام مشخص می‌کند. [حالت پوشهٔ مشترک][flat] مسیر بعضی ذخیره‌ها را تغییر می‌دهد. وزیرمتن و آراد دو رام متفاوت‌اند. اگر بعد از عوض کردن قلم فهرست خالی بود، ابتدا همان فایل قبلی را باز کن و از داده‌هایش خروجی بگیر. تغییر نام فایل، MD5 آن را عوض نمی‌کند. انتقال مستقیم Save State بین دو رام را امتحان نکن.

در نسخهٔ اصلی آمریکا، ذخیرهٔ مجسمهٔ جغد موقت است و [پس از ادامه][owl] [رکورد موقت پاک می‌شود][erase]. پیش از خروج بعدی دوباره ذخیره کن. آهنگ زمان ذخیرهٔ چرخه را انجام می‌دهد و بازگشت به روز اول و از دست دادن اقلام موقت بخشی از بازی است. تنظیم ذخیرهٔ ماندگار جغد در بستهٔ کامپیوتر مربوط به 2Ship است.

### زمان مسابقه‌ها و مینی‌گیم‌ها

[بانک خود FZ][db] برای نسخهٔ آمریکا Flash RAM و مقدار ویژهٔ ۱۴۸۵ را برای CountPerScanlineOverride ثبت کرده است. [هسته][lookup] ابتدا MD5 و سپس زوج CRC سربرگ را می‌سنجد. هر چهار فایل زیر از نوع z64 هستند و با همان بانک مقایسه شدند.

| فایل | CRC1 و CRC2 | تطبیق MD5 یا CRC |
|---|---|---|
| آمریکا | `5354631C 03A2DEF0` | دارد |
| Redux ورودی پروژه | `72B277B8 F771F9A1` | ندارد |
| ۰۵ وزیرمتن | `4A715E98 26863BF9` | ندارد |
| ۰۵ آراد | `4A716398 C4E0D521` | ندارد |

برای سه مورد آخر تنظیم ویژهٔ نسخهٔ آمریکا از این بانک انتخاب نمی‌شود. این تفاوت به‌تنهایی خرابی ذخیره یا اختلال تایمر را اثبات نمی‌کند. [کد کارتریج][flash] می‌تواند دسترسی FlashRAM را در زمان اجرا تشخیص دهد. [هستهٔ زمان‌بندی][vi] در نبود مقدار ویژه زمان را محاسبه می‌کند.

**فقط در صورت مشاهدهٔ اختلاف تایمر** در یک مینی‌گیم تکرارپذیر مثل مسابقهٔ سگ‌های آبی، ابتدا زمان واقعی یک بازهٔ یکسان را با سرعت ۱۰۰٪ روی رام اصلی و پچ ثبت کن. اگر گوشی به سرعت عادی بازی نمی‌رسد، اول افت سرعت را حل کن. برای آزمون دوم فقط در تنظیمات همان رام پچ‌شده وارد Advanced شو، Use default VI refresh rate را بردار، VI refresh rate را روی `1485` بگذار و بازی را از ابتدا اجرا کن. این عدد واحد شمارش داخلی است و به نرخ نمایشگر گوشی ربط ندارد. اگر اختلاف رفع نشد گزینهٔ پیش‌فرض را دوباره فعال و بازی را راه‌اندازی کن. [گزینهٔ اندروید][slider]، [انتقال به هسته][config] و [اولویت تنظیم دستی][override]

### بررسی بعدی روی دستگاه

- از یک ذخیرهٔ آزمایشی، ثبت نام فارسی، خروج کامل، Start و بازخوانی را امتحان کن. پیش از تغییر قلم از داده‌ها خروجی بگیر.
- در هر دو قلم دفترچه، ساعت ۱۸، تعویض روز، انتخاب آیتم با آنالوگ، تغییر نقاب و نشانگر پاسخ را بررسی کن. در [سورس اصلی][pause] یک مسیر نمایش راهنمای تأیید ذخیره از عرض ۴۸ برای [بافت ۶۴ پیکسلی][texture] استفاده می‌کند. فعال بودن این مسیر در بازی عادی و اثر آن روی فارسی تأیید نشده است.
- برای هر ایراد، گوشی، GPU، نسخهٔ اندروید و FZ، پروفایل، قلم، محل دقیق، Start یا Resume و نتیجهٔ تکرار روی آمریکا و Redux را ثبت کن. اگر فقط پچ فارسی مشکل داشت، برای بررسی یک تصویر یا فیلم کوتاه و مراحل تکرار را نگه دار.
- دریافت سورس مبنا با `python3 tools/references.py --only fzurita/mupen64plus-ae zeldaret/mm --fetch` امکان‌پذیر است.

[lens]: https://github.com/mupen64plus-ae/mupen64plus-ae/issues/808#issuecomment-605728105
[darmani]: https://github.com/mupen64plus-ae/mupen64plus-ae/issues/999
[depth]: https://github.com/gonetz/GLideN64/issues/2647
[bubble]: https://github.com/mupen64plus-ae/mupen64plus-ae/issues/741#issuecomment-495946470
[flip]: https://github.com/mupen64plus-ae/mupen64plus-ae/issues/741#issuecomment-495993045
[hold]: https://github.com/mupen64plus-ae/mupen64plus-ae/issues/646#issuecomment-318620141
[cheat]: https://github.com/mupen64plus-ae/mupen64plus-ae/issues/816#issuecomment-621770240
[book]: https://github.com/mupen64plus-ae/mupen64plus-ae/issues/1006
[retro]: https://github.com/libretro/mupen64plus-libretro-nx/issues/247
[profiles]: https://github.com/fzurita/mupen64plus-ae/blob/f3c381bcc58e4adce897aba323193d3f407e30e3/app/src/main/assets/mupen64plus_data/profiles/emulation.cfg#L1-L54
[expansion]: https://github.com/fzurita/mupen64plus-ae/blob/f3c381bcc58e4adce897aba323193d3f407e30e3/app/src/main/res/xml/profile_emulation.xml#L13-L16
[paths]: https://github.com/fzurita/mupen64plus-ae/blob/f3c381bcc58e4adce897aba323193d3f407e30e3/app/src/main/java/paulscode/android/mupen64plusae/persistent/GamePrefs.java#L345-L351
[flat]: https://github.com/fzurita/mupen64plus-ae/blob/f3c381bcc58e4adce897aba323193d3f407e30e3/app/src/main/java/paulscode/android/mupen64plusae/persistent/GamePrefs.java#L749-L766
[owl]: https://github.com/zeldaret/mm/blob/c632c7afa7c1501e44cff42e5f45f8ef14d40b69/src/code/z_sram_NES.c#L1322-L1324
[erase]: https://github.com/zeldaret/mm/blob/c632c7afa7c1501e44cff42e5f45f8ef14d40b69/src/code/z_sram_NES.c#L1990-L2008
[db]: https://github.com/fzurita/mupen64plus-ae/blob/f3c381bcc58e4adce897aba323193d3f407e30e3/app/src/main/assets/mupen64plus_data/mupen64plus.ini#L7859-L7866
[lookup]: https://github.com/fzurita/mupen64plus-ae/blob/f3c381bcc58e4adce897aba323193d3f407e30e3/mupen64plus-core/upstream/src/main/rom.c#L183-L231
[flash]: https://github.com/fzurita/mupen64plus-ae/blob/f3c381bcc58e4adce897aba323193d3f407e30e3/mupen64plus-core/upstream/src/device/cart/cart.c#L137-L191
[vi]: https://github.com/fzurita/mupen64plus-ae/blob/f3c381bcc58e4adce897aba323193d3f407e30e3/mupen64plus-core/upstream/src/device/rcp/vi/vi_controller.c#L143-L159
[slider]: https://github.com/fzurita/mupen64plus-ae/blob/f3c381bcc58e4adce897aba323193d3f407e30e3/app/src/main/res/xml/preferences_game.xml#L290-L302
[config]: https://github.com/fzurita/mupen64plus-ae/blob/f3c381bcc58e4adce897aba323193d3f407e30e3/app/src/main/java/paulscode/android/mupen64plusae/jni/NativeConfigFiles.java#L121
[override]: https://github.com/fzurita/mupen64plus-ae/blob/f3c381bcc58e4adce897aba323193d3f407e30e3/mupen64plus-core/upstream/src/main/main.c#L1534-L1548
[pause]: https://github.com/zeldaret/mm/blob/c632c7afa7c1501e44cff42e5f45f8ef14d40b69/src/overlays/kaleido_scope/ovl_kaleido_scope/z_kaleido_scope_NES.c#L994-L1016
[texture]: https://github.com/zeldaret/mm/blob/c632c7afa7c1501e44cff42e5f45f8ef14d40b69/assets/xml/interface/icon_item_jpn_static.xml#L12
