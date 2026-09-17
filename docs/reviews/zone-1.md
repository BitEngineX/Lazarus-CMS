# بازبینی ناحیهٔ ۱ — زبان لازاروس (ISA → کامپایلر → اسمبلر)

ایجنت: **A** • برنچ: `review/zone1-A` • مرجع: `main` @ `9203894`

## خلاصهٔ اجرایی

ناحیهٔ ۱ سالم‌ترین ناحیهٔ پروژه است. سه‌گانهٔ isa/compiler/assembler روی هر سه عمق کامپایل
بدون هیچ تخلف ISA اجرا می‌شود (`validate_program` سبز)، هر ۲۷ opcode نقطهٔ emit دارند و
صفر opcode ایستاده‌مرده وجود دارد، و زمان‌بندی کامپایل واقعاً قطعی است (دو کامپایل پشت‌سرهم،
حذفِ دو timestamp → بایت‌به‌بایت یکسان). اما ۵ ناهماهنگی قراردادی **C2** پیدا شد که مهم‌ترینشان
دو دروغِ ساختاری است: گیت `usecase_executable` از مدل می‌خواهد پوشش use-case را تأیید کند
در حالی که **هیچ use-cas ه‌ای هرگز به پرامپت هیچ دستوری نمی‌رسد**، و نقش‌های سیستم در
اسمبلر به‌جای پروفایل، هاردکد Flask/React هستند. هیچ **C1** در این ناحیه نیست — زبان نمی‌شکند؛
زبان بیشتر از نیاز فعلی ادعا می‌کند. افسانهٔ «۸۱ دستور» نیز ریشه‌اش همین‌جاست: داک‌استرینگ
assembler عدد ۸۱ را به‌عنوان ثابت روایت می‌کند، در حالی که تعداد instructions به هر blueپرینت
وابسته است (روی ROM مرجع: ۸۴).

## یافته‌ها

