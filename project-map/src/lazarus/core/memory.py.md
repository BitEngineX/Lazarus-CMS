# مستند کامل فایل `src/lazarus/core/memory.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · تاریخ 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر کامل | `src/lazarus/core/memory.py` |
| تعداد خطوط واقعی | ۱۰۷ خط (wc -l) |
| نوع فایل | پایتون — ماژول حافظهٔ پایدار |
| جایگاه در پکیج | `src/lazarus/core/` — re-export از `core/__init__.py` |
| خلاصهٔ یک‌خطی | کلاس `Memory`: ذخیرهٔ پایدار تاریخچهٔ مکالمه (`conversations.json`، سقف ۱۰۰ پیام) و حقایق key/value (`facts.json`) با قفل سراسری ماژولی، خواندن quarantine و نوشتن اتمیک |

docstring خط ۱: `"""Memory - persistent storage for conversations and knowledge"""`

## ۲) جایگاه در معماری

این فایل «دیسک سخت گفتگو» است: وب‌لایه (`web/app.py`) در روت `/api/chat-history` و مسیرهای چت، `Memory()` تازه می‌سازد و آخرین پیام‌ها را برای پرامپت مدل (context) می‌خواند؛ intake/session از آن برای ادامهٔ مکالمه استفاده نمی‌کنند (session state خودش در session.json پروژه است) اما حافظهٔ جهانی کاربر همین است. در پایپ‌لاین chat→…→website این فایل بیرون از حلقهٔ build ایستاده و هیچ jobی به آن نمی‌نویسد؛ مالکیتش دو فایل `~/.lazarus/memory/conversations.json` و `facts.json` است. الگوهای امنیتی‌اش (quarantine `.broken`، نوشتن اتمیک tmp+rename) عیناً از `config.py` گرفته شده و docstring خطوط ۳۱–۳۵ همین را صریح می‌کند («The config.py contract, applied to memory»).

## ۳) وابستگی‌ها (import ها)

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `json` | stdlib (خط ۲) | `loads` در `_load_json` (خط ۴۰) و `dumps` در `_atomic_write` (خط ۵۷) |
| `threading` | stdlib (خط ۳) | `_LOCK = threading.Lock()` (خط ۱۲) و مدیریت آن در متدهای نوشتاری |
| `time` | stdlib (خط ۴) | `time.strftime("%Y-%m-%d %H:%M:%S")` برای timestamp پیام/فاکت (خطوط ۷۱، ۸۸) |
| `Path` | `pathlib` (خط ۵) | مسیر `~/.lazarus/memory` و دو فایل (خطوط ۲۲–۲۵) و عملیات `.with_suffix`/`.replace` |

import داخل تابع: ندارد.

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `_LOCK` | `threading.Lock` | قفل خام (خط ۱۲) | «یک قفل برای هر instance»: کامنت خطوط ۸–۱۱ — چون وب‌لایه به‌ازای هر فراخوانی `Memory()` تازه می‌سازد، قفل per-instance اجازهٔ read-modify-write هم‌زمان دو نخ روی یک فایل و گم‌شدن پیام را می‌داد؛ قفل ماژولی همه را درون یک پروسه سریالایز می‌کند |
| سقف پیام | int literal | `100` (خط ۷۴: `conversations[-100:]`) | نگه‌داشتن آخرین ۱۰۰ پیام؛ ثابت named نیست (لبهٔ بازبینی، بند ۷) |
| `limit=20` | پارامتر پیش‌فرض | (خط ۷۷) | سقف خواندن تاریخچه |

هیچ ثابت دیگری در سطح ماژول وجود ندارد؛ بقیهٔ مقادیر در صفات instance است (`base_dir`، `conversations_file`، `facts_file`).

## ۵) کلاس‌ها و توابع

### کلاس `Memory` (خطوط ۱۵–۱۰۷)

docstring کلاس (خطوط ۱۶–۱۹): `Persistent memory - stores conversations and facts. Like hard drive in a computer.`

**صفات instance:**

| صفت | نوع | خط | نقش |
|---|---|---|---|
| `base_dir` | Path | ۲۲ | `~/.lazarus/memory`؛ در سازنده با `mkdir(parents=True, exist_ok=True)` ساخته می‌شود (خط ۲۳ — IO در سازنده) |
| `conversations_file` | Path | ۲۴ | `base_dir / "conversations.json"` |
| `facts_file` | Path | ۲۵ | `base_dir / "facts.json"` |

**متدها به ترتیب تعریف:**

