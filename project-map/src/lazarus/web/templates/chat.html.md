# مستند کامل فایل `src/lazarus/web/templates/chat.html`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `src/lazarus/web/templates/chat.html` |
| تعداد خطوط واقعی | ۷۰۱ خط (`wc -l`؛ خواندن کامل ۱ تا ۷۰۱ انجام شد) |
| حجم | ۳۷۴۱۰ بایت (`stat -c %s`) |
| نوع فایل | قالب Jinja2 (HTML) با CSS داخلی (خطوط ۵–۱۴۲) و JavaScript داخلی (خطوط ۲۲۸–۷۰۰) |
| جایگاه در پکیج | لایهٔ وب `src/lazarus/web/templates/` — یکی از ۱۰ قالب پک قالب‌ها (قفل‌شده در `tests/test_fastmode_fc.py:185`) |
| نقش یک‌خطی | رابط اصلی چتِ ساخت سایت: پوستهٔ دوستونی Fast Mode (چت + پیش‌نمایش زنده)، نوار مراحل پایپ‌لاین با بودجهٔ زنده، انتخابگر مود quick/standard و کارت دامنه — کاملاً رانده‌شده از سمت کلاینت با fetch به APIهای ادمین |

نکتهٔ ساختاری حیاتی: در کل فایل فقط **۴ تگ Jinja** وجود دارد — `{% extends "base.html" %}` (۱)، `{% block title %}` (۲)، `{% block content %}` (۴) و `{% endblock %}` (۷۰۱). **هیچ `{{ }}` و هیچ `url_for` در فایل نیست** (راستی‌آزمایی با Grep). تمام داده‌ها در زمان اجرا با `fetch` از ۵ endpoint گرفته می‌شوند.

## ۲) جایگاه در معماری

این قالب بدنهٔ مسیر `/admin/chat` است که در `app.py:816-820` رندر می‌شود: `render_template("chat.html", config=cfg().public_data())` پس از گارد `require_login()`. از `base.html` ارث می‌برد و فقط دو بلاک `title` و `content` را پر می‌کند (بلاک `scripts`ِ پایه را پر نمی‌کند؛ اسکریپتِ صفحه داخل `content` است). کلاینتِ این صفحه مالکیتِ «نمای پایپ‌لاین» را دارد: نگاشت وضعیت مکالمهٔ `modules/session.py` (ثابت‌های خطوط ۴۰–۴۴: `proposal_review/blueprint_review/program_review/built/live`) و `kind` شغل‌های پس‌زمینه (`proposal/blueprint/build/install` از `Session._launch`، خطوط ۶۱۹/۷۹۱/۹۲۳/۹۶۲/۱۰۳۵) به پنج گرهٔ نوار مراحل. منبع حقیقت اعداد (مود، بودجه‌ها، وضعیت سایت، تاریخچهٔ ویرایش) بلاک `fm` است که `_fm_payload` در `app.py:278-323` از `config.fast_mode` + فایل session + `OUTPUT_URL` می‌سازد و هم `/api/chat-history` (۱۱۳۳) و هم هر poll با `/api/build/<job_id>` (۹۱۵-۹۱۶) می‌فرستد — قالب هیچ عدد بودجه‌ای را هاردکد نکرده و این قرارداد در `tests/test_fast_mode_ui.py:291+` قفل شده. این صفحه تنها مصرف‌کنندهٔ چرخهٔ poll `GET /api/build/<job_id>` است که `modules/jobs.py:5-7` آن را قرارداد معماری خود معرفی می‌کند. پیش‌نمایش، سایتِ تولیدی را از origin جدا (T1.2) در iframe نشان می‌دهد و CSP آن سایت این صفحهٔ ادمین را تنها `frame-ancestor` مجاز می‌داند (کامنت خطوط ۲۰۹-۲۱۱).

## ۳) وابستگی‌ها

فایل غیر-py است؛ ارجاع‌ها مفهومی‌اند:

| ارجاع‌شده | از کجا | دقیقاً برای چه |
|---|---|---|
| `{% extends "base.html" %}` | خط ۱ | داربست صفحه: متغیرهای CSS `:root` (base.html:12-26)، هدر/ناوبری (۱۵۴-۱۸۰)، فونت‌های self-host `/static/fonts/fonts.css` (۱۰)، `<meta name="csrf-token">` (۶) و **wrapper سراسری fetch** که به هر POST هدر `X-CSRF-Token` می‌گذارد (base.html:206-223) — بدون آن، `setMode`/`requestStop` با `csrf_protect` رد می‌شدند |
| بلاک `title` | خط ۲ | «Chat — LAZARUS» |
| بلاک `content` | خطوط ۴–۷۰۱ | کل بدنه؛ داخل `.main-content`ِ پایه (base.html:182-184) می‌نشیند |
| CSS variables پایه | base.html:12-26 | `--border, --surface-2, --surface-3, --text-main, --text-muted, --text-subtle, --primary, --danger, --success, --brand-500, --brand-700` مصرف می‌شوند (۱۵,۲۷-۳۱,۴۴-۴۸,۵۴,۶۳,۶۷-۶۸,۷۲,۷۵,۸۴,۸۹,۹۲,۹۶-۹۹,۱۰۳,۱۰۶-۱۱۱,۱۱۳,۱۱۷,۱۳۵-۱۳۷). ⚠ `var(--surface-1)` در خط ۱۰۶ در `:root` پایه تعریف **نشده** (بخش ۷) |
| فونت `'Space Grotesk'` | خطوط ۲۷، ۹۶، ۱۳۶ | از فونت‌های self-hosted (base.html:10) — زنجیرهٔ fallback `sans-serif` |
| `fetch('/api/chat-history')` | ۶۸۱ | GET بوت‌استرپ: تاریخچه + state + job + resume_hint + fm |
| `fetch('/api/chat')` | ۶۲۷ | POST `{message}` — یک نوبت مکالمه (app.py:836-871) |
| `fetch('/api/build/'+jobId)` | ۵۷۹ | GET پیشرفت/نتیجهٔ شغل (app.py:888-944) |
| `fetch('/api/stop')` | ۶۶۴ | POST درخواست توقف تعاونی (app.py:873-886) |
| `fetch('/api/save-depth')` | ۳۰۸ | POST `{depth:'quick'\|'standard'}` (app.py:1136-1149) |
| لینک `/preview/<name>` | ۵۵۹ | redirect به origin خروجی (app.py:728-738) — با `encodeURIComponent` |
| `fm.*` (بلاک Fast Mode) | `_fm_payload` app.py:307-323 | `mode, default_mode(بی‌مصرف), budgets(stage_budgets), total_seconds, max_calls, site{live,url,output_url}, smoke, degraded, edits(≤FM_EDITS_MAX=12)` |
| snapshot شغل | `jobs.py:137-154` | `kind, state→job_state (app.py:920), done, total, now, elapsed, error`؛ `jobs.RUNNING='running'` (jobs.py:43) با مقایسهٔ خط ۴۷۱ |
| واژگان state | `session.py:40-44` | مقادیر `reached` در REACHED (۲۵۹) عیناً ثابت‌های سرور؛ `LIVE_EDITING` (session.py:49) ناشناخته‌است (بخش ۷) |
| DOM APIs | استاندارد | `fetch, setTimeout, window.open, Node.ELEMENT_NODE (۵۲۷), document.createElement/querySelectorAll` |
| `url_for` | — | **هیچ‌جا استفاده نشده**؛ همهٔ مسیرها رشتهٔ نسبی هاردکد |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

