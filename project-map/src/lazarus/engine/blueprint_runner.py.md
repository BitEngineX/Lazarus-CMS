# مستند کامل فایل `src/lazarus/engine/blueprint_runner.py`
> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر نسبی | `src/lazarus/engine/blueprint_runner.py` |
| تعداد خطوط واقعی | ۲۵۲ خط + سطر پایانی (لیست مرجع: ۲۵۲) |
| نوع فایل | Python — رانر CLI مرحلهٔ Blueprint |
| جایگاه در پکیج | پوستهٔ خط فرمانِ `blueprint_engine`؛ اجرا با `python -m lazarus.engine.blueprint_runner` (فقط از `src/`؛ اجرای مستقیم فایل به دلیل import نسبی می‌میرد — docstring خط ۸–۱۱) |
| نقش یک‌خطی | خواندن proposal.json، گذراندن گیت تأیید کاربر، صدا زدن build_blueprint/quick_blueprint با بودجه و گزینه‌ها، و چاپ گزارش کامل blueprint + تفسیر واحدهای شکست‌خورده |

## ۲) جایگاه در معماری

این فایل هیچ منطق تولیدی ندارد («Thin shell around blueprint_engine»، خط ۵)؛ کارش ترجمهٔ CLI به فراخوانی موتور است. در پایپ‌لاین محصول، session.py مسیر وب را پوشش می‌دهد و این رانر ابزار توسعه‌دهنده/مدیر است: resume پس از قطعی quota، `--only` برای اجرای تک‌مرحله، `--validate-only` برای بازبینی محلی رایگان، `--quick` برای مود Fast. گیت تأیید پراپوزال (خط ۱۲۷–۱۳۲ و ۲۰۹–۲۱۶) یک تصمیم ایمنی محصولی است: ساختن از پراپوزال تأییدنشده باید صریح با `--yes-unconfirmed` فورس شود. خروجی نهایی همان `json/blueprint.json` است که کامپایلر می‌خواند.

## ۳) وابستگی‌ها

| واردشده | از کجا | برای چه |
|---|---|---|
| `argparse` | stdlib (خط ۲۴) | پارس فلگ‌ها |
| `os` | stdlib (خط ۲۵) | `os.path.exists` در `_load` |
| `sys` | stdlib (خط ۲۶) | import شده اما در بدنهٔ فایل استفاده نمی‌شود (مدعای بازبینی: کد مردهٔ جزئی) |
| `time` | stdlib (خط ۲۷) | `time.time()` برای زمان‌سنجی Done |
| `lib` | `.` (خط ۳۱) + فراخوانی `lib.utf8_console()` (خط ۳۳) | فورس UTF-8 کنسول ویندوز پیش از هر چاپ («کنسول ویندوز پیش‌فرض cp1252 است و روی خروجی فارسی می‌میرد»، کامنت ۲۹–۳۰) |
| `BLUEPRINT_PATH`, `QUICK_DEFAULT_MAX_CALLS`, `QUICK_DEFAULT_MAX_SECONDS`, `STAGES`, `blueprint_report`, `build_blueprint`, `load_blueprint`, `quick_blueprint`, `remaining_units`, `save_blueprint`, `validate` | `.blueprint_engine` (خط ۳۵–۴۷، `noqa: E402` چون بعد از utf8_console) | کل سطح کار CLI — همان قرارداد re-export facade (خط ۳۵–۳۶ docstring blueprint_engine: «blueprint_runner.py:36 explicit names») |
| `STATS`, `AIError` | `.lib` (خط ۴۸) | شمارنده‌های requests/retries در پیام Done؛ گرفتن خطای API |
| `PROPOSAL_PATH`, `load_proposal` | `.proposal_engine` (خط ۴۹) | مسیر پیش‌فرض ورودی و لود پراپوزال |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار | نقش |
|---|---|---|---|
| docstring (خط ۱–۲۰) | str | راهنمای ۶ فرمان نمونه | سند usage داخل فایل |
| `RULE` (خط ۵۱) | str | `"=" * 62` | خط‌کش جداکنندهٔ بخش‌های گزارش |

## ۵) کلاس‌ها و توابع

### `_load(path: str) -> dict` — خطوط ۵۴–۵۷
- **ورودی:** مسیر proposal.
- **خروجی:** dict پراپوزال از `load_proposal`.
- **raises:** `SystemExit(f"  No proposal at {path}")` اگر فایل نیست.
- **منطق:** چک وجود + لود.

