# مستند کامل فایل `src/lazarus/engine/proposal_runner.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `src/lazarus/engine/proposal_runner.py` |
| تعداد خطوط واقعی | ۵۱۰ (`wc -l`؛ ۱۸٬۶۸۸ بایت) |
| نوع فایل | Python — ماژول اجرایی CLI (تعاملی، `input()`-محور) |
| جایگاه در پکیج | `lazarus.engine` — لایهٔ موتور، کنار `proposal_engine.py` و `blueprint_engine.py` |
| نقش یک‌خطی | پوستهٔ گفتگوی تعاملی (interactive shell) دور `proposal_engine` — جمع‌آوری توصیف پروژه از انسان، ساخت/بازبینی/تأیید Proposal و سپس ساخت Blueprint، همراه با حافظهٔ مکالمهٔ فایلی. |

نکتهٔ نام‌گذاری: با وجود پسوند «runner»، این فایل فقط برای پروپوزال نیست؛ منوی `main()` (خط ۴۶۳) هر دو مرحلهٔ Proposal (گزینه‌های ۱–۵) و Blueprint (گزینهٔ ۷) را پوشش می‌دهد. docstring خط ۲ آن را «interactive command line» می‌نامد و خط ۴–۵ تصریح می‌کند: «منطق تولید همه در engine است؛ این فایل فقط با انسان حرف می‌زند».

## ۲) جایگاه در معماری

این فایل رابط کاربری ترمینالیِ مستقلِ موتور است و بیرون از پایپ‌لاین وب (chat → Proposal → Blueprint → ISA → ASM → executor) می‌ایستد: web/app.py و `lazarus.__main__` هیچ ارجاعی به آن ندارند و `pyproject.toml:22-23` تنها `lazarus = "lazarus.__main__:main"` (که فقط وب را بالا می‌آورد) را wire کرده است — یعنی تنها راه اجرا `python -m lazarus.engine.proposal_runner` است. بازبینی crosscheck (`docs/reviews/zone-3-crosscheck.md:52`) آن را «پوستهٔ CLI دوم conversation با سیستم حافظهٔ سوم» توصیف کرده که منطق موازی با مسیر وب دارد. فراخوانندگان واقعی در سورس فقط دو مورد است: `engine/test_runner.py:1420` (وارد تنبلِ `classify_intent` برای خودآزمایی آفلاین) و `tests/test_gate_vocabulary.py:27`. مالکیت این فایل: ماندگاری `memory.json` (چهار تابع بلوک Memory)، تشخیص نیتِ پاسخ بازبینی (`classify_intent`)، حلقهٔ review/full-pipeline و پل تأیید Proposal → Blueprint. کسپارساز اصلی آن `proposal_engine` (تولید/ویرایش/ذخیرهٔ proposal) و `blueprint_engine` (ساخت checkpoint-محور blueprint) هستند؛ این فایل هیچ AI-callی را مستقیم به‌جز دو استثنا نمی‌زند: خلاصه‌سازی پایان مکالمه (`ask_ai` خط ۱۰۹) و طبقه‌بندی پاسخ کوتاه مبهم (`ask_json` خط ۱۶۹) و ترجمهٔ پرامپت (خط ۱۹۰).

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `json` | stdlib | بارگذاری/ذخیرهٔ `memory.json` (`load_memory` خط ۶۴، `save_memory` خط ۷۸) |
| `os` | stdlib | `os.path.dirname/abspath` (خط ۵۰)، `os.makedirs` (۷۵)، `os.replace` (۷۹) |
| `sys` | stdlib | **هیچ** — import شده (خط ۱۲) و در کل فایل بلااستفاده است (import مرده) |
| `time` | stdlib | `time.strftime` مهر زمانی پیام‌ها (۸۷، ۱۲۱)، `time.time` برای زمان‌سنجی (۳۱۰، ۳۱۸، ۴۲۹، ۴۴۶) |
| `lib.utf8_console` | `.lib` (خط ۱۸) | فعال‌سازی UTF-8 کنسول ویندوز برای چاپ فارسی/عربی؛ **در import-time صدا زده می‌شود** (خط ۲۰) — اثر جانبی سراسری (T7.3) |
| `paths` | `.paths` (خط ۲۲) | `paths.artifact("memory.json")` برای `MEMORY_PATH` (خط ۵۱) — bind در import-time به workspace جاری |
| `blueprint_report` | `.blueprint_engine` (خط ۲۳) | گزارش آماری blueprint پس از ساخت (خط ۴۴۵) |
| `build_blueprint` | `.blueprint_engine` (خط ۲۴) | ساخت/ادامهٔ blueprint با سقف کال و progress (خط ۴۳۱) |
| `load_blueprint` | `.blueprint_engine` (خط ۲۵) | خواندن checkpoint موجود برای نمایش وضعیت ازسرگیری (خط ۴۱۱) |
| `remaining_units` | `.blueprint_engine` (خط ۲۶) | تخمین واحدهای باقی‌مانده (خطوط ۴۱۲، ۴۵۲) |
| `MAX_USELESS` | `.intake` (خط ۳۰) | آستانهٔ پاسخ‌های بی‌محتوا در حلقهٔ review (خط ۳۵۶)؛ مقدار پیش‌فرض ۵ (`intake.py:38`، env `LAZARUS_MAX_USELESS`) |
| `IntakeSession` | `.intake` (خط ۳۱) | نشست intake برای گردآوری توصیف پروژه (خط ۲۶۰) |
| `canned` | `.intake` (خط ۳۲) | پیام آمادهٔ پایان review در زبان کاربر (خط ۳۵۸، کلید `'review_end'`) |
| `review_nudge` | `.intake` (خط ۳۳) | یادآورِ محترمانه به کاربر وقتی پاسخش دربارهٔ proposal نیست (خط ۳۶۱) |
| `screen_message` | `.intake` (خط ۳۴) | طبقه‌بندی محلی پیام به greeting/smalltalk/... بدون کال مدل (خط ۱۵۳) |
| `STATS` | `.lib` (خط ۳۶) | شمارندهٔ سراسری کال/ریترای برای گزارش «N API calls، M retries» (خط ۳۱۹)؛ تعریف در `lib.py:194` |
| `AIError` | `.lib` (خط ۳۶) | گیرش خطای AI در پنج نقطه: ۱۱۴، ۱۸۱، ۱۹۶، ۳۱۳، ۴۳۷ |
| `ask_ai` | `.lib` (خط ۳۶) | خلاصه‌سازی مکالمه (۱۰۹) و ترجمهٔ پرامپت review (۱۹۰) |
| `ask_json` | `.lib` (خط ۳۶) | طبقه‌بندی نیتِ پاسخ کوتاه مبهم (۱۶۹) |
| `PROPOSAL_PATH` | `.proposal_engine` (خط ۳۸) | چاپ مسیر ذخیره (۳۷۷) و پاس دادن به `build_blueprint` (۴۳۳)؛ تعریف در `proposal_engine.py:42` |
| `apply_change` | `.proposal_engine` (خط ۳۹) | اعمال درخواست تغییر روی proposal جاری در حلقهٔ review (خط ۳۸۴) |
| `build_proposal` | `.proposal_engine` (خط ۴۰) | ساخت proposal کامل از توصیف (خط ۳۱۲) |
| `iter_items` | `.proposal_engine` (خط ۴۱) | پیمایش آیتم‌های دارای issue در نمایش خلاصه (خط ۲۳۸) |
| `load_proposal` | `.proposal_engine` (خط ۴۲) | بارگذاری proposal ذخیره‌شده برای گزینه‌های ۲/۳/۷ (خطوط ۴۰۳، ۴۸۷) |
| `markdown_path_for` | `.proposal_engine` (خط ۴۳) | چاپ مسیر نسخهٔ Markdown (خط ۳۷۸) |
| `quality_report` | `.proposal_engine` (خط ۴۴) | امتیاز/آمار proposal در `show_summary` (خط ۲۰۷)؛ تابع خالص است و از `data["audit"]` ذخیره‌شده می‌خواند (`proposal_engine.py:876`) — کال AI ندارد |
| `reset_proposal` | `.proposal_engine` (خط ۴۵) | گزینهٔ ۵ منو (خط ۴۹۸) |
| `save_proposal` | `.proposal_engine` (خط ۴۶) | ذخیره پس از تأیید/تغییر/فرسودگی review (خطوط ۳۵۷، ۳۷۱، ۳۸۷) |
| `YES as _YES` | `.gates_vocabulary` (خط ۱۳۷) | مجموعهٔ کانونی کلمات تأیید مشترک با session (T7.2)؛ قرارداد قفل‌شده توسط تست |