| شدت | فایل:خط | یافته | چرا مهم است | پیشنهاد |
|------|---------|-------|--------------|----------|
| C2 | compiler_engine.py:170-171 | `rom:usecase.*` در symbol table ساخته می‌شود اما **هیچ دستوری آن را نمی‌خواند** (سرشماری هر ۳ عمق: 0 read؛ assembler هم renderer برای usecase ندارد — assembler.py:509-529) | گیت `usecase_executable` (isa.py:260-261) به مدل می‌گوید «هر گام use case به کد نگاشت شده؟» بدون آن‌که use-cases را دیده باشد → نتیجهٔ گیت تئاتر است | یا reads گیت release را به `rom:usecase.*` وصل کن + renderer اضافه کن، یا گیت را از `CHECKS` حذف و در سند ثبت کن |
| C2 | compiler_engine.py:8-10 در برابر :1767 و :1792 | داک‌استرینگ ادعا می‌کند «two runs produce byte-identical programs، پس diff دو برنامه همیشه سیگنال است» — اما `compiled_at` و `checked_at` با زمان محلی در JSON نوشته می‌شوند | گردش‌کارِ diff-based که خود داک بر آن استوار است، همیشه نویز timestamp دارد؛ ادعا دروغ است (تست اجرایی: با ماسک کردن دو timestamp، خروجی بایت‌یکسان است) | timestampها را از program.json حذف یا به سایدکار منتقل کن؛ ادعای داک را با واقعیت هم‌تراز کن |
| C2 | assembler.py:891-900 | `_ROLES` نقش سیستم‌پرامپت را per-section هاردکد Flask/React می‌کند، در حالی که قرارداد پروژه «پروفایل، استک را تعیین می‌کند» است (compiler_engine.py:1750-1754) | نقش برای هر دستورِ هر پروفایلی دروغ می‌گوید؛ پروفایل دوم عملاً غیرممکن می‌شود | `ROLE` را به پروفایل منتقل کن (مثل `RULES`)؛ اسمبلر فقط رندر کند، نه تصمیم بگیرد |
| C2 | lib.py:30-31 | `DEFAULT_URL = "https://opencode.ai/zen/v1/chat/completions"` + مدل پیش‌فرض هاردکد؛ نصب standalone بدون تنظیمات، طرح محصول کاربر را بی‌سروصدا به یک gateway ثالث می‌فرستد | اعتماد و حریم داده: endpointای که کاربر انتخاب نکرده، مقصد پیش‌فرضِ پرامپت‌های حاوی کل طراحی محصول می‌شود | پیش‌فرض = خالی + fail-closed با AIError راهنما؛ URL فقط از env/تنظیمات ادمین |
| C2 | compiler_engine.py:809-816 | `_screen_endpoints`: فراخوانی‌های screen که با (METHOD, path) دقیق مچ نمی‌شوند **بی‌صدا** حذف می‌شوند؛ نه در پرامپت صفحه می‌آیند نه در notes.gap ثبت | مدلِ صفحه، مسیر endpointهای حذف‌شده را خودش حدس می‌زند → ۴۰۴؛ و تیم هیچ ردی از حذف ندارد | مچ‌نخورده‌ها را به `notes.gap` بده و متن خام call را در پرامپت صفحه بیاور |
| C3 | assembler.py:4 و :91 | «The compiler produces 81 instructions» — عدد ثابت روایت شده در حالی که تعداد per-project است (ROM مرجع: ۸۴) | منشأ افسانهٔ «۸۱ دستور» لازاروس؛ هر خواننده‌ای را به خطا می‌اندازد | «one instruction per API call» بنویس؛ عدد حذف شود |
| C3 | paths.py:60-61 | کامنت ادعا می‌کند «compiler_engine._atomic_write» نویسندهٔ دوم است؛ چنین تابعی وجود ندارد — compiler_engine همان را از proposal_engine import می‌کند (compiler_engine.py:62) | سندِ نادرست دربارهٔ مرز مالکیت نوشتن؛ گمراه‌کنندهٔ ناحیهٔ D | کامنت اصلاح شود |
| C3 | compiler_runner.py:69 | ترتیب sections دوباره هاردکد شده به‌جای import از `isa.SECTIONS` | اگر SECTIONS تغییر کند، گزارش CLI بی‌صدا از ISA جدا می‌شود | `isa.SECTIONS` استفاده شود |
| C3 | compiler_runner.py:241-242 + compiler_engine.py:1795-1798 | help متن `--lenient`: «write the program even when validation fails» — اما خطای validate_program بی‌قید و شرط CompileError می‌دهد؛ lenient فقط پس‌زدنِ blueپرینتِ خراب را شل می‌کند | قرارداد CLI گمراه‌کننده است | help اصلاح یا رفتار واقعاً lenient مستند شود |
| C3 | assembler.py:686-687 و :829-830 | `_declaration` برای EMIT_UTIL (و EMIT_SEED/EMIT_ROUTER/EMIT_TEST/INIT_*) رندر اختصاصی ندارد → مصرف‌کننده‌ها فقط `isa.describe()` یک‌خطی می‌بینند | امضای کلاس‌های util به دست مشتری‌هایش نمی‌رسد؛ ورودی‌ها حدس زده می‌شود | امضای متدها برای EMIT_UTIL مثل EMIT_SERVICE رندر شود |
| C3 | compiler_engine.py:349-361 | `_ITEM_COST`: ۱۱ جفت عدد جادویی؛ فقط EMIT_ADMIN_PAGE توجیه دارد | مبنای split بودجهٔ توکن است؛ هیچ منبعی برای اعداد نیست | هر عدد یک خط «چرا» بگیرد یا از دادهٔ واقعی کالیبره شود |
| C3 | compiler_engine.py:1793 | `issues: problems[:200]` — سقف دلخواه ثبت مشکل | در blueپرینت بزرگ، مشکلات ۲۰۱+ گم می‌شوند | شمار کل نگه‌داشته شود + `truncated: true` |
| C3 | assembler.py:1012-1016 | شاخهٔ `fs:` در حلقهٔ sections مرده است — هیچ دستوری fs: در reads ندارد (rg: صفر مورد؛ مسیر EXTEND مستقیم از artifacts می‌خواند :1034) | کد مرده با هزینهٔ شناختی | حذف یا تست شود |
| C3 | isa.py:280 + compiler_engine.py:1661 | کامپایلر فیلد دوازدهم `est_tokens` را emit می‌کند که در `REQUIRED_FIELDS` نیست و validate نمی‌شود | قراردادِ فیلدهای مجاز ISA ناقص است؛ فیلد خام رد و بدل می‌شود | یا به REQUIRED_FIELDS/اعتبارسنجی اضافه شود یا حذف |
| C3 | compiler_engine.py:819-822 و assembler.py:593-600 | هیوریستیک‌های substring (`_is_admin`، listish/filterish/formish) نام‌محورند | قطعی‌اند ولی غیرمنتظره: `LoginFormList` و «admin guide» نتایج عجیب می‌دهند | حداقل نتیجهٔ تصمیم در operands ثبت شود تا قابل ممیزی باشد |
| C3 | compiler_engine.py:1713-1714 | فهرست `_REACT` (۴ فایل) کپیِ دستیِ فایل‌های INIT_FRONTEND پروفایل است | تغییر پروفایل → demo mode بی‌صدا فایلِ نیازمند npm نگه می‌دارد | از `profile.BOOTSTRAP` مشتق شود |

