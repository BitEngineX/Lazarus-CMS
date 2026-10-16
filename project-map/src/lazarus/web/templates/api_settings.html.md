# مستند کامل فایل `src/lazarus/web/templates/api_settings.html`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر نسبی | `src/lazarus/web/templates/api_settings.html` |
| تعداد خطوط واقعی | ۲۹۶ (با `wc -l` راستی‌آزمایی شد؛ 17458 بایت) |
| نوع فایل | قالب Jinja2 (HTML + `<style>` داخلی خطوط ۵–۵۵ + یک بلاک `<script>` بزرگ خطوط ۱۳۹–۲۹۵) |
| جایگاه در پکیج | `lazarus.web.templates` — قالب صفحهٔ پیکربندی AI provider؛ یکی از ۱۰ قالب پوشهٔ `templates/` |
| نقش یک‌خطی | مدیریت مدل‌های AI: اضافه‌کردن مدل (نام/URL/کلید)، واکشی فهرست مدل‌ها از provider، تست و فعال‌سازی و حذف مدل‌های ذخیره‌شده، از طریق ۶ اندپوینت JSON |

## ۲) جایگاه در معماری

این فایل رابط کاربری سمت ادمین برای تنظیم `config.data["api"]` و `config.data["models"]` است و فقط توسط روتهٔ `GET /admin/settings/api` در `src/lazarus/web/app.py:828-832` با `render_template("api_settings.html", config=cfg().public_data())` رندر می‌شود. با `{% extends "base.html" %}` (خط ۱) روی اسکلت مشترک می‌نشیند، CSS خود را inline حمل می‌کند (۵–۵۵) و تمام منطق تعاملی را در یک `<script>` وانیلا (بدون فریم‌ورک) دارد که با ۶ روتهٔ JSON در `app.py` حرف می‌زند: `POST /api/fetch-models` (946)، `POST /api/test-model` (973)، `POST /api/save-api` (1056)، `POST /api/add-model` (1085)، `POST /api/remove-model` (1096)، `GET /api/models-list` (1159). مالکیت اصلی آن: قرارداد «کلید هرگز به مرورگر نمی‌رسد» — `/api/models-list` و `config` هر دو redact شده‌اند، پس JS به‌جای کلید فقط `model_index` می‌فرستد و سرور کلید ذخیره‌شده را خودش resolve می‌کند (کامنت‌های ۲۷۱–۲۷۳ و ۲۸۴–۲۸۵؛ پیاده‌سازی `_saved_model` در `app.py:326-339`). کارت «Active Model» سرور-رندر است و طبق کامنت ۱۰۰–۱۰۲ از `config.api` می‌آید (رفع رگرسیون T1.6 که `models[0]` را نشان می‌داد). کل صفحه با `dir="ltr"` (خط ۵۷) به زور چپ‌به‌راست است — تنها صفحهٔ ادمین که صریحاً جهت‌دهی می‌شود.

## ۳) وابستگی‌ها

فایل قالب است؛ import پایتونی ندارد. ارجاع‌های مفهومی:

| ارجاع | از کجا | دقیقاً برای چه |
|---|---|---|
| `{% extends "base.html" %}` (خط ۱) | `templates/base.html` | اسکلت، fetch-wrapper، متادیتای CSRF، فونت‌های محلی |
| بلاک‌های `title` / `content` | `base.html` | جای‌گذاری عنوان و بدنه |
| `config` | آرگومان روت `app.py:832` ← `cfg().public_data()` (`core/config.py:256-273`) | خواندن `config.api.model` و `config.api.url` در خطوط ۱۰۳–۱۰۵؛ `api.key`، `models[].key`، `password_hash`، `secret_key` در این نما حذف شده‌اند |
| `POST /api/fetch-models` | `app.py:946-971` | واکشی `GET {api_url}/models` با کلید پست‌شده؛ خروجی `{models:[...sorted ids]}` یا `{error, models:[]}` |
| `POST /api/test-model` | `app.py:973-1024` | چت آزمایشی `say ok` با `max_tokens:10`؛ کلید با `model_index` سمت سرور resolve می‌شود؛ خروجی `{ok, response(≤50char), model}` یا `{ok:false, error}` |
| `POST /api/save-api` | `app.py:1056-1083` | فعال‌سازی: با `model_index` سه‌تایی url+key+model را باهم کپی می‌کند |
| `POST /api/add-model` | `app.py:1085-1094` | ذخیرهٔ `{name,url,key}` در `config.data["models"]` (`config.py:242-246`) |
| `POST /api/remove-model` | `app.py:1096-1107` | حذف با `{index}` (`config.py:248-252`) |
| `GET /api/models-list` | `app.py:1159-1168` | فهرست مدل‌های ذخیره‌شده بدون کلید: `{models:[{name,url}]}` |
| `_key_destination_error` | `app.py:395-420` | گیت مقصد کلید (https یا loopback یا `api_url_allowlist`) — پشت هشدار خط ۷۵ و هر دو روتهٔ ارسال‌کنندهٔ کلید |
| `_saved_model` | `app.py:326-339` | تبدیل `model_index` به مدخل ذخیره‌شده (None برای ایندکس خراب) |
| فونت‌ها | `base.html` → `static/fonts/fonts.css` | `'Space Grotesk'` (خط ۲۱، ۲۷) و `'JetBrains Mono'` (۴۴، ۴۵، ۴۷، ۱۰۴، ۱۰۵) در font-familyها |
| متادیتای CSRF/fetch-wrapper | `base.html` | این صفحه خودش CSRF ارسال نمی‌کند — روتهای JSONِ فراخوانی‌شده مستثنای گیت CSRF فرم هستند و به session-cookie متکی‌اند |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