همهٔ این‌ها متغیرهای سطح `<script>` (اسکوپ global صفحه) هستند:

### ۴.۱ مراجع DOM (خطوط ۲۲۹–۲۴۶) — ۱۸ ثابت

| نام | خط | id | نقش و اثر |
|---|---|---|---|
| `chatMessages` | ۲۲۹ | `#chatMessages` | کانتینر ترانسکریپت؛ `appendChild` پیام‌ها و `scrollTop=scrollHeight` (۵۳۸) |
| `chatInput` | ۲۳۰ | `#chatInput` | textarea ورودی؛ مقدار/placeholder/ارتفاع در چند تابع تغییر می‌کند |
| `sendBtn` | ۲۳۱ | `#sendBtn` | دکمهٔ ارسال؛ `disabled` در طول یک نوبت/شغل |
| `stopBtn` | ۲۳۲ | `#stopBtn` | دکمهٔ توقف؛ `display:none` پیش‌فرض (۱۸۸) |
| `chatEmpty` | ۲۳۳ | `#chatEmpty` | حالت خالی؛ در اولین `addMessage` حذف می‌شود (۵۱۷) |
| `stageBar` | ۲۳۴ | `#stageBar` | نوار مراحل؛ کلاس `on` با خط ۴۷۴/۴۷۵ |
| `stageTrack` | ۲۳۵ | `#stageTrack` | ردیف گره‌ها؛ در ۴۴۶-۴۵۳ پُر می‌شود |
| `stageNote` | ۲۳۶ | `#stageNote` | متن «الان چه می‌گذرد» |
| `stageBudget` | ۲۳۷ | `#stageBudget` | سه‌گانهٔ بودجه/سپری‌شده/ETA (RTL خط ۸۳) |
| `fmModeNums` | ۲۳۸ | `#fmModeNums` | یک‌خط اعداد مود |
| `fmEditChips` | ۲۳۹ | `#fmEditChips` | کانتینر چیپ‌های ویرایش (مخفی پیش‌فرض، ۸۹) |
| `fmChipsRow` | ۲۴۰ | `#fmChipsRow` | ردیف چیپ‌ها |
| `fmLiveDot` | ۲۴۱ | `#fmLiveDot` | نقطهٔ سبز «زنده» (۱۱۰-۱۱۱) |
| `fmStatusStrip` | ۲۴۲ | `#fmStatusStrip` | یک‌خط وضعیت صادقانه (۱۱۵-۱۱۷) |
| `fmFrame` | ۲۴۳ | `#fmFrame` | iframe پیش‌نمایش؛ `data-src` نگهبان ضد reload (۳۴۳) |
| `fmEmpty` | ۲۴۴ | `#fmEmpty` | حالت خالی پیش‌نمایش |
| `fmEmptyHint` | ۲۴۵ | `#fmEmptyHint` | متن راهنمای حالت خالی |
| `fmCollapseBtn` | ۲۴۶ | `#fmCollapseBtn` | دکمهٔ باز/بستهٔ ستون (⟨/⟩ در ۳۶۲) |

### ۴.۲ `STAGES` (خطوط ۲۵۱–۲۵۷) — آرایهٔ ۵ شیء

| name | job | reached | توضیح |
|---|---|---|---|
| `پروپوزال` | `'proposal'` | `'proposal_review'` | شغل `proposal` (session.py:۶۱۹) این گام را پر می‌کند |
| `نقشهٔ فنی` | `'blueprint'` | `'blueprint_review'` | شغل `blueprint` (session.py:۷۹۱) |
| `کامپایل` | `''` | `'program_review'` | **هرگز active نمی‌شود** — کامپایل offline و هم‌زمان در خود request اجرا می‌شود (session.py:۸۰۵-۸۰۷ کامنت «Stage 3 -- compiling. Offline, so it happens in the request.»)؛ گره فقط idle یا done |
| `ساخت` | `'build'` | `'built'` | شغل `build` (session.py:۹۲۳، executor) |
| `انتشار` | `'install'` | `'live'` | شغل `install` (session.py:۹۶۲، toolchain) |

### ۴.۳ `REACHED` (خط ۲۵۹) — دیکشنری

`{proposal_review:1, blueprint_review:2, program_review:3, built:4, live:5}` — معنا: هر state یعنی همهٔ گام‌ها تا و شامل اندیس خودش done. `live_editing` (session.py:۴۹) کلید ندارد → `REACHED[state]||0=0` (بخش ۷).

### ۴.۴ `FM` (خطوط ۲۶۵–۲۶۷) — آبجکت وضعیت Fast Mode

| فیلد | پیش‌فرض | نقش و اثر |
|---|---|---|
| `mode` | `'quick'` | مود جاری؛ فقط `'quick'`/`'standard'` از سرور پذیرفته می‌شود (۴۰۶) |
| `budgets` | `{}` | نگاشت `kind→ثانیه` از `config.fast_mode.stage_budgets`؛ مصرف در ۴۹۴ |
| `totalSeconds` | `0` | `fm.total_seconds`؛ متن «≈X دقیقه» (۲۸۶، ۳۳۶) |
| `maxCalls` | `0` | `fm.max_calls`؛ متن «≤X کال» (۲۸۷) |
| `site.live` | `false` | `sess.state=='live'` سمت سرور (app.py:۳۱۴) |
| `site.url` | `''` | `session.data.site_url` — runtime زنده |
| `site.output_url` | `''` | `OUTPUT_URL` — origin استاتیک خروجی |
| `smoke` | `''` | آخرین خط smoke (app.py:۳۲۰) |
| `degraded` | `''` | دلیل degrade (app.py:۳۲۱) |
| `edits` | `[]` | ≤۱۲ ویرایش اخیر (app.py:۳۰۶) |
| `running` | `false` | قفل نرم UI: پیل‌های مود را disable می‌کند (۳۰۰) |
| `ready` | `false` | تا اولین `fmApply` موفق، کارت مود دست‌نخورده می‌ماند (۲۹۵، ۳۰۶) |

### ۴.۵ سایر

| نام | خط | نقش |
|---|---|---|
| `stageNodes` | ۴۵۴ | `Array.from(stageTrack.children)` — ۵ گرهٔ ساخته‌شده |
| `@keyframes msgIn` | ۴۰ | ورود حباب پیام |
| `@keyframes stageFlow` | ۷۶ | حرکت گرادیان نوار active |
| `@keyframes dotBounce` | ۷۷ | سه‌نقطهٔ «thinking» (۶۲۲) |
| Media queries | ۸۵ (`max-width:640px` فونت stage-name)، ۱۲۷–۱۴۱ (`max-width:900px` تبدیل دو ستون به دو تب، `font-size:16px` ورودی در ۱۴۰ برای جلوگیری از زوم iOS) | ریسپانسیو |

## ۵) کلاس‌ها و توابع

بدون کلاس؛ ۲۰ تابع + ۳ بلوک اجرایی سطح ماژول. ترتیب مطابق فایل:

### `fmtSecs(s)` — خطوط ۲۶۹–۲۷۴
- ورودی: ثانیه (عدد). خروجی: رشتهٔ `h:mm:ss` یا `mm:ss`.
- گام‌ها: clamp به ≥0 و گرد (۲۷۰) → استخراج h/m/r (۲۷۱) → padStart دو رقمی (۲۷۲-۲۷۳) → انتخاب فرمت با h>0 (۲۷۳).
- بدون IO.

### `fmtBudget(s)` — خطوط ۲۷۵–۲۷۸
- ورودی: بودجهٔ ثانیه‌ای. خروجی: `'—'` اگر falsy/≤0، وگرنه `fmtSecs(s)`.
- مصرف: خط ۵۰۱.

### `modeText(mode)` — خطوط ۲۸۳–۲۹۲
- ورودی: `'quick'|'standard'`. خروجی: یک‌خط توصیف صادقانه.
- quick (۲۸۴-۲۸۹): آرایهٔ parts؛ اگر `FM.totalSeconds>0` → `'≈'+round(s/60)+' دقیقه'`؛ اگر `FM.maxCalls>0` → `'≤'+n+' کال'`؛ همیشه `'نسخهٔ قابل‌نمایش'`؛ join با `' · '`.
- standard (۲۹۱): ثابت `'کامل · چند ساعت · سایت کامل'` — بدون عدد، به تعبیر کامنت ۲۸۰-۲۸۲ چون «unbounded» تنها حقیقتِ صادق دربارهٔ آن است.
- اعداد فقط از `FM` (پُرشدهٔ سرور) — هیچ هاردکد بودجه (قفل تست `test_fast_mode_ui.py:291`).

### `renderModeCard()` — خطوط ۲۹۴–۳۰۳
- بدون ورودی/خروجی. گارد `!FM.ready` (۲۹۵).
- ۲۹۶-۳۰۱: روی همهٔ `.fm-mode-pill`: toggle کلاس `on` برابر `p.dataset.mode===FM.mode`؛ `p.disabled=FM.running` (کامنت ۲۹۸-۲۹۹: تغییر مود وسط build دروغ می‌شود).
- ۳۰۲: `fmModeNums.textContent=modeText(FM.mode)`.

### `setMode(mode)` — خطوط ۳۰۵–۳۱۷
- گاردها (۳۰۶): `!FM.ready || FM.running || mode===FM.mode` → return.
- ۳۰۷: هر دو پیل disabled (ضمن درخواست).
- ۳۰۸-۳۱۶: `POST /api/save-depth` با `{depth:mode}` → on success `d.ok` → `FM.mode=mode`؛ وگرنه `addMessage(d.error||'تغییر مود ثبت نشد.','bot')`؛ در هر دو حالت `renderModeCard();renderEditState();`. `.catch` (۳۱۳-۳۱۶): `addMessage('Error: '+err,'bot')` + `renderModeCard()`.
- عوارض: POST state-changing (CSRF را wrapper پایه تأمین می‌کند)؛ سرور در `config.data['build_depth']` ذخیره می‌کند (app.py:۱۱۴۷-۱۱۴۸).
- ⚠ در مسیر ۴۰۱ سرور (`{"error":"login"}`, app.py:۱۱۴۱) پیام انگلیسی `login` به ترانسکریپت می‌نشیند.

### `previewSrc()` — خطوط ۳۲۴–۳۲۸
- اولویت: `site.url` اگر `site.live`؛ وگرنه `site.output_url`؛ وگرنه `''`. بدون اثر جانبی.

### `renderPreview()` — خطوط ۳۲۹–۳۴۴
- ۳۳۱: `fmLiveDot.classList.toggle('live',FM.site.live)`.
- بدون src (۳۳۲-۳۴۰): فریم مخفی + `dataset.src=''`؛ hint پیش‌فرض `'اولین نسخهٔ سایت را از همین چت بسازید.'` و اگر `totalSeconds>0` نسخهٔ quick با زمان تقریبی (۳۳۵-۳۳۶)؛ `fmEmpty` نمایان.
- با src (۳۴۱-۳۴۳): `fmEmpty` مخفی، فریم نمایان؛ **نگهبان**: فقط اگر `dataset.src!==src`، `src` عوض می‌شود (۳۴۳) — جلوگیری از reload هر ۲ ثانیه توسط poll (کامنت ۳۲۱-۳۲۳: «پیش‌نمایشی که فلش می‌زند بدتر از تأخیر است»).

### `fmRefresh()` — خطوط ۳۴۸–۳۵۴
- تنها نقطهٔ ورود رفرش: بدون src → return (۳۵۰)؛ وگرنه cache-bust با `fm_refresh=Date.now()` (۳۵۱-۳۵۳؛ کامنت ۳۴۵-۳۴۷: پیش‌نمایش کهنه که با چت تناقض دارد دقیقاً همان بی‌اعتمادی است) — `dataset.src` بدون query می‌ماند تا نگهبان ۳۴۳ خراب نشود.

### `fmOpen()` — خطوط ۳۵۵–۳۵۸
- `window.open(src,'_blank','noopener')` — بدون src کاری نمی‌کند.

### `fmToggle()` — خطوط ۳۵۹–۳۶۴
- toggle کلاس `fm-nopreview` روی body؛ متن دکمه `⟩`/`⟨` (۳۶۱-۳۶۲)؛ اگر خاموش شد `fmTab('chat')` (۳۶۳) تا در موبایل کاربر در ستون چت نماند.

### `fmTab(which)` — خطوط ۳۶۵–۳۷۰
- toggle `fm-mobile-preview` (`which==='preview'`)؛ روی همهٔ `.fm-tab` کلاس `on` با `dataset.tab` (۳۶۷-۳۶۹). در موبایل (CSS ۱۲۷-۱۳۴) ستون فعال را تعیین می‌کند.

### `renderEditState()` — خطوط ۳۷۳–۳۷۶
- placeholder ورودی: زنده → `'بگو چه تغییری بدهم…'`؛ وگرنه `'وب‌سایتی که می‌خواهی را توصیف کن...'`.

### `renderEditChips()` — خطوط ۳۷۷–۳۸۹
- ۳۷۸: پاک‌سازی ردیف (`textContent=''` — روش امن). بدون edits → مخفی (۳۷۹).
- ۳۸۱-۳۸۸: برای هر edit: متن از رشته یا `e.summary||e.request` (۳۸۲)؛ بدون متن → رد؛ ساخت `span.fm-chip` با `'✎ '+String(text).slice(0,48)` (۳۸۶) — `textContent` پس ایمن. سرور حداکثر ۱۲ مورد می‌فرستد (app.py:۲۷۵،۳۰۶).

### `renderStatus()` — خطوط ۳۹۰–۳۹۸
- ساخت خطوط وضعیت (فارسی): زنده → `'سایت زنده است'+url`؛ وگرنه output_url → `'پیش‌نمایش استاتیک از خروجی فعلی'`؛ وگرنه `'هنوز خروجی‌ای ساخته نشده است.'`؛ + `'آخرین smoke: '+smoke` (۳۹۵)؛ + `'⚠ '+degraded` (۳۹۶). join با `' · '` در `fmStatusStrip` (۳۹۷).