نکتهٔ ترتیب: imports پس از `lib.utf8_console()` همگی `# noqa: E402` دارند (خطوط ۲۳–۳۶)؛ import خط ۱۳۷ وسط فایل است و noqa ندارد (چون دیگر import-level top نیست).

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `SCRIPT_DIR` | `str` | `os.path.dirname(os.path.abspath(__file__))` (خط ۵۰) | مسیر مطلق پوشهٔ فایل — **در کل فایل بلااستفاده** (ثابت مرده) |
| `MEMORY_PATH` | `str` | `paths.artifact("memory.json")` (خط ۵۱) | مسیر آرتیفکت حافظهٔ مکالمه در workspace (مثلاً `~/.lazarus/<ws>/memory.json`)؛ bind در import-time — اگر بعداً `set_workspace` صدا شود این ماژول مسیر قدیم را نگه می‌دارد |
| `RULE` | `str` | `"=" * 62` (خط ۵۳) | خط جداکنندهٔ نمایشی همهٔ بنرها |
| `_YES` | `set/frozenset` | alias از `gates_vocabulary.YES` (خط ۱۳۷) | واژگان کانونی تأیید مشترک وب/CLI؛ بخشی از قرارداد تست `test_gate_vocabulary.py:87,162` (به‌صورت `proposal_runner._YES`) |
| `_QUIT` | `set[str]` | `{"quit","exit","q","cancel","خروج","بی‌خیال","بیخیال","لغو"}` (خط ۱۳۹) | واژگان خروجِ محلیِ CLI — تنها واژگانی که پس از T7.2 کانونی نشد و به‌صورت محلی در همین فایل مانده (کامنت ۱۳۵–۱۳۶) |

بدون متغیر جهانی دیگری در سطح ماژول؛ هیچ ثابت تنظیمی دیگری (سقف/بودجه) اینجا تعریف نمی‌شود — سقف‌ها از `intake.MAX_USELESS` و پارامترهای آرگومانی می‌آیند.

## ۵) کلاس‌ها و توابع

فایل هیچ کلاسی ندارد؛ ۹ تابع سطح ماژول + گارد `__main__`.

