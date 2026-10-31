# مستند کامل فایل `src/lazarus/__main__.py`
> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر نسبی | `src/lazarus/__main__.py` |
| تعداد خطوط واقعی | ۹۲ خط (+ سطر پایانی) |
| نوع فایل | Python — نقطهٔ ورود CLI |
| جایگاه در پکیج | مقصد console-script `lazarus` (pyproject.toml خط ۲۳: `lazarus = "lazarus.__main__:main"`) و هدف `python -m lazarus` |
| نقش یک‌خطی | پارس آرگومان‌ها، آماده‌سازی Config، راه‌اندازی دو سرور (ادمین Flask + output جدا-مبدأ)، چاپ بنر/اعتبارنامهٔ اولین اجرا و اجرای سرویس ادمین با گیتِ امنیتیِ دیباگر |

## ۲) جایگاه در معماری

این فایل دروازهٔ ورود کاربر به محصول است: بعد از `pip install lazarus-cms`، دستور `lazarus` همین `main()` را اجرا می‌کند. جریانش: Config ← تشخیص first-run ← `create_app()` (ادمین) ← `start_output_app()` (سرور جدا-مبدأ برای محتوای تولیدی — اجرای T1.2) ← بنر + چاپ رمز یک‌بارمصرف ← `app.run()`. در پایپ‌لاین chat→…→website خودش هیچ منطق پایپ‌لاینی ندارد؛ فقط زیرساخت دو سرور را بالا می‌آورد و `OUTPUT_URL` را در app-config می‌گذارد تا templateها و iframe پیش‌نمایش چت از آن استفاده کنند. هر چیزی که صدا می‌زند (create_app/start_output_app) مالکیت `web/app.py` است و Config مالکیت `core/config.py`. این فایل همچنین صاحب یک تصمیم امنیتی مستقل است: `_debug_allowed` اجازهٔ دیباگر Werkzeug را فقط روی loopback می‌دهد.

## ۳) وابستگی‌ها

| واردشده | از کجا | برای چه |
|---|---|---|
| `argparse` | stdlib | پارس `--host`/`--port`/`--version` |
| `os` | stdlib | خواندن `os.environ.get("LAZARUS_DEBUG")` (خط ۸۳) |
| `__version__` | `.` (خود بسته، خط ۵: `from . import __version__`) | `--version`، بنر، پیام‌ها |
| `Config` | `lazarus.core.config` (خط ۳۰، داخل `main()` — import تأخیری) | پیکربندی، `is_first_run`، `generated_password`، `username`، `save()` |
| `create_app`، `start_output_app` | `lazarus.web.app` (خط ۳۱، داخل `main()` — import تأخیری) | ساخت اپ ادمین و بالا آوردن سرور output |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار | نقش |
|---|---|---|---|
| docstring (خط ۱) | str | `"Lazarus - AI-Powered CMS entry point."` | هویت ماژول |
| پیش‌فرض `--host` | str | `"127.0.0.1"` (خط ۲۳–۲۴) | bind امن پیش‌فرض؛ help صریحاً «use 0.0.0.0 to expose» |
| پیش‌فرض `--port` | int | `5000` (خط ۲۵) | پورت ادمین |
| tuple هاست‌های loopback | tuple[str] | `("127.0.0.1", "localhost", "::1")` (خط ۱۸) | سفید-لیست دیباگر |
| پورت‌های سرچ output | رشتهٔ پیام | `5200–5299` (خط ۷۰–۷۱ — فقط در متن پیام؛ منطق واقعی در `start_output_app`) | گزارش شکست پورت |
| متغیر env `LAZARUS_DEBUG` | str→بولین | `"1"` فعال (خط ۸۳) | درخواست دیباگر Werkzeug |
| `OUTPUT_URL` (کلید config) | str \| None | مقدار بازگشتی `start_output_app` (خط ۴۵) | نشانی سرور محتوای تولیدی برای templateها |

## ۵) کلاس‌ها و توابع