#### `_load_json(self, path, default)` (خطوط ۲۷–۴۷)
- docstring بلند (۲۸–۳۶): قرارداد config.py روی حافظه — فایلی که وسط نوشتن مُرد (یا بد ویرایش شد) نباید همهٔ خواندن‌های بعدی را ۵۰۰ کند و صفحهٔ چت تا حذف دستی فایل خراب بماند؛ بایت‌های خراب بکاپ `.broken` می‌گیرند، خواننده تازه شروع می‌کند و «transcript باقی‌مانده همان چیزی است که نوشتن بعدی نگه می‌دارد».
- گام‌ها: فایل نیست → `default` (۳۷–۳۸)؛ `json.loads(read_text)` (۴۰)؛ روی `OSError/ValueError` → بکاپ با پسوند `.broken` (خط ۴۲: `with_suffix(path.suffix + ".broken")`)، خطای نوشتن بکاپ با `pass` بلعیده می‌شود (۴۵–۴۶) و `default` برگردانده می‌شود.
- raises: هیچ (همهٔ خطاهای مسیر بلعیده شده‌اند).

#### `_load_conversations(self)` (خطوط ۴۹–۵۱)
`_load_json(conversations_file, [])`؛ اگر نتیجه list نبود → `[]` (دفاع از نوع).

#### `_atomic_write(self, path, data)` (خطوط ۵۳–۵۸)
- docstring (۵۴–۵۵): نوشتن با tmp+rename تا کرش وسط نوشتن هیچ‌وقت JSON نیمه‌بندها نگذارد — «همان الگوی config.py».
- گام‌ها: `tmp = path.with_suffix(path.suffix + ".tmp")`؛ نوشتن `json.dumps(indent=2, ensure_ascii=False)`؛ `tmp.replace(path)`.
- عوارض: IO؛ بدون chmod (برخلاف config که 0600 می‌گذارد — بند ۷).

#### `_load_facts(self)` (خطوط ۶۰–۶۲)
`_load_json(facts_file, {})`؛ اگر dict نبود → `{}`.

#### `save_message(self, role, content)` (خطوط ۶۴–۷۵)
- docstring: `Save a message to conversation history`
- گام‌ها (همه زیر `with _LOCK`): load لیست؛ append dict `{"role", "content", "time"}` (۷۱: timestamp رشته‌ای)؛ برش `[-100:]` (کامنت خط ۷۳: `Keep last 100 messages`)؛ `_atomic_write`.
- عوارض: IO با قفل؛ هر پیام یک بازنویسی کامل فایل.

#### `get_history(self, limit=20)` (خطوط ۷۷–۸۲)
- docstring: `Get recent conversation history`
- گام‌ها: `_load_conversations` (بدون قفل — خواندن)؛ comprehension که فقط `{"role","content"}` برمی‌گرداند و عضوهای بدون کلید یا غیر-dict را رد می‌کند (فیلتر خط ۸۲).
- خروجی: لیست تا `limit` پیام آخر، بدون timestamp.

#### `save_fact(self, key, value)` (خطوط ۸۴–۸۹)
- docstring: `Save a fact (like user preferences)`
- زیر قفل: load dict؛ `facts[key] = {"value": value, "time": ...}`؛ atomic write.

#### `get_fact(self, key)` (خطوط ۹۱–۹۶)
- docstring: `Get a saved fact`
- بدون قفل؛ اگر کلید هست → `facts[key]["value"]`؛ وگرنه `None`.
- لبه: اگر مقدارِ ذخیره‌شده dictِ مورد انتظار نباشد (فایل دستی ویرایش شده)، `facts[key]["value"]` می‌تواند `TypeError/KeyError` بدهد — در این فایل handle نشده (بند ۷).

#### `get_all_facts(self)` (خطوط ۹۸–۱۰۱)
- docstring: `Get all saved facts`
- بدون قفل؛ dict-comprehension `{k: v["value"] for ...}` — همان ریسک شکل‌غلط عضو.

