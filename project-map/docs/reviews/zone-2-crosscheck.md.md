# مستند کامل فایل `docs/reviews/zone-2-crosscheck.md`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · تاریخ 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `docs/reviews/zone-2-crosscheck.md` |
| تعداد خطوط | ۱۷۷ (wc: ۱۷۸ با خط پایانی) |
| نوع فایل | Markdown — بازخوانی مستقل ناحیهٔ ۲ توسط ایجنت A |
| جایگاه در پکیج | جفتِ نقد `zone-2.md`؛ ورودی پیوست الف-۵ِ TASKS.md؛ محل حل رسمی false positive مربوط به ci.yml |
| خلاصهٔ یک‌خطی | «کردار درست، سیم‌کشی ناقص» (C1=1، C2=3، C3=9): کالبدشکافی ۸۱-تابعی blueprint_engine با جدول بلوک‌ها و طرح ۵ ماژولی، شمارش دقیق مصرف‌کنندگان reference_rom، حکم واقعی/تقلبی test_runner، نقاط توقف، و ۱۳ ادعای اجرا-راستی‌آزمایی‌شده |

## ۲) جایگاه در معماری

این گزارش همان ۴ فایل ناحیهٔ ۲ را مستقلاً (بدون دیدن گزارش B) خوانده و در چند نقطه عمیق‌تر رفته: جدول کالبدشکافی A تا R با خطوط، طرح تجزیهٔ ۵-ماژولی با نام دقیق توابع، جدول مصرف‌کنندگان reference_rom با شمارش سایت‌ها، و زنجیرهٔ کامل توقف (`POST /api/stop → Session.stop → Job.request_stop → Job.stopping` با شماره خط). نقش‌های اثرگذار آن در کد فعلی: MVP ۱ عیناً `tests/test_engine_selftest.py` شد؛ MVP ۳ به T7.1 (PR #55) و فایل‌های `blueprint_store.py`/`blueprint_validate.py`/`blueprint_stages.py` تبدیل شد؛ C1 به T1.1. مهم‌ترین داوریش — «یافته نیست» برای خرابی ci.yml (بند ۱۳ آمار) — پیش‌گیرانه false positive گزارش B را قبل از جلسه بی‌اثر کرد.

## ۳) وابستگی‌ها (import ها)

Markdown؛ ارجاع‌های مفهومی:

| منبع ارجاع‌شده | نوع | برای چه |
|---|---|---|
| `crosscheck-A.md` | پیوند (خط ۳) | محل حل تناقض‌ها با گزارش اصلی |
| `zone-2.md` روی برنچ `review/zone2-B` | قیاس (خط ۳) | «دو خوانش مستقل عمداً کنار هم گذاشته شده‌اند» |
| ۴ فایل ناحیه با شمار خط: blueprint_engine ۲٬۲۶۴، blueprint_runner ۱۸۰، reference_rom ۱٬۱۹۷، test_runner ۱٬۷۷۱ — جمع ۵٬۴۱۲ | دامنه (خط ۵) | «هر ۴ فایل ۱۰۰٪ خوانده شد» |
| session.py (584، 597-602، 621، 650-653، 841، 846-847، 860-880، 517-542)، app.py (528، 531-534)، jobs.py (109، 137، 232)، chat.html (301-305) | مدرک زنجیرهٔ stop | مأموریت «د» |
| proposal_engine.py (921، 198-201) | مدرک | امضای build_proposal؛ _script_share |
| ci.yml:24، pyproject (testpaths) | مدرک یتیمی | مأموریت «ج» |
| `scripts/probe_zone2.py` (کامیت‌نشده) | ابزار probe | دیوار 429 |
| git blob (بند ۱۳ آمار) | ابزار داوری بایتی | ردّ «branches: ain]» |
| Task 3-a (worklog rescue) | مرجع فرایند (خط ۸۹) | «ادعای Task 3-a تأیید شد» |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار | نقش و اثر |
|---|---|---|---|
| نتیجهٔ ناحیه | شمارش | C1=1، C2=3، C3=9 (خط ۹) | جمع‌بندی |
| جمع دامنه | عدد | ۵٬۴۱۲ خط، 4/4 ماژول ۱۰۰٪ | DoD |
| کالبدشکافی | جدول | «۸۱ تابع + ۱ کلاس در ۲٬۲۶۴ خط»؛ بلوک‌های A–R با خطوط (خطوط ۳۶-۴۸) | مبنای تجزیه |
| طرح تجزیهٔ ۵ ماژولی | جدول | blueprint_store ~۲۹۰L (B+C+D) • blueprint_units ~۲۰۰L (Aنیمه+E+F) • blueprint_stages ~۱٬۰۵۰L (G–N) • blueprint_validate ~۳۸۰L (O+P) • فاساد ~۳۰۰L (Aنیمه+Q+R) | خطوط ۵۴-۶۰ |
| محتوای ROM | اعداد | «۲۰ کلاس، ۴ جدول، ۱۳ endpoint، ۴ صفحه، ۱ use case» (خط ۷۶) | تأیید docstring |
| ROM واقعی | عدد | «طراحی ROM معادل ۵۱ unit واقعی» (خط ۱۳۲) | probe progress.completed |
| QUOTA_WALL+MAX_WORKERS | عدد | ۶ فراخوانی در سقف (خط ۱۴۹) | probe دیوار |
| آمار ادعاها | عدد | ۱۳ اجرا/rg (خط ۱۴۴) | DoD |
| توابع بررسی‌شده | عدد | 114 (81+1، 20، 10، 3) (خط ۱۴۴) | DoD |
| MAX_REPAIR_ROUNDS | عدد | ۲ (خط ۲۶) | نقشهٔ جریان |