### `_debug_allowed(host: str, debug: bool) -> bool` — خطوط ۸–۱۸
- **ورودی:** `host` (رشتهٔ bind)، `debug` (درخواست دیباگر).
- **خروجی:** بولین — آیا Werkzeug debugger مجاز به اجراست.
- **raises:** هیچ.
- **منطق:** (۱) اگر `debug` نادرست ← False (خط ۱۶–۱۷). (۲) وگرنه فقط اگر `host` عضو `("127.0.0.1", "localhost", "::1")` باشد True (خط ۱۸). docstring صریح است: دیباگر «حفرهٔ اجرای کد از راه دور است؛ هرکس به پورت برسد می‌تواند پایتون در این پروسه اجرا کند؛ روی loopback یعنی ماشین خودِ توسعه‌دهنده — تنها جایی که فلگ برای آن معنا دارد. هر جای دیگر فلگ رد می‌شود نه اطاعت».
- **عوارض جانبی:** هیچ — تابع خالص.

### `main() -> None` — خطوط ۲۱–۸۸
- **ورودی:** argv سیستم (argparse: `--host` پیش‌فرض 127.0.0.1؛ `--port` int پیش‌فرض 5000؛ `--version` که `lazarus-cms {__version__}` را چاپ و خارج می‌شود — خطوط ۲۶–۲۷).
- **خروجی:** بازگشت بعد از خروجی سرویس (Ctrl+C)؛ raises در صورت خطای bind (Flask) — دستگیرهٔ خاصی ندارد.
- **منطق گام‌به‌گام:**
  1. **خط ۲۲–۲۸:** ساخت parser با `prog="lazarus"` و پارس args.
  2. **خط ۳۰–۳۱:** importهای تأخیری `Config`، `create_app`، `start_output_app` (بعد از پارس — تا `--version` سبک بماند).
  3. **خط ۳۳–۳۶:** `config = Config()`؛ `is_first = config.data.get("is_first_run", False)`؛ `generated_password = getattr(config, "generated_password", None)`؛ `config.save()` — نگاه‌داشتن state اولین‌اجرا پیش از هر چیز.
  4. **خط ۳۸:** `app = create_app()`.
  5. **خط ۳۹–۴۵ (کامنت T1.2/FD):** محتوای تولیدی مبدأ خودش را دارد: «اپ ادمین هرگز فایل output را سرو نمی‌کند تا صفحهٔ نوشته‌شدهٔ مدل نتواند هم‌مبدأ به API ادمین برسد. URL در `app.config` برای templateها. `admin_port` برای frame-ancestors در CSP خروجی (FD) تغذیه می‌شود: iframe پیش‌نمایش صفحهٔ چت تنها embedder مجاز است». سپس `output_url = start_output_app(config, host=args.host, admin_port=args.port)` و `app.config["OUTPUT_URL"] = output_url`.
  6. **خط ۴۷–۵۲:** بنر: جعبهٔ یونیکد `L A Z A R U S   v{__version__:<15}` (پدینگ عرض ۱۵) + `AI-Powered CMS`.
  7. **خط ۵۴–۶۲:** اگر `is_first and generated_password`: چاپ هشدار FIRST RUN، username از `config.data['username']` و رمز تولیدشده؛ سه پیام صریح: «این اعتبارنامه یک‌بار استفاده کن و خودت ست کن»، «این رمز فقط همین حالا نمایش داده می‌شود و هیچ‌جا ذخیره نمی‌شود».
  8. **خط ۶۴–۷۱:** `shown_host = "localhost"` اگر host ∈ {127.0.0.1, 0.0.0.0}؛ چاپ Site/Admin (`http://{shown_host}:{port}/admin`)؛ اگر `output_url` ← چاپ Output؛ وگرنه پیام هشدار «not running — no free port in 5200-5299; built sites are unreachable».
  9. **خط ۷۲–۷۴:** اگر first-run نیست: چاپ username و «Password: (hashed — use the one you set)».
  10. **خط ۷۵–۷۸:** اگر `args.host == "0.0.0.0"`: هشدار دوخطی «reachable from the network / anyone who can reach this port sees the login page».
  11. **خط ۸۰:** «💡 Press Ctrl+C to stop».
  12. **خط ۸۳–۸۷:** `debug = os.environ.get("LAZARUS_DEBUG") == "1"`؛ اگر debug ولی `_debug_allowed` رد کرد ← چاپ هشدار سه‌خطی «LAZARUS_DEBUG=1 is ignored: the debugger is refused on any host but loopback — it is a remote code execution hole.»
  13. **خط ۸۸:** `app.run(host=args.host, port=args.port, debug=_debug_allowed(args.host, debug))` — blocking تا Ctrl+C.
