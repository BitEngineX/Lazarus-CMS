# مستند کامل فایل `tests/test_editor.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `tests/test_editor.py` |
| حجم | ۳۰۷ خط / ۱۰٬۷۲۵ بایت (wc -l و stat در commit 00c699e) |
| نوع | ماژول تست pytest (آفلاین؛ صفر کال API) |
| جایگاه در پکیج | `tests/` — لایهٔ قفل قرارداد رفتاریِ `src/lazarus/engine/editor.py` |
| نقش یک‌خطی | اثبات چهار تعهد docstring ادیتور — **confined، atomic، write-once، reversible** — از طریق API عمومی `Editor` روی دیسک واقعی موقت |

این فایل محصول مستقیم تسک **T2.3 ✅ (#23)** است (docs/TASKS.md:87): بازبینی ناحیهٔ ۳ (C2، docs/reviews/zone-3.md:128) دیده بود که «editor.py صفرِ رفتار محض» دارد و `rollback/undo/mark/revert_to/delete` نه فراخوانندهٔ محصولی داشتند و نه تست. docstring خود فایل (خطوط ۱–۱۰) همین را روایت می‌کند: «The editor is the only code allowed to touch the generated project… every refusal must change nothing on disk, every mutation must land whole, and every mutation must be undoable through the journal it paid for.»

## ۲) جایگاه در معماری

این فایل در پایپ‌لاین chat→Proposal→Blueprint→ISA→ASM→executor، سمتِ «اجرای ASM» می‌ایستد: `Editor` تنها نقطهٔ مجاز لمسِ پروژهٔ تولیدشده است (executor.py:50، toolchain.py:374، live_edit.py:44، repair.py:140 همه از همین کلاس می‌سازند) و این تست‌ها همان لایهٔ ذخیره‌سازی را در انزوای کامل از شبکه و پرومپت بازرسی می‌کنند. صدا زنندهٔ فایل فقط runner pytest است (`ci.yml` گام `pytest -q`)؛ هیچ فایلی آن را import نمی‌کند. مالکیتِ آن «قرارداد عمومی API ادیتور» است: آدرس‌دهی (`_vet_relative`/`_full` از پشت `create`)، atomic بودن (پچ `editor_mod.atomic_write`)، سقف‌ها (`MAX_FILES`/`MAX_FILE_BYTES`/`BACKUP_KEEP`)، ژورنال دیسکی (`undo`/`rollback`/`mark`/`revert_to`) و گزارش (`report`/`files`/`read_or_none`). یک لایهٔ خودآزمایی موازی هم در موتور دارد: `test_runner.py:1089` (`test_editor_offline`، ۲۳ چک) — این دو مکمل‌اند و همدیگر را جایگزین نمی‌کنند. همهٔ تست‌ها روی `tmp_path` pytest کار می‌کنند و هیچ artifactی در ریپو نمی‌گذارند.

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `json` (خط ۱۱) | stdlib | **هیچ** — در کل فایل مصرف نشده؛ import مرده (بخش ۷). ژورنال خراب در تست خط ۲۰۸ به‌صورت رشتهٔ خام نوشته می‌شود |
| `os` (خط ۱۲) | stdlib | `os.makedirs` (۷۱)، `open`+`write` (۷۳–۷۴، ۲۰۷–۲۰۸)، `os.symlink` (۷۵)، `open`+`read` (۷۹–۸۰)، `os.listdir` (۱۳۶، ۲۷۷) |
| `pytest` (خط ۱۴) | pytest | `@pytest.fixture` (۲۰، ۲۶)، `@pytest.mark.parametrize` (۴۱)، `pytest.raises` (۵۱، ۵۹، …)، `monkeypatch` (۱۲۱، ۱۵۰، ۲۲۸، ۲۶۹) |
| `editor_mod` (خط ۱۶: `from lazarus.engine import editor as editor_mod`) | `src/lazarus/engine/editor.py` | پچ سطح ماژول: `atomic_write` (۱۳۱)، `MAX_FILES` (۱۵۲)، `BACKUP_KEEP` (۲۳۴ و ۲۷۲) — هر سه نام در بدنهٔ `Editor` به‌صورت global ماژول خوانده می‌شوند، پس پچ مؤثر است |
| `Editor, EditorError, JOURNAL_NAME` (خط ۱۷) | `src/lazarus/engine/editor.py` | سوژهٔ تست، نوع استثنای مورد انتظار، نام فایل ژورنال (`editor_journal.json`) برای تست‌های حفاظت state و ژورنال خراب |
| `MAX_FILE_BYTES` (خط ۱۴۵، import درون‌تابعی) | `src/lazarus/engine/editor.py` | ساختن محتوای یک بایت بزرگ‌تر از سقف حجم |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

این ماژول **هیچ ثابت یا متغیر سطح ماژول تعریف نمی‌کند** (به‌جز importهای جدول ۳). تنها نام‌های سطح ماژول، دو fixture pytest و گروه‌بندی‌های کامنتی‌اند:

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| (تعریف سطح ماژول) | — | — | یافت نشد — ماژول عمداً stateless است؛ همهٔ state هر تست در fixtureهای `tmp_path`-محور و پارامترهای تابع زندگی می‌کند |
| `root` (خطوط ۲۰–۲۳) | fixture | `str(tmp_path / "project")` | مسیر پوشهٔ پروژهٔ یک `Editor` (هنوز موجود نیست؛ `Editor.__init__` خودش `makedirs` می‌کند — editor.py:135) |
| `ed` (خطوط ۲۶–۲۸) | fixture | `Editor(root)` | نمونهٔ ادیتور با ژورنال‌گذاری پیش‌فرض روشن (`journal=True`؛ editor.py:129) |
| docstring ماژول (۱–۱۰) | str | متن قرارداد | منشأ چهار گروه تست؛ «hold the module to its own docstring» |

## ۵) کلاس‌ها و توابع

۲۷ تابع تست (یک مورد پارامتری‌زه ×۷ → ۳۳ کیس اجرایی) در ۳ گروه، به‌علاوهٔ ۲ fixture. قالب: «نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود».

### ۵.۰) fixtureها

| نام | خط | سناریو | گام‌ها | قرارداد |
|---|---|---|---|---|
| `root()` | ۲۰–۲۳ | یک پوشهٔ پروژهٔ خالی برای یک ادیتور | فقط `return str(tmp_path / "project")` — پوشه هنوز ساخته نشده | ایزولاسیون کامل هر تست روی دیسک واقعی tmp |
| `ed(root)` | ۲۶–۲۸ | ادیتور آمادهٔ کار | `return Editor(root)` — `__init__` ریشه را می‌سازد و ژورنال را (غیابش) بار می‌کند (editor.py:129–138) | ساخت `Editor` روی پوشهٔ ناموجود مجاز و بی‌خطاست |

### ۵.۱) گروه «addressing: confined» (خطوط ۳۱–۸۵)

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_a_normal_write_round_trips` (۳۴–۳۸) | مسیر سالم باید کامل رفت‌وبرگشت کند | ۱) `ed.create("backend/models/post.py", "value = 42\n")` ۲) پرس‌وجو | `ed.exists(...)`؛ `ed.read(...) == "value = 42\n"`؛ `ed.files() == ["backend/models/post.py"]` | مسیر نسبت `/`-محورِ `fs:`-کامپایلر عیناً به ادیتور می‌رسد (بدون لایهٔ ترجمه) و `files()` مرتب و نسبت است |
| `test_refused_paths_change_nothing` (۴۱–۵۳، پارامتری ×۷) | هفت مسیر ممنوعه باید رد شوند و هیچ اثری نگذارند | پارامترها: `/etc/passwd` (مطلق)، `../outside.txt` و `a/../../out.txt` (فرار)، `backend/x:y.py` (NTFS ADS)، `con.py` (نام رزرو)، `backend/name./keep.py` و `backend/name /keep.py` (پایان نقطه/فاصله — ویندوز می‌بُرد) ۲) `pytest.raises(EditorError): ed.create(path, "text\n")` | `EditorError` برای هر ۷ کیس؛ `ed.files() == []` بعد از هر رد | محصورسازی به معنای «refused, not clamped» (editor.py:12–13؛ `_vet_relative` ۶۸–۱۰۳: مطلق ۸۰–۸۳، `..` ۹۰–۹۱، `:` ۵۴، رزرو ۹۸–۹۹، نقطه/فاصلهٔ پایانی ۹۶–۹۷) + «refusal changes nothing» |
| `test_an_absolute_path_is_refused_not_clamped` (۵۶–۶۱) | مسیر مطلق بیرون ریشه نباید به داخل clamp شود | ۱) `outside = tmp_path / "outside.txt"` ۲) `ed.create(str(outside), ...)` → رد ۳) بازرسی دیسک بیرون ریشه | `EditorError`؛ `not outside.exists()` | «nothing may land outside the root, ever» — نه فقط ردِ درون‌ریشه، بلکه صفر بایت بیرون ریشه |
| `test_a_symlink_anywhere_in_the_path_is_refused` (۶۴–۸۰) | سیم‌لینک *درون* پروژه که به درون پروژه اشاره می‌کند (چکِ containment کلاسیک را گذر می‌کند) | ۱) `os.makedirs(root/backend)` ۲) نوشتن `real.py` («keep = True») ۳) `os.symlink(real.py → link.py)` ۴) `ed.create("backend/link.py", "clobber = True\n")` ۵) بازخوانی `real.py` | `EditorError`؛ محتوای `real.py` دست‌نخورده: `"keep = True\n"` | قراردادِ رفعِ باگ تاریخی `Tools._resolve`: «no component of the path may be a link at all» (editor.py:143–159)؛ «The generated project has no legitimate reason to contain a link» |
| `test_the_editor_never_edits_its_own_state` (۸۳–۸۵) | ادیتور نباید بتواند ژورنال خودش را (از پشت API عمومی) بازنویسی کند | `pytest.raises(EditorError): ed.create(f".lazarus/{JOURNAL_NAME}", "{}")` | `EditorError` | نگهبان `_full` علیه مسیرهای درون `.lazarus` (editor.py:168–170) — state ادیتور از دسترسِ خودِ mutationها خارج است |

### ۵.۲) گروه «writing: write-once, atomic» (خطوط ۸۸–۱۵۷)

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_create_refuses_an_existing_path` (۹۱–۹۷) | `create` روی مسیر موجود باید بلند رد شود | ۱) `create("a.txt", "one\n")` ۲) `pytest.raises(EditorError): create("a.txt", "two\n")` ۳) بازخوانی | `EditorError`؛ `read == "one\n"` | write-once: «a create landing on something is proof the program changed» (editor.py:295–309) — clobber تصادفی غیرممکن می‌شود |
| `test_overwrite_is_the_named_way_to_replace` (۱۰۰–۱۰۳) | جایگزینی باید کالِ نام‌دار جدا داشته باشد | ۱) `create("a.txt","one\n")` ۲) `overwrite("a.txt","two\n")` | `read == "two\n"` | مسیر مجاز جایگزینی فقط `overwrite` است |
| `test_extend_joins_without_duplicating_newlines` (۱۰۶–۱۱۳) | `extend` باید بدون newline مضاعف بچسباند | ۱) `create("log.txt","line1\n")` ۲) `extend(...,"line2\n")` ۳) `overwrite("tight.txt","no-trailing-newline")` ۴) `extend(...,"+appended")` | `read == "line1\nline2\n"`؛ `read("tight.txt") == "no-trailing-newline\n+appended"` | منطق joiner ادیتور (editor.py:334): اگر فایل با `\n` تمام می‌شود بدون joiner، وگرنه یک `\n` درج — معنای ISA-EXTEND روی دیسک |
| `test_extend_refuses_a_file_that_is_not_there` (۱۱۶–۱۱۸) | extend روی فایل غایب رد می‌شود | `pytest.raises(EditorError): ed.extend("ghost.txt", "boo\n")` | `EditorError` | «cannot extend a file that is not there» (editor.py:331–332) — EXTEND فقط پیوستِ فایل موجود |
| `test_a_failed_write_leaves_the_previous_bytes_whole` (۱۲۱–۱۳۶) | کرش وسط نوشتن باید بایت‌های قبلی را سالم بگذارد | ۱) `create("a.txt","original\n")` ۲) `monkeypatch.setattr(editor_mod, "atomic_write", explode)` که `OSError` می‌دهد ۳) `pytest.raises(OSError): overwrite("a.txt","half\nwritten")` ۴) بازخوانی + بررسی نبود فایل `.tmp` | `OSError` منتشر می‌شود؛ `read == "original\n"`؛ هیچ `*.tmp`ای در ریشه نیست | atomic: «the temp file is the scratch space, `os.replace` is the only commit point» (editor.py:14–15) — پچ `atomic_write` در namespace ادیتور (خط ۳۸ src) کل نقطهٔ کامیت را می‌بندد |
| `test_non_string_content_is_refused` (۱۳۹–۱۴۱) | محتوای غیر str باید زود و بلند رد شود | `pytest.raises(EditorError): ed.create("a.txt", None)` | `EditorError` | نگهبان تایپِ `_check_room` (editor.py:278–280) — ورودی خرابِ مدل، خطای دامنه‌ای EditorError نه TypeError دیرهنگام |
| `test_an_oversized_file_is_refused` (۱۴۴–۱۴۷) | فایل یک بایت بزرگ‌تر از سقف رد می‌شود | ۱) import درون‌تابعی `MAX_FILE_BYTES` ۲) `create("big.txt", "x" * (MAX_FILE_BYTES+1))` → رد | `EditorError` | سقف خسارت `MAX_FILE_BYTES=2_000_000` (editor.py:58، چک ۲۸۱–۲۸۴) واقعاً bind می‌کند |
| `test_max_files_is_enforced` (۱۵۰–۱۵۷) | سقف تعداد فایل باید واقعاً bind کند (با پچ به ۳) | ۱) `monkeypatch.setattr(editor_mod, "MAX_FILES", 3)` ۲) ساخت `f0..f2` ۳) `create("f3.txt")` → رد ۴) `files()` | `EditorError`؛ `files() == ["f0.txt","f1.txt","f2.txt"]` | «The ceiling is a damage bound» — چک `len(self.files()) >= MAX_FILES` برای فایل جدید (editor.py:285–286)؛ پچ global ماژول به‌خاطر خواندن دیرهنگامِ نام مؤثر است |

