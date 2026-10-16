# مستند کامل فایل `src/lazarus/engine/__init__.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · تاریخ 2026-10-16

## ۱) شناسنامه

| مورد | مقدار |
|---|---|
| مسیر نسبی | `src/lazarus/engine/__init__.py` |
| تعداد خطوط واقعی | ۴۶ (۴۵ خط کد/سند + سطر پایانی) |
| نوع فایل | Python — `__init__` پکیج `lazarus.engine` |
| جایگاه در پکیج | دروازهٔ ورودیِ ناحیهٔ engine؛ تنها نقطهٔ import عمومی برای مصرف‌کننده‌های بیرون از engine |
| خلاصهٔ یک‌خطی نقش | امضای پکیج: docstring معماری (چهار مرحله)، re-export سطحی از `lib` (پیکربندی/کلید/خطا) و `paths` (workspace) — با import تنبل عمدیِ زیرماژول‌ها |

## ۲) جایگاه در معماری

این فایل «فاساد سبک» ورودی پایپ‌لاین chat→Proposal→Blueprint→ISA→ASM→executor است: docstring آن معماری چهارمرحله‌ای را ثبت می‌کند — `intake` (چت → brief)، `proposal_engine` (brief → ~۵۸ پاسخ ساخت‌یافته)، `blueprint_engine` (پاسخ‌ها → مدل شیء با قرارداد متد)، `compiler_engine` (blueprint → برنامهٔ دستورات). دو تعهد معماری اینجا قفل شده: «فقط سه مرحلهٔ اول API صدا می‌زنند؛ `compiler_engine` قطعی و کاملاً آفلاین است — همان blueprint همیشه به خروجی بایت‌یکسان کامپایل می‌شود» و «Submodules lazily import می‌شوند... وب‌اپ با همان سرعت قبلی بالا می‌آید». صدا زنندهٔ اصلی: `web/app.py` (که `use_config(config)` را یک‌بار پیش از هر چیز صدا می‌زند)، `modules/session.py` و تست‌ها. مالکیت: Agent A (ناحیهٔ engine).

## ۳) وابستگی‌ها (import ها)

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `from __future__ import annotations` (خط ۲۵) | استاندارد پایتون | فعال‌سازی ارزیابی دیرهنگام حاشیه‌نویسی (بدون اثر runtime در این فایل چون حاشیه‌نویسی ندارد — همسو با بقیهٔ پکیج) |
| `AIError` | `.lib` | کلاس استثنای خطای API موتور — تنها نوع استثنای عمومی صادرشده از engine |
| `configure` | `.lib` | پیکربندی endpoint/کلید (شکل پایین‌دستی `use_config`) |
| `credentials` | `.lib` | دسترسی به اعتبارنامهٔ فعال (کلید/endpoint) |
| `describe_endpoint` | `.lib` | توصیف متنی endpoint فعلی (برای لاگ/UI) |
| `has_key` | `.lib` | چک وجود کلید بدون افشا |
| `use_config` | `.lib` | پیکربندی از `config` ادمین — قرارداد «قبل از هر چیز یک‌بار صدا بزن» |
| `set_workspace` | `.paths` | تعیین ریشهٔ workspace پروژهٔ فعال |
| `workspace` | `.paths` | خواندن ریشهٔ workspace جاری |

نکته: هیچ‌یک از چهار زیرماژول مرحله (`intake`، `proposal_engine`، `blueprint_engine`، `compiler_engine`) اینجا import نمی‌شوند — این غیبت عمدی است (خط ۲۱–۲۲).

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| docstring ماژول (خطوط ۱–۲۳) | رشتهٔ مستند | متن معماری چهارمرحله‌ای + قاعدهٔ آفلاین بودن کامپایلر + دستور `use_config` + توضیح lazy import | تنها «حافظهٔ معماری» سطح پکیج؛ سند تفسیر برای خوانندهٔ جدید |
| `__all__` (خطوط ۳۷–۴۶) | `list[str]` | `["AIError", "configure", "credentials", "describe_endpoint", "has_key", "use_config", "set_workspace", "workspace"]` | قرارداد سطح صادرات عمومی: دقیقاً ۸ نماد — هر import با `from lazarus.engine import *` به همین‌ها محدود است |

ثابت عددی/دیکشنری/فلگ سطح ماژول وجود ندارد — عمدی؛ همهٔ state پیکربندی در `lib` (سفیر پیکربندی) و `paths` (مسیرها) زندگی می‌کند.

## ۵) کلاس‌ها و توابع

این فایل هیچ کلاس/تابعی تعریف نمی‌کند؛ فقط ۸ نماد را re-export می‌کند (تعریف واقعی در `lib.py` و `paths.py` — سندهای جدا در project-map ناحیهٔ engine). برای وفاداری به قالب، نمادهای صادره با جایگاه تعریف واقعی‌شان:

