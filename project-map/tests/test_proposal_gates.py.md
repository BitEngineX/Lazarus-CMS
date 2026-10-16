# مستند کامل فایل `tests/test_proposal_gates.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر نسبی | `tests/test_proposal_gates.py` |
| تعداد خطوط واقعی | ۳۰۱ خط (`wc -l`) / آخرین سطر ۳۰۱ |
| حجم | ۱۲۳۵۸ بایت (`stat -c %s`) |
| نوع فایل | Python — ماژول pytest (تست) |
| جایگاه در پکیج | ریشهٔ `tests/`؛ تست ماشین کیفیت proposal — `gate_answer`/`run_gates`/`audit`/`apply_change`/`render_markdown` از `src/lazarus/engine/proposal_engine.py` |
| نقش یک‌خطی | اجرای «توابع واقعی» گیت کیفیت (که تا پیش از این فقط به‌عنوان dependency mock می‌شدند — یافتهٔ zone-3) و قفل ۱۶ قرارداد: خالی/کوتاه/placeholder/سؤال/بلاتصمیم/زبان/تضاد brief/برابری stack/audit دو-لایه/fail-closed/apply_change سه-مسیره/گزارش markdown صادق. |

## ۲) جایگاه در معماری

پروپوزال (stage 3/4/5 پایپ‌لاین) پیش از تأیید کاربر از دو فیلتر عبور می‌کند: گیت‌های **محلی و ارزان** (`gate_answer` به‌ازای هر پاسخ، `run_gates` روی کل سند) و **audit دو-لایه** (`cross_check` قطعیِ محلی همیشه اجرا می‌شود + پاس مدل که اختیاری است و شکستش یعنی `status="partial"`، هرگز «all good» دروغین). `apply_change` بازنویسی هدفمند (brief اول، بعد بازتولید همهٔ پاسخ‌های متأثر) و `render_markdown` گزارشِ حقیقتِ کیفیت است. این فایل هر پنج تابع را با **مدل stub** می‌رانَد (docstring خط ۱۰–۱۱: گیت‌های محلی دقیقاً برای بی‌نیازی از مدل وجود دارند). صدا زننده: فقط runner pytest؛ هم‌راستا با تسک T2.3 که در TASKS.md به `test_proposal_gates.py` ارجاع می‌دهد. مالکیت: **قراردادهای متن پیام‌های گیت** (زیررشته‌هایی مثل `placeholder`، `wrong language`، `contradicts the brief's stack decision` که UI/repair مصرف می‌کنند) و **سه‌گانهٔ ok/stop/error در apply_change**.

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `json` | stdlib | وارد می‌شود ولی **هیچ‌جا استفاده نمی‌شود** (import مرده — خط ۱۳) |
| `pytest` | pytest | خط ۲۹: `@pytest.fixture` |
| `lazarus.engine.proposal_engine` | src | خط ۱۷: `iter_items`, `blank_proposal`, `gate_answer`, `run_gates`, `audit`, `item_by_id`, `apply_change`, `render_markdown` + target سه monkeypatch روی `ask_json` |
| `lazarus.engine.lib.AIError` | src | خط ۱۸: ساخت خطای مدل قلابی در `unavailable`/`down` (و مطابقت با except در audit:738/apply_change:1287) |

Fixture مصرفی pytest: `tmp_path`، `monkeypatch`.

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `LONG` | str (خط ۵۳–۵۴) | `"The product is a personal portfolio website presenting selected projects with detailed case studies and a contact form."` (۱۲۳ کاراکتر) | پاسخِ سالمِ مرجع — بالاتر از `MIN_ANSWER_CHARS=60` (proposal_engine.py:61) و فاقد هر گناه گیت؛ برای تست پاس و مبنای LONG-based تست‌های contradiction |
| `CLEAN_REWRITE` | str (خط ۲۲۳–۲۲۴) | `"The product ships as a personal portfolio with a projects gallery, detailed case studies, and a direct contact form."` | پاسخِ بازنویسی‌شدهٔ stub؛ marker تست‌های apply_change (بقای متن قدیم = شکست رفرش) |

## ۵) کلاس‌ها و توابع

