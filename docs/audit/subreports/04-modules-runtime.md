# ممیزی مستقل ماژول‌های Runtime و اجرای Build

**دامنهٔ بررسی:** `session.py`، `jobs.py`، `projects.py`، `executor.py`، `repair.py`، `runtime.py`، `runtime_agent.py`، `toolchain.py`، `quickbuild.py`، `live_edit.py` و `budget.py` در وضعیت فعلی مخزن.

**روش:** کد اجرایی و آزمون‌های واقعی خوانده شد؛ نتیجه‌های گزارش‌های قبلی به‌عنوان دلیل پذیرفته نشد. علاوه بر تحلیل مسیر اجرا، بازتولیدهای کنترل‌شده در پوشهٔ جداگانهٔ ممیزی اجرا شد. هیچ فایل محصول تغییر نکرد.

## جمع‌بندی ریسک

| شدت | تعداد | شناسه‌ها |
|---|---:|---|
| بالا (High) | 3 | MRT-01، MRT-02، MRT-03 |
| متوسط (Medium) | 7 | MRT-04 تا MRT-10 |
| بحرانی / کم | 0 | — |

> مهم‌ترین نتیجه: مسیر استاندارد پس از بالا آمدن سایت، با یک ناسازگاری نوع در Runtime Agent می‌شکند؛ مسیر سریع Runtime Agent را با وجود شکست، موفق اعلام می‌کند؛ و مرز امنیتی معتبری میان میزبان Lazarus و کد/وابستگی تولیدشده وجود ندارد.

---

## یافته‌های تأییدشده

### MRT-01 — Runtime Agent استاندارد همیشه با `AttributeError` می‌شکند

- **شدت:** High
- **محل دقیق:**
  - `src/lazarus/modules/toolchain.py:797-805`
  - `src/lazarus/modules/runtime_agent.py:102-114`
  - `src/lazarus/modules/repair.py:129-145`
  - اثر روی وضعیت نشست: `src/lazarus/modules/session.py:940-949`
- **پیش‌شرط:** نصب استاندارد با `repair=True` و `ask` غیرتهی، سرور با موفقیت شروع شده باشد. این همان مسیر عادی `Session._start_install()` است که `lib.ask_ai` را پاس می‌دهد.

**مسیر اجرا و دلیل:**

1. `toolchain.build()` بعد از `runtime.start()`، در خط 804 مقدار `src = Path(project.src)` را به `runtime_agent.run(src, ask, job=job)` می‌دهد.
2. `runtime_agent.run()` در خط 113، به‌جای یک شیء `Project`، مقدار `project_src.parent.parent` از نوع `Path` را به `Repair` می‌دهد.
3. سازندهٔ `Repair` در خط 132 فوراً `project.src` را می‌خواند. `Path` خصوصیت `src` ندارد؛ بنابراین پیش از اولین probe یا repair، خطای `AttributeError: 'PosixPath' object has no attribute 'src'` رخ می‌دهد.
4. فراخوانی Runtime Agent در مسیر استاندارد پوشش `try/except` ندارد. در نتیجه worker job شکست می‌خورد و `_start_install` به خط 949 برای ثبت `LIVE` نمی‌رسد، هرچند فرایند سایت ممکن است واقعاً در حال اجرا باشد.

**بازتولید مستقل:**

```python
runtime_agent.install_site('http://127.0.0.1:9')
runtime_agent.run(Path('.../some-project/src'), lambda *a, **k: '')
# AttributeError: 'PosixPath' object has no attribute 'src'
```

**اثر:** نصب از دید job ناموفق است و نشست در `BUILT` باقی می‌ماند، ولی یک سرور واقعی می‌تواند در پس‌زمینه باقی بماند. کاربر پاسخ تعمیر/وضعیت پایدار دریافت نمی‌کند و هر install بعدی ممکن است با همان سایت در حال اجرا تعامل مبهم داشته باشد.

