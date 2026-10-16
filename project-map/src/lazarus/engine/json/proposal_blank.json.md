# مستند کامل فایل `src/lazarus/engine/json/proposal_blank.json`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · تاریخ 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر کامل | `src/lazarus/engine/json/proposal_blank.json` |
| تعداد خطوط واقعی | ۹۳ خط (+ سطر خالی انتهایی = ۹۴ سطر نمایش) |
| نوع فایل | JSON — قالب (blank template) پراپوزال |
| جایگاه در پکیج | `src/lazarus/engine/json/`؛ با الگوی `engine/json/*_blank.json` در `[tool.setuptools.package-data]` pyproject (خط ۴۷) همراه wheel سفر می‌کند — «موتور این قالب‌های خالی را در runtime می‌خواند» |
| خلاصهٔ یک‌خطی | اسکلت ۵۸-پرسشی پراپوزال در ۱۲ بخش موضوعی؛ هر پاسخ یک آیتم با id/question/answer/sufficient/consistent/issues — نقطهٔ شروعِ هر `proposal.json` قبل از fill شدن |

## ۲) جایگاه در معماری

این فایل «ROM پرسش‌ها» مرحلهٔ ۲ پایپ‌لاین است: chat → **Proposal** → … `proposal_engine` (فراخوانی `blank_proposal`/خواندن همین قالب) ساختار را برمی‌دارد، پرامپت BRIEF/FILL را از همین سؤال‌ها می‌سازد و پاسخ‌های مدل را در فیلدهای `answer` می‌نویسد؛ سپس `confirmed/user_confirmed` پس از تأیید کاربر true می‌شود و `audit` گزارش گیت‌ها را می‌گیرد. برنامهٔ هر proposal.json ذخیره‌شده در `engine/` پروژه، عیناً همین شکل است با مقادیر پرشده — به همین دلیل تغییر این فایل (اضافه/حذف سؤال یا id) شکل مقایسه‌پذیری همهٔ proposalهای قدیمی را می‌شکند. مصرف‌کنندهٔ ثانویه: `apply_change` (بازنویسی پاسخ‌های متأثر با تغییر کاربر) و قالب `proposal.md`.

## ۳) وابستگی‌ها (import ها)

JSON قابل import نیست؛ وابستگی‌های مفهومی:

| وابستهٔ مفهومی | از کجا | دقیقاً برای چه |
|---|---|---|
| خوانندهٔ قالب | `src/lazarus/engine/proposal_engine.py` (تابع بارگذاری blank/paths.template) | نقطهٔ شروع ساخت proposal |
| سهمیهٔ wheel | `pyproject.toml` خط ۴۷ (`engine/json/*_blank.json`) | حمل قالب در بستهٔ نصب‌شده |
| مرز blank/runtime | `src/lazarus/engine/paths.py` (کامنت pyproject خطوط ۴۰–۴۲) | «proposal پرشده متعلق به یک پروژه است و به workspace نوشته می‌شود» |
| تست‌ها | `tests/test_fastmode_fc.py` و سایر تست‌های proposal | fixtureهای مبتنی بر شکل blank |
| sibling | `engine/json/*_blank.json` دیگر (blueprint_blank و program_blank) | قرارداد مشترک `*_blank.json` |

فایل‌هایی که به نام این فایل ارجاع متنی دارند: مسیر با `paths.template("proposal_blank.json")`-style ساخته می‌شود (در proposal_engine) — ارجاع رشته‌ای مستقیم، نه import.

## ۴) ثابت‌ها و متغیرهای سطح ماژول

(برای JSON: هر کلید با نوع و معنا — کلیدهای سطح بالا به ترتیب ظهور)

| کلید | نوع | مقدار/پیش‌فرض | معنا و اثر |
|---|---|---|---|
| `schema_version` | int | `2` (خط ۲) | نسخهٔ شِمای proposal؛ برای تشخیص قالب قدیمی در مهاجرت‌های آینده |
| `detected_language` | null | `null` (۳) | زبان شناسایی‌شدهٔ کاربر (پر می‌شود با intake، مثلاً "Persian") |
| `user_description` | null | `null` (۴) | متن خام توضیح کاربر |
| `project_brief` | null | `null` (۵) | brief binding خروجی مرحلهٔ BRIEF (تصمیم‌های تثبیت‌شده) |
| `confirmed` | bool | `false` (۶) | پرچم تأیید نهایی پراپوزال (بعد از yes کاربر) |
| `user_confirmed` | bool | `false` (۷) | پرچم تأیید کاربر (گیت انسانی؛ در برخی مسیرها از confirmed جدا استفاده می‌شود) |
| `audit` | null | `null` (۸) | گزارش AUDIT (۱۴ پاسخ تصمیم‌ساز + وضعیت) بعد از اجرا |
| `project_proposal` | dict | ۱۲ آرایه (۹–۹۲) | بدنهٔ ۵۸ پرسش؛ ساختار زیر |

