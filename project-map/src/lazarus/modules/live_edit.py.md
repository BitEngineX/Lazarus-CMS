# مستند کامل فایل `src/lazarus/modules/live_edit.py`
> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر نسبی | `src/lazarus/modules/live_edit.py` |
| تعداد خطوط واقعی | ۴۱۸ خط + سطر پایانی (لیست مرجع: ۴۱۸) |
| نوع فایل | Python — حلقهٔ ویرایش چت (edit loop) مود Fast |
| جایگاه در پکیج | زیر `modules/`؛ پس از اولین build quick و سایت زنده؛ مصرف‌کنندهٔ `engine/editor.py` (journal/savepoint)، `engine/intake.py` (نرمال‌سازی)، `engine/profiles.py` (فایل‌های محافظت‌شده)، `modules/executor.py` (extract_code)، `modules/runtime.py` (چرخهٔ سرور)، `modules/toolchain.py` (hot_publish)، `modules/budget.py` (StageBudget) |
| نقش یک‌خطی | «یک پیام کاربر ← انتخاب فایل ← یک بازنویسی مدل ← rebuild داغ فقط بخش‌های لمس‌شده ← سِموک ← پیش‌نمایش» با سقف سخت spec: ≤۲ کال / ۱۲۰ ثانیه و rollback به savepoint اگر وصله سایت را شکست |

## ۲) جایگاه در معماری

این ماژول سطر edit-loop در `docs/fast-mode-spec.md` §2 است و شکل AI Studioِ مالک را پیاده می‌کند (نقل docstring: «هر تغییری خواستم بگویم تا اعمال کند» — دستور مالک ۲۰۲۶-۱۰-۱۲). blueprint هرگز بازنوشته نمی‌شود: «ویرایش‌ها لایه‌ای روی آن‌اند، در درخت تولیدشده، با journal همان editor مثل هر جهش دیگر» (خط ۱۴–۱۶). وصله‌ای که سایت زنده را بشکند به savepoint برمی‌گردد (`editor.mark()`/`revert_to`)، سرور روی کد قبلی ری‌استارت می‌شود و پاسخ این را می‌گوید: «ویرایشی که بدتر کرد نباید سایت را بدتر جا بگذارد» (۱۶–۱۹). eventها دو-طرفه می‌روند: خطوط `event:{json}` در job.log (poll route از قبل لگ را stream می‌کند — «UI بدون لوله‌کشی تازه پیشرفت می‌گیرد») و لیست `events` در result با `eta_s` (ثانیه‌های ماندهٔ نوار مرحله در spec). انتخاب فایل ابتدا هیوریستیک (پیامی که صفحه/ماژول را نام ببرد بدون کال حل می‌شود) و پرامپت patch به مدل اجازه می‌دهد انتخاب را با نام‌بردن فایلی که واقعاً ویرایش کرده اصلاح کند — «یک کال پس هر دو "کدام فایل" و "محتوای جدید" را می‌پوشاند» (۲۸–۳۱). هیچ چیز اینجا با چیزی حرف نمی‌زند جز درخت پروژه، editor و همان `ask`ای که به آن داده می‌شود.

## ۳) وابستگی‌ها