### `load_memory() -> dict` — خطوط ۶۱–۷۱
- ورودی: هیچ. خروجی: دیکشنری حافظه با کلیدهای `conversations` (لیست خلاصه‌ها) و `current` (لیست پیام‌های مکالمهٔ جاری). raises: هیچ (خطاها بلعیده می‌شوند).
- گام‌ها: (۱) بازکردن `MEMORY_PATH` با utf-8 و `json.load`؛ (۲) اگر نتیجه dict نبود، عمداً `raise ValueError` (خط ۶۶) تا در except مشترک بیفتد؛ (۳) except روی `(FileNotFoundError, json.JSONDecodeError, ValueError)` → `data = {}`؛ (۴) `setdefault("conversations", [])` و `setdefault("current", [])`؛ بازگشت.
- IO: یک فایل‌خوانی. هیچ قفل/کال API.

### `save_memory(memory: dict) -> None` — خطوط ۷۴–۷۹
- ورودی: دیکشنری حافظه. خروجی/raises: هیچ (خطای دیسکمنتقال نمی‌شود).
- گام‌ها: (۱) `os.makedirs` روی dirname مسیر با `exist_ok=True`؛ (۲) نوشتن در `MEMORY_PATH + ".tmp"` با `indent=2, ensure_ascii=False` (حفظ فارسی)؛ (۳) `os.replace` — تعویض اتمیک.
- عوارض: هر فراخوانی یک نوشتن دیسک. نام tmp ثابت است → دو فرایند هم‌زمان می‌توانند فایل tmp دیگری را بازنویسی کنند (همان الگوی flaggedشده در `modules/projects.py:200-202`).

### `add_to_memory(memory: dict, role: str, content: str) -> None` — خطوط ۸۲–۹۱
- ورودی: نقش (`"user"` یا `"ai"`)، متن. خروجی: هیچ.
- گام‌ها: (۱) اپند `{"role", "content", "time": time.strftime("%Y-%m-%d %H:%M:%S")}` به `memory["current"]`؛ (۲) برش به ۵۰ پیام آخر (خط ۹۰)؛ (۳) `save_memory` — یعنی به‌ازای هر پیام یک flush دیسک.
- نکته: فراخوانی با `memory["current"]` پیش‌فرض‌سازی‌شده از `load_memory` است؛ اگر dict دست‌ساز بدون `current` پاس شود `KeyError`.

### `end_conversation(memory: dict, summarize: bool = True) -> None` — خطوط ۹۴–۱۲۸
- ورودی: حافظه؛ `summarize=False` برای مکالمه‌هایی که هرگز پروژه‌ای نشدند (docstring ۹۵–۱۰۱: ده سلام خلاصه‌سازی نمی‌خواهد).
- گام‌ها: (۱) اگر `current` خالی نبود و `summarize`: ساخت transcript از ۱۲ پیام آخر با برش ۱۵۰ نویسه هر پیام و نقش‌های `User/AI` (۱۰۴–۱۰۷)؛ (۲) `ask_ai("Summarise this consultation in two sentences: ...")` با `max_tokens=200` (۱۰۹–۱۱۳)؛ (۳) گیرش `AIError` → جایگزین ثابت `"Conversation ended (summary unavailable)."` (کامنت ۱۱۵–۱۱۶: نسخهٔ قدیمی رشتهٔ `"Error: ..."` را در حافظه می‌نوشت)؛ (۴) اپند `{"summary", "time", "message_count"}` به `conversations` (۱۱۸–۱۲۴)؛ (۵) `current = []` (۱۲۵)؛ (۶) بیرون از if: برش `conversations` به ۲۰ مورد آخر (۱۲۷) و `save_memory` (۱۲۸).
- کال API: حداکثر یک `ask_ai` (وقتی summarize و غیرفارغ). IO: یک نوشتن.

### `classify_intent(text: str, language: str) -> str` — خطوط ۱۴۲–۱۸۳
- ورودی: متن پاسخ کاربر، زبان. خروجی: یکی از `"confirm" | "quit" | "chat" | "change"`. raises: هیچ (`AIError` بلعیده می‌شود).
- گام‌ها: (۱) `cleaned = text.strip().lower().rstrip(".!،؛")` (۱۴۴) — فقط نقطه/علامت‌های انتهایی فارسی/لاتین حذف می‌شود؛ (۲) تطبیق دقیق با `_QUIT` → `"quit"` (۱۴۵–۱۴۶)؛ (۳) تطبیق دقیق با `_YES` → `"confirm"` (۱۴۷–۱۴۸)؛ (۴) `screen_message(text)` — دقت: متن خام، نه cleaned — اگر جزو شش دستهٔ `greeting/smalltalk/about/nonsense/filler/empty` بود → `"chat"` (۱۵۰–۱۵۵؛ کامنت: سلام نباید کل پایپ‌لاین تغییر را روشن کند)؛ (۵) اگر `len(cleaned) > 25` → بدون مدل `"change"` (۱۵۷–۱۶۰)؛ (۶) در غیر این صورت `ask_json` با پرامپت طبقه‌بندی سه‌گزینه‌ای، `temperature=0.0, max_tokens=50, want="object"` (۱۶۲–۱۷۶)؛ (۷) اگر dict بود و `intent` عضو سه‌تایی بود → بازگشت آن (۱۷۷–۱۸۰)؛ (۸) `except AIError: pass` و fallback نهایی `"change"` (۱۸۱–۱۸۳) — محافظه‌کارانه: در شکست مدل، پاسخ درخواست تغییر فرض می‌شود.
- کال API: حداکثر یک `ask_json` (فقط برای پاسخ‌های کوتاهِ مبهم).

