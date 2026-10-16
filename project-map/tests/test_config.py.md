# مستند کامل فایل `tests/test_config.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `tests/test_config.py` |
| تعداد خطوط واقعی | ۱۱۷ (wc -l راستی‌آزمایی شد) |
| نوع فایل | Python — ماژول تست pytest |
| جایگاه در پکیج | suite تست سطح repo (پوشهٔ `tests/`)؛ خانوادهٔ «تست‌های core» |
| نقش یک‌خطی | قراردادهای امنیتی و lifecycle ‏`lazarus.core.config.Config` را قفل می‌کند: هش نمک‌دار، نبود plaintext روی دیسک، مهاجرت از config قدیمی، secret_key یگانه به‌ازای هر نصب، و پشتیبان‌گیری از config خراب. |

docstring خط ۱ مأموریت فایل را در چهار واژه خلاصه می‌کند: `"""Config tests: hashing, migration, secret key, no plaintext on disk."""`

## ۲) جایگاه در معماری

این فایل در پایپ‌لاین محصولی ایستگاهی ندارد — گیتِ رگرسیون لایهٔ `core/config.py` است و فقط توسط runner تست (pytest) جمع‌آوری و اجرا می‌شود؛ هیچ ماژولی در `src/` آن را import نمی‌کند. `Config` لایهٔ زیر همهٔ چیز است (هویت کاربر، secret_key فلش، مودها و بودجه‌ها، allowlist)، و این فایل آن لایه را از سه سمت قفل می‌کند: چرخهٔ first-run/setup (`is_first_run` → `complete_setup`)، رمزنگاری اعتبارنامه (`hash_password`/`login`/`set_password`/`verify_password` و `password_hash` روی دیسک)، و رفتار بازیابی (`migration` از فرمت قدیمی plaintext، بکاپ `.broken` برای فایل خراب). فایل از هیچ fixture سراسری `tests/conftest.py` (StubModel/`reference`) استفاده نمی‌کند و کامل مستقل است — فقط یک fixture محلی `cfg` دارد که با پچ‌کردن `pathlib.Path.home` روی `tmp_path` ایزولاسیون فایل‌سیستی می‌سازد. هم‌خانواده‌هایش `tests/test_migration.py` (هم‌پوشانی بخش مهاجرت) و `tests/test_fast_mode_ui.py` (تست‌های config برای FAST_MODE_DEFAULTS) هستند.

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `json` (خط ۲) | stdlib | پارس `config.json` روی دیسک برای assert «password_hash هست / plaintext نیست» (خطوط ۲۵–۲۷، ۸۹–۹۱) و نوشتن فایل config قدیمی در fixture مهاجرت (خطوط ۷۷–۸۱) |
| `pytest` (خط ۴) | pytest | دکوراتور `@pytest.fixture` (خط ۹) و fixtureهای داخلی `tmp_path` و `monkeypatch` |
| `from lazarus.core.config import Config` (خط ۶) | `src/lazarus/core/config.py` | سیستم‌تحت‌آزمون: نمونه‌سازی، هش، login/set/verify، مهاجرت، public_data، مدیریت مدل‌ها |

هیچ import داخل تابع وجود ندارد؛ هیچ وابستگی به conftest یا ماژول دیگر پروژه نیست.

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| — (docstring) | str | خط ۱ | تنها محتوای سطح ماژول پیش از importها؛ مأموریت فایل را اعلام می‌کند |

ثابت یا متغیر سطح ماژولِ واقعی وجود ندارد (نه dict بزرگ، نه آستانه). تمام دادهٔ هر تست محلی و ایزوله است. (برای مقایسه: اعداد FAST_MODE_DEFAULTS عمداً اینجا پین نشده‌اند — آن قرارداد در `tests/test_fast_mode_ui.py:73-82` قفل است.)

## ۵) کلاس‌ها و توابع

کلاسی در فایل نیست؛ یک fixture و ۱۴ تابع تست (بدون helper کمکی).

### ۵.۱) fixture `cfg(tmp_path, monkeypatch)` — خطوط ۹–۱۲

