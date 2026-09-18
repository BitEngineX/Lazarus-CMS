# فهرست وظایف لازاروس — نسخهٔ ۱ (پس از بازبینی عمیق چهارنفره)

> **منابع این فهرست:** ۷ گزارش بازبینی (`docs/reviews/zone-1..4.md` روی PRهای #1–#3 و #5 + سه بازخوانی مستقل روی PR #4)، گزارش جمع‌بندی متقاطع `docs/reviews/crosscheck-A.md`، و فازهای باقی‌ماندهٔ دستورالعمل نجات. قواعد برنچ/کامیت: `CONTRIBUTING.md`.
> **قانون به‌روزرسانی:** هر تسک با `[x]` تیک می‌خورد فقط وقتی معیارش در کد main است و `pytest -q` (۲۲۱) + خودآزمایی موتور سبزند. ارجاع هر تسک با قالب `فایل:خط (گزارش)` است — گزارش‌ها حکم مأموریت را حفظ می‌کنند.

**آمار:** ۵۴ تسک در ۹ فاز • پوشش‌دهندهٔ ~۱۱۵ یافتهٔ خام هر ۷ گزارش (نگاشت یک‌به‌یک در پیوست الف) • ۶ کارت C1 در GitHub Issues

**کارت‌های GitHub Issues:** TRACKER → [#6](https://github.com/MohannaFateh/Lazarus-CMS/issues/6) • فاز ۰ → [#13](https://github.com/MohannaFateh/Lazarus-CMS/issues/13) • فاز ۱ (C1): T1.1→[#7](https://github.com/MohannaFateh/Lazarus-CMS/issues/7)، T1.2→[#8](https://github.com/MohannaFateh/Lazarus-CMS/issues/8)، T1.3→[#9](https://github.com/MohannaFateh/Lazarus-CMS/issues/9)، T1.4→[#10](https://github.com/MohannaFateh/Lazarus-CMS/issues/10)، T1.5→[#11](https://github.com/MohannaFateh/Lazarus-CMS/issues/11)، T1.6→[#12](https://github.com/MohannaFateh/Lazarus-CMS/issues/12) • فاز ۲→[#14](https://github.com/MohannaFateh/Lazarus-CMS/issues/14) • فاز ۳→[#15](https://github.com/MohannaFateh/Lazarus-CMS/issues/15) • فاز ۴→[#16](https://github.com/MohannaFateh/Lazarus-CMS/issues/16) • فاز ۵→[#17](https://github.com/MohannaFateh/Lazarus-CMS/issues/17) • فاز ۶→[#18](https://github.com/MohannaFateh/Lazarus-CMS/issues/18) • فاز ۷→[#19](https://github.com/MohannaFateh/Lazarus-CMS/issues/19) • فاز ۸→[#20](https://github.com/MohannaFateh/Lazarus-CMS/issues/20)

**تقسیم‌بندی ایجنت‌ها (پروتکل برداشتن کار از GitHub:** [`AGENT_WORKFLOW.md`](AGENT_WORKFLOW.md)**):**

| ایجنت | ناحیهٔ مالکیت | تسک‌ها |
|-------|----------------|--------|
| **A** (هماهنگ‌کننده) | `compiler_engine` `assembler` `isa` `intake` `lib` `paths` `compiler_runner` `proposal_engine` | T0.5، T1.5، T2.2، T3.6، T4.4، T4.5، T5.7، T6.2، T7.3–T7.8 (۱۴) |
| **B** | `blueprint_engine` `blueprint_runner` `test_runner` `reference_rom` | T1.1، T2.1، T3.1، T3.2، T5.8، T6.1، T6.3، T6.4، T7.1، T7.9، T7.12 (۱۱) |
| **C** | `session` `executor` `jobs` `repair` `toolchain` `projects` `editor` | T1.3، T2.3، T2.4، T3.3–T3.5، T4.1–T4.3، T7.2، T7.10، T7.11، T8.1 (۱۳) |
| **D** | `web/app.py` `templates` `runtime` `memory` `config` | T1.2، T1.4، T1.6، T2.5، T5.1–T5.6 (۱۰) |
| مالک پروژه | — | T0.1، T0.3، T0.4 |
| تیم کامل | — | T0.2 (راهبر A)، T8.2 (راهبر A)، T8.3 (هر ایجنت C1های خودش) |

پرامپت شروع هر ایجنت: `prompts/agent-A.md` تا `prompts/agent-D.md` — مالکیت فقط در GitHub اعمال می‌شود (برچسب‌های `agent:*`، کامنت تخصیص روی هر Issue، Milestone فازها).

---

## فاز ۰ — هم‌آوری تیم و تصمیم‌ها (قبل از هر PR کد)

- [x] **T0.1 — مرور و ادغام پنج PR بازبینی**
  مدرک: PRهای #1 (zone2-B)، #2 (zone3-C)، #3 (zone4-D)، #4 (crosscheck-A)، #5 (zone1-A).
  هر PR فقط گزارش md دارد؛ merge ترتیبی نیازی به تغییر کد ندارد. پس از merge، فایل‌های گزارش در main در دسترس همه می‌شود.

- [ ] **T0.2 — جلسهٔ جمع‌بندی روز ۸**
  مدرک: `AGENT_BRIEFING.md` §9؛ `crosscheck-A.md` §7.
  هر ناحیه ۳۰–۴۵ دقیقه ارائه از روی گزارش؛ تصمیم نهایی دربارهٔ فهرست C1 (فاز ۱) و شکل MVP؛ پاسخ به سؤال‌های باز (فهرست کامل ۲۶بندی در پیوست ج — جواب هر سؤال به تسک‌های T4.3، T5.6، T5.7، T6.2، T7.4، T7.8، T7.9 و… گره خورده).

- [ ] **T0.3 — فعال‌سازی branch protection روی main**
  مدرک: `CONTRIBUTING.md` (بخش تنظیمات branch protection).
  حداقل: الزام PR + سبزی CI برای merge؛ پیش از اولین PR کد (فاز ۱).

- [ ] **T0.4 — rotate توکن GitHub**
  مدرک: worklog جلسات قبلی؛ توکن فعلی هم push و هم REST (ساخت Issue/PR) کار می‌کند — اگر جایی لو رفته باشد دسترسی کامل repo دارد. rotate + به‌روزرسانی remote URL.

- [ ] **T0.5 — پر کردن نام واقعی بازبینی‌کنندگان در `docs/REVIEW_PLAN.md`**
  مدرک: `REVIEW_PLAN.md` (جدول تخصیص با «_(نام ۱)_» خالی).

---

## فاز ۱ — فوریت‌های C1 (۶ کارت Issue — پیش از هر چیز)

- [x] **T1.1 — توقف واقعی در فازهای proposal و blueprint** `Issue #7` — PR #29
  مدرک: `blueprint_engine.py:2032-2042` + `session.py:597-602` (zone-2 C1) • `session.py:841-847` + probe «فلگ ست شد، ۳۰/۳۰ واحد اجرا شد» (zone-3 C1) • `session.py:522-542,584-643` + `rg stopping` = ۰ در دو موتور (zone-4 C1) • ادعای متن: `chat.html:292,301-307` + `app.py:531-534`.
  شرح: پارامتر `should_stop` به `build_proposal` و `build_blueprint`/`_run_units`؛ چک پیش از submit هر unit و بین stageها؛ پاس‌دادن `job.stopping` از `_stage_reporter`؛ اصلاح ادعاهای متنی UI/docstring؛ تست: توقف وسط یک stage واقعی + resume بدون سوخت کال (checkpoint-per-unit موجود یعنی هیچ کاری نمی‌سوزد).

- [x] **T1.2 — مرز اعتماد «محتوای تولیدی ↔ پنل ادمین» + بستن مسیر خروج کلید** `Issue #8` (PR #25 — origin جدا + CSP سخت + https/allowlist؛ memo ج۱۶ داخل PR)
  مدرک: `app.py:381-395,801-818` سروِ output با کوک ادمین + زنجیرهٔ `base.html:6` → `POST /api/save-api` → `app.py:642-649` (zone-4 C1-1) • `app.py:620-649` ارسال کلید فعال به هر URL — اثبات اجرایی به `attacker.example` (zone-4-crosscheck C2).
  شرح: سروِ خروجی تولیدی از origin/port جدا (الگوی موجود `runtime.py` برای 5100+) یا حداقل کوک `Path=/admin` + CSP سخت‌تر برای output؛ در `/api/test-model` و `/api/fetch-models` الزام `scheme=https` + هشدار UI «کلید به این URL می‌رود» (+ allowlist اختیاری دامنه در config).

- [ ] **T1.3 — حفظ progress در recompile** `Issue #—`
  مدرک: `session.py:644-646,659-684` + `compiler_engine.py:1762-1777` (zone-3 C1).
  شرح: «نه» در گیت program → «بله» در گیت blueprint → compile نو روی همان `program.json` → پاک‌شدن `status/attempts/todo`ی ~۶۰ کال پولی. فیکس: merge وضعیت‌ها با کلید `addr` در `save_program`/`_compile`، یا قفل recompile وقتی برنامهٔ ناتمام روی دیسک است (تصمیم شکل فیکس: پیوست ج سؤال ۱۱). در همین تسک تکلیف `executor.reset` (فقط-تست) روشن شود.

- [x] **T1.4 — ایمن‌سازی `runtime.stop` در برابر PID recycling** `Issue #10` (PR #22)
  مدرک: `runtime.py:236-243,491-515` (zone-4 C1-2) • شاخهٔ pidfile فقط SIGTERM: `runtime.py:502-512` (zone-4 C3) • `free_port` TOCTOU و `_alive` بدون هویت: `runtime.py:186-203` (zone-4-crosscheck C3).
  شرح: توکن تصادفی در pidfile + صحه‌گذاری `/proc/<pid>/cmdline` پیش از `killpg`؛ زنجیرهٔ SIGTERM→wait→SIGKILL؛ تست PID بازیافت‌شده (حفرهٔ پوشش‌شده در `test_runtime_repair.py:345-350` نبود).

- [x] **T1.5 — قفل رگرسیون CSRF و امنیت وب** `Issue [#11](https://github.com/MohannaFateh/Lazarus-CMS/issues/11)` — PR [#21](https://github.com/MohannaFateh/Lazarus-CMS/pull/21) (۲۳۶ سبز؛ قفل exfil = xfail پیونده‌خورده با #8 تا merge شدن T1.2)
  مدرک: mutation-proven: حذف کامل `csrf_protect` (`app.py:276-297`) → هر ۴۵ تست وب سبز (zone-4-crosscheck C2) • شکاف‌های پوشش: ردّ CSRF، فلگ‌های کوکی، 429 چت، exfil، ۵ روت بی‌تست (zone-4 C2 + جدول سلامت tests).
  شرح: ۴ تست منفی — POST احرازشده بدون توکن→400، فلگ‌های کوکی، 429 یازدهمین پیام چت، «کلید فعال به URL بیرونی نمی‌رود»؛ + پوشش ۵ روت بی‌هیچ تست: `/api/save-depth` `/api/stats` `/api/fetch-models` `/api/remove-model` `/api/save-username`.

- [x] **T1.6 — صداقت UI باقی‌مانده (Active Model + اسلایدهای login)** `Issue #12` (PR #28 — کارت از config.api سمت سرور؛ اسلایدها: memo ج۲۱ روی Issue، منتظر تصمیم)
  مدرک: `api_settings.html:280,92-106` + `app.py:788-797` — کارت همیشه `models[0]` را نشان می‌دهد نه `config.api` (zone-4 C2 + zone-4-crosscheck C1) • `login.html:126-158` — «Zero-retention by design» خلاف `memory.py:44-55`، «Real-time billing» بدون هیچ billing در کد (zone-4-crosscheck C1).
  شرح: کارت Active Model از `config.api` سمت سرور رندر شود؛ اسلایدها حذف یا به ادعاهای قابل‌اثبات («self-hosted»، «کد تولیدی import-check می‌شود») تبدیل شوند (تصمیم متن: پیوست ج سؤال ۲۱).

---

## فاز ۲ — گاردهای رگرسیون و CI

- [x] **T2.1 — سیم‌کشی خودآزمایی موتور به CI** `Issue #14` — PR #32
  مدرک: `test_runner.py` (۲۲۱ چک آفلاین) صفر فراخواننده در src/tests/CI/pyproject/README (zone-2 C2) • `rg "validate\(" tests/` = ۰ (zone-2-crosscheck C2) • `.github/workflows/ci.yml:24` فقط `pytest -q`.
  شرح: یک step در CI (`python -m lazarus.engine.test_runner --offline`) + فایل `tests/test_engine_selftest.py` برای ۶ تابع offline؛ خنثی‌کردن تقارن فریبندهٔ «۲۲۱==۲۲۱». تصمیم SCENARIOS شبانه (پیوست ج سؤال ۶).

- [x] **T2.2 — بازنویسی تنها تسولوژی suite** `Issue #14` (PR #26)
  مدرک: `test_brief_guarantees.py:28-43` — هیچ کد محصولی صدا نمی‌زند، به انتساب‌های خودش assert می‌زند (zone-4 C2 + zone-4-crosscheck C3).
  شرح: تست باید `build_brief`/`_bind_stack_to_profile` واقعی را با reply جعلی صدا بزند (الگوی ۵ تست واقعیِ دیگرِ همان فایل).

- [x] **T2.3 — پوشش رفتاری editor و گیت‌های proposal** (#23)
  مدرک: editor `rollback/undo/revert_to/mark/delete` صفر فراخوانندهٔ محصولی، `rg validate(` و گیت‌ها در tests/ = ۰ (zone-3 C2 پوشش + zone-3-crosscheck C2).
  شرح: `test_editor.py` (confined/atomic/room/journal) و `test_proposal_gates.py` (`gate_answer`/`run_gates`/`audit`/`apply_change`/`render_markdown`) با سبک fixture-driven موجود.

- [x] **T2.4 — تست جدولی واژگان گیت** (#24)
  مدرک: `intake.py:525,528` در برابر `session.py:60-77` — «نعم» عربی → درخواستِ تغییر پولی `apply_change` (probe؛ zone-3-crosscheck C1).
  شرح: تستی که هر cannedِ هر زبان که می‌گوید «اكتب X» را با مجموعه‌های `_YES/_NO/_BACK` cross-check کند — «اكتب X در canned ⟹ X ∈ _YES». مکمل ساختاری T7.2.

- [ ] **T2.5 — تصمیم و (در صورت تأیید) تست یکپارچهٔ import_check روی خروجی کامل**
  مدرک: StubModel فایل‌ها را از خود assertionها می‌سازد (`conftest.py:42-74`)؛ پوشش import_check فقط روی درخت دستی ۴فایلی (`test_runtime_repair.py:116-151`) (zone-4-crosscheck سؤال ۷ + دبیری tests).
  شرح: یک تست با StubModel که درخت کامل بسازد و `runtime.import_check` را اجرا کند — ارزش/سنگینی‌اش در جلسه تصمیمگیری شود.

---

## فاز ۳ — اقتصاد بودجه (جلوگیری از سوخت بی‌اجازهٔ کال)

- [x] **T3.1 — refund/sharچ `calls_used` هنگام دیوار quota** `Issue #15` — PR #38
  مدرک: `blueprint_engine.py:534` + `:524-529` — شارژ هنگام submit، raise بدون کال واقعی؛ probe: ۶ فراخوانی واقعی / ۲۰ شارژشده (۳.۳×) (zone-2 C2).
  شرح: متد `Budget.refund()` یا شارژ پس از خروج worker؛ `calls_used` امروز به کاربر نمایش داده می‌شود (`blueprint_report` :2001، `blueprint_runner.py:103`).

- [x] **T3.2 — گیت `MAX_UNIT_ATTEMPTS` برای واحدهای context و architecture** `Issue #15` — PR #38
  مدرک: `blueprint_engine.py:2093-2108,2117-2131` در برابر `:72-75` و `:509`؛ probe: سه resume پیاپی با context خراب → attempts=3 > سقف ۲ و هنوز retry (zone-2 C2).
  شرح: همان گیت `_run_units` برای دو stage تک‌واحدی + ثبت در `exhausted_units` تا `session.py:623` «تاکل‌ناپذیر» را با quota اشتباه نگیرد.

- [x] **T3.3 — `attempts += 1` برای دستورهای VERIFY خراب** (#27)
  مدرک: `executor.py:609-612` در برابر `61-66` — reply غیر JSON فقط FLAWED، attempts هرگز بالا نمی‌رود؛ هر resume یک call می‌سوزد (zone-3 C2).

- [ ] **T3.4 — سیاست retirement در repair (تصمیم + اجرا)**
  مدرک: `repair.py:351,137-163` attempts دائمی و persist، هیچ resetی در کد نیست (zone-3 C2) • `repair.py:29` docstring «دو شکست پیاپی» خلاف کد (zone-4 C2) • اقتصاد کل: ۱۵ کال/install، pip/npm هرکدام تا ۶ (zone-4-crosscheck C2).
  شرح: تصمیم محصول (پیوست ج سؤال ۱۳): TTL یا reset با build موفق/تغییر فایل یا دستور documented؛ docstring هم‌تراز شود؛ راه نجات `repair_state.json` مستند شود.

- [x] **T3.5 — بستهٔ اقتصاد toolchain/repair** (#42)
  مدرک: عدم تقارن حلقهٔ repair برای tests — سقف واقعی ۳ فایل در برابر ~۱۵ import (`toolchain.py:393-399` vs `379-385`) (zone-4 C2) • برش ۱۲k فایل بزرگ در repair (`repair.py:381,388`) (zone-4 C2) • اجرای دوبارهٔ check بعد از repair موفق (`toolchain.py:345-351`) و `repair_state.json` با `write_text` غیراتمیک (`repair.py:157-163`) (zone-4-crosscheck C3).
  شرح: helper مشترک حلقهٔ progress-driven برای مرحلهٔ tests؛ رزرو بودجهٔ import در برابر pip/npm؛ فایل >۱۲k یا ردّ با پیام یا بازهٔ حول traceback؛ استفاده از آخرین outcome؛ نوشتن اتمیک state.

- [ ] **T3.6 — صداقت quick در برابر standard**
  مدرک: quick فقط در compile+install واقعی است؛ proposal/blueprint در هر دو عمق یکسان (`compiler_engine.py:1703-1732`؛ `build_proposal` depth ندارد) (zone-3 C2) • جدول تفاوت + label «~5 min» در `settings.html:119` (zone-3-crosscheck C2).
  شرح: تصمیم (پیوست ج): blueprint کوتاه برای quick (واحدهای backend-core) یا اصلاح صادقانهٔ انتظار UI؛ «نیمهٔ دوم سریع می‌شود».

---

## فاز ۴ — گیت‌های صحت و زخم NameError

- [x] **T4.1 — بستهٔ چهار پچ گیت import/decorator (اثبات‌شده با probe)** (#31)
  مدرک: `executor.py:757-809` — plain `import x.y` هیچ‌جا چک نمی‌شود + فایل ریشه‌ای کل گیت مطلق را skip می‌کند • `executor.py:845-883` — false positive برای `from package import submodule` • `executor.py:265-306` — نام bind‌شده در بدنهٔ تابع به‌عنوان دکوراتور پذیرفته می‌شود (zone-3 C2؛ probe T1-T4).
  شرح: الگوی `^\s*import\s+X(\.Y)+` به اسکن اضافه شود؛ ریشهٔ package از writes پروفایل؛ پذیرش alias وقتی `editor.exists(target + ".py")`؛ decorator rootها فقط از bindهای سطح ماژول. هر پچ <۱۰ خط.

- [x] **T4.2 — گریت سطح-ماژول (کلاس B)** (#34)
  مدرک: `bp = admin_blueprint` در سطح ماژول از هر سه گیت رد می‌شود — فقط بعد از پایان build با import_check دیده می‌شود (zone-3-crosscheck C2، probe 1).
  شرح: نام‌های `ast.Name(Store)` سطح ماژول با boundها مقایسه شوند (همان منطق `_undefined_decorators` بدون قید دکوراتور) — ارزان و در لحظهٔ نوشتن فایل.

- [ ] **T4.3 — تصمیم کلاس A/F (نام در بدنهٔ تابع؛ import در JSX)**
  مدرک: probe 1 — کلاس A تا اولین request کاربر (smoke فقط `/__alive`) و کلاس B تا پایان build نامرئی‌اند؛ star-import و import در JSX گیت ندارند (zone-3-crosscheck C2 + سؤال ۶).
  شرح: تصمیم جلسه: ارتقای `run_tests` تولیدشده به لایهٔ اصلی (تست‌های سمی smoke برای هر endpoint) یا پذیرش ریسک با مستند.

- [ ] **T4.4 — تکلیف گیت `usecase_executable` (داده یا حذف)**
  مدرک: `compiler_engine.py:170-171` — `rom:usecase.*` ساخته می‌شود، ۰ خواننده در هر ۳ عمق؛ `isa.py:260-261` گیت می‌پرسد بدون دیدن داده؛ `assembler.py:509-529` renderer ندارد (zone-1 C2).
  شرح: یا reads گیت release به `rom:usecase.*` وصل + renderer اضافه شود، یا گیت از `CHECKS` حذف و در سند ثبت شود — «تئاتر تأیید» اعتبار ۸ گیت دیگر را هم زیر سؤال می‌برد.

- [x] **T4.5 — شفافیت حذف‌ها و هیوریستیک‌های نام‌محور** `Issue #16` (PR #35)
  مدرک: `compiler_engine.py:809-816` — endpointهای نامتطبیق screen بی‌صدا حذف → مدل حدس می‌زند → 404 (zone-1 C2) • `compiler_engine.py:819-822` + `assembler.py:593-600` — نتایج هیوریستیک substring ثبت نمی‌شوند (zone-1 C3).
  شرح: مچ‌نخورده‌ها به `notes.gap` + متن خام call در پرامپت صفحه؛ نتیجهٔ تصمیم هیوریستیک‌ها در operands ثبت شود تا قابل ممیزی باشد.

---

## فاز ۵ — وب، امنیت و صداقت باقی‌مانده

- [ ] **T5.1 — کوکی و استقرار**
  مدرک: `SESSION_COOKIE_SECURE` ست نمی‌شود + اجرای فقط-HTTP با dev server (`app.py:250-251`، `__main__.py:76`) (zone-4 C3 + zone-4-crosscheck C2) • `trust_proxy=True` + XFF جعلی = باکت تازه (جدول امنیتی).
  شرح: فلگ شرطی (تشخیص scheme) + سند reverse proxy/TLS در README + سند سیاست trust_proxy (تصمیم: پیوست ج سؤال ۲۰).

- [x] **T5.2 — هاردنینگ auth و صفحات ادمین** (PR #36 — logout با POST+توکن، قفل LoginGuard، سوزاندن PBKDF2، X-Frame-Options)
  مدرک: `GET /logout` بدون CSRF (`app.py:452-455`) • `LoginGuard` بدون قفل روی threaded=True — اثبات با inspect (`app.py:96-154`) • تایمینگ username (`config.py:117-122`) • بدون X-Frame-Options (`app.py:372-377`) (zone-4 C3 + zone-4-crosscheck C2/C3).
  شرح: logout با POST+توکن؛ همان قفل TokenBucket برای LoginGuard؛ PBKDF2 روی هش الکی برای یکسان‌سازی تایمینگ؛ یک هدر در after_request.

- [ ] **T5.3 — هویت پایدار برای مدل‌های ذخیره‌شده**
  مدرک: `app.py:614-658,690-717,730-741` — stale index مدل اشتباه را فعال/حذف می‌کند؛ `remove_model` بی‌حذف هم `{"ok": true}` (اثبات اجرایی) (zone-3 C2 + zone-4 C3) • probe 2: `{"model_index": true}` (bool) مدل ۱ را فعال کرد؛ `"0"`/`1.0` سقوط بی‌صدا به مدل فعال؛ `or` کلید خالی را با کلید فعال می‌پوشاند (`app.py:627-635,701-708`) (zone-3-crosscheck C2).
  شرح: id پایدار (uuid یا hash name+url) برای هر مدل؛ `isinstance(idx, int) and not isinstance(idx, bool)` + خطای صریح به‌جای fallback؛ ok شرطی به حذف واقعی؛ `if "key" in saved` به‌جای `or`.

- [x] **T5.4 — کاتالوگ خطای کاربر** (PR #33 — مترجم bounded + errorhandler(500)؛ ج۱۵ در PR)
  مدرک: چهار مسیر استثنای خام — `app.py:517-519` (`❌ خطا: {e}` بدون errorhandler سراسری)، `jobs.py:224-231` → `app.py:587-589` (`❌ {job.error}`)، `app.py:611-612,657-658` (`str(e)` شبکه) (zone-3 C2 + zone-4 C3).
  شرح: `errorhandler(500)` + ترجمهٔ bounded کلاس‌های شناخته‌شده (AIError/ExecutionError/CompileError)؛ traceback فقط در job log.

- [x] **T5.5 — بهداشت state و حافظه** (PR #30 — سقف TokenBucket، prune در finished()، ثبت id فقط با متن، قرارداد .broken برای Memory)
  مدرک: `TokenBucket._buckets` هرگز پاک نمی‌شود — اثبات ۳۰۰۰ IP→۳۰۰۰ ورودی (`app.py:157-175`) (zone-4 C2) • `jobs._prune` فقط در `start()` (`jobs.py:234-240`) • `_collect_finished` ثبت با رشتهٔ خالی → خط مکالمه گم (`app.py:195-207,340-353`) • `memory.py:27-30,44-61` JSON خراب → 500 ابدی (zone-4 C2/C3).
  شرح: الگوی `RECORDED_MAX`/OrderedDict برای باکت‌ها؛ prune در `finished()`؛ ثبت id فقط بعد از متن واقعی؛ قرارداد read_json/backup مثل config برای Memory.

- [ ] **T5.6 — lifecycle سایت زندهٔ تولیدشده**
  مدرک: `runtime.stop` صفر فراخوانندهٔ بیرونی (`rg`)؛ سرور با `start_new_session=True` outlives می‌کند (`runtime.py:491,460`) (zone-4-crosscheck C2).
  شرح: route ادمین `POST /api/stop-site` → `runtime.stop` + نمایش وضعیت در admin؛ تصمیم reuse/kill بین buildها (پیوست ج سؤال ۲۲).

- [ ] **T5.7 — پیش‌فرض endpoint fail-closed**
  مدرک: `lib.py:30-31` — `DEFAULT_URL` ثالث (opencode.ai) + مدل پیش‌فرض هاردکد؛ پرامپت‌های حاوی طراحی محصول بدون انتخاب کاربر به آن می‌روند (zone-1 C2).
  شرح: پیش‌فرض خالی + AIError راهنما؛ URL فقط از env/تنظیمات ادمین (تصمیم: پیوست ج سؤال ۵).

- [x] **T5.8 — فونت self-host** `Issue #17` — PR #39
  مدرک: `base.html:8`، `login.html:7`، `setup.html:7` — بارگیری از fonts.googleapis.com؛ تناقض با ادعای Privacy (zone-4 C3).
  شرح: فونت‌ها داخل بسته؛ حذف وابستگی CDN (ابزار لوکال/آفلاین).

---

## فاز ۶ — مرده‌زدایی، اعداد و اسناد (playbook فاز ۶)

- [x] **T6.1 — حذف مرده‌های تأییدشده (شمارش rg = ۰ یا فقط-تست)** `Issue #18` — PR #43
  مدرک: `executor.reset` (`executor.py:886-891`؛ فقط `test_executor.py:143`)، `USEFUL_KINDS` (`intake.py:50`)، `ToolchainError` (`toolchain.py:57`)، `projects.listing` (`projects.py:190`)، چهار متد Memory (`memory.py:63-86`)، `Job.tail` (`jobs.py:131`، فقط test)، `SCRIPT_DIR` (`blueprint_engine.py:59`)، شاخهٔ `fs:` اسمبلر (`assembler.py:1012-1016`)، `write()` در reference_rom (`:1170-1181`) (zone-1/2/3/4 + هر دو crosscheck).
  شرح: حذف با یک PR به‌همراه تست‌های وابسته؛ تصمیم سرنوشت `proposal_runner.py` (۵۱۵ خط + حافظهٔ سوم + واژگان واگرا — product یا حذف/انتقال به examples؛ پیوست ج سؤال ۱۲) در همین PR یا جدا.

- [ ] **T6.2 — تکلیف `depth="demo"`**
  مدرک: `compiler_engine.py:949-979,1707-1720` + rule پروفایل `flask_react_sqlite.py:462-476` — از هیچ ورودی قابل دسترس نیست؛ session/app فقط standard/quick (zone-3 C2 + zone-4 C3 + سلف zone-1).
  شرح: حذف (~۴۰ خط + rule) یا اتصال به `/api/save-depth` — تصمیم جلسه (پیوست ج سؤال ۱۸)؛ تست‌های ناحیهٔ ۳ به‌روز شوند.

- [x] **T6.3 — پاک‌سازی اعداد افسانه‌ای** `Issue #18` — PR #43
  مدرک: «۸۱ دستور» در `assembler.py:4,91` • `conftest.py:8,112` • `executor.py:6,25` • «75 model calls» در `jobs.py:4` و `toolchain.py:4` — واقعیت: standard=۸۴/۲۷ opcode، quick=۴۷/۱۸ (سرشماری zone-1) (zone-1/2/3/4 + crosscheck‌ها).
  شرح: عدد ثابت از داک‌استرینگ‌ها حذف یا «per program.json»؛ چک templates و skills.md برای بقایای «۸۱»؛ منبع شمارش در docstring ارجاع شود.

- [x] **T6.4 — اسناد نادرست و بهداشت‌های وب کوچک** `Issue #18` — PR #43
  مدرک: کامنت نویسندهٔ دومِ غلط (`paths.py:60-61`) • help گمراه‌کنندهٔ `--lenient` (`compiler_runner.py:241-242`) • docstring ناقص قفل/هم‌روندی (`blueprint_engine.py:500-501`) • `route /` همیشه `sites=[]` (`app.py:381-387`) • `_prune_empty` دایرکتوری‌های کاربر (`toolchain.py:270-277`) • skills.md بی‌خواننده (بدهی تاریخی worklog 3-c) (zone-1/2 + crosscheck‌ها).
  شرح: اصلاح/حذف تک‌تک؛ prune فقط داخل مسیرهای manifest؛ skills.md حذف یا خواننده بگیرد (تصمیم جلسه).

---

## فاز ۷ — معماری، قراردادها و ساده‌سازی

- [x] **T7.1 — تجزیهٔ `blueprint_engine.py` به ۴ ماژول + فاساد re-export** `Issue #19` (PR #55)
  مدرک: کالبدشکافی ۸ بلوک با خط (zone-2 C2/MVP3) • جدول نام دقیق توابع هر ماژول (zone-2-crosscheck MVP3).
  شرح: `blueprint_store` (~۲۹۰L: مخزن checkpoint + Budget + پرس‌وجو) • `blueprint_units` (~۲۰۰L: `_run_units` + رسترها + دیوار quota) • `blueprint_stages` (~۱٬۰۵۰L: ۹ جفت build_X/_apply_X stateless) • `blueprint_validate` (~۳۸۰L: ۷ `_check_*` + validate + repair) • فاساد ~۳۰۰L با re-export تا `session.py:35` و `blueprint_runner.py:36` نشکنند. پیش‌نیاز: T2.1 (گارد)؛ هم‌زمان `SCRIPT_DIR` حذف و کامنت `:501` اصلاح (T6.1/T6.4).

- [x] **T7.2 — واژگان مشترک گیت‌ها (ریشه‌کن‌کردن واگرایی «نعم»)** (#44)
  مدرک: `session._YES` (۷۷ واژه) vs `proposal_runner._YES` (۳۹) با ۹+۱۳ واژهٔ یک‌طرفه؛ `_LADDER` کپی حرف‌به‌حرف (`session.py:53,98-104` vs `intake.py:535`) (zone-3 C3) • «نعم» C1 (zone-3-crosscheck).
  شرح: ماژول کوچک `gates_vocabulary` با `_YES/_NO/_BACK/_FILLER/canned`؛ import در session/intake/proposal_runner (یا حذف runner طبق T6.1)؛ T2.4 آن را قفل می‌کند.

- [x] **T7.3 — ابزارهای مشترک و پایان importهای خصوصی** `Issue #19` (PR #46)
  مدرک: `_atomic_write/_contains/_PLACEHOLDERS` خصوصی از proposal_engine در blueprint_engine (`:52-54`) و editor (`:38` وارونه) (zone-2 C3 + zone-3 C3) • literalهای `PROTECTED` (tokens/contract/serve.py) در سه ماژول (`flask_react_sqlite.py:79-80`، `repair.py:72-73`، `runtime.py:49`) (zone-4 افقی) • بلوک `reconfigure(utf-8)` ×۴ runner • `SECTIONS` هاردکد در `compiler_runner.py:69` (zone-1 C3).
  شرح: `_atomic_write` به core/lib؛ `PROTECTED_FILES` واحد؛ helper مشترک کنسول؛ `isa.SECTIONS` import شود.

- [ ] **T7.4 — پروفایل‌محوری (بستن راه «پروفایل دوم دروغ محبت‌آمیز»)**
  مدرک: `_ROLES` هاردکد Flask/React (`assembler.py:891-900`) (zone-1 C2) • `_REACT` کپی دستی BOOTSTRAP (`compiler_engine.py:1713-1714`) (zone-1 C3) • ~۱۵ attribute duck-typing + متن «Flask + React + SQLite» در `_bind_stack_to_profile` + serve/publish هاردکد (zone-4-crosscheck C2).
  شرح: ROLE به پروفایل (مثل RULES)؛ `_REACT` از `profile.BOOTSTRAP`؛ تصمیم جلسه (پیوست ج سؤال ۱): Protocol/dataclass رسمی پروفایل + serve/publish به‌عنوان داده، یا تک‌پروفایل و حذف ادعا از داک.

- [x] **T7.5 — determinism واقعی program.json** `Issue #19` (PR #37)
  مدرک: `compiler_engine.py:8-10` ادعای byte-identical vs `:1767,:1792` — `compiled_at/checked_at` با زمان محلی؛ تست ماسک: بدون این دو، خروجی بایت‌یکسان (zone-1 C2).
  شرح: timestampها به سایدکار یا حذف؛ گردش‌کار diff-based که داک بر آن استوار است کاربردی می‌شود.

- [x] **T7.6 — قرارداد ISA کامل** `Issue #19` (PR #41، انباشته روی #37)
  مدرک: `est_tokens` emit می‌شود ولی در `REQUIRED_FIELDS` نیست (`isa.py:280` + `compiler_engine.py:1661`) • سقف `issues[:200]` بدون truncated (`compiler_engine.py:1793`) • EMIT_UTIL/SEED/ROUTER/TEST/INIT_* فقط describe یک‌خطی می‌بینند (`assembler.py:686-687,829-830`) (zone-1 C3).
  شرح: فیلد به قرارداد بیاید یا حذف؛ شمار کل + `truncated:true`؛ رندر امضای متدها مثل EMIT_SERVICE.

- [ ] **T7.7 — مستندسازی/env-کردن ثابت‌های جادویی**
  مدرک: جدول ثابت‌های zone-1 — `SPLIT_THRESHOLD=2000` (`isa.py:231` بی‌منبع)، کف estimate=200 (`compiler_engine.py:341`)، `_ITEM_COST` ۱۱جفت (`:349-361` فقط ADMIN_PAGE توجیه دارد)، backoff 20s/60s (`lib.py:275,301-303`).
  شرح: هر عدد یک خط «چرا» یا کالیبراسیون از دادهٔ واقعی؛ SPLIT_THRESHOLD و سقف‌ها env-پذیر (تصمیم: پیوست ج سؤال ۴).

- [ ] **T7.8 — کاهش opcode MVP: ادغام admin در EMIT_PAGE**
  مدرک: MVP3 zone-1 — operand `kind:"admin"`؛ دو opcode کم، دو split-plan یکی، `check_protection` ساده‌تر؛ خروجی unchanged.
  شرح: تصمیم جلسه (پیوست ج) + اجرا در compiler_engine + tests.

- [ ] **T7.9 — مالکیت فیکسچرها و هارنس**
  مدرک: reference_rom ۱٬۱۹۷L + test_runner ۱٬۷۷۱L = ۵۵٪ ناحیهٔ ۲ داخل src و wheel؛ مصرف‌کنندهٔ تولیدی فقط `--reference` دموی CLI (`compiler_runner.py:167-168,292-295`) (zone-2 C2/C3 + crosscheck) • `progress.completed` فیکسچر با واژگان غلط — ۷/۱۰ کلید نام‌unit نیستند؛ ROM=۵۱ unit واقعی (zone-2-crosscheck C3).
  شرح: تصمیم (پیوست ج سؤال ۷/۸): tests/ یا engine/roms/ یا ماندن؛ سرنوشت فلگ `--reference` و حمل هارنس در wheel؛ کلیدها با گرامر unit هم‌تراز یا docstring «نمایشی».

- [ ] **T7.10 — editor: تصمیم undo و بهداشت**
  مدرک: لایهٔ reversibility صفر فراخوانندهٔ محصولی در حالی که journal+backup روی هر write پرداخت می‌شود (`editor.py:19-21,350-432,228-254`) (zone-3-crosscheck C2) • `_check_room` O(N²) تا MAX_FILES=2000 (`editor.py:285-286,200-209`) (zone-3 C3).
  شرح: یا مصرف واقعی (rollback تا `mark()` هنگام halted در Executor.run) یا حذف undo/rollback/mark/revert_to/delete و ماندن journal به‌عنوان ledger (پیوست ج سؤال ۲۶)؛ شمارندهٔ فایل کش شود.

- [x] **T7.11 — session و حلقهٔ محصول** (#47)
  مدرک: `_describe_proposal` کلید مرده `core_goal` می‌خواند و `one_liner/core_features`/گیت‌های ناموفق را نشان نمی‌دهد (`session.py:895-909` vs `proposal_engine.py:339-358`) (zone-3 C2 + zone-3-crosscheck C3) • شکست proposal بدون گره و resume-hint (`session.py:536-538` vs الگوی blueprint `:603-613`) (zone-3-crosscheck C2) • «نه» در گیت install → LIVE دوگانه (`session.py:489`) و پیام install_gate خلاف رفتار (`:249-251` vs `:488-490`) • notes بی‌سقف در description (`session.py:562-563`) • `load_proposal` روی JSON خراب بی‌صدا blank (`proposal_engine.py:82-91`) • double-fetch و `_CORRECTION` دوتر (`executor.py:424+429,522-529+536-546`) (zone-3 C3).
  شرح: خلاصهٔ پروپوزال = one_liner + ۴ feature + «X/58 پاس ناموفق گیت»؛ catch الگوی blueprint برای proposal؛ state سوم (ARCHIVED)؛ سقف notes؛ backup `.broken` مثل config؛ پاک‌سازی fetch.

- [x] **T7.12 — بهداشت سازنده‌های blueprint و runnerها** `Issue #19` — PR #45
  مدرک: `next(...)` بدون default در `_rebuild/_apply_rebuild` → StopIteration از توری except عبور می‌کند (`blueprint_engine.py:1913,1936`) • خطای budget-zero پنهان در پیام «context نبود» (`:2110-2112`) • proposal تأییدنشده با هشدار ساخته می‌شود (`blueprint_runner.py:143-144`) • `test_runner` خروجی در src و results سراسری (`:44,46`)، `_script_share` دو نسخه (`:1481-1484` vs `proposal_engine.py:198-201`)، `score>=90` AI-DEPENDENT بدون برچسب (`:1603`) (zone-2 C3 + zone-2-crosscheck C3).
  شرح: `next(..., None)` + AIError؛ تفکیک پیام بودجه؛ فلگ `--yes-unconfirmed`؛ OUTPUT_DIR به tempdir + results context؛ یک نسخه از فرمول سهم خط؛ برچسب جدای چک‌های مدل‌وابسته از exit code.

---

## فاز ۸ — سرعت و اولین build زنده (playbook فاز ۴ و ۷)

- [x] **T8.1 — موازی‌سازی و کش (playbook فاز ۴)** — PR #56
  مدرک: executor کاملاً ترتیبی روی DAG مستقل (`executor.py:442` در برابر DAG `compiler_engine.py:1736-1739`) (worklog Task 3-b) • poll هر ۲ ثانیه یک `Session(cfg())` کامل می‌سازد (~۴۵۰ خواندن دیسک در build ۱۵دقیقه‌ای) (zone-4 افقی ۷).
  شرح: فقط پس از گاردهای فاز ۲: اجرای موازی دستورهای مستقل، کش پاسخ‌های یکسان، حافظهٔ session در poll.

- [ ] **T8.2 — اولین build زندهٔ کامل از صفر تا سایت (playbook فاز ۷)**
  مدرک: worklog Task 5/6 — فاز ۷ باقی‌مانده؛ نیازمند کلید API واقعی؛ TODO.md اذعان می‌کرد هیچ build زندهٔ کاملی انجام نشده.
  شرح: با کلید واقعی کاربر، quick پیش‌فرض؛ معیار موفقیت: پرامپت → سایت زنده < ۱۰ دقیقه، تکرارپذیر، بدون استثنای خام؛ گزارش اعداد واقعی (کال/فایل/زمان).

- [ ] **T8.3 — ممیزی نهایی C1ها روی محیط واقعی**
  مدرک: ۶ کارت فاز ۱.
  شرح: بعد از build زنده، هر ۶ C1 روی سناریوی واقعی آزموده و تیک نهایی؛ به‌روزرسانی README/TODO با اعداد واقعی به‌جای افسانه‌ها.

---

## پیوست الف — نگاشت یافته→تسک (اثبات «هیچ یافته‌ای جا نمانده»)

### الف-۱) `zone-1.md` — ایجنت A (ناحیهٔ زبان: C1=0، C2=5، C3=11)

| شناسه | شدت | فایل:خط | یافته | تسک |
|-------|-----|---------|-------|-----|
| Z1-1 | C2 | compiler_engine.py:170-171 | rom:usecase یک‌طرفه؛ گیت usecase تئاتر | T4.4 |
| Z1-2 | C2 | compiler_engine.py:8-10/1767/1792 | byte-identical با timestamp نقض | T7.5 |
| Z1-3 | C2 | assembler.py:891-900 | نقش‌های system هاردکد Flask/React | T7.4 |
| Z1-4 | C2 | lib.py:30-31 | DEFAULT_URL ثالث + مدل هاردکد | T5.7 |
| Z1-5 | C2 | compiler_engine.py:809-816 | حذف بی‌صدای endpointهای نامتطبیق | T4.5 |
| Z1-6 | C3 | assembler.py:4,91 | افسانه «۸۱ دستور» | T6.3 |
| Z1-7 | C3 | paths.py:60-61 | کامنت _atomic_write غلط | T6.4 |
| Z1-8 | C3 | compiler_runner.py:69 | SECTIONS هاردکد | T7.3 |
| Z1-9 | C3 | compiler_runner.py:241-242 | help گمراه‌کنندهٔ --lenient | T6.4 |
| Z1-10 | C3 | assembler.py:686-687,829-830 | امضای EMIT_UTIL رندر نمی‌شود | T7.6 |
| Z1-11 | C3 | compiler_engine.py:349-361 | _ITEM_COST بی‌منبع | T7.7 |
| Z1-12 | C3 | compiler_engine.py:1793 | سقف issues=200 بدون truncated | T7.6 |
| Z1-13 | C3 | assembler.py:1012-1016 | شاخهٔ fs: مرده | T6.1 |
| Z1-14 | C3 | isa.py:280 | est_tokens خارج از قرارداد | T7.6 |
| Z1-15 | C3 | compiler_engine.py:819-822 + assembler.py:593-600 | هیوریستیک‌ها بدون ثبت تصمیم | T4.5 |
| Z1-16 | C3 | compiler_engine.py:1713-1714 | _REACT کپی دستی BOOTSTRAP | T7.4 |
| — | MVP | — | حذف timestamp + ROLE به پروفایل / تکلیف گیت usecase / ادغام admin در EMIT_PAGE | T7.5 / T4.4 / T7.8 |

### الف-۲) `zone-2.md` — ایجنت B (ناحیهٔ بلوپرینت: C1=1، C2=4، C3=5)

| شناسه | شدت | فایل:خط | یافته | تسک |
|-------|-----|---------|-------|-----|
| ZB-1 | C1 | blueprint_engine.py:2032-2042 + session.py:597-602 + app.py:532-533 | توقف در blueprint کار نمی‌کند | T1.1 |
| ZB-2 | C2 | blueprint_engine.py:534,524-529 | تورم calls_used در دیوار quota (probe ۶/۲۰) | T3.1 |
| ZB-3 | C2 | blueprint_engine.py:2093-2108,2117-2131 | context/architecture از گیت attempts عبور (probe) | T3.2 |
| ZB-4 | C2 | blueprint_engine.py:500-501 | کامنت GIL/قفل گمراه‌کننده | T6.4 |
| ZB-5 | C2 | test_runner.py + ci.yml:24 + pyproject | خودآزمایی ۲۲۱چکی یتیم از CI | T2.1 |
| ZB-6 | C2 | test_runner.py در src | فریم‌ورک تست در بستهٔ production؛ نام‌گذاری runner | T7.9 |
| ZB-7 | C3 | reference_rom.py:1170-1181 | write() مرده؛ فیکسچر در src/wheel | T6.1 + T7.9 |
| ZB-8 | C3 | blueprint_engine.py:52-54 | import خصوصی از proposal_engine | T7.3 |
| ZB-9 | C3 | reference_rom.py:1151-1153 | progress.completed با واژگان غلط | T7.9 |
| ZB-10 | C3 | blueprint_engine.py:1913,1936 | next() بدون default | T7.12 |
| ZB-11 | C3 | blueprint_engine.py:2110-2112 | خطای budget-zero پنهان | T7.12 |
| — | MVP | — | سیم‌کشی stop / تست به CI / تجزیهٔ ۴ماژولی | T1.1 / T2.1 / T7.1 |

### الف-۳) `zone-3.md` — ایجنت C (چرخهٔ محصول: C1=1، C2=9، C3=8)

| شناسه | شدت | فایل:خط | یافته | تسک |
|-------|-----|---------|-------|-----|
| ZC-1 | C1 | session.py:644-646,659-684 | recompile پیشرفت پولی را پاک می‌کند | T1.3 |
| ZC-2 | C2 | executor.py:609-612 | _verify بدون attempts | T3.3 |
| ZC-3 | C2 | repair.py:351-355,401-402 | attempts دائمی/persist | T3.4 |
| ZC-4 | C2 | executor.py:757-809 | plain import + فایل ریشه‌ای از گیت رد | T4.1 |
| ZC-5 | C2 | executor.py:845-883 | false positive package import submodule | T4.1 |
| ZC-6 | C2 | executor.py:265-306 | دکوراتور با bind درون-تابعی | T4.1 |
| ZC-7 | C2 | session.py:895-909 | _describe_proposal کلید مرده؛ نمایش ناقص | T7.11 |
| ZC-8 | C2 | app.py:614-658,690-717,730-741 | model_index شل + remove no-op | T5.3 |
| ZC-9 | C2 | app.py:517-519,587-589,611-612,657-658 | چهار مسیر استثنای خام | T5.4 |
| ZC-10 | C2 | compiler_engine.py:1703-1732 | quick فقط در compile؛ demo مرده | T3.6 + T6.2 |
| ZC-11 | C2 | پوشش تست | editor/gates/IntakeSession/proposal_runner صفر | T2.3 |
| ZC-12 | C3 | executor.py:886-891 | executor.reset فقط-تست | T1.3 + T6.1 |
| ZC-13 | C3 | session.py:53,98-104 vs intake.py:535 | LADDER کپی؛ _YES دو نسخه واگرا | T7.2 |
| ZC-14 | C3 | editor.py:38 | import خصوصی وارونه | T7.3 |
| ZC-15 | C3 | editor.py:285-286,200-209 | _check_room O(N²) | T7.10 |
| ZC-16 | C3 | session.py:249-251 vs 488-490 | پیام install_gate خلاف رفتار LIVE | T7.11 |
| ZC-17 | C3 | session.py:562-563 | notes بی‌سقف در description | T7.11 |
| ZC-18 | C3 | proposal_engine.py:82-91 | load_proposal blank بی‌صدا | T7.11 |
| ZC-19 | C3 | executor.py:424+429,522-529 | double fetch؛ _CORRECTION دوتر | T7.11 |

### الف-۴) `zone-4.md` — ایجنت D (زیرساخت/امنیت: C1=2، C2=8، C3=11+۱)

| شناسه | شدت | فایل:خط | یافته | تسک |
|-------|-----|---------|-------|-----|
| ZD-1 | C1 | app.py:381-395,801-818 | سایت تولیدی روی origin ادمین؛ زنجیرهٔ سرقت کلید | T1.2 |
| ZD-2 | C1 | runtime.py:236-243,491-515 | stop() PID بازیافت‌شده را می‌کشد | T1.4 |
| ZD-3 | C2 | repair.py:29,351,374,401 | بازنشستگی ابدی؛ docstring خلاف کد | T3.4 |
| ZD-4 | C2 | toolchain.py:393-399 vs 379-385 | عدم تقارن repair برای tests | T3.5 |
| ZD-5 | C2 | app.py:157-175 | TokenBucket بدون پاک‌سازی (۳۰۰۰ IP probe) | T5.5 |
| ZD-6 | C2 | app.py:96-154 | LoginGuard بدون قفل (threaded=True) | T5.2 |
| ZD-7 | C2 | api_settings.html:280 + app.py:788-797 | کارت Active Model مدل غلط | T1.6 |
| ZD-8 | C2 | repair.py:381,388 | برش ۱۲k فایل بزرگ در repair | T3.5 |
| ZD-9 | C2 | memory.py:27-30,44-61 | JSON خراب → 500 ابدی چت | T5.5 |
| ZD-10 | C2 | test_brief_guarantees.py:28-43 | تسولوژی | T2.2 |
| ZD-11 | C3 | app.py:452-455 | logout با GET | T5.2 |
| ZD-12 | C3 | app.py:250-251 | SESSION_COOKIE_SECURE نمی‌شود | T5.1 |
| ZD-13 | C3 | config.py:117-122 | تایمینگ username | T5.2 |
| ZD-14 | C3 | app.py:517-519 | str(e) خام به کلاینت | T5.4 |
| ZD-15 | C3 | app.py:730-741 + config.py:163-167 | remove_model ok:true بی‌حذف (اثبات) | T5.3 |
| ZD-16 | C3 | app.py:372-377 | بدون X-Frame-Options | T5.2 |
| ZD-17 | C3 | compiler_engine.py:949-979,1707 + profile:462-476 | demo مرده (~۴۰ خط) | T6.2 |
| ZD-18 | C3 | runtime.py:186-203 | free_port TOCTOU | T1.4 |
| ZD-19 | C3 | runtime.py:502-512 | stop فقط SIGTERM؛ هنگ‌کرده زنده | T1.4 |
| ZD-20 | C3 | base.html:8, login.html:7, setup.html:7 | فونت گوگل CDN | T5.8 |
| ZD-21 | C3 | app.py:195-207,340-353 | _collect_finished خط مکالمه گم | T5.5 |
| ZD-22 | C3 | jobs.py:234-240 | _prune فقط در start() | T5.5 |
| — | افقی | — | مرز اعتماد / demo سه‌لایه / PROTECTED×۳ / repairs سالم / Memory / no_cache / poll سنگین | T1.2 / T6.2 / T7.3 / — / T5.5 / T6.4 / T8.1 |

### الف-۵) `zone-2-crosscheck.md` — بازخوانی A (C1=1، C2=3، C3=9)

| شناسه | شدت | فایل:خط | یافته | تسک |
|-------|-----|---------|-------|-----|
| XB-1 | C1 | chat.html:301-305 + app.py:531-534 | توقف (اجماع؛ متن UI) | T1.1 |
| XB-2 | C2 | test_runner.py + ci.yml + pyproject | selftest یتیم؛ pytest صفر تست validate | T2.1 |
| XB-3 | C2 | blueprint_engine.py (کل) | مونولیت ۴مسئولیتی | T7.1 |
| XB-4 | C2 | reference_rom + test_runner | ۵۵٪ ناحیه = زیرساخت توسعه در src | T7.9 |
| XB-5 | C3 | blueprint_engine.py:59 | SCRIPT_DIR مرده | T6.1 |
| XB-6 | C3 | reference_rom.py:1151-1153 | progress ناهم‌تراز (۷/۱۰؛ ROM=۵۱ unit) | T7.9 |
| XB-7 | C3 | blueprint_engine.py:501 | کامنت قفل ناقص | T6.4 |
| XB-8 | C3 | blueprint_engine.py:1913,1936 | next() بدون default | T7.12 |
| XB-9 | C3 | blueprint_runner.py:143-144 | ساخت proposal تأییدنشده | T7.12 |
| XB-10 | C3 | test_runner.py:44,46 | OUTPUT_DIR در src؛ results سراسری | T7.12 |
| XB-11 | C3 | test_runner.py:1481-1484 | _script_share دو نسخه | T7.12 |
| XB-12 | C3 | test_runner.py:1603 | score>=90 بدون برچسب AI-DEPENDENT | T7.12 |
| XB-13 | C3 | conftest.py:8,112 | «eighty-one» ادامه دارد | T6.3 |
| XB-14 | C3 | ۴ runner | reconfigure ×۴ تکرار | T7.3 |
| — | رد | ci.yml:6 | «ain]» = آرتیفکت نمایش (false positive) | پیوست ب |

### الف-۶) `zone-3-crosscheck.md` — بازخوانی A (C1=2، C2=7، C3=6)

| شناسه | شدت | فایل:خط | یافته | تسک |
|-------|-----|---------|-------|-----|
| XC-1 | C1 | session.py:841 + chat.html:292 | توقف (اجماع؛ probe 3) | T1.1 |
| XC-2 | C1 | intake.py:525,528 vs session.py:60-77 | «نعم» عربی → job پولی apply_change | T2.4 + T7.2 |
| XC-3 | C2 | executor.py:265-306,763-809,845-883 | ۵ کلاس NameError از گیت‌ها رد (probe 1) | T4.1 + T4.2 + T4.3 |
| XC-4 | C2 | editor.py:19-21,350-432 | undo مرده + هزینهٔ journal روی هر write | T7.10 |
| XC-5 | C2 | repair.py:351,137-163 | retirement ابدی | T3.4 |
| XC-6 | C2 | app.py:627-635,701-708 | model_index bool/"0"/or (probe 2) | T5.3 |
| XC-7 | C2 | compiler_engine.py:1703-1732 + settings.html:119 | quick فقط نیمهٔ دوم؛ label گمراه‌کننده | T3.6 |
| XC-8 | C2 | session.py:536-538 | شکست proposal بدون گره و resume-hint | T7.11 |
| XC-9 | C2 | proposal_runner.py (کل) | CLI دوم + حافظهٔ سوم + واژگان واگرا | T6.1 + T7.2 |
| XC-10 | C3 | intake.py:50 | USEFUL_KINDS مرده | T6.1 |
| XC-11 | C3 | toolchain.py:57 | ToolchainError مرده | T6.1 |
| XC-12 | C3 | executor.py:6,25 | docstring «eighty-one» | T6.3 |
| XC-13 | C3 | session.py:53 vs intake.py:535 | LADDER کپی | T7.2 |
| XC-14 | C3 | session.py:489 | LIVE دوگانه در «نه» گیت install | T7.11 |
| XC-15 | C3 | session.py:895-909 | گیت‌های ناموفق نامرئی در چت | T7.11 |

### الف-۷) `zone-4-crosscheck.md` — بازخوانی A (C1=3، C2=6، C3=11)

| شناسه | شدت | فایل:خط | یافته | تسک |
|-------|-----|---------|-------|-----|
| XD-1 | C1 | session.py:522-542,584-643 | توقف (اجماع) | T1.1 |
| XD-2 | C1 | login.html:126-158 | Zero-retention/Real-time billing دروغ | T1.6 |
| XD-3 | C1 | api_settings.html:280 + app.py:788-797 | Active Model غلط | T1.6 |
| XD-4 | C2 | app.py:250-251,76 | کوکی بدون Secure + dev server HTTP | T5.1 |
| XD-5 | C2 | app.py:620-649,593-612 | کلید فعال به URL دلخواه (اثبات) + SSRF probe | T1.2 |
| XD-6 | C2 | toolchain.py:353-385 + repair.py:58 | اقتصاد ۱۵/۶+۶+۶ + retirement | T3.4 + T3.5 |
| XD-7 | C2 | runtime.py:491,460 | سایت زنده بدون مسیر توقف | T5.6 |
| XD-8 | C2 | app.py:276-297 + tests | CSRF بدون تست رد (mutation) | T1.5 |
| XD-9 | C2 | profile + proposal_engine + runtime | پروفایل دوم نیمه‌کاره (~۱۵ attribute) | T7.4 |
| XD-10 | C3 | toolchain/projects/memory/jobs/executor | مرده‌ها (۵ نماد با rg=۰) | T6.1 |
| XD-11 | C3 | jobs.py:4 + toolchain.py:4 + conftest | «75/81» در داک‌استرینگ | T6.3 |
| XD-12 | C3 | app.py:381-387 | route / با sites=[] همیشه خالی | T6.4 |
| XD-13 | C3 | toolchain.py:345-351 | check دوباره بعد از repair موفق | T3.5 |
| XD-14 | C3 | runtime.py:371-373 | تست skip = «سبز» | T3.5 |
| XD-15 | C3 | repair.py:157-163 | repair_state با write_text غیراتمیک | T3.5 |
| XD-16 | C3 | app.py:517-519 | str(e) خام | T5.4 |
| XD-17 | C3 | runtime.py:186-203,236-243 | free_port TOCTOU + _alive بدون هویت | T1.4 |
| XD-18 | C3 | app.py:730-741 + api_settings.html:279 | remove-model با index دو-تب | T5.3 |
| XD-19 | C3 | toolchain.py:270-277 | _prune_empty دایرکتوری‌های کاربر | T6.4 |
| XD-20 | C3 | test_brief_guarantees.py:28-43 | تسولوژی | T2.2 |

### الف-۸) `crosscheck-A.md` — جمع‌بندی متقاطع

| بخش | محتوا | تسک |
|-----|-------|-----|
| ۶ C1 | توقف • مرز اعتماد+سرقت کلید • recompile • PID • CSRF بدون تست • دروغ‌های UI | T1.1–T1.6 |
| MVP مشترک ۶گانه | should_stop • origin جدا • CI step • سیاست attempts • مرده‌زدایی • تست‌های منفی | T1.1 / T1.2 / T2.1 / T3.4 / T6.1–T6.2 / T1.5 |
| تناقض‌حل‌شده | ci.yml سالم؛ SSRF ادغام در C1-2 | پیوست ب / T1.2 |

---

## پیوست ب — یافته‌های ردشده (false positive)

- **«ci.yml:6 خراب است» (گزارش zone-2 اصلی):** رد شد. بازرسی بایت‌به‌بایت git blob + `yaml.safe_load`: فایل سالم است و trigger = `push: branches: [main]` + `pull_request`. رشتهٔ «ain]» آرتیفکت نمایش ترمینال بود (بلعیده‌شدن `[m` در خروجی ابزار). سؤال باز ۴ گزارش B منتفی. **درس:** برای ادعای بایتی، خروجی ترمینال مبنای گزارش نیست.
- **«دکمهٔ توقف کلاً سیم‌کشی شده» (ادعای فاز ۵ rescue):** ناقص — فقط build/install؛ proposal/blueprint باقی بودند (سه گزارش مستقل). → T1.1.

## پیوست ج — سؤال‌های باز تجمیعی (مصرف T0.2)

از zone-1: (۱) پروفایل دوم ساخته می‌شود؟ → T7.4 • (۲) گیت usecase: داده یا حذف؟ → T4.4 • (۳) عدد ۸۱ در UI/skills.md؟ → T6.3 • (۴) SPLIT_THRESHOLD env-پذیر و برای کدام مدل کالیبره؟ → T7.7 • (۵) DEFAULT_URL عمدی بود یا باقی‌ماندهٔ standalone؟ → T5.7.
از zone-2: (۶) SCENARIOS شبانهٔ دستی یا حذف؟ → T2.1 • (۷) reference_rom به tests/ یا engine/roms/؟ سرنوشت `--reference`؟ → T7.9 • (۸) wheel هارنس/runnerها را حمل کند؟ → T7.9 • (۹) توقف: «پایان unit جاری» کافی است یا پیام موقت صادقانه؟ → T1.1 • (۱۰) شمارش رسمی «۲۲۱» کدام است (pytest یا test_runner)؟ → T2.1.
از zone-3: (۱۱) recompile وقتی برنامهٔ ناتمام هست: مسیر صریح «شروع از نو»؟ → T1.3 • (۱۲) proposal_runner محصول است یا میراث قابل حذف؟ → T6.1 • (۱۳) سیاست reset شدن attempts؟ → T3.4 • (۱۴) model_index → id پایدار از الان یا بعد از باگ؟ → T5.3 • (۱۵) کاتالوگ پیام خطا کجا وصل شود؛ `_stage_reporter` با تغییر wording می‌شکند؟ → T5.4 • (۲۵) مسیر رسمی زبان عربی چیست؟ → T7.2.
از zone-4: (۱۶) مرز RCE-by-design اجرای کد تولیدی کجاست؟ → T1.2 • (۱۷) quick دوام semi-persist یا پیام صریح؟ → T3.6 • (۱۸) demo: حذف یا اتصال؟ → T6.2 • (۱۹) پروژه offline-first است؟ → T5.8 • (۲۰) استقرار پشت reverse proxy/TLS؟ → T5.1 • (۲۱) اسلایدهای login: حذف یا بازنویسی؟ → T1.6 • (۲۲) lifecycle سایت زنده: route توقف یا reuse/kill هر build؟ → T5.6 • (۲۴) import_check روی خروجی کامل StubModel ارزشش را دارد؟ → T2.5.
از zone-3-crosscheck: (۲۳) کلاس A/F با تست‌های سمی run_tests؟ → T4.3 • (۲۶) undo editor: مصرف واقعی یا حذف؟ → T7.10.

---

*ساخته‌شده توسط ایجنت A از دل ۷ گزارش بازبینی + crosscheck + playbook — همهٔ ~۱۱۵ یافتهٔ خام نگاشت شده‌اند (پیوست الف)؛ هیچ یافته‌ای بدون تسک یا تصمیم مستند نمانده است. پس از هر merge، همین فایل با `[x]` و پیوند PR به‌روز شود.*