## ۵) فهرست کامل بخش‌های سند + خلاصهٔ وفادار هر بخش (هر یافته منتقل شود)

### هدر + یادداشت (خطوط ۱-۵)
عنوان «بازبینی ناحیهٔ ۲ — ایجنت B» (قالب گزارش اصلی) + «⚠️ یادداشت ایجنت A: این گزارش، بازخوانیِ *مستقل و موازی* ناحیهٔ 2 است — جدای از گزارش اصلی ایجنت B روی برنچ review/zone2-B. دو خوانش مستقل عمداً کنار هم گذاشته شده‌اند: هم‌نظرها اعتبار دوچندان دارند و تناقض‌ها در crosscheck-A.md حل شده‌اند». دامنه: ۴ فایل، ۵٬۴۱۲ خط، ۱۰۰٪ خوانده.

### خلاصهٔ اجرایی (خطوط ۷-۱۶)
حالت: «کردار درست، سیم‌کشی ناقص»؛ C1=1، C2=3، C3=9. سه خطر: (۱) «دکمهٔ توقف در دو طولانی‌ترین مرحلهٔ محصول کار نمی‌کند. فقط executor و toolchain فلگ job.stopping را می‌خوانند؛ مرحلهٔ blueprint (ده‌ها کال API) و مرحلهٔ proposal هرگز آن را نمی‌بینند، در حالی که chat.html و app.py ادعای خلافش را می‌کنند و Session.stop() بلافاصله "متوقف شد" جواب می‌دهد»؛ (۲) «خودآزمایی واقعی موتور (۲۲۱ چک) یتیم است: در CI، در pyproject و در هر نقطهٔ دیگر صفر فراخواننده دارد؛ pytest هم هیچ تست مستقیمی برای blueprint_engine.validate و سازنده‌های stageها ندارد. هر رفرکتور عملاً بدون گارد است»؛ (۳) «۵۵٪ ناحیهٔ ۲ کدِ توسعه است نه محصول: reference_rom + test_runner = ۲٬۹۶۸ خط زیرساخت تست/فیکسچر که داخل src/ می‌نشیند، در wheel ارسال می‌شود و مصرف‌کنندهٔ تولیدی‌اش فقط یک مسیر دموی CLI است». نکتهٔ مثبت: «کیفیت مهندسی blueprint_engine و لایهٔ offline خودآزمایی واقعاً بالاست — checkpoint به‌ازای هر unit، بودجه، دیوار quota، validate از جنس fail-closed؛ و خودآزمایی offline "تئاتر" نیست، assertionهای واقعی است».

### «نقشهٔ جریان (اختیاری)» (خطوط ۱۸-۳۰)
دیاگرام: `proposal.json (تأییدشده) → Session._run_blueprint (session.py:584) → build_blueprint (:2032)`؛ Stage 1 context → Stage 2 architecture («۱ کال هرکدام، sequential»)؛ Stage 3..8: «units مستقل → _run_units (:486) — ThreadPoolExecutor(max_workers=3) + budget.take() + checkpoint بعد از هر unit»؛ Stage 9 validate («لوکال، مجانی») → Stage 10 repair («حداکثر MAX_REPAIR_ROUNDS=2»)؛ «خروجی: json/blueprint.json + validation.status ∈ {ok, partial, failed}»؛ «session gate: remaining_units()==0؟ (session.py:621) → compile_blueprint (ناحیهٔ ۱) → program.json → executor (ناحیهٔ ۳)»؛ «CLI موازی: blueprint_runner (پوستهٔ نازک، همان تابع، همان فایل خروجی)».