### `show_report(data: dict) -> None` — خطوط ۶۰–۱۱۵
- **ورودی:** blueprint بارگذاری‌شده.
- **خروجی:** چاپ گزارش چندبندی؛ بازگشت None.
- **raises:** KeyError اگر ساختار data فاسد باشد (مثلاً بدون `progress`).
- **منطق گام‌به‌گام:**
  1. `blueprint_report(data)` و `source` (خط ۶۱–۶۲).
  2. هدر با RULE و `project_name` یا "BLUEPRINT" (۶۴–۶۶).
  3. سطر شمارش: modules/classes/enums (۶۷–۶۸)؛ سطر قراردادها: `contracted/methods` (۶۹)؛ سطر tables/screens/endpoints/use_cases (۷۰–۷۱).
  4. **بخش FAST MODE (۷۳–۷۹):** اگر `report["quick"]` هست: `N call(s) | Ns | DEGRADED|complete` و حداکثر ۶ reason اول با پیشوند `~`.
  5. **بخش Validation (۸۱–۹۰):** status + شمار خطا/هشدار؛ سپس تا ۱۲ issue با تگ `!` (غیر هشدار) یا `~` (هشدار) به قالب `[unit] detail`؛ اگر بیشتر، `... and N more`.
  6. **بخش failed (۹۲–۱۱۰):** دو دسته: `waiting` = رکوردهای dict با `transient` (منتظر quota — «they will be retried in full on the next run»، حداکثر ۴ نام) و `stuck` = بقیه («failed on their own merits»، حداکثر ۸ با `x{attempts}: {reason}`؛ رکورد غیر-dict هم پشتیبانی می‌شود — `reason`/`attempts` پیش‌فرض می‌گیرد، خط ۱۰۸–۱۰۹).
  7. **سطر پایانی (۱۱۲–۱۱۵):** `N units built, N calls used` + `~N units left` یا `nothing left to build` + RULE.

### `quick(args) -> None` — خطوط ۱۱۸–۱۵۳
- **ورودی:** namespace args (`proposal`, `out`, `max_calls`, `max_seconds`, `yes_unconfirmed`).
- **خروجی:** None؛ عوارض: نوشتن blueprint در `args.out`، چاپ.
- **raises:** `SystemExit` روی پراپوزال تأییدنشده بدون فلگ.
- **منطق:** گیت تأیید (`user_confirmed` یا `confirmed`، خط ۱۲۷)؛ هدر `BUILDING BLUEPRINT - FAST MODE` + مسیرها + بودجه (۱۳۴–۱۳۹)؛ `quick_blueprint(proposal, path=args.out, proposal_path=args.proposal, max_calls, max_seconds, progress=print(flush=True))` (۱۴۲–۱۴۹؛ بدون `should_stop` — در CLI توقف با Ctrl+C است)؛ پیام `Done in Ns (N requests, N retries)` از STATS (۱۵۱–۱۵۲)؛ `show_report` (۱۵۳).

### `main() -> None` — خطوط ۱۵۶–۲۴۸
- **ورودی:** argv.
- **منطق گام‌به‌گام:**
  1. **پارس فلگ‌ها (۱۵۷–۱۸۸):** `--proposal` (پیش‌فرض PROPOSAL_PATH)، `--out` (پیش‌فرض BLUEPRINT_PATH)، `--quick` (help با پیش‌فرض‌های QUICK interpolated: «one model call, at most 12 pages, degrade instead of retry»)، `--max-seconds` (فقط quick)، `--resume` («explicit form of the default: skip units already built»)، `--fresh` (دور انداختن blueprint موجود)، `--retry-failed`، `--only` با `choices=STAGES`، `--max-calls`، `--validate-only` (بازاعتبارسنجی محلی رایگان)، `--report` (فقط گزارش)، `--yes-unconfirmed` (با توضیح صادقانهٔ ریسک: «blueprint may describe a project nobody agreed to»).
  2. **`--report` (۱۹۰–۱۹۲):** `show_report(load_blueprint(args.out))` و return.
  3. **`--validate-only` (۱۹۴–۲۰۰):** load، `validate(data)`، `save_blueprint` (نتیجهٔ اعتبارسنجی در فایل ذخیره می‌شود)، چاپ `N errors, N warnings`، `show_report`، return — بدون یک کال API.
  4. **`--quick` (۲۰۲–۲۰۶):** پر کردن پیش‌فرض‌های بودجه از QUICK_DEFAULT_* اگر کاربر نداده (`args.max_calls or ...`)؛ فراخوانی `quick(args)`؛ return.
  5. **مسیر استاندارد (۲۰۸–۲۴۴):** `_load` + همان گیت تأیید با کامنت ۲۱۱–۲۱۲ («هشداری که اجرا نادیده می‌گرفت تئاتر بود: build دقیقاً مثل تأیید کاربر پیش می‌رفت» — یعنی تأیید باید hard-gate باشد نه هشدار)؛ هدر `BUILDING BLUEPRINT` + بودجه اگر هست؛ `build_blueprint(proposal, path=args.out, proposal_path, resume=not args.fresh, retry_failed, max_calls, only, progress=print)` در try؛ `except AIError`: پیام «Could not build the blueprint» + «چک‌پوینت روی دیسک سالم است - rerun to continue» + `SystemExit(1)`؛ `except KeyboardInterrupt`: پیام توقف + `SystemExit(130)`.
  6. **پایان (۲۴۶–۲۴۸):** پیام Done با STATS + `show_report(data)`.