**اصلاح پیشنهادی:** قرارداد Runtime Agent را صریح و یک‌دست کنید. یا:

- `run(project: Project, ask, *, job=None)` را بپذیرید و در toolchain خود `project` را پاس دهید؛ یا
- `Repair` را طوری بسازید که صریحاً `project_src: Path` بپذیرد و دیگر به `.src` یا `.program_path` شیء `Project` تکیه نکند.

یک آزمون end-to-end برای مسیر استاندارد لازم است که `toolchain.build()` را با runtime agent فعال تا انتها اجرا و تأیید کند نشست `LIVE` می‌شود.

---

### MRT-02 — شکست سلامت هنگام Boot، فرایند تولیدشده را orphan می‌کند

- **شدت:** High
- **محل دقیق:** `src/lazarus/modules/runtime.py:505-571`، به‌ویژه خطوط `538-544`، `559-560` و `567-571`؛ مسیر ناتوان از cleanup: `574-601`.
- **پیش‌شرط:** فرایند launcher زنده بماند ولی قبل از `BOOT_TIMEOUT` به `GET /__alive` پاسخ ندهد؛ مثلاً `create_app()` هنگ کند، bind/health به مشکل شبکه بخورد، یا پاسخ endpoint دیرتر از زمان boot آماده شود.

**مسیر اجرا و دلیل:**

- `start()` در خطوط 538-544 یک `Popen` با `start_new_session=True` ایجاد می‌کند.
- تا وقتی health check موفق نشود، نه `_running[str(src)]` پر می‌شود و نه pidfile در خطوط 559-560 نوشته می‌شود.
- در timeout، خط 567 فقط `stop(src)` را صدا می‌زند. `stop()` در خطوط 585 و 591 ابتدا `_running` و pidfile را می‌خواند؛ هر دو هنوز خالی‌اند، پس در خط 601 با `False` بازمی‌گردد و به `Popen` تازه‌ساخته‌شده هیچ سیگنالی نمی‌رسد.

**بازتولید کنترل‌شده:** یک backend با `create_app()` شامل `sleep(30)` ساخته شد، `BOOT_TIMEOUT` به 0.25 ثانیه کاهش یافت و پاسخ health عمداً false شد. خروجی:

```json
{
  "step_ok": false,
  "child_alive_after_start_returns": true,
  "pidfile_exists": false,
  "running_map_has_entry": false
}
```

فرایند زنده بود اما هیچ مسیر رسمی برای `stop()` آن وجود نداشت. بازتولید در پایان با `_terminate` پاک‌سازی شد.

**اثر:** نشت فرایند/گروه فرایندی، مصرف دائمی CPU یا پورت، اجرای ادامه‌دار کد تولیدشده پس از آن‌که build شکست‌خورده گزارش شده، و ناتوانی operator از توقف آن از طریق UI. با توجه به `start_new_session=True`، این فرایند از lifecycle درخواست هم جدا می‌ماند.

**اصلاح پیشنهادی:** بلافاصله پس از `Popen`، handle را محلی نگه دارید و در هر مسیر شکست boot مستقیماً `_terminate(process)` را اجرا کنید؛ به `stop(src)` متکی نباشید. pidfile/in-memory record را نیز پیش از poll ثبت کنید یا یک وضعیت «booting» جداگانه با PID داشته باشید و در `finally` آن را پاک کنید. آزمون regression باید assert کند timeout هیچ child زنده‌ای باقی نمی‌گذارد.

---

### MRT-03 — کد و وابستگیِ تولیدشده با دسترسی کاربر میزبان اجرا می‌شود، بدون sandbox یا policy قابل اتکا