### `translate(text: str, language: str) -> str` — خطوط ۱۸۶–۱۹۷
- ورودی: متن انگلیسی پرامپت، زبان هدف. خروجی: ترجمه یا خود متن.
- گام‌ها: (۱) اگر زبان با `"english"` آغاز شود → بازگشت همان متن (۱۸۷–۱۸۸)؛ (۲) `ask_ai(f'Translate into {language}. Reply with the translation only:\n{text}', ...)` با `temperature=0.0, max_tokens=300` (۱۸۹–۱۹۵)؛ (۳) `except AIError` → بازگشت متن انگلیسی خام (۱۹۶–۱۹۷).
- کال API: یک `ask_ai` **در هر بار فراخوانی** — چون در حلقهٔ review با هر بازترسیم header صدا می‌شود (خط ۳۳۰)، هر redraw یک کال ترجمه دارد.

### `show_summary(data: dict, full: bool = False) -> None` — خطوط ۲۰۵–۲۴۳
- ورودی: دادهٔ proposal؛ `full` برای نمایش همهٔ پاسخ‌ها. خروجی: چاپ به stdout. raises: هیچ صریح.
- گام‌ها: (۱) `brief = data.get("project_brief") or {}` و `report = quality_report(data)` (۲۰۶–۲۰۷)؛ (۲) بنر + نام پروژه (`project_name` یا `"PROPOSAL"`) و `one_liner` (۲۰۹–۲۱۳)؛ (۳) چاپ `Stack` از `brief["stack"]` به‌صورت `k=v`، `In scope` از ۶ عضو اول `core_features`، `Out of scope` از ۵ عضو اول `explicitly_out_of_scope` (۲۱۵–۲۲۰)؛ (۴) خط آمار: `answered/total | clean gate_passed/total | contradictions | score/100` (۲۲۲–۲۲۷؛ کلیدها از `proposal_engine.quality_report:890-898`)؛ (۵) در حالت `full`: پیمایش `data["project_proposal"]` (دسترسی مستقیم، خط ۲۳۰) — برای هر بخش header و برای هر آیتم سؤال + پاسخ (یا `"(empty)"`) + پرچم `[!]` اگر `sufficient` نباشد (۲۲۹–۲۳۶)؛ (۶) در حالت خلاصه: آیتم‌های دارای `issues` از `iter_items`، حداکثر ۸ مورد با برش ۵۲/۷۰ نویسه (۲۳۷–۲۴۲)؛ (۷) RULE پایانی (۲۴۳).
- IO: فقط چاپ. کال API: صفر (quality_report خالص است).

### `collect_description(memory: dict) -> tuple[str, str] | None` — خطوط ۲۵۱–۲۸۹
- ورودی: حافظه. خروجی: `(description, language)` یا `None` (خروج کاربر یا تسلیم intake). raises: هیچ.
- گام‌ها: (۱) `session = IntakeSession()` (۲۶۰) — بدون آرگومان، یعنی مدل‌دار؛ (۲) سه خط راهنمای انگلیسی چاپ می‌شود (۲۶۲–۲۶۴؛ «Type 'exit' to leave»)؛ (۳) حلقهٔ بی‌نهایت: `input("  You: ")` با گیرش `(EOFError, KeyboardInterrupt)` → `return None` (۲۶۶–۲۷۰)؛ (۴) پیام غیروفارقی به حافظه اضافه می‌شود (۲۷۲–۲۷۳) — پیام خالی ذخیره نمی‌شود ولی **همیشه** `session.feed(message)` می‌شود (۲۷۵)؛ (۵) اگر `result["reply"]` بود چاپ و به حافظه اضافه می‌شود (۲۷۷–۲۷۹)؛ (۶) `result["action"] in ("quit","abort")` → `end_conversation(memory, summarize=False)` و `return None` (۲۸۱–۲۸۵)؛ (۷) `action == "build"` → بازگشت `(result["description"], result["language"])` (۲۸۷–۲۸۸). کلیدهای result با قرارداد `intake.py:464-467` هم‌خوان است.
- کال API: به‌طور غیرمستقیم داخل `IntakeSession.feed` (ارزیابی/راهنمایی) و سپس هر reply یک کال. IO: نوشتن حافظه در هر پیام.

