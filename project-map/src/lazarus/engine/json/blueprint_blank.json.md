# مستند کامل فایل `src/lazarus/engine/json/blueprint_blank.json`
> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر نسبی | `src/lazarus/engine/json/blueprint_blank.json` |
| تعداد خطوط واقعی | ۳۹ خط (+ سطر پایانی؛ کلید سطح بالا: ۸) |
| نوع فایل | JSON — قالب/اسکلت (template) blueprint خالی |
| جایگاه در پکیج | داخل `engine/json/` کنار `proposal_blank.json` و `program_blank.json`؛ آدرس‌دهی شده از `engine/paths.py` با `paths.template("blueprint_blank.json")` در `blueprint_store.py:24` (ثابت `BLANK_PATH`) |
| نقش یک‌خطی | شکلِ صفرِ هر blueprint: قرارداد کامل کلیدها برای `blank_blueprint()`، fallback امن `load_blueprint()` و پرکردن کلیدهای اسکیمای جدیدتر روی چک‌پوینت‌های قدیمی |

## ۲) جایگاه در معماری

این فایل «schema-of-record» مرحلهٔ Blueprint است. مصرف مستقیم آن فقط یک تابع است — `blueprint_store.blank_blueprint()` (خط ۷۱–۷۳: `open(BLANK_PATH)` + `json.load`) — اما سه مصرف‌کنندهٔ غیرمستقیم مهم دارد: (۱) `build_blueprint` در `blueprint_engine.py` با `blank_blueprint()` شروع می‌کند وقتی resume=False؛ (۲) `quick_blueprint` همیشه با `blank_blueprint()` شروع می‌کند؛ (۳) `load_blueprint` (خط ۷۷–۹۴ store) وقتی فایل چک‌پوینت نبود/خراب بود/دیکشنری بدون `progress` بود به همین قالب برمی‌گردد، و برای «چک‌پوینت قدیمی» همهٔ کلیدهای قالب را با `setdefault` به data تزریق می‌کند («Fill in anything a newer schema added, so an old checkpoint still loads»، خط ۸۸–۹۱). یعنی هر کلیدی که اینجا باشد، پروژهٔ خود را در تحمل خطا و مهاجرت اسکیما دارد.

## ۳) وابستگی‌ها (ارجاع‌های مفهومی — فایل داده است)

| ارجاع/مصرف | از کجا | برای چه |
|---|---|---|
| `paths.template("blueprint_blank.json")` → `BLANK_PATH` | `blueprint_store.py:24` | تنها نقطهٔ اتصال فایل به کد |
| `blank_blueprint()` | `blueprint_store.py:71–73` | بازکردن و parse |
| `load_blueprint(path)` fallback | `blueprint_store.py:82–91` | FileNotFound/JSONDecodeError/OSError/بدون progress ← این قالب؛ سپس setdefault کلیدها |
| `build_blueprint(..., resume=False)` / `quick_blueprint` | `blueprint_engine.py:195`، `:505` | شروع از صفر |
| `--fresh` CLI | `blueprint_runner.py:232` (`resume=not args.fresh`) | مسیر کاربر برای blank |
| کلیدهای هم‌نام | `blueprint_report`/`validate`/`compiler_engine` | گزارش، اعتبارسنجی و کامپایلر این شاخه‌ها را می‌خوانند (`architecture`, `enums`, `classes`, `data_model`, `ui`, `api`, `use_cases`, `validation`) |

## ۴) ثابت‌ها و متغیرهای سطح ماژول — هر کلید JSON با نوع و معنا

| کلید (مسیر کامل) | نوع مقدار اولیه | معنا |
|---|---|---|
| `schema_version` | int = 1 | نسخهٔ اسکیمای blueprint؛ برای مهاجرت‌های آینده |
| `source` | object | متادیتای منشأ |
| `source.proposal_path` | null | مسیر پراپوزال ورودی (در `build_blueprint`/`quick_blueprint` پر می‌شود) |
| `source.project_name` | null | نام پروژه از `project_brief` (پیش‌فرض "(unknown)" در کد) |
| `source.project_type` | null | نوع پروژه از brief |
| `source.proposal_score` | null | وضعیت audit پراپوزال |
| `source.built_at` | null | مهر زمانی ساخت (`time.strftime("%Y-%m-%d %H:%M:%S")`) — در quick با `"mode": "quick"` هم تکمیل می‌شود |
| `progress` | object | لجر چک‌پوینت |
| `progress.completed` | [] | کلیدهای واحد/مرحلهٔ تمام‌شده (مثل "context"، "inventory:mod_1"، "quick") |
| `progress.failed` | {} | کلید→رکورد شکست (reason/attempts/transient) |
| `progress.calls_used` | 0 | هزینهٔ عمرِ کال |
| `progress.updated_at` | null | مهر آخرین ذخیره |
| `design_context` | null | خروجی مرحلهٔ ۱ (context تقطیرشدهٔ پراپوزال) |
| `architecture` | object | خروجی مرحلهٔ ۲ |
| `architecture.style` | null | سبک معماری |
| `architecture.layers` | [] | لایه‌ها (id/responsibility/…) |
| `architecture.modules` | [] | ماژول‌ها — پیشران مراحل ۳ و api |
| `enums` | [] | enumها (id/values) |
| `classes` | [] | کلاس‌ها (id/stereotype/module/purpose/methods/…) |
| `data_model` | object | مدل فیزیکی |
| `data_model.tables` | [] | جدول‌های مرحلهٔ ۶ |
| `ui` | object | لایهٔ UI |
| `ui.screens` | [] | صفحه‌ها (سقف quick: ۱۲) |
| `api` | object | لایهٔ API |
| `api.endpoints` | [] | endpointها (method/path/…) |
| `use_cases` | [] | یوزکیس‌های مرحلهٔ ۸ |
| `validation` | object | وضعیت اعتبارسنجی |
| `validation.status` | str = "not run" | not run / ok / partial / failed |
| `validation.checked_at` | null | مهر آخرین validate |
| `validation.issues` | [] | فهرست issueها (unit/severity/detail) |