- **شدت:** High — **قید طراحی پرخطر**
- **محل دقیق:**
  - ورود خروجی مدل به tree: `src/lazarus/modules/executor.py:590-660`
  - اجرای installer وابستگی Python: `src/lazarus/modules/toolchain.py:162-187`
  - اجرای installer/build وابستگی JavaScript: `src/lazarus/modules/toolchain.py:190-226`
  - اجرای import کد تولیدشده: `src/lazarus/modules/runtime.py:352-402`
  - اجرای آزمون‌های تولیدشده: `src/lazarus/modules/runtime.py:414-464`
  - اجرای دائمی سایت: `src/lazarus/modules/runtime.py:538-544`
- **پیش‌شرط:** خروجی مدل، prompt-injection در ورودی build، endpoint مدل compromise‌شده، یا dependency manifest مخرب/غیرقابل‌اعتماد باشد.

**شواهد:** `Executor._emit()` در خطوط 590-592 پاسخ `ask` را به code تبدیل می‌کند و در خطوط 618-660 در tree می‌نویسد. بررسی‌های موجود عمدتاً parse و assertion هستند؛ policy امنیتی برای رفتار runtime ندارند. سپس:

- `pip install -r backend/requirements.txt` اجرا می‌شود؛ package build/install hooks کد اجرا می‌کنند.
- `npm install` اسکریپت‌های lifecycle packageها را اجرا می‌کند.
- `import_check`، pytest تولیدشده و launcher خود backend تولیدشده را اجرا می‌کنند.

venv فقط namespace پکیج‌های Python را جدا می‌کند؛ نه filesystem، نه network، نه credentialهای کاربر Lazarus، نه process tree و نه کد native/Node را sandbox نمی‌کند. نسخه/هش اجباری، allowlist dependency، egress policy و human approval برای manifest تولیدشده وجود ندارد.

**اثر:** RCE در سطح همان کاربر/سرویسی که Lazarus را اجرا می‌کند؛ شامل خواندن فایل‌های قابل‌دسترسی، exfiltration شبکه، تغییر خروجی‌های سایر پروژه‌ها و ایجاد فرایند ماندگار. `shell=False` مانع command-injection ناشی از parsing shell است، اما مانع اجرای عمدی Python/Node/package hook نیست.

**اصلاح پیشنهادی:** build و runtime هر پروژه را در container/VM ephemeral و غیرprivileged با mount حداقلی، credential-free، quota و egress محدود اجرا کنید. نصب را از lockfile/hash/registry allowlist قابل‌اعتماد انجام دهید، نصب scriptها را تا حد امکان غیرفعال یا در sandbox اجرا کنید، و برای manifest یا commandهای دارای اثر اجرایی approval صریح بگیرید. venv نباید به‌عنوان boundary امنیتی مستند شود.

---

### MRT-04 — timeoutهای subprocess فقط parent را می‌کشند؛ descendantها ادامه می‌یابند

- **شدت:** Medium
- **محل دقیق:** `src/lazarus/modules/toolchain.py:107-133`؛ مسیرهای دیگر با همان الگو: `src/lazarus/modules/runtime.py:389-395`.
- **پیش‌شرط:** `pip`، `npm`، test، import کد تولیدشده یا هر command فرزند، child/background process ایجاد کند و parent تا timeout زنده بماند.

**شواهد و بازتولید:** `run_command()` از `subprocess.run(..., timeout=timeout)` استفاده می‌کند ولی session/process group جدید نمی‌سازد و پس از `TimeoutExpired` فقط `(124, ...)` برمی‌گرداند. یک parent Python که child با `sleep(60)` ساخت، پس از timeout یک‌ثانیه‌ای این نتیجه را داد:

```json
{"returncode": 124, "child_alive_after_timeout": true}
```

child در بازتولید صریحاً cleanup شد. این نقص مخصوص shell نیست و در package lifecycle hook یا test تولیدشده نیز رخ می‌دهد.

**اثر:** build ظاهراً timeout می‌شود و slot job آزاد می‌شود، در حالی که installer/test/code تولیدشده هنوز اجرا می‌شود؛ نشت منابع، race با build بعدی و تشدید MRT-03 ممکن است.