### `run_full_pipeline() -> None` — خطوط ۲۹۱–۳۹۳
- ورودی/خروجی: هیچ (همه‌چیز از/به stdin/stdout). raises: هیچ صریح (`AIError`های دو نقطه گیرش می‌شوند).
- گام‌ها: (۱) `load_memory` (۲۹۲)؛ (۲) بنر «LAZARUS ENGINE» + شمار مکالمه‌های قبلی (۲۹۴–۲۹۸)؛ (۳) `collect_description`؛ `None` → بازگشت بی‌صدا (۳۰۰–۳۰۲)؛ بازکردن تاپل به `description, _intake_language` — زبانِ intake عمداً دور ریخته می‌شود (۳۰۳)؛ (۴) بنر «Building your proposal» (۳۰۵–۳۰۸)؛ (۵) `started = time.time()`؛ `build_proposal(description, progress=lambda m: print(m, flush=True))` (۳۱۰–۳۱۲)؛ گیرش `AIError` → پیام و بازگشت (۳۱۳–۳۱۵)؛ (۶) `language = data.get("detected_language") or "English"` (۳۱۷؛ کلید توسط `proposal_engine.py:986/1195` ست می‌شود)؛ گزارش «Done in Ns (X API calls, Y retries)» از `STATS` (۳۱۸–۳۱۹)؛ (۷) `add_to_memory(memory, "ai", "Built proposal: <name>")` (۳۲۱)؛ (۸) حلقهٔ review با `idle = 0` (پاسخ‌های متوالی بی‌ربط) و `show_full = True` (فقط پس از تغییر واقعی header بازترسیم شود) (۳۲۴–۳۲۵)؛ (۹) سر حلقه: اگر `show_full` → `show_summary(data)` + پرامپت انگلیسی «Does this look right? ...» با `translate` به زبان کاربر + چاپ (۳۲۸–۳۳۵)؛ سپس بی‌قید `show_full = True` (۳۳۶)؛ (۱۰) `input("\n  You: ")` با EOF/Ctrl+C → `break` (۳۳۸–۳۴۱)؛ پاسخ خالی → `continue` (۳۴۳–۳۴۴)؛ (۱۱) ذخیرهٔ پاسخ در حافظه + `classify_intent(reply, language)` (۳۴۶–۳۴۷)؛ (۱۲) `quit` → `break` (۳۴۹–۳۵۰)؛ (۱۳) `chat` → `idle += 1`؛ اگر `idle >= MAX_USELESS` (۵) → `save_proposal(data)` + پیام آمادهٔ `canned(language, "review_end")` + `end_conversation(summarize=False)` + `break` (۳۵۶–۳۶۰)؛ وگرنه `review_nudge(language, idle)` و `show_full = False` و `continue` (۳۶۱–۳۶۳)؛ (۱۴) `idle = 0` برای هر نیت غیرخ chatter (۳۶۵)؛ (۱۵) `confirm` → ست **دو** پرچم `data["confirmed"] = True` و `data["user_confirmed"] = True` (۳۶۹–۳۷۰؛ خوانندگان متفاوت: `run_blueprint` خط ۴۰۶ فقط `user_confirmed` را می‌خواند، `blueprint_runner.py:127/209` هر دو را، `test_runner.py:1692` هر دو) + `save_proposal` + `end_conversation(memory)` (این‌بار با خلاصه‌سازی) + بنر «PROPOSAL CONFIRMED» + `show_summary(data, full=True)` + چاپ `PROPOSAL_PATH` و مسیر Markdown + `break` (۳۶۸–۳۷۹)؛ (۱۶) غیر از این‌ها = درخواست تغییر: چاپ «Applying your change...» و `apply_change(data, reply, progress=...)` — مستقیم و بدون پرسش دوباره (کامنت ۳۸۱–۳۸۲) (۳۸۳–۳۸۴)؛ (۱۷) اگر `result["ok"]` → `save_proposal(data)` + چاپ «Updated N answers.» + `result.get("summary")` + `add_to_memory("ai", "Applied change: <80 نویسه>")` (۳۸۶–۳۸۹)؛ وگرنه چاپ خطا + راهنمای «نام بخش را ذکر کن» (۳۹۰–۳۹۲).
- کال API: build_proposal (چندین)، translate در هر redraw، classify_intent گاه‌به‌گاه، apply_change در هر تغییر، خلاصه‌سازی پایان. IO: حافظه در هر پیام؛ proposal پس از تأیید/تغییر/فرسودگی.
- نکتهٔ مسیر خروج: EOF/Ctrl+C و `quit` و `chat`-فرسودگی هر سه با `break` خارج می‌شوند؛ فقط شاخهٔ confirm و شاخهٔ فرسودگی `end_conversation` صدا می‌زنند — خروج با Ctrl+C رشتهٔ `current` را در حافظه جا می‌گذارد.

### `run_blueprint() -> None` — خطوط ۳۹۵–۴۵۵
- docstring (۳۹۶–۴۰۲): مرحلهٔ «design model» عمداً resumable و budgeted است چون کال‌هایش بسیار بیشتر از proposal است؛ کاربر سقف می‌گذارد و بعداً ادامه می‌دهد.
- گام‌ها: (۱) `data = load_proposal()` (۴۰۳)؛ `brief = data.get("project_brief") or {}` (۴۰۴)؛ (۲) اگر `user_confirmed` نبود → پیام «اول بساز و تأیید کن (گزینهٔ ۱)» + اشاره به `blueprint_runner.py` مستقل + بازگشت (۴۰۶–۴۰۹) — گیت تأیید؛ (۳) `existing = load_blueprint()` و `left = remaining_units(existing)`؛ اگر `existing["progress"]["completed"]` غیرفارغ → گزارش «X units built, ~Y left» با نام پروژهٔ منبع (۴۱۱–۴۱۶؛ `load_blueprint` در fallback خود ساختار blank و کلیدهای `progress` را normalize می‌کند — `blueprint_store.py:77-95` — پس این دسترسی زنجیره‌ای امن است)؛ (۴) سه خط راهنما دربارهٔ سقف کال (۴۱۸–۴۲۰)؛ (۵) `input("  Call limit (blank for none): ")` با EOF/Ctrl+C → بازگشت (۴۲۲–۴۲۵)؛ (۶) `max_calls = int(answer) if answer.isdigit() and int(answer) > 0 else None` (۴۲۶؛ `int` دوبار محاسبه می‌شود؛ `isdigit` ارقام یونیکد مثل «۵» را هم می‌پذیرد و `int` آن‌ها را می‌فهمد)؛ (۷) بنر + `started` (۴۲۸–۴۲۹)؛ (۸) `build_blueprint(data, proposal_path=PROPOSAL_PATH, max_calls=max_calls, progress=چاپگر)` (۴۳۰–۴۳۶)؛ گیرش `AIError` → «checkpoint سالم است — دوباره ۷ را انتخاب کن» (۴۳۷–۴۴۰)؛ گیرش `KeyboardInterrupt` → پیام مشابه (۴۴۱–۴۴۳)؛ (۹) `report = blueprint_report(blueprint)` و چاپ «Done in Ns»، آمار `classes | contracted/methods | tables | endpoints`، خط `Validation: status (errors)` (۴۴۵–۴۵۱)؛ (۱۰) اگر `remaining_units` → راهنمای ادامه (۴۵۲–۴۵۴)؛ (۱۱) چاپ «Saved to json/blueprint.json» (۴۵۵).
- کال API: داخل `build_blueprint` (چک‌پوینت‌محور). IO: خواندن proposal/blueprint، نوشتن checkpoint داخل موتور.