- امضا: `def cfg(tmp_path, monkeypatch):` (scope پیش‌فرض = function).
- ورودی: `tmp_path` (پوشهٔ موقت یگانهٔ pytest)، `monkeypatch`.
- گام‌ها: (۱) خط ۱۱ `monkeypatch.setattr("pathlib.Path.home", lambda: tmp_path)` — یعنی هر فراخوانی `pathlib.Path.home()` در طول تست به `tmp_path` می‌رود؛ (۲) خط ۱۲ `Config()` را می‌سازد و برمی‌گرداند — پس `Config` باید مسیرش را از `pathlib.Path.home()` بگیرد تا این ایزولاسیون کار کند.
- خروجی/اثر: یک `Config` تازه با home خالی (حالت first-run). چون scope تابعی است، هر تست نمونهٔ تازه می‌گیرد.
- قرارداد ضمنی قفل‌شده: `Config` باید `pathlib.Path.home()` را به‌صورت class-level صدا بزند (lambda بدون `self` تعریف شده؛ فراخوانی به‌صورت متد instance یعنی `p.home()` → TypeError). — در تست خط ۶۹ همین الگو با `lambda h=home: h` تکرار می‌شود.

### ۵.۲) جدول ۱۴ تست — «نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شده»

| # | نام (خطوط) | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|---|
| ۱ | `test_first_run_generates_credentials` (۱۵–۱۹) | نخستین اجرا روی home خالی | fixture `cfg` → خواندن `cfg.data` و `cfg.generated_password` | `is_first_run is True`؛ `username` با `usr_` شروع می‌شود؛ `len(generated_password)==20`؛ `"password" not in cfg.data` | نام کاربری خودکار با پیشوند `usr_`؛ طول پسورد تولیدی = ۲۰؛ پسورد هرگز به‌صورت کلید `password` داخل state نمی‌نشیند؛ گیت `is_first_run` وجود دارد |
| ۲ | `test_password_never_stored_in_plaintext` (۲۲–۲۷) | ذخیره و بازرسی دیسک واقعی (داخل tmp) | `plain = cfg.generated_password` → `cfg.save()` → خواندن `tmp_path/.lazarus/config.json` به utf-8 → جستجو در متن خام و JSON پارس‌شده | `plain not in raw`؛ `"password_hash" in json.loads(raw)` | مسیر ذخیره `~/.lazarus/config.json`؛ پسورد هرگز plaintext روی دیسک؛ هش زیر کلید `password_hash`؛ `generated_password` باید property پایدار باشد (وگرنه assert بی‌اثر می‌شد) |
| ۳ | `test_login_accepts_generated_credentials` (۳۰–۳۱) | ورود با جفت اعتبارنامهٔ تولیدی | فراخوانی `cfg.login(cfg.data["username"], cfg.generated_password)` | خروجی `is True` | `login` با هویت first-run باید موفق شود (صحت هش/verify) |
| ۴ | `test_login_rejects_wrong_password` (۳۴–۳۵) | ورود با پسورد غلط | `cfg.login(username, "wrong-password")` | خروجی `is False` | ردِ پسورد غلط — `is False` صریح (نه falsy) |
| ۵ | `test_login_rejects_wrong_username` (۳۸–۳۹) | ورود با کاربر ناموجود | `cfg.login("nobody", cfg.generated_password)` | خروجی `is False` | ردِ username ناشناخته حتی با پسورد درست |
| ۶ | `test_login_rejects_empty` (۴۲–۴۳) | ورود با رشته‌های خالی | `cfg.login("", "")` | خروجی `is False` | گیت ورودی خالی — ردِ صریح |
| ۷ | `test_hash_is_salted` (۴۶–۴۹) | دو هش از یک ورودی یکسان | دو بار `Config.hash_password("same-password")` (staticmethod، بدون نیاز به نمونه) | `a != b` | هش نمک‌دار تصادفی است؛ salt نباید ثابت/مشتق از ورودی باشد |
| ۸ | `test_set_password_then_verify` (۵۲–۵۵) | چرخش پسورد | `cfg.set_password("brand-new-pass")` → دو verify | `verify_password("brand-new-pass") is True`؛ `verify_password(cfg.generated_password) is False` | set_password هش قدیمی را واقعاً جایگزین می‌کند — پسورد قبلی باطل می‌شود |
| ۹ | `test_complete_setup` (۵۸–۶۱) | پایان ویزارد setup | `cfg.complete_setup("ali", "supersecret")` → دو بررسی | `data["is_first_run"] is False`؛ `cfg.login("ali", "supersecret") is True` | complete_setup گیت first-run را می‌بندد و هم‌زمان اعتبارنامهٔ جدید را فعال می‌کند |
| ۱۰ | `test_secret_key_is_unique_per_install` (۶۴–۷۱) | دو نصب مستقل | حلقه روی `("a","b")`: ساخت `tmp_path/name` → پچ `Path.home` با `lambda h=home: h` → `Config().data["secret_key"]` در set | `len(keys) == 2` | secret_key به‌ازای هر نصب (home) یگانه تولید می‌شود، نه مقدار ثابت سراسری |
| ۱۱ | `test_migration_from_plaintext_config` (۷۴–۹۱) | ارتقا از config قدیمی plaintext | (۱) ساخت `tmp_path/.lazarus/`؛ (۲) نوشتن `config.json` با کلیدهای `username:"old"`, `password:"oldpass123"`, `setup_hash:"deadbeef"`, `api:{url,key,model:"m"}`؛ (۳) پچ home؛ (۴) `Config()`؛ (۵) بازخوانی فایل دیسک و پارس JSON | در حافظه: `"password" not in data`، `"setup_hash" not in data`، `login("old","oldpass123") is True`؛ روی دیسک: `"password" not in on_disk`، `"oldpass123" not in json.dumps(on_disk)` | مهاجرت خودکار: پسورد plaintext قدیمی باید هش شود و login قدیمی کار کند؛ کلیدهای خطرناک از state حذف شوند؛ مقدار plaintext از دیسک پاک شود |
| ۱۲ | `test_public_data_hides_secrets` (۹۴–۹۸) | خروجی عمومی config | `public = cfg.public_data()` | `"password_hash" not in public`؛ `"secret_key" not in public`؛ `public["username"] == cfg.data["username"]` | `public_data` قرارداد API عمومی است: هش و secret هرگز بیرون نمی‌روند؛ username می‌رود |
| ۱۳ | `test_corrupt_config_is_backed_up` (۱۰۱–۱۰۹) | فایل config خراب | (۱) ساخت `.lazarus/` و نوشتن `"{not json"`؛ (۲) پچ home؛ (۳) `Config()` | `cfg.data["is_first_run"] is True`؛ `(base/"config.json.broken").exists()` | config خراب کل setup را نمی‌بندد: state first-run تازه ساخته می‌شود و فایل خراب با پسوند `.broken` کنار همان پوشه بکاپ می‌شود (قرارداد نام‌گذاری) |
| ۱۴ | `test_add_and_remove_model` (۱۱۲–۱۱۷) | CRUD مدل‌ها | `cfg.add_model("m1","http://u","k")` → شمارش → `cfg.remove_model(0)` → `cfg.remove_model(99)` | `len(cfg.data["models"])==1`؛ `cfg.data["models"] == []`؛ (خط ۱۱۷ فقط «raise ندهد») | `add_model` به لیست `models` اضافه می‌کند؛ `remove_model(index)` حذف می‌کند؛ `remove_model` با index خارج از بازه باید بی‌صدا بی‌اثر باشد (no-raise) |

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱ | docstring مأموریت فایل | اعلام دامنه: hashing، migration، secret key، no plaintext |
| ۲–۶ | importها: `json`، `pytest`، `from lazarus.core.config import Config` | json برای بازرسی/ساخت دیسک؛ pytest برای fixture؛ Config سیستم‌تحت‌آزمون |
| ۷–۸ | خطوط خالی (PEP 8 بعد از import) | قالب‌بندی |
| ۹–۱۲ | fixture `cfg` | ایزولاسیون فایل‌سیستی همهٔ تست‌های این فایل (به‌جز تست‌های ۱۰/۱۱/۱۳ که خودشان پچ می‌کنند) |
| ۱۳–۱۴ | خالی | قالب‌بندی |
| ۱۵–۱۹ | `test_first_run_generates_credentials` | قرارداد هویت first-run (usr_، پسورد ۲۰، نبود کلید password) |
| ۲۰–۲۱ | خالی | قالب‌بندی |
| ۲۲–۲۷ | `test_password_never_stored_in_plaintext` | سخت‌گیرانه‌ترین assert فایل: بازرسی متن خام دیسک |
| ۲۸–۲۹ | خالی | قالب‌بندی |
| ۳۰–۴۳ | سه تست رد/قبول login (۳: ۳۰–۳۱، ۴: ۳۴–۳۵، ۵: ۳۸–۳۹، ۶: ۴۲–۴۳) | ماتریس صحت اعتبارسنجی (جفت درست، پسورد غلط، کاربر غلط، خالی) |
| ۴۴–۴۵ | خالی | قالب‌بندی |
| ۴۶–۴۹ | `test_hash_is_salted` | تصادفی بودن salt |
| ۵۰–۵۱ | خالی | قالب‌بندی |
| ۵۲–۵۵ | `test_set_password_then_verify` | چرخش پسورد و باطل‌شدن قدیمی |
| ۵۶–۵۷ | خالی | قالب‌بندی |
| ۵۸–۶۱ | `test_complete_setup` | بستن گیت first-run + فعال‌سازی اعتبارنامهٔ جدید |
| ۶۲–۶۳ | خالی | قالب‌بندی |
| ۶۴–۷۱ | `test_secret_key_is_unique_per_install` | یگانگی secret به‌ازای نصب؛ الگوی دومی از پچ home با default-arg در lambda (خط ۶۹) |
| ۷۲–۷۳ | خالی | قالب‌بندی |
| ۷۴–۹۱ | `test_migration_from_plaintext_config` | بزرگ‌ترین تست فایل؛ قرارداد ارتقای بدون‌خرابی از فرمت قدیمی |
| ۹۲–۹۳ | خالی | قالب‌بندی |
| ۹۴–۹۸ | `test_public_data_hides_secrets` | مرز API عمومی (پنهان‌سازی رمزها) |
| ۹۹–۱۰۰ | خالی | قالب‌بندی |
| ۱۰۱–۱۰۹ | `test_corrupt_config_is_backed_up` | تاب‌آوری در برابر فایل خراب + قرارداد بکاپ `.broken` |
| ۱۱۰–۱۱۱ | خالی | قالب‌بندی |
| ۱۱۲–۱۱۷ | `test_add_and_remove_model` | CRUD لیست مدل‌ها + no-raise برای index خارج از بازه (کامنت خط ۱۱۷) |

