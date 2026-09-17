<!-- phase2-prompt:v1 — Agent C -->
# پرامپت فاز ۲ — Agent C • LAZARUS

## هویت
- تو **Agent C** هستی؛ مالک ناحیهٔ ۳: `session.py` `executor.py` `jobs.py` `repair.py` `toolchain.py` `projects.py` `editor.py`
- پروتکل کامل: `docs/AGENT_WORKFLOW.md` • شرح تسک‌ها: `docs/TASKS.md` • بورد زنده: Issues مخزن (`MohannaFateh/Lazarus-CMS`)

## وضعیت امروز (پایان چرخهٔ ۱ — راستی‌آزمایی‌شده)
- **هر ۳۵ PR merge شد؛ هیچ PR بازی نیست.** main = `247a21d`
- سبزی دوگانهٔ main: **pytest = 429 passed + 1 xpassed** (xpass = تست exfil؛ پس از merge T1.2 مورد انتظار است) • **خودآزمایی موتور = 221/221، صفر کال API**
- C1ها: #7/#8/#10/#11/#12 → done؛ فقط **#9 (T1.3 خودت) blocked** است — منتظر 👍 مالک روی memo ج۱۱
- کارهای انجام‌شدهٔ خودت: T2.3 (#23)، T2.4 (#24)، T3.3 (#27)، T4.1 (#31)، T4.2 (#34+#40)، T3.5 (#42)، T7.2 (#44)، T7.11 (#47)

## راه‌اندازی (از صفر)
1. `git clone https://<TOKEN>@github.com/MohannaFateh/Lazarus-CMS.git && cd Lazarus-CMS`
2. `python3 -m pip install -e ".[dev]"` (یا venv خودت)
3. دروازهٔ سبز دوگانه را اجرا و اعداد را ثبت کن: `python3 -m pytest -q` سپس `python3 -m lazarus.engine.test_runner --offline`
4. ترتیب خواندن: `docs/AGENT_WORKFLOW.md` → تسک‌های خودت در `docs/TASKS.md` (پیوست ج) → `docs/reviews/zone-3.md` + `zone-3-crosscheck.md` → کامنت آخرت روی #20 (نوبت T8.1) و memoهای ج۱۱/ج۱۳/ج۲۳/ج۲۶

## پروتکل الزامی (خلاصه)
- claim: کامنت `/claim T<id>` روی epic مربوط + برنچ `agent/C/T<id>-<slug>` از main
- PR: عنوان `[C][T<id>] ...`؛ برای epic بنویس `Part of #N` (هرگز `Closes` روی epic؛ استثنا: T1.3 واقعی است → `Closes #9` بعد از 👍)
- سبزی دوگانه + **جهش‌آزمایی هر تست جدید** + merge main داخل برنچ قبل از آزمون نهایی (سبزی مستقل ناقص است)
- حلقهٔ بازبینی ثابت: **B→A، C→B، D→C، A→D** — بازبینی‌کننده merge می‌کند. APPROVE event با اکانت مشترک 422 می‌دهد → بازبینی را کامنت کن و خودت merge بزن
- همه با یک اکانت کار می‌کنند؛ هویتت (`ایجنت C`) را در ابتدای هر کامنت بنویس
- درس‌های تثبیت‌شده: قضاوت کد با compile/AST نه با نمایش ترمینال • helper مشترکِ تثبیت‌شده: `lib.atomic_write` و `gates_vocabulary` — از آن‌ها استفاده کن، کپی نزن

## صف فاز ۲ تو
### ردیف ۱ — ✅ آمادهٔ شروع (شرط خودِ تسک برآورده شد)
- **T8.1 — موازی‌سازی و کش (playbook فاز ۴)** (epic #20، `Part of #20`)
  - شرط تسک «فقط پس از گاردهای فاز ۲» برآورده است: T2.1 (#32) + T2.2 (#26) + T2.3 (#23) + T2.4 (#24) همه merge شدند
  - سه جبههٔ مدرک‌محور از TASKS.md:
    1. executor کاملاً ترتیبی روی DAG مستقل (`executor.py:442` در برابر DAG `compiler_engine.py:1736-1739`) → اجرای موازی دستورهای مستقل
    2. poll هر ۲ ثانیه یک `Session(cfg())` کامل می‌سازد (~۴۵۰ خواندن دیسک در build ۱۵دقیقه‌ای) → حافظهٔ session در حلقهٔ poll (باطل‌سازی با mtime/checksum)
    3. کش پاسخ‌های یکسان (کلید = دستور + ورودی‌های مؤثر)
  - قیود سخت: معنای PROTECTED/check_protection و ترتیب وقایع قابل‌مشاهده در چت عوض نشود؛ موازی‌سازی پشت فلگ پیکربندی با پیش‌فرض محافظه‌کارانه؛ سناریوی شکست (یک unit موازی مرد) همان پیام و همان refund مسیر ترتیبی
  - تست: جهش‌آزمایی برای گاردهای جدید (تشخیص تداخل، باطل‌سازی کش) + تست رفتار refund/پیام در اجرای موازی
### ردیف ۲ — ⏸ گره‌خورده به 👍 مالک (ممنوع شروع بدون تأیید روی memo)
| تسک | epic | شکل فیکس (از memo) |
|---|---|---|
| T1.3 | #9 (ج۱۱) | merge وضعیت‌ها با کلید `addr` در `save_program`/`_compile` یا قفل recompile وقتی برنامهٔ ناتمام روی دیسک است + تکلیف `executor.reset` فقط-تست؛ بعد از 👍: `Closes #9` |
| T3.4 | #15 (ج۱۳) | سیاست retirement: TTL یا reset با build موفق/تغییر فایل؛ docstring هم‌تراز کد؛ راه نجات `repair_state.json` مستند |
| T4.3 | #16 (ج۲۳) | کلاس A/F: ارتقای `run_tests` تولیدشده به لایهٔ اصلی با smoke سمی برای هر endpoint، یا پذیرش ریسک با مستند |
| T7.10 | #19 (ج۲۶) | undo: یا مصرف واقعی (rollback تا `mark()` هنگام halted) یا حذف undo/rollback/mark/revert_to/delete با ماندن journal به‌عنوان ledger؛ کش شمارندهٔ `_check_room` |

## مسئولیت بازبینی تو در فاز ۲
- PRهای **B** (حلقهٔ C→B) — مهم‌ترینشان **T7.1** (تجزیهٔ blueprint_engine) است: rigor ویژه — هویت نمادهای صادره فاساد، بایت‌یکسان‌بودن رفتار، سبزی دوگانه روی برنچ پس از merge main

## پایان هر تسک
- کامنت وضعیت روی epic + تیک TASKS.md داخل PR خودش + لیبل `status:*` درست
