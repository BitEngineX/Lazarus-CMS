# مستند کامل فایل `docs/reviews/zone-4-crosscheck.md`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · تاریخ 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `docs/reviews/zone-4-crosscheck.md` |
| تعداد خطوط | ۷۹ (wc: ۸۰ با خط پایانی) |
| نوع فایل | Markdown — بازخوانی مستقل ناحیهٔ ۴ توسط ایجنت A |
| جایگاه در پکیج | جفتِ نقد `zone-4.md`؛ ورودی پیوست الف-۷ِ TASKS.md؛ «دبیر» جدول سلامت tests/ و جدول امنیتی سرتاسری |
| خلاصهٔ یک‌خطی | «سالم‌تر از گذشته، اما با سه دروغ UI فعال و یک دفاع بدون تست» (C1=3، C2=6، C3=11): جدول امنیتی ۹ محوره با سناریوی حملهٔ باقی‌مانده، اثبات SSRF/سرقت کلید با اجرا، mutation test CSRF، داوری ۲۶/۲۶ ماژول |

## ۲) جایگاه در معماری

این گزارش سنگین‌ترین بازخوانی از نظر اجرا است: «۴۵ ادعای راستی‌آزمایی‌شده با اجرا» (خط ۶۵) با اسکریپت `scripts/zone4_d_verify.py` و HOME ایزوله. سه C1 آن (توقف دروغین، دروغ‌های login.html، کارت Active Model غلط) مستقیماً T1.1/T1.6 شدند؛ C2 «کلید فعال به URL دلخواه» اثبات اجرایی داشت (به attacker.example) و قلب T1.2 شد؛ mutation CSRF پایهٔ T1.5 (PR #21) شد. بخش «سلامت tests/» (خطوط ۵۴-۶۲) داوری رسمی suite است — «این suite دیگر "تئاتر" نیست — ۲۱۰-۲۲۱ تستِ عمدتاً رفتاریِ واقعی با یک سوراخ بزرگ (CSRF) و یک شبه‌تست باقی‌مانده» — که چارچوب داوری تست پروژه را تا امروز تعیین کرد (تفکیک واقعی-رفتاری / ساخته‌شده-برای-سبزی / شبه‌تست).

## ۳) وابستگی‌ها (import ها)

Markdown؛ ارجاع‌های مفهومی:

| منبع ارجاع‌شده | نوع | برای چه |
|---|---|---|
| `crosscheck-A.md` | پیوند (خط ۳) | حل تناقض با گزارش اصلی D |
| برنچ `review/zone4-D` | قیاس (خط ۳) | گزارش اصلی |
| ۲۶ ماژول/فایل: app.py 821L + ۹ قالب 1,956L + runtime 536 + repair 525 + jobs 252 + toolchain 452 + projects 251 + config 209 + memory 86 + __main__ 80 + profile 653 + ۱۱ فایل tests 3,801L | دامنه (خط ۶۵) | 26/26 خوانده |
| `scripts/zone4_d_verify.py` (خارج از repo، HOME ایزوله) | ابزار (خط ۶۵) | ۳۷ چک امنیتی + mutation + rg |
| Task 6 (دستورالعمل نجات) | مرجع فرایند (خطوط ۱۳، ۳۴، ۵۰) | «بخش‌های تعمیرشدهٔ Task 6 را مستقل راستی‌آزمایی کردم و سالم‌اند» |
| `test_web.py` (45 تست)، `test_runtime_repair.py` (26)، `test_brief_guarantees.py` | داوری تست | §سلامت tests/ |
| `~/.lazarus/memory/conversations.json` (memory.py:44-55) | مدرک | ردّ ادعای Zero-retention |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار | نقش و اثر |
|---|---|---|---|
| نتیجهٔ ناحیه | شمارش | C1=3، C2=6، C3=11 (خط ۶) | جمع‌بندی |
| PBKDF2 | مشخصهٔ امنیتی | «SHA256 با ۲۰۰هزار تکرار + salt 16B، مقایسه با hmac.compare_digest» (خط ۱۹) | auth |
| LoginGuard | نرخ | «۸ تلاش/۳۰۰ثانیه → نهمین تلاش ۴۲۹» (خط ۲۵) | brute-force |
| token-bucket چت | نرخ | «۱۰/دقیقه → یازدهمین ۴۲۹» (خط ۲۵) | chat |
| بودجهٔ repair | عدد | «کل بودجه ۱۵ کال به‌ازای هر install؛ pip/npm install/npm build هرکدام تا ۶ کال (۳ دور × ۲ تلاش)» (خط ۳۸) | اقتصاد |
| BOOTSTRAP opcodeها | لیست | «۶ opcode هاردکد (INIT_REPO/INIT_BACKEND/INIT_DB/INIT_FRONTEND/EMIT_TOKENS/EMIT_UI_CONTRACT)» (خط ۴۱) | پروفایل |
| duck-typing پروفایل | عدد | «~۱۵ attribute» (خط ۴۱) | نیمه‌کاره بودن |
| آمار | اعداد | 26/26 ماژول؛ ~۱۴۵ تابع؛ ۴۵ ادعای اجرایی؛ mutation → 45 passed؛ baseline ضمنی 221 (خطوط ۶۲-۶۵) | DoD |
| پورت‌های origin | بازه | 5100-5199 (خط ۳۹) | سایت زنده |

## ۵) فهرست کامل بخش‌های سند + خلاصهٔ وفادار هر بخش (هر یافته منتقل شود)

### هدر + یادداشت (خطوط ۱-۳)
«بازخوانیِ مستقل و موازی ناحیهٔ 4 — جدای از گزارش اصلی ایجنت D روی برنچ review/zone4-D؛ تناقض‌ها در crosscheck-A.md حل شده‌اند».

### خلاصهٔ اجرایی (خطوط ۵-۱۳)
«سالم‌تر از گذشته، اما با سه دروغ UI فعال و یک دفاع بدون تست • C1=3، C2=6، C3=11». سه خطر: (۱) «دکمهٔ توقف برای سنگین‌ترین مراحل (proposal و blueprint) دروغ است — فلگ stop ست می‌شود ولی هیچ‌کس آن را نمی‌خواند؛ API هزینه می‌دهد تا کار تمام شود و job در پایان فقط برچسب "stopped" می‌خورد»؛ (۲) «/api/test-model کلید API فعالِ ذخیره‌شده را به هر URL دلخواه می‌فرستد — با اجرای واقعی اثبات کردم (کلید sk-ACTIVE-KEY در هدر Authorization به دامنهٔ مهاجم رفت)»؛ (۳) «حذف کامل لایهٔ CSRF، suite را سبز نگه می‌دارد — mutation test: با غیرفعال‌کردن csrf_protect هر ۴۵ تست وب پاس شد؛ دفاع شمارهٔ یک وب هیچ تست ردِی ندارد». راستی‌آزمایی Task 6: «redact کلیدها در public_data و /api/models-list، قرارداد model_index، همگرایی repair روی آبشار ۴فایلی، مقاومت به قطعی API، مسیر traversal. این‌ها دوباره گزارش نشده‌اند».

### «جدول امنیتی» (خطوط ۱۵-۲۷) — ۹ محور با «وضعیت فعلی (اجرا-راستی‌آزمایی‌شده) | سناریوی حملهٔ باقی‌مانده | شدت»:
- **Auth و hashing:** «PBKDF2-SHA256 با ۲۰۰هزار تکرار + salt 16B، مقایسه با hmac.compare_digest (config.py:11,131-134,148-153)؛ رمز اول‌اجرای فقط در حافظه چاپ می‌شود (__main__.py:47-55)» | «Brute-force فقط با rate-limit مهار می‌شود؛ username با compare_digest مقایسه می‌شود، اما پاسخ خطا یکسان است — enumeration ممکن نیست (تک‌کاربره)» | —.
- **Session cookie:** «HTTPOnly=True + SameSite=Lax (app.py:250-251) — تأیید با تست کلاینت؛ secret_key تصادفی per-install در config با chmod 0600 (config.py:46,111)» | «فلگ SESSION_COOKIE_SECURE ست نمی‌شود (تأیید اجرایی: "no Secure flag")؛ سرور فقط با Werkzeug dev server و بدون TLS اجرا می‌شود (__main__.py:76) — روی --host 0.0.0.0 کوکی ورود روی HTTP عریان سفر می‌کند» | C2.
- **CSRF:** «تولید lazy در session، تزریق در همهٔ قالب‌ها، بررسی before_request با hmac.compare_digest؛ پذیرش از هدر/فرم/JSON (app.py:265-297) — هر ۱۲ route تغییردهنده پوشش داده می‌شوند (setup، login، chat، stop، fetch-models، test-model، save-password، save-username، save-api، add-model، remove-model، save-depth)؛ هر ۴ شکل حمله با تست کلاینت رد شد (۴۰۰)» | «(الف) POST ناشناس به /api/* چک CSRF نمی‌شود (284) ولی همان‌جا ۴۰۱ می‌گیرد — بی‌خطر. (ب) GET /logout بدون CSRF است (logout-CSRF، آزاردهنده نه مخرب). (ج) هیچ تستی ردِ شدن را ثابت نمی‌کند — mutation اثبات کرد» | C2 (پوشش).
- **دیباگر RCE:** «_debug_allowed فقط loopback (127.0.0.1/localhost/::1) (__main__.py:8-18,71-76) — هر سه شاخه اجرا-تأیید شد» | «با LAZARUS_DEBUG=1 روی loopback دیباگر همچنان RCE برای هر پردازشِ محلی است — تهدید داخلی، قابل قبول برای ابزار لوکال» | —.
- **Redact کلیدها:** «public_data سه لایه redact دارد: password_hash/secret_key/api.key/models[].key (config.py:171-188)؛ /api/models-list هم کلید را حذف می‌کند (app.py:788-797) — با اجرا: "clean"» | «مسیر خروجی زندهٔ باقی‌مانده: /api/test-model با api_url دلخواه و بدون api_key، کلید فعالِ ذخیره‌شده را در Authorization به همان URL می‌فرستد (app.py:620-644؛ اجرا-اثبات‌شده)؛ /api/fetch-models هم GET به URL دلخواه است (SSRF probing، app.py:593-612)» | **C1**.
- **Path traversal:** «_safe_output_path با resolve + بررسی والد + whitelist پسوند + is_file (app.py:178-192)؛ ۵ بردار (../، %2e%2e، ..%2f، مطلق، دوبخشی) همه ۴۰۴ و بدون leak؛ publish با _inside سیمبلینک را می‌بندد (toolchain.py:236-239,260-267)؛ send_from_directory در serve.py تولیدی» | «یافته‌ای باقی نماند؛ slug پروژه هم دوطرفه‌است (load فقط slug استاندارد را می‌پذیرد، projects.py:182-187)» | —.
- **Rate-limit / brute-force:** «LoginGuard ۸ تلاش/۳۰۰ثانیه، persist روی دیسک (app.py:86-87,96-154) → نهمین تلاش ۴۲۹ (تأیید)؛ /api/chat توکن‌باکت ۱۰/دقیقه → یازدهمین ۴۲۹ (تأیید)؛ trust_proxy پیش‌فرض خاموش» | «(الف) با trust_proxy=True هدر X-Forwarded-For spoof-شدنی است و هر بستهٔ جدید IP = باکت تازه (303-312) — سندِ خود فایل می‌داند. (ب) /api/test-model و /api/fetch-models بدون limit، خروج‌رو (outbound flood / تایم‌اوت ۱۵-۲۰ ثانیه‌ای هر درخواست)» | C3.
- **اجرای کد تولیدی:** «import_check/run_tests/pip/npm کد مدل را اجرا می‌کنند — ذاتیِ محصول؛ همه با shell=False و stdin=DEVNULL (toolchain.py:83-109, runtime.py:308-312)» | «هر الزام‌نامه‌ای که مدل در requirements.txt بنویسد در pip اجرا می‌شود؛ همان‌طور که خود داک می‌گوید (15-22) — مدیریت‌شده، حذف‌شدنی نیست» | —.
- **صفحات ادمین:** «همهٔ قالب‌ها با textContent می‌سازند؛ تنها innerHTML در chat.html:132 رشتهٔ ثابت قالب است (بدون داده) — XSS sink نیست» | «CSP فقط برای HTML تولیدی است (_serve، app.py:231-233)، نه صفحات ادمین — اگر روزی XSS وارد شود چیزی جلویش نیست» | C3.

### «یافته‌ها» (خطوط ۲۹-۵۲) — ۱۸ ردیف
- **C1 session.py:522-542 و 584-643 + proposal_engine (۰ مورد stopping) + blueprint_engine.py:2135 (فقط رشتهٔ لاگ)** — «توقف واقعی نیست برای proposal و blueprint: work(job) هیچ‌کجا job.stopping را نمی‌خواند و _stage_reporter (860-884) هم فقط لاگ/شمارش می‌کند. POST /api/stop فلگ را ست می‌کند (841-847) اما دو گران‌ترین مرحله (۵۸ سکشن پروپوزال، ~۳۰-۵۰ کال بلوپرینت) تا انتها پول می‌سوزانند؛ چون _run در پایان STOPPED if job.stopping می‌گذارد (jobs.py:232) کاربر جواب "آماده شد" را هم می‌گیرد و برچسب "stopped"»؛ «chat.html:304-306 صریحاً ادعای "cooperative stop points در همهٔ مراحل" را دارد»؛ پیشنهاد: «stopping را به callback بدهید: در report() چک و raise StageStopped؛ work آن را بگیرد و _settle را gate-safe کند. یک تست با stage واقعی که وسطش stop بخورد».
- **C1 login.html:126-158 (بازاریابی دروغ)** — «"Ghost Mode ensures your prompts are never stored. Zero-retention by design" (هر پیام در ~/.lazarus/memory/conversations.json ذخیره می‌شود، memory.py:44-55 و app.py:520)، "Pay As You Go … Real-time billing" (هیچ صورتحسابی در کد نیست)، "Instant deploy"»؛ «Task 6 فقط اسپینر قلابی و CLI جعلی را پاک کرد، اسلایدها ماندند»؛ پیشنهاد: «اسلایدها یا حذف شوند یا به ادعاهای قابل‌اثبات ("self-hosted"، "کد تولیدی import-check می‌شود") تغییر کند».
- **C1 api_settings.html:280 + app.py:788-797 (Active Model غلط)** — «loadActiveModel() از /api/models-list (فهرست ذخیره‌شده‌ها) m[0] را به‌عنوان مدل فعال نشان می‌دهد؛ مدل فعال واقعاً config.api است. با ۳ مدل ذخیره‌شده و activate کردن شمارهٔ ۲، پنل شمارهٔ ۱ را نشان می‌دهد؛ با ۰ مدل، "No model configured" حتی وقتی api تنظیم است»؛ «کاربر فکر می‌کند provider دیگری بیلد می‌کند»؛ پیشنهاد: «پنل از config.api.model/config.api.url سمت سرور رندر شود (قالب همین حالا config را دارد)؛ بعد از Use هم همان source».
- **C2 app.py:250-251,76 (کوکی/HTTP)** — «کوکی بدون SESSION_COOKIE_SECURE + اجرای فقط-HTTP با dev server؛ روی استقرار شبکه‌ای، کوکی احراز هویت plaintext می‌رود؛ PBKDF2 فقط at-rest را حل می‌کند»؛ پیشنهاد: فلگ شرطی + README reverse proxy/TLS.
- **C2 app.py:620-649 و 593-612 (کلید به URL دلخواه / SSRF)** — «بدون هیچ اعتبارسنجی scheme/host، requests.post با Authorization: Bearer <کلید فعال> به api_url کاربر — اجرا-اثبات‌شده (auth_has_active_key=True به attacker.example)»؛ «محدود به session احرازشده است (CSRF جلوی cross-site را می‌گیرد) اما هر XSS کوچک/دستکاری UI یا اشتباه کاربر = خروج کلید به دامنهٔ ثالث؛ fetch-models هم برای probe شبکهٔ داخلی باز است»؛ پیشنهاد: «scheme=https الزام + هشدار "کلید به این URL می‌رود" + (اختیاری) allowlist دامنه».
- **C2 toolchain.py:353-385 + repair.py:58,138,351,149-163 (اقتصاد بودجهٔ repair)** — «کل بودجه ۱۵ کال به‌ازای هر install (تازگی در toolchain.py:324)؛ pip/npm install/npm build هرکدام تا ۶ کال می‌سوزانند (۳ دور × ۲ تلاش) و آبشار import ممکن است با calls_left=0 روبه‌رو شود — در همان یک کلیک repair نمی‌شود (حلقهٔ 379-384 اجرا نمی‌شود). به‌علاوه attempts>=2 همیشگی و بدون مسیر reset در .lazarus/repair_state.json persist می‌شود — فایلی که دوبار شکست خورد دیگر هرگز repairable نیست (تقابل با clear_attempts بلوپرینت در session.py:583-590)»؛ «کلاس خطای انگیزشی (NameError ۲۰فایلی) در بدترین چیدمان دوباره به سقف می‌خورد و رفعش "کلیک دوم" است؛ فایل‌های بازنشسته silent از build می‌افتند»؛ پیشنهاد: «بودجهٔ import رزرو شود (مثلاً سقف ۶ برای pip/npm)؛ reset نرم برای attempts (تغییر محتوا یا دستور کاربر)».
- **C2 runtime.py:491,460 (سایت زندهٔ بی‌توقف‌کننده)** — «runtime.stop هیچ فراخوانندهٔ بیرونی ندارد (rg: فقط فراخوانی داخلی در timeout مسیر 484)؛ سرور با start_new_session=True از Lazarus هم outlives می‌کند و پورت 5100-5199 را نگه می‌دارد»؛ «rebuild/جابه‌جایی پروژه، پورت‌ها را اشغال نگه می‌دارد؛ تنها راه، کشتن دستی PID است؛ بخشی از "حلقهٔ محصول" نیمه‌کاره مانده»؛ پیشنهاد: «route ادمین (POST /api/stop-site) که runtime.stop(current.src) را صدا بزند + نمایش وضعیت در admin».
- **C2 app.py:276-297 + test_web.py (CSRF بدون تست رد)** — «mutation test — با حذف csrf_protect هر ۴۵ تست وب پاس شد. همچنین هیچ تستی برای flagهای کوکی، توکن‌باکت chat، /api/fetch-models، و سناریوی exfil کلید وجود ندارد»؛ «دفاع شمارهٔ یک وب بدون قفل رگرسیون است؛ رفع‌های Task 6 با اولین refactor بی‌صدا می‌پرند»؛ پیشنهاد: ۴ تست منفی.
- **C2 پروفایل دوم نیمه‌کاره (پنج فایل)** — «رجیستری و get(name) وجود دارد و BOOTSTRAP فقط ۶ opcode را هاردکد می‌کند، اما کامپایلر ~۱۵ attribute را duck-typing می‌خواند، متنِ پروپوزال در _bind_stack_to_profile جملات "Flask + React + SQLite" را چاپ می‌کند، و serve.py/publish مسیرهای backend.app و frontend/dist را هاردکد کرده‌اند»؛ «"پروفایل دوم = یک فایل جدید" هنوز دروغ محبت‌آمیز است؛ دست‌کم سه نقطهٔ دیگر باید دستکاری شود»؛ پیشنهاد: «Protocol/dataclass + serve/publish به‌عنوان داده‌های پروفایل؛ متن پروپوزال از STACK خوانده شود».
- **C3 مرده‌ها (پنج نماد با rg):** «ToolchainError 0 ارجاع؛ projects.listing 0 (ادمین خودش rglob می‌زند، app.py:466)؛ Memory.save_fact/get_fact/get_all_facts/clear 0؛ Job.tail فقط test_session.py:553؛ executor.reset فقط test_executor.py:143» — «~۶۰ خط و سه "سیستم حافظهٔ" نمایشی؛ طبق Task 3-b قبلاً شناسایی شده و هنوز پاک نشده»؛ حذف در فاز ۶.
- **C3 jobs.py:4 + toolchain.py:4 + conftest.py:8,112 (تعفن عددی)** — «"seventy-five model calls" / "Eighty-one model calls" / "eighty-one instructions" — واقعیت (سرشماری ایجنت A): standard=۸۴ دستور/۲۷ opcode، quick=۴۷/۱۸»؛ «عدد از len(instructions) یا census لحظه‌ای بیاید، یا حذف شود».
- **C3 app.py:381-387** — «route / همیشه sites=[] به index.html می‌دهد؛ فهرست سایت‌ها فقط در /user پر می‌شود؛ مسیر دادهٔ مرده»؛ «یا لیست را مثل /user پر کنید یا پارامتر را حذف کنید».
- **C3 toolchain.py:345-351** — «بعد از repair موفق، check() یک بار دوباره اجرا می‌شود (run() داخل خودش آخرین check را پاس‌شده برگردانده) — یعنی pip/npm دوباره full-run می‌شوند؛ هر repair موفق روی npm build چند دقیقه هدر می‌دهد»؛ «خروجی آخرین check را در outcome برگردانید».
- **C3 runtime.py:371-373** — «run_tests وقتی pytest نصب نشد Step("tests", True, "...skipping the suite") برمی‌گرداند — تستی که اجرا نشد = "سبز"؛ تئاتر سبک»؛ «ok=False با detail توضیحی، یا دست‌کم برچسب جدا».
- **C3 repair.py:157-163** — «repair_state.json با write_text مستقیم نوشته می‌شود — برخلاف انضباط atomic بقیهٔ پروژه (projects.write_json)؛ crash وسط نوشتن = state خراب → _load_state ساکت ریست می‌کند و فایل‌های بازنشسته دوباره پول می‌سوزانند»؛ از projects.write_json استفاده شود.
- **C3 app.py:517-519** — «خطای خام handle() با str(e) به کلاینت؛ مسیرهای داخلی/جزئیات endpoint ممکن است به UI درز کند»؛ «پیام عمومی + traceback فقط در job log».
- **C3 runtime.py:186-203,236-243,505** — «free_port TOCTOU (بین bind-probe و start واقعی پورت ممکن است ربوده شود) و _alive(pid) بدون احراز هویت process → pid reuse یعنی SIGTERM به بیگانه؛ ریسک کم ولی واقعی روی ماشین شلوغ»؛ «بعد از start، پورت خود process لاگ شود؛ برای stop، /proc/<pid>/cmdline چک شود».
- **C3 app.py:730-741 + api_settings.html:279** — «remove-model با index — دو تب باز = حذف مدل اشتباه (همان خانوادهٔ باگ index که Task 6 برای test/use با model_index رفع کرد ولی شناسهٔ پایدار نگذاشت)»؛ «id پایدار (uuid) برای هر مدل ذخیره‌شده».
- **C3 toolchain.py:270-277** — «_prune_empty هر دایرکتوری خالی زیر ~/.lazarus/output را حذف می‌کند — از جمله دایرکتوری‌های خالی‌ای که خود کاربر ساخته؛ خراش کوچک به قرارداد "output مال کاربر هم هست" (همان پاراگراف داک publish)»؛ «prune فقط داخل مسیرهایی که manifest می‌شناسد».
- **C3 test_brief_guarantees.py:28-43** — «تنها تست tautological باقی‌مانده: test_script_detection_overrides_the_models_guess اصلاح production را داخل خودِ تست بازنویسی می‌کند و به انتساب‌های خودش assert می‌زند (پنج تست دیگر همین فایل واقعاً pe._bind_stack_to_profile را صدا می‌زنند)؛ سبزِ بی‌معنا؛ ۱۶ خط تئاتر»؛ بازنویسی با فراخوانی واقعی.

### «سلامت tests/ (تئاتر vs واقعی)» (خطوط ۵۴-۶۲)
«جمع‌بندی داوری: این suite دیگر "تئاتر" نیست — ۲۱۰-۲۲۱ تستِ عمدتاً رفتاریِ واقعی با یک سوراخ بزرگ (CSRF) و یک شبه‌تست باقی‌مانده». چهار دسته: **واقعی-رفتاری:** «test_web.py (۴۵ تست) با test client واقعی: CSRF round-trip کامل، ۴ بردار traversal، ۴۲۹ واقعی rate-limit، رجیستری job با ترد واقعی، و ۳ تست ضد-تئاتر (نبود "Security check passed"، نبود CLI جعلی، نبود "just now" — test_web.py:305-330). test_runtime_repair.py (۲۶ تست) import_check را به‌عنوان subprocess واقعی روی درخت‌های خراب اجرا می‌کند؛ آبشار ۴فایلی (537-581) و قطعی API (584-627) دقیقاً دو رفعِ Task 6 را قفل می‌کنند. test_session.py، test_config.py، test_migration.py، test_extract.py، test_ask_ai.py، test_artifacts.py همه رفتاری‌اند (FSM، PBKDF2، migration، پارسر، retry/budget)». **ساخته‌شده-برای-سبزی (by construction):** «StubModel در conftest.py:42-74 فایل تولیدی را از خودِ assertionهای برنامه می‌سازد (رشته‌ها را به‌صورت کامنت در فایل می‌گذارد). تضمین می‌کند: پایپ‌لاین executor+checker روی ۸۴ دستور بدون کرش می‌چرخد و رگرسیون اسمبلر را می‌گیرد (target از system prompt واقعی خوانده می‌شود، conftest.py:22-28). تضمین نمی‌کند: کد تولیدشده کار می‌کند — همان شکافی که NameError از آن آمد و اکنون فقط روی درخت دستی ۴فایلیِ test_runtime_repair پوشش دارد، نه روی خروجی واقعی ۶۱فایلی. تست test_the_whole_program_builds با stub "سبز" است چون stub برای سبز شدن طراحی شده — این را باید در ذهن نگه داشت». **شبه‌تست:** test_brief_guarantees.py:28-43. **شکاف‌های پوشش (به ترتیب اهمیت):** «ردِ شدن CSRF (mutation-proven)، flagهای کوکی، توکن‌باکت /api/chat، /api/fetch-models و exfil مسیر test-model، پایداری retirement بین installها (_load_state/_save_state هیچ تستی ندارد)، کل core/memory.py (۰ تست — rg: هیچ فایل تستی Memory() را صدا نمی‌زند)، lifecycle ترد/رجیستری بعد از restart، و تستی که یک stage واقعی را وسط کار stop کند (تست فعلی stop، test_web.py:477-508، work دست‌سازِ خودش را متوقف می‌کند نه stage واقعی را — پس C1 اول را هم نمی‌گیرد)». **نکتهٔ مثبت دبیرانه:** «قرارداد client.csrf_token و _post_json (test_web.py:12-40) دوقلوی صادقانهٔ fetch wrapper در base.html:196-218 است — الگوی درست برای تست‌های CSRF-aware».

### «آمار خوانش» (خط ۶۵)
«ماژول‌های خوانده‌شده: 26/26 (app.py 821L + ۹ قالب 1,956L + runtime 536 + repair 525 + jobs 252 + toolchain 452 + projects 251 + config 209 + memory 86 + __main__ 80 + profile 653 + ۱۱ فایل tests 3,801L) • توابع بررسی‌شده: ~۱۴۵ • ادعاهای راستی‌آزمایی‌شده با اجرا: ۴۵ (اسکریپت scripts/zone4_d_verify.py — خارج از repo، با HOME ایزوله: ۳۷ چک امنیتی/رفتاری همه پاس + mutation test حذف CSRF → 45 passed + سرشماری مرده‌ها با rg برای ۵ نماد + شمارش stopping در ۴ موتور)».

### «پیشنهاد ساده‌سازی MVP» (خطوط ۶۷-۷۰)
(۱) «توقف واقعی در proposal/blueprint — job.stopping را داخل _stage_reporter.report چک و StageStopped پرتاب کنید؛ work آن را بگیرد و مثل مسیر halt فعلی به gate برگرداند؛ نیم روز + ۲ تست»؛ (۲) «قفل رگرسیون لایهٔ امنیت + بستن شیر کلید — ۴ تست (CSRF-reject، cookie flags، chat-429، "کلید فعال به URL بیرونی نمی‌رود") + اعتبارسنجی https در test-model/fetch-models؛ یک روز»؛ (۳) «پاک‌سازی مرده‌ها و اعداد دروغگو — حذف ToolchainError، projects.listing، چهار متد Memory، Job.tail، executor.reset + پاک‌سازی "75/81" + پر کردن sites در route / یا حذف پارامتر؛ ۲ ساعت؛ ~۷۰ خط کمتر».

### «سؤال‌های باز» (خطوط ۷۲-۷۹)
هفت سؤال: (۱) «استقرار هدف: پشت reverse proxy با TLS؟ (تصمیم SESSION_COOKIE_SECURE و trust_proxy)»؛ (۲) «اسلایدهای login: حذف یا بازنویسی صادقانه؟ و آیا ادعای "Auto-validated" می‌تواند بماند (import_check واقعی است)؟»؛ (۳) «سایت زندهٔ تولیدشده: lifecycle چیست؟ route توقف یا reuse/kill؟»؛ (۴) «برای repair: سقف رزرو import و سیاست reset attempts — تصمیم محصول است نه فقط فنی»؛ (۵) «پروفایل دوم: Protocol/dataclass رسمی یا تک‌پروفایل و حذف ادعا؟»؛ (۶) «مهاجرت index به id پایدار — از الان یا بعد از اولین باگ واقعی؟»؛ (۷) «پوشش import_check روی خروجی واقعی کامپایلر (نه درخت دستی ۴فایلی): یک تست یکپارچه با StubModel — ارزشش را دارد یا سنگینی می‌کند؟».

## ۶) پوشش ترتیبی فایل (هیچ بازه‌ای جا نیفتد)

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱-۳ | هدر + یادداشت A | هویت بازخوانی مستقل |
| ۵-۱۳ | خلاصهٔ اجرایی + راستی‌آزمایی Task 6 | قضاوت کلان |
| ۱۵-۲۷ | جدول امنیتی ۹ محور (وضعیت/حمله/شدت) | مأموریت ۱ briefing — امنیت سرتاسری |
| ۲۹-۵۲ | جدول ۱۸ یافته (۳ C1 + ۶ C2 + ۱۱ C3) | محتوای اصلی |
| ۵۴-۶۲ | داوری سلامت tests/ (۴ دسته + شکاف‌ها) | مأموریت دبیری tests |
| ۶۴-۶۵ | آمار خوانش + ۴۵ ادعای اجرایی | DoD |
| ۶۷-۷۰ | سه MVP | ورودی تصمیم |
| ۷۲-۷۹ | هفت سؤال باز | مواد جلسه |

## ۷) بازبینی سخت‌گیرانه

- **خط ۶۵ — «۱۱ فایل tests» و «۲۱۰-۲۲۱ تست»: عدد زمان‌مند؛ در commit فعلی تعداد فایل‌های tests بیشتر است (۱۶+) و تست‌ها ۵۳۵+. با خود گزارش TASKS هم‌خوان نیست که T2.3 بعداً دو فایل جدید ساخت؛ طبیعت نقطه‌ای گزارش (C3).**
- **خط ۱۹ — «enumeration ممکن نیست (تک‌کاربره)»: استدلال درست است اما به فرض تک‌کاربره بودن وابسته است؛ اگر مدل چندکاربره شود این فرض ساکت می‌شکند — سند فرض را اعلام نکرده (ریسک پنهان فرض، C3 جزئی).**
- **خط ۲۱ — شمار «۱۲ route تغییردهنده»: قابل ردیابی با routeهای فعلی app.py؛ اگر بعداً routeی اضافه شود این فهرست کهنه است — فهرست درون گزارش بدون مکانیزم نگهداری (C3).**
- **خط ۳۸ — «تازگی در toolchain.py:324»: عبارت مبهم («کل بودجه ۱۵ کال به‌ازای هر install (تازگی در …)») — احتمالاً «تعریف/تازه‌سازی شمارنده در :324» است؛ واژه‌سازی نامشخص (C3).**
- **خط ۴۲ — «executor.reset فقط test_executor.py:143» در برابر خط ۷۰ «(فقط تست، tests/test_executor.py:140)»: تناقض ۱۴۰/۱۴۳ درون همین سند (همان تناقضی که با zone-3-crosscheck هم بود)؛ یکی غلط تایپی است (C3).**
- **خط ۷۰ — «four متد Memory»: غلط تایپی انگلیسی-four درون متن فارسی (C3).**
- **هم‌پوشانی/اجماع:** C1 توقف و Active Model با گزارش اصلی D هم‌نظر؛ اختلاف مهم: SSRF — اینجا C1، در گزارش اصلی «فقط ادمین» C3؛ داوری crosscheck-A §۴-۲ جمع‌بندی کرد («به‌تنهایی C2؛ به‌عنوان حلقهٔ زنجیرهٔ C1-2 زیر همان بند») — منصفانه‌ترین خوانش.
- سایر موارد: یافت نشد — این گزارش در متد اجرایی قوی‌ترین گزارش مجموعه است.

## ۸) اتصال‌ها

- **چه چیزهایی به آن ارجاع می‌دهند:** `crosscheck-A.md` (§۲ اجماع‌های ۲/۶؛ §۳ یافته‌های یکتای D-cross؛ §۱ آمار؛ §۴ داوری SSRF)؛ `docs/TASKS.md` (پیوست الف-۷: XD-1..XD-20؛ T1.1/T1.2/T1.4/T1.5/T1.6/T2.2/T2.5/T3.4/T3.5/T5.1-T5.6/T6.1/T6.3/T6.4/T7.4). در `src/`/`tests/` هیچ.
- **چه چیزهایی را ارجاع می‌دهد:** config.py (11، 46، 111، 131-134، 148-153، 163-167، 171-188)، __main__.py (8-18، 47-55، 71-76)، app.py (76، 86-87، 96-154، 178-192، 231-233، 250-251، 265-297، 284، 303-312، 381-387، 466، 517-519، 520، 522-542، 593-612، 620-649، 627-635، 690-717، 730-741، 788-797)، memory.py (44-55، 63-86)، runtime.py (72-172، 186-203، 236-243، 308-312، 371-373، 460، 484، 491، 505)، repair.py (58، 138، 149-163، 157-163، 351)، jobs.py (4، 131، 224-231، 232)، toolchain.py (4، 15-22، 57، 83-109، 209-257، 236-239، 260-267، 270-277، 324، 345-351، 353-385، 379-384)، projects.py (182-187، 190)، profile flask_react_sqlite.py (کل) + profiles/__init__.py:14-18، proposal_engine.py (881-906)، session.py (522-542، 583-590، 584-643، 841-847، 860-884)، blueprint_engine.py:2135، chat.html (132، 304-306)، login.html:126-158، api_settings.html (279، 280)، base.html:196-218، test_web.py (12-40، 305-330، 477-508)، test_runtime_repair.py (537-581، 584-627)، test_brief_guarantees.py:28-43، test_session.py:553، test_executor.py (140/143)، conftest.py (8، 22-28، 42-74، 112)، scripts/zone4_d_verify.py.
- **سرنوشت:** توقف → T1.1 ✅؛ اسلایدها/کارت → T1.6 ✅ (#28)؛ شیر کلید/SSRF → T1.2 ✅ (#25)؛ PID → T1.4 ✅ (#22)؛ CSRF tests → T1.5 ✅ (#21)؛ مرده‌ها/اعداد → T6.1/T6.3/T6.4 ✅ (#43)؛ قرارداد شل model_index → T5.3 (باز)؛ پروفایل دوم → T7.4 (باز).