هیچ شکافی در پوشش ۱ تا ۱۱۷ نیست؛ فایل بعد از خط ۱۱۷ پایان می‌یابد.

## ۷) بازبینی سخت‌گیرانه

1. **ایزولاسیون کاملاً معلق به یک پچ — بدون گارد دفاعی (خطوط ۱۱ و ۶۹).** `monkeypatch.setattr("pathlib.Path.home", lambda: tmp_path)` با lambda بدون `self` تعریف شده؛ دو پیامد: (الف) اگر `Config` روزی `Path.home()` را روی یک instance صدا بزند (`p.home()`) یا به `os.path.expanduser`/متغیر محیطی مهاجرت کند، یا `TypeError` می‌گیرد یا — بدتر — تست‌هایی که فقط `cfg.data` را می‌خوانند (۱۵–۱۹، ۳۰–۶۱) ممکن است واقعاً روی home کاربر بنویسند، چون هیچ assertی مسیر ذخیره را داخل `tmp_path` قفل نمی‌کند. (ب) قرارداد «حتماً class-level `pathlib.Path.home()`» کجا نوشته شده؟ فقط اینجا، ضمنی.
2. **حفرهٔ assert در تست مهاجرت (خطوط ۸۵–۹۱).** حذف `setup_hash` فقط در حافظه assert شده (خط ۸۶)؛ روی دیسک فقط `"password"` و مقدار `oldpass123` چک می‌شود (۹۰–۹۱). اگر پیاده‌سازی `setup_hash` را در فایل دیسک باقی بگذارد، تست سبز می‌ماند.
3. **`remove_model(99)` فقط no-raise را می‌سنجد (خطوط ۱۱۵–۱۱۷).** پس از خط ۱۱۷ هیچ assertی نیست: اگر `remove_model` با index نامعتبر به‌اشتباه لیست را خالی کند یا مدل دیگری را حذف کند، تست نمی‌گیردش (docstring داوری zone-4 هم همین را ثبت کرده: docs/reviews/zone-4.md:119). ضمناً حذف «مدل دوم از میان چند مدل» پوشش ندارد.
4. **یگانگی secret_key ناقص سنجیده می‌شود (خطوط ۶۴–۷۱).** فقط بین دو نصبِ تازه در یک session مقایسه می‌شود؛ اگر `secret_key` در هر بار نمونه‌سازی `Config()` روی همان home دوباره تولید شود (پایداری بین اجراها)، این تست سبز می‌ماند — هیچ تستی «دومین `Config()` روی همان home → همان key» را قفل نمی‌کند.
5. **قرارداد ضمنی پایداری `generated_password` (خطوط ۲۳ و ۳۱).** اگر این صفتی regenerated-on-access باشد، assert خط ۲۶ و تست ۳ بی‌معنا می‌شوند. تست‌ها آن را به‌طور ضمنی به‌عنوان property ذخیره‌شده قفل می‌کنند اما خودشان صحت پایداری را به‌صراحت نمی‌سنجند.
6. **ناسازگاری مستندسازی موجود:** `project-map/src/lazarus/core/config.py.md` (بخش اتصال‌ها) تعداد تست‌های این فایل را «۷ تست» نوشته؛ واقعیت ۱۴ تابع تست است (خطوط ۱۵/۲۲/۳۰/۳۴/۳۸/۴۲/۴۶/۵۲/۵۸/۶۴/۷۴/۹۴/۱۰۱/۱۱۲).
7. **شکاف پوشش (نه باگ):** هیچ تستی برای keyهای `api` پس از مهاجرت (فقط ساختار نوشته می‌شود)، add مدل تکراری، یا تعامل `add_model` با `public_data` وجود ندارد. TODO یا کد مرده در فایل یافت نشد؛ ریسک امنیتی/کارایی خاصی فراتر از بندهای ۱–۴ یافت نشد.

