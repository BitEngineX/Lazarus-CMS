# مستند کامل فایل `src/lazarus/engine/sandbox.py`

> تولیدشده در مأموریت تیم SEC — باز شدن MRT-03 · commit مبنا: main پس از PR #21/#23/#27/#32 · تاریخ 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر کامل | `src/lazarus/engine/sandbox.py` |
| تعداد خطوط واقعی | ۲۰۳ خط (wc -l) |
| نوع فایل | پایتون — هستهٔ اعمال محدودیت پروسه (sandbox enforcement core) |
| جایگاه در پکیج | `src/lazarus/engine/` — فقط stdlib (ctypes/resource/subprocess/dataclasses) |
| خلاصهٔ یک‌خطی | `SandboxPolicy` + `spawn()`: فرزندِ تولیدشده با env پاک‌سازی‌شدهٔ credential، (در لینوکسِ capable) user/mount/network namespace با egress deny-by-default، و rlimits CPU/حافظه/پروسه/فایل — با fail-closed وقتی ایزوله شبکه خواسته شده اما میزبان backend namespace ندارد |

docstring خط ۱: `"""Process confinement for generated code (MRT-03 core)."""`

## ۲) جایگاه در معماری

این فایل پاسخ فاز اول **MRT-03 (P0)** دفتر ممیزی مستقل است: امروز کد و installer و وابستگی تولیدی با دسترسی کامل کاربر میزبان اجرا می‌شود. این ماژول «قاعدهٔ اجرا» را تعریف و اعمال می‌کند، اما **وصل‌شدنش به چرخهٔ executor/toolchain عمداً اینجا نیست** — آن گام بلوک‌های مرز اجرای RUN را لمس می‌کند و طبق قرارداد پرامپت SEC فقط با ریویو RUN ادغام می‌شود. لایه‌های اعمال: (۱) بهداشت credential در env فرزند، (۲) namespace شبکه (egress پیش‌فرض بسته)، (۳) rlimits همیشه. مصرف‌کنندهٔ آینده: `modules/executor.py`، `modules/toolchain.py`، `modules/runtime.py`.

## ۳) وابستگی‌ها (import ها)

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `ctypes`، `ctypes.util` | stdlib | فراخوانی `unshare(2)` از libc با `use_errno` |
| `os` | stdlib | fork/probe، `getuid/getgid`، تشخیص پلتفرم |
| `resource` | stdlib | `setrlimit` برای CPU/AS/NPROC/FSIZE |
| `subprocess` | stdlib | `Popen` با `preexec_fn` و `start_new_session=True` (گروه پروسهٔ مستقل برای kill کامل درخت) |
| `sys` | stdlib | `sys.platform == "linux"` |
| `dataclass` | stdlib | policy فروزن |

import داخل تابع: ندارد.

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `CLONE_NEWNS` / `CLONE_NEWUSER` / `CLONE_NEWNET` | int | `0x00020000` / `0x10000000` / `0x40000000` | پرچم‌های unshare(2) از linux/sched.h |
| `_CRED_MARKERS` | tuple | key/token/secret/passwd/password/auth/credential/cookie/proxy | هر نام env که یکی از این‌ها را در خود دارد هرگز به فرزند نمی‌رسد — قبل از allowlist |
| `DEFAULT_ENV_KEEP` | tuple | PATH, LANG, LC_ALL, LC_CTYPE, TZ, SHELL, TERM | تنها متغیرهای عملیاتی که از env والد عبور می‌کنند |
| `_LIBC` / `_BACKEND` | None/init | cache | هندل libc و نتیجهٔ یک‌بارِ probe بک‌اند |
| `SandboxUnavailable` | استثنا | — | fail-closed: درخواست ایزوله شبکه روی میزبان بدون namespace |

## ۵) کلاس‌ها و توابع

| نام | خطوط | نقش |
|---|---|---|
| `SandboxPolicy` | ~۴۵–۵۳ | dataclass فروزن: `allow_network=False`، سقف CPU 600s، حافظه 2GiB، 64 پروسه، 256MiB فایل، `env_keep` |
| `_libc()` | ~۶۰–۶۴ | بارگذاری تنبل libc با use_errno |
| `_unshare(flags)` | ~۶۷–۶۹ | wrapper unshare(2)؛ خطا → OSError با errno واقعی |
| `backend()` | ~۸۷–۱۱۷ | probe یک‌بارِ توالی کامل (unshare + نوشتن uid_map/gid_map) در فرزند fork شده؛ «namespace» فقط اگر کل توالی موفق باشد — رانتیم‌هایی که unshare را می‌دهند ولی map را EPERM می‌کنند «rlimits» شمرده می‌شوند چون فرزند بی‌map فایل‌ها را nobody(65534) می‌سازد و build خراب می‌شود |
| `_map_root_to_self()` | ~۱۲۰–۱۳۲ | uid 0 داخل namespace = uid واقعی فراخوان (بدون دسترسی واقعی میزبان)؛ خطا → raise تا فرزندِ نیمه‌ایزوله هیچ‌وقت باقی نماند |
| `_preexec(policy)` | ~۱۳۵–۱۶۲ | در فرزند تک‌نخی پس از fork: ایزوله (فقط وقتی probe کامل را اثبات کرده) + rlimits (هرگز سقف hard میزبان را بالا نمی‌برد؛ میزبانِ سخت‌گیرتر برنده است) |
| `child_env(policy, base=None)` | ~۱۶۵–۱۸۲ | env تازه: حذف credential-shape قبل از allowlist، سپس فقط keep-list؛ `HOME/TMPDIR` به /tmp |
| `spawn(policy, argv, ...)` | ~۱۸۵–۲۰۳ | Popen با policy؛ `require_network_isolation=True` روی میزبان بدون namespace → `SandboxUnavailable` (هیچ فرزند محافظت‌نشده‌ای شروع نمی‌شود)؛ `start_new_session=True` |