### «کالبدشکافی blueprint_engine.py (بلوک‌ها + طرح تجزیه)» (خطوط ۳۲-۶۲)
«۸۱ تابع + ۱ کلاس در ۲٬۲۶۴ خط. تنها فایلِ ناحیه که چند مسئولیت ناسازگار را زیر یک سقف برده». جدول بلوک‌های A–R (خطوط ۳۶-۴۸؛ جزئیات: A سرآیند 1–122 شامل envها MAX_WORKERS/METHOD_BATCH/QUOTA_WALL، _is_quota_error، _SYSTEM، _TOKENS و «import سه نام خصوصی _atomic_write/_contains/_PLACEHOLDERS از proposal_engine!»؛ B مخزن checkpoint 124–246 (blank/load/save + دفتر units)؛ C بودجه 248–307 (کلاس Budget thread-safe)؛ D پرس‌وجوی مدل+آدرس units 309–415؛ E بلوک‌های پرامپت 418–478؛ F درایور units 481–589؛ G–N ده سازندهٔ stage 592–1601 (build_context/architecture/inventory/class_detail/methods/tables/ui/api/use_cases + _apply_* با الگوی «پرامپت → ask_json → نرمال‌سازی → AIError اگر خالی»)؛ O اعتبارسنج 1604–1886 (۷ _check_* + validate + errors_of — «لوکال، قطعی»)؛ P ترمیم هدفمند 1889–1976 (_rebuild/_apply_rebuild/repair — «فقط unitهای نشانه‌گذاری‌شده»)؛ Q گزارش 1979–2015؛ R ارکستریشن 2018–2264 (build_blueprint + STAGES/STAGE_COUNT)). حکم طول: «چاقی ناشی از کد مرده نیست (تنها ثابت مرده: SCRIPT_DIR خط ۵۹)؛ ناشی از تکرار الگوی "پرامپت + نرمال‌ساز" در ۹ stage است که واقعی و ضروری‌اند. پس فایل "کالبد چهارعضوی در یک پوست" است، نه فاجعه؛ اما چهار مسئولیت (ذخیره‌سازی/بودجه، هم‌روندی، دامنه، اعتبارسنجی) تفکیک نشده و هر تغییر در validate وسط ۲٬۲۶۴ خط گم می‌شود». طرح تجزیهٔ ۵-ماژولی با فهرست نام دقیق توابع هر ماژول (خطوط ۵۴-۶۰؛ نکتهٔ فاساد: «from .blueprint_* import * برای حفظ قرارداد فعلی — session.py:35 و blueprint_runner.py:36 نامی تغییر نمی‌کنند»). مزیت جانبی: «ماژول stages کاملاً تابعی و stateless می‌شود و جدول‌ران‌دن stageها ممکن می‌شود؛ ماژول validate بدون هیچ وابستگی به API قابل تست CI است».