### ۵.۳) گروه «journal: reversible» (خطوط ۱۶۰–۳۰۷)

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_undo_of_a_create_removes_the_file` (۱۶۳–۱۶۶) | بازگشتِ create = حذف فایل | ۱) `create("a.txt","one\n")` ۲) `undo(1)` | خروجی `undo == ["a.txt"]`؛ `not exists("a.txt")` | `_reverse` با `backup=None` حذف می‌کند (editor.py:438–444) — «the reverse of writing it is to remove it» |
| `test_undo_is_safe_to_run_twice` (۱۶۹–۱۷۲) | undo دوباره روی ژورنال خالی باید بی‌اثر و بی‌خطا باشد | ۱) create + undo ۲) `undo(1)` دوباره | `undo دومی == []` | idempotency undo: «A file already gone is the desired end state» (editor.py:441–442)؛ حلقهٔ ۳۶۳–۳۶۸ با break خالی برمی‌گردد |
| `test_undo_of_an_overwrite_restores_the_previous_bytes` (۱۷۵–۱۸۱) | دو نوشتن روی یک فایل = دو رکورد؛ undo(1) باید به *قبل از دومی* برگردد نه قبل از اولی | ۱) `create("a.txt","one\n")` ۲) `overwrite("a.txt","two\n")` ۳) `undo(1)` | `read == "one\n"` | ترتیب newest-first بازپخش (editor.py:350–358): «replaying them in the order they happened would restore the older backup last» |
| `test_undo_of_a_delete_restores_the_file` (۱۸۴–۱۸۹) | بازگشت delete = بازگردانی بایت‌های بکاپ | ۱) create ۲) `delete` ۳) `undo(1)` | `not exists` بعد از delete؛ `undo == ["a.txt"]`؛ `read == "one\n"` | `_back_up` قبل از unlink (editor.py:343–345) و `_reverse` مسیر restore (editor.py:446–451) |
| `test_the_journal_survives_a_new_editor_instance` (۱۹۲–۲۰۱) | ژورنال روی دیسک است تا undoِ کرشی که پروسهٔ قبلی را کشته ممکن باشد | ۱) create+overwrite با `ed` ۲) `reopened = Editor(root)` ۳) بازرسی و undo با نمونهٔ تازه | `len(reopened.journal) == 2`؛ `reopened.undo(1)` و `read == "one\n"` | persist ژورنال در `.lazarus/editor_journal.json` (editor.py:228–236) — «an in-process undo list dies with the process» (editor.py:23–25) |
| `test_a_corrupt_journal_starts_fresh_and_says_so` (۲۰۴–۲۱۴) | ژورنال خراب نه باید build را بیندازد نه نصف رکورد را باور کند | ۱) ساخت دستی `.lazarus/editor_journal.json` با `"{not json at all"` ۲) `Editor(root)` ۳) ادامهٔ build با یک create | `reopened.journal[0]["op"] == "journal_reset"`؛ create بعدی کار می‌کند و خواندنی است | مسیر `except (OSError, ValueError)` (editor.py:220–226): شروع تازه + ثبت رکورد `journal_reset` به‌عنوان گزارش صریح |
| `test_rollback_undoes_everything_the_build_did` (۲۱۷–۲۲۵) | rollback همهٔ کارهای build را برمی‌گرداند و ژورنال را خالی می‌گذارد | ۱) create×۲ + overwrite ۲) `rollback()` | `files() == []`؛ `journal == []`؛ `set(undone) == {"backend/a.py","b.txt"}` | «back to the state the project was in before the build started» (editor.py:379–404) — rollback فراتر از undo(1) است و خروجی مسیرها را می‌دهد |
| `test_rollback_stops_at_a_pruned_backup_instead_of_erroring` (۲۲۸–۲۴۳) | rollback فراتر از پنجرهٔ بکاپ نباید نصفه‌کاره خطا بدهد | ۱) پچ `BACKUP_KEEP=2` ۲) create + ۶ بار overwrite (`round 0..5`) ۳) `rollback()` | بدون استثنا؛ `undone == ["a.txt","a.txt"]`؛ `read == "round 3\n"` (جدیدترین بایتِ قابل‌بازگشت) | استاپِ نرم روی «backup missing» (editor.py:388–396 — تطابق رشته‌ای `"backup"`+`"missing"` در پیام ۴۴۸–۴۹۴)؛ «undoes what it can and reports that» |
| `test_mark_and_revert_to_make_the_instruction_the_unit_of_reversal` (۲۴۶–۲۵۸) | واحد بازگشت باید «دستور» باشد نه «فایل» | ۱) `barrier = ed.mark()` ۲) `create(part1)` + `extend(part1)` + `create(part2)` ۳) `revert_to(barrier)` | `revert_to == ["part2.py","part1.py","part1.py"]` (newest-first)؛ `files() == []` | قرارداد CHECKPOINT/EMIT-split (editor.py:408–432): «`undo(1)` after a failure would undo half an instruction» — mark/revert کل دستور را براکت می‌کند |
| `test_revert_to_rejects_impossible_savepoints` (۲۶۱–۲۶۶) | سِیوپوینت ناممکن باید رد شود | ۱) create ۲) `revert_to(99)` و `revert_to(-1)` → رد | `EditorError` برای هر دو | گاردهای editor.py:426–431 (منفی / جلوتر از ژورنال — «belongs to a build that was already rolled back») |
| `test_backups_beyond_the_window_are_pruned_and_say_so` (۲۶۹–۲۸۳) | بایت‌های بکاپ گران‌اند؛ بیرون پنجره پرون می‌شوند و undoِ آن‌سو بلند می‌میرد | ۱) پچ `BACKUP_KEEP=2` ۲) create + ۴ overwrite ۳) شمارش `.lazarus/backups` ۴) `undo(1)`×۲ سپس `undo(1)` سوم | `len(backups) == 2`؛ دو undo اول کار می‌کنند (دومی `== ["a.txt"]`)؛ undo سوم `EditorError` | پرون‌گذاری `_prune_backups` (editor.py:239–254، keep = بکاپ‌های ۲ رکورد آخر) + «past the window: loud, not silent» (خطای ۴۴۶–۴۹۴) — ژورنال رکوردها را نگه می‌دارد، بایت‌ها نه |
| `test_files_never_lists_the_state_directory` (۲۸۶–۲۸۹) | `files()` نباید `.lazarus` را فهرست کند | ۱) create ۲) بازرسی رشته‌ای فهرست | `".lazarus" not in " ".join(ed.files())`؛ همه فایل‌ها بدون پیشوند `.lazarus` | فیلتر `dirs[:] = [d for d in dirs if d != ".lazarus"]` (editor.py:205) — state ادیتور جزو پروژه نیست |
| `test_the_report_counts_what_the_build_did` (۲۹۲–۳۰۰) | گزارش باید عمل ساخته‌شده را درست بشمارد | ۱) create + overwrite + extend روی یک فایل ۲) `report()` | `report["files"] == 1`؛ `["mutations"] == 3`؛ `["by_op"] == {"create":1,"overwrite":1,"extend":1}` | قرارداد شمارنده‌های `report()` (editor.py:455–468) برای چاپ executor |
| `test_read_or_none_is_the_quiet_reader` (۳۰۳–۳۰۷) | خوانندهٔ بی‌صدا: غیاب و رد هر دو None می‌شوند | ۱) create ۲) `read_or_none` روی موجود / غیاب / مسیر ممنوعه | `== "one\n"`؛ `is None`؛ `is None` (`"../out.txt"` — refusal reads as absence) | قرارداد `read_or_none` (editor.py:188–198) برای dry-run آسبلر در EXTEND: غیاب پاسخ عادی است نه خطا |

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۱۰ | docstring ماژول: چهار تعهد (confined/atomic/write-once/reversible) و منشأ تاریخی (zone-3: rollback/undo/mark/revert_to/delete صفر تست) | مبنای «hold the module to its own docstring»؛ گروه‌بندی کامنت‌های ۳۱/۸۸/۱۶۰ از همین متن می‌آیند |
| ۱۱–۱۲ | `import json` (مرده)، `import os` | os برای دستکاری دیسک مستقیم (symlink/open/listdir) |
| ۱۴–۱۷ | importهای pytest و `editor_mod` و `Editor/EditorError/JOURNAL_NAME` | پچ ماژولی + سوژه + ارور دامنه |
| ۱۹–۲۳ | fixture `root` | ایزولاسیون دیسکی هر تست |
| ۲۵–۲۸ | fixture `ed` | سوژهٔ آماده با ژورنال روشن |
| ۳۱ | کامنت عنوان گروه «addressing: confined» | سرفصل خوانایی |
| ۳۴–۳۸ | تست round-trip سالم | کنتراست مثبت برای گروه ردِ مسیر |
| ۴۱–۵۳ | تست پارامتری ۷ مسیر ممنوعه | هر شاخهٔ `_vet_relative` (مطلق/`..`/ADS/رزرو/نقطه/فاصله) |
| ۵۶–۶۱ | ردِ مطلق + اثبات عدم clamp بیرون ریشه | تفکیک «refuse» از «sanitize» |
| ۶۴–۸۰ | ردِ سیم‌لینک درونی | رفع باگ تاریخی `Tools._resolve` |
| ۸۳–۸۵ | ممنوعیت نوشتن state خود ادیتور | گارد `_state_dir` در `_full` |
| ۸۸ | کامنت عنوان گروه «writing: write-once, atomic» | سرفصل |
| ۹۱–۹۷ | ردِ create تکراری | نیمهٔ write-once |
| ۱۰۰–۱۰۳ | overwrite مسیر نام‌دار | نیمهٔ دیگر write-once |
| ۱۰۶–۱۱۳ | joiner دقیق extend | معنای EXTEND روی دیسک |
| ۱۱۶–۱۱۸ | ردِ extend غایب | گارد isfile در extend |
| ۱۲۱–۱۳۶ | بقای بایت‌های قبلی در کرش write | نیمهٔ atomic (پچ atomic_write + نبود .tmp) |
| ۱۳۹–۱۴۱ | ردِ محتوای None | گارد تایپ `_check_room` |
| ۱۴۴–۱۴۷ | ردِ فایل بیش‌ازحد بزرگ | سقف MAX_FILE_BYTES |
| ۱۵۰–۱۵۷ | سقف MAX_FILES پچ‌شده به ۳ | bind شدن سقف خسارت تعداد |
| ۱۶۰ | کامنت عنوان گروه «journal: reversible» | سرفصل |
| ۱۶۳–۱۶۶ | undo(create)=حذف | معکوسِ backup=None |
| ۱۶۹–۱۷۲ | undo×۲ بی‌خطر | idempotency undo |
| ۱۷۵–۱۸۱ | undo(overwrite)=بایت قبلی | ترتیب newest-first |
| ۱۸۴–۱۸۹ | undo(delete)=بازگردانی | مسیر restore بکاپ |
| ۱۹۲–۲۰۱ | بقای ژورنال بین نمونه‌ها | چرایی ژورنال دیسکی |
| ۲۰۴–۲۱۴ | ژورنال خراب → reset صریح | سیاست «neither abort nor trust half» |
| ۲۱۷–۲۲۵ | rollback کامل | بازگشت به پیش از build |
| ۲۲۸–۲۴۳ | rollback با بکاپ پرون‌شده | استاپ نرم به‌جای خطای نیمه‌کاره |
| ۲۴۶–۲۵۸ | mark/revert_to | واحد بازگشت = دستور |
| ۲۶۱–۲۶۶ | ردِ سِیوپوینت ناممکن | گاردهای `revert_to` |
| ۲۶۹–۲۸۳ | پرون بکاپ‌ها + undo بلند بیرون پنجره | مرز ژورنال (ledger) و بایت (هزینه) |
| ۲۸۶–۲۸۹ | پنهانیِ `.lazarus` از `files()` | state ادیتور جزو پروژه نیست |
| ۲۹۲–۳۰۰ | شمارنده‌های `report()` | گزارش عمل build برای executor |
| ۳۰۳–۳۰۷ | `read_or_none` | خوانندهٔ بی‌صدای آسبلر؛ refusal=absence |

پوشش ۱→۳۰۷ کامل و بدون شکاف است.

## ۷) بازبینی سخت‌گیرانه

- **خط ۱۱ — import مرده:** `json` هیچ‌جا مصرف نمی‌شود (ژورنالِ «خراب» در ۲۰۷–۲۰۸ با `open().write` رشتهٔ خام ساخته می‌شود). فلاک فیلتر lint هم نمی‌گیرد چون تست‌ها فلاک نمی‌شوند؛ بدهی تمیزکاری صرف.
- **خط ۱۳۶ — پایش `.tmp` فقط در ریشه:** `os.listdir(ed.root)` زیرپوشه‌ها را نمی‌بیند؛ `atomic_write` فایل temp را کنار مقصد می‌سازد، پس اگر سناریو در `backend/` می‌نوشت، نیمهٔ «no temp left» بی‌اثر می‌شد. با کیس‌های فعلی (a.txt) بی‌اثر است ولی قرارداد را کمتر از ظاهرش قفل می‌کند.
- **خط ۱۴۵ — import درون‌تابعی `MAX_FILE_BYTES`:** ناهمگون با الگوی `editor_mod` برای دو سقف دیگر (۱۵۲، ۲۳۴)؛ اگر نام ثابت در src جابه‌جا شود خطا فقط در بدنهٔ همین تست ظاهر می‌شود نه در collection.
- **خطوط ۲۲۸–۲۴۳ — وابستگی به متن پیام:** مسیر break در `rollback` (editor.py:393–394) با تطابق رشته‌ای `"backup"` و `"missing"` روی پیام ۴۴۸–۴۴۹ تشخیص داده می‌شود. تغییر لحن پیام → rollback به‌جای توقفِ نرم، استثنا را منتشر می‌کند و همین تست مرد می‌شود (دقت: تست خودش سالم است — اعلان زودهنگام رگرسیون است — ولی این جفت کد/تست به رشته، قرارداد بسته نه به نوع).
- **خطوط ۶۴–۸۰ — پورت‌پذیری symlink:** `os.symlink` روی ویندوز بدون امتیاز ادمین/Developer Mode شکست سختی می‌خورد؛ این تست عملاً POSIX-فرض است (CI لینوکسی).
- **پوشش‌نیافتگی‌های واقعی API ادیتور:** (۱) `Editor(journal=False)` و پیام `undo` با ژورنال خاموش (editor.py:359–360)؛ (۲) `overwrite` روی فایل ناموجود که opِ رکورد را «create» می‌گذارد (editor.py:316–318)؛ (۳) drive-qualified `C:/...` (editor.py:82–83) و کاراکترهای کنترلیِ `_FORBIDDEN` جز `:` (خط ۵۴) و عمق >۲۴ (۱۰۱–۱۰۲)؛ (۴) extendای که ترکیبش از `MAX_FILE_BYTES` بگذرد (چک `new_file=False` در ۳۳۵)؛ (۵) ترتیب مرتب‌شدهٔ `files()` فقط با یک فایل آزموده شده (۳۸). هیچ‌کدام crash-level نیستند؛ حفرهٔ قراردادی‌اند.
- **کد مرده / TODO / ریسک امنیتی:** غیر از `import json` یافت نشد. تست‌ها هیچ state سراسری بین هم پخش نمی‌کنند (هر کدام tmp_path خودش) و ریسک رفلاک زمان‌محور ندارند.

## ۸) اتصال‌ها

**چه فایل‌هایی این فایل را مصرف می‌کنند:** هیچ import مستقیمی به `tests/test_editor.py` در src/ و tests/ وجود ندارد (Grep «test_editor»: فقط `src/lazarus/engine/test_runner.py:1089` که تابع مستقل خودآزمایی `test_editor_offline` است نه این فایل). مصرف‌کنندهٔ واقعی runner pytest است — `ci.yml` گام `pytest -q` — و ارجاع‌های تاریخی در `docs/TASKS.md:87` (T2.3 ✅ #23)، `docs/reviews/zone-3.md:128` (یافتهٔ C2)، `prompts/agent-C.md` و `project-map/tests/test_proposal_gates.py.md:137` که این دو فایل را جفتِ تسک T2.3 می‌داند.

**این فایل چه چیزهایی را مصرف می‌کند:** یک ماژول — `src/lazarus/engine/editor.py` (کامل: `_vet_relative`/`_full` از پشت create؛ `create/overwrite/extend/delete/undo/rollback/mark/revert_to/read/read_or_none/exists/files/report/journal`؛ ثابت‌های `MAX_FILE_BYTES/MAX_FILES/JOURNAL_NAME` و پچِ `atomic_write/MAX_FILES/BACKUP_KEEP` در namespace ماژول) — و از مسیر آن به‌طور غیرمستقیم `lib.atomic_write` (نقطهٔ کامیت پچ‌شده در تست ۱۲۱). همتای درون-موتوری همان پوشش: `test_runner.py:1089–1247` (`test_editor_offline`، ۲۳ چک؛ import از editor در test_runner.py:1103).
