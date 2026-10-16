# مستند کامل فایل `tests/test_runner_hygiene.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `tests/test_runner_hygiene.py` |
| تعداد خطوط واقعی | ۱۱۴ (خط ۱ تا ۱۱۴) |
| حجم | ۴۴۶۴ بایت |
| نوع فایل | Python — ماژول تست pytest، کاملاً آفلاین |
| جایگاه در پکیج | لایهٔ تست ناحیهٔ C (کامپایلر/builder)؛ کوچک‌ترین فایل مأموریت اما شش قرارداد «صداقت» را از چهار ماژول مختلف قفل می‌کند |
| نقش یک‌خطی | قفل‌کردن شش فیکس کوچک بهداشت builder/runner (T7.12، Issue #19): نام‌دارشدن خطای ماژول ناشناس (به‌جای StopIteration)، پیام بودجهٔ صفر، امتناع CLI از پروپوزال تأییدنشده، خروجی self-test بیرون از پکیج، تک‌منبع‌بودن فرمول سهم خط عربی، و برچسب AI-DEPENDENT روی نمرهٔ model-graded |

docstring (۱–۱۴) هر شش مورد را با خط آغازین می‌شمارد و تأکید می‌کند: «همه آفلاین؛ تست CLI هرگز به build_blueprint نمی‌رسد».

## ۲) جایگاه در معماری

این فایل در لایهٔ تست، سطحی نازک اما پهن از موتور را لمس می‌کند: توابع خصوصی ترمیم `blueprint_validate._rebuild`/`_apply_rebuild` (۳۷۹–۴۳۶) که از `bp` به‌عنوان surface contract دوباره‌صادر شده‌اند (blueprint_engine.py:90)، مسیر خطای بودجهٔ `build_blueprint` (blueprint_engine.py:271–۲۸۳)، گیت تأیید در CLI `blueprint_runner.main` (۱۵۶–۲۱۶)، ثابت `OUTPUT_DIR` و برچسب نمره در `test_runner` (۴۴ و ۱۵۹۷) و فرمول `_script_ratio` در `proposal_engine` (۲۰۶–۲۱۱). فراخوان‌شده‌ها: فقط pytest/CI؛ هیچ چیز از src/tests آن را import نمی‌کند. مالکیت مفهومی: قراردادهای «خطا باید نام‌دار و قابل‌شکار باشد»، «بودجهٔ خرج‌شده نباید به‌عنوان نبودِ context خوانده شود»، «هشداری که نادیده گرفته می‌شود تئاتر است» (کامنت blueprint_runner.py:211-212)، «scratch files نباید داخل پکیج نصب‌شده بنویسند»، «فرمول درift‌پذیر تک‌منبع است» و «نمرهٔ مدل‌محور باید بگوید مدل‌محور است». اجرا بدون شبکه و بدون کال AI است (build_blueprint در تست CLI استاب می‌شود؛ در تست بودجه با max_calls=0 قبل از اولین کال error می‌دهد).

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `json` | stdlib (خط ۱۵) | ساخت محتوای proposal.json در `_proposal_file` (۵۸) |
| `pytest` | pytest (خط ۱۷) | `pytest.raises` (۳۰، ۳۹، ۴۸، ۷۴) با `match=` |
| `blueprint_engine as bp` | `lazarus.engine` (خط ۱۹) | `bp.blank_blueprint` (۲۸، ۳۵، ۸۴)، `bp.AIError` (۳۰، ۴۸)، `bp._rebuild` (۳۱)، `bp._apply_rebuild` (۴۰)، `bp.build_blueprint` (۴۹) — همه re-export از blueprint_store/blueprint_validate/lib با برچسب «surface contract» |
| `blueprint_runner as runner` | `lazarus.engine` (خط ۲۰) | `runner.main` (۶۸) و `runner.build_blueprint` (monkeypatch در ۸۳) |
| `proposal_engine as pe` | `lazarus.engine` (خط ۲۱) | `pe._script_ratio` (۱۰۵–۱۰۷) |
| `test_runner as tr` | `lazarus.engine` (خط ۲۲) | `tr.OUTPUT_DIR` (۹۶) و `tr.__file__` (۱۰۲، ۱۱۳) برای بازرسی متنِ سورس |
| (درون‌تابعی) | `import lazarus.engine` (خط ۹۴) | `lazarus.engine.__path__[0]` برای یافتن دایرکتوری پکیج نصب‌شده (۹۵) |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| (متغیر ماژولی) | — | — | **هیچ** — هیچ انتسابی در سطح ماژول نیست؛ فایل فقط import، دو helper و هشت تابع تست دارد |

## ۵) کلاس‌ها و توابع

### ۵.۱ helperها

| نام (خط) | امضا | نقش |
|---|---|---|
| `_proposal_file` (۵۶–۶۳) | `(tmp_path, confirmed) -> str` | `proposal.json` را در tmp با `{"user_description": "a shop", "user_confirmed": confirmed, "confirmed": confirmed}` می‌نویسد و مسیر رشته‌ای برمی‌گرداند — هر دو کلید تأیید (قرارداد دوگانه‌ای که runner در ۱۲۷/۲۰۹ با `or` می‌خواند) |
| `_run_cli` (۶۶–۶۸) | `(monkeypatch, argv)` | `sys.argv = ["blueprint_runner", *argv]` سپس `runner.main()` — فراخوانی CLI درون‌پروسه‌ای بدون subprocess |

### ۵.۲ تست‌ها

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_rebuild_of_an_unknown_module_says_so` (۲۷) | مسیر ترمیمِ ماژولِ غایب باید نام‌دار error بدهد، نه StopIteration که از هر تور `except AIError` می‌گذرد | `data = bp.blank_blueprint()` (کامنت: preset معماری با `modules []`)؛ `pytest.raises(bp.AIError, match="unknown module")` دور `bp._rebuild(data, "api:ghost", "reasons")` | raise از نوع `bp.AIError` با متن شامل `unknown module` | `blueprint_validate.py:397-404`: شاخهٔ api به‌جای `next()` لخت با default None و `AIError(f"unknown module {rest}")` (۴۰۳) — «بگو چه چیزی شکست» |
| `test_apply_rebuild_of_an_unknown_module_is_a_usable_reply_failure` (۳۴) | مرحلهٔ apply همان خطا باید به‌عنوان شکستِ reply-غیرقابل‌استفاده شکار شود | همان `blank_blueprint`؛ `pytest.raises(KeyError, match="unknown module")` دور `bp._apply_rebuild(data, "api:ghost", {})` (کامنت ۳۷–۳۸: KeyError به تور unusable-reply در `_run_units` می‌افتد؛ StopIteration کاملاً می‌گریخت) | raise از نوع `KeyError` با `unknown module` | `blueprint_validate.py:426-431` با کامنت صریح «Lands in _run_units' unusable-reply net, not StopIteration» — دو نقطهٔ repair دو نوع خطا با یک پیام، هر دو قابل‌شکار |
| `test_a_spent_budget_does_not_read_as_a_missing_context` (۴۵) | بودجه‌ای که قبل از اولین کال خرج شده نباید «نبود context طراحی» خوانده شود | `msgs=[]`؛ `pytest.raises(bp.AIError, match="budget")` دور `bp.build_blueprint({}, path=str(tmp_path/"bp.json"), max_calls=0, progress=msgs.append)` | متن خطا شامل `budget`؛ `not any("keeps failing" in m for m in msgs)` | `blueprint_engine.py:275-280`: شاخهٔ `budget.exhausted` با پیام اختصاصی «budget of 0 calls was spent before the design context could be built - rerun to continue»؛ نه پیام عمومی «no design context» (۲۸۱) و نه «context keeps failing» (۲۵۲/۲۹۱) |
| `test_the_runner_refuses_an_unconfirmed_proposal` (۷۱) | CLI از پروپوزال تأییدنشده با SystemExit امتناع می‌کند | `_proposal_file(tmp_path, confirmed=False)`؛ `pytest.raises(SystemExit)` دور `_run_cli(monkeypatch, ["--proposal", proposal, "--out", str(tmp_path/"bp.json")])` | `"--yes-unconfirmed" in str(exc.value)` | `blueprint_runner.py:208-216`: گیتِ مسیر استاندارد با پیام راهنما — «هشداری که اجرا سپس نادیده می‌گرفت تئاتر بود؛ build دقیقاً مثل تأیید کاربر پیش می‌رفت» (۲۱۱–۲۱۲)؛ اکنون exit، نه هشدارِ بی‌اثر |
| `test_the_runner_builds_an_unconfirmed_proposal_only_when_asked` (۸۰) | همان پروپوزال فقط با فلگ صریح بیلد می‌شود | همان فایل؛ `runner.build_blueprint → lambda: bp.blank_blueprint()` (استاب)؛ `_run_cli(..., [..., "--yes-unconfirmed"])` بدون هیچ raise | (ضمنی) main() بدون استثنا تمام می‌شود — گیت با فلگ باز می‌شود و `build_blueprint` استاب صدا می‌خورد | مسیر پیروی از `--yes-unconfirmed` (۱۸۴–۱۸۷/۲۱۰)؛ docstring فایل: «تست CLI هرگز به build_blueprint واقعی نمی‌رسد» |
| `test_the_selftest_output_lives_outside_the_package` (۹۳) | خروجی scratch خودآزمون نباید داخل پکیج نصب‌شده باشد | `import lazarus.engine`؛ `package_dir = list(lazarus.engine.__path__)[0]`؛ مقایسه با `tr.OUTPUT_DIR` | `not tr.OUTPUT_DIR.startswith(package_dir)` با پیام «the self-test writes scratch files into the installed package» | `test_runner.py:44`: `OUTPUT_DIR = os.path.join(tempfile.gettempdir(), "lazarus_engine_test_output")` — مقصد پاک‌پشتیبان/scratch همیشه tempdir است، نه کنار ماژول‌ها |
| `test_the_script_share_formula_is_single_sourced` (۱۰۱) | فرمول سهم خط عربی یک‌جا می‌زید و دوباره تک‌منبع شد | `src = open(tr.__file__).read()`؛ سپس رفتار نسخهٔ بازمانده: `pe._script_ratio("سلام")`، `("hello")`، `("")` | `"def _script_share" not in src` («نسخهٔ drift-پرور برگشته»)؛ `== 1.0` برای فارسی؛ `== 0.0` برای لاتین و رشتهٔ خالی | تک‌منبع‌بودن در `proposal_engine.py:206-211` (پاک‌سازی marks با U+200F/U+200E در ۲۰۰، شمارش `\u0600–\u06ff` در ۲۰۸) و حذف نسخهٔ دوم (`_script_share`) از test_runner — هم count نقره‌ای و هم رفتار مقادیر مرزی |
| `test_the_score_check_admits_it_is_model_graded` (۱۱۲) | نمره‌ای که مدل می‌دهد باید برچسب بگوید مدل‌محور است | `src = open(tr.__file__).read()` | `"AI-DEPENDENT" in src` («نمرهٔ model-graded برچسبش را از دست نداده») | `test_runner.py:1597`: `record(f"S{number} quality score >= 90 (AI-DEPENDENT)")` — صداقت گزارش خودآزمون: نمرهٔ ۹۰+ از قضاوت مدل است |

### ۵.۳ جدول صفت‌ها

کلاسی در فایل نیست؛ جانشین/fixture هم ندارد — کم‌وابسته‌ترین فایل تست مأموریت (فقط `monkeypatch` و `tmp_path` استاندارد pytest).

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۱۴ | docstring ماژول | فهرست شش فیکس + قید آفلاین‌بودن |
| ۱۵ | `import json` | ساخت proposal.json |
| ۱۷ | `import pytest` | چهار `raises` |
| ۱۹–۲۲ | چهار import موتور | bp/runner/pe/tr — سطح حملهٔ شش‌گانه |
| ۲۵ | بنر ۱ | «StopIteration vs a named error» |
| ۲۷–۳۱ | تست `_rebuild` | AIError نام‌دار |
| ۳۴–۴۰ | تست `_apply_rebuild` | KeyError به تور usable-reply |
| ۴۳ | بنر ۲ | «the budget-zero message» |
| ۴۵–۵۱ | تست بودجهٔ صفر | پیام budget + نبود «keeps failing» |
| ۵۴ | بنر ۳ | «the runner refuses an unconfirmed proposal» |
| ۵۶–۶۳ | `_proposal_file` | سازندهٔ proposal با دو کلید تأیید |
| ۶۶–۶۸ | `_run_cli` | اجرای main با sys.argv قلابی |
| ۷۱–۷۷ | تست امتناع | SystemExit + متن راهنما |
| ۸۰–۸۸ | تست اجازهٔ صریح | استاب build + فلگ |
| ۹۱ | بنر ۴/۵ | «the harness's own hygiene» |
| ۹۳–۹۸ | تست مقصد OUTPUT_DIR | بیرونِ پکیج |
| ۱۰۱–۱۰۷ | تست تک‌منبعی فرمول | نبود `_script_share` + سه مقدار `_script_ratio` |
| ۱۱۰ | بنر ۶ | «the AI-DEPENDENT label» |
| ۱۱۲–۱۱۴ | تست برچسب | رشتهٔ AI-DEPENDENT در سورس |

پوشش ۱ تا ۱۱۴ بدون شکاف.

## ۷) بازبینی سخت‌گیرانه

1. **خطوط ۸۳–۸۴ (assert صفر در تست مثبت):** `test_the_runner_builds_an_unconfirmed_proposal_only_when_asked` هیچ assertی ندارد؛ اگر روزی main() فلگ را نادیده بگیرد اما به‌جای exit مسیر دیگری برود (مثلاً warning چاپ کند و ادامه دهد — دقیقاً باگ اصلی Issue #19 به شکل ملایم‌تر)، تست سبز می‌ماند چون build_blueprint استاب است و سقوطش فقط از exception می‌گذرد. قفلِ این تست «عدم-exception» است نه «فلگ اثرگذار»؛ یک `monkeypatch` شمارشی کافی می‌بود.
2. **خطوط ۱۰۲ و ۱۱۳ (`open` بدون بستن):** فایل سورس tr باز و بدون `with`/close رها می‌شود — روی CPython با refcount بسته می‌شود اما ResourceWarning می‌دهد و در پیاده‌سازی‌های دیگر نشت fd است؛ دو خط `with open(...)` ارزان بود.
3. **خط ۹۶ (`startswith` به‌عنوان معیار):** مقایسهٔ رشته‌ای بدون normalize؛ روی macOS اگر tempdir (`/var/folders/...` symlink به `/private/var/...`) و مسیر پکیج هر دو resolve نشده باشند، مقایسه همچنان نادرست-منطقی است (هرگز start نمی‌شود) — تست جهت امن را قفل می‌کند ولی شرط لبهٔ «پکیج داخل tempdir نصب شده» (سندباکس‌های عجیب CI) را false-negative می‌کند؛ عملاً نامحتمل.
4. **خط ۱۰۵–۱۰۷ (مقادیر مرزی ناقص):** رفتار `_script_ratio` فقط با سه case قفل شده؛ حالت ترکیبی (مثلاً «سلامhello» = 0.5) و_marks (U+200F که کد در ۲۰۰ پاک می‌کند) تست نشده‌اند — پاک‌سازیِ marks بی‌تست است.
5. **خط ۷۷ (کوپلینگ به متن پیام):** `"--yes-unconfirmed" in str(exc.value)` به واژه‌بندی پیام CLI گره است؛ عمدی اما شکننده به هر بازنویسیِ help.
6. **خط ۲۸ (تکیه بر preset):** کامنت «architecture preset: modules []» راستی‌آزمایی نمی‌شود که `blank_blueprint` واقعاً `architecture.modules` خالی دارد؛ اگر ساختار پیش‌فرض عوض شود (مثلاً modules با یک ماژول نمونه)، خطای تست عوض می‌شود و ممکن است مسیر دیگری از `_rebuild` را بزند — تست به قرارداد دو-لایه‌ای (blank + ترمیم) وابسته است.
7. TODO / ریسک امنیتی / کد مرده: **یافت نشد**.

## ۸) اتصال‌ها

**چه چیزهایی این فایل را مصرف می‌کنند؟** با Grep در `src/` و `tests/`: هیچ فایلی `test_runner_hygiene` را import یا ارجاع نمی‌کند؛ اجرا از طریق pytest/CI (ارجاع متنی در `prompts/agent-C.md` برای T2.3/خانوادهٔ Issue #19 فقط سند است).

**این فایل چه چیزهایی را مصرف می‌کند؟**
- `src/lazarus/engine/blueprint_validate.py` — `_rebuild` (۳۷۹–۴۱۲؛ پیام ۴۰۳) و `_apply_rebuild` (۴۱۶–۴۳۶؛ پیام ۴۳۱).
- `src/lazarus/engine/blueprint_engine.py` — `build_blueprint` (شاخهٔ بودجهٔ ۲۷۱–۲۸۳)، پیام‌های «keeps failing» (۲۵۲/۲۹۱)، و surface-contract re-exportها (۶۵–۹۰) که `bp._rebuild`/`bp._apply_rebuild`/`bp.AIError`/`bp.blank_blueprint` را می‌رسانند.
- `src/lazarus/engine/blueprint_store.py` — `blank_blueprint` (۷۱).
- `src/lazarus/engine/blueprint_runner.py` — `main` (۱۵۶+)، گیت تأیید (۲۰۸–۲۱۶؛ همتای quick در ۱۲۷–۱۳۲)، فلگ `--yes-unconfirmed` (۱۸۴–۱۸۷).
- `src/lazarus/engine/proposal_engine.py` — `_script_ratio` (۲۰۶–۲۱۱).
- `src/lazarus/engine/test_runner.py` — `OUTPUT_DIR` (۴۴) و رکورد نمرهٔ AI-DEPENDENT (۱۵۹۷).