### «پاسخ به مأموریت‌های اختصاصی ناحیهٔ ۲» (خطوط ۶۴-۱۲۱)
- **ب) reference_rom (خطوط ۶۶-۷۸):** جدول مصرف‌کنندگان با rg: test_runner (۷ سایت: 695، 698، 709، 710، 721، 945، 947، 1060-1061)؛ compiler_runner (۲ سایت: 167-168، 292-295 — مسیر دموی --reference)؛ conftest (۱ سایت: 115-116 — فیکسچر reference برای تست‌های executor). «مصرف‌کنندهٔ تولیدی صفر: نه compiler_engine، نه session، نه executor، نه web. محتوا کاملاً با docstring‌اش سازگار است (۲۰ کلاس، ۴ جدول، ۱۳ endpoint، ۴ صفحه، ۱ use case — با اجرای python -m lazarus.engine.reference_rom تأیید؛ validate بدون خطا)». حکم: «"پیچیدگی نمایشی" به‌معنای مرده بودن نمی‌خورد — این فایل فیکسچر رگرسیون بی‌نقصی است (چرخهٔ عمدی Post↔Comment و PostService↔CommentService، وراثت BaseRepository، تعارض stack، فرم دادهٔ خراب در scr_admin_login.components — reference_rom.py:17–39 و 1057–1063) و خودِ کامپایلرِ ناحیهٔ ۱ با آن ساخته و سنجیده می‌شود. اما جای‌گذاری‌اش غلط است: فیکسچر تست داخل src/ محصول است، در wheel ارسال می‌شود و به‌جز مسیر دموی CLI هیچ کد محصولی آن را نمی‌بیند. ... سرنوشت درست: انتقال به tests/ (یا engine/roms/ با مستند صریح) + سیم‌کشی خودآزمایی به CI».
- **ج) test_runner (خطوط ۸۰-۹۲):** جدول حکم: «۶ تابع offline (67–1435): اجرای واقعی و assertion واقعی — نه تئاتر: faultهای عمدی در validate کاشته می‌شود (549–611)، رفتار دیوار 429 با سقف QUOTA_WALL+MAX_WORKERS (434–461)، حبس مسیر در editor با pathهای واقعاً خطرناک (1119–1161)، fail-closed نیمه‌ساخت (613–635)»؛ «SCENARIOS ×۱۲ + change flow (1438–1699): اجرای واقعی با کال واقعی API — ولی verdict به خلقِ مدل بسته است (score >= 90 در ۱۶۰۳)؛ این لایه "گیت رگرسیون" نیست و قابل gate شدن هم نیست»؛ «خروجی (1740–1767): صادقانه — شمارش pass/fail واقعی + sys.exit(1 if failed)». واقعیت‌های تأییدشده: «هیچ‌گاه کد تولیدشده را import یا اجرا نمی‌کند: rg "importlib|subprocess|exec(|eval(" → صفر (ادعای Task 3-a تأیید شد)»؛ «نسبتش با tests/: مکمل است نه تکرار — docstring (خط ۲۱–۲۳) می‌گوید "تن‌تنها جایی که CMS suite پوشش نمی‌دهد" و درست می‌گوید: rg "validate(" tests/ → صفر؛ pytest فقط از طریق mock در test_session.py:481–487, 697–736 به ۴ تابع کمکی blueprint_engine دست می‌زند و conftest.py:106–117 فقط سمت compiler/executor را با ROM می‌راند»؛ «مشکل اصلی یتیمی است نه تقلبی بودن: صفر فراخواننده در src/, tests/, ci.yml (فقط pytest -q خط ۲۴)، pyproject (testpaths=["tests"]) و README. (اجرا شد: Checks: 221 Passed: 221 با صفر کال API)»؛ «بهداشت: خروجی‌های موقت داخل src/lazarus/engine/test_output (خط ۴۴) — یک اجرای نیم‌کاره، زباله داخل پکیج می‌گذارد».
- **د) نقاط توقف (خطوط ۹۴-۱۰۷):** زنجیره: «POST /api/stop (app.py:528) → Session.stop (session.py:841) → Job.request_stop (jobs.py:137) → Job.stopping (jobs.py:109). نقطه‌های خواندن این فلگ در کل مخزن فقط دو جاست». جدول چهار حلقه: executor بین دستورالعمل‌ها ✅ (executor.py:455–456)؛ toolchain/install بین stepها ✅ (toolchain.py:343، 357)؛ «مرحلهٔ blueprint — _run_units و حلقهٔ ۱۰ stage ❌ هرگز (rg "stopping|stop" blueprint_engine.py → فقط کامنت‌ها؛ build_blueprint پارامتر stop ندارد و session هم job را به آن نمی‌دهد — session.py:597–602 فقط progress=_stage_reporter می‌دهد که فقط لاگ/شمارنده است)»؛ «مرحلهٔ proposal — build_proposal/apply_change ❌ هرگز (session.py:517–542 فقط progress پاس می‌شود؛ امضای build_proposal (proposal_engine.py:921) callback توقف ندارد)». نتیجهٔ عملی: «فاز blueprint به‌خودی‌خود "ده‌ها کال، یک مرتبه بزرگی بیشتر از proposal" است (blueprint_engine.py:63–65) و تا تمام/budget نشود برنمی‌گردد؛ در این مدت: (۱) دکمهٔ توقف هیچ اثری ندارد، (۲) Session.stop() فوراً "متوقف شد" جواب می‌دهد (session.py:846–847)، (۳) در پایان، job با وجود اجرای کامل تا آخر، state=STOPPED می‌گیرد (jobs.py:232). ادعای متن UI دقیقاً برعکس است: chat.html:301–305 "the cooperative stop points are already checked inside every stage" و app.py:531–534. این دروغِ UI است → C1». راه‌حل ارزان: «هر unit = ۱ کال و checkpoint بعد از هر unit هست؛ افزودن should_stop به build_blueprint/_run_units + پاس‌دادن job.stopping در session، توقف "تا پایان unit جاری" می‌دهد و هیچ کارِ پرداخته‌شده‌ای نمی‌سوزد».
- **ه) دو runner (خطوط ۱۰۹-۱۲۱):** جدول ۷ بُعدی مقایسه. «حکم: premise "دو runner با منطق مشابه" درست‌نماست اما در بدنه غلط است — این دو دو شغل متفاوت‌اند و ادغام‌شان معنای معماری ندارد؛ تنها تکرار واقعی، همان ۶ خط boilerplate کنسول در ۴ runner است (۲۴ خط؛ استخراجش ممکن است ولی سودش ناچیز است). اگر بودجه‌بندی زمانی در میان باشد: از ادغام صرف‌نظر شود».

