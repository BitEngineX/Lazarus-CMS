# مستند کامل فایل `docs/reviews/zone-1.md`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · تاریخ 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `docs/reviews/zone-1.md` |
| تعداد خطوط | ۱۰۰ (wc: ۱۰۱ با خط پایانی) |
| نوع فایل | Markdown — گزارش بازبینی ناحیهٔ ۱ |
| جایگاه در پکیج | گزارش رسمی ایجنت A (ناحیهٔ زبان: ISA→کامپایلر→اسمبلر)؛ یکی از ۷ ورودی نگاشت یافته→تسک در TASKS.md (پیوست الف-۱) |
| خلاصهٔ یک‌خطی | «ناحیهٔ ۱ سالم‌ترین ناحیهٔ پروژه است»: C1=0، C2=5، C3=11؛ سرشماری ۲۷/۲۷ opcode زنده؛ دو دروغ ساختاری (گیت usecase تئاتر، نقش‌های هاردکد Flask/React)؛ افسانهٔ «۸۱ دستور» |

## ۲) جایگاه در معماری

این گزارش خروجی پروتکل ۵ گذری روی شش فایل ناحیهٔ ۱ (`isa.py` ۵۷۱، `compiler_engine.py` ۱۸۶۷، `compiler_runner.py` ۳۳۳، `assembler.py` ۱۱۶۳، `lib.py` ۵۱۷، `paths.py` ۷۷ — خط ۸۹) است و شاهد بین‌ناحیه‌ایِ executor را هم می‌گیرد. سرنوشت یافته‌هایش در پیوست الف-۱ِ TASKS.md به تسک‌های T4.4/T7.5/T7.4/T5.7/T4.5/T6.1/T6.3/T6.4/T7.3/T7.6/T7.7 نگاشت شد؛ چند مورد بعداً فیکس واقعی شدند: determinism program.json (T7.5 → PR #37)، قرارداد ISA (T7.6 → PR #41)، DEFAULT_URL (T5.7 هنوز باز). گزارش برای پایپ‌لاین chat→Proposal→Blueprint→ISA→ASM حکم «تأیید سلامت زبان + فهرست قراردادهای دروغ» دارد؛ باگ زمان‌بندی (runtime) یا executor را پوشش نمی‌دهد (خارج ناحیه‌اش).

## ۳) وابستگی‌ها (import ها)

Markdown؛ ارجاع‌های مفهومی:

| منبع ارجاع‌شده | نوع | برای چه |
|---|---|---|
| `main @ 9203894` | مرجع commit (خط ۳) | لحظهٔ خوانش — قدیمی‌تر از commit فعلی 00c699e |
| برنچ `review/zone1-A` | محل گزارش (خط ۳) | قرارداد briefing |
| فایل‌های ناحیه: isa/compiler_engine/compiler_runner/assembler/lib/paths (با شمار خط) | موضوع (خط ۸۹) | ۶/۶ خواندهٔ کامل |
| `profiles/flask_react_sqlite.py` و `modules/executor.py` | شاهد بیرونی (خط ۸۹) | فقط BOOTSTRAP/API پرمصرف و مسیر dispatch |
| `scripts/census_zone1.py` | ابزار موقت (خط ۴۱) | سرشماری opcode — «کامیت نشد» |
| `validate_program`، `OPCODES`، `REQUIRED_FIELDS`، `CHECKS`، `SECTIONS` | نمادهای کد مورد استناد | قراردادها |
| `docs/UITemplates`، `web/templates/`، `skills.md` | ارجاع سؤال ۳ (خط ۹۸) | «تئاترِ ۸۱ دستور باید از UI هم پاک شود» |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

ثابت‌های فرایندی/آماری سند (جدول ثابت‌های جادویی کد در §ثابت‌ها آمده و در بخش ۵ منتقل شده):

| نام | نوع | مقدار | نقش و اثر |
|---|---|---|---|
| نتیجهٔ ناحیه | شمارش | C1=0، C2=5، C3=11 (خط ۹۲) | جمع‌بندی سلامت |
| عمق‌های سرشماری | لیست | standard/quick/demo (خطوط ۴۴-۴۷) | مبنای نقشهٔ opcode |
| نتیجهٔ سرشماری | اعداد | standard: ۸۴ instruction، ۲۷/۲۷ opcode؛ quick: ۴۷، ۱۸/۲۷؛ demo: ۵۴، ۲۱/۲۷ | «هیچ opcode مردهٔ ایستا وجود ندارد» |
| مقدار ROM مرجع | عدد | ۸۴ instruction (نه ۸۱) | رد افسانهٔ ۸۱ |
| ۷ ادعای اجرا-راستی‌آزمایی‌شده | لیست | خط ۹۱ (جزئیات در بخش ۵) | اثبات مدرک‌محوری |
| ارجاع برنچ/کامیت | رشته | review/zone1-A @ main 9203894 | نسخه‌بندی گزارش |

## ۵) فهرست کامل بخش‌های سند + خلاصهٔ وفادار هر بخش (هر یافته منتقل شود)

### هدر + خلاصهٔ اجرایی (خطوط ۱-۱۶)
«ایجنت: A • برنچ: review/zone1-A • مرجع: main @ 9203894». خلاصه: «ناحیهٔ ۱ سالم‌ترین ناحیهٔ پروژه است. سه‌گانهٔ isa/compiler/assembler روی هر سه عمق کامپایل بدون هیچ تخلف ISA اجرا می‌شود (validate_program سبز)، هر ۲۷ opcode نقطهٔ emit دارند و صفر opcode ایستاده‌مرده وجود دارد، و زمان‌بندی کامپایل واقعاً قطعی است (دو کامپایل پشت‌سرهم، حذفِ دو timestamp → بایت‌به‌بایت یکسان). اما ۵ ناهماهنگی قراردادی C2 پیدا شد که مهم‌ترینشان دو دروغِ ساختاری است: گیت usecase_executable از مدل می‌خواهد پوشش use-case را تأیید کند در حالی که هیچ use-cas ه‌ای هرگز به پرامپت هیچ دستوری نمی‌رسد، و نقش‌های سیستم در اسمبلر به‌جای پروفایل، هاردکد Flask/React هستند. هیچ C1 در این ناحیه نیست — زبان نمی‌شکند؛ زبان بیشتر از نیاز فعلی ادعا می‌کند. افسانهٔ "۸۱ دستور" نیز ریشه‌اش همین‌جاست: داک‌استرینگ assembler عدد ۸۱ را به‌عنوان ثابت روایت می‌کند، در حالی که تعداد instructions به هر blueپرینت وابسته است (روی ROM مرجع: ۸۴)».

### جدول یافته‌ها (خطوط ۱۸-۳۷) — ۱۶ ردیف
- **C2 compiler_engine.py:170-171** — `rom:usecase.*` ساخته می‌شود اما «هیچ دستوری آن را نمی‌خواند» (سرشماری هر ۳ عمق: 0 read؛ assembler هم renderer ندارد — assembler.py:509-529)؛ گیت `usecase_executable` (isa.py:260-261) «بدون دیدن use-cases نتیجه می‌دهد → تئاتر»؛ پیشنهاد: وصل کردن reads گیت release یا حذف گیت از CHECKS.
- **C2 compiler_engine.py:8-10 vs :1767/:1792** — ادعای «byte-identical» در داک اما `compiled_at`/`checked_at` با زمان محلی نوشته می‌شوند (تست اجرایی: ماسک دو timestamp → خروجی بایت‌یکسان)؛ پیشنهاد: حذف/سایدکار.
- **C2 assembler.py:891-900** — `_ROLES` هاردکد Flask/React per-section در برابر قرارداد «پروفایل، استک را تعیین می‌کند» (compiler_engine.py:1750-1754)؛ «پروفایل دوم عملاً غیرممکن»؛ پیشنهاد: ROLE به پروفایل مثل RULES.
- **C2 lib.py:30-31** — `DEFAULT_URL = "https://opencode.ai/zen/v1/chat/completions"` + مدل هاردکد؛ «طرح محصول کاربر بی‌سروصدا به یک gateway ثالث می‌رود»؛ پیشنهاد: fail-closed با AIError؛ URL فقط env/ادمین.
- **C2 compiler_engine.py:809-816** — `_screen_endpoints`: callهای نامتطبیق «بی‌صدا» حذف؛ «مدل مسیر را حدس می‌زند → ۴۰۴؛ تیم ردی از حذف ندارد»؛ پیشنهاد: notes.gap + متن خام call در پرامپت.
- **C3 assembler.py:4 و :91** — «The compiler produces 81 instructions» ثابت روایت شده (ROM: ۸۴)؛ منشأ افسانهٔ ۸۱؛ پیشنهاد: «one instruction per API call».
- **C3 paths.py:60-61** — کامنت «compiler_engine._atomic_write» غلط (چنین تابعی در آنجا نیست؛ import از proposal_engine — compiler_engine.py:62)؛ «سندِ نادرست مرز مالکیت نوشتن».
- **C3 compiler_runner.py:69** — ترتیب sections دوباره هاردکد به‌جای import از `isa.SECTIONS`.
- **C3 compiler_runner.py:241-242 + compiler_engine.py:1795-1798** — help `--lenient` گمراه‌کننده («خطای validate_program بی‌قید CompileError می‌دهد؛ lenient فقط پس‌زدن blueپرینت خراب را شل می‌کند»).
- **C3 assembler.py:686-687 و :829-830** — `_declaration` برای EMIT_UTIL/SEED/ROUTER/TEST/INIT_* رندر اختصاصی ندارد → فقط describe یک‌خطی؛ پیشنهاد: رندر امضا مثل EMIT_SERVICE.
- **C3 compiler_engine.py:349-361** — `_ITEM_COST` ۱۱ جفت عدد جادویی؛ فقط EMIT_ADMIN_PAGE توجیه دارد؛ مبنای split بودجهٔ توکن.
- **C3 compiler_engine.py:1793** — `issues: problems[:200]` سقف دلخواه؛ «مشکلات ۲۰۱+ گم می‌شوند»؛ پیشنهاد: شمار کل + truncated:true.
- **C3 assembler.py:1012-1016** — شاخهٔ `fs:` در حلقهٔ sections مرده (rg صفر؛ EXTEND مستقیم از artifacts می‌خواند :1034).
- **C3 isa.py:280 + compiler_engine.py:1661** — `est_tokens` emit می‌شود ولی در REQUIRED_FIELDS نیست و validate نمی‌شود.
- **C3 compiler_engine.py:819-822 و assembler.py:593-600** — هیوریستیک‌های substring نام‌محور (`_is_admin`، listish/filterish/formish)؛ «LoginFormList و "admin guide" نتایج عجیب می‌دهند»؛ پیشنهاد: ثبت تصمیم در operands.
- **C3 compiler_engine.py:1713-1714** — `_REACT` (۴ فایل) کپی دستی INIT_FRONTEND پروفایل؛ «تغییر پروفایل → demo mode بی‌صدا فایلِ نیازمند npm نگه می‌دارد»؛ پیشنهاد: مشتق از profile.BOOTSTRAP.

### «نقشهٔ واقعی opcode (سرشماری اجرایی — مأموریت ۱)» (خطوط ۳۹-۵۲)
روش: «compile_blueprint روی ROM مرجع در هر ۳ عمق اجرا شد (اسکریپت موقت scripts/census_zone1.py — کامیت نشد؛ روش: شمارش op روی instructions نهایی + تفاضل با جدول OPCODES)». جدول: standard ۸۴/۲۷، quick ۴۷/۱۸ (هرگز: EMIT_ADMIN_PAGE، EMIT_ADMIN_SHELL، EMIT_API_CLIENT، EMIT_COMPONENT، EMIT_PAGE، EMIT_ROUTER، EMIT_TOKENS، EMIT_UI_CONTRACT، INIT_FRONTEND)، demo ۵۴/۲۱ (هرگز: EMIT_ADMIN_PAGE، EMIT_ADMIN_SHELL، EMIT_API_CLIENT، EMIT_COMPONENT، EMIT_ROUTER، INIT_FRONTEND). چهار نتیجه: «هیچ opcode مردهٔ ایستا»؛ «هرگز emit نشدن در quick/demo تصمیم معماری است، نه مرگی در زبان»؛ «executor opcode-agnostic است؛ فقط CHECKPOINT/EXTEND/VERIFY را خاص پردازش می‌کند (executor.py:483، :585) → افزودن opcode جدید به executor نیازی ندارد، فقط به assembler/renderer»؛ «تعداد instructions روی ROM مرجع: ۸۴ (نه ۸۱)».

### «جدول قرارداد سه‌گانه (مأموریت ۲)» (خطوط ۵۴-۶۷)
هشت ردیف قرارداد: effect=file→دقیقاً یک fs: write ✅ (validate روی ۳ عمق سبز)؛ barrier→فقط ram:checkpoint.{section} ✅ (compiler_engine.py:1278-1287 با isa.py:363-365)؛ UI opcodeها باید const:tokens+ui_contract بخوانند ✅ (standard/demo؛ :851/:925/:1005/:1063/:964)؛ «memory به writes فقط در _finish ادغام می‌شود ⚠️ تنگاتنگ» (:1626 — «هر مسیر جدیدی که از _finish رد نشود، check_order را می‌شکند»)؛ est_tokens ⚠️ خارج قرارداد؛ rom:usecase ❌ یک‌طرفه؛ نقش system prompt ❌ خارج از پروفایل؛ EXTEND: همان فایل والد/آدرس بعد از والد ✅ (isa.py:506-511 با _split/compiler_engine.py:1601).

### «ثابت‌های جادویی (مأموریت ۳)» (خطوط ۶۹-۷۹)
جدول ۷ ثابت: SPLIT_THRESHOLD=2000 (isa.py:231، «بدون منبع؛ مبنای مدلِ کدام است؟»)؛ MAX_PARTS=4 (compiler_engine.py:74-76، توجیه ✅)؛ کف estimate=200 (:341، ❌)؛ _ITEM_COST ۱۱جفت (:349-361، فقط ADMIN_PAGE)؛ MAX_RETRIES/TIMEOUT/MAX_OUTPUT_TOKENS = 4/180s/16000 (lib.py:181-188، env-تغییرپذیر ✅)؛ سقف issues=200 (:1793، ❌)؛ backoff سقف sleep 20s/60s (lib.py:275، :301-303، «متن دارد، عدد بی‌منبع»).

### «پیشنهاد ساده‌سازی MVP (سه پیشنهاد)» (خطوط ۸۱-۸۵)
(۱) «صادق‌کردن دو دروغ قراردادی با یک PR کوچک (timestampها + نقش‌ها): حذف compiled_at/checked_at از program.json و انتقال _ROLES به پروفایل. هزینه: کم (۲ فایل، ~۳۰ خط + تست). فایده: determinism واقعی، diff کاربردی، مسیر پروفایل دوم باز می‌شود»؛ (۲) «تکلیف گیت usecase — نه وسط راه: یا داده (reads + renderer) یا حذف. "تئاتر تأیید است و اعتبار بقیهٔ گیت‌ها را هم زیر سؤال می‌برد"»؛ (۳) «ادغام رشتهٔ admin در EMIT_PAGE (operand kind:"admin"): دو opcode کم، دو split-plan یکی، check_protection ساده‌تر، مسیر دوقلوی _select_admin/_select_frontend به یک فیلتر. هزینه متوسط؛ رفتار unchanged».

### «آمار خوانش» (خطوط ۸۷-۹۲)
«ماژول‌های ناحیه: ۶/۶ خواندهٔ کامل (isa 571، compiler_engine 1867، compiler_runner 333، assembler 1163، lib 517، paths 77) + ۲ شاهد بیرونی»؛ «گذرها: نمای ماژول + تابع‌به‌تابع برای هر ۶ فایل؛ خط‌به‌خط روی مسیرهای حساس: _finish، _split، _add_gates، _prune_reads، check_protection، assemble، ask_ai»؛ «ادعاهای راستی‌آزمایی‌شده با اجرا: ۷ (سرشماری ۳ عمق، determinism دوبار-compile، صفرِ خوانندهٔ rom:usecase، مرده‌بودن شاخهٔ fs:، زنده‌بودن extract_json_array در test_runner، نبودِ _atomic_write در compiler_engine، opcode-agnostic بودن executor)»؛ «یافته‌ها: C1=0، C2=5، C3=11».

### «سؤال‌های باز برای جلسهٔ تیم» (خطوط ۹۴-۱۰۰)
پنج سؤال: (۱) «آیا پروفایل دوم قرار است ساخته شود؟ سرنوشت C2 نقش‌ها و C3 _REACT وابسته است»؛ (۲) «گیت usecase_executable: داده یا حذف؟ (اگر use-cases در proposal واقعاً تولید می‌شوند، داده‌دادن ارزان است)»؛ (۳) «عدد ۸۱ در docs/UITemplates هم هست؟ (ایجنت D در web/templates/ و skills.md چک کند)»؛ (۴) «SPLIT_THRESHOLD=2000 برای کدام مدل کالیبره شده؟ env-پذیر شود؟»؛ (۵) «پیش‌فرض endpoint در lib.py (opencode.ai) عمدی بوده یا باقی‌ماندهٔ نسخهٔ standalone؟ تصمیم fail-closed با مالک است».

## ۶) پوشش ترتیبی فایل (هیچ بازه‌ای جا نیفتد)

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱-۳ | هدر ایجنت/برنچ/commit مرجع | نسخه‌بندی گزارش |
| ۵-۱۶ | خلاصهٔ اجرایی | وضعیت ناحیه + دو دروغ ساختاری |
| ۱۸-۳۷ | جدول ۱۶ یافته (۵ C2 + ۱۱ C3) | محتوای اصلی |
| ۳۹-۵۲ | سرشماری opcode سه عمق + ۴ نتیجه | مأموریت ۱ briefing |
| ۵۴-۶۷ | جدول قرارداد سه‌گانه (۸ ردیف) | مأموریت ۲ |
| ۶۹-۷۹ | جدول ثابت‌های جادویی (۷ مورد) | مأموریت ۳ |
| ۸۱-۸۵ | سه پیشنهاد MVP | خروجی تصمیم |
| ۸۷-۹۲ | آمار خوانش + شمارش نتیجه | DoD گزارش |
| ۹۴-۱۰۰ | پنج سؤال باز | مواد جلسه |

## ۷) بازبینی سخت‌گیرانه

- **خطوط ۱۵-۱۶ — خطای تایپی «blueپرینت»:** ترکیب «blue» + «پرینت» (C3). همین واژه در خط ۳۰ هم تکرار شده.
- **خط ۹۱ — ادعای «زنده‌بودن extract_json_array در test_runner» به‌عنوان ادعای راستی‌آزمایی‌شده:** این آیتم به ناحیهٔ ۲ (blueprint) مربوط است نه ناحیهٔ ۱؛ به‌عنوان «شاهد بین‌ناحیه‌ای» ذکر شده ولی در فهرست ۷ ادعای اجرایی آمیخته با یافته‌های ناحیهٔ ۱ شده — طبقه‌بندی خفیف (C3).
- **خط ۴۱ — اسکریپت census «کامیت نشد»:** طبق briefing درست است (کامیت اسکریپت ممنوع)، ولی همین باعث شد سرشماری غیرقابل تکرار در CI باشد؛ بعداً T6.3 «سرشماری zone-1» را به‌عنوان مرجع عددی (standard=۸۴/۲۷، quick=۴۷/۱۸) در docstringها به‌کار برد — یعنی عدد بدون ابزار مانا منتقل شد (ریسک ردگیری، C3).
- **خط ۷۷ — MAX_RETRIES/TIMEOUT «env-تغییرپذیر ✅»:** در commit فعلی سری 5.13.3 این مقادیر هنوز در lib.py هستند ولی «env-پذیری» دقیقِ تک‌تک‌شان از خود این گزارش قابل تأیید نیست (نیاز به lib.py فعلی؛ در md این فایل جداگانه بررسی می‌شود). گزارش بدون تفکیک چراغ‌های «توجیه‌دار/بی‌منبع» انتهای مسیر را باز می‌گذارد (ظاهری).
- **ناسازگاری با وضعیت فعلی:** یافته C2 timestamp (Z1-2) بعداً با T7.5 (PR #37) فیکس شد — گزارش خودش را به‌روز نمی‌کند و وضعیت فیکس‌ها در TASKS.md است (طبیعی برای گزارش نقطه‌ای؛ نکتهٔ خواننده).
- سایر موارد: یافت نشد — گزارش از نظر سازگاری درونی و ارجاع‌دهی قوی است.

## ۸) اتصال‌ها

- **چه چیزهایی به آن ارجاع می‌دهند:** `docs/TASKS.md` (پیوست الف-۱: ۱۶ یافتهٔ Z1-1..Z1-15 + MVP)؛ `crosscheck-A.md` (آمار zone-1 در §۱؛ «Aِ ناحیهٔ ۱ قبلاً تأیید کرده بود» در اجماع ۵)؛ REVIEW_PLAN (ناحیهٔ ۱ تعریف این گزارش است). در `src/`/`tests/` ارجاعی نیست.
- **چه چیزهایی را ارجاع می‌دهد:** isa.py (231، 260-261، 280، 363-365، 506-511، SECTIONS، CHECKS، REQUIRED_FIELDS)، compiler_engine.py (8-10، 62، 74-76، 170-171، 341، 349-361، 809-822، 851، 925، 964، 1005، 1063، 1278-1287، 1601، 1626، 1661، 1703-1732، 1750-1754، 1767، 1792-1798)، assembler.py (4، 91، 509-529، 593-600، 686-687، 829-830، 891-900، 1012-1016، 1034)، compiler_runner.py (69، 241-242)، lib.py (30-31، 181-188، 275، 301-303)، paths.py (60-61)، executor.py (483، 585)، profiles/flask_react_sqlite.py (BOOTSTRAP)، validate_program/OPCODES، scripts/census_zone1.py، docs/UITemplates، web/templates/، skills.md.
- **سرنوشت:** Z1-2 → T7.5 ✅ (PR #37)؛ Z1-14 → T7.6 ✅ (PR #41)؛ Z1-8 → T7.3 ✅؛ Z1-6/جاگذاری عدد → T6.3 ✅؛ Z1-4 (DEFAULT_URL) → T5.7 هنوز باز؛ Z1-1 → T4.4 باز؛ Z1-3/Z1-16 → T7.4 باز.