## نقشهٔ واقعی opcode (سرشماری اجرایی — مأموریت ۱)

روش: `compile_blueprint` روی ROM مرجع در هر ۳ عمق اجرا شد (اسکریپت موقت `scripts/census_zone1.py` — کامیت نشد؛ روش: شمارش `op` روی instructions نهایی + تفاضل با جدول `OPCODES`).

| عمق | instructions | opcodeهای متمایز | هرگز emit نشده |
|------|--------------|-------------------|------------------|
| standard | ۸۴ | **۲۷/۲۷** | — |
| quick | ۴۷ | ۱۸/۲۷ | EMIT_ADMIN_PAGE، EMIT_ADMIN_SHELL، EMIT_API_CLIENT، EMIT_COMPONENT، EMIT_PAGE، EMIT_ROUTER، EMIT_TOKENS، EMIT_UI_CONTRACT، INIT_FRONTEND |
| demo | ۵۴ | ۲۱/۲۷ | EMIT_ADMIN_PAGE، EMIT_ADMIN_SHELL، EMIT_API_CLIENT، EMIT_COMPONENT، EMIT_ROUTER، INIT_FRONTEND |

- **هیچ opcode مردهٔ ایستا وجود ندارد** — همهٔ ۲۷ نقطهٔ emit دارند (compiler_engine selection + profile.BOOTSTRAP).
- «هرگز emit نشدن» در quick/demo تصمیم معماری است (حذف frontend/admin)، نه مرگی در زبان.
- مصرف‌کنندهٔ executor (شاهد بین‌ناحیه‌ای): opcode-agnostic است؛ فقط CHECKPOINT/EXTEND/VERIFY را به‌طور خاص پردازش می‌کند (executor.py:483، :585) → افزودن opcode جدید به executor نیازی ندارد، فقط به assembler/renderer.
- تعداد instructions روی ROM مرجع: **۸۴** (نه ۸۱ — داک‌استرینگ‌های assembler.py:4،:91 عددِ کهنه‌ای را روایت می‌کنند).

## جدول قرارداد سه‌گانه (مأموریت ۲)

ناسازگاری‌های یافت‌شده بین isa ↔ compiler ↔ assembler (نمونه‌های سالم برای قیاس):

| قرارداد | وضعیت | مدرک |
|----------|--------|-------|
| effect=file → دقیقاً یک fs: write | ✅ رعایت | validate_program روی ۳ عمق سبز |
| barrier → فقط `ram:checkpoint.{section}` | ✅ رعایت | compiler_engine.py:1278-1287 با isa.py:363-365 سازگار |
| UI opcodeها باید const:tokens+ui_contract بخوانند | ✅ رعایت (standard/demo) | compiler_engine.py:851، :925، :1005، :1063، :964 |
| `memory` به `writes` فقط در _finish ادغام می‌شود | ⚠️ تنگاتنگ | compiler_engine.py:1626 — تا قبل از _finish، ISA فیلد memory را نمی‌شناسد؛ هر مسیر جدیدی که از _finish رد نشود، check_order را می‌شکند |
| فیلد est_tokens | ⚠️ خارج از قرارداد | isa.py:280 — بالا، C3 |
| rom:usecase | ❌ یک‌طرفه | فقط ساخته می‌شود، هیچ‌وقت خوانده نمی‌شود — C2 |
| نقش system prompt | ❌ از پروفایل خارج | assembler.py:891-900 — C2 |
| EXTEND: همان فایلِ والد، آدرسِ بعد از والد | ✅ | isa.py:506-511 با _split/compiler_engine.py:1601 سازگار |

## ثابت‌های جادویی (مأموریت ۳)

