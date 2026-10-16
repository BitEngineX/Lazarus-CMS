# مستند کامل فایل `tests/test_migration.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر نسبی | `tests/test_migration.py` |
| تعداد خطوط واقعی | ۹۹ خط (`wc -l`) / آخرین سطر ۹۹ |
| حجم | ۳۲۷۶ بایت (`stat -c %s`) |
| نوع فایل | Python — ماژول pytest (تست) |
| جایگاه در پکیج | ریشهٔ `tests/`؛ تست قرارداد مهاجرت `Config` در `src/lazarus/core/config.py` |
| نقش یک‌خطی | قفل‌کردن رفتار `Config._migrate` روی configهای نوشته‌شدهٔ نسخه‌های قدیمی Lazarus (پسورد متنی، حذف setup_hash، defaultهای api/models، پاک‌شدن `is_first_run` گمراه‌کننده و ماندگاری روی دیسک). |

## ۲) جایگاه در معماری

`Config` در startup وب/CLI نمونه‌سازی می‌شود و `__init__` آن (config.py:62–67) بعد از خواندن `~/.lazarus/config.json` فوراً `self._migrate()` را صدا می‌زند؛ یعنی اولین برخورد کاربر قدیمی با LAZARUS جدید از داخل همین متد می‌گذرد. این فایل تنها جایی است که رفتار مهاجرت را مستقیماً و سطح-به-سطح قفل می‌کند: هر تست با نوشتن یک config «کهنه» شروع می‌کند، سپس `Config()` می‌سازد (که خودش `_migrate` و در صورت تغییر `save` را اجرا می‌کند) و وضعیت حافظه یا دیسک را بررسی می‌کند. صدا زننده: فقط runner pytest. مالکیت آن: **قرارداد سازگاری رو به عقب config** — یعنی هیچ نسخهٔ جدیدی حق ندارد مهاجرت مخرب انجام دهد یا فلگ `is_first_run` را به‌شکلی تنظیم کند که کاربر به صفحهٔ setup با credentials تولیدیِ دیگر ناموجود هدایت شود (docstring تست ۱).

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `json` | stdlib | خط ۱۲: سریال‌سازی config قلابی برای `write_text`؛ خط ۶۷: `json.loads` خواندن دوبارهٔ دیسک |
| `pytest` | pytest | خط ۱۶–۱۸: دکوراتور fixture |
| `lazarus.core.config.Config` | src | خط ۶: موضوع اصلی همهٔ تست‌ها (`Config()`, `cfg.login`, `cfg.data`) |

Fixtureهای مصرفی pytest: `tmp_path`، `monkeypatch` (خط ۱۷).

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| (متغیر سطح ماژول) | — | — | وجود ندارد؛ فایل فقط import، helper و توابع تست دارد. رشته‌های literal تکرارشونده داخل تست‌ها: `"usr_"` (پیشوند نام‌کاربر تولیدی — مطابق `Config._generate_username` در config.py:280) و `"mimo-v2.5-free"` (مدل پیش‌فرض api در config.py:132). |

## ۵) کلاس‌ها و توابع

### ۵.۱) helper `write_config(home, data)` — خط ۹–۱۳
- **ورودی:** `home` — Pathِ ریشهٔ home قلابی (tmp_path)؛ `data` — dict کامل config.
- **خروجی:** `Path` به `home/.lazarus/config.json`.
- **منطق گام‌به‌گام:**
  ۱. خط ۱۰–۱۱: `base = home / ".lazarus"`؛ `mkdir(parents=True, exist_ok=True)`.
  ۲. خط ۱۲: نوشتن `json.dumps(data)` با انکودینگ utf-8 در `base/"config.json"` (بدون indent — عیناً «فایلی که نسخهٔ قدیمی نوشته» لازم نیست؛ parser تفاوتی نمی‌گذارد).
  ۳. خط ۱۳: بازگرداندن مسیر.
- **عوارض جانبی:** ایجاد پوشه و فایل در tmp_path (پاک‌سازی خودکار pytest).

### ۵.۲) fixture `home(tmp_path, monkeypatch)` — خط ۱۶–۱۹
- **امضا:** `@pytest.fixture` (scope پیش‌فرض function — هر تست home تازه).
- **منطق:** خط ۱۸ `monkeypatch.setattr("pathlib.Path.home", lambda: tmp_path)` — یعنی **همهٔ** مسیرهایی که `Path.home()` صدا می‌زنند (از جمله `Config` که مسیر `~/.lazarus` را از آن می‌سازد) به tmp_path فعلی می‌روند؛ خط ۱۹ همان tmp_path را برمی‌گرداند تا helper و تست‌ها از همان مسیر بنویسند/بخوانند.
- **اثر حیاتی:** بدون این fixture، تست‌ها config واقعیِ ماشین تست را نابود می‌کردند؛ این قرارداد «تست هرگز `Path.home()` واقعی را لمس نمی‌کند» را قفل می‌کند.