| نماد (خط import) | تعریف واقعی در | نقش |
|---|---|---|
| `AIError` (۲۸) | `lib.py` | استثنای پایهٔ خطاهای AI/API |
| `configure` (۲۹) | `lib.py` | تنظیم endpoint/کلید به‌صورت مستقیم |
| `credentials` (۳۰) | `lib.py` | خواندن اعتبارنامهٔ فعال |
| `describe_endpoint` (۳۱) | `lib.py` | توصیف انسانی endpoint فعلی |
| `has_key` (۳۲) | `lib.py` | چک وجود کلید |
| `use_config` (۳۳) | `lib.py` | پیکربندی از آبجکت config ادمین (قرارداد CMS) |
| `set_workspace` (۳۵) | `paths.py` | ست‌کردن workspace فعال |
| `workspace` (۳۵) | `paths.py` | گرفتن workspace فعال |

## ۶) پوشش ترتیبی فایل (هیچ بازه‌ای جا نیفتد)

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۲۳ | docstring ماژول: نقشهٔ چهار مرحله، قاعدهٔ آفلاین کامپایلر، مثال `use_config`، توضیح lazy import | سند معماری درون‌کد؛ اولین چیزی که خوانندهٔ پکیج می‌بیند |
| ۲۴ | خط خالی | — |
| ۲۵ | `from __future__ import annotations` | هماهنگی سبک پکیج |
| ۲۶ | خط خالی | — |
| ۲۷–۳۴ | import ۶ نماد از `.lib` | صادرات API پیکربندی/کلید/خطا |
| ۳۵ | import ۲ نماد از `.paths` | صادرات API مسیر |
| ۳۶ | خط خالی | — |
| ۳۷–۴۶ | `__all__` با ۸ نام | قفل سطح صادرات عمومی |

## ۷) بازبینی سخت‌گیرانه

- **خط ۷ — عدد «~۵۸ structured answers»:» عدد ثابت‌شدهٔ مستندات؛ اگر proposal_engine در quick (خروجی JSON تک‌کالی 5.13.0) شکل دیگری برگرداند، این docstring از واقعیت فاصله می‌گیرد (در quick مسیر `proposal_engine.quick()` به‌جای جدول کامل ۵۸تایی خروجی فشرده می‌دهد). docstring سمت standard را توصیف می‌کند ولی این تمایز را نمی‌گوید. (بدهی اسنادی پس از Fast Mode)
- **خطوط ۴–۹ — چهار زیرماژول نام برده شده ولی نسل بعد (blueprint_stages/editor/test_runner/profiles) نه:** docstring معماری چرخهٔ ۱ را توصیف می‌کند؛ ماژول‌های بعدی (تست‌رانر، editor، profiles) در نقشهٔ دروازهٔ پکیج ظاهر نشده‌اند — طبیعی برای docstring اما «نقشهٔ پوشش» ناقص است. (کم‌اهمیت)
- **خط ۱۱–۱۳ — ادعای «byte-identical» بدون تست ارجاع در همین فایل:** تعهد در `compiler_engine` و تست‌های determinism (T7.5) پیاده شده؛ docstring فقط ادعا می‌کند. سازگار با سیستم، فقط اظهار بدون لینک.
- **خط ۱۵–۱۹ — مثال `use_config(config)` فقط در docstring:** هیچ self-check در import زمانی نیست (درست: نباید اثر جانبی import داشته باشد) — خطر فقط برای مصرف‌کنندهٔ بی‌احتیاط است که بدون `use_config` مرحله‌ای API-خور را صدا بزند؛ در آن صورت `lib` خطای کلید/endpoint می‌دهد (`AIError`). رفتار قابل قبول.
- **کد مرده / TODO / FIXME / ریسک امنیتی:** یافت نشد — فایل عمداً حداقلی است؛ `has_key` و `credentials` مرز افشای کلید را رعایت می‌کنند (چیزی لاگ/چاپ نمی‌شود در این لایه).

## ۸) اتصال‌ها

- **چه فایل‌هایی آن را import می‌کنند:** جست‌وجوی Grep برای `from lazarus.engine import` در `src/` و `tests/` — مصرف‌کنندگان اصلی: `src/lazarus/web/app.py` (use_config در startup)، `src/lazarus/modules/*` (session/toolchain/projects برای AIError/use_config/workspace)، `tests/*` (configure/credentials فیک). (نتایج دقیق نمونه: `modules/session.py`، `modules/projects.py`، `modules/toolchain.py`، `web/app.py`، `tests/conftest.py` و ده‌ها تست.)
- **این فایل چه چیزهایی را import می‌کند:** `.lib` (AIError/configure/credentials/describe_endpoint/has_key/use_config) و `.paths` (set_workspace/workspace) — و به‌صورت غیرمستقیم مفهومِ ۴ زیرماژول stage را معرفی می‌کند: `intake.py`، `proposal_engine.py`، `blueprint_engine.py` (+ `blueprint_stages.py` پس از تجزیه)، `compiler_engine.py`.