بخش‌بندی کامنت‌ها: `gate_answer` (۴۵)، `run_gates` (۱۳۰)، `audit` (۱۵۱)، `apply_change` (۲۲۰)، `render_markdown` (۲۸۱).

### ۵.۱) helper `set_answer(data, item_id, text)` — خط ۲۱–۲۶
- **ورودی:** data proposal، `item_id`، متن پاسخ.
- **خروجی:** خود item (dict).
- **منطق گام‌به‌گام:** پیمایش `proposal_engine.iter_items(data)` (proposal_engine.py:162)؛ اگر `item["id"] == item_id` → `item["answer"] = text` و return؛ پایان حلقه بدون match → `raise KeyError(item_id)`.
- **نقش:** یافتن id در ۵۸-سؤالی خام بدون دانستن شمارهٔ سکشن؛ شکست صریح به‌جای پاس‌بی‌اثر.

### ۵.۲) fixture `proposal()` — خط ۲۹–۴۲
- **امضا:** `@pytest.fixture` (scope function) — «blank 58-question proposal with a small binding brief».
- **منطق:** `proposal_engine.blank_proposal()` (proposal_engine.py:69) + نوشتن `project_brief` با ۸ کلید: `project_name="Lighthouse Portfolio"`، `project_type="portfolio"`، `content_language="English"`، `has_payments=False`، `has_user_accounts=False`، `stack={frontend: React, backend: Flask, database: PostgreSQL, hosting: Hetzner}`.
- **نقش:** briefِ محدودکننده برای تست‌های contradiction (payments/accounts/stack) و منبع `quality_report` برای markdown (۲/۵۸).

### ۵.۳) helper `gate(section, item_id, answer, brief)` — خط ۴۸–۵۰
- **منطق:** `proposal_engine.gate_answer(section, {"id": item_id, "question": "Q", "answer": answer}, brief)` — بسته‌بندی برای ۱۱ تست گیت.
- **قرارداد:** `gate_answer` (proposal_engine.py:242–308) لیست issues برمی‌گرداند؛ خالی = سالم.