### `main() -> None` — خطوط ۴۶۳–۵۰۶
- منوی ۷ گزینه‌ای در `options` (۴۶۴–۴۷۲): ۱ ساخت proposal، ۲/۳ نمایش خلاصه/کامل، ۴ نمایش حافظه، ۵ reset proposal، ۶ پاک‌سازی حافظه، ۷ ساخت blueprint. گام‌ها: چاپ بنر و منو (۴۷۳–۴۷۷)؛ `input("  Choice: ")` با EOF/Ctrl+C → بازگشت (۴۷۹–۴۸۲)؛ dispatch (۴۸۴–۵۰۶):
  - `"1"` → `run_full_pipeline()`؛
  - `"2"|"3"` → `show_summary(load_proposal(), full=(choice == "3"))`؛
  - `"4"` → `load_memory()`؛ چاپ «Previous conversations» شماره‌دار با `[time] summary` (۴۹۱–۴۹۲) و «Current conversation» با ۱۰ پیام آخر و برش ۱۱۰ نویسه و نقش You/AI (۴۹۳–۴۹۶)؛
  - `"5"` → `reset_proposal()` + «Proposal reset to blank.»؛
  - `"6"` → `save_memory({"conversations": [], "current": []})` + «Memory cleared.»؛
  - `"7"` → `run_blueprint()`؛
  - سایر → «Unknown choice.»
- نکته: `main` یک‌بار اجرا می‌شود و برمی‌گردد (حلقهٔ منو ندارد) — هر عملیات نیاز به اجرای دوباره دارد.

### گارد `if __name__ == "__main__": main()` — خطوط ۵۰۹–۵۱۰
اجرا به‌صورت `python -m lazarus.engine.proposal_runner` (اجرای مستقیم مسیر فایل به‌خاطر import نسبی شکست می‌خورد).

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۶ | docstring ماژول | اعلام نقش: پوستهٔ تعاملی دور proposal_engine؛ هیچ منطق تولید اینجا نیست |
| ۸ | `from __future__ import annotations` | اعلان نوع دیرهنگام (`tuple[str, str] | None` روی ۳٫۱۰+) |
| ۱۰–۱۳ | import `json/os/sys/time` | ابزار پایه؛ `sys` بلااستفاده |
| ۱۵–۲۰ | import `lib` و فراخوانی `lib.utf8_console()` | پیش‌نیاز چاپ فارسی/عربی در ویندوز؛ T7.3 — اثر جانبی عمدی در import-time |
| ۲۲ | import `paths` | مسیر آرتیفکت حافظه |
| ۲۳–۲۸ | import از `blueprint_engine` (۴ نماد، `noqa: E402`) | فاساد blueprint برای گزینهٔ ۷ |
| ۲۹–۳۵ | import از `intake` (۵ نماد) | نشست گردآوری توصیف، واژگان و پیام‌های آماده |
| ۳۶ | import از `lib` (۴ نماد) | آمار، خطا، دو پریمیتو AI |
| ۳۷–۴۷ | import از `proposal_engine` (۹ نماد) | چرخهٔ کامل proposal |
| ۵۰–۵۳ | `SCRIPT_DIR`, `MEMORY_PATH`, `RULE` | مسیر حافظه و قالب نمایشی (`SCRIPT_DIR` مرده) |
| ۵۶–۵۸ | header کامنت «Memory» | سکشن‌بندی خوانایی |
| ۶۱–۷۱ | `load_memory` | بارگذاری مقاوم حافظه با normalize دو کلید |
| ۷۴–۷۹ | `save_memory` | نوشتن اتمیک حافظه (tmp + replace) |
| ۸۲–۹۱ | `add_to_memory` | اپند پیام با مهر زمانی + سقف ۵۰ + flush |
| ۹۴–۱۲۸ | `end_conversation` | آرشیو مکالمه با خلاصهٔ AI، fallback بی‌آلاینده، سقف ۲۰ |
| ۱۳۱–۱۳۳ | header «Intent detection» | سکشن‌بندی |
| ۱۳۵–۱۳۷ | کامنت T7.2 + import `YES as _YES` | یکسان‌سازی واژگان تأیید با وب؛ حذف کپی ۳۹-کلمه‌ای قدیمی |
| ۱۳۹ | `_QUIT` | واژگان خروج محلی CLI |
| ۱۴۲–۱۸۳ | `classify_intent` | طبقه‌بندی ۴گانهٔ پاسخ بازبینی با نردبان ارزان→گران |
| ۱۸۶–۱۹۷ | `translate` | بومی‌سازی پرامپت review به زبان کاربر |
| ۲۰۰–۲۰۲ | header «Display» | سکشن‌بندی |
| ۲۰۵–۲۴۳ | `show_summary` | رندر خلاصه/کامل proposal با آمار کیفیت |
| ۲۴۶–۲۴۸ | header «Pipeline» | سکشن‌بندی |
| ۲۵۱–۲۸۹ | `collect_description` | حلقهٔ intake تا رسیدن به توصیف قابل‌ساخت؛ سد مقابل «سلام»-های بی‌پروژه |
| ۲۹۱–۳۹۳ | `run_full_pipeline` | چرخهٔ کامل build→review→confirm/change با حافظه و خروج‌های ایمن |
| ۳۹۵–۴۵۵ | `run_blueprint` | گیت تأیید + ساخت budgeted/resumable blueprint + گزارش |
| ۴۵۸–۴۶۰ | header «Menu» | سکشن‌بندی |
| ۴۶۳–۵۰۶ | `main` | منوی ۷گزینه‌ای و dispatch |
| ۵۰۹–۵۱۰ | گارد `__main__` | نقطهٔ اجرای `python -m` |