| واردشده | از کجا | برای چه |
|---|---|---|
| `ast` | stdlib (خط ۳۶) | پارس پایتون در `_python_ok` |
| `json` | stdlib (خط ۳۷) | serialize eventها در job.log |
| `re` | stdlib (خط ۳۸) | regexهای PATH/روت/تقسیم نام فایل |
| `urllib.error`, `urllib.request` | stdlib (۳۹–۴۰) | GET روت‌ها در `_probe_routes` |
| `Path` | `pathlib` (۴۱) | stem/پسوند/مسیر پروژه |
| `intake` | `..engine` (۴۳) | `normalize` پیام برای توکن‌ها |
| `Editor`, `EditorError` | `..engine.editor` (۴۴) | خواندن/overwrite/mark/revert_to/files |
| `LAUNCHER_FILE`, `PROTECTED_FILES` | `..engine.profiles` (۴۵) | استثناها از فهرست قابل‌ویرایش |
| `projects` | `.` (۴۶) | import شده اما در بدنهٔ فایل مصرف نمی‌شود (کد مردهٔ import) |
| `StageBudget` | `.budget` (۴۷) | بودجهٔ edit: کال/ثانیه/گزارش تلمتری/wrap_ask |
| `extract_code` | `.executor` (خط ۱۶۶، داخل `_parse_patch`) | پارس fence پاسخ مدل — import محلی: «executor imports the engine» (شکستن دور) |
| `runtime` | `.` (۲۳۹، داخل `_probe_routes`؛ ۲۷۵ و ۳۹۲ داخل run_edit/_rollback) | status/stop/start/smoke_probe — import محلی: «runtime imports toolchain» |
| `toolchain` | `.` (۲۷۵، داخل `run_edit`) | `hot_publish` صفحه‌ها |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار | نقش |
|---|---|---|---|
| `MAX_CALLS` (خط ۵۰) | int | `2` | سقف کال edit-loop (spec §2، per message نه per day) |
| `MAX_SECONDS` (خط ۵۱) | float | `120.0` | سقف ثانیه |
| `MAX_FILES` (خط ۵۲) | int | `2` | حداکثر فایل وصله در یک پیام |
| `DIST_DIR` (خط ۵۵) | str | `"frontend/dist"` | دایرکتوری فایل‌های رندرشدهٔ صفحه |
| `_TREE_LIMIT` (خط ۶۰) | int | `80` | «چقدر از درخت پروژه پرامپت patch نشان می‌دهد؛ مدل نمی‌تواند از نامی که هرگز ندیده import کند؛ درخت سایت quick کوچک است ولی این bound برای درخت‌های standard هم برقرار است» |
| `_EDIT_PROMPT` (۶۲–۹۱) | str | قالب پرامپت (جزئیات زیر) | قرارداد پاسخ مدل |
| `_RETRY_NOTE` (۹۳–۹۵) | str | `"\n\nYour previous reply was not a usable patch for this project: {reason}. Answer again for the SAME request, in exactly the shape asked for."` | یادداشت تلاش دوم |

ساختار `_EDIT_PROMPT`: زمینه («ویرایش یک فایل سایت زنده؛ فایل hot-swap و سرور بلافاصله بعد از پاسخ ری‌استارت می‌شود»)؛ `{message}` («ممکن است فارسی باشد»)؛ فایل انتخابی `{path}` با fence `{lang}` و `{code}`؛ `{tree}` فهرست فایل‌ها؛ جملهٔ کلیدی «اگر فایل موجود دیگری بهتر جواب می‌دهد، همان را ویرایش کن»؛ **قالب پاسخ دقیق: `PATH: <file relative>` + fence کامل محتوای جدید؛ هیچ‌چیز قبل/بعد**؛ قواعد: فقط چیزی که درخواست خواسته؛ فایل باید معتبر بماند (پایتون parse شود، HTML سند کامل)؛ بدون وابستگی third-party جدید؛ همهٔ URLها relative — «هرگز localhost یا origin مطلق معرفی نکن».

## ۵) کلاس‌ها و توابع

### `_editable_files(editor: Editor) -> list[str]` — خطوط ۱۰۲–۱۰۵
همهٔ فایل‌های پروژه منهای `PROTECTED_FILES` و `LAUNCHER_FILE`.

### `_candidate_files(editor, message) -> list[str]` — خطوط ۱۰۸–۱۳۱
- **ورودی:** editor + پیام کاربر. **خروجی:** حداکثر `MAX_FILES` نامزد، «بهترین اول»، **بدون هیچ کال**.
- **منطق:** توکن‌های پیام پس از `intake.normalize` (طول >۱)؛ برای هر فایل: بخش‌های `stem` شکسته روی `[-_. /]+` (lowercase)؛ امتیاز = هم‌پوشانی؛ مرتب‌سازی صعودی بر `(-score, relative)`؛ docstring مثال می‌دهد: «"هدر صفحهٔ تماس" از طریق slug به `contact.html` امتیاز می‌دهد؛ "the auth route" از طریق stem به `backend/routes/auth.py`». بدون امتیاز: صفحهٔ خانه (`frontend/dist/index.html` اگر editable) — «پیش‌فرض صادقانه برای سایت quick — صفحه‌ای که کاربر تماشا می‌کند»؛ وگرنه اولین فایل (`files[:1]`).

### `_lang_of(path: str) -> str` — خطوط ۱۳۸–۱۴۱
نگاشت پسوند→زبان fence: py→python، html، css، js→javascript، json، md→markdown؛ بقیه `""`.