- **عوارض جانبی/IO:** خواندن proposal/blueprint، نوشتن blueprint (در validate-only و دو مسیر build)؛ در مسیر استاندارد ۴۰–۹۰ کال مدل در عمق call chain.

### بلوک `if __name__ == "__main__":` — خطوط ۲۵۱–۲۵۲
`main()`.

## ۶) پوشش ترتیبی فایل

| خطوط | چی هست | چرا |
|---|---|---|
| ۱–۲۰ | docstring + ۶ فرمان نمونه + یادداشت import نسبی | usage و محدودیت اجرا |
| ۲۲–۳۳ | importهای stdlib + `lib.utf8_console()` | UTF-8 ویندوز پیش از هر import چاپ‌کننده |
| ۳۵–۴۹ | importهای blueprint_engine (E402) + lib + proposal_engine | سطح کار |
| ۵۱ | RULE | قالب گزارش |
| ۵۴–۵۷ | `_load` | گارد نبود proposal |
| ۶۰–۱۱۵ | `show_report` | گزارش‌دهی خوانا با تفکیک quick/validation/failed-waiting/failed-stuck |
| ۱۱۸–۱۵۳ | `quick()` | مسیر Fast Mode CLI |
| ۱۵۶–۲۴۸ | `main()` — پارس، سه شاخهٔ report/validate-only/quick، مسیر استاندارد با گیت تأیید و خطاها | نقطهٔ ورود |
| ۲۵۱–۲۵۲ | `__main__` | اجرای ماژول |

## ۷) بازبینی سخت‌گیرانه

- **`import sys` استفاده نمی‌شود (خط ۲۶):** کد مردهٔ جزئی؛ حذف‌پذیر.
- **دوبار تکرار گیت تأیید (خط ۱۲۷–۱۳۲ در `quick` و ۲۰۹–۲۱۶ در `main`):** دو نسخهٔ تقریباً یکسان از SystemExit — بدهی DRY کوچک؛ اگر پیام/شرط در آینده تغییر کند ریسک واگرایی.
- **`--quick` با `--only` یا `--resume` ساکت نادیده گرفته می‌شود (خط ۲۰۲–۲۰۶):** quick path به هیچ‌کدام توجه نمی‌کند و همیشه از صفر overwrite می‌کند (قرارداد quick_blueprint)؛ CLI هشداری دربارهٔ فلگ‌های بی‌اثر نمی‌دهد — ابهام UX.
- **در `--validate-only` نتیجهٔ validate روی فایل ذخیره می‌شود (خط ۱۹۷):** یعنی «فقط چک کن» عملاً status/blueprint را بازنویسی می‌کند؛ رفتار درست اما نام فلگ کمی گمراه‌کننده.
- **`time.time()` به‌جای monotonic (خط ۱۴۱، ۲۲۶):** برای گزارش Done بی‌خطر؛ فقط با تغییر ساعت سیستم جابجا می‌شود.
- **دسترسی مستقیم `data["progress"]["failed"]` در show_report (خط ۹۲):** KeyError روی blueprint فاسد/قدیمی — show_report برای `quick` دفاعی است ولی برای progress نه.
- **پیام خطای منسوخ‌شدهٔ docstring (خط ۱۰–۱۱):** «python blueprint_runner.py now fails…» سند رفتار است نه کد؛ درست و مطابق import نسبی.
- **TODO/ریسک امنیتی:** یافت نشد؛ گیت `--yes-unconfirmed` با توضیح ریسک، تصمیم ایمنی درستی است.

## ۸) اتصال‌ها

**چه کسی این را می‌خواند/صدا می‌زند:** کاربر ترمینال با `python -m lazarus.engine.blueprint_runner` (docstring خط ۱۳–۱۹)؛ در tests/ هیچ تستی مستقیم این فایل را import نمی‌کند (Grep: `blueprint_runner` فقط در docstring/سند)، اما `tests/test_runner_hygiene.py` قراردادهای بهداشتی رانرها (مثل سبک import و utf8_console) را روی آن قفل می‌کند.

**این چه چیزی را می‌خواند/صدا می‌زند:** `blueprint_engine` (BLUEPRINT_PATH/STAGES/validate/build/quick/report/remaining/load/save)، `lib` (utf8_console، STATS، AIError)، `proposal_engine` (PROPOSAL_PATH، load_proposal). فایل‌های دیسکی: `json/proposal.json` و `json/blueprint.json` (پیش‌فرض‌ها در engine/paths).