## ۸) اتصال‌ها

**چه کسی این فایل را import/فراخوانی می‌کند (Grep در src/ و tests/):** هیچ‌کس — فایل تست است و فقط توسط pytest runner جمع می‌شود. ارجاع‌های متنی به آن: `docs/reviews/zone-4.md:119` و `:123` (داوری suite)، `docs/reviews/zone-4-crosscheck.md:58`، و در project-map: `src/lazarus/core/config.py.md` (معرفی به‌عنوان تست مصرف‌کننده)، `src/lazarus/web/templates/setup.html.md:107` و `:127` (تست‌های `complete_setup` مستقیم روی Config: test_config.py:58-60)، `tests/test_fast_mode_ui.py.md:209` (هم‌خانوادهٔ ستون config).

**این فایل چه چیزهایی را مصرف می‌کند:**
- `lazarus.core.config.Config` (خط ۶) — نمادهای مصرفی دقیق: `Config()` (۱۲/۷۰/۸۴/۱۰۷)، `Config.hash_password` (۴۷–۴۸)، صفات/متدهای نمونه: `.data` با کلیدهای `is_first_run` (۱۶/۶۰/۱۰۸)، `username` (۱۷/۳۱/۹۸)، `models` (۱۱۴–۱۱۶)، `secret_key` (۷۰)، `.generated_password` (۱۸/۲۳/۳۱/۳۹/۵۵)، `.save()` (۲۴)، `.login()` (۳۱/۳۵/۳۹/۴۳/۶۱/۸۷)، `.set_password()` (۵۳)، `.verify_password()` (۵۴–۵۵)، `.complete_setup()` (۵۹)، `.public_data()` (۹۵)، `.add_model()` (۱۱۳)، `.remove_model()` (۱۱۵–۱۱۷).
- contract سمت دیگر: مسیرهای دیسک `~/.lazarus/config.json` و `config.json.broken` (۲۵، ۸۹، ۱۰۴، ۱۰۹) که باید با پیاده‌سازی `config.py` هم‌خوان بمانند.
