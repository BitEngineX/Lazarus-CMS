# مستند کامل فایل `tests/test_wipe.py`
> افزودهٔ نگاشت — قفل رگرسیون CLI-WIPE · PR #76 · نسخه 5.17.0

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر نسبی | `tests/test_wipe.py` |
| تعداد خطوط | ۲۰۸ خط · ۱۲ پروب |
| نوع فایل | Python — قفل رفتاری دستور factory-reset |
| شناسهٔ قرارداد | CLI-WIPE |

## ۲) قرارداد قفل‌شده

«یک دستور، صفر ردپا»: `lazarus wipe` باید بتواند هر ردی از یک نصب را پاک کند تا نصبِ بعدی بکر شروع شود — کل `~/.lazarus` (config با secret_key/کلیدهای API/epoch، memory، output، engine، projects، guardها، هم‌خانواده‌های .lock/.broken/.tmp)، workspace خارج‌رفته با `LAZARUS_WORKSPACE`، و با `--deep` چهار نام آرتیفکت داخل خودِ سایت‌ها. مرگ کوکی‌های قدیمی مشتق‌شده قفل می‌شود: `Config()` پس از wipe باید first-run با `secret_key` تازه و `api.key` خالی باشد.

## ۳) فیکسچر و ایمنی آزمون

`fake_home` با `monkeypatch.setattr("pathlib.Path.home", ...)` یک home جعلی می‌سازد و همهٔ انواع state را می‌کارد (config.json با کلید `sk-secret`، `.broken`، `.lock`، guardها، memory، output/mysite، engine، projects) — **هیچ پروبی به `~/.lazarus` واقعی دست نمی‌زند**. تأیید تعاملی با پچ `builtins.input`، فرمان pip با پچ `wipe.subprocess.run` شبیه‌سازی می‌شود؛ تست dispatch با `sys.argv` جعلی و انتظار `SystemExit(0)`.

## ۴) فهرست پروب‌ها

| پروب | چه چیزی را می‌بندد |
|---|---|
| `test_unsafe_target_guard` | رد `/`، خودِ home، مسیر با `..`؛ پذیرش `.lazarus` واقعی |
| `test_dry_run_lists_plan_and_deletes_nothing` | خروجی dry-run پلن را نام می‌برد و هیچ حذفی نمی‌کند |
| `test_wipe_needs_explicit_confirmation` | بدون `--yes` و با پاسخ رد ← exit 1، بدون حذف |
| `test_wipe_accepts_typed_confirmation` | تایپ WIPE ← اجرا |
| `test_wipe_removes_every_trace` | بعد از wipe، `~/.lazarus` وجود ندارد |
| `test_reinstall_starts_virgin_and_old_cookies_die` | first-run تازه، secret_key متفاوت، api.key خالی |
| `test_wipe_also_kills_an_override_workspace` | `LAZARUS_WORKSPACE` بیرونی هم حذف می‌شود |
| `test_wipe_refuses_to_delete_the_world` | هدف `/` ← exit 2 + پیام refus، بدون هیچ حذف |
| `test_deep_sweeps_built_site_artifacts` | چهار نام آرتیفکت حذف، `backend/app.py`/`keep.txt`/`node_modules` می‌مانند |
| `test_uninstall_runs_pip_after_wiping` | دقیقاً `[sys.executable, -m, pip, uninstall, -y, lazarus-cms]` |
| `test_cli_parses_wipe_and_legacy_flags` | بدون زیرفرمان = مسیر serve؛ `--port` + `wipe --dry-run --deep a b` هم‌زمان |
| `test_cli_main_dispatches_to_wipe` | `main()` واقعی با argv جعلی به wipe می‌رود و exit 0 |

## ۵) نکتهٔ زیرساختی که این پرونده آشکار کرد

دو پروب subprocess دار (`test_transport_security`, `test_webcli09`)، فرزند را با `python -m lazarus` اجرا می‌کنند و نسخهٔ نصب‌شده در venv را می‌بینند، نه درخت کاری را (`pythonpath=src` فقط روی خود pytest اثر دارد). در اجرای این قفل، venv-release-test سه کپی کهنه (5.13.0–5.14.0 + دایرکتوری واقعی `lazarus/`) داشت که سایه می‌انداخت؛ با حذف کپی‌های کهنه و یک `.pth` به `src` حل شد (نصب editable). هر محیط گیت تازه باید همین قرارداد را رعایت کند: آنچه subprocess می‌بیند باید همان درختی باشد که pytest می‌بیند.