### `fmApply(fm)` — خطوط ۴۰۳–۴۱۷
- مصرف‌کنندهٔ واحد بلاک fm؛ «idempotent by construction» (کامنت ۴۰۰-۴۰۲) و در سه نقطه صدا می‌شود: بوت‌استرپ (۶۸۶)، هر poll (۵۸۲)، هر پاسخ (۶۳۷/۶۴۶).
- گارد: `!fm||typeof fm!=='object'` → return (۴۰۴). `FM.ready=true` (۴۰۵).
- ۴۰۶: فقط `'quick'|'standard'` پذیرفته می‌شود. ۴۰۷: `budgets` اگر آبجکت. ۴۰۸-۴۰۹: `Number(...)||0`. ۴۱۰-۴۱۲: بازسازی کامل `FM.site` از `fm.site` (اگر آبجکت). ۴۱۳-۴۱۵: `smoke/degraded/edits` با گارد آرایه.
- ۴۱۶: پنج render یکجا: `renderModeCard, renderPreview, renderEditState, renderEditChips, renderStatus`.
- ⚠ `fm.default_mode` (app.py:۳۰۹) اینجا و هیچ‌جای فایل خوانده نمی‌شود — فیلد مردهٔ payload (بخش ۷).

### `fmOnJobFinished(data)` — خطوط ۴۲۳–۴۲۹
- ۴۲۴: اگر `data.fm` → `fmApply`.
- ۴۲۶: `event==='preview_ready'||'rebuilt'` → `fmRefresh();return;` (رویدادهای آتی ویرایش FC؛ هنوز منتشر نشده — کامنت ۴۱۹-۴۲۲).
- ۴۲۷-۴۲۸: `data.state==='live'` → رفرش؛ وگرنه اگر `FM.site.live && (data.status==='done'||data.status==='error')` → رفرش. قرارداد: نتیجهٔ شغلِ تمام‌شده از merge `{**snap, **job.result}` می‌آید (app.py:۹۳۵-۹۳۸) و `status/state` از `_say` (session.py:۳۵۷-۳۵۸) که state را از خودِ stage تثبیت‌شده می‌آورد.

### `addScopeCard()` — خطوط ۴۳۳–۴۴۴
- کارت دامنهٔ داخل ترانسکریپت هنگام شروع build (CSS ۵۲-۵۷): `.t` = `'⚡ Quick — نسخهٔ قابل‌نمایش می‌سازم'` یا `'🔬 Standard — سایت کامل می‌سازم'` (۴۳۷)؛ `.n` = `modeText(FM.mode)` (۴۳۹)؛ `.s` = `'در هر لحظه می‌توانید با دکمهٔ توقف، کار را متوقف کنید.'` (۴۴۱)؛ append به ترانسکریپت با `addMessage('','bot',box)` (۴۴۳). کامنت ۴۳۱-۴۳۲: همان سه عدد کارت مود، «تا quick هرگز نتواند خودش را سایت کامل جا بزند».

### بلوک اجرایی `STAGES.forEach` — خطوط ۴۴۶–۴۵۳
- برای هر گام: `div.stage-node` با `innerHTML` **ایستا** (`stage-rail/stage-fill` + `stage-name` خالی — ۴۴۹-۴۵۰ تنها innerHTML فایل و بدون داده)؛ نام فارسی با `textContent` (۴۵۱)؛ append به `stageTrack` (۴۵۲). سپس `stageNodes` (۴۵۴). کامنت ۱۶۳-۱۶۴: مارک‌آپ ایستا تا اگر poll شکست خورد نوار نیمه‌ساخته نماند.

### `updateStages(state, job)` — خطوط ۴۶۸–۵۱۴ (JSDoc ۴۵۶–۴۶۷)
- ورودی: `state` وضعیت مکالمه؛ `job` snapshot یا null.
- ۴۶۹: `done=REACHED[state]||0`. ۴۷۰-۴۷۳: اگر `job&&job.job_state==='running'` → `activeIndex=STAGES.findIndex(s=>s.job&&s.job===job.kind)` (شرط `s.job&&` گام کامپایل با job:'' را هرگز active نمی‌کند؛ kind 'edit' هم match نمی‌شود).
- ۴۷۴: `done===0&&activeIndex<0` → `stageBar.classList.remove('on')` و return (نوار مخفی).
- ۴۷۷-۴۹۰: برای هر گره: `done` = `i<done&&i!==activeIndex`؛ `active` = `i===activeIndex`؛ `over` = `i===activeIndex&&!!job&&job.over_budget` (⚠ `over_budget` هیچ‌جا تولید نمی‌شود — بخش ۷). fill: active → `pct=job.total?round(done/total*100):0` و clamp `[8,92]` (۴۸۵-۴۸۶؛ کامنت ۴۸۳-۴۸۴: نه 0٪ که «گیر کرده» به‌نظر برسد نه 100٪ که دروغ باشد)؛ غیر-active → `100%` اگر done وگرنه `0`.
- ۴۹۲-۵۱۳ (گام فعال): `kind=STAGES[activeIndex].job`؛ `budget=Number((FM.budgets||{})[kind])||0`؛ `elapsed=Number(job&&job.elapsed)||0`؛ `step=' (d/t)'` اگر total؛ `stageNote` = `job.now` یا نام گام + step (۴۹۷). اگر `budget>0`: `over=elapsed>budget`؛ `eta=max(0,budget-elapsed)`؛ متن `'بودجه X · سپری‌شده Y · ETA Z|فراتر رفته'` (۵۰۱-۵۰۳؛ فارسی)؛ کلاس `over` روی `stageBudget` (۵۰۴) — متن کهربایی. وگرنه پاک‌سازی (۵۰۵-۵۰۷). گام فعال نبودن → پاک‌سازی (۵۰۹-۵۱۳).

### `addMessage(text, type, node)` — خطوط ۵۱۶–۵۳۹
- ۵۱۷: `chatEmpty?.remove()`. ۵۱۸-۵۲۲: `div.msg.<type>` + آواتار `'U'|'AI'`. ۵۲۳-۵۲۸: حباب؛ **امنیت**: اگر `node` عنصر DOM است append می‌شود، وگرنه فقط `textContent=text` (کامنت ۵۲۵-۵۲۶: پاسخ مدل هرگز HTML parse نمی‌شود). ۵۲۹-۵۳۱: زمان `'۲-digit ساعت:دقیقه'` محلی. ۵۳۲-۵۳۸: append + `scrollTop=scrollHeight` (پرش اجباری به پایین — بخش ۷).
- مصرف‌کنندگان: همهٔ نقاط نمایش متن.

### `handleKey(e)` — خطوط ۵۴۱–۵۴۳
- `Enter && !shiftKey` → `preventDefault(); sendMsg();`. ⚠ هیچ گارد `sendBtn.disabled` ندارد (بخش ۷).