**ساختار `project_proposal` — هر عضو آرایه یک آیتم با شکل ثابت:**

| فیلد آیتم | نوع | معنا |
|---|---|---|
| `id` | str | شناسهٔ پایدار پرسش (`ov1`، `fr2`، …) — مرجع گیت‌ها و apply_change |
| `question` | str | متن پرسش (همیشه انگلیسی؛ پاسخ به زبان کاربر) |
| `answer` | null | پاسخ مدل بعد از FILL |
| `sufficient` | null | حکم کفایت پاسخ (گیت) |
| `consistent` | null | حکم سازگاری با بقیهٔ پاسخ‌ها (گیت cross-check) |
| `issues` | [] | فهرست مشکل‌های ثبت‌شدهٔ همین پاسخ |

**۱۲ بخش موضوعی (به ترتیب، با تعداد و بازهٔ id):**

| خطوط | بخش | تعداد | idها | موضوع پرسش‌ها |
|---|---|---|---|---|
| ۱۰–۱۵ | `overview` | ۵ | ov1–ov5 | نام پروژه، مسئله، مخاطب هدف، هدف اصلی، تمایز |
| ۱۷–۲۳ | `functional_requirements` | ۶ | fr1–fr6 | فیچرها، کارکرد کاربر، دادهٔ ذخیره‌شدنی، عمل رول‌ها، workflowها، رفتار خطا |
| ۲۵–۳۱ | `non_functional_requirements` | ۶ | nfr1–nfr6 | سرعت، همروندی کاربر، سطح امنیت، موبایل، مرورگرها، uptime |
| ۳۳–۳۹ | `user_interface` | ۶ | ui1–ui6 | صفحات، تم رنگی، زبان UI، dark/light، چیدمان، نمونهٔ مرجع |
| ۴۱–۴۷ | `technology_stack` | ۶ | ts1–ts6 | زبان، فریم‌ورک، دیتابیس، هاست، APIهای خارجی، نوع اپ (وب/موبایل/دسکتاپ) |
| ۴۹–۵۳ | `data_model` | ۴ | dm1–dm4 | entityها، فیلدها، روابط، قواعد اعتبارسنجی |
| ۵۵–۵۹ | `security` | ۴ | sec1–sec4 | نوع احراز هویت، مجوز رول‌ها، رمزنگاری، انطباق (GDPR/HIPAA) |
| ۶۱–۶۶ | `content_and_design` | ۵ | cd1–cd5 | متن صفحات، تصاویر/لوگو، فونت، آیکن، انیمیشن |
| ۶۸–۷۲ | `deployment` | ۴ | dep1–dep4 | مکان deploy، شیوهٔ آپدیت، نگهدارنده، طول عمر |
| ۷۴–۷۸ | `timeline_and_budget` | ۴ | tb1–tb4 | ددلاین، بودجه، milestoneها، اولویت فیچرها |
| ۸۰–۸۴ | `references` | ۴ | ref1–ref4 | پروژه‌های مشابه، mockup، wireframe، کدبیس موجود |
| ۸۶–۹۰ | `constraints` | ۴ | con1–con4 | محدودیت فنی، فرض‌ها، ریسک‌های شناخته، خارج از scope |

مجموع: ۵×۵ + ۶+۶+۶+۶+۶+۴+۴+۵+۴+۴+۴+۴ = ۵۸ پرسش. هیچ کامنت/کلید اضافه‌ای در فایل نیست؛ به‌جز مقادیر null/false و آرایهٔ خالی، هیچ دادهٔ واقعی ندارد (عمداً).

## ۵) کلاس‌ها و توابع