**اصلاح پیشنهادی:** `run_command` را با `Popen(start_new_session=True)` و `communicate(timeout=...)` پیاده‌سازی کنید و در timeout با `os.killpg(..., SIGTERM)` سپس `SIGKILL` کل process group را خاتمه دهید. همین helper باید توسط import check و test runner هم استفاده شود. آزمون باید descendant عمدی بسازد و نبود آن را بعد از timeout assert کند.

---

### MRT-05 — انتخاب پروژهٔ جاری global و دارای race چندنویسنده است

- **شدت:** Medium
- **محل دقیق:**
  - pointer مشترک و temp ثابت: `src/lazarus/modules/projects.py:190-202`
  - Session پیش از lock registry pointer را می‌خواند: `src/lazarus/modules/session.py:299-303` و `378-390`
  - pointer پیش از `Registry.start` تغییر می‌کند: `src/lazarus/modules/session.py:511-530` و `1042-1062`
  - workspace engine هم global است: `src/lazarus/engine/paths.py:37-53`
- **پیش‌شرط:** دو درخواست هم‌زمان هنگامی که active job وجود ندارد، یا هر دو caller مستقل که `set_current()` را هم‌زمان فراخوانی کنند.

**مسیر اجرا و بازتولید:** `set_current()` برای همهٔ writerها نام ثابت `.current.tmp` را انتخاب می‌کند. دو thread پس از نوشتن temp و پیش از `replace()` هم‌زمان شدند؛ یکی `replace()` را انجام داد و دیگری با خطای واقعی زیر شکست خورد:

```text
FileNotFoundError: .../.current.tmp -> .../.current
```

وجود `Registry.start()` مشکل را حل نمی‌کند: check `active()` در ابتدای `handle()` است، اما `_begin()` pointer و `session.json` را پیش از رسیدن به lock `Registry.start()` تغییر می‌دهد. دو request می‌توانند هر دو active نبودن را ببینند، هر دو project/pointer را mutate کنند، و فقط در انتهای مسیر یکی `Busy` بگیرد. همچنین `.current` برای همهٔ کاربران/مرورگرها یک global singleton است؛ هیچ project/session identifier در آن نیست.

**اثر:** خطای 500 یا pointer از دست‌رفته، باز شدن پروژهٔ B پس از شروع worker برای A، از دست رفتن/اختلاط state مکالمه، و در deployment چندکاربره دسترسی/ویرایش پروژهٔ انتخاب‌شده توسط کاربر دیگر. `paths._workspace` global دامنهٔ خطر را برای هر call engine که explicit path نگیرد بزرگ‌تر می‌کند.

**اصلاح پیشنهادی:** project را در session/user/request context نگه دارید، نه در `.current` global. آغاز job باید یک critical section از انتخاب پروژه تا ثبت job باشد. برای state files از temp نام‌تصادفی در همان directory، file lock و compare/version استفاده کنید؛ atomic `replace` به‌تنهایی فقط atomicity تک‌نویسنده می‌دهد. تست concurrency با دو request هم‌زمان و تست persistence چندکاربره اضافه شود.

---

### MRT-06 — برخورد deterministic در `slugify` دو پروژهٔ متفاوت را در یک directory ادغام می‌کند

- **شدت:** Medium
- **محل دقیق:** `src/lazarus/modules/projects.py:41-57` و `175-179`.
- **پیش‌شرط:** دو نام ASCII که پس از normalize، 48 کاراکتر اول یکسان و پس از آن متفاوت باشند.

**شواهد و بازتولید:** تابع ابتدا slug را در خط 53 به 48 کاراکتر truncate می‌کند و فقط در حالت empty/reserved hash می‌افزاید. بنابراین:

```python
a = 'a' * 48 + 'x'
b = 'a' * 48 + 'y'
assert slugify(a) == slugify(b) == 'a' * 48
```