در `<script>`، متغیرهای سطح بلاک (خط ۱۴۰) و ثابت‌های CSS:

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `fetchedModels` (۱۴۰) | `let` آرایه | `[]` | نتایج خام `/api/fetch-models` (آرایهٔ رشتهٔ id مدل) — منبع فیلتر جستجو |
| `filteredFetched` (۱۴۰) | `let` آرایه | `[]` | زیرمجموعهٔ فعالِ `fetchedModels` پس از فیلتر؛ چیزی که `renderFetched` می‌کشد |
| `savedModels` (۱۴۰) | `let` آرایه | `[]` | مدخل‌های `{name,url}` (بدون کلید) از `/api/models-list`؛ ایندکس آرایه = ایندکس سمت سرور |
| `@keyframes fU` (۸) | keyframes CSS | fade-up 16px | انیمیشن ورود هدر (0.1s) و گرید (0.2s) |
| `.settings` (۶) | کلاس CSS | padding 2rem؛ max-width 1000px | کانتینر ریشه (dir=ltr در خط ۵۷) |
| `.settings-card` (۱۳–۱۵) | کلاس CSS | شیشه‌ای rgba(30,30,40,.6)+blur؛ hover حاشیه 0.3؛ `.full` = `grid-column:1/-1` | کارت‌های چهارگانه |
| `.form-input` (۲۱–۲۳) | کلاس CSS | فونت Space Grotesk؛ focus: حاشیهٔ primary + حلقهٔ آبی 0.12 | ورودی‌های Name/URL/Key و جستجو |
| `.btn / .btn-primary / .btn-secondary / .btn-danger / .btn-sm` (۲۷–۳۴) | کلاس‌های CSS | primary گرادیان brand؛ secondary سطح ۳؛ danger قرمز 239,68,68 | دکمه‌های همهٔ اکشن‌ها |
| `.status-msg.success/.error/.loading` (۳۶–۳۹) | کلاس CSS | سبز 34,197,94 / قرمز / آبی 59,130,246 (`--success`/`--danger`/`--info`) | جعبهٔ وضعیت کارت Add Model (`#status`) |
| `.model-list` (۴۱) | کلاس CSS | ستون، max-height 400px، overflow-y | اسکرول فهرست مدل‌ها |
| `.model-name/.model-url/.model-result` (۴۴–۵۰) | کلاس‌های CSS | JetBrains Mono؛ result حالت success/error/loading | ردیف مدل و نتیجهٔ تست/فعال‌سازی |
| `.empty-state` (۵۲) | کلاس CSS | وسط‌چین، متن subtle | «No models found»/«No saved models»/«No results» |
| `@media(max-width:768px)` (۵۴) | media query | گرید تک‌ستونه؛ form-row عمودی | ریسپانسیو |
| رشتهٔ مقصد `https://api.example.com/v1` (۷۳) | placeholder | — | نمونهٔ Base URL |
| رشتهٔ placeholder `sk-...` (۸۰) | placeholder | — | نمونهٔ فرمت کلید OpenAI-سازگار |

## ۵) کلاس‌ها و توابع

