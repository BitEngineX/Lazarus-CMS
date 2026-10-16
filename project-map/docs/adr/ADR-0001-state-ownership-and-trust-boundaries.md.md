# مستند کامل فایل `docs/adr/ADR-0001-state-ownership-and-trust-boundaries.md`

> افزوده‌شده در فاز M1 تیم گیت QA (ADR فاز ۰) · مبنای: main @ b76f28e+ · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `docs/adr/ADR-0001-state-ownership-and-trust-boundaries.md` |
| نوع فایل | Markdown — Architecture Decision Record (وضعیت: Proposed) |
| نقش یک‌خطی | سه تصمیم فاز ۰: مالکیت یکتای هر فایل state، `engine/paths.py` به‌عنوان تنها مرجع ساخت مسیر، و مرز اعتماد سه‌ناحیه‌ای (ادمین / سایت تولیدی / میزبان) |

## ۲) جایگاه در معماری

بدنهٔ تصمیم برای خانوادهٔ یافته‌هایی که همه «مرز» بودند: CORE-PERSIST-002/003 (نوشتن بی‌مالک و بی‌قفل)، PB-02/PB-05 (persist نتیجهٔ نامعتبر و quarantine)، EDT-PATH-002 + WEBCLI-06 (race symlink و سروِ بیرون ریشه)، MRT-03 (اجرای کد تولیدی بدون sandbox)، C1-2 (مرز اسکریپت سایت تولیدی با ادمین). بدون این ADR هر فیکس مرز را به شیوهٔ خودش حل می‌کند؛ با آن، بازبینی PR چک‌لیست مرزی دارد و E2E جریان ۳/۴ (`docs/qa/e2e-program.md`) همان تصمیم‌ها را رفتاری اثبات می‌کند. تصمیم‌گیران نهایی: تیم STATE، تیم RUN و یکپارچه‌ساز A؛ ردِ PR به‌دلیل نقض مرز (پس از پذیرش ADR) نهایی است.

## ۳) ساختار سند

| بخش | محتوا |
|---|---|
| زمینه | سه مرز غایب با ارجاع file:line دفتر یافته‌ها |
| تصمیم ۱ | جدول مالکیت یکتا: memory.py / config.py / projects.py / session.py / blueprint_store.py + قاعدهٔ «تغییر فقط از API مالک» |
| تصمیم ۲ | paths.py تنها مرجع مسیر + confinement بر descriptor (`openat`/`dir_fd`/`O_NOFOLLOW`) به‌جای preflight + canonicalizer یکتا |
| تصمیم ۳ | ناحیهٔ A (ادمین) / B (سایت تولیدی، CSP `connect-src 'none'`، بدون دسترسی به کوکی ادمین) / C (میزبان، فقط داخل sandbox) + قاعدهٔ دروازهٔ صریح بین نواحی |
| پیامدها | مثبت‌ها + هزینه‌ها + limitation صادقانه (sandbox کامل C وابسته به زیرساخت container است) |
| سازگاری و اثبات | جدول اثبات ایستا/پویا برای هر تصمیم + قاعدهٔ «نقض ADR = ADR جدید یا رد» |

## ۴) بازبینی سخت‌گیرانه و اتصال‌ها

- ADR عمداً implementation نمی‌دهد؛ اجرای هر تصمیم PR خودش را با تست رگرسیون و به‌روزرسانی project-map می‌آورد.
- ریسک ثبت‌شده: رفتار descriptor-safe در ویندوز محلی متفاوت است — fallback مستند لازم؛ پیش از اجرای تصمیم ۲ تأیید RUN.
- اتصال‌ها: `docs/audit/findings-ledger.md` (خوشه‌های جدول dedup)، `docs/qa/e2e-program.md` (اثبات پویا)، `docs/qa/error-codes.md` (کدهای LC-EXE-002 و LC-TLC-001 روی همین مرزها سوارند).