### `render(data)` — خطوط ۵۴۵–۵۷۱
- payload نهایی شغل (`/api/build` تمام‌شده یا `/api/chat` بدون job).
- ۵۴۶: `status==='done'&&files.length>0` → جعبهٔ DOM-built (کامنت ۵۴۷-۵۴۹: پاسخ و نام فایل‌ها دادهٔ کاربر/مدل‌اند و با `textContent` ایمن می‌شوند): `box.textContent=data.response` (۵۵۲) + چیپ‌های لینک `'/preview/'+encodeURIComponent(f.name)` با `target=_blank rel=noopener` و `a.textContent='📄 '+f.name` (۵۵۷-۵۶۴) + `addMessage('','bot',box)` (۵۶۷).
- ۵۶۸-۵۷۰: وگرنه `addMessage(data.error||data.response||'No response','bot')` — ⚠ ترتیب error-first (بخش ۷).

### `poll(jobId, node)` — خطوط ۵۷۸–۶۰۶ (کامنت ۵۷۳–۵۷۷)
- چرخهٔ ۲ ثانیه‌ای روی `GET /api/build/<jobId>`؛ `node` حبابِ پیشرفتِ قبلی است (اولین فراخوانی null تا پیام «شروع شد» سر جایش بماند).
- ۵۷۹-۵۸۰: fetch؛ سپس `node?.remove()` (جایگزینی حباب به‌جای انباشت — کامنت ۵۷۴-۵۷۶: build ۷۵ دستوری روی یک خط نه ۷۵ پیام).
- ۵۸۱-۵۸۸ (`status==='working'`): `fmApply(data.fm)`؛ `updateStages(data.state,data)`؛ `addMessage(data.response||'...','bot')` (response از `_progress` سرور: `label · d/t · now`)؛ `shown=chatMessages.lastChild`؛ `setTimeout(()=>poll(jobId,shown),2000)`.
- ۵۸۹-۶۰۰ (پایان): `updateStages(data.state,null)` (state تثبیت‌شده گام را جلو می‌برد یا در شکست سر جایش می‌ماند)؛ `render(data)`؛ `FM.running=false`؛ `fmOnJobFinished(data)`؛ `renderModeCard()` (پیل‌ها پیش از خواندن fm آزاد می‌شوند — کامنت ۵۹۴-۵۹۵)؛ `sendBtn.disabled=false`؛ مخفی‌کردن `stopBtn`.
- ۶۰۱-۶۰۵: `.catch` → `setTimeout(()=>poll(jobId,node),4000)` — «poll قطع‌شده یعنی شغل مرده نیست» (کامنت ۶۰۲-۶۰۳)؛ ⚠ بدون سقف/بک‌آف (بخش ۷). مسیر ۴۰۴ سرور (`unknown job`, app.py:۹۰۴-۹۰۶) JSON برمی‌گرداند و از مسیر عادی پایان می‌یابد.

### `sendMsg()` — خطوط ۶۰۸–۶۵۴
- ۶۰۹-۶۱۰: trim و گارد خالی. ۶۱۱-۶۱۴: پیام کاربر؛ پاک‌کردن ورودی و ارتفاع؛ `sendBtn.disabled=true`.
- ۶۱۸-۶۲۵: سه نقطهٔ bounce (`dotBounce`, تأخیر پله‌ای `i*.2s`) — DOM-built بدون رشتهٔ HTML (کامنت ۶۱۶-۶۱۷)؛ `addMessage('','bot',dots)`.
- ۶۲۷-۶۳۲: `POST /api/chat {message}` → حذف حباب dots (`chatMessages.lastChild`، ۶۲۹-۶۳۰)؛ `updateStages(data.state,null)`؛ `addMessage(data.response||data.error||'No response','bot')`.
- ۶۳۳-۶۴۵ (شروع شغل): `addScopeCard()` **قبل از** حباب poll (کامنت ۶۳۴-۶۳۵)؛ `fmApply(data.fm)`؛ `setTimeout(()=>poll(data.job,null),1500)`؛ `stopBtn` نمایان؛ `FM.running=true`؛ `renderModeCard()`؛ return (دکمهٔ ارسال تا گزارش پایان قفل می‌ماند — کامنت ۶۳۸-۶۳۹).
- ۶۴۶-۶۴۷ (پاسخ بی‌شغل): `fmApply`؛ آزادسازی دکمه.
- ۶۴۸-۶۵۳: `.catch` → حذف dots؛ `'Error: '+err`؛ آزادسازی دکمه.
- عوارض: یک پیام در `memory` سمت سرور ثبت می‌شود (`_remember`, app.py:۸۶۶-۸۷۰)؛ rate-limit 429 با پیام فارسی (app.py:۸۴۸-۸۵۰).

### `requestStop()` — خطوط ۶۶۲–۶۷۲ (کامنت ۶۵۶–۶۶۱)
- مکانیزم سرور: `Session.stop` → `Job.request_stop` → پرچمی که کارگر در نقاط امن می‌خواند (executor بین دستورها، install بین فرمان‌ها، proposal/blueprint بین گام‌ها و واحدها — موازی jobs.py:۱۵۸-۱۵۹ و app.py:۸۷۳-۸۸۶). تعاونی است؛ دکمه تا گزارش «واقعاً تمام شد» دیده می‌ماند.
- ۶۶۳: دکمه disabled؛ ۶۶۴-۶۶۷: `POST /api/stop` (بدون body) → `addMessage(data.response||data.error||'...','bot')`؛ آزادی؛ اگر `data.status!=='working'` مخفی. ۶۶۸-۶۷۱: `.catch` → خطا + آزادی.

### شنوندهٔ سطح ماژول — خطوط ۶۷۴–۶۷۵
- `chatInput.addEventListener('input', …)`: `height='auto'` سپس `min(scrollHeight,120)px` — auto-resize textarea (سقف CSS `max-height:120px` خط ۹۶).

### بوت‌استرپ — خطوط ۶۷۷–۶۹۹
- `GET /api/chat-history` (۶۸۱)؛ منطق (کامنت ۶۷۷-۶۸۰: reload وسط build پانزده‌دقیقه‌ای عادی است و بدون این نوار خالی برمی‌گشت):
  - ۶۸۲: هر `m` از `data.history` (≤۵۰ از `Memory().get_history`, app.py:۱۱۲۶) با `m.role==='user'?'user':'bot'`.
  - ۶۸۵: `data.resume_hint` (پیام ازسرگیری پس از ری‌استارت؛ session.py:۸۵۵-۸۷۰ شمارش دستورهای نیمه‌کاره روی دیسک).
  - ۶۸۶: `fmApply(data.fm)`. ۶۸۷: `updateStages(data.state,null)`.
  - ۶۸۸-۶۹۵ (شغل در جریان): دوباره‌پیوستن به همان حلقهٔ poll — `sendBtn.disabled=true`، `stopBtn` نمایان، `FM.running=true`، `renderModeCard()`، `poll(data.job,null)`.
  - ۶۹۶-۶۹۸: وگرنه فقط `renderModeCard()`.
  - ۶۹۹: `.catch(()=>{})` — شکست بوت‌استرپ کاملاً خاموش است (بخش ۷).

### جدول handlerهای inline (HTML)

| عنصر | خط | handler |
|---|---|---|
| پیل ⚡ Quick | ۱۵۶ | `onclick="setMode('quick')"` |
| پیل 🔬 Standard | ۱۵۷ | `onclick="setMode('standard')"` |
| textarea | ۱۸۷ | `onkeydown="handleKey(event)"` |
| stopBtn | ۱۸۸ | `onclick="requestStop()"` |
| sendBtn | ۱۹۱ | `onclick="sendMsg()"` |
| ↻ ↗ ⟨ | ۲۰۲-۲۰۴ | `onclick="fmRefresh()/fmOpen()/fmToggle()"` |
| تب چت/پیش‌نمایش | ۲۲۴-۲۲۵ | `onclick="fmTab('chat'/'preview')"` |