کلاس پایتونی/JS وجود ندارد؛ ۱۳ تابع JS + یک فراخوانی سطح بالا + ۴ `addEventListener` + ۵ هندلر inline HTML. همه بدون استثنا:

| تابع | امضا (خط) | ورودی | خروجی | منطق گام‌به‌گام | عوارض جانبی/IO |
|---|---|---|---|---|---|
| `setStatus` | `setStatus(el, text, kind)` (۱۴۴–۱۵۰) | `el` گرهٔ کانتینر، `text` رشته، `kind` رشتهٔ اختیاری | — | ۱) `el.textContent=''` (پاک‌سازی) ۲) ساخت `div.status-msg` با کلاس `'status-msg '+(kind\|\|'')` ۳) `msg.textContent=text` ۴) append | عمداً `textContent` نه `innerHTML` (کامنت ۱۴۲–۱۴۳: دفاع XSS در برابر `d.error` و نام/URL سرور-مبدا) |
| `fetchModels` | `fetchModels()` (۱۵۱–۱۶۳) | — (می‌خواند `#new_url`، `#new_key`) | — | ۱) url/key از ورودی‌ها ۲) خالی → `setStatus(...,'URL and Key are required','error')` ۳) `confirm('Your API key will be sent to this URL:\n'+url+'\nContinue?')` — رد = بازگشت ۴) وضعیت loading «Fetching models...» ۵) `fetch('/api/fetch-models', POST JSON {api_url,api_key})` ۶) `d.models` غیرفخالی → ذخیره در دو آرایه، `renderFetched()`، نمایش `#fetched_section`، پیام «Found N models» ۷) وگرنه `d.error\|\|'No models found'` | **بدون `.catch()`** — قطع شبکه/JSON خراب یعنی «Fetching models...» تا ابد؛ کلید در بدنهٔ request به سرور خودی می‌رود و بعد سرور به مقصد |
| `renderFetched` | `renderFetched()` (۱۶۴–۱۹۱) | — (می‌خواند `filteredFetched`) | — | ۱) `box.textContent=''` ۲) خالی → `empty-state` «No models found» ۳) برای هر `m`: ساخت `.model-item` شامل `.model-name` (textContent=m) و دکمهٔ «Select» با `addEventListener('click',()=>selectFetchedModel(m))` | DOM بازسازی کامل؛ نام مدل فقط به‌صورت text تزریق می‌شود |
| `filterFetched` | `filterFetched()` (۱۹۲) | — (می‌خواند `#search_fetched`) | — | one-liner: `q` به lowercase، `filteredFetched = fetchedModels.filter(m=>m.toLowerCase().includes(q))`، سپس `renderFetched()` | هندلر `oninput` خط ۱۲۳ |
| `selectFetchedModel` | `selectFetchedModel(n)` (۱۹۳) | `n` نام مدل | — | one-liner: پرکردن `#new_name` با n، `setStatus(...,'Selected: '+n,'success')`، `window.scrollTo({top:0,behavior:'smooth'})` | فیلد کلید/URL دست‌نخورده می‌ماند |
| `addModel` | `addModel()` (۱۹۵–۲۰۴) | — (می‌خواند `#new_name`,`#new_url`,`#new_key`) | — | ۱) سه فیلد ۲) خالی → «All fields are required» ۳) `fetch('/api/add-model', POST {name,url,key})` ۴) `d.ok` → «Saved: n»، خالی‌کردن `#new_name`، `loadSaved()` ۵) وگرنه `d.error\|\|'Error'` | بدون `.catch()`؛ اعتبارسنجی URL/فرمت کلید نه سمت کلاینت و نه در روتهٔ add (ذخیره بی‌گیت؛ گیت مقصد فقط هنگام ارسال) |
| `loadSaved` | `loadSaved()` (۲۰۶) | — | — | one-liner: `fetch('/api/models-list')` → `savedModels=d.models\|\|[]` → `renderSaved()` | **روته بدون require_login پاس‌شده به UI مدیریت نمی‌شود**؛ ۴۰۱ یعنی `d.models` undefined → لیست خالی |
| `_savedItem` | `_savedItem(m,i)` (۲۰۷–۲۳۷) | `m` مدخل `{name,url}`، `i` ایندکس در `savedModels` | گرهٔ `.model-item` | ۱) `.model-name` (textContent=m.name) و `.model-url` (textContent=m.url) ۲) `div.model-result` با `id='model-result-'+i` و `display:none` ۳) سه دکمه: «Test» → `testSaved(i)`، «Use» → `useSaved(i)`، «Delete» → `removeSaved(i)` با addEventListener (۲۲۷، ۲۳۰، ۲۳۳) | return (نه append)؛ append توسط دو caller انجام می‌شود |
| `renderSaved` | `renderSaved()` (۲۳۸–۲۴۹) | — | — | پاک‌سازی `#saved_list`؛ خالی → «No saved models»؛ وگرنه `savedModels.forEach((m,i)=>box.appendChild(_savedItem(m,i)))` | — |
| `filterSaved` | `filterSaved()` (۲۵۰–۲۶۳) | — (می‌خواند `#search_saved`) | — | ۱) `q` lowercase ۲) `f = savedModels.filter(m=>m.name...includes(q)\|\|m.url...includes(q))` ۳) پاک‌سازی box ۴) خالی → «No results» ۵) `f.forEach(m=>box.appendChild(_savedItem(m,savedModels.indexOf(m))))` | `indexOf` روی مرجع شیء — ایندکس اصلی حفظ می‌شود تا دکمه‌ها درست کار کنند |
| `testSaved` | `testSaved(i)` (۲۶۵–۲۷۸) | `i` ایندکس | — | ۱) `m=savedModels[i]`؛ `el=#model-result-i`؛ نبود → return ۲) `confirm('Your API key for '+m.name+' will be sent to:\n'+m.url+'\nContinue?')` ۳) el: کلاس loading، متن «Testing name...»، visible ۴) `fetch('/api/test-model', POST {model_index:i})` — کامنت ۲۷۱–۲۷۳: کلید به مرورگر نمی‌رسد، ایندکس کافی است؛ فرستادن `m.key` یعنی undefined ۵) `d.ok` → «OK: d.response» وگرنه `d.error` | بدون `.catch()`؛ اگر پاسخ JSON نباشد، `d.error` undefined → متن «undefined» در جعبهٔ نتیجه |
| `useSaved` | `useSaved(i)` (۲۷۹–۲۹۱) | `i` ایندکس | — | ۱) m و el مثل بالا ۲) loading «Activating name...» (بدون confirm) ۳) `fetch('/api/save-api', POST {model_index:i})` — کامنت ۲۸۴–۲۸۵: فعال‌سازی url+key+model را باهم کپی می‌کند تا provider با کلید کهنه جفت نشود ۴) el نتیجه ۵) **`location.reload()` بی‌قید و شرط** (۲۸۹؛ کامنت: کارت سرور-رندر از config.api است) | reload روی مسیر خطا هم اجرا می‌شود → پیام خطا هرگز دیده نمی‌شود (یافتهٔ ۷) |
| `removeSaved` | `removeSaved(i)` (۲۹۲) | `i` ایندکس | — | one-liner: `fetch('/api/remove-model', POST {index:i})` → `.then(()=>loadSaved())` | **بدون confirm، بدون بررسی `d.ok`، بدون `.catch()`** — حذف مخرب بی‌تأیید و با خطای خاموش (یافتهٔ ۷) |
| فراخوانی سطح بالا | `loadSaved();` (۲۹۴) | — | — | در پایان script، فهرست ذخیره‌شده‌ها را پر می‌کند | تنها کد اجراشوندهٔ خودکار |