## ۵) کلاس‌ها و توابع

- ندارد — فایل JSON دادهٔ خالص است. (منطق مصرف‌کننده در بخش ۲ آمده: `blank_blueprint`/`load_blueprint`/دو مسیر build.)

## ۶) پوشش ترتیبی فایل

| خطوط | چی هست | چرا |
|---|---|---|
| ۱–۲ | `{` + `schema_version: 1` | قفل نسخهٔ اسکیما |
| ۳–۹ | بلاک `source` با ۵ کلید null | متادیتای منشأ |
| ۱۰–۱۵ | بلاک `progress` | لجر چک‌پوینت (completed/failed/calls_used/updated_at) |
| ۱۶ | `design_context: null` | جایگاه مرحلهٔ ۱ |
| ۱۷–۲۱ | بلاک `architecture` (style/layers/modules) | جایگاه مرحلهٔ ۲ |
| ۲۲–۲۳ | `enums` و `classes` | جایی که مراحل ۳–۴ می‌ریزند |
| ۲۴–۲۶ | بلاک `data_model.tables` | مرحلهٔ ۶ |
| ۲۷–۲۹ | بلاک `ui.screens` | مرحلهٔ ۷ |
| ۳۰–۳۲ | بلاک `api.endpoints` | مرحلهٔ api |
| ۳۳ | `use_cases` | مرحلهٔ ۸ |
| ۳۴–۳۸ | بلاک `validation` (status="not run"/checked_at/issues) | قرارداد fail-closed: پیش از اجرا هیچ‌وقت «ok» نیست |
| ۳۹–۴۰ | `}` پایانی | — |

## ۷) بازبینی سخت‌گیرانه

- **`load_blueprint` برای سازگاری پسین فقط `setdefault` سطح اول + `progress` را عمیق می‌کند (store خط ۸۹–۹۴):** اگر اسکیمای آینده زیرشیئی مثل `data_model` کلید جدید بگیرد، `setdefault` سطح اول کل `data_model` را عوض نمی‌کند (چون از قبل dict موجود می‌آید) و کلید جدید درون آن به چک‌پوینت‌های قدیمی تزریق نمی‌شود؛ این قالب نمی‌تواند آن را حل کند — مهاجرت نسخهٔ آینده باید صریح بنویسد. (`schema_version` همین حالا خوانده نمی‌شود — Grep: هیچ مصرفی در src ندارد.)
- **`schema_version = 1` و هیچ reader:** کلید آینده‌نگر است اما هنوز هیچ منطق نسخه‌بندی به آن گره نخورده؛ اگر روزی v2 شود بدون dispatcher، setdefault کلیدهای v2 را به چک‌پوینت‌های v1 می‌ریزد — بدهی کوچک، ثبت‌شده.
- **`progress.failed` به‌صورت object و `completed` به‌صورت list:** این عدم‌تقارن عمدی است (رکورد در برابر مجموعه)؛ همهٔ مصرف‌کننده‌ها (store، runner، session) با همین شکل کار می‌کنند — ناسازگاری یافت نشد.
- **ترتیب کلیدها ترتیب مراحل pipeline است** (source/progress/context/architecture/classes…/validation) — خوانایی از خودِ فایل؛ هیچ مصرف‌کننده‌ای به ترتیب وابسته نیست (JSON unordered برای Python dict تا حد نگاشت key→value).
- **TODO/ریسک امنیتی/کد مرده:** یافت نشد؛ فایل فقط داده است و هیچ دادهٔ کاربر/رمزی ندارد.

## ۸) اتصال‌ها

**چه کسی این را می‌خواند (Grep در src/ و tests/):**
- `src/lazarus/engine/blueprint_store.py` خط ۲۴ (`BLANK_PATH = paths.template("blueprint_blank.json")`) و خط ۷۲ (`blank_blueprint`) و خط ۸۳/۸۶/۸۹ (fallback و setdefault در `load_blueprint`).
- `src/lazarus/engine/blueprint_engine.py` از طریق `BLANK_PATH` و `blank_blueprint` (re-export خط ۷۰–۷۲؛ مصرف خط ۱۹۵ و ۵۰۵).
- `src/lazarus/engine/blueprint_runner.py` (فلگ `--fresh` → `resume=False`).
- تست‌ها: `tests/test_blueprint_quick.py` (start fresh/overwrite)، `tests/test_blueprint_split.py` و `tests/test_session.py` (شکل progress پس از blank) — از طریق API store نه مسیر مستقیم فایل.

**این چه چیزی را می‌خواند:** هیچ — دادهٔ ایستا. خواهرانش `proposal_blank.json` (الگوی Proposal) و `program_blank.json` (الگوی برنامهٔ ISA در `compiler_engine.py:64`) با همان الگوی مصرف BLANK_PATH/blank_* هستند.