`get()` هر دو نام را به `projects/<same-slug>/` می‌فرستد و `create(..., exist_ok=True)` هم directory موجود را قبول می‌کند.

**اثر:** proposal، blueprint، program، source و `session.json` پروژهٔ اول توسط پروژهٔ دوم share/overwrite می‌شود. این یک شکست مستقیم isolation حتی بدون concurrency است.

**اصلاح پیشنهادی:** برای هر truncation hash از نام کامل را append کنید، یا یک project ID تصادفی/UUID مستقل از display name بسازید و slug صرفاً نام نمایشی باشد. اگر compatibility لازم است، هنگام وجود meta باید name/identity را validate و برخورد را با suffix یا خطای صریح حل کند. برای نام‌های بلند collision test اضافه شود.

---

### MRT-07 — Live edit برای فایل‌های editable غیر از backend Python و HTML در `dist`، موفقیت کاذب برمی‌گرداند

- **شدت:** Medium
- **محل دقیق:**
  - انتخاب تقریباً همهٔ فایل‌ها: `src/lazarus/modules/live_edit.py:102-105`
  - اعمال patch: `304-346`
  - propagation محدود: `355-382`
- **پیش‌شرط:** مدل/کاربر فایلی مانند `frontend/src/App.jsx`، CSS/JS در `frontend/dist`، `frontend/package.json` یا یک asset قابل‌ویرایش را هدف بگیرد.

**مسیر اجرا و بازتولید:** `_editable_files()` همهٔ فایل‌های Editor را جز protected/launcher مجاز می‌داند. اما پس از patch، فقط:

- Python زیر `backend/` restart و smoke می‌شود (خطوط 355-379)، و
- فقط `frontend/dist/*.html` به `hot_publish` داده می‌شود (خطوط 358-382).

`frontend/src/App.jsx` نه backend است و نه HTML در `dist`؛ بنابراین بدون build، restart، hot publish یا validation، در خطوط 384-387 نتیجهٔ `ok=True` می‌گیرد. بازتولید با یک `App.jsx` واقعی چنین بود:

```json
{
  "ok": true,
  "applied": ["frontend/src/App.jsx"],
  "updated": true,
  "output_exists": false
}
```

یعنی source تغییر کرد ولی preview خروجی هیچ فایل جدیدی نداشت؛ runtime هم همان `dist` قدیمی را سرو می‌کند.

**اثر:** کاربر پیام موفقیت می‌گیرد ولی سایت live/preview تغییر نکرده یا در تغییرات package/source ناسازگار می‌شود. تغییر CSS/JS مستقیم در `dist` نیز publish نمی‌شود.

**اصلاح پیشنهادی:** یا allowlist را به artifactهایی که واقعاً hot-deploy می‌شوند محدود کنید، یا برای source frontend مسیر build معتبر، check خروجی، publish و rollback اتمیک بسازید. `hot_publish` باید هر فایل dist تغییرکرده (نه فقط HTML) را پوشش دهد. `package.json` و dependency manifestها باید از live edit خارج یا به workflow approval+sandbox منتقل شوند.

---

### MRT-08 — لغو job در Live Edit (و repair) جلوی side effect را نمی‌گیرد، اما job می‌تواند `STOPPED` گزارش شود

- **شدت:** Medium
- **محل دقیق:**
  - کل مسیر mutation live edit: `src/lazarus/modules/live_edit.py:266-387`
  - پایان job که فقط بر اساس flag state می‌دهد: `src/lazarus/modules/jobs.py:274-290`
  - repair loop بدون poll cancellation: `src/lazarus/modules/repair.py:187-227` و `403-471`
- **پیش‌شرط:** کاربر پس از شروع edit/repair و پیش از write یا restart، Stop را درخواست کند.