## ۶) پوشش ترتیبی فایل

| بازه | محتوا |
|---|---|
| ۱–۳۱ | docstring معماری و مرز «wiring با ریویو RUN» |
| ۳۳–۵۶ | imports، پرچم‌ها، markers، keep-list، استثنا، policy |
| ۵۸–۸۴ | cache و unshare wrapper |
| ۸۶–۱۳۲ | probe بک‌اند و map کاربر |
| ۱۳۴–۱۶۲ | preexec: ایزوله + rlimits |
| ۱۶۴–۱۸۲ | child_env |
| ۱۸۴–۲۰۳ | spawn |

پوشش: فایل کامل.

## ۷) بازبینی سخت‌گیرانه

- **preexec_fn در پروسهٔ چندنخی:** Popen با preexec_fn در CPython هشدار می‌دهد و در برنامه‌های چندنخی ریسک deadlock دارد (مستند). جایگزین تولیدیِ مطمئن‌تر، دو-فاز fork یا `unshare` از داخل کد فرزند (برنامهٔ re-exec خودش) است — برای ریویو RUN هنگام wiring ثبت شد.
- **rlimit ناسازگار با node/pip سنگین:** پیش‌فرض 2GiB AS و 64 پروسه ممکن است برای buildهای واقعی تنگ باشد؛ tuning سیاست، تصمیم نقطهٔ wiring است نه این ماژول.
- **fs confinement کامل نیست:** این هسته fs پروژه را bind-mount/mask نمی‌کند (NEWNS برای جداسازی شبکه و آمادگی mount آینده است)؛ mount namespace کامل با mask کردن `.lazarus`، config و credentialها گام بعدی طراحی با RUN است.
- **probe یک‌بار در عمر پروسه کش می‌شود:** تغییر capability حین کار دیده نمی‌شود — قابل‌قبول (policy محیط ثابت فرض شده).
- **`test_rlimits` از `_preexec` خصوصی استفاده می‌کند:** عمدی — همان مسیر واقعی spawn؛ اگر قرارداد عوض شود تست می‌شکند (قفل رفتاری).
- **TODO/FIXME:** ندارد. کامنت «wiring … reviewed with RUN» عمداً در docstring و `spawn` تکرار شده تا مرز مالکیت گم نشود.

## ۸) اتصال‌ها

- **چه چیزی آن را import/فراخوانی می‌کند:** فقط `tests/test_sandbox.py` (۶ آزمون: scrub env، rlimits، namespace بدون route و با uid map، skip عادی-شبکه، fail-closed، کش probe). هیچ ماژول محصولی هنوز به آن وصل نیست — عمدی، تا wiring با ریویو RUN بیاید.
- **این فایل چه چیزی را فراخوانی می‌کند:** libc `unshare(2)`؛ stdlib. هیچ وابستگی به سایر ماژول‌های لازاروس.

## برش ۲ — wiring (PR #52، منتظر ریویو RUN)

لایهٔ اعمال به چرخهٔ ساخت وصل شد: `toolchain.run_command` — گلوگاه واحد همهٔ فرمان‌های venv/pip/npm/تست — هر فرزند را با `sandbox.child_env(policy)` + `sandbox.preexec_for(policy)` اجرا می‌کند. تفکیک policy: `INSTALL_POLICY` (شبکه مجاز برای pip/npm install؛ env scrub + rlimits)، `BUILD_POLICY` (پیش‌فرض سخت‌گیر: venv/npm build/pytest بدون egress — روی میزبان namespace یک netns تازه، روی میزبان rlimits فقط rlimits طبق تصمیم پروب برش ۱). `runtime` سه کلاس را رعایت می‌کند: pip install pytest ← INSTALL، pytest اجرا ← BUILD، و `SERVE_POLICY` (شبکه مجاز — smoke check پدر باید به listener loopback فرزند برسد). دسترسی تازهٔ هسته: `sandbox.preexec_for(policy)` (None روی پلتفرم بدون fork).
