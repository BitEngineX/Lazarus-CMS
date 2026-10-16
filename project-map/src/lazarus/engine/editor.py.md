# مستند کامل فایل `src/lazarus/engine/editor.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · تاریخ 2026-10-16

## ۱) شناسنامه

| مورد | مقدار |
|---|---|
| مسیر نسبی | `src/lazarus/engine/editor.py` |
| تعداد خطوط واقعی | ۴۷۵ |
| نوع فایل | Python — لایهٔ ذخیره‌سازی/فایل‌سیستم sandbox پروژهٔ تولیدی |
| جایگاه در پکیج | engine؛ «فایل‌سیستمی که پروژهٔ تولیدی داخلش ساخته می‌شود» (خط ۲) — لایهٔ زیر executor |
| خلاصهٔ یک‌خطی نقش | تک‌نقطهٔ مجازِ جهش فایل در build: هر نوشتن confined/atomic/write-once/reversible است، با journal روی دیسک و undo/rollback/savepoint |

## ۲) جایگاه در معماری

در پایپ‌لاین chat→Proposal→Blueprint→ISA→ASM→executor، این ماژول سمتِ اجرای ASM ایستاده: کامپایلر به‌صورت استاتیک اثبات می‌کند هیچ دو دستوری همان `fs:` را بدون EXTEND ننویسند (خطوط ۴–۸) و این ماژول «جایی است که آن اثبات به قاعدهٔ اجباری runtime تبدیل می‌شود» — چون دو چیزی که کامپایلر نمی‌بیند: متن تولیدشده از مدل زبانی است و executor خودش می‌تواند غلط باشد. docstring چهار تعهد را قفل می‌کند: **confined** (بیرون ریشه → رد، نه clamp)، **atomic** (temp + `os.replace`؛ «یک فایل نیمه‌نوشته که ۳۰۰ خط اولش تمیز import می‌شود» ممکن نیست)، **write-once** (`create` مسیر موجود را رد می‌کند؛ overwriting کال نام‌دار جدا)، **reversible** (بایت‌های قبلی پیش از نوشتن به journal دیسکی می‌روند؛ «A crash is exactly when reversibility matters»). صدا زننده‌ها: executor/خانوادهٔ modules اجرا (toolchain/repair/live_edit) و تست‌های `tests/test_editor.py`. طبق خط ۲۷: «This module makes no API calls and knows nothing about prompts… fully testable offline». مالکیت تاریخی: ناحیهٔ engine (A)؛ در فاز ۲ تسک T7.10 (ج۲۶) دربارهٔ مصرف واقعی undo/rollback/mark تصمیم گرفت.

## ۳) وابستگی‌ها (import ها)

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `json` (خط ۳۳) | stdlib | سریال‌سازی/خواندن journal |
| `os` (خط ۳۴) | stdlib | مسیرها، islink، unlink، makedirs، getsize |
| `shutil` (خط ۳۵) | stdlib | `copy2` برای backup و restore |
| `time` (خط ۳۶) | stdlib | مهر زمانی `_stamp` |
| `atomic_write` (خط ۳۸) | `.lib` | نوشتن اتمیک journal و هر فایل (temp + replace) — helper مشترکی که T7.3 آن را به lib برد |
| `from __future__ import annotations` (خط ۳۱) | stdlib | سبک پکیج |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `_RESERVED` | set[str] | con، prn، aux، nul، com1–com9، lpt1–lpt9 | نام دستگاه‌های ویندوز؛ کامنت ۴۴–۴۷: «`output/CON` … is the console» — چک روی همهٔ پلتفرم‌ها تا پروژهٔ لینوکسی روی ویندوز checkoutable بماند (۴۸–۵۰) |
| `_FORBIDDEN` | set[str] | `<>:"|?*` + همهٔ نویسه‌های کنترلی (0–31) | کامنت ۵۲–۵۳: `:` روی NTFS alternate data stream باز می‌کند؛ بقیه توسط یک فایل‌سیستم رد می‌شوند (۵۴) |
| `MAX_FILE_BYTES` | int | 2_000_000 | سقف بایت هر فایل؛ کامنت ۵۶–۵۷: «These bound the damage rather than describe an expectation» (۵۸) |
| `MAX_FILES` | int | 2_000 | سقف تعداد فایل پروژه (۵۹) |
| `JOURNAL_NAME` | str | `"editor_journal.json"` | نام فایل journal داخل `.lazarus` (۶۱) |
| `BACKUP_KEEP` | int | 200 | پنجرهٔ نگهداری backup برای undo؛ کامنت ۱۱۰–۱۱۴: journal قدیمی‌ترها را ممکن است رفرنس کند ولی «an undo beyond this window is past the tool's promise»؛ اندازه برای پوشش یک build مرجع (~۱۶۰ رکورد) + headroom (۱۱۵) |

