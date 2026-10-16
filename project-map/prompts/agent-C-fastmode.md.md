# مستند کامل فایل `prompts/agent-C-fastmode.md`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · تاریخ 2026-10-16

## ۱) شناسنامه

| مورد | مقدار |
|---|---|
| مسیر نسبی | `prompts/agent-C-fastmode.md` |
| تعداد خطوط واقعی | ۳۸ |
| نوع فایل | Markdown — پرامپت عملیاتی عامل C برای فاز «Fast Mode» (کارت FC) |
| جایگاه در پکیج | خارج از پکیج پایتونی؛ هم‌خانوادهٔ `prompts/agent-*-fastmode.md` |
| خلاصهٔ یک‌خطی نقش | دستور کار Agent C در Fast Mode: ساخت quick بدون npm/venv (تا M2) + حلقهٔ ویرایش چت LIVE_EDITING (تا M3) — قلب تجربهٔ AI Studio |

## ۲) جایگاه در معماری

این سند قرارداد مأموریت عامل C — مالک ناحیهٔ اجرا (`session`، `executor`، `jobs`، `repair`، `toolchain`، `projects`، `editor`) — در Fast Mode است و دو ستون تجربهٔ کارفرما را می‌سازد: (۱) build quick بدون npm/venv با frontend SSR از ۱۰ قالب wheel، (۲) حلقهٔ ویرایش چت با state جدید `LIVE_EDITING` و رویدادهای `edit_started/patched/rebuilt/preview_ready`. خروجی اجرای آن (کارنامهٔ worklog): `modules/quickbuild.py`، `live_edit` و مسیر quick در toolchain/session که در 5.13.0 منتشر شد؛ بعدها فیکس 8486d8c (Task 25-Bis) سیگنال `_is_quick_build` را به `program.json` (source.depth/target.no_venv) منتقل کرد چون سیگنال «import پروفایل quick» مسیر SSR را به همهٔ پروژه‌ها گسترش داده بود — یعنی سند مرز «چه کسی تصمیم quick می‌گیرد» را روشن نکرده بود و اجرا ناچار به فیکس شد. خط ۱۵ خط پایهٔ build را ~۱۵–۴۰ کال / ۲۵–۷۰ دقیقه (venv + pip + npm/vite + repair) ثبت می‌کند. بازبینی‌گر D است؛ Budget از A قرض است (تغییر قرارداد → issue، خط ۳۸).

## ۳) وابستگی‌ها (import ها)

فایل Markdown است؛ import ندارد. وابستگی‌های مفهومی:

| واردشده/ارجاع | از کجا | دقیقاً برای چه |
|---|---|---|
| `docs/fast-mode-spec.md` | main | مرجع اجباری: جدول بودجه، اهرم‌ها، تعریف «تمام» در quick |
| `BitEngineX/Lazarus-CMS` + PAT | اکانت گیت‌هاب جدید (از ۲۰۲۶-۱۰-۱۵) | کلون/push؛ منقضی‌کردن `MohannaFateh/Lazarus-CMS` |
| ناحیهٔ C: `session`، `executor`، `jobs`، `repair`، `toolchain`، `projects`، `editor` | `src/lazarus/modules/*` و engine | مالکیت Agent C |
| پرچم `no_venv` پروفایل quick (عامل A) | `engine/profiles/` | سیگنال build بدون venv (خط ۲۰) |
| `runtime agent` wiring مالک (پس از merge T0) | `modules/runtime_agent.py` + `toolchain.py` | runtime agent سقف‌دار در quick (خط ۲۲) |
| `Budget` عامل A (≤۸ کال / ۷۲۰ ثانیه برای build) | `engine/lib.py` | بودجهٔ مرحلهٔ build (خط ۲۳) |
| `editor` + `session`/`jobs` + UI رویدادها (عامل D) | modules + web | حلقهٔ ویرایش چت و مصرف UI (خطوط ۲۶–۲۹) |
| دو دروازه: pytest + selftest آفلاین | CI/selftest | شرط سبزی PR |
| flask/sqlite + ۱۰ قالب wheel | وابستگی‌های lazarus-cms | جایگزین venv/npm در quick |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| هدف تجربه | قرارداد | Google AI Studio: زیر ~۲۰۰۰ ثانیه یک نسخه؛ ویرایش با چت (نقل مالک ۲۰۲۶-۱۰-۱۲) | شمال قطب‌نمای FC |
| خط پایهٔ build | آماره | ~۱۵–۴۰ کال / ۲۵–۷۰ دقیقه (venv + pip + npm/vite + repair) | توجیه build quick |
| قیدهای تیمی | لیست | Standard دست‌نخورده؛ ISA ۲۷ opcode ثابت؛ سرویس API جدید ممنوع؛ دو دروازه سبز | مرزهای ممنوعه |
| build quick | قرارداد | «بدون venv و بدون npm/vite» — پایتون موجود + flask/sqlite خود lazarus-cms؛ SSR از ۱۰ قالب wheel؛ مصرف `no_venv` پروفایل A | ستون ۱ FC |
| repair سقف‌دار | عدد | حداکثر ۲ دور در quick؛ خطای باقی‌مانده ثبت و به UI می‌رود؛ «هرگز build را بلوکه نمی‌کند» | مهار حلقهٔ repair |
| runtime agent سقف‌دار | اعداد | ۲ دور و ≤۴ کال (پس از merge T0)؛ «تمام» = همهٔ روت‌ها بدون 500 + smoke سبز | مهار حلقهٔ runtime agent |
| بودجهٔ build quick | اعداد | ≤۸ کال / ۷۲۰ ثانیه از Budget A + تلمتری هر زیرگام | دروازهٔ زمان build |
| ویرایش چت — مرز | قانون | `editor` پچ هدفمند می‌زند (فایل/صفحهٔ لمس‌شده)؛ «blueprint بازنویسی نمی‌شود» | مرز معماری edit vs rebuild |
| سقف هر ویرایش | اعداد | ≤۲ کال / ۱۲۰ ثانیه؛ فقط صفحه‌های لمس‌شده rebuild داغ؛ smoke دوباره | بودجهٔ edit (مطابق بودجهٔ quick: edit 120s/≤2 کال) |
| state جدید | قرارداد | `LIVE_EDITING` در `session`/`jobs`؛ هر پیام یک job کوچک با تلمتری مستقل؛ استریم پیشرفت مثل stageهای فعلی | ستون ۲ FC |
| رویدادهای UI | لیست | `edit_started/patched/rebuilt/preview_ready` با ETA — «عامل D مصرف می‌کند» | قرارداد صدا برای UI |
| بنچمارک | اعداد | build quick فیک زیر ۷۲۰ ثانیه؛ ویرایش فیک زیر ۱۲۰ ثانیه — «زمان‌ها در گزارش ثبت شود» | DoD محلی |
| مایلستون‌ها | تاریخ | M2 = ۱۸ اکتبر (build quick)؛ M3 = ۲۰ اکتبر (حلقهٔ ویرایش)؛ شروع `/claim FC` | ضرب‌الاجل‌ها |
| الگوی PR | قرارداد | `[C][FM]` با `Part of #<epic>`؛ بازبینی‌گر: D | پروتکل |