### ۵.۴) یازده تست `gate_answer` — خط ۵۷–۱۲۷

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_an_empty_answer_is_the_first_failure` (۵۷–۵۸) | پاسخ `""` | `gate("overview","ov1","",{})` | `== ["empty answer"]` — **دقیقاً و فقط این** (return زودهنگام، proposal_engine.py:248–249) | خالی اولین و تنها شکست گزارش‌شده |
| `test_a_too_short_answer_is_flagged` (۶۱–۶۳) | `"A blog."` (۷ کاراکتر < 60) | gate با brief `{}` | `any("too short" in i)` (پیام `too short (7 chars, need 60+)`، :۲۵۲) | آستانهٔ MIN_ANSWER_CHARS با متن عدددار |
| `test_a_placeholder_phrase_is_not_an_answer` (۶۶–۷۰) | جملهٔ ۱۱۹کاراکتریِ حاوی `currently unknown` | gate | `any("placeholder" in i)` (از `PLACEHOLDERS` + `contains`، :۲۵۴–۲۵۶) | واژه‌نامهٔ placeholder — طول تنها فریب نمی‌دهد |
| `test_an_answer_ending_in_a_question_is_flagged` (۷۳–۷۶) | LONG با نقطهٔ آخر → `", should we also add analytics?"` | gate | `any("asks the user a question" in i)` (:۲۵۸–۲۵۹) | پاسخ باید تصمیم بگیرد نه سؤال بپرسد |
| `test_a_decision_question_must_commit_to_one_option` (۷۹–۸۳) | `"Django or Flask or FastAPI"` در qid=`ts1` (عضو `_DECISION_REQUIRED`، :۲۱۹/۲۲۲) | section `technology_stack` | `any("multiple options" in i)` (شمارش `or`/` یا ` ≥ 2، :۲۶۲–۲۶۵) | بلاتصمیمی فقط در سؤالات تصمیم‌دار (فهرست `_DECISION_REQUIRED`) |
| `test_a_persian_project_rejects_a_latin_answer` (۸۶–۹۱) | brief `content_language="Persian"` + پاسخ کاملاً لاتین | gate | `any("wrong language" in i)` (نسبت اسکریپت زیر آستانهٔ سکشن overview = 0.30، :۲۶۸–۲۷۴) | سازگاری زبان انسانی با brief |
| `test_a_payment_contradiction_is_caught_against_the_brief` (۹۴–۹۹) | پاسخ Stripe/ledger + brief `has_payments=False` | gate | `any("payments" in i)` (`_PAYMENT_WORDS`، :۲۷۷–۲۸۲) | تضاد scope با brief (payments) |
| `test_declaring_ecommerce_out_against_a_paid_brief_is_flagged` (۱۰۲–۱۰۷) | brief `has_payments=True` + پاسخ «no store/cart» در qid=`con4` | section `constraints` | `any("e-commerce" in i)` (`_ECOMMERCE_OUT`، :۲۸۳–۲۸۸) | تضاد معکوس (انکار e-commerce در پروژهٔ پولی) |
| `test_end_user_accounts_against_an_accountless_brief_are_flagged` (۱۱۰–۱۱۵) | brief `has_user_accounts=False` + پاسخ no-credentials در qid=`sec1` | section `security` | `any("accounts" in i)` (`_AUTH_WORDS` با استثنای admin/مدیر، :۲۸۹–۲۹۴) | تضاد accounts؛ گریز از سانسور admin |
| `test_a_stack_answer_must_echo_the_briefs_choice` (۱۱۸–۱۲۳) | پاسخ htmx/templates در qid=`ts2` + brief `stack.frontend="React"` | gate | `any("contradicts the brief's stack decision" in i)` (توکن اول `React` غایب در پاسخ، :۲۹۶–۳۰۶) | echo بودن stack با brief (مقایسهٔ case-insensitive توکن‌محور) |
| `test_a_clean_answer_passes_every_gate` (۱۲۶–۱۲۷) | LONG سالم | gate با brief `{}` | `== []` | مسیر سبز کامل — هیچ گیت false-positive ندارد |

### ۵.۵) `test_run_gates_marks_each_answer_and_collects_failures(proposal)` — خط ۱۳۳–۱۴۸

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_run_gates_marks_each_answer_and_collects_failures` | سند کوچکِ دست‌ساز (۲ سؤال) به‌جای blank ۵۸تایی — کامنت خط ۱۳۴–۱۳۶: blank برای هر سؤال پاسخ کنسرو دارد و ده‌ها مورد مشروع گیت را می‌بُرد؛ رفتار کل-سند از apply_change آزموده می‌شود | ۱) `tiny = {"project_proposal": {"overview": [ov1=LONG, ov2="The hosting choice is unknown for now."]}}`. ۲) `failures = proposal_engine.run_gates(tiny)`. | ① `set(failures) == {"ov2"}` (فقط id خراب‌ها). ② `ov1["sufficient"] is True`. ③ `ov2["sufficient"] is False and ov2["issues"]` (عطف درجا، proposal_engine.py:315–320). | قرارداد خروجی `run_gates`: `{item_id: [issues]}` + نگارش درجا `issues`/`sufficient` روی itemها. |

### ۵.۶) چهار تست `audit` — خط ۱۵۴–۲۱۷