**شواهد:** `run_edit()` هیچ `job.stopping` را در شروع، قبل/بعد از model call، پیش از `editor.overwrite()` یا پیش از publish/restart بررسی نمی‌کند. بازتولید با jobی که از ابتدا `stopping=True` بود همچنان source را تغییر داد و `ok=True` برگرداند:

```json
{"ok": true, "updated": true, "applied": ["frontend/src/App.jsx"]}
```

در مقابل، `Registry._run()` در خط 290 در پایان فقط `STOPPED if job.stopping else DONE` را ثبت می‌کند. بنابراین UI می‌تواند عملیات را «متوقف‌شده» ببیند، در حالی که patch واقعاً اعمال شده است. `Repair.run()` نیز بین rounds/model calls/writes poll ندارد؛ توقف install ممکن است تا چند repair attempt ادامه یابد.

**اثر:** نقض انتظار مهم cancellation، تغییر ناخواستهٔ سایت پس از Stop، و وضعیت/log گمراه‌کننده. در ترکیب با subprocessهای طولانی، زمان پاسخ به Stop بسیار بیشتر می‌شود.

**اصلاح پیشنهادی:** یک contract cancellation مشترک بسازید: در آغاز هر unit، قبل و بعد از I/O/model call، و درست پیش از mutation `job.stopping` بررسی شود. اگر Stop پس از mark رخ داد، `revert_to(mark)` و عدم publish/restart لازم است. نتیجهٔ job باید side effect واقعی را نشان دهد، نه صرفاً flag نهایی. `Repair.run` باید check را به callback `should_stop` یا job منتقل کند.

---

### MRT-09 — Runtime Agent در Quick mode اصلاً اجرا نمی‌شود ولی به‌صورت Step موفق گزارش می‌شود

- **شدت:** Medium
- **محل دقیق:**
  - امضای واقعی: `src/lazarus/modules/runtime_agent.py:102-113`
  - adapter quick: `src/lazarus/modules/toolchain.py:303-355`
  - call site quick بدون `install_site`: `src/lazarus/modules/toolchain.py:451-457`
- **پیش‌شرط:** quick build با backend importable و `ask` غیرتهی؛ quick مسیر پیش‌فرض session نیز هست.

**مسیر اجرا و بازتولید:** Runtime Agent امضای `run(project_src: Path, ask, *, job=None)` دارد. adapter خطوط 335-343 فقط نام‌های `project` و `src` را map می‌کند، نه `project_src`. بنابراین `entry(**kwargs)` در خط 349 بدون argument لازم اجرا و `TypeError` رخ می‌دهد. catch خطوط 350-353 آن را به `Step(..., True, "finished under the cap with a report: ...")` تبدیل می‌کند.

بازتولید مستقیم:

```json
{
  "ok": true,
  "detail": "finished under the cap with a report: run() missing 1 required positional argument: 'project_src'"
}
```

حتی با اصلاح mapping، `_build_quick()` پیش از call، `runtime_agent.install_site(...)` را فرا نمی‌خواند؛ agent با `_site_url` خالی نتیجهٔ «no site URL registered» خواهد داد.

**اثر:** مسیر quick بدون endpoint/runtime verification واقعی deploy می‌شود، ولی report گمراه‌کنندهٔ موفقیت می‌دهد. سقف بودجه‌ای که tests بررسی می‌کنند، جای اثبات اجرای agent را گرفته است.

**اصلاح پیشنهادی:** از introspection name-based صرف‌نظر کنید یا contract typed و واحد تعریف کنید؛ `runtime_agent.run(Path(project.src), capped_ask, job=job)` را مستقیم فراخوانید و قبل از آن URL site را ثبت کنید. failure/no-op agent باید Step ناموفق یا degradation صریح در `_quick_result` تولید کند. تست باید assert کند agent path و URL صحیح گرفته و حداقل یک endpoint واقعاً probe شده است.

---

