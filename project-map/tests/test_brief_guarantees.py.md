# مستند کامل فایل `tests/test_brief_guarantees.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر نسبی | `tests/test_brief_guarantees.py` |
| تعداد خطوط واقعی | ۱۴۷ خط (wc -l؛ سطر آخر با `\n` بسته می‌شود) |
| حجم بایت | ۶٬۶۸۲ بایت (stat) |
| نوع فایل | pytest — ماژول تست تضمین‌های سند brief بدون هیچ کال مدل |
| جایگاه در پکیج | لایهٔ تست‌های موتور (`tests/`)، مالک قرارداد دو اصلاحِ گران‌قیمتِ `build_brief`: (۱) تشخیص اسکریپت بر خوداظهاری مدل مقدم است، (۲) stack سند باید stackِ واقعاً build‌شونده (پروفایل Flask+React+SQLite) باشد |
| نقش یک‌خطی | قفل‌کردن دو یادگیریِ تاریخی پروژه — برچسب زبان اشتباه و وعدهٔ زیرساخت اشتباه — روی مسیر تولیدِ واقعیِ brief |

## ۲) جایگاه در معماری

این فایل درست بالای نقطهٔ اتصال Proposal می‌نشیند: همهٔ ۵۸ پاسخ بعدیِ پایپ‌لاین از `project_brief` رنگ می‌گیرند، پس یک فیلدِ غلط در brief کل سند و کپی سایت را خراب می‌کند (docstring خط 8-11 این حادثهٔ واقعی را نقل می‌کند). تست‌ها `proposal_engine.build_brief` تولیدی را با فقط-جعل‌شدهٔ `ask_json` می‌رانند تا مسیر `_normalize_brief` (خطوط 412-450) و `_bind_stack_to_profile` (خطوط 901-946) واقعی باقی بمانند؛ چهار تست پایانی مستقیماً `_bind_stack_to_profile` و `_same_technology` را واحد می‌سنجند. مصرف‌کنندهٔ فایل فقط pytest/CI است؛ پیامش به نگهدارنده: «مدل پیش‌نویس می‌دهد، سندِ نهایی با قواعد لوکال اصلاح می‌شود — این دو اصلاح نباید در بازآرایی‌ها گم شوند».

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `from __future__ import annotations` | stdlib (خط 19) | نحو annotation مدرن؛ در این فایل عملاً بی‌اثر (بدون annotation) |
| `proposal_engine as pe` | `lazarus.engine` (خط 21) | `build_brief` (مسیر واقعی)، `ask_json` (monkeypatch)، `_bind_stack_to_profile` و `_same_technology` (تست واحد white-box) |

هیچ import دیگری — نه pytest صراحتاً (فقط fixture `monkeypatch` از آرگومان تست)، نه json، نه intake — وجود ندارد. fixture مشترک conftest هم مصرف نمی‌شود.

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| (ندارد) | — | — | فایل هیچ ثابت سطح-ماژولی ندارد؛ همهٔ داده‌ها محلیِ helperها و تست‌هاست |

## ۵) کلاس‌ها و توابع

### helper `_reply_with(**overrides)` (خطوط 28-34)

| ورودی | خروجی | raises |
|---|---|---|
| `**overrides` — کلید/مقدارهای جایگزینِ نام‌دار | `dict` — پاسخ مدل در شکلِ خواسته‌شدهٔ prompt | ندارد |

منطق: پاسخ پایه با ۶ کلید (`project_name="My Blog"`, `project_type="blog"`, `content_language="English"`, `ui_language="English"`, `ui_direction="ltr"`, `stack={}`) می‌سازد و سپس `reply.update(overrides)` فقط شکاف‌های نام‌دار را عوض می‌کند. عمداً فاقد بقیهٔ کلیدهای prompt (core_features و...) است تا defaultهای `_BRIEF_KEYS` در normalizer هم ضمنی پوشش داده شوند.

