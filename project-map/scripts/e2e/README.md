# مستند کامل فایل‌های `scripts/e2e/` — هارنس‌های چهار جریان E2E

> افزودهٔ تیم بیرونی ۴ — گیت · شاخهٔ `agent/qa/e2e-run1` · 2026-10-16 · قرارداد: `docs/qa/e2e-program.md` (PR #22) · گزارش نخستین اجرا: `docs/qa/e2e-run-1.md`

## ۱) شناسنامه

| فایل | نسخه | جریان | وضعیت run-1 |
|---|---|---|---|
| `scripts/e2e/flow3_multiprocess.py` | flow3/1.0 | ۳ — توپولوژی چندپردازه | ۴/۴ پروب، ۳/۳ اجرای پایدار |
| `scripts/e2e/flow4_quick_site_loop.py` | flow4/1.0 | ۴ — build/runtime (زیرمجموعهٔ quick) | ۴/۴ پروب، ۳/۳ اجرای پایدار |

جریان‌های ۱ (provider واقعی) و ۲ (TLS + مرورگر) در run-1 بلوکه‌اند (کلید موقت کارفرما / زیرساخت TLS+Playwright) — هارنس آن‌ها پس از رفع بلوکه اضافه می‌شود؛ «تأیید نصفه» عمداً تولید نشد.

## ۲) قراردادهای مشترک (هر دو فایل)

- **خارج از pytest:** هرگز در `pytest -q` اجرا نمی‌شوند (`testpaths=["tests"]`)؛ دروازهٔ سبز به اینترنت/کلید وابسته نمی‌شود.
- **آفلاین و بی‌کلید:** صفر فراخوانی provider؛ فقط پروسه/سوکت/دیسک واقعی روی loopback و tmp ایزوله (HOME مصنوعی برای فرزندها).
- **اندازه‌گذاری، نه داوری:** خروجی JSON با `signature` (`main@<sha>`، شاخه، تاریخ UTC) + `probes[].observed` + `verdict_note` که مشاهده را به ردیف دفتر یافته‌ها می‌چسباند. exit 0 فقط یعنی «هارنس کامل اجرا شد»؛ رفتار محصول همان است که JSON می‌گوید.
- **پاک‌سازی:** scratch با `--keep` نگه داشته می‌شود، وگرنه حذف؛ هیچ اثری در ریپو نمی‌گذارند.
- **وارونگی پس از فیکس:** هارنس ثابت می‌ماند، انتظار عوض می‌شود (صفر گم‌شده پس از CORE-PERSIST-002؛ 429 مشترک پس از WEBCLI-03/08).

## ۳) پروب‌های flow3

| شناسه | طرح | اتصال به دفتر |
|---|---|---|
| F3-A | دو پردازه × ۲۵ دور RMW هم‌زمان `Config` با HOME مشترک؛ شمارش استثنای tmp-race و آپدیت گم‌شده | CORE-PERSIST-002 (ردیف ۹) |
| F3-B | دو پردازه × ۲۵ `Memory.save_message` هم‌زمان | همان کلاس روی `conversations.json` |
| F3-C | دو instance واقعی ادمین (`python -m lazarus`) روی HOME مشترک؛ 429 روی A، تلاش تازه روی B؛ seed کانفیگ غیر first-run + CSRF از فرم login | WEBCLI-03/08 (ردیف‌های ۱۹/۲۶) |
| F3-D | دو فراخوان هم‌زمان `runtime.stop()` روی یک pidfile معتبر با قربانی واقعی | هم‌جوار MRT-05 (ردیف ۲۱) |

## ۴) پروب‌های flow4

| شناسه | طرح | اتصال |
|---|---|---|
| F4-A | رندر `quickbuild.render_site` از fixture blueprint واقعی → `toolchain.publish` → سرو `http.server` از artifact منتشرشده → پروب 200/محتوا | حلقهٔ quick تا سایت سرو‌شده |
| F4-B | `runtime.run_tests` بدون venv → ثبت no-op سبز | baseline پویای TDC-02 نیمهٔ quick (ردیف ۱۶) |
| F4-C | `runtime.import_check` روی backend با import مرده → fail-closed | گیت import مسیر quick |
| F4-D | دو بار سرو همان artifact با restart | شکل حداقلی MRT-10 |

## ۵) نکته‌های نگهداری

- مسیر import: هر دو اسکریپت `REPO_ROOT/src` را به `sys.path` می‌دهند تا با هر دو حالت نصب‌شده/درخت کار کنند؛ فرزندها با `HOME` مصنوعی و `PYTHONPATH` همان src اجرا می‌شوند.
- پورت‌ها همیشه `free_port()`؛ فرزندها در `start_new_session` و با `finally`/SIGTERM تمیز می‌شوند (الگوی تست‌های stop).
- هیچ secretای در هیچ خروجی نمی‌آید؛ seed credentials فقط برای HOME موقت probe و در همان tmp می‌مانند.