### «یافته‌ها» (خطوط ۱۲۳-۱۴۰) — ۱۴ ردیف
- **C1 chat.html:301–305 + app.py:531–534 (مجری غایب: blueprint_engine کل فایل بدون شناسهٔ stop؛ session.py:597–602 و 517–542)** — «دکمهٔ توقف در مراحل proposal و blueprint اثری ندارد؛ UI ادعای "بررسی توقف در همهٔ stageها" می‌کند و Session.stop() بلافاصله "متوقف شد" می‌گوید؛ job در پایان با state=STOPPED (jobs.py:232) می‌رسد در حالی که تا آخر اجرا شده و کال خرج کرده. این همان خانوادهٔ "دروغ UI" است که فاز ۵ دستورالعمل نجات ادعا کرده بود بسته شده»؛ پیشنهاد: should_stop به هر دو موتور + اصلاح متن‌ها.
- **C2 test_runner (کل) + ci.yml:24 + pyproject** — «خودآزمایی ۲۲۱چکیِ موتور یتیم؛ pytest هیچ تست مستقیمی برای blueprint_engine.validate و ۹ سازندهٔ stage ندارد؛ ۱٬۷۷۱ خط تستِ سالم عملاً کد مردهٔ سازمانی است»؛ پیشنهاد: «tests/test_engine_selftest.py که توابع offline را درون‌پروسس صدا بزند و خروجی fail-free را assert کند — این همان MVP ۱ است».
- **C2 blueprint_engine (کل)** — «۲٬۲۶۴ خط با ۴ مسئولیت ناسازگار ... نقطهٔ جنگ mergeهای آینده»؛ پیشنهاد: تجزیهٔ ۴ماژولی جدول بالا با فاساد re-export.
- **C2 reference_rom (کل) + test_runner.py:44** — «زیرساخت توسعه داخل src/، در wheel، تنها مصرف‌کنندهٔ تولیدی دموی --reference؛ مرز محصول/آزمایش مخدوش»؛ پیشنهاد: انتقال + تصمیم صریح.
- **C3 blueprint_engine.py:59** — «SCRIPT_DIR مرده — تنها ارجاع در کل src/tests همین تعریف»؛ حذف.
- **C3 reference_rom.py:1151–1153** — «progress.completed کلیدهایی خارج از دایرهٔ واژگان unit ("classes","methods","enums","inventory","tables","api","use_cases" به‌جای class:X, methods:X:0, ...) — probe: ۷ از ۱۰ کلید نام‌unit نیست؛ طراحی ROM معادل ۵۱ unit واقعی. اگر روزی روی فایل ROM رزومه شود، remaining_units (:2015) کارِ انجام‌شده را ۴۱ unit گزارش می‌کند و رزومه همه‌چیز را دوباره می‌خرد»؛ پیشنهاد: هم‌ترازی یا docstring «نمایشی».
- **C3 blueprint_engine.py:501 (در برابر 562–569، 878–889، 1010–1037، 1483–1486، 1510–1511)** — «کامنت "apply_result روی main thread است، پس قفل لازم نیست" ناقص: تردworkerها هم data را می‌خوانند در حالی که main append/rebind می‌کند؛ امروز زیر GIL بی‌خطر، اما قراردادِ نوشته‌شده غلط است و اولین جابه‌جایی به iterate-over-dict آن را می‌شکند»؛ پیشنهاد: «کامنت اصلاح شود به قرارداد دقیق: mutationها فقط append/rebind اند و workerها فقط می‌خوانند؛ ممنوع: iterate روی dictهای mutable هنگام کار موازی».
- **C3 blueprint_engine.py:1913 و 1936** — «next(...) بدون default؛ StopIteration از توری except (KeyError, TypeError, ValueError) در _run_units:563 عبور می‌کند و کل build را می‌اندازد؛ امروز غیرقابل‌رسیدن، پتکِ آمادهٔ رگرسیون»؛ next(..., None) + AIError.
- **C3 blueprint_runner.py:143–144** — «proposal تأییدنشده با یک هشدار ساخته می‌شود ("building from it anyway")؛ در web، تأیید گیت است؛ CLI از آن عبور می‌کند و می‌تواند کال بسوزاند»؛ فلگ --yes-unconfirmed.
- **C3 test_runner.py:44 و :46** — «خروجی موقت داخل درخت پکیج؛ results هم state سراسری ماژول؛ شمارش‌ها در import دوباره جمع می‌شوند»؛ tempdir + context.
- **C3 test_runner.py:1481–1484 vs proposal_engine.py:198–201** — «_script_share دو نسخهٔ مستقل و docstring خط ۱۵۵۱–۱۵۵۲ مدعی "جلوگیری از واگرایی" — همان واگرایی که ادعا شده دور زده شده»؛ export تابع.
- **C3 test_runner.py:1603** — «آستانهٔ سحرآمیز score >= 90 روی خروجی AI در همان دفترِ چک‌های قطعی، بدون برچسب "وابسته به مدل"؛ سبزی این چک سهم جوی است نه رگرسیون؛ گزارش موتور را بی‌اعتبار می‌کند»؛ برچسب AI-DEPENDENT یا جداسازی از exit code.
- **C3 tests/conftest.py:8 و 112** — «docstring هنوز می‌گوید "eighty-one instructions" — عدد افسانه‌ای که ایجنت A منشأش را زد (ROM واقعی standard = ۸۴)»؛ «84» + منبع شمارش.
- **C3 چهار runner (blueprint_runner.py:30–34، test_runner.py:37–41، proposal_runner.py:17–21، compiler_runner.py:36–40)** — «بلوک ۶خطی reconfigure(utf-8) عیناً تکرار شده؛ ۴نقطهٔ تغییر برای یک اصلاح واحد»؛ یا helper مشترک در lib.py یا تصمیم آگاهانهٔ ماندن.