### ۵.۳) `test_stale_first_run_flag_is_cleared(home)` — خط ۲۲–۳۲

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_stale_first_run_flag_is_cleared` | regression: config قدیمی بعد از setup هنوز `is_first_run=True` دارد → کاربر به صفحهٔ setup با credentials تولیدی هدایت می‌شد | ۱) `write_config` با `username: "ali"` (غیر تولیدی)، `password` متنی، `is_first_run: True`، api کامل (خط ۲۵–۲۹). ۲) `cfg = Config()` — خواندن + `_migrate` + save. ۳) بررسی فلگ. ۴) تست ورود با همان پسورد متنی. | ① `cfg.data["is_first_run"] is False` (خط ۳۱ — منطق config.py:158–161: فلگ True + وجود password_hash + نام‌کاربر بدون پیشوند `usr_` → False). ② `cfg.login("ali", "mypass123") is True` (خط ۳۲ — پسورد متنی باید هش و مهاجرت یافته باشد؛ config.py:117–121). | فلگ stale باید پاک شود **و** پسورد متنی باید هم‌زمان به `password_hash` تبدیل شود تا ورود بدون قفل‌شدن کار کند (قرارداد رفع باگ لاک-اوت). |

### ۵.۴) `test_genuine_first_run_flag_survives(home)` — خط ۳۵–۴۳

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_genuine_first_run_flag_survives` | config همچنان setup-نشده: نام‌کاربر **تولیدی** (`usr_AbCdEf1234`) با فلگ True | ۱) `write_config` با username با پیشوند `usr_` و `is_first_run: True` و api خالی (خط ۳۷–۴۱). ۲) `cfg = Config()`. | `cfg.data["is_first_run"] is True` (خط ۴۳ — شاخهٔ config.py:158 شرط `startswith("usr_")` را رد می‌کند و فلگ می‌ماند). | شناخت نام‌کاربر تولیدی (`usr_` + ۱۰ کاراکتر از `secrets.choice`، config.py:280) به‌عنوان علامتِ «setup واقعاً انجام نشده» — مهاجرت هرگز setup واقعی را نمی‌بلعد. |

### ۵.۵) `test_api_settings_survive_migration(home)` — خط ۴۶–۵۸

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_api_settings_survive_migration` | config قدیمی با api و models و domain پرشده — مهاجرت نباید چیزی را دست‌خورد کند | ۱) `write_config` با `api: {url: "https://opencode.ai/zen/v1/", key: "sk-abc", model: "mimo-v2.5-free"}`، `models: [{name: m1, url: u, key: k}]`، `domain: "example.com"` (خط ۴۷–۵۳). ۲) `cfg = Config()`. | ① `cfg.data["api"]["url"] == "https://opencode.ai/zen/v1/"` (خط ۵۵). ② `cfg.data["api"]["key"] == "sk-abc"` (خط ۵۶). ③ `cfg.data["models"][0]["name"] == "m1"` (خط ۵۷). ④ `cfg.data["domain"] == "example.com"` (خط ۵۸). | `setdefault`-محور بودن مهاجرت (config.py:132–138): فقط کلیدهای **غایب** پر می‌شوند؛ مقادیر اپراتور (url/key/models/domain) عیناً محفوظ‌اند. |

### ۵.۶) `test_migration_is_persisted_not_just_in_memory(home)` — خط ۶۱–۷۰

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_migration_is_persisted_not_just_in_memory` | مهاجرت باید روی دیسک نوشته شود، نه فقط در حافظه | ۱) `write_config` با پسورد متنی + `is_first_run: True` و api خالی؛ `path` مسیر فایل ذخیره می‌شود (خط ۶۲–۶۵). ۲) `Config()` بدون نگه‌داشتن مرجع (خط ۶۶). ۳) خط ۶۷: `json.loads(path.read_text("utf-8"))` — خواندن مستقل از دیسک. | ① `"password" not in on_disk` (خط ۶۸ — پسورد متنی pop شده و روی دیسک هم نیست). ② `on_disk["is_first_run"] is False` (خط ۶۹). ③ `"secret_key" in on_disk` (خط ۷۰ — تولید و ماندگار شده؛ config.py:128–130). | ① `changed=True → self.save()` (config.py:164–165) واقعاً flush می‌کند. ② `save` نویسندهٔ اتمیک است (`tmp.replace` + `chmod 0o600`، config.py:167–177) — پسورد متن خام هرگز به فایل نهایی برنمی‌گردد. |