## ۵) کلاس‌ها و توابع

صادق نیست — سند دستور کار است. فهرست وفادار بخش‌ها:

| خطوط | بخش | خلاصهٔ وفادار |
|---|---|---|
| ۱–۴ | عنوان + هویت + مرجع | «پرامپت Agent C — Fast Mode (FC)»؛ هویت C: مالک ناحیهٔ اجرا (۷ فهرست)؛ مرجع اجباری `docs/fast-mode-spec.md` با تأکید ویژهٔ «تعریف "تمام" در quick همان‌جاست» |
| ۶–۱۱ | دسترسی گیت‌هاب جدید | ریپوی `BitEngineX/Lazarus-CMS`؛ کلون با PAT؛ منقضی‌بودن مخزن قدیمی؛ محرمانگی توکن |
| ۱۳–۱۵ | زمینهٔ مشترک | نقل مالک؛ خط پایهٔ build؛ چهار قید تیمی |
| ۱۹–۲۳ | مأموریت بخش ۱ — ساخت quick بدون npm/venv (تا M2) | ۴ بند: (۱) `toolchain.build()` مسیر quick بدون venv/npm/vite با SSR از قالب‌های wheel و مصرف `no_venv` از پروفایل A؛ (۲) repair سقف‌دار ۲ دور، خطا به UI ولی بلوکه‌نکردن build؛ (۳) runtime agent سقف‌دار (۲ دور/≤۴ کال پس از T0) با تعریف «تمام»: همهٔ روت‌ها بدون 500 + smoke سبز؛ (۴) Watchdog و Budget (≤۸ کال/۷۲۰ ثانیه) با تلمتری هر زیرگام |
| ۲۵–۲۹ | مأموریت بخش ۲ — حلقهٔ ویرایش چت (تا M3، «قلب تجربهٔ AI Studio») | ۴ بند: (۱) ورودی = پیام بعدی کاربر در چت وقتی سایت زنده است → پچ هدفمند `editor` بدون بازنویسی blueprint؛ (۲) سقف ≤۲ کال/۱۲۰ ثانیه + rebuild داغ فقط صفحه‌های لمس‌شده + smoke مجدد runtime؛ (۳) state `LIVE_EDITING` + job کوچک هر پیام با تلمتری مستقل + استریم پیشرفت؛ (۴) رویدادهای `edit_started/patched/rebuilt/preview_ready` با ETA برای D |
| ۳۱–۳۴ | DoD | تست‌های بدون API (build quick کامل با فیک فایل‌سیستم؛ degrade در سقف؛ چرخهٔ کامل ویرایش پچ→rebuild→smoke)؛ بنچمارک محلی (زیر ۷۲۰s و زیر ۱۲۰s ثبت در گزارش)؛ دو دروازه سبز؛ PR `[C][FM]` با بازبینی‌گر D |
| ۳۶–۳۸ | مایلستون و پروتکل | M2/M3؛ `/claim FC`؛ «فقط ناحیهٔ خودت»؛ تغییر قرارداد Budget → issue |