### MRT-10 — پس از repair Runtime Agent، سرور استاندارد restart نمی‌شود و خطاهای agent نتیجهٔ build را تغییر نمی‌دهند

- **شدت:** Medium
- **محل دقیق:**
  - ثبت site بدون process: `src/lazarus/modules/toolchain.py:799-815`، به‌ویژه 803-805
  - write و restart ناقص: `src/lazarus/modules/runtime_agent.py:146-151` و `157-216`
  - build result: `src/lazarus/modules/toolchain.py:820-841`
- **پیش‌شرط:** MRT-01 رفع شود یا `runtime_agent.run` با شیء معتبر مستقیم فراخوانی شود؛ agent حداقل یک فایل را repair کند.

**مسیر اجرا:** toolchain فقط `runtime_agent.install_site(_state["url"])` را صدا می‌زند، نه `Popen`. لذا `_site_process` در lines 33 و 40 مقدار `None` می‌ماند. agent بعد از `file_path.write_text()` در خط 199، `_restart_site()` را صدا می‌زند، اما خطوط 205-207 فوراً return می‌کنند. هیچ caller دیگری نیز بعد از repair، `runtime.stop/start` را انجام نمی‌دهد؛ فقط smoke دوباره می‌شود (خط 815) و همان process قدیمی اجرا می‌شود.

علاوه بر آن، `agent["ok"]` در خطوط 806-810 فقط در `repairs` ثبت می‌شود؛ در `ok = all(step.ok for step in steps)` در خط 820 Step ناموفقی برای agent وجود ندارد. پس failure agent (پس از رفع crash) می‌تواند install موفق اعلام شود.

**اثر:** repair روی دیسک اعمال می‌شود اما سایت running همچنان کد قدیمی را سرو می‌کند؛ نتیجهٔ runtime verification قابل اعتماد نیست و failureهای agent می‌توانند از کاربر پنهان بمانند.

**اصلاح پیشنهادی:** globalهای `_site_url/_site_process` را حذف و عملیات را per-project کنید. Runtime Agent باید از API رسمی `runtime.restart(src)` استفاده کند که process owner را در `runtime` نگه می‌دارد و بعد از restart health/route checks واقعی انجام دهد. نتیجهٔ agent باید به Step با `ok=False` یا حداقل degradation صریح در نتیجهٔ build نگاشت شود. آزمون باید ثابت کند PID/response پس از repair تغییر کرده و failure agent وضعیت install را منعکس می‌کند.

---

## شکاف‌های مادی در آزمون‌ها

1. **نبود integration test استاندارد برای Runtime Agent.** مجموعهٔ کامل testها green است، اما هیچ آزمونی `toolchain.build` استاندارد را با server موفق و Runtime Agent واقعی تا انتها نمی‌برد؛ MRT-01 را فوراً آشکار می‌کرد.
2. **Quick mode فقط ثابت‌ها را چک می‌کند، نه invocation واقعی agent.** tests سقف `QUICK_AGENT_*` را می‌سنجند، اما نبود `project_src` و نبود `install_site` را نمی‌سنجند؛ MRT-09 از این شکاف عبور کرده است.
3. **نبود آزمون lifecycle شکست boot.** tests status/PID recycled را خوب می‌پوشانند، ولی health timeout با process زنده و بدون pidfile را پوشش نمی‌دهند؛ MRT-02 بدون نیاز به شبکه بازتولید شد.
4. **آزمون timeout descendant وجود ندارد.** timeout برای `run_command` باید child process و cleanup process group را تست کند، نه فقط code 124.
5. **Live edit فقط HTML در `frontend/dist` و Python backend را می‌آزماید.** testهای موجود برای `frontend/src/*.jsx`، CSS/JS/asset در `dist`، manifestها، build/re-publish و cancellation وجود ندارند؛ MRT-07 و MRT-08 را پوشش نمی‌دهند.
6. **آزمون concurrency و identity پروژه وجود ندارد.** `set_current` تک‌نویسنده تست شده، نه دو writer هم‌زمان، singleton بودن browser/user context، یا slug collision ناشی از truncate.
7. **هیچ آزمون security boundary ندارد.** باید در محیط sandbox ثابت شود dependency install، generated import و test execution نه host filesystem/network/children را خارج از policy لمس می‌کنند.