## ۵) کلاس‌ها و توابع

### کلاس `EditorError(RuntimeError)` — خط ۶۴
- docstring: «A file operation was refused. Nothing on disk changed.» — قرارداد: هر EditorError یعنی دیسک دست نخورده.

### کلاس `Editor` — خط ۱۱۸
docstring کلاس (۱۱۹–۱۲۷): «Every file operation the build is allowed to perform, and no others. One instance owns one project directory. Paths … exactly as they appear in the compiler's `fs:` addresses» — یعنی بدون لایهٔ ترجمهٔ اضافه.

| صفت | نوع | مقدار اولیه | نقش |
|---|---|---|---|
| `root` | str | `abspath(expanduser(root))` | ریشهٔ مطلق پروژه (۱۳۰) |
| `_journal_on` | bool | آرگومان `journal=True` | خاموش/روشن بودن journal (تست‌ها از آن استفاده می‌کنند) |
| `_state_dir` | str | `<root>/.lazarus` | دایرکتوری state ادیتور (۱۳۲) |
| `_journal_path` | str | `<state>/editor_journal.json` | مسیر journal |
| `_backup_dir` | str | `<state>/backups` | محل بایت‌های نسخهٔ قبلی |
| `_entries` | list[dict] | `[]` سپس از journal | دفتر جهش‌ها (op/path/backup/at) |

**`__init__(self, root: str, *, journal: bool = True) -> None` — خط ۱۲۹**
- گام‌ها: ست‌کردن صفت‌ها؛ `os.makedirs(root, exist_ok=True)`؛ اگر journal روشن → `_load_journal()`.
- عوارض: ساخت پوشهٔ root (IO).

**`_full(self, path: str) -> str` — خط ۱۴۲ — دفاع مرکزی مسیر**
- docstring ۱۴۳–۱۵۳ حاوی یک نکتهٔ امنیتی مهم: «`Tools._resolve` did this with `Path.resolve()` and a parent check, which is right about symlinks pointing outward and silent about a symlink that stays inside — a link at `frontend/src` aimed at `backend/` means writing a React component overwrites a Flask module… So no component of the path may be a link at all.»
- گام‌ها: (۱) `_vet_relative`؛ (۲) پیمایش اجزا و **ردِ هر symlink در هر جزء** (خط ۱۵۸–۱۵۹)؛ (۳) «Belt and braces»: چک prefix با `abspath` (خط ۱۶۴–۱۶۷ — «A race between the walk and the write would have to beat this too»)؛ (۴) ردِ مسیر داخل `.lazarus` (خط ۱۶۸–۱۷۰).
- raises: `EditorError` برای symlink/فرار/حالت state. خروجی: مسیر مطلق امن.

**`exists(self, path: str) -> bool` — خط ۱۷۵**
- `os.path.isfile(_full)`؛ هر EditorError → False (مسیر بد = «نیست»).

**`read(self, path: str) -> str` — خط ۱۸۱**
- فایل نبود → `EditorError(f"no such file: {path}")`؛ وگرنه خواندن utf-8. عوارض: IO.

**`read_or_none(self, path: str) -> str | None` — خط ۱۸۸**
- docstring: «The assembler asks this when rendering an EXTEND: an absent file is an ordinary answer there… because a dry run legitimately has nothing on disk yet.» — EditorError → None.

