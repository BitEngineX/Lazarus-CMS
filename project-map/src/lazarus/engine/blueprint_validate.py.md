# مستند کامل فایل `src/lazarus/engine/blueprint_validate.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `src/lazarus/engine/blueprint_validate.py` |
| تعداد خطوط واقعی | ۴۷۳ (`wc -l`؛ حجم ۲۰٬۲۸۲ بایت) |
| نوع فایل | Python ماژول (stdlib + ۴ import درون‌پکیجی؛ بخش اعتبارسنجی کاملاً آفلاین) |
| جایگاه در پکیج | یکی از ۴ زیرماژولِ حاصل از تجزیهٔ T7.1 (PR #55)؛ مطابق سند ناحیهٔ ۲ بلوک‌های B6 (validator) و B7 (repair) در آن زندگی می‌کنند |
| نقش یک‌خطی | هفت پاس `_check_*` قطعی (بدون API/ساعت، کاملاً CI-پذیر) برای سازگاری type/reference/handler/FK + گیت سبک quick + حلقهٔ repair هدفمند که فقط واحدهای نشانه‌گذاری‌شده را بازسازد و «fail closed» است |

Docstring ماژول (۱–۸): «Seven `_check_*` passes resolve every type, reference, handler and foreign key against the blueprint itself -- no API, no clock, fully CI-testable. `repair` rebuilds only the units validation flagged, riding the same checkpointed unit driver, and fails closed.»

## ۲) جایگاه در معماری

این فایل stage 9 و stage 10 استاندارد pipeline blueprint و گیت سوم مسیر quick است: در `build_blueprint` بعد از اتمام unitها، `validate(data)` «بومی و مجانی» اجرا می‌شود، `data["validation"]` را ثبت می‌کند و تا `MAX_REPAIR_ROUNDS` دور `repair(data, budget, path, say, should_stop)` فقط واحدهای پرچم‌شده را با همان درایور `_run_units` بازمی‌سازد (`blueprint_engine.py:412-429`، کال repair در :425). در مسیر quick، `validate_quick(data)` («[3/4] running the quick gate...») تعیین می‌کند آیا طراحی به استاندارد degrade شود یا نه (`blueprint_engine.py:580`). کامپایلر هم گیت دوم را از همین دامنه می‌گیرد (`compiler_engine.py:60` import `validate`) و `reference_rom`/`test_runner` در self-check خود از `validate` برای «قابل‌کامپایل‌بودن» قالب مرجع استفاده می‌کنند. جهت وابستگی‌ها به‌سوی پایین است اما از مرز «خصوصی» عبور می‌کند: از `blueprint_store` سه helper خصوصی `_method_batches/_table_batches/_usecase_batches` و از `blueprint_stages` پنج apply خصوصی `_apply_*` را import می‌کند (بدهیِ مستندشدهٔ C3-8 در بازبینی ناحیهٔ ۲: «زمینهٔ حذف import خصوصی»). مالکیت مفهومی: «آیا هر ارجاع به چیزی که واقعاً وجود دارد اشاره می‌کند؟» — به قول docstring خط ۳۰۶-۳۰۷: مدلی که type و callهایش resolve نمی‌شوند از بی‌مدلی بدتر است، چون قابل‌ساخت به‌نظر می‌رسد.

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `annotations` (from `__future__`) | stdlib، خط ۱۰ | annotationهای دیرهنگام (`list[dict]` و ...) |
| `re` | stdlib، خط ۱۲ | کامپایل `_TYPE_TOKEN` (۴۵)، استخراج کلیدواژه‌ها در `_check_scope` (۲۷۷)، `re.search(re.escape(keyword))` (۲۸۶) |
| `time` | stdlib، خط ۱۳ | مهر `checked_at` در `validate` (۳۲۱) و `validate_quick` (۳۶۳) |
| `Callable` | `collections.abc`، خط ۱۴ | نوع hint پارامتر `should_stop` در `repair` (۴۴۱) |
| `AIError` | `.lib`، خط ۱۶ | پرتاب خطای معنادار در `_rebuild` (۳۹۰ «unknown class»، ۴۰۳ «unknown module»، ۴۱۲ «no repair path») تا در تور `except AIError` `_run_units` بیفتد |
| `PLACEHOLDERS` | `.lib`، خط ۱۶ | فهرست عبارت‌های «جواب ندادم» (lib.py:596-606؛ شامل ۲۲ عبارت انگلیسی + ۱۰ عبارت فارسی مثل «مشخص نشده»، «نامشخص») برای گیت description (۱۸۲) |
| `contains` | `.lib`، خط ۱۶ | جستجوی case-insensitive اولین placeholder در متن (lib.py:609-614)؛ کال در ۱۸۲ |
| `Budget` | `.blueprint_store`، خط ۱۷ | فقط type hint پارامتر `budget` در `repair` (۴۴۱) |
| `_method_batches` | `.blueprint_store`، ۱۷ | بازتولید رستر متدها برای unit `methods:` در `_rebuild` (۳۹۱) |
| `_table_batches` | `.blueprint_store`، ۱۷ | رستر entityها: یافتن batch کلاسِ بی‌جدول (۲۱۶) و بازسازی `tables:` (۳۹۵، ۴۲۵) |
| `_usecase_batches` | `.blueprint_store`، ۱۷ | بازسازی `usecases:` (۴۰۷، ۴۳۴) |
| `all_method_ids` | `.blueprint_store`، ۱۸ | مجموعهٔ `Class.method` برای چک «call به متدِ ناموجود» (۱۱۲، ۲۴۴) و «handler ناموجود» (۲۵۶) |
| `class_by_id` | `.blueprint_store`، ۱۸ | یافتن کلاس صاحب unit `methods:` در `_rebuild` (۳۸۸) |
| `classes_of` | `.blueprint_store`، ۱۹ | رسترو کلاس‌ها در شش چک (۶۲، ۸۹، ۱۱۱، ۱۱۴، ۱۴۳، ۱۶۸، ۲۸۳) |
| `entity_classes` | `.blueprint_store`، ۱۹ | کلاس‌های entity برای چک missing_table (۲۱۱) |
| `forget` | `.blueprint_store`، ۱۹ | برداشتن unit از `completed` پیش از بازسازی (۴۵۷) |
| `unit_for_method` | `.blueprint_store`، ۱۹ | نگاشت متد → واحد برای نشانی issue (۹۸، ۱۲۸، ۱۶۱، ۱۷۱) |
| `unit_for_table` | `.blueprint_store`، ۲۰ | نگاشت جدول → واحد `tables:i` (۲۲۴) |
| `unit_for_usecase` | `.blueprint_store`، ۲۰ | نگاشت یوزکیس → واحد `usecases:i` (۲۶۲) |
| `_run_units` | `.blueprint_units`، خط ۲۲ | درایور چک‌پوینت‌دارِ واحد برای اجرای repair (۴۷۲) |
| `_apply_api`, `_apply_class_detail`, `_apply_methods`, `_apply_tables`, `_apply_use_cases` | `.blueprint_stages`، خطوط ۲۳–۲۴ | اعمال نتیجهٔ بازسازی روی لجر در `_apply_rebuild` (۴۲۰، ۴۲۳، ۴۲۵، ۴۳۲، ۴۳۴) |
| `build_api`, `build_class_detail`, `build_methods`, `build_tables`, `build_ui`, `build_use_cases` | `.blueprint_stages`، خطوط ۲۵–۲۷ | builderهای مالکِ هر نوع unit در `_rebuild` (۳۸۴، ۳۹۲، ۳۹۵، ۴۰۴، ۴۱۰، ۴۰۷) |

هیچ import درون تابع وجود ندارد.

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `_PRIMITIVES` | `set[str]` | `{"string","str","text","int","integer","long","float","double","decimal","number","bool","boolean","datetime","date","time","timestamp","uuid","json","bytes","binary","void","null","none","any","object"}` (۳۶–۴۱؛ ۲۵ عضو) | واژگان پایهٔ typeهای مجاز؛ در `_known_types` به نام‌های کلاس/enum اضافه می‌شود |
| `_CONTAINERS` | `set[str]` | `{"list","array","set","map","dict","tuple","optional","nullable"}` (۴۳) | کلیدواژه‌های ظرف که از استخراج type پایه حذف می‌شوند (`_type_names`) |
| `_TYPE_TOKEN` | `re.Pattern` | `[A-Za-z_][A-Za-z0-9_]*` (۴۵) | توکن‌گیر type expressionها مثل `list<map<string, User>>` |
| `QUICK_GATE_CHECKS` | `tuple[str, ...]` | `("duplicates", "references", "endpoint_handlers")` (۳۴۲) | اعلام سه خانوادهٔ چکی که quick بر اساسشان تصمیم می‌گیرد (degrade/fill)؛ داخل نتیجهٔ `validate_quick` با کلید `checks` و تست‌قفل‌شده (`test_blueprint_quick.py:324`) |

## ۵) کلاس‌ها و توابع

### `_type_names(expression) -> list[str]` — خطوط ۴۹–۵۷
- **ورودی:** هر type expression (رشته یا هرچیزی؛ `str(expression)` می‌شود).
- **خروجی:** توکن‌های پایه که در `_CONTAINERS` نیستند.
- **منطق:** ۵۱–۵۲: expression خالی → `[]`؛ ۵۳–۵۷: `findall` با `_TYPE_TOKEN` و فیلتر `token.lower() not in _CONTAINERS`.
- **عوارض:** ندارد. نمونهٔ docstring: `list<map<string, User>>` → `["string", "User"]`.

### `_known_types(data: dict) -> set[str]` — خطوط ۶۱–۶۵
- `ids` کلاس‌ها (`c["id"]` — ایندکس مستقیم، ۶۲) ∪ `id`های enumها (`e["id"]`، ۶۳) ∪ `_PRIMITIVES`.
- مصرف `_check_types`.

### `_issue(issues: list, unit: str, kind: str, detail: str, severity: str = "error") -> None` — خطوط ۶۹–۷۸
- **docstring (۷۰–۷۷):** error یعنی ارجاعی که resolve نمی‌شود و stage 10 واحدش را بازنویسی می‌کند؛ warning یعنی قضاوت انسانی و autorepair آن فقط کال می‌سوزاند.
- **منطق:** append دیکشنری `{"unit","kind","detail"(بریده در ۳۰۰ نویسه),"severity"}` (۷۸).

### `_check_types(data: dict, issues: list) -> None` — خطوط ۸۲–۱۰۶
- ۸۳–۸۴: `known` + نسخهٔ lowercase برای تطبیق حساس‌به‌حروف‌نبودن.
- ۸۶–۸۷: closure `unknown(expression)` → نام‌های type که پایین‌حرفشان در `lowered` نیست.
- ۸۹–۹۴: برای هر کلاس: `unit = f'class:{entry["id"]}'` (ایندکس مستقیم `entry["id"]`)؛ برای هر attribute با type ناشناخته → issue با kind `unknown_type` و detail `attribute {id}.{attribute["name"]} has unknown type "{name}"`.
- ۹۵–۱۰۶: برای هر method (با skip وقتی `inputs is None` یعنی stage 5 برایش اجرا نشده): `method_unit = unit_for_method(...)`؛ پارامترهای `inputs` (۹۹–۱۰۳) و `output.type` (۱۰۴–۱۰۶) → `unknown_type` روی واحد متد.

### `_check_references(data: dict, issues: list) -> None` — خطوط ۱۱۰–۱۳۳
- ۱۱۱–۱۱۲: `class_ids` (ایندکس مستقیم `c["id"]`) و `method_ids = all_method_ids(data)`.
- ۱۱۴–۱۱۸: `extends` ناموجود → `unknown_class`.
- ۱۱۹–۱۲۳: هر relationship با `target` خارج از `class_ids` → `unknown_class`.
- ۱۲۵–۱۳۳: هر call به خارج از `method_ids` → `unknown_call` روی `method_unit` (۹۸-الگو؛ skip با `inputs is None`).

### `_check_structure(data: dict, issues: list) -> None` — خطوط ۱۳۷–۱۶۳
- ۱۳۸–۱۴۰: `layer_ids` و `module_ids` از `data["architecture"]` (با `or {}`).
- ۱۴۲–۱۴۷: کلاس تکراری → `duplicate` «defined twice».
- ۱۴۹–۱۵۵: `layer` خارج از `layer_ids` → `unknown_layer`؛ `module` خارج از `module_ids` → `unknown_module`.
- ۱۵۷–۱۶۳: متد هم‌نام در یک کلاس → `duplicate` روی `unit_for_method`.

### `_check_contracts(data: dict, issues: list) -> None` — خطوط ۱۶۷–۱۹۹
- ۱۶۸–۱۷۱: برای هر متدِ هر کلاس `unit = unit_for_method(data, entry["id"], name)`.
- ۱۷۳–۱۷۶: `inputs is None` → `missing_contract` («stage 5 never ran for it») + `continue`.
- ۱۷۸–۱۸۵: description < ۲۰ نویسهٔ واقعی → `empty_description`؛ `contains(description, PLACEHOLDERS)` → `placeholder` («says "{hit}" instead of deciding»).
- ۱۸۷–۱۹۳: خروجی غیر-`void` بدون description → `incomplete_contract` («returns {type} but never says what it is») — نکته: `output.get("type", "void")` پس typeِ غایب = void و رد می‌شود.
- ۱۹۵–۱۹۹: هر پارامتر بدون description → `incomplete_contract`.

### `_check_data_model(data: dict, issues: list) -> None` — خطوط ۲۰۳–۲۳۹
- ۲۰۴–۲۰۹: `tables` از `data_model`؛ `by_class` = مجموعهٔ `maps_to_class`ها؛ `columns_by_table` = نام ستون‌های هر جدول.
- ۲۱۱–۲۲۱: entity بدون جدول → `missing_table`؛ کامنت ۲۱۳–۲۱۴: issue «against the batch that should have produced it, not against the class — rebuilding the class would never create a table»؛ unit با پیمایش `_table_batches` پیدا می‌شود، پیش‌فرض `tables:0` (۲۱۵–۲۱۹).
- ۲۲۳–۲۲۷: جدول بدون هیچ ستون `primary_key` → `no_primary_key` (بر روی `unit_for_table`).
- ۲۲۹–۲۳۹: هر FK: `references` با `partition(".")` به `target_table.target_column`؛ جدولِ هدف ناموجود (۲۳۲–۲۳۵) یا ستون هدف ناموجود (۲۳۶–۲۳۹) → `bad_foreign_key`.

### `_check_api_and_flows(data: dict, issues: list) -> None` — خطوط ۲۴۳–۲۶۸
- ۲۴۴: `method_ids`.
- ۲۴۶–۲۵۳: endpoint تکراری با signature `(method, path)` → `duplicate`؛ unit = `f'api:{endpoint.get("module")}'` (۲۴۸).
- ۲۵۵–۲۵۹: handler خارج از `method_ids` → `unknown_handler` («an API whose handler is missing is the fastest way to a 500»، کامنت ۳۳۸–۳۳۹).
- ۲۶۱–۲۶۸: هر step از `main_flow` هر یوزکیس با call خارج از `method_ids` → `unknown_call` روی `unit_for_usecase`.

### `_check_scope(data: dict, issues: list) -> None` — خطوط ۲۷۲–۲۹۲
- **docstring:** «A design must not quietly build what the client explicitly excluded.»
- ۲۷۴–۲۸۱: از `design_context.out_of_scope` هر کلمهٔ `[A-Za-z][A-Za-z0-9]{4,}` (۵+ نویسه) به‌جز ۱۲ واژهٔ حشو (`functionality`, `features`, ..., `third`, `party`, `ongoing`) → `keywords`.
- ۲۸۳–۲۹۲: برای هر کلاس: `haystack = f'{entry["id"]} {entry.get("purpose","")}'.lower()`؛ `re.search(rf"\b{re.escape(keyword)}", haystack)` → `out_of_scope` با severity **warning** و `break` بعد از نخستین keyword. کامنت ۲۸۷–۲۸۸: «only a human can tell "no online payments" from a Payment audit log».

### `errors_of(validation: dict) -> list[dict]` — خطوط ۲۹۶–۲۹۷
- `[i for i in validation.get("issues") or [] if i.get("severity") != "warning"]` — خوانش errorهای یک بلاک validation.

### `validate(data: dict) -> dict` — خطوط ۳۰۱–۳۲۸
- **docstring ۳۰۲–۳۰۸:** «Whole-model consistency check. Local, deterministic, free. Every check answers one question: does this reference point at something that actually exists? A design model whose types and calls do not resolve is worse than no model at all, because it looks buildable.»
- **منطق گام‌به‌گام:** ۳۰۹–۳۱۶: اجرای هفت چک به‌ترتیب `_check_structure → _check_types → _check_references → _check_contracts → _check_data_model → _check_api_and_flows → _check_scope`؛ ۳۱۸: `errors` = غیر-warning؛ ۳۱۹–۳۲۶: نتیجه با کلیدهای `status` (`"ok"`/`"failed"`)، `checked_at` (`time.strftime`، ۳۲۱)، `issue_count`، `error_count`، `warning_count`، `issues`؛ ۳۲۷: **عوارض جانبی:** `data["validation"] = result` (نوشتن در لجر)؛ بازگشت result.
- **raises:** مستقیم ندارد، اما `KeyError`های داخلی چک‌ها (بخش ۷) از آن عبور می‌کنند.

### `validate_quick(data: dict) -> dict` — خطوط ۳۴۵–۳۷۰
- **docstring ۳۴۶–۳۵۴:** «The light gate a quick run is decided on. Same shape as `validate`, one third of the checks, marked `"mode": "quick"`. The full `validate` still runs afterwards for the recorded validation block -- it is local and free, and the compiler reads it. What makes this a *light* gate is what quick ACTS on: degrade and fill are driven by these three checks only, never by the standard-only rules.»
- **منطق:** ۳۵۵–۳۵۸: فقط `_check_structure` + `_check_references` + `_check_api_and_flows`؛ ۳۶۰–۳۷۰: همان شکل نتیجه + `"mode": "quick"` + `"checks": list(QUICK_GATE_CHECKS)`.
- **تفاوت مهم با validate:** در `data` نمی‌نویسد (بلاک validation رسمی را برای `validate` کامل می‌گذارد)؛ عوارض جانبی ندارد.

### `_rebuild(data: dict, unit: str, notes: str)` — خطوط ۳۷۹–۴۱۲
- **docstring:** «Re-run the one builder that owns `unit`, with the failure reasons attached.»
- **منطق با kind-partition (۳۸۱):**
  - `class:` → `build_class_detail(data, rest, notes)` (۳۸۳–۳۸۴).
  - `methods:` → ۳۸۶–۳۹۲: `class_id, _, index = rest.rpartition(":")`؛ کلاس ناموجود → `AIError("unknown class ...")` (۳۸۹–۳۹۰)؛ `batches = _method_batches(entry)`؛ بازگشت `build_methods(data, class_id, batches[int(index)], notes)`.
  - `tables:` → `build_tables(data, _table_batches(data)[int(rest)], notes)` (۳۹۴–۳۹۵).
  - `api:` → ۳۹۷–۴۰۴: کامنت ۳۹۸–۳۹۹: «A bare next() that exhausts its iterator raises StopIteration, which sails past every `except AIError` net on the way up. Say what broke.»؛ جستجوی module در `data["architecture"]["modules"]`؛ ناموجود → `AIError("unknown module ...")`؛ وگرنه `build_api(data, module, notes)`.
  - `usecases:` → `build_use_cases(data, _usecase_batches(data)[int(rest)], notes)` (۴۰۶–۴۰۷).
  - `ui:` → `build_ui(data, notes)` (۴۰۹–۴۱۰).
  - بقیه → `AIError(f"no repair path for unit {unit}")` (۴۱۲).

### `_apply_rebuild(data: dict, unit: str, result) -> None` — خطوط ۴۱۶–۴۳۶
- قرینهٔ `_rebuild` برای اعمال: `class:` → `_apply_class_detail` (۴۱۹–۴۲۰)؛ `methods:` → `_apply_methods(data, class_id, result)` (۴۲۱–۴۲۳)؛ `tables:` → `_apply_tables` با batch بازتولیدشده (۴۲۴–۴۲۵)؛ `api:` → جستجوی module؛ ناموجود → `raise KeyError("unknown module ...")` با کامنت ۴۳۰: «Lands in _run_units' unusable-reply net, not StopIteration»؛ وگرنه `_apply_api` (۴۲۶–۴۳۲)؛ `usecases:` → `_apply_use_cases` (۴۳۳–۴۳۴)؛ `ui:` → **مستقیماً** `data["ui"] = result` (۴۳۵–۴۳۶ — بدون apply تخصصی).
- نوع بازگشت ندارد؛ روی لجر mutate می‌کند.

### `repair(data: dict, budget: Budget, path: str, progress=None, should_stop: Callable[[], bool] | None = None) -> int` — خطوط ۴۴۰–۴۷۳
- **docstring:** «Rewrite only the units validation flagged, telling each one exactly why.»
- **ورودی/خروجی:** لجر (که باید `validation` داشته باشد)، بودجهٔ run، مسیر چک‌پوینت، callback گزارش، گارد توقف / تعداد واحدهای بازسازی‌شده (خروجی `_run_units`).
- **منطق گام‌به‌گام:**
  1. ۴۴۳–۴۴۵: `issues = errors_of(data.get("validation") or {})`؛ خالی → `return 0` (repair بدون کال).
  2. ۴۴۷–۴۴۹: گروه‌بندی بر اساس `issue["unit"]` → هر گروه لیست رشته‌های `f'- {kind}: {detail}'`.
  3. ۴۵۱–۴۵۸: کامنت ۴۵۱–۴۵۲: «A missing contract is not a defect to argue with, it is work stage 5 never finished. Reopening the unit makes the normal pipeline redo it.»؛ فقط unitهایی که kindشان جزو شش‌تایی `("class","methods","tables","api","usecases","ui")` است؛ برای هرکدام `forget(data, unit)` (۴۵۷) و `repairable.append((unit, "\n".join(reasons[:8])))` — حداکثر ۸ علت به‌ازای هر unit.
  4. ۴۶۰–۴۶۱: هیچ repairable → `return 0`.
  5. ۴۶۳–۴۶۹: `worker(payload) = _rebuild(data, unit, notes)` و `apply_result(target, payload, result) = _apply_rebuild(target, unit, result)`.
  6. ۴۷۱–۴۷۳: `units = [(unit, (unit, notes)) ...]`؛ بازگشت `_run_units(data, units, worker, apply_result, budget, path, progress, "repaired", retry_failed=True, should_stop=should_stop)` — **`retry_failed=True`** یعنی گیت `MAX_UNIT_ATTEMPTS` برای این واحدها دور زده می‌شود؛ برچسب گزارش `"repaired"`.

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۸ | Docstring ماژول | قرارداد: ۷ چک قطعی آفلاین + repair هدفمند fail-closed |
| ۱۰–۱۴ | future + `re`/`time`/`Callable` | ابزارهای regex، مهر زمانی، نوع callback |
| ۱۶–۲۱ | import از `lib` و `blueprint_store` | AIError/PLACEHOLDERS/contains + پرس‌وجوها و helperهای خصوصی store (شامل سه `_*_batches` — عبور از مرز خصوصی) |
| ۲۲ | `from .blueprint_units import _run_units` | درایور واحد برای repair — عبور خصوصی دوم |
| ۲۳–۲۷ | import از `blueprint_stages` | ۶ builder + ۵ apply خصوصی — عبور خصوصی سوم |
| ۳۲–۳۴ | هدر «Stage 9 - local validation» | سمنتیک بخش‌بندی |
| ۳۶–۴۵ | `_PRIMITIVES`، `_CONTAINERS`، `_TYPE_TOKEN` | واژگان type مجاز و توکن‌گیر |
| ۴۷–۵۷ | `_type_names` | تجزیهٔ type expression به نام‌های پایه |
| ۵۹–۶۵ | `_known_types` | مجموعهٔ typeهای مجاز هر طراحی |
| ۶۷–۷۸ | `_issue` | قالب یکسان issue با برش ۳۰۰ نویسه و دو سطح severity |
| ۸۰–۱۰۶ | `_check_types` | unknown_type برای attribute/input/output |
| ۱۰۸–۱۳۳ | `_check_references` | unknown_class/unknown_call برای extends/relationship/calls |
| ۱۳۵–۱۶۳ | `_check_structure` | duplicate کلاس/متد + unknown_layer/unknown_module |
| ۱۶۵–۱۹۹ | `_check_contracts` | missing_contract/empty_description/placeholder/incomplete_contract — کیفیت نثر قراردادها |
| ۲۰۱–۲۳۹ | `_check_data_model` | missing_table/no_primary_key/bad_foreign_key با file کردن issue روی batch مولد |
| ۲۴۱–۲۶۸ | `_check_api_and_flows` | duplicate endpoint/unknown_handler/unknown_call یوزکیس |
| ۲۷۰–۲۹۲ | `_check_scope` | هشدار out-of-scope با کلیدواژه و severity warning |
| ۲۹۴–۲۹۷ | `errors_of` | فیلتر error از warning برای repair و گیت‌ها |
| ۲۹۹–۳۲۸ | `validate` | ارکستراسیون هفت چک + ثبت `data["validation"]` |
| ۳۳۰–۳۴۲ | هدر «quick gate (FB)» + کامنت ۳۳۶–۳۴۱ + `QUICK_GATE_CHECKS` | منطق «چه چیزی quick را تصمیم می‌گیرد» — سه خانواده؛ قضاوت‌ها استاندارد می‌مانند |
| ۳۴۴–۳۷۰ | `validate_quick` | گیت سبک با mode/checks بدون نوشتن در data |
| ۳۷۲–۳۷۶ | هدر «Stage 10 - targeted repair» | سمنتیک بخش‌بندی |
| ۳۷۸–۴۱۲ | `_rebuild` | مسیریابی هر unit به builder مالکش با AIErrorهای معنادار (ضد StopIteration) |
| ۴۱۴–۴۳۶ | `_apply_rebuild` | مسیریابی اعمال نتیجه؛ ui inline؛ KeyError آگاهانه برای تور _run_units |
| ۴۳۸–۴۷۳ | `repair` | گروه‌بندی خطاها → forget → `_run_units(retry_failed=True)` با notes پر-دلیل |

پوشش ۱ تا ۴۷۳ بدون شکاف.

## ۷) بازبینی سخت‌گیرانه

1. **خط ۳۴۲ در برابر ۳۵۵–۳۵۸ — drift قرارداد گیت quick:** `QUICK_GATE_CHECKS` فقط `("duplicates","references","endpoint_handlers")` را اعلام می‌کند، اما `validate_quick` همچنین `_check_structure` را اجرا می‌کند که علاوه بر duplicate، خطاهای `unknown_layer` (۱۴۹) و `unknown_module` (۱۵۲) را هم تولید می‌کند — یعنی degrade مسیر quick عملاً به دو kind اعلام‌نشده هم واکنش نشان می‌دهد و فیلد `"checks"` نتیجه ناقص/گمراه‌کننده است (تست `test_blueprint_quick.py:324` همین tuple ناقص را قفل کرده).
2. **خطوط ۲۱۶–۲۱۹، ۳۹۱–۳۹۵، ۴۰۷، ۴۲۵، ۴۳۴ — بازتولید رستر وابسته به env:** `_table_batches(data)[int(rest)]` و همتاهایش فرض می‌کنند split امروز همان splitِ روزِ نوشتن چک‌پوینت است؛ اما `TABLE_BATCH`/`METHOD_BATCH`/`USECASE_BATCH` از env در import-time خوانده می‌شوند (`blueprint_store.py:27-31`). تغییر env بین دو run → ایندکس batch خارج از محدوده → `IndexError` خام در worker (به‌جای AIError معنادار). docstring store «repair relies on reproducing the same split» فقط در env یکسان برقرار است.
3. **خطوط ۳۸۶–۳۹۲ — parse بدون گاردِ کلید واحد:** `rest.rpartition(":")` برای `methods:`؛ کلید بدشکل (مثلاً `methods::0` یا `methods:X:abc`) → `int(index)` ValueError یا `class_id=""`؛ و `batches[int(index)]` IndexError. این‌ها در `_run_units` به «unusable reply» تعبیر می‌شوند و باگ واقعی را به‌صورت «خطای مدل» ماسک می‌کنند.
4. **خطوط ۴۰۰–۴۰۱ و ۴۲۷ — ایندکس مستقیم `data["architecture"]["modules"]`:** اگر `architecture` غایب/بدشکل باشد، `_rebuild` با `KeyError` خام می‌میرد (در حالی که همان تابع برای «module ناموجود» `AIError` معنادار می‌سازد — ۴۰۳)؛ فقط در `_apply_rebuild` KeyError عمدی و مستند است (کامنت ۴۳۰). ناسازگاری دو مسیرِ یکسان.
5. **خطوط ۶۲، ۹۰، ۹۴، ۱۰۲، ۱۱۱، ۱۴۴–۱۴۷، ۲۱۱–۲۱۷ — ایندکس مستقیم `["id"]`/`["name"]`:** کلاس بدون `id` (یا attribute بدون `name`، ۹۴) → `KeyError` در خودِ ابزاری که قرار است مدلِ معیوب را گزارش کند؛ یعنی validate به‌جای issue، کرش می‌کند و گیت‌های پایین‌دستی (کامپایلر: `compiler_engine.py:60`+`validate`) را هم می‌اندازد. با ادعای fail-closed docstring (۷) در تضاد عملی.
6. **خطوط ۲۷۷–۲۸۶ — regex پیشوندی `_check_scope`:** الگوی `rf"\b{re.escape(keyword)}"` بدون `\b` پایانی؛ کلیدواژهٔ `cart` با `cartoon`/`cartridge` هم match می‌شود → warningهای false-positive؛ ضمناً کلمات ۴-نویسه (مثل `chat`) اصلاً استخراج نمی‌شوند (`{4,}` یعنی حداقل ۵ کاراکتر کل).
7. **خطوط ۴۴۹ و ۴۵۸ — سکوت در برش علت‌ها:** فقط ۸ علت نخستِ هر unit به notes می‌رسد (`reasons[:8]`)؛ unitهایی با ۹+ خطا بقیهٔ دلایل را بدون هیچ نشانی در پرامپت از دست می‌دهند (سقف عمدی پرامپت، اما بی‌پیام).
8. **خطوط ۴۵۵–۴۵۷ — forget بدون بازنشانی `failed`:** `forget` فقط از `completed` حذف می‌کند؛ اگر واحد قبلاً رکورد `failed` با attempts بالا داشته باشد، رکوردش در لجر می‌ماند و فقط `retry_failed=True` (۴۷۳) مانع skip می‌شود — رفتار درست اما وابسته به فراموش‌نشدن پرچم `retry_failed`؛ هر مسیر repair آینده که آن را ندهد، unit پرچم‌شده را بی‌صدا skip می‌کند.
9. **خط ۴۳۶ — apply غیرقرینهٔ ui:** همهٔ kindها `_apply_*` تخصصی دارند جز `ui` که مستقیم `data["ui"] = result` می‌شود؛ هر validate/normalizationای که apply تخصصی انجام می‌داد اینجا bypass می‌شود (در `blueprint_stages` هم `_apply_ui` وجود ندارد — الگوی build/apply برای ui از ابتدا ناقص است).
10. **خط ۳۲۷ — عوارض جانبی validate:** `data["validation"] = result` لجر را mutate می‌کند؛ خواننده‌ای که validate را «فقط‌خواندنی» فرض کند غافلگیر می‌شود (برخلاف `validate_quick` که عمداً نمی‌نویسد). همچنین `checked_at` رشتهٔ local-time بدون timezone است (۳۲۱، ۳۶۳) — مقایسهٔ بین‌محیطی نامطمئن.
11. **کد مرده / TODO / خطر امنیتی:** یافت نشد — هیچ تابع بلاکال، هیچ TODO/FIXME، هیچ eval/exec/شبکه؛ هزینهٔ کارایی چک‌ها O(کلاس‌ها×کلیدواژه‌ها) با regex کامپایل‌نشدهٔ درجا (۲۸۶) — ناچیز در ابعاد فعلی.

## ۸) اتصال‌ها

**چه کسانی این فایل را مستقیم import می‌کنند (src/):**
- `src/lazarus/engine/blueprint_engine.py:90-94` — فاساد T7.1: کل `_VALIDATE` surface (۱۸ نام) + `QUICK_GATE_CHECKS, validate_quick` را re-export می‌کند.
- هیچ فایل دیگری در `src/` مستقیم import نمی‌کند؛ همه از فاساد می‌گیرند:
  - `blueprint_engine.py:425` — `repair(data, budget, path, say, should_stop)` در حلقهٔ stage 10 (تا `MAX_REPAIR_ROUNDS`، facade-owned ثابت `_FACADE_OWN`).
  - `blueprint_engine.py:580` — `gate = validate_quick(data)` در `[3/4]` مسیر quick؛ خطای گیت → degrade «quick gate failed with N error(s) - the design needs the standard run».
  - `blueprint_engine.py` stage 9 — `validate(data)` + پیام «N errors, N warnings» + re-validate بعد از هر دور repair.
  - `compiler_engine.py:60` — `from .blueprint_engine import load_blueprint, validate` (گیت کامپایل).
  - `test_runner.py:374` — self-check: `bp.validate(bp.blank_blueprint())["error_count"] == 0`.
  - `reference_rom.py` — self-check روی `blueprint_engine.validate` (قالب مرجع باید ok باشد؛ سند `reference_rom.py.md`).
  - `blueprint_runner.py:46` — `validate` در import بلوک CLI.

**تست‌ها:**
- `tests/test_blueprint_split.py:26,52-56,68` — `_VALIDATE` = ۱۸ نام که باید دقیقاً خانه‌شان این ماژول باشد (`_CONTAINERS` ... `repair`)؛ نکته: `validate_quick`/`QUICK_GATE_CHECKS` در این فهرست نیستند اما فاساد importشان می‌کند.
- `tests/test_blueprint_quick.py:319` (`validate_quick` → status/issue)، `:324` (`result["checks"] == list(QUICK_GATE_CHECKS)`)، `:345-347` (تفکیک گیت: quick سبز / استاندارد قرمز روی همان داده)، `:502` (`validate(reference)["status"] == "ok"` روی قالب مرجع).

**این فایل چه چیزهایی را مصرف می‌کند:** `lib.AIError/PLACEHOLDERS/contains` (lib.py:596-614)؛ queryهای store (بخش ۳)؛ `_run_units` از units (درایور استخر + چک‌پوینت)؛ ۶ builder و ۵ apply از stages (کال API فقط از داخل builderها)؛ بدون هیچ کال مستقیم مدل/شبکه در خود فایل.

## بسته‌شدن PB-06 (PR #60)

`_check_architecture` به هر دو گیت (استاندارد و light) اضافه شد: resolve همهٔ `depends_on` به layer/module تعریف‌شده (`unknown_dependency`)، یکتایی idها (`duplicate`)، رد خود-وابستگی (`self_dependency`) و چرخه با پوست‌کندن Kahn (`cycle`)؛ قانون جهت پرامپت (پایین‌تر وابسته به بالاتر) فقط **warning** است چون مرجع کانونی خودش infrastructure→domain (dependency inversion) دارد و باید معتبر بماند. پروب‌ها: `tests/test_pb06_arch_graph.py` (۱۰ پروب).

## بسته‌شدن PB-07 (PR #61)

در `_check_api_and_flows`: هر call صفحه parse می‌شود (`_parse_call` — ناموفق → `malformed_call` روی unit صفحه)؛ شکل روت‌ها با `_route_shape` نرمال می‌شود (`<slug>`/`{id}`/`:id` همه «یک پارامتر اینجا») و در برابر رجیستری endpointها resolve می‌شود (نیست → `unknown_endpoint`). گیت light هم همان چک را می‌گیرد. پروب‌ها: `tests/test_pb07_ui_calls.py` (۷ پروب).

## ارجاع actor (PB-08 — PR #62)

در `_check_api_and_flows`: ارجاع actor صفحه/use-case به design_context.actors resolve می‌شود؛ نامعلوم → `unknown_actor`.