### رشته‌های مهم فارسی UI

«ویرایش‌ها:» (۱۷۳) · «وب‌سایتی که می‌خواهی را توصیف کن...» (۱۸۷) · «توقف کار جاری» (۱۸۸) · «پیش‌نمایش زنده» (۲۰۰) · «تازه‌سازی پیش‌نمایش»/«بازکردن در تب جدید»/«بازکردن/بستن ستون پیش‌نمایش» (۲۰۲-۲۰۴) · «پیش‌نمایش سایت» (۲۱۲) · «هنوز خروجی‌ای نیست»/«اولین نسخهٔ سایت را از همین چت بسازید.» (۲۱۵-۲۱۶) · «💬 چت»/«🖼 پیش‌نمایش» (۲۲۴-۲۲۵) · «≈X دقیقه»/«≤X کال»/«نسخهٔ قابل‌نمایش»/«کامل · چند ساعت · سایت کامل» (۲۸۶-۲۹۱) · «تغییر مود ثبت نشد.» (۳۱۱) · «...Quick زیر ~X دقیقه یک نسخه می‌دهد.» (۳۳۶) · «بگو چه تغییری بدهم…» (۳۷۴) · «سایت زنده است»/«پیش‌نمایش استاتیک از خروجی فعلی»/«هنوز خروجی‌ای ساخته نشده است.»/«آخرین smoke: »/«⚠ » (۳۹۲-۳۹۶) · «⚡ Quick — نسخهٔ قابل‌نمایش می‌سازم»/«🔬 Standard — سایت کامل می‌سازم» (۴۳۷) · «در هر لحظه می‌توانید با دکمهٔ توقف، کار را متوقف کنید.» (۴۴۱) · «بودجه/سپری‌شده/ETA/فراتر رفته» (۵۰۱-۵۰۳) · نام گام‌ها (۲۵۲-۲۵۶). دو رشتهٔ انگلیسی ثابت: «Start a conversation»/«Describe a website you want to build, or ask anything.» (۱۸۰-۱۸۱).

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۲ | extends پایه + بلاک title | وراثت داربست و عنوان تب |
| ۴ | باز شدن `block content` | نقطهٔ تزریق بدنه در base.html:۱۸۳ |
| ۵–۹ | شروع `<style>` + کامنت طراحی FD | سندِ قصد: پوستهٔ دوستونی به سبک Google AI Studio، full-bleed از سقف ۱۲۸۰px |
| ۱۰–۱۳ | `.fm-shell`/`.fm-chat-col` | flex دوستونی با `height:calc(100vh-56px)` هم‌قد هدر sticky؛ `margin:0 calc(50% - 50vw)` برای خروج از cap مرکز |
| ۱۵–۱۹ | `.chat-header` | عنوان Chat + نقطهٔ سبز وضعیت (شبه‌المان `::before`) |
| ۲۱–۳۱ | استایل کارت مود و پیل‌ها | دو پیل + یک‌خط اعداد؛ کامنت ۲۱-۲۴ اعلان «هیچ عددی هاردکد نیست، منبع /api/chat-history» |
| ۳۳–۳۷ | `.chat-messages`/`.chat-empty` | اسکرول عمودی ستون پیام و حالت خالی |
| ۳۹–۵۰ | `.msg*` + `msgIn` | حباب‌های user (راست‌چین، گرادیان) و bot (سطحی) + انیمیشن ورود |
| ۵۲–۵۷ | `.fm-scope-card` | کارت دامنهٔ درون-چت؛ کامنت ۵۲-۵۳ «تا quick نتواند خودش را سایت کامل جا بزند» |
| ۵۹–۸۵ | استایل نوار مراحل | ۵ گره (کامنت ۵۹-۶۲: state ششم «live» می‌بندد نه اضافه می‌کند)؛ fill گرادیان؛ انیمیشن active (۷۰-۷۲: مرحلهٔ ۱۵ دقیقه‌ای یخ‌زده به‌نظر نرسد)؛ حالت over کهربایی (۷۳-۷۵)؛ بودجه RTL (۸۳-۸۴)؛ media 640 |
| ۸۷–۹۲ | استایل چیپ‌های ویرایش | مخفی تا ثبت اولین ویرایش |
| ۹۴–۱۰۳ | ناحیهٔ ورودی | textarea سقف ۱۲۰px + دکمه‌های ارسال/توقف با حالت‌های hover/active/disabled |
| ۱۰۵–۱۲۳ | استایل ستون پیش‌نمایش | `flex:0 0 50%`؛ ⚠ `var(--surface-1)` (۱۰۶)؛ نقطهٔ live درخشان (۱۱۱)؛ status-strip تک‌خطی (کامنت ۱۱۵-۱۱۶: «هرچه پایپ‌لاین آخرین بار ثبت کرده، عیناً»)؛ iframe absolute inset-0 |
| ۱۲۵–۱۴۱ | تب موبایل | media 900: دو ستون → دو تب با دکمهٔ شناور پایین؛ `font-size:16px` ورودی (۱۴۰) ضد زوم iOS |
| ۱۴۲ | بستن `</style>` | — |
| ۱۴۴–۱۶۱ | مارک‌آپ ستون چت: هدر + SVG + کارت مود | پیل‌ها inert تا رسیدن fm (کامنت ۱۵۱-۱۵۳) |
| ۱۶۳–۱۶۹ | مارک‌آپ stageBar | اسکلت ایستا (کامنت ۱۶۳-۱۶۴) |
| ۱۷۱–۱۷۵ | مارک‌آپ چیپ‌ها | برچسب فارسی «ویرایش‌ها:» + ردیف |
| ۱۷۷–۱۸۳ | مارک‌آپ پیام‌ها + حالت خالی | متن انگلیسی دعوت (۱۸۰-۱۸۱) |
| ۱۸۵–۱۹۵ | ناحیهٔ ورودی: textarea/stopBtn/sendBtn | placeholder فارسی؛ stopBtn با `background:var(--danger)` inline و مخفی |
| ۱۹۶–۱۹۷ | بستن ستون چت | — |
| ۱۹۸–۲۱۹ | ستون پیش‌نمایش: سربرگ + دکمه‌ها + strip + iframe/empty | iframe با `referrerpolicy="no-referrer"` و کامنت امنیتی T1.2 (۲۰۹-۲۱۱) |
| ۲۲۰ | بستن `.fm-shell` | — |
| ۲۲۲–۲۲۶ | تب‌های موبایل | دو دکمهٔ شناور |
| ۲۲۸–۲۴۶ | شروع `<script>` + ۱۸ مرجع DOM | کشِ یکجای عناصر |
| ۲۴۸–۲۵۹ | STAGES/REACHED + کامنت واژگان سرور | قرارداد نمایشی پایپ‌لاین |
| ۲۶۱–۲۶۷ | FM + کامنت تک‌منبعی سرور | «هیچ عدد بودجه و هیچ fact سایت سمت کلاینت تصمیم گرفته نمی‌شود» |
| ۲۶۹–۲۷۸ | fmtSecs/fmtBudget | فرمت زمان برای همهٔ نمایش‌ها |
| ۲۸۰–۲۹۲ | modeText | یک‌خط صادقانهٔ مود |
| ۲۹۴–۳۰۳ | renderModeCard | همگام‌سازی پیل‌ها با FM |
| ۳۰۵–۳۱۷ | setMode | تغییر مود با POST + بازخورد درون-چت |
| ۳۱۹–۳۴۴ | previewSrc/renderPreview | اولویت منبع پیش‌نمایش + نگهبان ضد reload |
| ۳۴۵–۳۵۸ | fmRefresh/fmOpen | cache-bust و بازکردن بیرونی |
| ۳۵۹–۳۷۰ | fmToggle/fmTab | جمع‌کردن ستون و تب موبایل |
| ۳۷۲–۳۹۸ | renderEditState/Chips/Status | حالت ویرایش، چیپ‌ها، نوار وضعیت |
| ۴۰۰–۴۱۷ | fmApply | مصرف‌کنندهٔ واحد بلاک fm |
| ۴۱۹–۴۲۹ | fmOnJobFinished | رفرش پیش‌نمایش پس از پایان شغل؛ پل رویدادهای آتی FC |
| ۴۳۱–۴۴۴ | addScopeCard | ثبت سه عدد مود در ترانسکریپت هنگام شروع |
| ۴۴۶–۴۵۴ | ساخت گره‌های stage + stageNodes | مارک‌آپ ایستای نوار |
| ۴۵۶–۵۱۴ | updateStages (با JSDoc) | رسم نوار + سه‌گانهٔ بودجه/سپری/ETA + clamp 8–92 |
| ۵۱۶–۵۳۹ | addMessage | append امن پیام با زمان و اسکرول |
| ۵۴۱–۵۴۳ | handleKey | Enter=ارسال، Shift+Enter=خط جدید |
| ۵۴۵–۵۷۱ | render | نتیجهٔ نهایی: چیپ‌های preview یا پیام/خطا |
| ۵۷۳–۶۰۶ | poll | حلقهٔ ۲s پیشرفت + پایان + retry 4s |
| ۶۰۸–۶۵۴ | sendMsg | نوبت کامل کاربر: dots → POST → شروع poll/پاسخ |
| ۶۵۶–۶۷۲ | requestStop | توقف تعاونی |
| ۶۷۴–۶۷۵ | autosize textarea | UX ورودی چندخطی |
| ۶۷۷–۶۹۹ | بوت‌استرپ chat-history | بازیابی ترانسکریپت/state/شغل در جریان پس از reload |
| ۷۰۰ | بستن `</script>` | — |
| ۷۰۱ | `{% endblock %}` | بستن بلاک content |

