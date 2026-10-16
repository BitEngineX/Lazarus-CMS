# مستند کامل فایل `tests/test_blueprint_quick.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر نسبی | `tests/test_blueprint_quick.py` |
| تعداد خطوط واقعی | ۵۰۳ خط (wc -l) |
| حجم بایت | ۲۴٬۴۲۰ بایت (stat) |
| نوع فایل | pytest — ماژول تست قرارداد آفلاین بلوپرینت مود quick (issue #4 / کارت FB) |
| جایگاه در پکیج | لایهٔ تست‌های موتور (`tests/`)، مالک قرارداد «خروجی quick یک بلوپرینت استانداردشکل است»: مسیر `bp.quick_blueprint`، دیوار ۱۲ صفحه، degrade ledger، گیت سبک `validate_quick` و قرارداد A/B با پایپ‌لاین استاندارد |
| نقش یک‌خطی | اثباتِ آفلاینِ اینکه مود quick با یک کال (حداکثر ۳) نقشهٔ طراحی می‌خرد، قاعده‌محور آن را به بلوپرینتِ قابل‌کامپایلِ strict منبسط می‌کند و پایپ‌لاین استاندارد را دست‌نخورده نگه می‌دارد |

## ۲) جایگاه در معماری

این فایل روی مرزِ دوم پایپ‌لاین (Proposal → Blueprint) در مود quick می‌ایستد و قرارداد سه‌ضلعی «کال مدل ← expand قاعده‌محور ← داورِ کامپایلر strict» را قفل می‌کند. فراخوانی‌شده‌هایش `blueprint_engine.quick_blueprint` (فاساد `blueprint_stages.build_quick_map/apply_quick_map/default_quick_map` + `blueprint_store`)، `blueprint_validate.validate_quick/validate`، `compiler_engine.compile_blueprint(strict=True)` و `reference_rom.blueprint()` به‌عنوان لنگر bit-compat هستند. تست‌های A/B آن (`_run_standard` + `test_quick_schema_is_the_standard_schema`) هم‌زمان مسیر استاندارد ۹-مرحله‌ای را با پاسخ‌های کنسروی می‌رانند تا شکل خروجی quick به‌صورت مجموعه‌کلیدها با شکل استاندارد مقایسه شود. مصرف‌کنندهٔ این فایل فقط pytest/CI است؛ اما پیام آن به سازندگان موتور صریح است: «کامپایلر و گزارش‌گیر نباید بفهمند یک run quick رخ داده — تنها تفاوت مجاز، بلک تله‌متریِ صادقانهٔ `data["quick"]` است».

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `json` | stdlib | **واردشده اما هرگز مصرف نشده** (کد مرده — بخش ۷) |
| `time` | stdlib | `time.sleep(0.08)` در `slow_boom` برای تست سقف ثانیه (خط 245) |
| `pytest` | pytest | فقط `monkeypatch` fixture (بدون `raises` در این فایل) |
| `blueprint_engine as bp` | `lazarus.engine` | فاساد اصلی: `quick_blueprint`، `build_blueprint`، `blank_blueprint`، `blueprint_report`، `classes_of`، `class_by_id`، `entity_classes`، `QUICK_MAX_PAGES`، `AIError`، `Budget` |
| `blueprint_stages` | `lazarus.engine` | monkeypatch `ask_json` برای کنسروی پاسخ‌های ۹ مرحلهٔ استاندارد (خط 436) |
| `blueprint_validate` | `lazarus.engine` | `validate_quick` و `QUICK_GATE_CHECKS` و `validate` برای تست‌های گیت (خطوط 319، 324، 345، 347، 502) |
| `compiler_engine` | `lazarus.engine` | داور نهایی: `compile_blueprint(..., strict=True)` در ۶ تست |
| `lib` | `lazarus.engine` | `stats_snapshot()` برای اثبات «هیچ کال واقعی زده نشد» (خطوط 101، 120) |
| `reference_rom` | `lazarus.engine` | بلوپرینت مرجع کانونی به‌عنوان لنگر شکل/سازگاری (خطوط 127، 501) |
| `tempfile` (داخل helper، خطوط 86، 437) | stdlib | دایرکتوری موقت برای `path` بلوپرینت — بدون نوشتن در ریپو |

هیچ import/fixture از `conftest.py` استفاده نمی‌شود؛ فایل self-contained است.

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `PROPOSAL` (خطوط 20-34) | `dict` | `{"project_brief": {project_name:"Inkwell", project_type:"writing site"}, "project_proposal": {"brief": [q1 پاسخ "A writing home for short fiction."، q2 پاسخ "Writers and readers."]}, "audit": {"status":"approved"}}` | پیشنهاد ورودی مشترک همهٔ تست‌ها (هم quick هم standard)؛ کلید `audit.status` در `source.proposal_score` ثبت می‌شود؛ `project_proposal.brief` ورودی خلاصه‌سازِ مرحلهٔ context استاندارد است |

داده‌سازهای سطح ماژول (`complete_map`، `_standard_reply`، `run_quick`، `_run_standard`) در بخش ۵ مستند شده‌اند — مقادیر درونی‌شان (actor با id `writer`، entityهای `Story`/`Author`، پنج صفحهٔ home/list/detail/form/auth، جدول `stories` با ستون‌های id/title، endpoint `POST /api/stories` با handler `Story.save`، use case `uc1`) هر کدام یک قرارداد شکل را در تست A/B نمایندگی می‌کنند.

## ۵) کلاس‌ها و توابع

### تابع `complete_map()` (خطوط 37-73)

| ورودی | خروجی | raises |
|---|---|---|
| ندارد | `dict` — «نقشهٔ quick کامل» (بدون نیاز به هیچ پرکردنی) | ندارد |

منطق: dict ثابت با کلیدهای `project_name="Inkwell"`، `one_liner`، `actors=[{id:"writer", name:"Writer"}]`، `capabilities` (۳ توانایی)، `entities` (دو موجودیت `Story` با attributes از نوع string و `Author`؛ relations خالی)، `pages` (پنج صفحه دقیقاً با templateهای چرخ: `home→/`، `list→/stories`، `detail→/stories/:id`، `form→/write`، `auth→/login`؛ هر صفحه با purpose/entity/actions) و `out_of_scope=["payments"]`. این «پاسخ مدلِ کامل» است که مسیر happy باید بدون هیچ degrade به بلوپرینت تبدیل کند. هر فراخوانی یک dict تازه می‌سازد (نشتی state بین تست‌ها ندارد).

### تابع `run_quick(monkeypatch, fake, **kwargs)` (خطوط 76-90)

| ورودی | خروجی | raises |
|---|---|---|
| `monkeypatch`؛ `fake: callable(proposal, notes)`؛ `**kwargs` شامل `path` اختیاری و بقیهٔ kwargهای `quick_blueprint` (مثل `max_calls`, `max_seconds`, `budget`, `should_stop`) | تاپل `(data: dict, calls: int)` | اگر `quick_blueprint` خودش crash کند |

منطق گام‌به‌گام: (۱) شمارندهٔ `calls = {"n": 0}`؛ (۲) wrapper `fake_map` که هر کال را می‌شمارد و به `fake` می‌سپارد؛ (۳) `monkeypatch.setattr(bp, "build_quick_map", fake_map)` — یعنی فقط «کال مدل» جعل می‌شود و همهٔ expand/گیت/validate واقعی می‌مانند؛ (۴) `path` اگر داده شده جدا می‌شود؛ (۵) داخل `tempfile.TemporaryDirectory` فایل `bp.json` می‌سازد و `bp.quick_blueprint(PROPOSAL, path=..., **kwargs)` را اجرا می‌کند. نکتهٔ مهم: در حالت پیش‌فرض بدون `budget` kwarg، خود `quick_blueprint` بستهٔ `Budget(max_calls=max_calls)` می‌سازد، پس `calls` برگشتی = تعداد دفعات فراخوانی جعلیِ `build_quick_map`.

### تست‌ها (به ترتیب فایل)

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_one_complete_map_builds_a_buildable_blueprint` (خطوط 98-128) | نقشهٔ کامل → بلوپرینت buildable با یک کال | snapshot شمارندهٔ کال lib؛ `run_quick` با نقشهٔ کامل؛ خواندن `data["quick"]`؛ validate؛ کامپایل strict؛ snapshot دوم؛ `blueprint_report(data)` و مقایسه با `reference_rom.blueprint()` | `calls==1`؛ `quick["mode"]=="quick"`؛ `quick["calls"]==1`؛ `degraded is False`؛ `gate.status=="ok"`؛ `pages==5`؛ `entities==2`؛ `validation.status=="ok"` و `error_count==0`؛ `program["instructions"]` ناخالی؛ `stats_snapshot()["calls"]` تغییری نکرده؛ گزارش `quick.mode/calls` را عبور می‌دهد؛ `"quick" not in report(reference)` | مسیر خوش = دقیقاً یک کال، بدون degrade، قابل‌کامپایل strict، صفر کال واقعی API، تله‌متری quick فقط در گزارش بلوپرینتِ quick ظاهر می‌شود (blueprint_engine.py:126-130) |
| `test_quick_pages_never_exceed_twelve` (خطوط 131-141) | سرریز ۱۶ صفحه → دیوار ۱۲ | ۱۱ صفحهٔ padding به `complete_map` اضافه (جمعاً ۱۶)؛ `run_quick` | `len(data["ui"]["screens"]) == bp.QUICK_MAX_PAGES == 12`؛ یکی از `degraded_reasons` حاوی `"dropped"` | دیوار ۱۲ صفحه (`QUICK_MAX_PAGES`, blueprint_stages.py:1105) سخت است و حذف‌ها در ledger ثبت می‌شوند — هرگز بی‌سروصدا نیست |
| `test_incomplete_map_degrades_and_fills` (خطوط 149-181) | نقشهٔ لاغر: بدون home، بدون entity، template ناشناختهٔ `masonry_wall`، entity مرجع غیرواقعی `Ghost` | `run_quick` با dict `thin`؛ اتصال reasons با `"\|\|"`؛ بررسی fills واقعی با `entity_classes` و `data_model.tables` و `ui.screens[0].route`؛ validate + کامپایل strict | `degraded is True`؛ `"home filled from the default template"` در reasons؛ `"entities filled from the default profile"`؛ `"masonry_wall"` در reasons؛ کلاس‌ها == `["Item"]`؛ جدول == `["items"]`؛ `screens[0].route == "/"`؛ `validation.status=="ok"`؛ کامپایل strict instructions ناخالی | degrade = پرکردنِ قاعده‌محور + ثبت کامل در ledger؛ خروجی حتی از نقشهٔ خراب هم یک سایتِ معتبر است (apply_quick_map؛ صفحهٔ unknown template جایش را نمی‌گیرد و home واقعی در `/` درج می‌شود) |
| `test_unknown_attribute_type_is_recorded_as_string` (خطوط 184-197) | نوع attribute بی‌معنا (`hypercube`) | افزودن attribute `position: hypercube` به `Story`؛ `run_quick`؛ یافتن attribute در کلاس Story | `"hypercube" in یکی از reasons`؛ `position["type"]=="string"`؛ `validation.error_count==0` | نوع ناشناخته به `string` فرومی‌کاهد و دلیلش در ledger است — validator خطا نمی‌بیند |
| `test_no_entities_or_pages_falls_back_to_the_default_map` (خطوط 200-212) | پاسخ خالی مطلق (بدترین حالت صادق) | `run_quick` با dict تقریباً خالی (همهٔ لیست‌ها empty) | `degraded is True`؛ `entity_classes(data)` ناخالی؛ `ui.screens` ناخالی؛ `validation.status=="ok"` | default_quick_map می‌ایستد: quick هرگز دست‌خالی برنمی‌گردد و همیشه یک بلوپرینت معتبر می‌سازد (blueprint_engine.py:564-570) |
| `test_the_call_cap_bounds_the_map_retries` (خطوط 220-238) | API همیشه ۵۰۰ می‌دهد؛ سقف ۳ کال | `boom` که `bp.AIError` می‌دهد؛ `run_quick(..., max_calls=3)` | `calls==3` و `quick["calls"]==3` و `quick["attempts"]==3`؛ `"no usable map after 3 call(s)"` در reasons؛ `"call budget of 3 ran out"`؛ `entity_classes(data)` ناخالی؛ `validation ok`؛ کامپایل strict | «حداکثر ۳ تلاش زیر سقفِ خراب» + دقیق‌بودن صورت‌حساب + fallback قالبی همچنان یک سایت کامل است؛ هرگز retry بی‌سقف وجود ندارد |
| `test_the_seconds_cap_goes_rule_based` (خطوط 241-255) | مدل کند: سقف ثانیه می‌سوزد | `slow_boom` با `sleep(0.08)` و AIError؛ `run_quick(..., max_calls=10, max_seconds=0.05)` | `calls==1` («سقف ثانیه تلاش دوم را متوقف کرد»)؛ `"seconds budget" in reasons`؛ entity ناخالی؛ `validation ok` | سقف ۴۲۰ ثانیه‌ایِ spec به‌صورت local deadline اعمال می‌شود؛ بعد از تمام‌شدن بودجهٔ زمانی هیچ کال دیگری زده نمی‌شود (blueprint_engine.py:537-544) |
| `test_quick_spends_from_the_caller_budget` (خطوط 258-271) | purse مشترک run: بودجهٔ قبلاً خالی | `shared = bp.Budget(max_calls=1)`؛ `shared.take()` برای مصرف تنها کال؛ `run_quick(..., budget=shared)` با نقشهٔ کامل | `calls==0`؛ `quick["calls"]==0`؛ `"call budget of 1 ran out" in reasons`؛ `validation ok` | quick از کیف‌پول run--wide خرج می‌کند و کیف خالی = صفر کال، فقط قالب‌ها؛ پروتکل Budget (`take/exhausted/total`) قرارداد رسمی ورودی است (blueprint_engine.py:486-489, 552-555) |
| `test_quick_honours_a_stop_request` (خطوط 274-283) | درخواست توقف قبل از هر کال | `run_quick(..., should_stop=lambda: True)` | `calls==0`؛ `"stopped by request" in reasons`؛ `validation ok` | همکاری با دکمهٔ stop کاربر: توقف = بدون کال + پرکردن قالبی + ثبت دلیل؛ خروجی همچنان معتبر |
| `test_the_quick_gate_flags_the_critical_three` (خطوط 291-324) | گیت سبک: سه چک بحرانی، هرکدام تنها | ساخت `bp.blank_blueprint()` با معماری دستی (layer `data`, module `m_core`)، دو کلاس با id تکراری `Post`، یک endpoint با handler غیرواقعی `Post.publish`؛ `blueprint_validate.validate_quick(data)` | kinds شامل `"duplicate"` و `"unknown_handler"`؛ `mode=="quick"`؛ `checks == list(QUICK_GATE_CHECKS)` | سه چکِ `("duplicates","references","endpoint_handlers")` دقیقاً همان‌هایی‌اند که quick بر اساسشان degrade می‌کند؛ شکل خروجی validate_quick هم‌ساخت validate است (blueprint_validate.py:342-370) |
| `test_the_quick_gate_stays_light` (خطوط 327-347) | روشن-ماندنِ گیت سبک: prose قرارداد در quick بی‌قضاوت است | همان scaffold تک‌کلاس با متد `save` بدون `description` واقعی (فقط summary)؛ `validate_quick` سپس `validate` | `validate_quick(...)["error_count"] == 0` و هم‌زمان `validate(...)["error_count"] > 0` | گیت quick سومِ چک‌های prose استاندارد را اجرا نمی‌کند — قضاوت کیفیت توصیف‌ها فقط کار `validate` کامل است؛ quick فیلترِ عملیات است نه فیلتر کیفیت |
| `test_standard_run_still_walks_the_nine_stages` (خطوط 442-456) | پایهٔ A/B: مسیر استاندارد ۹ مرحله با پاسخ کنسروی | `_run_standard(monkeypatch)`؛ خواندن validation و کلاس‌ها و `progress.completed` | `validation.status=="ok"`؛ `classes_of == ["Story"]`؛ `sorted(completed) == sorted([...۹ واحد...])` (`context`, `architecture`, `inventory:m_core`, `class:Story`, `methods:Story:0`, `tables:0`, `ui`, `api:m_core`, `usecases:0`) | رفتار استاندارد عیناً قبل از quick است (۹ واحد به همین نام‌ها)؛ ترتیب درون driver مقایسه به‌صورت set — ناهمزمانی workerها به قرارداد تبدیل شده |
| `test_quick_schema_is_the_standard_schema` (خطوط 459-495) | قرارداد A/B: هر دو پایپ‌لاین روی همان brief | `standard = _run_standard(...)`؛ `quick = run_quick(...)`؛ مقایسهٔ set کلیدها در ۱۱ سطح: کلیدهای ریشه (منهای `quick`)، کلیدهای کلاس، کلیدهای متد (اولین متد با `inputs is not None`)، کلیدهای table و column اول، screen اول، endpoint اول، use_case اول، `design_context`، `architecture`؛ سپس دو کامپایل strict | `set(quick.keys()) - {"quick"} == set(standard.keys())`؛ برابری set در همهٔ سطوح بالا؛ `"quick" in quick` و `"quick" not in standard`؛ هر دو کامپایل strict بدون exception | خروجی quick از نظر شکل از استاندارد جداشدنی نیست؛ تنها تفاوت مجاز بلوک تله‌متریِ صادق `data["quick"]` است و داور نهایی (کامپایلر strict) برای هر دو یک حکم می‌دهد |
| `test_the_reference_rom_still_compiles_with_the_new_code` (خطوط 498-503) | لنگر bit-compat | `reference_rom.blueprint()`؛ `validate` کامل؛ کامپایل strict | `validate(...)["status"]=="ok"`؛ کامپایل strict بدون exception | آرتیفکت کانونی استاندارد با کد جدید (بعد از FB) همچنان validate و compile کامل می‌گذرد — تغییرات quick چیزی در مسیر استاندارد نشکسته |

### helperهای بخش A/B

| نام | خطوط | منطق |
|---|---|---|
| `_standard_reply(prompt, system="", **_)` (خطوط 355-431) | روتر ثابت روی مارکرهای متنِ prompt ۹ مرحلهٔ استاندارد: «Distil it into a compact design context» → design_context؛ «Design the architecture» → layered monolith با m_core؛ «Name the classes» → کلاس Story؛ «Design ONE class» → attribute/متد save؛ «Write the full contract» → قرارداد کامل متد با inputs/output؛ «Map these classes onto physical» → جدول stories با دو ستون؛ «Design the screens» → scr_stories؛ «Design the HTTP endpoints» → POST /api/stories با handler Story.save؛ «Write the use cases» → uc1. هر prompt ناشناخته → `AssertionError` (سیم‌کشی مراحل ثابت می‌ماند) |
| `_run_standard(monkeypatch)` (خطوط 434-439) | `monkeypatch.setattr(blueprint_stages, "ask_json", _standard_reply)` و اجرای `bp.build_blueprint(PROPOSAL, path=tmp/bp.json)` داخل TemporaryDirectory — پایپ‌لاین کامل استاندارد با صفر کال واقعی |

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| 1-10 | docstring ماژول | اعلام قرارداد FB: یک کال (حداکثر ۳)، اسکیمای فشرده روی ۱۰ template چرخ، expand قاعده‌محور، کامپایلر strict داور «quick نامرئی» |
| 11-14 | importها | json (مرده)، time، pytest و ماژول‌های موتور |
| 16-18 | importهای lazarus | فاساد bp + stages/validate + compiler/lib/reference_rom |
| 20-34 | `PROPOSAL` | ورودی مشترک quick و standard |
| 37-73 | `complete_map` | نقشهٔ کامل مرجع (۲ entity، ۵ صفحه) |
| 76-90 | `run_quick` | هارنس واحد: جعل فقط کال مدل + tmpdir |
| 93-95 | جداکنندهٔ happy path | شروع بخش اول |
| 98-128 | تست happy path | یک کال، بدون degrade، strict compile، گزارش، صفر کال واقعی |
| 131-141 | تست دیوار ۱۲ صفحه | سرریز صفحه → drop ثبت‌شده |
| 144-146 | جداکنندهٔ degradation | شروع بخش degrade |
| 149-181 | تست نقشهٔ لاغر | fillهای قاعده‌محور واقعی + ledger |
| 184-197 | تست نوع ناشناخته | فروکاست به string + ثبت |
| 200-212 | تست پاسخ خالی | default map به‌عنوان کف |
| 215-217 | جداکنندهٔ budget | شروع بخش بودجه |
| 220-238 | تست سقف کال | ۳ تلاش، صورت‌حساب دقیق، fallback |
| 241-255 | تست سقف ثانیه | deadline محلی متوقف‌کنندهٔ تلاش بعدی |
| 258-271 | تست purse مشترک | صفر کال با بودجهٔ خالی |
| 274-283 | تست should_stop | توقف پاک قبل از کال |
| 286-288 | جداکنندهٔ light gate | شروع بخش گیت سبک |
| 291-324 | تست سه چک بحرانی | duplicate + unknown_handler + شکل checks |
| 327-347 | تست سبک‌ماندن گیت | واگذاری prose به validate کامل |
| 350-352 | جداکنندهٔ A/B | شروع بخش قرارداد A/B |
| 355-431 | `_standard_reply` | کنسروی ۹ مرحلهٔ استاندارد |
| 434-439 | `_run_standard` | هارنس مسیر استاندارد |
| 442-456 | تست ۹ مرحلهٔ استاندارد | پایهٔ مقایسه |
| 459-495 | تست برابری اسکیما | قلب قرارداد A/B در ۱۱ سطح + حکم کامپایلر |
| 498-503 | تست reference ROM | لنگر bit-compat |

## ۷) بازبینی سخت‌گیرانه

- **خط 11 (`import json`)** — import مرده؛ در کل فایل هیچ `json.` وجود ندارد (فایل داده‌ها را به‌صورت dict دستی می‌سازد). باید حذف شود؛ اثر عملی جز نویز لینتر ندارد.
- **خط 241-255 (`test_the_seconds_cap_goes_rule_based`)** — سه ریسک ظریف: (۱) تایمینگ: `sleep(0.08)` در برابر `max_seconds=0.05`؛ اگر scheduler بسیار دیر اولین کال را اجرا کند مشکلی نیست، اما اگر `sleep` به‌دلیل بار CI زیر 0.05 واقعاً طول بکشد و deadline فقط «درست» قبل از تلاش دوم بیاید، ادعای `calls==1` همچنان برقرار است — ریسک واقعی جهت معکوس است: اگر ماشین سریع‌تر از deadline به تلاش دوم برسد قبل از چک `time.monotonic() >= deadline`، تست با calls==2 می‌شکند. از آنجا که sleep(0.08) > 0.05 است و چک پیش از هر تلاشِ بعدی انجام می‌شود (blueprint_engine.py:537-538)، احتمال پایین ولی وابسته به دقت تایمر است. (۲) پیام `"seconds budget"` به متن رشتهٔ `degraded_reasons` (خط 543) کوپل رشته‌ای است. (۳) `time` فقط برای همین تست import شده.
- **خط 220-238 (`test_the_call_cap_bounds_the_map_retries`)** — علاوه بر `call budget of 3 ran out`، دلیل دیگری هم در reasons است (`no usable map after 3 call(s): HTTP 500...`)؛ assertها substring-اند پس شکننده در برابر بازنویسی پیام (مثل `degrade_reasons` بقیهٔ فایل‌های تست این موج). همچنین `attempts==3` را به‌طور ضمنی با `quick["attempts"]` می‌سنجد که فیلد عمومی telemetry است — خوب.
- **خط 140 (`len(...) == bp.QUICK_MAX_PAGES == 12`)** — زنجیرهٔ مقایسه همزمان به مقدار literal 12 و به ثابت ماژول وابسته است؛ اگر دیوار در آینده پارامتریک شود تست همچنان literal 12 را می‌خواهد (تصمیم آگاهانهٔ قفل عددی، اما بدهی تغییر آینده).
- **خط 87-88 و 438 (`f"{tmp}/bp.json"`)** — اتصال مسیر با f-string به‌جای `os.path.join`؛ روی ویندوز مسیر با `/` کار می‌کند (Python آن را می‌پذیرد) ولی استایل ناسازگار با بقیهٔ ریپو که `paths` دارد.
- **خط 467-476 (`next(... for ... if m.get("inputs") is not None`)** — یافتن «اولین متد contracted» در هر دو blueprint؛ اگر ترتیب کلاس‌ها عوض شود یا استاندارد متد contracted در کلاس دیگری بگذارد، `quick_method` و `standard_method` ممکن است متدهای متفاوتی باشند و مقایسهٔ set بی‌معنا شود (false green در برابر false red — سبزِ بی‌معنا محتمل‌تر است چون set کلیدها غالباً یکی است).
- **خط 101/120 (`stats_snapshot`)** — تست به state سراسریِ `lib.STATS` تکیه دارد؛ اگر تست دیگری در همان process هم‌زمان (pytest-xdist نمی‌کند چون per-process است، ولی ترتیب تست‌ها) کال واقعی بزند، snapshot `before` درست است چون delta سنجیده می‌شود — طراحی درست؛ فقط توجه: `before` قبل از run_quick گرفته شده و delta صفر باید بماند؛ هیچ ریسکی ندارد.
- **پوشش‌نیافتگی قراردادی** — هیچ تستی مسیر `budget.walled` (دیوار QUOTA_WALL/429) را در quick پوشش نمی‌دهد (پیام "the API is rate limiting" در blueprint_engine.py:545-547 بدون گیت تستی است)؛ همچنین مسیر `stopped by request mid-map` (توقف بعد از اولین تلاش ناموفق، خط 539-541) و مسیر `quick gate failed with N error(s)` (خط 582-583) بی‌تست مانده‌اند.
- TODO/امنیت/کارایی: مورد خاصی یافت نشد؛ همهٔ تست‌ها آفلاین‌اند و در tmpdir می‌نویسند.

## ۸) اتصال‌ها

با Grep در `src/` و `tests/`:

- **چه کسانی این فایل را مصرف می‌کنند:** هیچ import مستقیمی از `test_blueprint_quick` در src/ یا tests/ وجود ندارد؛ فقط pytest/CI اجرایش می‌کند. ارتباط مفهومی‌اش با `test_budget_gates.py` (دیوار کوتا در `_run_units` مسیر استاندارد) و `test_engine_selftest.py` (لایهٔ blueprint در selftest) است.
- **این فایل چه چیزهایی را مصرف می‌کند (معکوس اتصال‌ها):**
  - `blueprint_engine`: `quick_blueprint`، `build_blueprint`، `blank_blueprint`، `blueprint_report`، `classes_of`، `class_by_id`، `entity_classes`، `QUICK_MAX_PAGES` (re-export از blueprint_stages.py:1105)، `AIError`، `Budget` (re-export از blueprint_store.py:205 با `take/exhausted/walled/total/refund/hit_quota`).
  - `blueprint_stages`: `ask_json` (monkeypatch خط 436)؛ `build_quick_map/apply_quick_map/default_quick_map` غیرمستقیم از داخل quick_blueprint.
  - `blueprint_validate`: `validate_quick`، `QUICK_GATE_CHECKS`، `validate`، `errors_of` (غیرمستقیم).
  - `compiler_engine.compile_blueprint(strict=True)` — داور در ۶ تست.
  - `lib.stats_snapshot` — شمارندهٔ کال واقعی برای اثبات آفلاین‌بودن.
  - `reference_rom.blueprint` — لنگر شکل استاندارد و bit-compat.