**`files(self) -> list[str]` — خط ۲۰۰**
- walk کامل root با حذف `.lazarus` از dirs (`dirs[:] = [d for d in dirs if d != ".lazarus"]` خط ۲۰۵)؛ خروجی relpath با `/` مرتب. («The editor's own state directory … is never listed.»)

**`_load_journal(self) -> None` — خط ۲۱۳**
- journal نبود → بی‌عمل؛ خرابی JSON/OSError → **سطر reset امن** (خط ۲۲۰–۲۲۶): کامنت ۲۲۱–۲۲۳: «A corrupt journal must not stop the build, but it must not be silently trusted either: rolling back from half a record could restore one file and drop another. Start a fresh one and say so.» — یک رکورد `journal_reset` با note ثبت می‌شود.
- عوارض: IO خواندن؛ حالت جهش `_entries`.

**`_record(self, op: str, path: str, backup: str | None) -> None` — خط ۲۲۸**
- journal خاموش → بی‌عمل؛ append entry + `atomic_write` کل journal (root + entries) + `_prune_backups()`.
- عوارض: IO هر جهش (نوشتن مجدد کل journal)؛ الگوی ledger کامل.

**`_prune_backups(self) -> None` — خط ۲۳۹**
- docstring ۲۴۰–۲۴۶: «The journal is the ledger and keeps every entry; the backup *bytes* are the expensive part…»
- گام‌ها: keep = مجموعهٔ backupهای `BACKUP_KEEP` آخرین رکورد؛ هر فایل backup_dir خارج از keep → unlink؛ OSError → بی‌صدا («a backup dir that cannot be read is not worth failing over» خط ۲۵۴).
- عوارض: حذف فایل دیسکی؛ ریسک مستند: rollback خیلی عقب با backup پرشده توقف می‌شود (handle در `rollback` خط ۳۹۳).

**`_back_up(self, path: str, full: str) -> str | None` — خط ۲۵۶**
- journal خاموش یا فایل نبود → None (docstring: «which is what makes an undo of a `create` a delete rather than a restore»)؛ وگرنه `copy2` به `backups/{len(entries):04d}_{path با __}` و برگرداندن نام.
- عوارض: IO.

**`journal` (property) — خط ۲۶۹**
- docstring: «The mutations so far, oldest first. A copy: callers report on this, they do not edit it.» — کپی سطحی هر entry.

**`_check_room(self, text: str, path: str, *, new_file: bool) -> None` — خط ۲۷۷**
- text رشته نبود → EditorError با نام تایپ؛ حجم utf-8 > MAX_FILE_BYTES → EditorError؛ `new_file and len(self.files()) >= MAX_FILES` → EditorError. (دقت: `self.files()` در هر create — O(باید walk)؛ بهینه‌سازی ممکن، هزینهٔ کارایی در فایل‌های زیاد.)

**`_put(self, path: str, full: str, text: str, op: str) -> None` — خط ۲۸۸**
- docstring: «The single point where bytes reach the disk.»
- گام‌ها: backup → makedirs پدر → `atomic_write(full, text)` → `_record(op, path, backup)`.
- عوارض: IO؛ ترتیب backup-پیش-از-نوشتن = تعهد reversible.

**`create(self, path: str, text: str) -> str` — خط ۲۹۵**
- docstring ۲۹۶–۳۰۳: «…it refuses an existing path on purpose. The compiler already guarantees one writer per `fs:` address, so a `create` landing on something is not a file to overwrite — it is proof that the program being executed is not the program that was verified.»
- گام‌ها: `_full`؛ exists → EditorError با راهنمای «(use overwrite() or extend()…)»؛ `_check_room(new_file=True)`؛ `_put(...,"create")`.
- خروجی: همان path نسبی.

**`overwrite(self, path: str, text: str) -> str` — خط ۳۱۲**
- «Replace a file's entire contents. The old bytes go to the journal first…»
- `_check_room(new_file=not exists)`؛ op = «overwrite» اگر قبلاً بوده وگرنه «create» (رفتار upsert نام‌دار).

**`extend(self, path: str, text: str) -> str` — خط ۳۲۱**
- docstring: «…what the ISA's EXTEND means on disk. The assembler renders an EXTEND two ways: with the file so far quoted back → executor calls `overwrite`؛ or without it → the executor calls this.»
- گام‌ها: فایل نبود → EditorError؛ current = read؛ joiner = "" اگر current با `\n` تمام شود یا خالی، وگرنه `"\n"`؛ `_check_room(current+joiner+text, new_file=False)`؛ `_put(...,"extend")`.
- عوارض: خواندن + نوشتن کامل (append اتمی با بازنویسی کل).

**`delete(self, path: str) -> str` — خط ۳۳۹**
- فایل نبود → EditorError؛ backup → `os.unlink` → `_record("delete", ...)`.

**`undo(self, count: int = 1) -> list[str]` — خط ۳۵۰**
- docstring ۳۵۱–۳۵۸ حاوی دلیل «newest first»: «Two writes to one file leave two journal entries, and replaying them in the order they happened would restore the older backup last…»
- گام‌ها: journal خاموش → EditorError؛ تا count: آخرین رکورد عملیاتی (create/overwrite/extend/delete — `journal_reset` نادیده گرفته می‌شود) → `_reverse` → حذف از entries → append به undone؛ در پایان journal دوباره اتمیک نوشته می‌شود.
- خروجی: لیست pathهای برگشته؛ عوارض: IO + جهش دیسک.

**`rollback(self) -> list[str]` — خط ۳۷۹**
- docstring ۳۸۰–۳۸۶: «Undo everything this journal knows about… If a backup is missing (pruned because it was older than BACKUP_KEEP), the rollback stops and returns what was successfully undone. This prevents an EditorError from leaving the project in a half-rolled-back state.»
- گام‌ها: حلقهٔ روی reversed entries؛ EditorError حاوی "backup"+"missing" → break؛ بقیه → raise؛ سپس journal بازنویسی.
- عوارض: مثل undo.

**`mark(self) -> int` — خط ۴۰۸**
- docstring ۴۰۹–۴۲۱: واحد برگشت «instruction» است نه «فایل»: «A split EMIT writes a file and then extends it, and REGISTER_ROUTE edits a factory that already exists — so `undo(1)` after a failed check would undo part of an instruction…»؛ «This is also what a CHECKPOINT is on disk: mark at the barrier…». خروجی: `len(self._entries)`.

**`revert_to(self, mark: int) -> list[str]` — خط ۴۲۴**
- mark<0 → EditorError؛ mark > len → EditorError («it belongs to a build that was already rolled back»)؛ وگرنه `undo(len(entries)-mark)`.

**`_reverse(self, entry: dict) -> None` — خط ۴۳۴**
- backup None → «the reverse of writing it is to remove it»؛ فایل از قبل غایب = حالت مطلوب («undo has to be safe to run twice»)؛ backup موجود ولی فایلش غایب → `EditorError("backup … is missing; cannot undo without inventing its contents")` (۴۴۸–۴۴۹ — همان رشته‌ای که rollback روی آن break می‌کند)؛ وگرنه copy2 برمی‌گرداند.

**`report(self) -> dict` — خط ۴۵۵**
- docstring: «What the build did to the disk, for the executor to print.»
- خروجی: {root، files: len، bytes: sum getsize، mutations، by_op: counts}. عوارض: IO خواندن اندازه‌ها.

### تابع سطح ماژول

**`_stamp() -> str` — خط ۴۷۱**
- `time.strftime("%Y-%m-%dT%H:%M:%S")` — مهر journal؛ **بدون timezone** (نکتهٔ بازبینی).

## ۶) پوشش ترتیبی فایل (هیچ بازه‌ای جا نیفتد)

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۲۹ | docstring معماری: چهار تعهد (confined/atomic/write-once/reversible) + چرایی journal دیسکی + بی‌API بودن | قرارداد کل ماژول |
| ۳۰–۳۸ | blank + future + importهای stdlib + `atomic_write` | ابزار |
| ۴۰–۴۲ | سربرگ «What a path is not allowed to be» | تفکیک |
| ۴۴–۵۴ | کامنت + `_RESERVED` + `_FORBIDDEN` | جدول ردِ مسیر |
| ۵۶–۶۱ | کامنت + `MAX_FILE_BYTES` + `MAX_FILES` + `JOURNAL_NAME` | سقف‌های ضدآسیب |
| ۶۴–۶۵ | `EditorError` | استثنای قراردادی |
| ۶۸–۱۰۳ | `_vet_relative` | دامپینگ مسیر نسبی (absolute/drive/.. /نویسه/نقطه-فاصلهٔ پایان/reserved/عمق>۲۴) |
| ۱۰۶–۱۱۵ | سربرگ Editor + کامنت + `BACKUP_KEEP=200` | پنجرهٔ undo |
| ۱۱۸–۱۳۸ | کلاس Editor + docstring + `__init__` | نمونه‌سازی و شروع journal |
| ۱۴۲–۱۷۱ | `_full` | دفاع symlink/prefix/state |
| ۱۷۵–۱۷۹ | `exists` | چک وجود با تحمل مسیر بد |
| ۱۸۱–۱۸۶ | `read` | خواندن صریح |
| ۱۸۸–۱۹۸ | `read_or_none` | خواندن ملایم برای EXTEND/dry-run |
| ۲۰۰–۲۰۹ | `files` | فهرست پروژه بدون state |
| ۲۱۳–۲۲۶ | `_load_journal` | بازیابی یا reset صادقانه |
| ۲۲۸–۲۳۷ | `_record` | ثبت جهش + نوشتن journal |
| ۲۳۹–۲۵۴ | `_prune_backups` | حذف بایت‌های خارج پنجره |
| ۲۵۶–۲۶۷ | `_back_up` | کپی بایت‌های قبلی |
| ۲۶۹–۲۷۳ | `journal` property | گزارش فقط-خواندنی |
| ۲۷۷–۲۸۶ | `_check_room` | سقف‌ها |
| ۲۸۸–۲۹۳ | `_put` | تک‌نقطهٔ نوشتن |
| ۲۹۵–۳۱۰ | `create` | write-once |
| ۳۱۲–۳۱۹ | `overwrite` | جایگزینی نام‌دار |
| ۳۲۱–۳۳۷ | `extend` | معنای ISA EXTEND |
| ۳۳۹–۳۴۶ | `delete` | حذف با backup |
| ۳۵۰–۳۷۷ | `undo` | برگشت newest-first + بازنویسی journal |
| ۳۷۹–۴۰۴ | `rollback` | برگشت کامل با توقف امن روی backup missing |
| ۴۰۸–۴۲۲ | `mark` | savepoint = واحد دستور/CHECKPOINT |
| ۴۲۴–۴۳۲ | `revert_to` | برگشت تا savepoint |
| ۴۳۴–۴۵۱ | `_reverse` | موتور برگشت (idempotent؛ خطای backup missing) |
| ۴۵۵–۴۶۸ | `report` | آمار برای executor |
| ۴۷۱–۴۷۶ | `_stamp` + blank | مهر زمانی |

## ۷) بازبینی سخت‌گیرانه

- **خط ۲۸۵ — کارایی O(N) در هر create:** `_check_room` برای هر فایل جدید `self.files()` (walk کامل) صدا می‌زند؛ در پروژهٔ نزدیک به MAX_FILES=2000، این ۲۰۰۰ walk کامل است — هزینهٔ O(N²) در buildهای بزرگ. تسک T7.10/C-phase2 «کش شمارندهٔ `_check_room`» را دقیقاً برای همین پیشنهاد داده بود. (ریسک کارایی شناخته‌شده)
- **خط ۴۷۲ — `_stamp` بدون timezone:** مهرهای journal بین UTC و ساعت محیط ابهام دارند؛ در دیباگ بین ماشین‌ها گمراه‌کننده. (بدهی جزئی)
- **خط ۳۹۳ — تشخیص backup-missing با تطبیق رشته:** `if "backup" in str(exc).lower() and "missing" in str(exc).lower()` — شکننده: هر EditorError دیگری که کلمهٔ backup/missing داشته باشد rollback را زودتر قطع می‌کند و هر تغییر متن خطا (خط ۴۴۸) این منطق را بی‌صدا می‌شکند. استثنای اختصاصی (مثل `BackupMissing`) درست‌تر بود. (بدهی طراحی خطا)
- **خط ۳۷۰ — `self._entries.remove(entry)`:** حذف برابری دیکشنری (نه index)؛ اگر دو entry دقیقاً برابر باشند (وقوع تقریباً ناممکن به‌خاطر at/backup)، remove اولین برابر را حذف می‌کند. عملاً بی‌خطر، ولی index-based امن‌تر بود.
- **خط ۲۶۵ — نام backup با شمارهٔ رکورد:** `{len(self._entries):04d}_{path…}` — اگر undo رکورد را حذف کند و عملیات بعدی با همان len رخ دهد، نام backup تکراری می‌شود و prune/restore ممکن است فایل اشتباهی را برگرداند: پس از undo(1) (len از N به N-1)، write بعدی دوباره `N_...` می‌سازد در حالی که backupهای `N_` قبلی... در undo رکورد حذف شده ولی فایل backupش هنوز موجود است تا در prune پاک شود → فایل backup با نام یکسان بازنویسی می‌شود که خودِ آن عملیاتِ undo پاکش نکرده. سناریوی: undo → create(همان path) → backup تازه با همان نام ولی محتوای متفاوت؛ undo بعدی نسخهٔ جدید را برمی‌گرداند (درست برای آن رکورد). چون رکورد قبلی حذف شده، restore کهنه مد نظر نیست — درست کار می‌کند ولی وابسته به ترتیب prune/undo است؛ لبهٔ ظریف. (نکتهٔ لبه‌ای)
- **خط ۱۰۱ — سقف عمق ۲۴ بدون قابل‌تنظیم بودن:** پروژه‌های node_modules-مانند تولیدی خودِ executor از این عمق عبور نمی‌کنند (خوب)، ولی hardcode است.
- **خط ۲۰۵ — فقط `.lazarus` ریشه‌ای حذف می‌شود:** شرط `d != ".lazarus"` در هر عمق اعمال می‌شود (dirs هر سطح) — یعنی `sub/.lazarus` هم فیلتر می‌شود؛ رفتار شاید ناخواسته اگر پروژهٔ کاربر خودش `.lazarus` داشته باشد (نادر). (نکتهٔ رفتاری)
- **کد مرده / TODO / FIXME:** یافت نشد؛ امنیت: ردِ symlink کامپوننت‌به‌کامپوننت + رد مسیر state + write-once، سه لایهٔ دفاعی واقعی‌اند؛ تنها نکته: `_vet_relative` پسوند «نقطه/فاصلهٔ پایان» را می‌گیرد (خط ۹۶) که درست است، و `_FORBIDDEN` نویسه‌های یونیکد خاص (RTL overrides، zero-width) را نمی‌گیرد — خطر ساخت فایل‌های گیج‌کننده در UI ولی نه حملهٔ مسیر. (ریسک کم)
- **سازگاری با سیستم:** `modules/toolchain.py` و repair و live_edit همه از همین Editor می‌گذرند (ادعای docstring «the storage layer the executor is built on»)؛ تست `tests/test_editor.py` رفتارها را قفل می‌کند و T7.10 فاز ۲ سرنوشت undo/rollback/mark را تصمیم گرفت.

### به‌روزرسانی بازبینی — بسته‌شدن EDT-PATH-002 (PR #32)

یافتهٔ TOCTOU دفتر ممیزی (بازتولید رسمی: تعویض `root/backend` با symlink خارجی میان `_full()` و `_put()` → `OUTSIDE_WRITTEN`) با **PR #32** بسته شد؛ فایل از ۴۷۶ به ۶۷۵ خط رسید. معماری تازهٔ confinement برای بازبینی بعدی:

- لایهٔ تازه پس از `_full()`: `_open_parent` (زنجیرهٔ کامپوننت‌ها زیر `O_NOFOLLOW|O_DIRECTORY` با mkdir(dir_fd) برای میانه‌های غایب) → fd والدِ پین‌شده + نام مؤلفهٔ آخر؛ هر لینک ELOOP می‌دهد و همان پیام ردِ preflight را می‌گیرد.
- `_write_confined`: temp با `O_CREAT|O_EXCL|O_NOFOLLOW` روی همان dir_fd در 0600 (همان mode که mkstemp قبلی می‌ساخت) و commit با `os.replace(src_dir_fd, dst_dir_fd)` — rename خودِ entry را عوض می‌کند و هرگز symlink مقصد را دنبال نمی‌کند؛ پس swap پس از preflight فقط می‌تواند byteها را در همان دایرکتوری vetted بنشاند.
- تصمیم‌های وجود (create رد موجود، extend نیاز به موجود) زیر همان fd گرفته می‌شوند؛ `read/exists/delete/_reverse` (بازگردانی undo/rollback) از همان مسیر پین‌شده می‌روند؛ backup خواندن هم از fd.
- فالبک non-POSIX (بدون O_NOFOLLOW/O_DIRECTORY): مسیر تاریخی preflight-only، به‌صورت صریح محدودیت پلتفرم ثبت شده.
- رگرسیون: `tests/test_editor_confinement.py` — replay تعویض والد برای create/overwrite/extend، دو سناریوی delete (پیش از open → رد؛ پس از open → چسبیدن به fd)، لینک مؤلفهٔ آخر، undo از مسیر پین‌شده. تست crash قدیمی (`test_a_failed_write_leaves_the_previous_bytes_whole`) به نقطهٔ commit تازه (`_write_confined`) و فالبک قدیمی هک شد.
- باقی‌ماندهٔ مرتبط: نوشتن journal/backup (زیر `.lazarus/`) هنوز text-path است (محتوا رد ممیزی است نه byteهای مدل) — hardening بعدی، نه بخش این یافته.

## ۸) اتصال‌ها

- **چه فایل‌هایی این را import می‌کنند:** Grep در `src/` و `tests/` برای `from .editor import`/`from lazarus.engine.editor`/`Editor(`: `src/lazarus/modules/toolchain.py` (ساخت Editor هر build)، `src/lazarus/engine/compiler_runner.py`/`assembler` مسیر dry-run (read_or_none برای EXTEND)، `src/lazarus/modules/repair.py` (overwrite/extend در repair)، `src/lazarus/modules/live_edit.py` (پچ‌های ویرایش زنده)، `tests/test_editor.py` (۳۰۷ خط — قفل کامل رفتارها) و بخش‌هایی از `tests/test_runtime_repair.py`.
- **این فایل چه چیزهایی را فراخوانی می‌کند:** `lib.atomic_write` (نوشتن اتمیک journal/فایل)؛ stdlib (os/shutil/json/time). به هیچ ماژول prompt/API وابسته نیست — همان تعهد «fully testable offline».

## بسته‌شدن EDT-JRN-003 (PR #63)

`_load_journal` شکل را سخت می‌گیرد (`_journal_is_trustworthy`: dict با root و entries لیستی از dictهای دارای op/path رشته‌ای) و root را با realpath دو طرف مقایسه می‌کند؛ هر عدم‌اطمینان → قرنطینه `editor_journal.json.rejected-<stamp>` و reset با note علت — ژورنال بیگانه هرگز در برابر این درخت replay نمی‌شود (repro ممیزی: حذف victim.txt مشروع). پروب‌ها: `tests/test_edt_jrn_003_root.py` (۷ پروب).

## بسته‌شدن EDT-SCALE-005 (PR #66)

`JOURNAL_MAX_ENTRIES = 2 × BACKUP_KEEP`: سقف entries ژورنال (قدیمی‌ها اول بیرون — بکاپ‌هایشان قبلاً prune شده)، offset یکنوا `_journal_offset` که mark()/revert_to() را مطلق نگه می‌دارد، فایل بازنویسی‌شده در هر record کران‌دار (~۴۰۰ entry) — I/O تجمعی دیگر با طول بیلد بی‌حد نیست. فیلد `offset` در schema ژورنال افزوده شد (باز یکتاساز EDT-JRN-003 آن را می‌پذیرد؛ ژورنال قدیمی بدون offset هم معتبر است). پروب‌ها: `tests/test_edt_scale_005_journal_cap.py` (۵ پروب).

## بسته‌شدن EDT-JRN-007 (PR #68)

JSON معتبر با root type غلط دیگر recovery را نمی‌بندد: دروازهٔ type/schema که ممیزی خواسته بود (`isinstance(data, dict)`، root رشته‌ای مقایسه‌شده با realpath، entries لیستی از dictهای دارای op/path رشته‌ای) با لودر EDT-JRN-003 (`_journal_is_trustworthy`) پیاده شده بود و این PR قرارداد کامل را با پروب‌های اختصاصی همان اشکالِ نام‌بردهٔ ممیزی قفل کرد: `[]`، `{}`، `{"entries": "x"}` و entries غیر-dict هرکدام → بدون کرش، قرنطینه + مارکر `journal_reset` با note، و ویرایشگر پس از recovery همچنان کار می‌کند (create/overwrite/undo). پروب‌ها: `tests/test_edt_jrn_007_root_type.py` (۵ پروب).
