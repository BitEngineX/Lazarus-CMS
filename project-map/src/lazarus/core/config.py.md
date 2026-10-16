# مستند کامل فایل `src/lazarus/core/config.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · تاریخ 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر کامل | `src/lazarus/core/config.py` |
| تعداد خطوط واقعی | ۲۹۴ خط (wc -l) |
| نوع فایل | پایتون — ماژول پیکربندی و احراز هویت |
| جایگاه در پکیج | `src/lazarus/core/` — لایهٔ هسته؛ re-export از `core/__init__.py` |
| خلاصهٔ یک‌خطی | مدیریت متمرکز تنظیمات در `~/.lazarus/config.json`: هش PBKDF2 رمز، مهاجرت خودکار نسخه‌های قدیمی، نوشتن اتمیک، دیکشنری FAST_MODE_DEFAULTS به‌عنوان تنها منبع بودجه‌های Quick، و ویو بدون سِر برای قالب‌ها |

docstring خط ۱: `"""Config Management - credentials are hashed, never stored in plaintext."""`

## ۲) جایگاه در معماری

این فایل نخستین جسم ملموس هر اجرای لازاروس است: `__main__.py` با ساخت `Config()` شروع می‌کند، `web/app.py` آن را در هر ریکوئست از `flask.g`/اپ‌استیت می‌گیرد و `session.py` برای `build_depth` و سِرهای API به آن رجوع می‌کند. در پایپ‌لاین chat→Proposal→Blueprint→ISA→ASM→executor→website، این فایل «قرارداد بودجه» را مالکیت می‌کند: دیکشنری `FAST_MODE_DEFAULTS` (خطوط ۳۲–۴۴) تنها منبع اعداد Quick است که هم UI از طریق `/api/chat-history` می‌خواند و هم `engine/lib.py` (شیء Budget عامل A) به همان کلیدها بایند می‌شود (کامنت خطوط ۱۵–۲۰: «a number that lives in two places is already a lie»). مهاجرت‌های پیکربندی (`_migrate`) و امنیت ورود (PBKDF2 + ضد-timing) هم اینجاست؛ هیچ لایهٔ دیگری حق نوشتن config.json را ندارد.

## ۳) وابستگی‌ها (import ها)

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `copy` | stdlib (خط ۲) | `copy.deepcopy(FAST_MODE_DEFAULTS)` در خطوط ۱۰۴ و ۱۵۰ — کپی عمیق دیکشنری تودرتو تا بودجه‌ها بین instanceها/گلوبال مشترک نشوند |
| `hashlib` | stdlib (خط ۳) | `hashlib.pbkdf2_hmac` در خطوط ۲۰۴، ۲۱۶، ۲۳۵ |
| `hmac` | stdlib (خط ۴) | `hmac.compare_digest` در خطوط ۱۹۲، ۲۱۹ (مقایسهٔ ضد-timing) |
| `json` | stdlib (خط ۵) | خواندن (خط ۷۴) و نوشتن (خط ۱۷۱) config.json |
| `secrets` | stdlib (خط ۶) | `token_hex(32)` برای secret_key (خطوط ۹۰، ۱۲۹)، salt تصادفی (خط ۲۳۴)، تولید usr/password (خطوط ۲۸۰، ۲۸۶–۲۹۱، ۲۹۲) |
| `string` | stdlib (خط ۷) | الفبای تولید username/password (خطوط ۲۷۹، ۲۸۴) |
| `Path` | `pathlib` (خط ۸) | مسیرهای `base_dir`، `config_file`، `output_dir` (خطوط ۶۳–۶۵) |

import داخل تابع وجود ندارد. وابستگی رو به بیرون: کامنت خط ۱۳۶ اشاره می‌کند `api_url_allowlist` توسط `web.app._key_destination_error` خوانده می‌شود.

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `_HASH_NAME` | str | `"sha256"` (خط ۱۱) | الگوریتم PBKDF2 |
| `_ITERATIONS` | int | `200_000` (خط ۱۲) | هزینهٔ محاسباتی هش |
| `_SALT_BYTES` | int | `16` (خط ۱۳) | طول salt تصادفی |
| `FAST_MODE_DEFAULTS` | dict | (خطوط ۳۲–۴۴، کامل زیر) | تنها منبع بودجه‌های Quick؛ خوانده توسط UI و engine/lib.Budget |
| `_DUMMY_HASH` | `str \| None` | `None` (خط ۴۹) | کش تنبلِ یک هش واقعی PBKDF2 برای سوزاندن زمان در login با username غلط (T5.2، خطوط ۴۶–۴۸) |