**هندلرهای inline در HTML:** `onclick="fetchModels()"` (۸۳)، `onclick="addModel()"` (۸۷)، `onclick="location.reload()"` (۱۱۲)، `oninput="filterFetched()"` (۱۲۳)، `oninput="filterSaved()"` (۱۳۲).

**addEventListenerها:** خط ۱۸۵ (Select → `selectFetchedModel(m)`)، خط ۲۲۷ (Test → `testSaved(i)`)، خط ۲۳۰ (Use → `useSaved(i)`)، خط ۲۳۳ (Delete → `removeSaved(i)`). هیچ `EventSource` و هیچ `WebSocket` وجود ندارد.

**fetchها (۶):** خط ۱۵۸ `/api/fetch-models`، ۱۹۹ `/api/add-model`، ۲۰۶ `/api/models-list`، ۲۷۴ `/api/test-model`، ۲۸۶ `/api/save-api`، ۲۹۲ `/api/remove-model`.

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱ | `{% extends "base.html" %}` | اتصال به اسکلت مشترک |
| ۲ | `{% block title %}API Settings — LAZARUS{% endblock %}` | عنوان تب |
| ۴ | `{% block content %}` | آغاز بدنه |
| ۵–۵۵ | `<style>`: ۶ `.settings*`، ۴ `.form*`، ۵ `.btn*`، ۴ `.status-msg*`، ۷ `.model*`، `.empty-state`، media query 768px | استایل کامل صفحه بدون CSS خارجی |
| ۵۷ | `<div class="settings" dir="ltr" style="direction:ltr;text-align:left">` | قفل جهت LTR — صفحهٔ انگلیسی در اپ فارسی |
| ۵۸–۶۱ | هدر: `<h1>API Settings</h1>` و `<p>Configure your AI provider and manage models.</p>` | عنوان و توضیح (رشته‌های مهم UI) |
| ۶۳ | بازکردن `.settings-grid` | چیدمان دوستونه |
| ۶۴–۶۶ | کارت «Add Model» با آیکون + | فرم افزودن مدل |
| ۶۷–۷۰ | `label Name` + `<input id="new_name" placeholder="e.g. OpenCode">` | شناسهٔ دلخواه مدل |
| ۷۱–۷۷ | `label Base URL` + `<input id="new_url" placeholder="https://api.example.com/v1">` + هشدار ⚠ خط ۷۵: «Fetching models or testing sends your API key to this URL. Keys only travel to https hosts (or loopback / hosts the operator allowlisted in `<code>api_url_allowlist</code>`)» | سند قرارداد گیت کلید (`app.py:395-420`) در رابط — رشتهٔ امنیتی مهم UI |
| ۷۸–۸۱ | `label API Key` + `<input type="password" id="new_key" placeholder="sk-...">` | کلید provider؛ type=password برای ماسک |
| ۸۲–۹۱ | دکمه‌های «Fetch Models» (`onclick="fetchModels()"`) و «Save Model» (`onclick="addModel()"`) با آیکون | دو اکشن اصلی کارت |
| ۹۲ | `<div id="status"></div>` | لنگر جعبه‌های وضعیت setStatus |
| ۹۵–۹۷ | کارت «Active Model» با آیکون check | نمایش provider فعلی |
| ۹۸–۹۹ | کانتینر `#activeModelInfo` و برچسب «CURRENT MODEL» | ظاهر کارت |
| ۱۰۰–۱۰۲ | کامنت Jinja `{# ... #}`: کارت قبلاً `models[0]` از `/api/models-list` را نشان می‌داد یعنی اولین ذخیره‌شده، نه provider واقعی چت | سند رگرسیون T1.6 — منبع حقیقت الان `config.api` است |
| ۱۰۳ | `{% if config.api and config.api.model %}` | انشعاب تنظیم‌شده/خالی — تنها شرط سرور-رندر فایل |
| ۱۰۴–۱۰۵ | `{{ config.api.model }}` در `#activeModelName` و `{{ config.api.url }}` در `#activeModelUrl` | نام و URL مدل فعال (auto-escape Jinja؛ کلید در public_data حذف شده) |
| ۱۰۶–۱۰۹ | `{% else %}`: `#activeModelName` = «No model configured»، `#activeModelUrl` خالی، `{% endif %}` | حالت اول-راه‌اندازی |
| ۱۱۱–۱۱۶ | دکمهٔ «Refresh» با `onclick="location.reload()"` | همگام‌سازی دستی کارت سرور-رندر |
| ۱۱۹–۱۲۶ | کارت full «Available Models»: `#fetched_section` با `style="display:none"`، جستجوی `#search_fetched` با `oninput="filterFetched()"`، کانتینر `#fetched_list` | مخفی تا اولین واکشی موفق |
| ۱۲۸–۱۳۵ | کارت full «Saved Models»: جستجوی `#search_saved` با `oninput="filterSaved()"`، کانتینر `#saved_list` | فهرست ذخیره‌شده‌ها |
| ۱۳۶–۱۳۷ | بستن گرید و کانتینر | — |
| ۱۳۹ | `<script>` | آغاز منطق |
| ۱۴۰ | سه متغیر سراسری `fetchedModels, filteredFetched, savedModels` | state صفحه |
| ۱۴۲–۱۴۳ | کامنت: جعبه‌های وضعیت با textContent نه innerHTML | سند دفاع XSS |
| ۱۴۴–۱۵۰ | `setStatus` | سازندهٔ `.status-msg` |
| ۱۵۱–۱۶۳ | `fetchModels` | واکشی + confirm + نمایش بخش Available |
| ۱۶۴–۱۹۱ | `renderFetched` | رندر فهرست + دکمه‌های Select |
| ۱۹۲ | `filterFetched` | فیلتر زندهٔ واکشی‌شده‌ها |
| ۱۹۳ | `selectFetchedModel` | انتخاب نام → فرم Add + اسکرول بالا |
| ۱۹۵–۲۰۴ | `addModel` | ذخیرهٔ سه‌تایی |
| ۲۰۶ | `loadSaved` | بارگذاری فهرست ذخیره‌شده |
| ۲۰۷–۲۳۷ | `_savedItem` | سازندهٔ ردیف + سه دکمه + `#model-result-i` |
| ۲۳۸–۲۴۹ | `renderSaved` | رندر فهرست ذخیره‌شده |
| ۲۵۰–۲۶۳ | `filterSaved` | فیلتر name/url + حفظ ایندکس اصلی |
| ۲۶۵–۲۷۸ | `testSaved` | confirm + تست با `model_index` |
| ۲۷۹–۲۹۱ | `useSaved` | فعال‌سازی با `model_index` + reload |
| ۲۹۲ | `removeSaved` | حذف با `index` |
| ۲۹۴ | `loadSaved();` | بوت اولیهٔ فهرست |
| ۲۹۵–۲۹۶ | `</script>` و `{% endblock %}` | پایان |