helper `_only_db_contradiction_expected(result)` — خط ۱۶۰–۱۶۲: `len(contradictions) == 1` و `contradictions[0]["fix_id"] == "ts3"` (قرارداد انتساب fix به id پاسخِ متضاد، از cross_check :647–648).

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_an_unanswered_proposal_is_audited_as_empty` (۱۵۴–۱۵۷) | proposal خام بدون هیچ پاسخ | `audit(proposal)` | `status == "empty"`؛ `contradictions == []` (proposal_engine.py:674–676) | شاخهٔ صفر-پاسخ؛ audit هزینهٔ کالی نمی‌پردازد |
| `test_the_deterministic_cross_check_finds_a_database_conflict` (۱۶۵–۱۸۵) | پاسخ ts3=`"All data lives in MySQL..."` در برابر brief `database: PostgreSQL` — با مدل کاملاً قطع | ۱) `set_answer(proposal,"ts3",...)`. ۲) `monkeypatch.setattr(proposal_engine,"ask_json", unavailable)` که `raise AIError("no key configured")` (خط ۱۷۶–۱۷۹). ۳) `audit(proposal)`. | ① `status == "partial"`. ② `result["ai"].startswith("unavailable")` (:۷۳۸–۷۳۹ `f"unavailable: {exc}"[:120]`). ③ `_only_db_contradiction_expected(result)` — تضاد محلی حتی بدون مدل. ④ `item_by_id(proposal,"ts3")["consistent"] is False` (:۷۴۴–۷۴۶). | دو-لایگی audit: cross_check قطعیِ همیشه-اجرا + fail آشکار مدل به partial (نه ok دروغین) |
| `test_a_clean_proposal_with_a_working_model_pass_is_ok` (۱۸۸–۲۰۰) | ov4 (عضو `_AUDIT_IDS`، کامنت خط ۱۹۰–۱۹۱: بدون پاسخِ تصمیم‌دار، پاس مدل اصلاً تریگر نمی‌شود و status می‌ماند partial) + مدل سالم | ۱) `set_answer(proposal,"ov4",LONG)`. ۲) `ask_json → {"contradictions": []}`. ۳) `audit(proposal)`. | ① `status == "ok"`. ② `contradictions == []`. ③ `ov4["consistent"] is True`. | شاخهٔ سبز: digest غیروفارغ → کال مدل → `ai_status="ok"` (خط ۷۲۱) ⇒ status="ok" (:۷۴۹) |
| `test_the_model_pass_cannot_invent_ids_and_fails_closed` (۲۰۳–۲۱۷) | مدل دروغگو دو contradiction می‌دهد: یکی id واقعی (ov4) و یکی `ghost-id` | ۱) `set_answer(proposal,"ov4",LONG)`. ۲) `ask_json → lying_model`. ۳) `audit(proposal)`. | ① `status == "ok"` (کامنت خط ۲۱۶: مدل جواب داد پس نه partial). ② `[c["fix_id"] ...] == ["ov4"]` — ghost رد شده (:۷۲۹ شرط `item_by_id(data, fix_id)`) | fail-closed در برابر ابداع id توسط مدل؛ فقط contradictionهای متصل به پاسخ واقعی می‌مانند |

### ۵.۷) سه تست `apply_change` — خط ۲۲۰–۲۷۸

helper `_change_model(planning)` — خط ۲۲۷–۲۳۵: `fake_ask(prompt, system="", **_kw)` با روتینگ سه‌گانه روی محتوای prompt: `"affected_ids" in prompt` → planning (دیکشنری طرح تغییر)؛ `"contradictions" in prompt` → `{"contradictions": []}` (پاس audit دوم)؛ بقیه → `{"answer": CLEAN_REWRITE}` (پاس `_repair_one`). یعنی «سه نقش apply_change در یک stub».

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_a_change_updates_the_brief_the_answer_and_the_flags` (۲۳۸–۲۵۴) | تغییر «we now sell a service» → brief `has_payments=True` + بازنویسی ov1 | ۱) `set_answer(proposal,"ov1","Old text ...")`. ۲) `planning = {"brief": {"has_payments": True}, "affected_ids": ["ov1"], "summary": "added a paid tier"}`. ۳) `ask_json → _change_model(planning)`. ۴) `apply_change(proposal, "we now sell a service")`. | ① `result["ok"] is True` ② `result["updated"] == 1` ③ `proposal["project_brief"]["has_payments"] is True` (ادغام brief، :۱۲۹۳–۱۳۰۳) ④ `item_by_id(proposal,"ov1")["answer"] == CLEAN_REWRITE` ⑤ `proposal["confirmed"] is False and proposal["user_confirmed"] is False` (کامنت ۲۵۲: «A changed proposal is an unconfirmed proposal, by contract»، :۱۳۸۰–۱۳۸۱) ⑥ `proposal["audit"]["status"] == "ok"` (ریفرش audit، :۱۳۷۲–۱۳۷۸) | قرارداد «تغییر = brief اول + بازنویسی همهٔ متأثر + ابطال تأیید + audit تازه» |
| `test_a_change_with_no_matching_answers_fails_honestly` (۲۵۷–۲۶۵) | planning با `affected_ids: []` | `apply_change(proposal, "make it blue")` | `result["ok"] is False`؛ `"no answers matched" in result["error"]` (:۱۳۰۹–۱۳۱۰ دقیق `"no answers matched the request"`) | شکست صادق به‌جای noop سبز |
| `test_a_change_survives_a_model_outage_with_a_clear_error` (۲۶۸–۲۷۸) | `ask_json → raise AIError("quota exhausted")` | `apply_change(proposal, "we now sell a service")` | ① `ok is False` ② `"quota exhausted" in result["error"]` (:۱۲۸۷–۱۲۸۸ عین `str(exc)`) ③ `item_by_id(proposal,"ov1")["answer"] != CLEAN_REWRITE` (متن قدیم دست‌نخورده) | قطعیِ مدل هرگز پاسخ را نصفه بازنویسی نمی‌کند؛ پیام خطا عین علت |