#### `clear(self)` (خطوط ۱۰۳–۱۰۷)
- docstring: `Clear all memory`
- زیر قفل: `conversations.json = []` و `facts.json = {}` با atomic write (فایل‌ها خالی می‌شوند ولی حذف نمی‌شوند).

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱ | docstring ماژول | نقش: حافظهٔ پایدار گفتگو و دانش |
| ۲–۵ | importهای stdlib | JSON/threading/time/Path |
| ۷–۱۲ | کامنت + `_LOCK` | توجیه قفل ماژولی (anti-race با instanceهای per-request) |
| ۱۵–۲۵ | کلاس + سازنده | مسیرها و ساخت پوشهٔ memory |
| ۲۷–۴۷ | `_load_json` | قرارداد quarantine `.broken` |
| ۴۹–۵۱ | `_load_conversations` | خواندن دفاع‌شدهٔ لیست |
| ۵۳–۵۸ | `_atomic_write` | نوشتن اتمیک tmp+rename |
| ۶۰–۶۲ | `_load_facts` | خواندن دفاع‌شدهٔ dict |
| ۶۴–۷۵ | `save_message` | append + trim ۱۰۰ + atomic، زیر قفل |
| ۷۷–۸۲ | `get_history` | آخرین N پیام فقط role/content |
| ۸۴–۸۹ | `save_fact` | ذخیرهٔ فاکت با timestamp، زیر قفل |
| ۹۱–۹۶ | `get_fact` | خواندن تک‌فاکت با پیش‌فرض None |
| ۹۸–۱۰۱ | `get_all_facts` | همهٔ فاکت‌ها به‌صورت value خالص |
| ۱۰۳–۱۰۷ | `clear` | خالی‌سازی هر دو فایل، زیر قفل |

پوشش: خط ۱ تا ۱۰۷ کامل.

## ۷) بازبینی سخت‌گیرانه

- **خط ۷۴ — عدد جادویی ۱۰۰:** سقف پیام named constant نیست؛ تغییر سقف باید متن کد را ویرایش کند و تست‌ها به literal چسبیده‌اند (tests/test_memory.py). بدهی خوانایی.
- **خطوط ۷۹، ۹۳، ۱۰۰ — خواندن بدون قفل:** `get_history`/`get_fact`/`get_all_facts` خارج از `_LOCK` می‌خوانند. چون `_load_json` یک read_text اتمیک روی یک فایل که فقط با `replace` جابه‌جا می‌شود است، ریسک نیم‌خواندن عملاً صفر است (inode قدیمی کامل خوانده می‌شود)؛ این طراحی آگاهانه و سالم است — ولی هیچ کامنتی آن را توضیح نمی‌دهد و بازبین بعدی را گیج می‌کند.
- **خطوط ۹۵، ۱۰۱ — شکل‌غلط دادهٔ facts:** اگر `facts.json` دستی ویرایش شده و `facts[key]` dict با کلید `value` نباشد، `get_fact` با `KeyError`/`TypeError` می‌میرد؛ `_load_facts` فقط «سطح بالای dict بودن» را چک می‌کند. برای `get_history` همین دفاع در خط ۸۲ هست ولی برای facts نه — ناهم‌سطحی دفاع.
- **خط ۵۷ — نبود chmod:** برخلاف `config.py` (`save` خط ۱۷۵ chmod 0600)، فایل‌های حافظه با umask پیش‌فرض ساخته می‌شوند. محتوای مکالمه شخصی/حساب است؛ روی سیستم‌های چندکاربره مجاز خواندنی می‌ماند. ریسک کم ولی ناسازگاری با قرارداد خودِ پروژه.
- **خطوط ۶۷/۸۷ — lost update بین-پردازه:** قفل فقط درون پروسه است (کامنت خودش می‌گوید «within this process»)؛ دو پروسهٔ وب (مثلاً دو worker) همچنان می‌توانند همدیگر را overwrite کنند. با تک‌پروسه بودن فعلی سالم، با مقیاس نقض.
- **خط ۷۱ — فرمت timestamp لوکال:** `time.strftime` بدون timezone؛ تاریخچه بین مناطق/ساعت تابستانی نامرتب می‌شود. تأثیر کاربردی کم (فقط نمایش).
- **نام «memory» و جداسازی کاربر:** حافظهٔ global در home؛ بدون جداسازی کاربر/پروژه (سند deep-analysis خط ۱۶۷ هم همین را ثبت کرده). فعلاً تک‌کاربره است.
- **TODO/FIXME:** یافت نشد.

### به‌روزرسانی بازبینی — بسته‌شدن CORE-PERSIST-001 (PR #21)