مربوط نیست (دادهٔ استاتیک است). «رفتار» آن در مصرف‌کنندگان تعریف می‌شود: هر `answer` null تا فاز FILL، هر `sufficient/consistent` null تا فاز GATE/AUDIT، و `issues` تا REPAIR خالی می‌ماند — این file طرح فیلدهای خروجی همان فازهاست.

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۸ | سربرگ + ۷ کلید متا | نسخهٔ شِما، زبان، توضیح، brief، دو پرچم تأیید، audit |
| ۹–۱۵ | `overview` (ov1–ov5) | هویت و هدف پروژه |
| ۱۶–۲۴ | `functional_requirements` (fr1–fr6) | قرارداد کارکردی (شامل «چه می‌شود وقتی خطا رخ دهد» fr6) |
| ۲۵–۳۲ | `non_functional_requirements` (nfr1–nfr6) | کیفیت عملیاتی |
| ۳۳–۴۰ | `user_interface` (ui1–ui6) | شکل بصری (شامل dark/light و مرجع) |
| ۴۱–۴۸ | `technology_stack` (ts1–ts6) | تصمیم‌های فناوری (که با profile bind می‌شوند) |
| ۴۹–۵۴ | `data_model` (dm1–dm4) | موجودیت‌ها/روابط |
| ۵۵–۶۰ | `security` (sec1–sec4) | auth/مجوز/رمزنگاری/انطباق |
| ۶۱–۶۷ | `content_and_design` (cd1–cd5) | محتوا و هویت بصری |
| ۶۸–۷۳ | `deployment` (dep1–dep4) | استقرار و نگهداری |
| ۷۴–۷۹ | `timeline_and_budget` (tb1–tb4) | زمان/پول/اولویت |
| ۸۰–۸۵ | `references` (ref1–ref4) | مراجع خارجی |
| ۸۶–۹۱ | `constraints` (con1–con4) | محدودیت‌ها و scope |
| ۹۲–۹۳ | بستن `project_proposal` و ریشه | پایان سند |

پوشش: خط ۱ تا ۹۳ کامل — هیچ بخشی حذف نشده است.

## ۷) بازبینی سخت‌گیرانه

- **دو پرچم تأیید موازی (خطوط ۶–۷):** `confirmed` و `user_confirmed` هر دو false پیش‌فرض‌اند؛ معنای تفکیک‌شان در این فایل مستند نشده و فقط از مصرف‌کننده (proposal_engine/session) قابل فهم است — سوراخ سند‌سازی شِما؛ اگر یکی deprecate شود، blank هم باید به‌روز شود وگرنه قالب دو حقیقت موازی می‌سازد.
- **متن پرسش‌ها فقط انگلیسی:** برای کاربر فارسی/عربی، این پرسش‌ها هرگز مستقیم نمایش داده نمی‌شوند (مدل پاسخ‌ها را به زبان کاربر تولید می‌کند)؛ اما اگر روزی UI بخواهد پرسش خام را نشان دهد، ترجمه‌پذیری (i18n key به‌جای رشته) لازم می‌شود. ریسک آینده، تعارض فعلی نه.
- **idهای رشته‌ای ثابت:** apply_change و گیت‌ها به id (`ts3`، `dm1`) تکیه دارند؛ حذف/جابه‌جایی یک آیتم در این فایل = شکست مرجع‌ها در proposalهای ذخیره‌شده. نسخه‌بندی `schema_version=2` مکانیزم مهاجرت دارد ولی هیچ کدی نسخهٔ پایین‌تر را باز-نگاشت نمی‌کند (نقل از شکل فعلی؛ مصرف‌کننده چک می‌کند).
- **تقارن فیلدهای گیت (sufficient/consistent/issues) روی همهٔ ۵۸ آیتم:** برای آیتم‌های متا مثل «budget چیست» هم حکم سازگاری محاسبه می‌شود — طراحی ساده و یکنواخت؛ هزینه: فیلدهای خالی فراوان. بی‌ضرر.
- **نبود فیلد timestamp/تاریخچه:** پاسخ‌ها history ندارند؛ `apply_change` مقدار قبلی را overwrit می‌کند و «پیش از چه بود» فقط در سشن/لاگ می‌ماند. بدهی auditability خفیف.
- **TODO/FIXME/امنیت:** یافت نشد — فایل هیچ دادهٔ حساسی ندارد و ورودی کاربر را حمل نمی‌کند.

## ۸) اتصال‌ها

- **چه چیزی آن را مصرف می‌کند (Grep):** `src/lazarus/engine/proposal_engine.py` (بارگذاری blank با paths.template و ساخت proposal.json تازه)، `src/lazarus/engine/paths.py` (contract نام قالب)، `pyproject.toml` (الگوی `*_blank.json`)، `tests/test_fastmode_fc.py` و تست‌های proposal/repair (ساخت fixture از شکل blank)، و selftest موتور. قالب `.md` پروپوزال (proposal.md) هم از همین شکل می‌سازد.
- **این فایل به چه چیزی ارجاع می‌دهد:** هیچ‌جا — JSON کاملاً self-contained است؛ تنها وابستگی بیرونی، سازگاری idها با گیت‌های `proposal_engine` است.