### ۵.۸) `test_the_markdown_report_tells_the_truth_about_quality(proposal, tmp_path)` — خط ۲۸۴–۳۰۱

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_the_markdown_report_tells_the_truth_about_quality` | گزارش markdown باید وضعیت واقعی کیفیت را بازتاب دهد (۱ پاسخ سالم، ۱ گیرکرده، audit partial) | ۱) `set_answer(proposal,"ov1",LONG)`؛ `bad = set_answer(proposal,"ov2","The hosting choice is unknown for now.")`. ۲) `run_gates(proposal)`. ۳) `proposal["audit"] = {"status": "partial", "ai": "skipped", "contradictions": []}` (خط ۲۸۹–۲۹۰). ۴) `text = render_markdown(proposal, str(tmp_path/"proposal.md"))`. | ① `text == target.read_text("utf-8")` (خروجیِ برگشتی = فایلِ نوشته‌شده، `atomic_write` :۱۴۵۲). ② `"# Lighthouse Portfolio" in text` (:۱۴۰۰). ③ `"Answered: 2/58" in text` (از `quality_report` :۸۶۵/:۱۴۲۹). ④ `"Audit: partial" in text`. ⑤ `"`NEEDS WORK`" in text and "placeholder" in text` (status دوحالتی :۱۴۴۰–۱۴۴۹ + دلیل گیت). ⑥ `bad["id"] in text or bad["question"] in text`. | صداقت گزارش: هر سؤالِ خراب با `NEEDS WORK` + reason؛ شمارنده‌ها واقعی؛ بازگشت=دیسک |

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۱۲ | docstring ماژول | یافتهٔ zone-3 (پنج تابع هرگز مستقیم اجرا نشده بودند) + فلسفهٔ stub |
| ۱۳–۱۸ | importها | json (مرده)/pytest/proposal_engine/AIError |
| ۲۱–۲۶ | helper `set_answer` | جای‌گذاری پاسخ با شکست صریح |
| ۲۹–۴۲ | fixture `proposal` | blank ۵۸ + brief محدودکننده |
| ۴۵–۵۴ | کامنت بخش + helper `gate` + ثابت `LONG` | بسته‌بندی گیت و پاسخ مرجع |
| ۵۷–۱۲۷ | ۱۱ تست gate_answer | کل واژگان گیت‌های محلی |
| ۱۳۰–۱۴۸ | کامنت بخش + تست run_gates | نگاشت failures + عطف درجا |
| ۱۵۱–۲۱۷ | کامنت بخش + helper + ۴ تست audit | empty/partial-بدون-مدل/ok/فیلتر-id |
| ۲۲۰–۲۷۸ | کامنت بخش + ثابت + helper + ۳ تست apply_change | سبز/no-match/قطعیِ مدل |
| ۲۸۱–۳۰۱ | کامنت بخش + تست render_markdown | صداقت گزارش |

## ۷) بازبینی سخت‌گیرانه

1. **خط ۱۳ — `import json` مرده:** در کل فایل مصرف ندارد (Grep تأیید می‌کند)؛ در src هم `json.dumps` فقط داخل prompt audit است. لینتر سطح پروژه این را نمی‌گیرد یا noqa ندارد.

2. **خط ۱۷۹ — monkeypatch روی `ask_json` به‌عنوان attribute ماژول:** در audit (:۷۰۸) و apply_change (:۱۲۸۰) فراخوانی به‌صورت نام سادهٔ ماژول است پس patch می‌گیرد؛ اما اگر روزی `ask_json` در تابع import شود (`from .lib import ask_json`)، patch بی‌اثر می‌شود و تست با کال واقعی می‌میرد. وابستگی تست به الگوی فراخوانی، نه فقط به نام.

3. **خط ۲۸۹–۲۹۰ — جای‌گذاری دستی `proposal["audit"]`:** تست markdown audit را به‌صورت dict دستی تزریق می‌کند و `quality_report` آن را می‌خواند؛ اگر شکل dict audit تغییر کند (کلید تازه یا تغییر `ai`)، این تست به‌جای قرمزشدنِ معنادار فقط ساکت متن پیش‌فرض می‌رود (مثلاً `Audit: ...` را با مقدار تازه چاپ می‌کند و assert چهارم می‌میرد — قابل‌قبول، ولی تزریق دستی یعنی مسیر واقعی `audit()` در این تست دور زده شده).

4. **خط ۶۸ — پاسخ placeholderِ ۱۱۹کاراکتری زیر آستانه نمی‌ماند:** تست placeholder عمداً بلند است تا فقط گیت placeholder سیگنال بدهد؛ ولی assert `any(...)` است — اگر گیت‌های دیگر هم issue بدهند تست سبز می‌ماند؛ یعنی «تنها بودن دلیل» هیچ‌جا قفل نشده (به‌جز تست اول که exact است). سطح assert inاختلافی: برخی تست‌ها exact (۵۸/۱۲۷/۱۳۹)، بقیه `any`.

5. **خط ۲۴۵ — `apply_change` با `should_stop=None`:** مسیر stop (`{"ok": False, "stopped": True}`، :۱۲۲۶–۱۲۳۹ و :۱۳۲۶–۱۳۷۰) در این فایل بی‌تست است — در تضاد با docstring تابع که آن را قرارداد کامل معرفی می‌کند؛ «نامشخص» که آیا در test_stop_signal یا elsewhere پوشش دارد (در این فایل قطعاً ندارد).

6. **خط ۳۰۰ — `"placeholder" in text` روی کل گزارش:** کافی است placeholder در **هر** جای متن (مثلاً یک answer سالم که اتفاقاً واژه را دارد) بیاید؛ عطفِ NEEDS WORK↔placeholder-همزمانی نه. ریسک کم ولی سبز-کاذب ممکن.

## ۸) اتصال‌ها

**چه کسانی این فایل را مصرف می‌کنند:** فقط runner pytest. ارجاع متنی: `docs/TASKS.md`/`project-map/docs/TASKS.md.md:188` (T2.3 — «tests/test_editor.py/test_proposal_gates.py»)، `docs/reviews/zone-3*` (منشأ یافتهٔ «هرگز مستقیم اجرا نشده»)، docstring خود `proposal_engine.py`.

**این فایل چه چیزهایی را مصرف می‌کند (Grep در src/):**
- `proposal_engine.py:242` — `gate_answer` (۱۱ تست؛ آستانه‌ها/واژه‌نامه‌ها: `MIN_ANSWER_CHARS:61`, `PLACEHOLDERS`, `_DECISION_REQUIRED:219/222`, `_LANG_THRESHOLD:222`, `_LANG_DEFAULT:223`, `_script_ratio:206`, `_PAYMENT_WORDS`, `_ECOMMERCE_OUT`, `_AUTH_WORDS`, `_BRIEF_KEYS:328`)
- `proposal_engine.py:311` — `run_gates` (تست ۵.۵ + داخل apply_change)
- `proposal_engine.py:625/659/614` — `cross_check`/`audit`/`_AUDIT_IDS` (تست‌های ۵.۶؛ رفتار :۶۷۴–۷۵۲)
- `proposal_engine.py:1231` — `apply_change` (تست‌های ۵.۷؛ :۱۲۸۰ `ask_json`, :۱۳۰۹ خطای no-match، :۱۳۸۰ ابطال تأیید)
- `proposal_engine.py:1396` — `render_markdown` (تست ۵.۸؛ `quality_report:865`, `atomic_write`)
- `proposal_engine.py:69/162/168` — `blank_proposal`/`iter_items`/`item_by_id`
- `lazarus/engine/lib.py` — `AIError` (شکست‌های stub) و `ask_json` (نامِ patch-target)

**جهت برعکس (src → این فایل):** صفر.