- **عوارض جانبی/IO:** خواندن/نوشتن config.json (در Config و save)، استارت یک سرور دوم در نخ جداگانه (start_output_app)، چاپ بنر/رمز روی stdout؛ **هشدار:** رمز generated فقط به stdout می‌رود و ذخیره نمی‌شود.
- **کال API خارجی:** هیچ؛ فقط سرورهای لوکال.

### بلوک `if __name__ == "__main__":` — خطوط ۹۱–۹۲
فراخوانی `main()` برای اجرای مستقیم `python -m lazarus`.

## ۶) پوشش ترتیبی فایل

| خطوط | چی هست | چرا |
|---|---|---|
| ۱ | docstring | هویت ماژول |
| ۲–۵ | importهای argparse/os/`__version__` | وابستگی‌های سبک سطح ماژول |
| ۸–۱۸ | `_debug_allowed` + docstring امنیتی | گیت دیباگر (ضد RCE) |
| ۲۱–۲۸ | سرآغاز `main` + argparse | قرارداد CLI |
| ۳۰–۳۶ | import تأخیری + Config + is_first/generated_password/save | آماده‌سازی state پیش از سرورها |
| ۳۸–۴۵ | create_app + کامنت T1.2/FD + start_output_app + OUTPUT_URL | معماری دو-مبدأ |
| ۴۷–۵۲ | بنر یونیکد | UX استارتاپ |
| ۵۴–۶۲ | بلوک first-run + چاپ اعتبارنامهٔ یک‌بارمصرف | onboarding ایمن |
| ۶۴–۷۴ | چاپ نشانی‌ها + شاخهٔ output_url + شاخهٔ !is_first | راهنمای پس از استارت |
| ۷۵–۸۱ | هشدار 0.0.0.0 + Ctrl+C | شفافیت شبکه/توقف |
| ۸۳–۸۸ | خواندن LAZARUS_DEBUG + هشدار رد دیباگر + `app.run` | گیت دیباگر و اجرا |
| ۹۱–۹۲ | `if __name__ == "__main__": main()` | اجرای `python -m lazarus` |

## ۷) بازبینی سخت‌گیرانه

- **رقابت خواندن/نوشتن Config هنگام استارت (خط ۳۳–۳۶):** `Config()` سپس `config.save()` بلافاصله — اگر دو پروسهٔ lazarus هم‌زمان روی یک دیتادیر بالا بیایند، آخرین save می‌برد؛ محدودیت مستند کد، نه باگ.
- **شکاف منطقی کوچک در `_debug_allowed` (خط ۱۸):** `"localhost"` به‌عنوان رشته پذیرفته می‌شود اما اگر کاربر `--host localhost` بدهد، Werkzeug همان رشته را bind می‌کند و عملاً loopback است — درست؛ با این حال IPv6 به‌صورت `[::1]` در متن URL چاپی نمایش داده نمی‌شود (فقط shown_host خام) — نکتهٔ UX جزئی، ریسک امنیتی ندارد.
- **گزارش شکست پورت output فقط در stdout (خط ۶۷–۷۱):** اگر هیچ پورتی در 5200–5299 آزاد نباشد، سرور ادمین بالا می‌آید ولی سایت‌های ساخته‌شده unreachable می‌مانند؛ کاربر فقط با خواندن ترمینال متوجه می‌شود — بدهی UX (مسیر دیگری از `create_app` این را در رابط نشان نمی‌دهد).
- **رمز first-run در stdout (خط ۵۹):** تعمدی و هشدار-دار («NOT saved anywhere»)؛ در محیط لاگ‌جمع‌کننده (systemd journal و امثال آن) رمز در لاگ می‌ماند — ریسک پذیرفته‌شدهٔ onboarding؛ نشانه‌گذاری برای بازبینی آینده.
- **هیچ تست واحد مستقیمی برای این فایل:** Grep نشان می‌دهد `__main__` فقط در pyproject و همین فایل است؛ پوشش رفتارش از طریق `tests/test_web.py` (create_app/start_output_app) و تست‌های نصب تمیز کارفرما انجام می‌شود — پوشش `_debug_allowed` به‌صورت مستقل صفر است.
- **TODO / کد مرده / ناسازگاری نسخه:** یافت نشد؛ `__version__` dynamic به pyproject وصل است (pyproject خط ۷–۹ و ۲۶).