## ۷) بازبینی سخت‌گیرانه

1. **خط ۱۲ — import مردهٔ `sys`**: در کل فایل هیچ استفاده‌ای ندارد (فقط `SCRIPT_DIR` از `os` می‌آید). کد مردهٔ قطعی.
2. **خط ۵۰ — ثابت مردهٔ `SCRIPT_DIR`**: محاسبه می‌شود و هرگز خوانده نمی‌شود — بقایای نسخه‌های قدیمی‌تر؛ حذف امن.
3. **خط ۲۴ (TOKEN)-نظیر: خط ۷۶ — نام tmp ثابت `MEMORY_PATH + ".tmp"`**: دو فرایند CLI هم‌زمان روی همان فایل tmp می‌نویسند؛ `os.replace` اتمیک است ولی آخرین‌نویسنده برنده و محتوای tmp ممکن است مخلوط باشد. همان الگوی ریسک هم‌زمانی که برای `modules/projects.py:200-202` ثبت شده است.
4. **خروج با Ctrl+C/EOF حافظهٔ مکالمه را رها می‌کند** (خطوط ۲۶۹–۲۷۰، ۳۳۸–۳۴۱، ۴۲۲–۴۲۵، ۴۷۹–۴۸۲): در هیچ‌کدام `end_conversation` صدا زده نمی‌شود؛ `current` (تا ۵۰ پیام) در فایل می‌ماند و در **مکالمهٔ بعدی** ادغام و خلاصه می‌شود — آمیزش بین-نشستی در حافظهٔ CLI. فقط گزینهٔ ۶ و confirm/فرسودگی مسیر بستن تمیز دارند.
5. **خط ۳۳۰ — کال ترجمه در هر redraw**: `translate` با هر بازترسیم header یک `ask_ai` می‌زند؛ پاسخ خالی کاربر (۳۴۳–۳۴۴ → `continue` با `show_full=True` از ۳۳۶) نیز redraw کامل با کال ترجمه می‌دهد — هزینهٔ مدل برای رفتار تکراری، بدون cache.
6. **خط ۱۵۳ — ناسازگاری نرمال‌سازی**: مسیرهای quit/confirm روی `cleaned` چک می‌شوند ولی `screen_message` متن خام می‌گیرد؛ برای ورودی‌هایی که نرمال‌سازی‌شان تغییر معنا می‌دهد (مثلاً نقطهٔ پایانی که فقط از cleaned حذف می‌شود) دو نتیجهٔ متفاوت ممکن است.
7. **خط ۱۵۹ — هیوریستیک `len(cleaned) > 25`**: تأییدِ پرحرف (مثلاً جملهٔ ۳۰ نویسه‌ای «yes that looks right to me») هرگز به مدل نمی‌رسد و مستقیم «change» می‌شود → `apply_change` روی proposal سالم اجرا می‌شود. لبهٔ خطای طبقه‌بندی.
8. **خط ۱۸۳ — fallback `"change"` روی `AIError`**: در قطعی مدل، هر پاسخ کوتاه مبهم به مسیر `apply_change` (کال‌های سنگین) فرستاده می‌شود؛ یک fallback `"chat"`-محتاطانه‌تر در قطعی مدل ارزان‌تر بود.
9. **خطوط ۳۶۹–۳۷۰ — دو پرچم تأیید موازی**: `confirmed` و `user_confirmed` هر دو ست می‌شوند؛ خوانندگان متفاوت هر بار فقط یکی را می‌خوانند (`run_blueprint:406` فقط `user_confirmed`؛ `blueprint_runner.py:127/209` هر دو؛ `proposal_engine.py:1380` فقط `confirmed` را reset می‌کند) — قرارداد قفل‌شده اما نام‌های مترادف بدهی شناختی است.
10. **خط ۴۲۶ — `int(answer)` دوبار**: ارزیابی تکراری؛ بی‌خطر ولی شلخته.
11. **خط ۴۵۵ — مسیر نمایشی هاردکد «json/blueprint.json»**: مسیر واقعی از `paths.artifact` می‌آید و با `LAZARUS_WORKSPACE`/`set_workspace` جابه‌جا می‌شود؛ پیام چاپی می‌تواند از واقعیت منحرف شود.
12. **بدون entry point رسمی**: `pyproject.toml:22-23` فقط `lazarus.__main__:main` (وب) را wire کرده؛ این ۵۱۰ خط (زمان بازبینی crosscheck) از هیچ route/منویی صدا زده نمی‌شود — همان یافتهٔ `docs/reviews/zone-3-crosscheck.md:52` («۵۱۵ خط منطق موازی که فقط می‌تواند واگرا شود») که در v5.13.3 به ۵۱۰ خط رسیده اما معماری تغییری نکرده و T6.1 (حذف مرده‌ها) سرنوشت آن به memo ج۱۲ گره خورده است.
13. **واژگان نیمه‌واگرا**: `_YES` کانونی شد (۱۳۷) ولی `_QUIT` محلی (۱۳۹) جدا از `intake._QUIT` و `session._NO` باقی است؛ قرارداد توسط `tests/test_gate_vocabulary.py:87-95` قفل شده اما هر واژهٔ خروجِ تازه باید هم‌زمان در دو مجموعه اضافه شود.
14. **خط ۶۶ — `raise ValueError` لخت**: برای یکسان‌سازی مسیر خطا با `JSONDecodeError`؛ کار می‌کند ولی خوانایی/ردیابی استک را خراب می‌کند.
15. **خط ۹۰ / ۱۲۷ — سقف‌های جادویی ۵۰ و ۲۰**: بدون ثابت نام‌دار و بدون مستندات؛ تغییر رفتار حافظه نیازمند ویرایش دو عدد پراکنده است.
16. **خطوط ۸۸–۹۰ duplicate list `titles` با ۶۳–۶۵ نداریم ولی `titles` فازها در `run_blueprint` نزدیک نیست** — نامربوط؛ به‌جای آن: `collect_description` پیام خالی را ذخیره نمی‌کند ولی به `feed` می‌دهد (۲۷۲–۲۷۵) — ناهماهنگی ظریف بین «حافظهٔ کاربر» و «وضعیت intake» است (intake پیام خالی را `empty` می‌شمارد و nudge می‌دهد، حافظه چیزی ثبت نمی‌کند).
17. **TODO/annotation مرده**: در خود فایل TODO وجود ندارد؛ اما `tests/test_gate_vocabulary.py:7-8` به خط `proposal_runner.py:366` برای پرامپت review ارجاع می‌دهد که پس از تغییرات به ۳۳۰–۳۳۵ منتقل شده — شمارهٔ خط در سند تست کهن‌شده است.