### helper `_brief_with_reply(monkeypatch, reply, *, language="")` (خطوط 37-40)

| ورودی | خروجی | raises |
|---|---|---|
| fixture monkeypatch؛ `reply: dict`؛ `language: str` | `dict` — brief نرمال‌شده | `AIError` اگر reply dict نباشد (اینجا هرگز) |

منطق: `monkeypatch.setattr(pe, "ask_json", lambda *a, **k: dict(reply))` (کپی سطحی در هر کال، تا نشتی mut نشود) و سپس اجرای `pe.build_brief("یه وب‌لاگ شخصی می‌خواهم", language=language)`. نکتهٔ کلیدی: تشخیص زبانِ واقعی اینجا رخ نمی‌دهد — `language` از بالا (intake) تزریق می‌شود و متن فارسیِ description صرفاً صحنه‌سازی است؛ این تست قراردادِ override در `_normalize_brief` را می‌سنجد نه `detect_language` را (آن در intake/test_quick_mode پوشیده شده).

### تست‌ها (به ترتیب فایل)

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_script_detection_overrides_the_models_guess` (خطوط 43-60) | حادثهٔ واقعی: بریف کوتاه فارسی که مدل آن را English برچسب زد | reply با `content_language="English"`, `ui_language=""`, `ui_direction="ltr"`؛ اجرای `build_brief` واقعی با `language="Persian"` | `content_language=="Persian"`؛ `ui_language=="Persian"` (شکاف خالی از تشخیص پر شد)؛ `ui_direction=="rtl"` | تشخیص اسکریپت بر خوداظهاری مدل مقدم است (proposal_engine.py:431-439)؛ جهت UI تابعِ زبانِ کاربر است حتی اگر مدل ltr گفته باشد |
| `test_arabic_detection_also_flips_the_direction` (خطوط 63-69) | عربی، عضو دومِ جفت rtl | reply با `ui_direction="ltr"`؛ `language="Arabic"` | `content_language=="Arabic"`؛ `ui_direction=="rtl"` | جفت rtl = {Persian, Arabic} — نرمال‌ساز آن را با یک شرط واحد مدیریت می‌کند (خط 438) |
| `test_a_ui_language_the_model_did_fill_is_not_clobbered` (خطوط 72-83) | مدل ui_language را صریح پر کرده | reply با `ui_language="German"`؛ `language="Persian"` | `content_language=="Persian"`؛ `ui_language=="German"` (پاک نشد)؛ `ui_direction=="rtl"` | مالکیتِ detection فقط `content_language` است؛ ترکیب `ui_language` غیرهم‌زبان + rtl جهتِ کاربر ترکیبِ معتبر و مستند است |
| `test_without_detection_the_models_answer_stands` (خطوط 86-93) | بدون تشخیص (language خالی) | reply انگلیسی/ltr؛ `language=""` | `content_language=="English"`؛ `ui_direction=="ltr"` | override فقط با شاهدِ تشخیص رخ می‌دهد؛ در نبودش پاسخ مدل عیناً می‌ماند (خط 431 گارد `if language:`) |
| `test_a_stack_the_profile_cannot_build_is_bound_to_the_profile` (خطوط 100-110) | حادثهٔ دوم: «PostgreSQL on Render» | brief دستی با stack {React/Flask/PostgreSQL/Render}؛ فراخوانی مستقیم `pe._bind_stack_to_profile(brief)` | `stack.database=="SQLite"`؛ `"Render" not in stack.hosting` (به `self-hosted (single process)` بسته شد)؛ `len(assumptions)==1`؛ `"PostgreSQL -> SQLite" in assumptions[0]` | stack سند = stack آرتیفکت؛ جابجایی ثبت می‌شود نه بی‌صدا (proposal_engine.py:918-946)؛ frontend "React" و backend "Flask" به‌عنوان هم‌فناوریِ پروفایل بدون تغییر می‌مانند |
| `test_a_correct_stack_is_left_alone_and_adds_no_assumption` (خطوط 113-123) | املای متفاوت از stack خودِ پروفایل | stack {«React with Vite»، «Flask + Flask-CORS»، SQLite، self-hosted}؛ `_bind_stack_to_profile` | frontend و backend دست‌نخورده؛ `assumptions==[]` | هم‌فناوریِ املایی (`_same_technology`) «اصلاح» نمی‌شود — افزودن اضافه‌کاری به assumptions ممنوع (خط 931-932) |
| `test_a_missing_stack_is_filled_in_without_claiming_a_change` (خطوط 126-133) | stack خالی مطلق | `stack={}`؛ `_bind_stack_to_profile` | database==SQLite؛ backend==Flask؛ `assumptions==[]` | پرکردنِ شکاف ≠ تغییرِ اعلام‌شده؛ ledger فقط برای overrideهای واقعی (خط 933: `if declared:`) |
| `test_a_non_dict_stack_does_not_crash_the_brief` (خطوط 136-140) | stack از جنس رشته | `stack="React and Flask"`؛ `_bind_stack_to_profile` | `isinstance(brief["stack"], dict)`؛ database==SQLite | مدلِ منحرف (غیر dict) brief را نمی‌شکند — جایگزین با dict پروفایل (خط 925-926) |
| `test_same_technology_matches_on_the_name_not_the_phrasing` (خطوط 143-147) | مقایسهٔ نام-محورِ فناوری | چهار فراخوانی مستقیم `pe._same_technology` | True برای «React with Vite and TypeScript»↔«React (Vite)» و «sqlite3 file on disk»↔«SQLite»؛ False برای PostgreSQL↔SQLite و Vue↔React (Vite) | تطبیق با توکن‌های >۲ حرفِ استانداردِ کسر-شده از `real` در متنِ `declared` است (خط 949-955) — پایهٔ تصمیم «اصلاح کن / رها کن» |

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| 1-17 | docstring ماژول | نقلِ دو شکست گران: برچسب English روی بریف فارسی و وعدهٔ PostgreSQL/Render؛ اعلام قاعدهٔ «هر دو بدون کال API تست می‌شوند» |
| 19-21 | importها | future annotations + proposal_engine |
| 24-26 | جداکنندهٔ بخش Language | مرز مفهومی دو قرارداد |
| 28-34 | `_reply_with` | سازندهٔ پاسخ مدل با جایگزینی نام‌دار |
| 37-40 | `_brief_with_reply` | هارنس اجرای `build_brief` تولیدی با کال جعلی |
| 43-60 | تست override فارسی | حادثهٔ شمارهٔ ۱ — detection wins |
| 63-69 | تست عربی | عضو دوم جفت rtl |
| 72-83 | تست ui_language پرشده | مرز مالکیت detection |
| 86-93 | تست بدون detection | گارد `if language:` — مدل سر جای خودش |
| 96-98 | جداکنندهٔ Stack | مرز قرارداد دوم |
| 100-110 | تست بستن stack ناسازگار | PostgreSQL/Render → SQLite/self-hosted + assumption |
| 113-123 | تست stack درست | املای متفاوت اصلاح نمی‌شود |
| 126-133 | تست stack خالی | fill بدون ادعای تغییر |
| 136-140 | تست stack غیر dict | مقاومت به ورودی منحرف |
| 143-147 | تست `_same_technology` | ۴ کیس معیار تطبیق نام-محور |

## ۷) بازبینی سخت‌گیرانه

- **خط 40 + proposal_engine.py:431-439 (تشخیص از بیرون تزریق می‌شود)** — هیچ تستی در این فایل اتصالِ واقعیِ «متنِ کاربر → detect_language → build_brief» را نمی‌سنجد؛ متن فارسیِ description (خط 40) هرگز مصرف نمی‌شود و اگر کسی ترتیب intake→brief را در caller خراب کند این گیت سبز می‌ماند (پوشش آن در `test_quick_mode.py:297-311` و مسیر وبهوست است، نه اینجا).
- **proposal_engine.py:952-954 (سطوح `_same_technology`) و خط 143-147 این تست** — تطبیق substring است: توکنِ `react` در «React Native» هم هست، پس `_same_technology("React Native", "React (Vite)")` برابر True می‌شود و استکِ وعده‌داده‌شدهٔ «React Native» بدون اصلاح و بدون assumption در سند می‌ماند — دقیقاً نوع خطایی که این فایل ادعای پیشگیری از آن را دارد. تست فقط چهار کیس راست را قفل کرده؛ مثال کاذبِ مثبت (React Native، یا توکن‌های کوتاه‌تر از ۳ حرف مثل «Go») بی‌گیت است.
- **خط 100-110** — assert `"PostgreSQL -> SQLite" in assumptions[0]` به قالب دقیق رشتهٔ ledger (`f"{slot}: {declared} -> {real}"`) وابسته است؛ بازنویسی پیام assumption تست را می‌شکند (کوپل رشته‌ای، هم‌الگوی بقیهٔ فایل‌های تست این موج). همچنین تست چک نمی‌کند که hosting هم در همان assumption един ثبت شده (`Render -> self-hosted (single process)`)؛ فقط `not in stack.hosting`.
- **پوشش‌نیافتگی قراردادی** — سومین تضمینِ `_normalize_brief` (خطوط 442-449: حذف overlap بین core_features و out_of_scope و پاک‌سازی ecommerce وقتی has_payments) در این فایل بی‌تست است، با آنکه عنوان فایل «guarantees جمعِ brief» است؛ پوشش آن فقط به‌طور غیرمستقیم در test_quick_mode (تعداد filled) می‌گذرد. همچنین مسیر `AIError("brief was not a JSON object")` در build_brief:407-408 و مسیر کاست‌بول‌های رشته‌ایِ `_normalize_brief:425-426` (`"true"/"yes"/"1"`) اینجا تست نشده‌اند.
- **خط 28-34 (`_reply_with`)** — پاسخ پایه عمداً ناقص است؛ اگر `_BRIEF_KEYS` روزی کلید الزامیِ غیرقابل-defaultگیری بگیرد، تست‌ها همچنان سبز می‌مانند چون defaultها سمت موتور اعمال می‌شوند (خوب)، اما هیچ تستی شکل کامل پاسخ prompt را قفل نمی‌کند.
- TODO/کد مرده/امنیت: موردی یافت نشد — فایل تمیز، کوچک و بدون IO است.

## ۸) اتصال‌ها

با Grep در `src/` و `tests/`:

- **چه کسانی این فایل را مصرف می‌کنند:** هیچ import مستقیمی از `test_brief_guarantees` در src/ یا tests/ وجود ندارد؛ فقط pytest/CI اجرایش می‌کند. هم‌خانوادهٔ مفهومی‌اش `test_quick_mode.py` (مسیر quick همان `_normalize_brief` را قفل می‌کند) و `test_proposal_gates.py` (گیت‌های answer) هستند.
- **این فایل چه چیزهایی را مصرف می‌کند (معکوس اتصال‌ها):**
  - `proposal_engine.build_brief` (خط 350-409) — مسیر تولید واقعی با prompt کامل.
  - `proposal_engine.ask_json` — تنها نقطهٔ جعل (monkeypatch خط 39).
  - `proposal_engine._normalize_brief` (خط 412-450) — اعمال override زبان و بستن stack (غیرمستقیم از build_brief).
  - `proposal_engine._bind_stack_to_profile` (خط 901-946) — مستقیم در چهار تست پایانی.
  - `proposal_engine._same_technology` (خط 949-955) — مستقیم در تست آخر.