### «آمار خوانش» (خطوط ۱۴۲-۱۵۷)
«4/4 ماژول (۵٬۴۱۲/۵٬۴۱۲) • توابع بررسی‌شده: 114 (blueprint_engine ۸۱+۱ کلاس، test_runner ۲۰، reference_rom ۱۰، blueprint_runner ۳) • ادعاهای راستی‌آزمایی‌شده با اجرا/rg: ۱۳»: (۱) baseline pytest 221؛ (۲) test_runner --offline → «Checks: 221 Passed: 221 Failed: 0» با ۰ کال؛ (۳) python -m lazarus.engine.reference_rom → «20 classes / 4 tables / 13 endpoints / 4 screens / 1 use cases، validate ok»؛ (۴) blueprint_runner --report بدون فایل → «fallback تمیز به blank»؛ (۵) probe (scripts/probe_zone2.py، کامیت‌نشده): «دیوار 429 روی ۵۰ unit درست در سقف QUOTA_WALL+MAX_WORKERS=۶ فراخوانی ایستید + retried=۲۰ در ران بعد»؛ (۶) probe ناهم‌ترازی progress.completed (۷/۱۰؛ ROM=۵۱ unit)؛ (۷) census مرجع با rg؛ (۸) rg صفر شناسهٔ توقف در blueprint_engine؛ (۹) rg صفر فراخوانندهٔ test_runner؛ (۱۰) rg SCRIPT_DIR مرده؛ (۱۱) rg صفر importlib/subprocess/exec در test_runner؛ (۱۲) rg صفر فراخوانی validate( در tests/؛ (۱۳) «بررسی مشکوک‌ترین یافته تا خرطوم: "branches: ain]" در ci.yml در سند نیست — bytes واقعی git blob "branches: [main]" است؛ نمایش ابزار دوجین کاراکتر [m را بلعیده بود. یافته نیست، برای پرهیز از false positive در جلسه ثبت شد».

### «پیشنهاد ساده‌سازی MVP» (خطوط ۱۵۹-۱۶۸)
(۱) «سیم‌کشی خودآزمایی موتور به CI — tests/test_engine_selftest.py که ۶ تابع offline را صدا بزند و fail بودن results را assert کند (+ گزینهٔ آگاهانه برای SCENARIOS به‌صورت job شبانهٔ دستی). هزینه ~۱ ساعت، صفر تغییر کد تولید»؛ (۲) «پارامتر should_stop برای دو مرحلهٔ تاریک — امضا + چک پیش از submit و بین stageها؛ معادل برای build_proposal؛ session job.stopping را پاس می‌دهد؛ کامنت‌های chat.html و app.py اصلاح. هزینه ~۲ ساعت + ۳ تست (توقف بین unit، رزومهٔ پس از توقف، توقف مرحلهٔ proposal)»؛ (۳) «تجزیهٔ blueprint_engine به ۴ ماژول طبق جدول بالا با فاساد re-export؛ هم‌زمان SCRIPT_DIR حذف و کامنت :501 اصلاح. هزینه ~۱ روز کد + وابسته به MVP ۱ برای گارد». ضمیمه: «(انتقال reference_rom به tests/ به‌عنوان بخشی از MVP ۳ قابل گنجاندن است ولی بر اساس حکم بخش "ب"، تصمیمش به جلسهٔ تیم واگذار شد)».

### «سؤال‌های باز» (خطوط ۱۷۰-۱۷۷)
شش سؤال: (۱) «SCENARIOS و change-flow به job شبانهٔ دستی با artifact گزارش تبدیل شود یا حذف؟ verdict فعلی: گیت نیست و نباید در exit code موتور با چک‌های قطعی جمع شود»؛ (۲) «مالکیت فیکسچر: tests/ یا engine/roms/ چون compiler_runner --reference به‌عنوان دموی فروش استفاده‌اش می‌کند؟»؛ (۳) «آیا wheel باید هارنس تست و runnerهای CLI را حمل کند؟ (pyproject فعلی کل lazarus.* را بسته می‌کند)»؛ (۴) «توقف در blueprint: "پایان unit جاری" کافی است یا توقف فوری؟ فوری یعنی سوزاندن کالِ نیمه‌کاره — با بودجهٔ API سازگار نیست»؛ (۵) «برای ایجنت D: Session.stop فعلاً پاسخ مثبت فوری می‌دهد؛ آیا تا رفع C1، پیام به "توقف تا پایان مرحلهٔ جاری..." تغییر کند (صداقت موقت بدون تغییر موتور)؟»؛ (۶) «برای ایجنت C: build_blueprint هیچ مسیر یادداشت کلان (revision) ندارد و session.py:650–653 صادقانه می‌گوید؛ آیا این شکاف محصول در MVP می‌گنجد یا به بعد موکول شود؟».

## ۶) پوشش ترتیبی فایل (هیچ بازه‌ای جا نیفتد)

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱-۵ | هدر + یادداشت A + دامنه | تعیین هویت بازخوانی مستقل |
| ۷-۱۶ | خلاصهٔ اجرایی + نکتهٔ مثبت | قضاوت کلان |
| ۱۸-۳۰ | نقشهٔ جریان ۱۰-stage | مأموریت نقشه |
| ۳۲-۶۲ | کالبدشکافی A–R + حکم طول + طرح ۵ ماژولی | مأموریت تجزیه (عمیق‌تر از گزارش اصلی) |
| ۶۴-۷۸ | مأموریت «ب» reference_rom با جدول مصرف‌کنندگان | پاسخ اجباری briefing |
| ۸۰-۹۲ | مأموریت «ج» test_runner (جدول حکم + ۴ واقعیت) | تئاتر یا واقعی؟ |
| ۹۴-۱۰۷ | مأموریت «د» نقاط توقف + راه‌حل ارزان | مأموریت stop |
| ۱۰۹-۱۲۱ | مأموریت «ه» مقایسهٔ دو runner | مأموریت ادغام |
| ۱۲۳-۱۴۰ | جدول ۱۴ یافته (۱ C1 + ۳ C2 + ۱۰ C3) | محتوای اصلی |
| ۱۴۲-۱۵۷ | آمار خوانش + ۱۳ ادعا | DoD + ردّ false positive ci.yml |
| ۱۵۹-۱۶۸ | سه MVP + ضمیمهٔ ROM | ورودی تصمیم |
| ۱۷۰-۱۷۷ | شش سؤال باز (دو تای خطاب به C و D) | هماهنگی بین‌ناحیه‌ای |

## ۷) بازبینی سخت‌گیرانه

- **خط ۹ — «C3=9» در برابر جدول که ۱۰ ردیف C3 دارد:** جدول یافته‌ها ۱ C1 + ۳ C2 + ۱۰ C3 دارد؛ خلاصهٔ اجرایی «C3=9» نوشته و TASKS الف-۵ هم «C3=9» را ثبت کرده — یکی از ردیف‌های C3 جدول (احتمالاً conftest.py:8/112 «eighty-one» که مشترک با T6.3 است) در شمارش کلی نیامده یا به C2-3 ادغام شده. تناقض شمارشی جزئی درون‌سند (C3).
- **خط ۵ — شمار خطوط test_runner ۱٬۷۷۱ در برابر خط ۵۱ِ گزارش اصلی ۱٬۷۷۲:** اختلاف یک‌خطی بین دو گزارش (احتمالاً newline پایانی)؛ بی‌اثر ولی نشانهٔ متد شمارش (C3 ظریف).
- **خط ۱۳۵ — «CLI از آن عبور می‌کند و می‌تواند کال بسوزاند»: درست؛ اما پیشنهاد --yes-unconfirmed هرگز در کد فعلی پیاده نشد (T7.12 تیک خورده با شرح فلگ؛ وضعیت پیاده‌سازی واقعی فلگ در blueprint_runner فعلی باید از کد تأیید شود — نامشخص از سند).**
- **خط ۷۸ — «۵۵٪ ناحیهٔ ۲» و خط ۱۴ «۲٬۹۶۸ خط»: با ۵٬۴۱۲ سازگار (۵۴.۸٪).** صحیح.
- **بند ۱۳ آمار (خط ۱۵۷): بهترین نمونهٔ صداقت فرایندی در کل گزارش‌هاست — «یافته نیست» بودن با استدلال بایتی ثبت شد؛ بعداً crosscheck-A §۴-۱ همان را رسماً بست.**
- **هم‌پوشانی با گزارش اصلی B:** در C1 و selftest کاملاً هم‌نظر (اجماع)؛ در طرح تجزیه (۴ ماژول B در برابر ۵ ماژول A با محتوای متفاوت) تفاوت روش دارد که نهایتاً کد فعلی ترکیبی از هر دو را گرفت (blueprint_store/validate + blueprint_stages + فاساد blueprint_engine؛ ماژول units مستقل ساخته نشد). سند پیش‌بینی «جدول‌ران‌دن stageها» هنوز در کد فعلی انجام نشده (بدهی آینده).
- سایر موارد: یافت نشد.

## ۸) اتصال‌ها

- **چه چیزهایی به آن ارجاع می‌دهند:** `crosscheck-A.md` (خط ۳ و اجماع‌های §۲؛ آمار §۱)؛ `docs/TASKS.md` (پیوست الف-۵: XB-1..XB-14 + ردّ false positive؛ T2.1/T7.1/T7.3/T7.9/T7.12 از اینجا). `REVIEW_PLAN.md` (ناحیهٔ ۲). در `src/`/`tests/` هیچ.
- **چه چیزهایی را ارجاع می‌دهد:** blueprint_engine.py (بلوک‌های A–R با ده‌ها خط: 35، 56–569، 63–65، 486، 501، 563، 592–1601، 1604–1886، 1889–1976، 1913، 1936، 2015، 2018–2264، 2032)، test_runner.py (21–23، 37–41، 44، 46، 67–1435، 434–461، 549–611، 613–635، 1119–1161، 1438–1699، 1481–1484، 1551–1552، 1603، 1740–1767)، reference_rom.py (17–39، 1057–1063، 1151–1153)، blueprint_runner.py (30–34، 36، 143–144، 170)، proposal_engine.py (198–201، 921)، session.py (35، 517–542، 584، 597–602، 621، 650–653، 841، 846–847، 860–880)، app.py (528، 531–534)، jobs.py (109، 137، 232)، toolchain.py (343، 357)، executor.py (455–456)، chat.html (301–305)، conftest.py (8، 106–117، 112، 115–116)، compiler_runner.py (167–168، 292–295)، ci.yml:24، pyproject، test_session.py:481–487/697–736، scripts/probe_zone2.py، git blob.
- **سرنوشت:** MVP1 → `tests/test_engine_selftest.py` ✅؛ MVP2 → T1.1 ✅؛ MVP3 → T7.1 ✅ (PR #55)؛ SCRIPT_DIR → T6.1 ✅؛ کامنت :501 → T6.4 ✅؛ بقیهٔ C3ها → T7.12/T7.9/T7.3.