### ۵.۷) `test_migration_runs_only_once(home)` — خط ۷۳–۸۳

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_migration_runs_only_once` | دومین `Config()` روی configِ مهاجرت‌شده نباید هش/کلید را دوباره تولید کند | ۱) `write_config` با پسورد متنی و api خالی (بدون فلگ — پس `setdefault` آن را False می‌گذارد؛ config.py:152). ۲) `first = Config()`؛ ثبت `password_hash` و `secret_key` از `first.data` (خط ۷۶–۷۸). ۳) `second = Config()` — بارگذاری دوبارهٔ فایل مهاجرت‌یافته. | ① `second.data["password_hash"] == hash_after_first` (خط ۸۱). ② `second.data["secret_key"] == key_after_first` (خط ۸۲). ③ `second.login("ali", "mypass123") is True` (خط ۸۳). | تک‌اجرا بودن مهاجرت: تولید متغیرهای امن (`secrets.token_hex(32)`) فقط برای وضعیت‌های خالی رخ می‌دهد؛ idempotency مهاجرت + بقا PBKDF2-hash پسورد اصلی در بار دوم. |

### ۵.۸) `test_old_setup_hash_is_dropped(home)` — خط ۸۶–۹۲

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_old_setup_hash_is_dropped` | config قدیمی هنوز `setup_hash` (هش username:password قدیمی) دارد | ۱) `write_config` با `setup_hash: "abc123"` (خط ۸۷–۹۰). ۲) `cfg = Config()`. | `"setup_hash" not in cfg.data` (خط ۹۲ — config.py:124–126 pop می‌کند). | حذف کامل کلاهبردار امنیتیِ کهنهٔ `setup_hash` — الگوریتم هش قدیمی `username:password` دیگر هیچ مسیر تصمیمی ندارد و باقی‌ماندنش ریسک است. |