| ثابت | مقدار | محل | توجیه موجود؟ |
|------|-------|------|----------------|
| SPLIT_THRESHOLD | 2000 | isa.py:231 | «فراتر از این، reply کامل نمی‌رسد» — بدون منبع؛ مبنای مدلِ کدام است؟ |
| MAX_PARTS | 4 | compiler_engine.py:74-76 | ✅ دارد |
| کف estimate | 200 | compiler_engine.py:341 | ❌ |
| _ITEM_COST | ۱۱ جفت | compiler_engine.py:349-361 | فقط ADMIN_PAGE |
| MAX_RETRIES / TIMEOUT / MAX_OUTPUT_TOKENS | 4 / 180s / 16000 | lib.py:181-188 | env-تغییرپذیر ✅ |
| سقف issues | 200 | compiler_engine.py:1793 | ❌ |
| backoff سقف sleep | 20s / 60s | lib.py:275، :301-303 | متن دارد، عدد بی‌منبع |

## پیشنهاد ساده‌سازی MVP (سه پیشنهاد)

1. **صادق‌کردن دو دروغ قراردادی با یک PR کوچک** (timestampها + نقش‌ها): حذف `compiled_at`/`checked_at` از program.json و انتقال `_ROLES` به پروفایل. هزینه: کم (۲ فایل، ~۳۰ خط + تست). فایده: ادعای determinism واقعی می‌شود، diff برنامه‌ها کاربردی می‌شود، مسیر پروفایل دوم باز می‌شود.
2. **تکلیف گیت usecase روشن شود — نه وسط راه**: یا داده (reads + renderer برای `rom:usecase.*`) یا حذف گیت. هزینه: کم-متوسط. فایده: یکی از ۸ گیت کیفیت یا واقعی می‌شود یا صادقانه حذف می‌شود؛ امروز «تئاتر تأیید» است و اعتبار بقیهٔ گیت‌ها را هم زیر سؤال می‌برد.
3. **ادغام رشتهٔ admin در EMIT_PAGE** (operand `kind: "admin"`): دو opcode از ۲۷ کم می‌شود، دو split-plan یکی می‌شود، `check_protection` یک شاخهٔ خاص کم می‌گیرد، و مسیر دوقلوی `_select_admin`/`_select_frontend` به یک مسیر با فیلتر تبدیل می‌شود. هزینه: متوسط (compiler_engine + tests). فایده: زبان کوچک‌تر به سمت MVP؛ رفتار خروجی unchanged.

## آمار خوانش

- ماژول‌های ناحیه: ۶/۶ خواندهٔ کامل (isa 571، compiler_engine 1867، compiler_runner 333، assembler 1163، lib 517، paths 77) + ۲ شاهد بیرونی: profiles/flask_react_sqlite.py (فقط BOOTSTRAP و API پرمصرف) و modules/executor.py (فقط مسیر dispatch)
- گذرها: نمای ماژول + تابع‌به‌تابع برای هر ۶ فایل؛ خط‌به‌خط روی مسیرهای حساس: `_finish`، `_split`، `_add_gates`، `_prune_reads`، `check_protection`، `assemble`، `ask_ai`
- ادعاهای راستی‌آزمایی‌شده با اجرا: ۷ (سرشماری ۳ عمق، determinism دوبار-compile، صفرِ خوانندهٔ rom:usecase، مرده‌بودن شاخهٔ fs:، زنده‌بودن extract_json_array در test_runner، نبودِ _atomic_write در compiler_engine، opcode-agnostic بودن executor)
- یافته‌ها: **C1=0، C2=5، C3=11**

## سؤال‌های باز برای جلسهٔ تیم

1. آیا پروفایل دوم قرار است ساخته شود؟ سرنوشت C2 نقش‌ها (assembler) و C3 `_REACT` به این جواب وابسته است.
2. گیت `usecase_executable`: داده به گیت بدهیم یا حذفش کنیم؟ (پیشنهاد من: اگر use-cases در proposal واقعاً تولید می‌شوند، داده‌دادن ارزان است.)
3. عدد ۸۱ در docs/UITemplates هم هست؟ (ایجنت D لطفاً در `web/templates/` و skills.md چک کند — تئاترِ نمایش «۸۱ دستور» باید از UI هم پاک شود.)
4. SPLIT_THRESHOLD=2000 برای کدام مدل کالیبره شده؟ آیا باید env-پذیر شود؟
5. پیش‌فرض endpoint در lib.py (opencode.ai) عمدی بوده یا باقی‌ماندهٔ نسخهٔ standalone؟ تصمیم fail-closed با مالک است.