## ۶) پوشش ترتیبی فایل (هیچ بازه‌ای جا نیفتد)

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۴ | هویت C و مرجع اجباری | مرز ناحیهٔ اجرا + تعریف «تمام» فقط در spec |
| ۵ | خط خالی | — |
| ۶–۱۱ | مهاجرت گیت‌هاب + قاعدهٔ توکن | بند ثابت تیم fastmode |
| ۱۲–۱۵ | زمینهٔ مشترک + خط پایهٔ build + قیدها | توجیه دو ستون FC |
| ۱۶–۲۳ | بخش ۱: build quick (۴ بند) | ستون اول تجربهٔ AI Studio — ساخت سریع |
| ۲۴–۲۹ | بخش ۲: حلقهٔ ویرایش چت (۴ بند) | ستون دوم — ویرایش پس از انتشار |
| ۳۰–۳۴ | DoD سه‌بندی + بازبینی‌گر D | اتمام قابل راستی‌آزمایی |
| ۳۵–۳۸ | مایلستون‌ها M2/M3 + پروتکل | زمان‌بندی و مرز مالکیت Budget |

## ۷) بازبینی سخت‌گیرانه

- **خط ۲۰ — تخصیص دوگانهٔ سیگنال quick، ریشهٔ باگ ادغام:** «مصرف پرچم `no_venv` از پروفایل quick (عامل A)» + اجرای واقعی نشان داد C سیگنال دوم `_is_quick_build` را «import ماژول پروفایل quick + NO_VENV ماژولی» ساخت؛ بعد از merge FA هر پروژهٔ بدون `frontend/package.json` وارد مسیر SSR شد (worklog Task 25-Bis: ۷ تست `test_runtime_repair.py` قرمز با failed=='ssr' به‌جای 'import'). سند مرز «تصمیم‌گیری quick بر چه مبنایی» را نگفته بود — فیکس: هر دو سیگنال از `program.json` (source.depth/target.no_venv). مهم‌ترین درس فرایندی این سند.
- **خط ۲۳ vs spec نهایی — بودجهٔ build ۷۲۰ ثانیه:** «≤۸ کال / ۷۲۰ ثانیه»؛ در بازبینی Task 25-Bis ادعای نگاشت D «build 90 + install 960=720+240» بحث شد و نهایتاً در 5.13.0 کلید `edit:120` به `stage_budgets` اضافه شد (PR #14) و بدهی «تلفیق دو سیستم بودجهٔ موازی (lib.Budget عامل A ↔ modules/budget.py عامل C)» ثبت شد. یعنی این سند بودجهٔ خود را به سیستم A گره زد ولی C در ناحیهٔ خودش سیستم بودجهٔ دیگری ساخت — تعارض قراردادی که سند پیش‌بینی نکرده بود.
- **خط ۲۲ — تعریف «تمام» وابسته به spec:** «همهٔ روت‌ها بدون 500 + smoke سبز» اینجا هم هست ولی سند می‌گوید تعریف اصلی در `docs/fast-mode-spec.md` است — دوبه‌یک احتمالی در آینده اگر spec عوض شود.
- **خط ۹ — PAT در URL:** همان ریسک عملیاتی خانوادهٔ fastmode (توکن در shell history/remote config).
- **خط ۲۹ — ETA بدون منبع محاسبه:** «رویدادها با ETA» — مبنای تخمین ETA (میانگین تاریخی؟ کالیبراسیون؟) تعریف نشده؛ در اجرا ETA ساده/ثابت شد. (ابهام کوچک)
- **TODO/کد مرده/خطای منطقی دیگر:** یافت نشد.

## ۸) اتصال‌ها

- **چه چیزهایی به آن ارجاع می‌دهند:** `prompts/agent-A-fastmode.md` (Budget + پروفایل no_venv) و `prompts/agent-D-fastmode.md` (مصرف‌کنندهٔ رویدادهای ویرایش در UI)؛ epic/issueهای FC؛ worklog Task 25–29 (پیاده‌سازی FC + فیکس 8486d8c + 5.13.1/2/3). Grep در `src/` و `tests/` نتیجه ندارد.
- **این فایل به چه چیزهایی ارجاع می‌دهد:** `docs/fast-mode-spec.md`؛ فایل‌های ناحیهٔ C (`session.py`، `executor`، `jobs.py`، `repair`، `toolchain.py`، `projects`، `editor` — سندهای project-map: `quickbuild.py.md`، `runtime.py.md`)، `modules/runtime_agent.py` (T0)، `engine/lib.py` (Budget)، پروفایل quick (`engine/profiles/`)، ۱۰ قالب wheel، رویدادهای UI، دو دروازهٔ تست.