## ریسک‌های بررسی‌شده اما هنوز تأییدنشده

- **اجرای چند process از خود Lazarus:** `runtime.free_port()` در `runtime.py:200-235` reservation درون‌حافظه‌ای دارد و خود comment می‌گوید بین processها collision ممکن است. اثر واقعی به topology deployment وابسته است؛ با اجرای دو instance مستقل باید آزمایش شود.
- **race دقیق deadline در `StageBudget.wrap_ask`:** check زمان در خطوط `budget.py:136-150` خارج از lock `spend()` انجام می‌شود؛ در multi-thread ممکن است deadline بین check و call بگذرد. این یک ریسک correctness نظری است، اما مسیر concurrent stage در این نسخه اثبات نشد؛ در نتیجه defect تأییدشده شمرده نشده است.
- **پایداری job پس از restart process:** `Job` و `Registry` کاملاً in-memory و worker daemon هستند (`jobs.py:183-187` و `267-270`) و session عمداً job id را persist نمی‌کند (`session.py:1046-1049`). executor progress تا حدی resume می‌شود، اما status/result/cancel job و مراحل دیگر durable نیستند. این برای desktop تک‌process ممکن است قید پذیرفته‌شده باشد؛ قبل از برچسب‌گذاری defect باید SLA/restart model محصول روشن شود.

## کنترل‌های مثبت مرتبط با کالیبراسیون شدت

- commandها با argv list و `shell=False` اجرا می‌شوند و `stdin=DEVNULL` و timeout/output tail دارند (`toolchain.py:107-133`)؛ بنابراین command injection ناشی از quote/path شناسایی نشد.
- runtime برای server موفق، `start_new_session` دارد و PID را با token/argv بررسی می‌کند (`runtime.py:307-345` و `574-634`)؛ حفاظت خوبی در برابر recycled PID است.
- `Job` snapshot/log و تغییرات lifecycle را با lock حفاظت می‌کند و Registry در حالت عادی یک active job می‌پذیرد (`jobs.py:70-177` و `250-290`).
- `projects.write_json()` و repair state از temp+replace/atomic write استفاده می‌کنند؛ این از JSON نیمه‌نوشته در حالت تک‌نویسنده محافظت می‌کند، اما جای lock/versioning چندنویسنده را نمی‌گیرد.
- executor وضعیت instruction را مرتب persist می‌کند و parse Python/JSON و چند gate import دارد؛ مشکل اصلی این ممیزی policy اجرای runtime و مسیرهای lifecycle بود، نه نبود کامل validation static.

## بررسی‌های اجراشده

| بررسی | نتیجه |
|---|---|
| `python3 -m compileall` روی 11 ماژول دامنه | موفق |
| pytest متمرکز (`test_session`, `test_executor`, `test_executor_gates`, `test_runtime_repair`, `test_budget_gates`) | **160 passed** |
| pytest کامل در محیط isolated | **535 passed, 1 xpassed** |
| reproduction timeout descendant | child پس از timeout زنده ماند (MRT-04) |
| reproduction Runtime Agent با `Path` | `AttributeError` (MRT-01) |
| reproduction boot timeout | child orphan و بدون pidfile/map (MRT-02) |
| reproduction quick agent | `TypeError` به Step موفق تبدیل شد (MRT-09) |
| reproduction live edit source و cancellation | موفقیت/نوشتن کاذب تأیید شد (MRT-07/MRT-08) |
| reproduction pointer race و slug collision | `FileNotFoundError` و collision تأیید شد (MRT-05/MRT-06) |