## ۷) بازبینی سخت‌گیرانه

1. **خط ۲۸۹ — `location.reload()` بی‌قید و شرط در `useSaved`:** reload داخل `.then` و بعد از ست‌کردن متن نتیجه اجرا می‌شود و روی مسیر خطا (`d.ok` falsy) هم اتفاق می‌افتد؛ یعنی پیام `d.error` هرگز دیده نمی‌شود و کاربر «چیزی نشد» می‌بیند. reload باید در شاخهٔ success بود.
2. **خط ۲۹۲ — `removeSaved` بدون confirm و بدون error-path:** تنها عمل مخرب صفحه هیچ تأییدی ندارد (برخلاف test/use که `confirm` دارند)؛ `.then(()=>loadSaved())` هم `d.ok`/`d.error` را نادیده می‌گیرد — خطای سرور (مثل «ایندکس نامعتبر است» در `app.py:1105`) بی‌صدا هضم می‌شود.
3. **نبود `.catch()` در هر ۶ زنجیرهٔ fetch (۱۵۸–۱۶۲، ۱۹۹–۲۰۳، ۲۰۶، ۲۷۴–۲۷۷، ۲۸۶–۲۹۰، ۲۹۲):** قطع شبکه یا پاسخ غیروجسون، UI را در حالت loading رها می‌کند («Fetching models...»، «Testing X...» برای همیشه)؛ در `testSaved`/`useSaved` وقتی `d` شیء نباشد، `d.error` undefined → متن «undefined» در جعبهٔ نتیجه رندر می‌شود (خطوط ۲۷۶، ۲۸۸).
4. **خطوط ۱۹۵–۲۰۴ / روتهٔ `app.py:1085-1094` — ذخیرهٔ بی‌گیت:** `add-model` فقط حضور سه فیلد را چک می‌کند و گیت `_key_destination_error` را رد می‌کند (ذخیره ارسال نیست — ناهماهنگی عمدی ولی مستندنشده)؛ نتیجه: می‌توان مدلی با URL غیرمجاز ذخیره کرد که فقط هنگام Fetch/Test با پیام فارسی گیت می‌خورد؛ تجربهٔ کاربری ناهموار و قابلیت ذخیرهٔ زباله.
5. **ایندکس به‌عنوان شناسه (خطوط ۲۲۰، ۲۶۷، ۲۸۱، ۲۹۲ در برابر `app.py:326-339`):** `model_index`/`index` ایندکس آرایه است؛ با حذف یک مدل از تب دیگر، ایندکس‌های ذهنیِ این صفحه شیفت می‌خورند و تست/استفاده/حذف به مدخل اشتباه می‌خورد. docstring `_saved_model` این را «مشکل کلاینت» می‌نامد — سند می‌شود ولی ریسک باقی است.
6. **قفل نام‌کلیدهای بدنه:** `testSaved`/`useSaved` می‌فرستند `model_index` (۲۷۴، ۲۸۶) ولی `removeSaved` می‌فرستد `index` (۲۹۲) — با دو قرارداد متفاوت سرور هم‌خوان است (`app.py:986` در برابر `app.py:1102`) ولی ناسازگاری API سطح UI، بدهی فنی برای هر تغییر آینده.
7. **خطوط ۱۹۱–۱۹۲ — مسیر خطای ۴۰۱ مدیریت نشده:** هر ۶ روته روی نبود لاگین `{"error":"login"}` با 401 می‌دهند؛ `loadSaved` آن را به «No saved models» تبدیل می‌کند (دروغ خوش‌بینانه) و بقیه `d.error='login'` را در جعبهٔ وضعیت نشان می‌دهند بدون هدایت به لاگین.
8. **دسترس‌پذیری:** `#status` و `#model-result-i` بدون `aria-live`/`role="status"` — کاربر صفحه‌خوان تغییر وضعیت را نمی‌شنود؛ جعبهٔ نتیجه فقط با `style.display` کنترل می‌شود.
9. **امنیت — نقاط قوت ثبت‌شده:** کلید در هیچ پاسخی به مرورگر نمی‌آید (public_data `config.py:256-273` و models-list `app.py:1163-1167` هر دو redact می‌کنند)؛ تمام رندر داینامیک با `textContent` است (۱۴۲–۱۴۳)؛ confirm قبل از خروج کلید (۱۵۶، ۲۶۹)؛ هشدار allowlist در ۷۵ با رفتار واقعی `app.py:395-420` هم‌خوان است.
10. **رشته‌های فارسی UI:** در خود قالب هیچ رشتهٔ فارسی نیست (همهٔ برچسب‌ها انگلیسی)؛ فارسی‌هایی که کاربر این صفحه می‌بیند از خطاهای سرور می‌آیند: «URL و Key الزامی است» (app.py:954/996)، «مدل ذخیره‌شده پیدا نشد» (991/1071)، «نام، URL و Key الزامی است» (1092)، «ایندکس نامعتبر است» (1105) و پیام‌های allowlist (409/412/417+).
11. **کد مرده / TODO:** یافت نشد — همهٔ توابع تعریف‌شده صدا زده می‌شوند؛ کامنت TODO/FIXME وجود ندارد.