## ۸) اتصال‌ها

**چه کسانی این فایل را می‌خوانند/import می‌کنند** (Grep روی `src/` و `tests/`):
- `src/lazarus/engine/test_runner.py:1420` — `from .proposal_runner import classify_intent` (import تنبل داخل سناریوی خودآزمایی آفلاین «Review replies»، خطوط ۱۴۱۸–۱۴۳۱: پنج چک — سلام→chat، ایموجی→chat، بله→confirm، خروج→quit، درخواست MySQL→change).
- `src/lazarus/engine/gates_vocabulary.py:7` — ارجاع docstring: این ماژول واژگان کانونی هر دو استک (`proposal_runner.py` و session) را صاحب است.
- `tests/test_gate_vocabulary.py:27` — `from lazarus.engine import proposal_runner`؛ مصرف در ۸۷ (`norm in proposal_runner._YES`) و ۱۶۲ (قفل بله/yes برای هر دو استک)؛ ارجاع مستند در ۷–۸.
- هیچ مصرفی در `src/lazarus/web/`، `src/lazarus/modules/`، `src/lazarus/core/` و `src/lazarus/__main__.py` وجود ندارد؛ `pyproject.toml:22-23` برای آن script تعریف نکرده است. سابقهٔ تصمیم در `docs/reviews/zone-3-crosscheck.md:52`.

**این فایل چه چیزهایی را مصرف می‌کند**:
- از `proposal_engine`: چرخهٔ proposal (build/apply/save/load/reset/quality/iter + مسیرها) — صفحهٔ `project-map/src/lazarus/engine/proposal_engine.py.md`.
- از `blueprint_engine`: فاساد چهارگانهٔ build/report/load/remaining — صفحهٔ `project-map/src/lazarus/engine/blueprint_engine.py.md`.
- از `intake`: نشست، واژگان و پیام‌های آماده — صفحهٔ `project-map/src/lazarus/engine/intake.py.md`.
- از `lib`: `STATS`/`AIError`/`ask_ai`/`ask_json`/`utf8_console` — صفحهٔ `project-map/src/lazarus/engine/lib.py.md`.
- از `paths`: bind یک‌بارهٔ `memory.json` — صفحهٔ `project-map/src/lazarus/engine/paths.py.md` (ردیف خط ۵۱).
- از `gates_vocabulary`: `YES` — صفحهٔ `project-map/src/lazarus/engine/gates_vocabulary.py.md`.