### `_tree(editor) -> str` — خطوط ۱۴۴–۱۴۶
تا ۸۰ فایل editable به‌شکل `- name` هر سطر؛ پروژهٔ خالی ← `- (empty project)`.

### `_prompt_for(message, path, code, editor, note="") -> str` — خطوط ۱۴۹–۱۵۲
`_EDIT_PROMPT.format(...)` + ضمیمهٔ note.

### `_parse_patch(reply, editor, current) -> tuple[str, str] | None` — خطوط ۱۵۵–۱۸۵
- **خروجی:** `(path, new_text)` یا None («unusable»).
- **منطق:** (۱) import محلی `extract_code`. (۲) خالی ← None. (۳) `re.search(r"^\s*PATH:\s*(\S+)", re.M)`؛ پاک‌سازی backtick/quote/backslash→slash/lstrip. (۴) **«سطر PATHِ پاسخ بر هدف پیشنهادی می‌چربد — همان چیزی که یک کال را قادر می‌کند هم انتخاب فایل را اصلاح کند هم وصله بدهد»** — اما path فقط اگر فایل موجودِ editable باشد؛ وگرنه fallback به کلید اول `current` و اگر آن هم خالی None. (۵) `extract_code(reply, path)`؛ خالی ← None. (۶) **گارد HTML:** اگر با `<` یا `<!doctype` شروع نشود و path با .html تمام شود ← None («وصله‌ای که HTML در آن نیست garbage منتشر می‌کند»). (۷) اگر code == محتوای فعلی ← None («فایل یکسان edit نیست»). بازگشت `(path, code)`.

### `_python_ok(text) -> str` — خطوط ۱۸۸–۱۹۴
`ast.parse`؛ موفق ← `""`؛ SyntaxError ← `"{ClassName}: {exc}"`.

### `_html_ok(text) -> str` — خطوط ۱۹۷–۲۰۱
نبود `<html`/`<body`/`<div` (lowercase) ← «the reply has no HTML structure in it»؛ وگرنه "".

### `_validity(path, text) -> str` — خطوط ۲۰۴–۲۱۰
پایتون/HTML را به هلپر مربوط می‌سپارد؛ سایر پسوندها ← "" (چک نمی‌شوند).

### `_routes_in(text: str) -> list[str]` — خطوط ۲۱۷–۲۲۶
- regex `@\w+\.(?:route|get)\(\s*["']([^"']+)["']`؛ مسیرهای پارامتری (`<` یا `:`) و تکراری skip؛ «مسیر GET-able که فایل بک‌اند اعلان می‌کند، placeholderها پُرنشده».

### `_probe_routes(src, backend_files, editor) -> list[str]` — خطوط ۲۲۹–۲۵۹
- **خروجی:** فهرست `"{route} -> {code or 'no answer'}"` برای روتی که ≥۵۰۰ یا 0 جواب داد.
- **منطق:** import محلی `runtime`؛ اگر `runtime.status(src)["running"]` نیست ← [] (چیزی برای پروب نیست)؛ `base = http://localhost:{port}`؛ برای هر فایل بک‌اند حداکثر ۸ روت: `urlopen(timeout=5)`؛ HTTPError ← کد؛ URLError/OSError/ValueError ← 0. docstring: «تعریف "done" در quick (spec §3.4) هر روتی است که بدون 500 جواب می‌دهد، پس حلقهٔ edit دقیقاً روت‌هایی را چک می‌کند که وصله می‌توانست لمس کند — هیچ چیز فراتر از پورت همین سایت روی شبکه نمی‌رود».