یافتهٔ «خط ۵۷ — نبود chmod» بالا همان **CORE-PERSIST-001 (P0)** دفتر ممیزی مستقل است — بازتولید رسمی: `0755 ~/.lazarus/memory` و دو فایل `0644` زیر umask 022 (docs/audit/subreports/01-core-persistence.md). بسته شد با **PR #21** (`agent/sec/core-persist-001`، کامیت a2f4111) و آزمون رگرسیون `tests/test_memory_permissions.py` (سه سناریو: حالت تازه زیر umask 022، مهاجرت چیدمان قدیمی 0755/0644 در startup، مجوز `.broken`). تغییرات ساختاری برای بازبینی بعدی:

- ثابت‌های تازهٔ ماژول: `_PRIVATE_DIR_MODE = 0o700`، `_PRIVATE_FILE_MODE = 0o600`؛ به‌علاوه `log = logging.getLogger(__name__)`.
- `__init__` (خطوط ۳۳–۴۵): `mkdir(mode=0o700)` + chmod صریح دایرکتوری (چون mode مربوط به mkdir زیر umask ماسک می‌شود) + مهاجرت startup هر `*.json*` موجود به 0600؛ کمکی جدید `_enforce_private_mode` (بدون اثر روی non-POSIX).
- نوشتن: `_atomic_write` قبلی (temp ثابت با `write_text`) حذف شد؛ جایش `_private_write_text` — temp یکتای `mkstemp` در همان دایرکتوری، متولد 0600 مستقل از umask، سپس `os.replace`؛ مقصد mode را به ارث می‌برد، پس فایل خصوصی هرگز حتی موقتی world-readable نیست. `.broken` هم از همین مسیر می‌گذرد.
- فایل از ۱۰۷ به ۱۶۰ خط رسید؛ دروازه‌ها هنگام PR: pytest ۵۳۸ pass + 1 xpassed (XPASS شناخته‌شدهٔ TDC-01، مالک QA) و runner آفلاین ۲۲۱/۲۲۱ با صفر کال API.

## ۸) اتصال‌ها

- **چه چیزی آن را import/فراخوانی می‌کند (Grep):** `src/lazarus/core/__init__.py` (خط ۳، re-export)؛ `src/lazarus/web/app.py` (تولید `Memory()` برای تاریخچهٔ چت و مسیر پاک‌سازی)؛ `src/lazarus/engine/proposal_runner.py` (جمع‌آوری شرح/تاریخچه در CLI)؛ `tests/test_memory.py` (۴۴ خط، تست‌های round-trip/سقف/clear). مصرف غیرمستقیم: قالب‌های چت از طریق `/api/chat-history`.
- **این فایل چه چیزی را فراخوانی می‌کند:** فقط stdlib؛ به هیچ ماژول دیگر لازاروس ارجاع ندارد (فقط الگویش از config.py گرفته شده — رابطهٔ متنی نه import).

---

## به‌روزرسانی STATE — CORE-PERSIST-002: قفل بین‌پردازه‌ای و temp یکتا (2026-10-16)

> نویسنده: عامل STATE · PR: agent/state/cp002-atomic-lock

`_atomic_write` اکنون از `core/atomic.py:atomic_write_text` می‌گذرد (temp یکتای 0600 با mkstemp + os.replace — نام ثابت `conversations.json.tmp` حذف شد) و `save_message`/`save_fact`/`clear` کل read-modify-write را زیر `FileLock` فایل-محور (`<file>.lock` + fcntl.flock) نگه می‌دارند — به‌علاوهٔ `_LOCK` قدیمی همین پردازه. اثر پروب ممیزی: دو پردازهٔ هم‌زمان دیگر نه FileNotFoundError می‌گیرند و نه پیام دیگری را گم می‌کنند (آزمون چندپردازه‌ای واقعی با rendezvous در tests/test_atomic_persistence.py). پروندهٔ نهایی از بدو تولید 0600 است (سمت SEC/CORE-PERSIST-001: مهاجرت فایل‌های موجود و mode دایرکتوری هنوز مالک جدا دارد).
## به‌روزرسانی STATE — CORE-PERSIST-004: گیت رکورد facts (2026-10-16)

> نویسنده: عامل STATE · PR: agent/state/cp004-schema-gates

`_load_facts()` فقط رکوردهای خوش‌فرم را برمی‌گرداند (`isinstance(v, dict) and "value" in v`) — `{"bad": "not-a-record"}` دیگر `get_all_facts` را با TypeError نمی‌کشد؛ رکوردهای بد حذف و رکوردهای خوب نگه داشته می‌شوند و save_fact بعدی مجموعهٔ پاک‌شده را persist می‌کند. ریشهٔ غیر-dict → `{}`. گت‌های `get_fact`/`get_all_facts` دیگر index ناامن ندارند.