### ۵.۹) `test_missing_api_block_gets_defaults(home)` — خط ۹۵–۹۹

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_missing_api_block_gets_defaults` | config قدیمی بدون هیچ کلید api/models | ۱) `write_config(home, {"username": "ali", "password": "p"})` (خط ۹۶). ۲) `cfg = Config()`. | ① `cfg.data["api"]["model"] == "mimo-v2.5-free"` (خط ۹۸ — مقدار پیش‌فرض `setdefault("api", ...)` در config.py:132). ② `cfg.data["models"] == []` (خط ۹۹ — config.py:133). | مقادیر دقیق defaultهای مهاجرت: مدل پیش‌فرض `mimo-v2.5-free` و لیست خالی models — تغییر هرکدام بدون به‌روزرسانی این تست قرمز می‌شود. |

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱ | docstring ماژول | دامنهٔ فایل: «Migration tests for configs written by older Lazarus versions» |
| ۲–۶ | importها | json/pytest/Config |
| ۷–۸ | سطر خالی | جداکننده |
| ۹–۱۳ | helper `write_config` | ساخت فایل config کهنه در home قلابی |
| ۱۴–۱۵ | سطر خالی | — |
| ۱۶–۱۹ | fixture `home` | قفل `Path.home()` به tmp_path |
| ۲۰–۲۱ | سطر خالی | — |
| ۲۲–۳۲ | `test_stale_first_run_flag_is_cleared` | پاک‌شدن فلگ stale + ورود با پسورد مهاجرت‌یافته |
| ۳۳–۳۴ | سطر خالی | — |
| ۳۵–۴۳ | `test_genuine_first_run_flag_survives` | حفظ setup واقعی (username تولیدی) |
| ۴۴–۴۵ | سطر خالی | — |
| ۴۶–۵۸ | `test_api_settings_survive_migration` | دست‌نخوردگی مقادیر اپراتور |
| ۵۹–۶۰ | سطر خالی | — |
| ۶۱–۷۰ | `test_migration_is_persisted_not_just_in_memory` | ماندگاری مهاجرت روی دیسک (پسورد حذف، secret_key افزوده) |
| ۷۱–۷۲ | سطر خالی | — |
| ۷۳–۸۳ | `test_migration_runs_only_once` | idempotency (هش/کلید ثابت در بار دوم) |
| ۸۴–۸۵ | سطر خالی | — |
| ۸۶–۹۲ | `test_old_setup_hash_is_dropped` | حذف setup_hash قدیمی |
| ۹۳–۹۴ | سطر خالی | — |
| ۹۵–۹۹ | `test_missing_api_block_gets_defaults` | defaultهای api/models |

## ۷) بازبینی سخت‌گیرانه

1. **`test_migration_is_persisted_not_just_in_memory` خط ۶۱–۷۰ — assert «حذف setup_hash روی دیسک» غایب است:** تست `test_old_setup_hash_is_dropped` فقط state حافظه (`cfg.data`) را چک می‌کند؛ اگر `save()` برای آن تغییر اجرا نشود (فرض خطایی در `changed` حسابی config.py)، دیسک برای همیشه `setup_hash` را نگه می‌دارد و این تست‌ها سبز می‌مانند. (یادداشت: در «بازخوانی عمیق قبلی» test_config.py:90–91 همین یافته برای حذف setup_hash ثبت شده؛ اینجا همان شکاف در سطح test_migration هم برقرار است.)

2. **`test_genuine_first_run_flag_survives` خط ۳۸ — username قلابی کوتاه‌تر از تولید واقعی:** `_generate_username` (config.py:280) دقیقاً `usr_` + ۱۰ کاراکتر می‌سازد؛ این تست `usr_AbCdEf1234` (۷ کاراکتر بعد از پیشوند) می‌فرستد. قفل‌شده در شرط فقط `startswith("usr_")` است، پس تست معتبر است — ولی **هیچ تستی تضمین نمی‌کند usernameهای واقعاً تولیدشده (توسط `__default`، config.py:109 `self.generated_password`) در مسیر مهاجرت درست تشخیص داده شوند**؛ اگر فردا پیشوند یا قالب تغییر کند، این تست نام تغییر را نمی‌بیند (تست با یک رشتهٔ دست‌ساز قفل می‌کند).

3. **خط ۱۸ — monkeypatch روی `"pathlib.Path.home"` به‌صورت رشته‌ای:** تزریق مسیر-متنی مستقیماً به هدف می‌خورد و کار می‌کند، ولی اگر کدی در src به‌جای `Path.home()` از `os.path.expanduser("~")` یا متغیر `HOME` استفاده کند از قلابی می‌گریزد؛ در config.py فعلی خطر نیست (`Path.home()` مصرف می‌شود) ولی قرارداد ایزوله‌سازی به یک راه‌حل واحد گره خورده است.

4. **خط ۶۶ — `Config()` discard شده:** اگر `Config.__init__` در آینده effect جانبی حیاتی‌تری (مثلاً لاگ یا قفل) بگیرد، این الگوی «ساخت و رهاکردن» هیچ گاردی ندارد؛ مشکلی فعلی نیست، سبک‌زدنی است.

5. **پوشش منفی وجود ندارد:** هیچ تستی برای config خراب (`json` نامعتبر)، `api` غیرواژه (مثلاً رشته به‌جای dict در خط ۱۴۴–۱۴۷ config) یا `password` خالی (`plain=""` → pop ولی بدون هش؛ config.py:119 گارد دارد) نوشته نشده — یعنی شاخهٔ `plain and not ...` (hash نمی‌شود ولی changed=True) بدون تست است: کاربری با `"password": ""` پس از مهاجرت ورود با رشتهٔ خالی خواهد داشت (`login` رشتهٔ خالی را رد می‌کند، config.py:190–191 — قفل‌شدن بی‌راه بازگشت). «نامشخص» اینکه آیا این سناریو در نسخه‌های قدیمی ممکن بوده است.

## ۸) اتصال‌ها

**چه کسانی این فایل را مصرف می‌کنند:** فقط runner pytest (testpaths=tests در pyproject.toml). ارجاع متنی: گزارش بازخوانی `project-map/tests/test_config.py.md` (یافتهٔ هم‌سو setup_hash). بدون import از فایل‌های تست دیگر (conftest fixture مصرف نمی‌کند).

**این فایل چه چیزهایی را مصرف می‌کند (Grep در src/):**
- `src/lazarus/core/config.py:62` — `Config.__init__` (بارگذاری config از `Path.home()`)
- `src/lazarus/core/config.py:112–165` — `_migrate` (موضوع ۶ از ۷ تست؛ شاخه‌های ۱۱۷–۱۲۱، ۱۲۴–۱۲۶، ۱۲۸–۱۳۰، ۱۳۲–۱۳۳، ۱۳۸، ۱۵۲، ۱۵۸–۱۶۲)
- `src/lazarus/core/config.py:167–177` — `save` (تأیید persistence در تست ۴؛ مسیر tmp.replace)
- `src/lazarus/core/config.py:181` — `login` (تست‌های ۱ و ۵؛ مسیر PBKDF2 + anti-timing)
- `src/lazarus/core/config.py:280` — `_generate_username` (قرارداد پیشوند `usr_` که تست ۲ به آن تکیه می‌کند)

**جهت برعکس (src → این فایل):** صفر — هیچ ماژولی از src به تست‌ها ارجاع نمی‌دهد.