### به‌روزرسانی بازبینی — بسته‌شدن WEBCLI-02 (PR #27)

یافتهٔ «مسیر شبکه‌ای HTTP و cookie بدون Secure» دفتر ممیزی (بازتولید رسمی: `cookie_secure=False` در login واقعی) با **PR #27** بسته شد. تغییرات این فایل:

- `_bind_gate(host, allow_insecure)` (خطوط ~۸–۲۰): هر bind خارج از loopback در boot رد می‌شود (exit 2) مگر با `--expose-insecure` برای همان اجرا؛ پیام رد، قرارداد پشتیبانی‌شده (loopback + TLS reverse proxy) را توضیح می‌دهد.
- پرچم تازهٔ `--expose-insecure` و متن راهنمای اصلاح‌شدهٔ `--host`؛ بنر `0.0.0.0` حالا صریح می‌گوید کوکی بدون `Secure` سفر می‌کند. فایل از ۹۳ به ۱۲۷ خط رسید.
- نیمهٔ دیگر فیکس (مهر `Secure` + HSTS روی https) در `web/app.py` است — سند همان فایل، بند ۱۶.
- مشاهدهٔ «هیچ تست واحد مستقیمی برای این فایل» بالا اکنون نادرست است: `tests/test_transport_security.py` ماتریس `_bind_gate` و رد شدن CLI را سرتاسری (exit 2) آزمون می‌کند.

## ۸) اتصال‌ها

**چه کسی این را می‌خواند/صدا می‌زند:** entry pointِ `lazarus` در pyproject.toml خط ۲۳؛ کاربر با `lazarus` یا `python -m lazarus`. هیچ تست پایتونی مستقیماً `main()` را صدا نمی‌زند (Grep در tests/: فقط ارجاع سندی).

**این چه چیزی را می‌خواند/صدا می‌زند:** `src/lazarus/__init__.py` (`__version__`)؛ `src/lazarus/core/config.py` (`Config`، `data['is_first_run']`، `data['username']`، `generated_password`، `save()`)؛ `src/lazarus/web/app.py` (`create_app`، `start_output_app` — و رشتهٔ `OUTPUT_URL` که templateهای `base.html`/`chat.html` از `config["OUTPUT_URL"]` می‌خوانند). متغیر محیطی `LAZARUS_DEBUG`.

## ۹) به‌روزرسانی — CLI-WIPE: زیرفرمان‌های اختیاری (PR #76، نسخه 5.17.0)

- ساخت parser از بدنهٔ `main()` جدا شد به `_build_parser() -> argparse.ArgumentParser` (خطوط ۳۶–۷۶)؛ پارس همچنان در `main()` (خط ۸۱) انجام می‌شود.
- `add_subparsers(dest="command")` **اختیاری** است: بدون زیرفرمان، `args.command is None` و رفتار تاریخی serve بدون تغییر اجرا می‌شود — هر فراخوانی قدیمی عیناً کار می‌کند.
- زیرفرمان `wipe` (نام‌های مستعار `purge`، `factory-reset`) با فلگ‌های `--yes/-y`، `--dry-run`، `--deep ROOTS...`، `--uninstall` تعریف شده (خطوط ۵۷–۷۵).
- dispatch پیش از هر import سنگین (خطوط ۸۳–۸۹): `from .core.wipe import run` — تعمدی، هیچ Flask/web لود نمی‌شود تا پاک‌سازی حتی با بستهٔ نیمه‌حذف/خراب کار کند؛ خروجی `run_wipe` با `SystemExit` برمی‌گردد.
- فایل از ۱۲۷ به ۱۶۸ خط رسید. پوشش: `tests/test_wipe.py` (پارس + dispatch واقعی) و سند `project-map/src/lazarus/core/wipe.py.md`.