### `run_edit(project, message, *, job, ask, output_dir) -> dict` — خطوط ۲۶۶–۳۸۷ (هستهٔ حلقه)
- **ورودی:** project (دارای `.src`)، پیام، job (Job)، ask (تابع کال مدل) و output_dir.
- **خروجی:** `{ok, applied, rolled_back, degraded, reason, events, telemetry}` — «`ok` وقتی False است که هیچ‌چیز اعمال نشد یا وصله باید rollback می‌شد — session از آن جملهٔ صادقانه در چت می‌سازد و سایت در هر دو حالت روی کد قبلی می‌ماند».
- **منطق گام‌به‌گام:**
  1. **خط ۲۷۵–۲۸۶:** import محلی runtime/toolchain؛ `src = Path(project.src)`؛ `budget = StageBudget("edit", 2, 120)`؛ `capped_ask = budget.wrap_ask(ask)`؛ `emit(name, **fields)` داخلی: event با `eta_s` (ثانیهٔ باقیمانده؛ اگر inf ← -1)، append به events و `job.log("event:"+json)`.
  2. **خط ۲۸۸–۲۸۹:** `job.plan(4)`؛ `emit("edit_started", message[:200])`؛ `job.at(1, "picking the touched file")`.
  3. **خط ۲۹۲–۲۹۹:** `Editor(str(src))`؛ `mark = editor.mark()` (savepoint)؛ `targets = _candidate_files`؛ خالی ← `emit("preview_ready", applied=0, degraded=True, reason="no editable file...")` و بازگشت شکست.
  4. **حلقهٔ patch (۳۰۱–۳۴۸):** برای هر target از `targets[:MAX_FILES]`: چک `budget.expired or calls_left <= 0 or capped_ask is None` ← reason «the edit budget was spent before a patch» و break؛ خواندن فعلی؛ `job.at(2, f"patching {target}")`؛ پرامپت؛ **حلقهٔ دو تلاشی (۳۱۵–۳۳۷، همان دو کالی که spec اجازه می‌دهد، کل):** `capped_ask(prompt+note, system="You edit one file of a running website and reply with the PATH line and the complete file, nothing else.", max_tokens=8000)`؛ Exception ← reason «the edit call failed: …» و break؛ `_parse_patch` ناموفق ← reason «the reply was not a usable patch» + note=`_RETRY_NOTE` و تلاش دوباره؛ موفق ← `_validity`؛ نامعتبر ← reason/note و پاک‌کردن نتیجه؛ موفق ← break. اگر نتیجه None ← target بعدی. `editor.overwrite(path, code)`؛ `EditorError` ← reason و continue؛ `patched.append(path)`؛ `emit("patched", path)`؛ اگر `len(patched) >= MAX_FILES` یا بودجه تمام ← break.
  5. **خط ۳۵۰–۳۵۳:** وصله‌ای نبود ← `emit("preview_ready", applied=0, degraded=True, reason)` و بازگشت شکست با reason یا «no usable patch was produced».
  6. **hot rebuild (۳۵۵–۳۸۲):** تفکیک `backend` (backend/*.py) و `pages` (frontend/dist/*.html بدون پیشوند)؛ `job.at(3, "hot rebuild")`؛ اگر backend: `runtime.stop(src)`؛ `started = runtime.start(src, job=job)`؛ شکست ← `_rollback` + `emit("preview_ready", applied=0, rolled_back=True, degraded=True, reason="the server would not start on the patched code")` و بازگشت؛ سپس `broken = _probe_routes(...)` و `smoke = runtime.smoke_probe(src, job=job)`؛ اگر broken یا smoke بد ← `_rollback` + پیام «the patched routes failed the smoke: {detail}». اگر pages: `toolchain.hot_publish(src, output_dir, pages, job=job)` (فقط کپی صفحه‌ها، بدون ری‌استارت).
  7. **خط ۳۸۴–۳۸۷:** `emit("rebuilt", paths=patched)`؛ `job.at(4, "preview")`؛ `emit("preview_ready", applied=len(patched))`؛ بازگشت `_result(True, patched, [], ...)`.

### `_rollback(editor, mark, src, job) -> list[str]` — خطوط ۳۹۰–۴۰۳
`editor.revert_to(mark)` (فهرست جهش‌های خنثی‌شده)؛ لگ `rolled back N mutation(s): …`؛ `runtime.stop`؛ `runtime.start`؛ اگر ری‌استارت کد قبلی شکست ← لگ هشدار «the previous version did not come back up» + detail («کد قبلی قبلش بالا می‌آمد؛ شکست حالا محیطی است»)؛ بازگشت undone.

### `_result(ok, applied, rolled_back, budget, events, reason) -> dict` — خطوط ۴۰۶–۴۱۸
`degraded = bool(rolled_back) or budget.degraded or not ok`؛ `telemetry = budget.telemetry()`؛ ساخت dict نهایی ۷ کلیدی.

## ۶) پوشش ترتیبی فایل

| خطوط | چی هست | چرا |
|---|---|---|
| ۱–۳۲ | docstring: نقشهٔ حلقه، سقف‌های spec، rollback، eventهای دوسویه، انتخاب فایل هیوریستیک | قرارداد ماژول |
| ۳۴–۴۷ | importها (۶ stdlib + engine + محلی؛ دو import داخلی تابع) | لایه‌بندی |
| ۴۹–۶۰ | MAX_CALLS/SECONDS/FILES، DIST_DIR، _TREE_LIMIT | سقف‌های سخت spec |
| ۶۲–۹۵ | `_EDIT_PROMPT` + `_RETRY_NOTE` | قرارداد پاسخ مدل + تلاش دوم |
| ۹۸–۱۰۵ | بخش انتخاب فایل: `_editable_files` | مرزهای قابل‌ویرایش |
| ۱۰۸–۱۳۱ | `_candidate_files` | رفع بدون کال |
| ۱۳۴–۱۵۲ | `_lang_of`/`_tree`/`_prompt_for` | ساخت پرامپت |
| ۱۵۵–۱۸۵ | `_parse_patch` | پارس PATH+fence + سه گارد |
| ۱۸۸–۲۱۰ | `_python_ok`/`_html_ok`/`_validity` | اعتبارسنجی محلی |
| ۲۱۳–۲۲۶ | `_routes_in` | استخراج روت‌های GET-able |
| ۲۲۹–۲۵۹ | `_probe_routes` | سِموک روت‌ها روی پورت خودِ سایت |
| ۲۶۲–۲۸۷ | بخش حلقه: امضای run_edit + emit | قرارداد خروجی |
| ۲۸۸–۳۵۳ | plan(4) → انتخاب → حلقهٔ patch دو تلاشی → شکست‌ها | قلب ویرایش |
| ۳۵۵–۳۸۷ | hot rebuild: ری‌استارت فقط برای بک‌اند، کپی فقط برای صفحه‌ها، probe+smoke، rollback | ایمنی زنده‌ماندن سایت |
| ۳۹۰–۴۰۳ | `_rollback` | بازگشت به savepoint |
| ۴۰۶–۴۱۸ | `_result` | قالب dict + degraded/telemetry |

## ۷) بازبینی سخت‌گیرانه

- **حلقهٔ تلاش در واقع می‌تواند تا ۴ کال بخواهد (خط ۳۰۴–۳۳۷ در برابر MAX_CALLS=2):** حلقهٔ بیرونی روی دو target و حلقهٔ درونی دو تلاش — ولی شارژ واقعی کال را `capped_ask = budget.wrap_ask(ask)` می‌شمارد؛ بعد از دو کال `calls_left<=0` می‌شود و تلاش بعدی با «the edit budget was spent» می‌شکند؛ پس سقف سخت با بودجه تضمین می‌شود نه با شمارش حلقه — درست اما پیچیده؛ خوانندهٔ اول خط ۳۱۵ «the two calls the spec allows, total» را با دو target جمع می‌کند و گیج می‌شود.
- **`_probe_routes` روی `localhost` فقط وقتی سرور در همین پروسه/میزبان اجراست کار می‌کند (خط ۲۴۴):** در deployment واقعی اگر سرور output روی host دیگر باشد پروب می‌شکند به «no answer» — فعلاً معماری یک-پروسه‌ای است؛ ریسک آینده.
- **`_parse_patch` وقتی PATH نامعتبر است به `next(iter(current))` fallback می‌کند (خط ۱۷۴):** یعنی مدل با PATH اشتباه، محتوایش روی target پیشنهادی نوشته می‌شود؛ اگر مدل در fence محتوای فایل *دیگری* را داده باشد، فایل اشتباه overwrite می‌شود — گارد HTML/validity بعداً شاید بگیرد ولی برای .py/.css نمی‌گیرد؛ ریسک متوسطِ قابل‌قبول با توجه به savepoint/rollback.
- **`_html_ok` سطحی است (۱۹۷–۲۰۱):** `<div` تک‌تکه کافی است؛ سند HTML ناقص ولی دارای div قبول می‌شود و «HTML must be a whole document» پرامپت فقط وصیت مدل است نه چک — چک واقعی در رندر و سِموک نیست (صفحه فقط منتشر می‌شود).
- **شکست ری‌استارت کد قبلی در `_rollback` فقط لگ می‌شود (۳۹۹–۴۰۲):** کاربر پاسخ «applied» نمی‌گیرد (چون قبلاً مسیر شکست رفته) اما سایت ممکن است down بماند — پیام صادقانه در چت به عهدهٔ session است؛ در همین فایل فقط هشدار.
- **`import projects` بی‌مصرف (خط ۴۶):** کد مردهٔ import.
- **`emit(... eta_s)` وقتی `seconds_left == float("inf")` ← -1 (۲۸۳–۲۸۴):** قرارداد برای UI؛ اگر بودجه ست‌نشده باشد UI باید -1 را «بی‌سقف» تفسیر کند — مستند فقط اینجا.
- **TODO/ریسک امنیتی صریح:** prompt قید relative-URL دارد (ضد نشت localhost)؛ `max_tokens=8000` سقف پاسخ؛ وضعیت امنیتی سایر مسیرها به editor/runtime وابسته است.

## ۸) اتصال‌ها

**چه کسی این را می‌خواند/صدا می‌زند (Grep):**
- `src/lazarus/modules/session.py` خط ۳۷ (`from . import executor, jobs, live_edit, projects, toolchain`)، state `LIVE_EDITING = "live_editing"` (خط ۴۹)، dispatch خط ۱۰۰۱ (`_start_live_edit`) و فراخوانی واقعی خط ۱۰۱۵ (`live_edit.run_edit(project, message, job=job, ...)`) — session از result جملهٔ صادقانهٔ چت می‌سازد.
- `src/lazarus/modules/budget.py` — کامنت خط ۱۶ و ۱۷۳: قرارداد StageBudget مشترک با toolchain؛ «تغییر قرارداد → issue».
- تست‌ها: `tests/test_fastmode_fc.py` — `live_edit.run_edit` با پیام‌های فارسی («تیتر صفحهٔ تماس را عوض کن»، «نام غذا را اصلاح کن»…)، monkeypatch روی `_probe_routes`، assertهای `stub.calls <= live_edit.MAX_CALLS`، `telemetry["calls"] <= MAX_CALLS` و `telemetry["seconds"] < MAX_SECONDS` — سقف‌های spec همین‌جا قفل‌اند؛ `tests/test_web.py` سطح HTTP edit؛ `tests/test_quick_mode.py` مرزهای مود quick.

**این چه چیزی را می‌خواند/صدا می‌زند:** `engine.editor.Editor` (mark/revert_to/overwrite/files)، `engine.intake.normalize`، `engine.profiles.LAUNCHER_FILE/PROTECTED_FILES`، `modules.executor.extract_code`، `modules.runtime.status/stop/start/smoke_probe`، `modules.toolchain.hot_publish`، `modules.budget.StageBudget` (wrap_ask/calls_left/expired/degraded/telemetry/seconds_left)، `engine.lib.ask` از طریق آرگومان `ask` (کال مدل واقعی).

## بسته‌شدن MRT-07 (PR #58)

کلاس سوم فایل به hot rebuild اضافه شد: frontend SOURCE (هر فایل زیر `frontend/` بیرون از `dist/`) — قبلاً فقط backend .py (restart+probe) و dist/*.html (کپی) شناخته می‌شدند و هر چیز دیگر بین source و خروجی گم می‌شد (App.jsx applied، ok:true، خروجی بی‌تغییر). اکنون پچ source → `build_frontend` (npm build؛ timeout گروهی از MRT-04 به ارث می‌رسد) → ناموفق؟ rollback و گزارش صادقانه؛ موفق؟ publish «همهٔ» فایل‌های dist تازه (bundle/chunk/asset — hot_publish با manifest ادغامی هیچ فایل مستقرشده‌ای را حذف نمی‌کند) → ناموفق در publish؟ rollback. مسیرهای قدیمی (dist-only، backend-only) دست‌نخورده. پروب‌ها: `tests/test_mrt07_live_edit_source.py`.

## بسته‌شدن MRT-08 (PR #59)

قرارداد توقف: `job.stopping` پیش از هر پچ، پیش از هر نوشتن (پاسخ در راه نوشته نمی‌شود) و پس از هر پچ نوشته‌شده پول می‌شود؛ توقف با پچ‌های نوشته‌شده → revert به mark (فاز deploy هنوز اجرا نشده، سرور همان کد پیش‌ویرایش را سرو می‌کند — بدون restart) و نتیجهٔ صادقانهٔ rolled_back + stopped. پروب‌ها در `tests/test_mrt08_stop_contract.py`.