پوشش ۱ تا ۷۰۱ بدون شکاف.

## ۷) بازبینی سخت‌گیرانه

1. **Context مردهٔ رندر (app.py:820 ↔ کل فایل):** سرور `config=cfg().public_data()` می‌فرستد اما قالب **هیچ `{{ }}` ندارد** (فقط ۴ تگ Jinja در ۱/۲/۴/۷۰۱ — راستی‌آزمایی Grep). کل داده از fetch می‌آید؛ نتیجه: رندر اولیه همیشه اسکلت خالی است، state درون HTML سرو نمی‌شود (خوب برای کش/امنیت) اما context پاس‌شده کاملاً بی‌اثر است و با الگوی بقیهٔ قالب‌ها (admin/index که context را مصرف می‌کنند) ناسازگار است.
2. **متغیر CSS تعریف‌نشده — chat.html:106:** `background:var(--surface-1)` در `:root` پایه (base.html:12-26) وجود ندارد → پس‌زمینهٔ ستون پیش‌نمایش به transparent fallback می‌کند و رنگ قصدشده هرگز اعمال نمی‌شود. بی‌صدا و بدون تست.
3. **`job.over_budget` هیچ تولیدکننده‌ای ندارد — chat.html:480:** Grep کل `src/`: تنها وقوعِ `over_budget` همین خط است؛ `Job.snapshot()` (jobs.py:143-154) چنین فیلدی نمی‌فرستد و app.py هم اضافه نمی‌کند → کلاس `over` روی گره هرگز ست نمی‌شود و **fill کهربایی `.stage-node.over .stage-fill` (CSS خط ۷۵) کد مرده است**؛ فقط متن بودجه (۵۰۴، محاسبهٔ سمت کلاینت `elapsed>budget` در ۴۹۹) کهربایی می‌شود. ادعای کامنت ۷۳-۷۴ («بودجه‌ای که خرج‌شده خوانده نشود دکور است») نیمه‌عمل است.
4. **خطای خام/انگلیسی به‌جای پیام فارسی سرور — chat.html:569 و ۶۳۲:** ترتیب `data.error||data.response` خطا را مقدم می‌دارد؛ اما سرور در poll پایان‌یافته `error=job.error` خام (app.py:۹۴۱) و پاسخ فارسی دوستانهٔ `❌ …` را در `response` می‌گذارد، و در `unknown job` (app.py:۹۰۴-۹۰۶) `error:'unknown job'` انگلیسی در کنار `response:'این کار دیگر در حال اجرا نیست.'` می‌فرستد → در هر دو مورد کاربر متن فنی/انگلیسی می‌بیند و پیام فارسی هرگز رندر نمی‌شود.
5. **Enter بدون گارد → نوبت‌های موازی و رقابت حذف پیام — chat.html:۵۴۱-۵۴۳ با ۶۱۴:** `sendMsg` دکمه را disable می‌کند اما `handleKey` وضعیت disabled را چک نمی‌کند؛ Enter در حین انتظار پاسخ، پیام دوم را موازی می‌فرستد (دو dots، دو POST، دو poll). به‌علاوه هر دو مسیر حذفِ «آخرین» حباب از `chatMessages.lastChild` استفاده می‌کنند (۵۸۵، ۶۲۹-۶۳۰، ۶۴۹-۶۵۰)؛ هر `addMessage` هم‌زمان (خطای `setMode` ۳۱۱، `resume_hint` ۶۸۵، حباب poll جاری) باعث حذف پیام اشتباه می‌شود.
6. **کوری کامل UI در طول live-edit — chat.html:۲۵۱-۲۵۹ × session.py:۱۰۳۵/۴۹:** kind `'edit'` در STAGES نیست و state `'live_editing'` در REACHED نیست → در کل عمر ویرایش زنده `done=0` و `activeIndex=-1` → نوار مراحل مخفی می‌شود (۴۷۴) و بودجهٔ edit (120s/≤2 call، core/config) هرگز در `stageBudget` نمی‌نشیند؛ فقط حباب poll و چیپ‌ها خبر می‌دهند. (شاید عمدی باشد، اما با فلسفهٔ «نوار = هر شغل طولانی» در تنش است.)
7. **retry بی‌نهایت بدون بک‌آف — chat.html:۶۰۱-۶۰۵:** هر شکست شبکه‌ای poll را هر ۴ ثانیه تا ابد تکرار می‌کند؛ در این فاصله `FM.running=true` و `sendBtn` قفل می‌ماند و هیچ پیامی به کاربر داده نمی‌شود؛ اگر سرور برای همیشه از دسترس خارج شده باشد، تب باز پایش بی‌صدا ادامه می‌دهد (هرچند ۴۰۴ JSON سرور از مسیر عادی پایان می‌یابد، قطعیِ واقعی شبکه پایان ندارد).
8. **بوت‌استرپ بی‌سروصدا — chat.html:۶۹۹:** `.catch(()=>{})` شکست `chat-history` را کامل قورت می‌دهد؛ صفحه خالی/گمراه‌کننده می‌ماند بدون هیچ نشانه‌ای.
9. **فیلد مردهٔ payload — chat.html:۴۰۳-۴۱۷ × app.py:۳۰۹:** `fm.default_mode` سرور می‌فرستد اما `fmApply` هرگز نمی‌خواند (مود فقط از `fm.mode`).
10. **امنیت — وضعیت قوی با دو حاشیه:** همهٔ متون با `textContent` (۵۲۸، ۵۵۲-۵۶۳، ۳۸۶) و innerHTML فقط با رشتهٔ ایستا (۴۴۹) → XSS از پاسخ مدل/نام فایل مسدود. لینک‌ها `encodeURIComponent`+`rel=noopener` (۵۵۹-۵۶۱) و `window.open` با noopener (۳۵۷). اما iframe (۲۱۲) **بدون `sandbox`** است و امنیتش تماماً به origin جداکنندهٔ خروجی + CSP `frame-ancestors` (OUTPUT_CSP؛ تست‌های test_fast_mode_ui.py:۲۱۳-۲۳۲) وابسته است — اشتباه پیکربندی `OUTPUT_URL` هم‌origin، اجرای اسکریپت سایت تولیدی در پهنهٔ ادمین را ممکن می‌کند.
11. **دسترسی‌پذیری/UX:** دکمه‌های آیکونی ↻↗⟨ (۲۰۲-۲۰۴) فقط `title` دارند (بدون `aria-label`)؛ هیچ `aria-live` برای پیام‌های در حال جریان؛ اسکرول اجباری به پایین در هر `addMessage` (۵۳۸) با هر poll ۲ ثانیه‌ای خواندنِ بالای ترانسکریپت را ناممکن می‌کند؛ بوت‌استرپ بدون حالت لودینگ.
12. **ریسک drift واژگان — chat.html:۲۵۹ × session.py:۴۰-۴۴:** کامنت ۲۴۸-۲۴۹ ادعا می‌کند «vocabulary سرور است تا دو طرف از هم دور نشوند»، اما هیچ تستی در `tests/` نگاشت STAGES/REACHED به ثابت‌های session را قفل نکرده (Grep tests بدون نتیجه برای REACHED)؛ تغییر نام یک state سمت سرور، نوار را بی‌صدا برای همیشه خاموش می‌کند (fallback `||0` در ۴۶۹).