**دیکشنری `FAST_MODE_DEFAULTS` با همهٔ کلیدهای درونی (خطوط ۳۲–۴۴):**

| کلید (سطح ۱) | نوع | مقدار | معنا و اثر |
|---|---|---|---|
| `default_depth` | str | `"quick"` | عمق build پیش‌فرض؛ «اولین خروجی زیر ۲۰۰۰ ثانیه» طبق fast-mode-spec §2 |
| `stage_budgets` | dict[str,int] | (سطح ۲ زیر) | بودجهٔ ثانیه‌ای هر مرحله برای نوار مرحلهٔ UI و Budget موتور |
| `total_seconds` | int | `2000` | سقف کل زمان یک اجرای quick (دستور «خروجی اول زیر 2000s» مالک) |
| `max_calls` | int | `17` | سقف کل کال‌های API در یک اجرای quick |

**سطح دوم `stage_budgets` (خطوط ۳۴–۴۱):**

| کلید | مقدار | نگاشت به spec (کامنت‌های خطوط ۲۴–۳۰) |
|---|---|---|
| `proposal` | `180` | ردیف ۲ spec — پروپوزال quick تک‌کالی |
| `blueprint` | `420` | ردیف ۳ spec — نقشهٔ ISA تک‌کالی با ≤12 واحد |
| `compile` | `90` | «برای نود مرحله‌ای که job خودش را ندارد نگه داشته می‌شود» |
| `build` | `90` | ردیف ۴ spec — compile+assemble+execute همهٔ محلی |
| `install` | `960` | ردیف‌های ۵+۶ spec — build+publish بدون venv/npm (720) + runtime agent سقف‌دار (240) |
| `edit` | `120` | ردیف ۷ spec — حلقهٔ ویرایش چت با ≤2 کال |

نکتهٔ کامنت خط ۳۱: «intake» (60s) گفتگوی تعاملی است نه job، پس نوار هرگز آن را اجرا نمی‌کند — به همین دلیل کلیدی به نام intake در dict نیست.

## ۵) کلاس‌ها و توابع

### تابع `_dummy_hash() -> str` (خطوط ۵۲–۵۶)

- ورودی: ندارد؛ خروجی: رشتهٔ هش.
- منطق: اگر `_DUMMY_HASH` سراسری `None` باشد یک بار `Config.hash_password("timing-equalizer")` را اجرا و کش می‌کند؛ سپس همان را برمی‌گرداند.
- عوارض: state ماژولی mutable با `global` (خط ۵۳). نخ‌امنی: در مسابقهٔ دو نخ ممکن است هش دوبار محاسبه شود — بی‌ضرر (نتیجه یکسان است).

### کلاس `Config` (خطوط ۵۹–۲۹۴) — docstring خط ۶۰: `Central configuration stored in ~/.lazarus/config.json`

**صفات instance (ساخته در `__init__`):**

| صفت | نوع | خط | نقش |
|---|---|---|---|
| `base_dir` | Path | ۶۳ | `Path.home() / ".lazarus"` |
| `config_file` | Path | ۶۴ | `base_dir / "config.json"` |
| `output_dir` | Path | ۶۵ | `base_dir / "output"` (نشر سایت‌های ساخته‌شده) |
| `data` | dict | ۶۶ | کل محتوای config پس از `_load()` |
| `generated_password` | str (شرطی) | ۱۰۹ | رمز تولیدشدهٔ اولین اجرا — «فقط در حافظهٔ این پروسه تا `__main__` یک بار چاپش کند؛ هرگز به دیسک نوشته نمی‌شود» (کامنت ۱۰۷–۱۰۸) |

**متدها به ترتیب تعریف:**