## ۸) اتصال‌ها

**چه کسی این فایل را مصرف می‌کند (Grep در src/ و tests/):**
- `src/lazarus/web/app.py:832` — تنها رندر: `render_template("api_settings.html", config=cfg().public_data())` در `GET /admin/settings/api` (روت از `app.py:828`).
- `project-map/src/lazarus/web/app.py.md:43` — فهرست قالب‌ها (مستند).
- `tests/test_web.py` — قراردادهای این صفحه: `:174` صفحه محافظت‌شده (لاگین اجباری)، `:240` بدون لو دادن اسرار، `:270` و `:282` محتوای رندرشدهٔ `/admin/settings/api` (کارت Active Model از config.api)، `:289-313` رگرسیون فعال‌سازی با `model_index` روی `/api/save-api` (ایندکس ۷ ناموجود)، `:344` تست مدل ذخیره‌شده، `:500-573` و `:884` مسیرهای `/api/fetch-models` و `/api/test-model`، `:183/:191/:252` گیت ۴۰۱ و redact بودن `/api/models-list`.
- `tests/test_web_security.py:15,96-103,122,157-181,203-205` — تمرکز امنیتی روی همان ۶ اندپوینت: گیت مقصد کلید (fetch-models/test-model)، index غیرعددی برای remove-model، و skip‌آگاه C1-2/issue #8 دربارهٔ نشت کلید فعال از test-model.
- `tests/test_migration.py:46` — `test_api_settings_survive_migration` (بقای دادهٔ api/models در مهاجرت، نه خود قالب).

**این فایل چه چیزهایی را مصرف می‌کند:**
- `base.html` (extends) و از طریق آن فونت‌های محلی و اسکلت.
- ۶ اندپوینت JSON در `app.py:946/973/1056/1085/1096/1159` (شرح قرارداد در بخش ۳) و helpers سمت سرور `_saved_model` (326) و `_key_destination_error` (395).
- `config` از `public_data()` — فقط `config.api.model` و `config.api.url` در خطوط ۱۰۳–۱۰۵ خوانده می‌شوند.