## ۸) اتصال‌ها

**رندر و ورودی‌ها:**
- `app.py:816-820` — مسیر `GET /admin/chat` (گارد `require_login` → redirect `/login`)، تنها نقطهٔ رندر.
- لینک‌دهندگان به `/admin/chat`: `base.html:165` (ناوبری همیشگی)، `index.html:175,220` (CTA صفحهٔ خانه)، `admin.html:78,129,138` (داشبورد).

**endpointهای مصرفی (همه در app.py):** `/api/chat-history` ۱۱۰۹-۱۱۳۴ (بوت‌استرپ + `_collect_finished` + sweep) · `/api/chat` ۸۳۶-۸۷۱ (rate-limit اختصاصی خط ۱۲۸) · `/api/build/<job_id>` ۸۸۸-۹۴۴ (`POLL_LOG_LINES=12` خط ۴۶؛ renameهای `job_state/job` ۹۲۰-۹۲۱؛ state مکالمه ۹۲۹؛ merge نتیجه ۹۳۵-۹۳۸) · `/api/stop` ۸۷۳-۸۸۶ · `/api/save-depth` ۱۱۳۶-۱۴۹ · `/preview/<path:filename>` ۷۲۸-۷۳۸ (redirect به origin خروجی؛ 503 بدون OUTPUT_URL).

**قراردادهای دادهٔ سرور:** `_fm_payload` (app.py:۲۷۸-۳۲۳؛ `FM_EDITS_MAX=12` خط ۲۷۵) — `Job.snapshot` (jobs.py:۱۳۷-۱۵۴؛ `RUNNING='running'` خط ۴۳، `request_stop` خط ۱۵۸) — `_say` (session.py:۳۴۷-۳۶۰: `response/status/state/files/job`) — `_progress` (app.py:۲۶۰-۲۷۰: `label · d/t · now`) — ثابت‌های state (session.py:۴۰-۴۴، `LIVE_EDITING` ۴۹، heal ۳۹۲-۳۹۶) — `_launch` kinds (session.py:۶۱۹/۷۹۱/۹۲۳/۹۶۲/۱۰۳۵) — کامپایل هم‌زمان (session.py:۸۰۵-۸۳۴) — `resume_hint`/`_start_opening` (session.py:۸۵۵-۸۸۵) — wrapper CSRF (base.html:۲۰۶-۲۲۳).

**تست‌هایی که این قالب/رفتارش را می‌زنند (Grep در tests/):**
- `tests/test_fast_mode_ui.py:280-288` — `test_chat_page_renders_two_column_shell`: کلاس‌های `fm-shell/fm-chat-col/fm-preview/...` در رندر `/admin/chat`.
- `:291-306` — `test_chat_page_ships_no_hardcoded_budget`: اسکریپت صفحه نباید عدد بودجهٔ هاردکد داشته باشد (قرارداد کامنت ۲۱-۲۴).
- `:308-330+` — `_chat_script`: استخراج اسکریپتِ همین فایل از رندر (تشخیص با محتوا، خط ۳۰۹) و هارنس Node شش-سناریویی که همین JS را اجرا می‌کند (`byId['fmFrame']`, `byId['chatInput']`, `byId['chatMessages']` — ۳۵۸/۳۹۶).
- `:110-131` — بلاک fm در `/api/chat-history` (پیش‌فرض quick، اعداد config).
- `:213-232, 235-260` — CSP و frame-ancestors همین iframe.
- `tests/test_web.py:374-387` — بدون نسخهٔ هاردکد `vN.N` در قالب‌ها؛ `:390-408` — بدون تئاتر (`Security check`/`deploy --instant`)؛ `:99-119` — regression لینک‌های `/preview`؛ `:183-190` — 401 برای همهٔ APIها بدون ورود؛ `:443+` (chat/history/job sweep/stop).
- `tests/test_web_security.py:15,45-52,131-137` — `/api/save-depth` (اعتبارسنجی depth، CSRF، لاگ rate).
- `tests/test_fonts.py:8,17` — قالب‌ها بدون فونت ریموت؛ `tests/test_artifacts.py:4` — قالب‌ها با پکیج ship می‌شوند؛ `tests/test_fastmode_fc.py:185` — پک دقیقاً ۱۰ قالب.

**این فایل چه چیزهایی را صدا می‌زند/می‌سازد:** ۵ endpoint (بالا)، origin خروجی در iframe و tab جدید، و هیچ import سروری ندارد.