#### `__init__(self)` (خطوط ۶۲–۶۷)
سازنده؛ سه مسیر را می‌سازد، `data = self._load()` و سپس `self._migrate()`. IO: خواندن دیسک و در صورت مهاجرت نوشتن.

#### `_load(self)` (خطوط ۷۱–۸۲)
- خروجی: dict پیکربندی.
- گام‌ها: اگر config.json هست → `json.loads` بخوان؛ روی `JSONDecodeError/OSError` → بکاپ `.json.broken` بنویس (خودِ خطا در نوشتن بکاپ با `pass` بلعیده می‌شود) و به `_first_run_data()` برگرد. اگر فایل اصلاً نبود → `_first_run_data()`.
- عوارض: IO دیسک؛ رفتار «quarantine» فایل خراب.

#### `_first_run_data(self)` (خطوط ۸۴–۱۱۰)
- خروجی: dict پیکربندی اولین اجرا.
- گام‌ها: تولید username (خط ۸۵) و password (۸۶)؛ ساخت dict با: `username`، `password_hash` (هش‌شده)، `secret_key=secrets.token_hex(32)`، `domain=""`، `api={"url":"","key":"","model":"mimo-v2.5-free"}` (خط ۹۲)، `models=[]`، `trust_proxy=False` + کلید تازهٔ WEBCLI-03 (PR #47): `trusted_proxies` (پیش‌فرض `['127.0.0.1', '::1']` — IP/CIDR؛ تنها peerهایی که مجازند برای client از XFF سخن بگویند)، `build_depth="quick"` (خط ۹۹ — با کامنت ردیف ۹۵–۹۸: quick مود پیش‌فرض است و standard «آپگرید آگاهانه از تنظیمات»، نه سورپرایز ۲–۶ ساعته)، `fast_mode=copy.deepcopy(FAST_MODE_DEFAULTS)` (خط ۱۰۴ — با کامنت ۱۰۰–۱۰۳: deepcopy نه `dict()`، وگرنه dict تودرتوی بودجه بین همهٔ instanceها و گلوبال مشترک می‌شد)، `is_first_run=True`.
- عوارض جانبی: `self.generated_password = password` (خط ۱۰۹) — plaintext فقط در RAM.

#### `_migrate(self)` (خطوط ۱۱۲–۱۶۵) — docstring: `Upgrade older configs (plaintext password, missing secret key).`
گام‌ها به ترتیب:
1. خط ۱۱۷–۱۲۱: اگر کلید `password` (خام قدیمی) هست → pop؛ اگر مقدار داشت و `password_hash` نبود → هش کن؛ `changed=True`.
2. خط ۱۲۴–۱۲۶: اگر `setup_hash` (هش قدیمی username:password) هست → pop.
3. خط ۱۲۸–۱۳۰: اگر `secret_key` نیست → `token_hex(32)`.
4. خطوط ۱۳۲–۱۴۰: `setdefault`های api (model پیش‌فرض `mimo-v2.5-free`)، models، `api_url_allowlist` (کامنت ۱۳۴–۱۳۶: مقصدهای مجاز فراتر از https/loopback؛ خالی = هر https؛ hosts این لیست می‌توانند http خالص هم باشند — خوانده توسط `web.app._key_destination_error`)، domain، trust_proxy، build_depth (پیش‌فرض quick).
5. خطوط ۱۴۴–۱۵۱: پر کردن کلیدهای `fast_mode` یکی‌یکی با `setdefault` تا config قدیمی بودجه‌های جدید بگیرد بدون از دست دادن تیون‌های اپراتور (کامنت ۱۴۱–۱۴۳)؛ اگر `fast_mode` اصلاً dict نبود → dict خالی جایگزین.
6. خط ۱۵۲: `is_first_run` پیش‌فرض False.
7. خطوط ۱۵۸–۱۶۲: رفع فریز: اگر `is_first_run` هست و `password_hash` دارد و username با `"usr_"` شروع نمی‌شود → یعنی setup واقعاً انجام شده؛ پرچم پاک می‌شود (کامنت ۱۵۴–۱۵۷: وگرنه کاربر به صفحهٔ setup با credentialهای دیگر وجود ندارنده می‌رفت و قفل می‌شد)؛ `changed=True`.
8. خطوط ۱۶۴–۱۶۵: اگر `changed` → `self.save()`.
- عوارض: نوشتن دیسک احتمالی.

#### `save(self)` (خطوط ۱۶۷–۱۷۷)
گام‌ها: `mkdir(parents=True, exist_ok=True)`؛ نوشتن به `config.json.tmp` با `json.dumps(indent=2, ensure_ascii=False)`؛ `tmp.replace(...)` (اتمیک روی یک فایل‌سیستم)؛ `chmod(0o600)` در try/except OSError (non-fatal). عوارض: IO؛ انگشت‌نگاشت مجوز.

#### `login(self, username, password) -> bool` (خطوط ۱۸۱–۱۹۷)
- docstring (۱۸۳–۱۸۹): «Verify credentials, without a timing tell» — قبلاً username غلط قبل از هر PBKDF2 برمی‌گشت و latency می‌گفت «این username هست». حالا miss هم یک PBKDF2 dummy می‌سوزاند؛ «هزینه یکسان است و فقط مسیر username درست verify واقعی می‌کند».
- گام‌ها: خالی بودن ورودی → False (خط ۱۹۰–۱۹۱)؛ `user_ok = hmac.compare_digest(...)` با username ذخیره‌شده (۱۹۲–۱۹۳)؛ اگر OK → `verify_password(password)`؛ وگرنه `_burn_password_timing(password)` و False.

#### `_burn_password_timing(password)` — staticmethod (خطوط ۱۹۹–۲۰۷)
- منطق: از `_dummy_hash()` فرمت `algo$iterations$salt$digest` را parse و یک `pbkdf2_hmac` واقعی با همان هزینه روی password اجرا می‌کند (نتیجه دور ریخته می‌شود)؛ خطاها (`ValueError/AttributeError`) با `pass` بلعیده می‌شوند.

#### `verify_password(self, password) -> bool` (خطوط ۲۰۹–۲۱۹)
- گام‌ها: `password_hash` را بخوان؛ split به `algo/iterations/salt_hex/digest_hex`؛ parse خطا → False؛ `pbkdf2_hmac` روی کاندید؛ مقایسهٔ نهایی با `hmac.compare_digest`. raises: ندارد (همه در try).

#### `set_password(self, password)` (خطوط ۲۲۱–۲۲۳)
`password_hash` جدید بساز و `save()`. IO: دیسک.

#### `complete_setup(self, new_username, new_password)` (خطوط ۲۲۵–۲۳۰) — docstring: `Called after first-time setup is verified.`
username و password_hash جدید؛ `is_first_run=False`؛ save.

#### `hash_password(password) -> str` — staticmethod (خطوط ۲۳۲–۲۳۸)
salt تصادفی `_SALT_BYTES` بایتی؛ `pbkdf2_hmac` با `_HASH_NAME`/`_ITERATIONS`؛ خروجی `f"{_HASH_NAME}${_ITERATIONS}${salt.hex()}${digest}"` — یعنی `sha256$200000$<salt_hex>$<digest_hex>`.

#### `add_model(self, name, url, key)` (خطوط ۲۴۲–۲۴۶)
append به `models` (با setdefault) و save. کلید مدل plaintext در config می‌ماند (بخش ۷).

#### `remove_model(self, index)` (خطوط ۲۴۸–۲۵۲)
اگر `0 <= index < len(models)` → pop و save؛ خارج از بازه → سکوت بدون خطا.

#### `public_data(self) -> dict` (خطوط ۲۵۶–۲۷۳) — docstring: `Config without secrets that must never reach a template/response.`
گام‌ها: (۱) کپی بدون `password_hash` و `secret_key` (۲۵۸–۲۵۹)؛ (۲) حذف `key` از `api` (۲۶۱–۲۶۲)؛ (۳) حذف `key` از هر عضو dict لیست `models` (۲۶۷–۲۷۲ — کامنت ۲۶۳–۲۶۶: کلیدهای مدل‌های ذخیره‌شده «دقیقاً به همان معنا سِرند»؛ `public_data` به چهار قالب می‌خورد و فقط حذف کلید فعال، هر کلید ذخیره‌شده‌ای را به قالب‌ها/لاگ می‌داد). مقدار غیر-list برای models دست‌نخورده می‌ماند (خط ۲۶۷ گارد isinstance).

#### `_gen_username() -> str` — staticmethod (خطوط ۲۷۷–۲۸۰)
`"usr_" + ۱۰ کاراکتر تصادفی از ascii_letters+digits` با `secrets.choice`.

#### `_gen_password() -> str` — staticmethod (خطوط ۲۸۲–۲۹۴)
۴ کاراکتر تضمینی (بزرگ، کوچک، رقم، نماد از `"!@#$%^&*"`) + ۱۶ کاراکتر از الفبای کامل = ۲۰ کاراکتر؛ `SystemRandom().shuffle`؛ join. (بخش ۷: شمارش دقیق طبق کد ۲۰ کاراکتر است — سند قدیمی «۲۰ کاراکتر» را تأیید می‌کند.)

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱ | docstring ماژول | قرارداد کلیدی: هش، هرگز plaintext |
| ۲–۸ | importهای stdlib | ابزارهای هش/هم‌سنجی/JSON/تصادفی/مسیر |
| ۱۰–۱۳ | ثابت‌های PBKDF2 | هزینهٔ هش و salt |
| ۱۵–۳۱ | کامنت بلند Fast Mode | نقشهٔ نگاشت stage_budgets به ردیف‌های spec و دلیل نبود کلید intake |
| ۳۲–۴۴ | `FAST_MODE_DEFAULTS` | تک‌منبع بودجه‌های Quick |
| ۴۶–۴۹ | کامنت + `_DUMMY_HASH` | مکانیزم ضد-timing و کش تنبل |
| ۵۲–۵۶ | `_dummy_hash()` | تولید/کش هش دامی |
| ۵۹–۶۷ | کلاس + سازنده | مسیرها، load، migrate |
| ۶۹–۸۲ | `_load` | خواندن با quarantine فایل خراب |
| ۸۴–۱۱۰ | `_first_run_data` | پیکربندی اولین اجرا + generated_password |
| ۱۱۲–۱۶۵ | `_migrate` | ۸ مادهٔ مهاجرت (بند ۵) |
| ۱۶۷–۱۷۷ | `save` | نوشتن اتمیک + chmod 0600 |
| ۱۷۹–۱۹۷ | `login` | گیت ورود ضد-timing |
| ۱۹۹–۲۰۷ | `_burn_password_timing` | هم‌هزینه‌سازی username غلط |
| ۲۰۹–۲۱۹ | `verify_password` | اعتبارسنجی PBKDF2 |
| ۲۲۱–۲۳۰ | `set_password`/`complete_setup` | تغییر اعتبارنامه‌ها |
| ۲۳۲–۲۳۸ | `hash_password` | فرمت هش استاندارد |
| ۲۴۰–۲۵۲ | مدل‌ها | add/remove مدل ذخیره‌شده |
| ۲۵۴–۲۷۳ | `public_data` | ویو بدون سِر برای قالب‌ها |
| ۲۷۵–۲۹۴ | ژنراتورها | username/password تصادفی امن |

پوشش: خط ۱ تا ۲۹۴ کامل — هیچ بازه‌ای حذف نشده است.

## ۷) بازبینی سخت‌گیرانه

- **خط ۱۲۱ — مهاجرت بی‌صدا password خام بدون هش:** اگر `password` خام وجود داشته باشد ولی `password_hash` از قبل هم موجود باشد، فقط کلید خام pop می‌شود و هش قدیمی حفظ می‌شود — درست است. اما اگر `plain` خالی (`""`) باشد، کلید pop و `changed=True` می‌شود ولی هش ساخته نمی‌شود؛ کاربری که فقط `"password": ""` داشته باشد عملاً بدون `password_hash` می‌ماند و login همیشه False می‌شود. لبهٔ نادر ولی واقعی.
- **خط ۱۹۲–۱۹۳ — مقایسهٔ username با compare_digest روی متن:** `hmac.compare_digest` روی str فقط برای ASCII امن است؛ با username یونیکد کاربر، Python می‌تواند `TypeError` بدهد (برای رشته‌های غیر-ASCII). چون username ذخیره‌شده یا `usr_...` یا کاربر-تعریف است، ورودی یونیکد می‌تواند کرش login کند؛ بقیهٔ استثناها handle نمی‌شوند. (در عمل وب قالب‌ها معمولاً ASCII می‌فرستند — ریسک پایین، لبهٔ واقعی.)
- **خط ۱۹۶ — هم‌هزینه‌سازی ناقص:** `_burn_password_timing` فقط یک PBKDF2 با همان `_ITERATIONS` می‌سوزاند؛ مسیر درست علاوه بر PBKDF2 یک `compare_digest` هم دارد — تفاوت ناچیز. اما نکتهٔ ظریف‌تر: اگر `_dummy_hash()` هنوز ساخته نشده باشد، اولین miss گرم‌کردن cache را هم می‌پردازد (دو PBKDF2) — به نفع امنیت است نه علیه آن.
- **خط ۹۲ و ۱۳۲ — مدل پیش‌فرض هاردکد `mimo-v2.5-free`:** رشتهٔ provider در دو جا تکرار شده؛ تغییر پیش‌فرض باید هر دو خط را بگیرد (بدهی تکرار کوچک).
- **خط ۱۷۳ — اتمیک بودن replace:** `Path.replace` روی همان فایل‌سیستم اتمیک است؛ ولی chmod پس از rename یعنی پنجرهٔ کوتاهی فایل با مجوز پیش‌فرض umask می‌ماند — روی سیستم تک‌کاربره شخصی بی‌اهمیت، در deploy مشترک قابل توجه.
- **خط ۲۶۷–۲۷۲ — redaction ناقص برای dictهای تودرتو در models:** هر عضو فقط در سطح کلیدهای first-level پردازش می‌شود؛ اگر ساختار مدل بعداً تودرتر شود، redact باید به‌روز شود. فعلاً سالم.
- **خط ۴۹–۵۶ — race کش `_DUMMY_HASH`:** دو نخ ممکن است هم‌زمان هش بسازند (کار اضافه، نتیجهٔ یکسان)؛ با GIL و یک‌بار بودن، بی‌خطر.
- **بدهی دو سیستم بودجه:** `FAST_MODE_DEFAULTS` (اینجا) و `QUICK_STAGE_LIMITS` در `engine/lib.py` عامل A به‌عنوان «بدهی تلفیق» در worklog ثبت شده؛ این فایل ادعای «SINGLE SOURCE» دارد (خط ۱۷) و lib باید از همین کلیدها بایند شود — تضاد موجود در ریپو فعلی در مستند lib بررسی می‌شود.
- **TODO/FIXME:** یافت نشد.
- **(به‌روزرسانی PR #23 — WEBCLI-01):** کامنت `api_url_allowlist` (خطوط ~۱۳۴–۱۳۹) دیگر «خالی یعنی هر https» را وعده نمی‌دهد؛ قرارداد تازه: خالی یعنی «بدون میان‌بر»، میزبان‌های فهرست vouch اپراتورند (http ساده + معافیت از بررسی IP عمومی). منطق سیاست در `web.app._key_destination_error` است و این فایل فقط قرارداد متن را نگه می‌دارد.

## ۸) اتصال‌ها

- **چه چیزی آن را import/فراخوانی می‌کند (Grep):** `core/__init__.py` (re-export)، `src/lazarus/__main__.py`، `src/lazarus/web/app.py`، `src/lazarus/modules/session.py`، `src/lazarus/engine/lib.py` (بخش Budget: خواندن `fast_mode.stage_budgets`)، و تست‌های `tests/test_config.py` (۱۱۷ خط، ۷ تست)، `tests/test_migration.py`، `tests/test_fast_mode_ui.py`، `tests/test_web.py`. مصرف‌کنندهٔ دادهٔ `api_url_allowlist`: `web.app._key_destination_error` (کامنت خط ۱۳۶). مصرف‌کنندهٔ `FAST_MODE_DEFAULTS`: قالب چت از طریق `/api/chat-history`.
- **این فایل چه چیزی را فراخوانی می‌کند:** فقط stdlib؛ هیچ فراخوانی بین‌ماژولی به جز قراردادهای ذکرشده در کامنت‌ها.

---

## به‌روزرسانی STATE — CORE-PERSIST-002: قفل بین‌پردازه‌ای و temp یکتا (2026-10-16)

> نویسنده: عامل STATE · PR: agent/state/cp002-atomic-lock

`Config.__init__` کل چرخهٔ load→migrate→(save) را زیر `FileLock(config.json)` نگه می‌دارد و `save()` نیز زیر همان قفل با `atomic_write_text` می‌نویسد (temp یکتای 0600 به‌جای `config.json.tmp` ثابت؛ chmod 0600 به‌عنوان حاشیهٔ امن باقی است). قفل re-entrant است چون migrate درون constructor خودش save صدا می‌زند. اثر پروب ممیزی: دو پردازهٔ هم‌زمان دیگر تنظیمات هم را از بین نمی‌برند و exception نمی‌گیرند. توجه SEC (CORE-PERSIST-003): مسیر `config.json.broken` دست نخورد — مالک همان یافته با الگوی مشترک fix می‌کند.
## به‌روزرسانی STATE — CORE-PERSIST-004: گیت شکل ریشه و نرمال‌سازی ظروف حساس (2026-10-16)

> نویسنده: عامل STATE · PR: agent/state/cp004-schema-gates

`_load()` پس از json.loads نوع ریشه را الزام می‌کند: هر JSON قابل‌parse که dict نیست (`[]`، null، رشته، عدد) قرنطینهٔ `config.json.broken` می‌شود (متد تازهٔ `_quarantine`) و Config به‌عنوان first-run بالا می‌آید — قبلاً `_migrate` روی اولین `.get` می‌مرد و startup را با خود می‌برد. `_migrate()` اکنون پیش از مصرف، ظروف حساس را نرمال می‌کند: `api` (dict)، `models` (لیست فقط از dictها)، `trust_proxy` (bool)، و `fast_mode.stage_budgets` (dict) — هر ناسازگاری به پیش‌فرض بازمی‌گردد و فلگ changed ذخیره را triggering می‌کند. شمارش‌های ۱۱۲-۱۵۲ قدیم به همین خطوط منتقل شد.

## بسته‌شدن WEBCLI-05 (PR #46)

سه متد تازه روی `Config` بعد از `set_password`: `credential_epoch()` (خواندن شمارندهٔ ابطال سمت‌سرور، پیش‌فرض 0)، `bump_credential_epoch()` (افزایش + save — هر نشستِ مهرشده با epoch کهنه می‌میرد) و `rotate_secret_key()` (کلید امضای نشست تازه + save — هر کوکی امضاشده با کلید قبلی فوراً امضایش می‌شکند). هر دو در فایل config پایدارند؛ ابطال از restart جان سالم می‌برد.

## بسته‌شدن CORE-PERSIST-003 (PR #48)

ثابت‌های `_PRIVATE_DIR_MODE = 0o700` و `_PRIVATE_FILE_MODE = 0o600` (هم‌خانوادهٔ CORE-PERSIST-001 در memory): `_quarantine` بایت‌های خراب را با `atomic_write_text` می‌نویسد (0600 از لحظهٔ تولد، بدون پنجرهٔ replace→chmod) و `_harden_private_state` در `__init__` زیر قفل، `config.json`، `config.json.broken` و `config.json.tmp*` سرگردان قدیمی را 0600 و دایرکتوری مشترک را 0700 می‌کند — حتی وقتی Config اولین سازندهٔ آن است. همهٔ chmodها OSError-tolerant. نیمهٔ temp خودِ یافته قبلاً با CORE-PERSIST-002 بسته شده بود.

## WEBCLI-07 (PR #53)

دو کلید پیش‌فرض خالی در first-run data: `public_admin_origin` و `public_output_origin` — originهای canonical استقرار (شامل https)؛ اعتبارسنجی در لایهٔ وب.
