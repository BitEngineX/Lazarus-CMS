# مستند کامل فایل `src/lazarus/engine/intake.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `src/lazarus/engine/intake.py` |
| تعداد خطوط واقعی | 670 خط طبق `wc -l` (خروجی Read تا شمارهٔ 671 می‌رود؛ خط پایانی فایل بدون newline است) |
| حجم | 28,709 بایت (`stat -c %s`) |
| نوع فایل | ماژول Python (فقط کتابخانهٔ استاندارد + وابستگی‌های درون-پکیج؛ هیچ وابستگی خارجی) |
| جایگاه در پکیج | `src/lazarus/engine/` — همسایهٔ `lib.py` (لایهٔ AI) و `gates_vocabulary.py` (واژگان مشترک گیت‌ها) |
| نقش یک‌خطی | گیت ورودی چت: هر پیام کاربر را قبل از رسیدن به پایپ‌لاینِ Proposal به‌صورت محلی و رایگان طبقه‌بندی می‌کند، فقط برای پیام‌های مبهم از مدل می‌پرسد، توضیح پروژه را در طول نوبت‌ها انباشته می‌کند و آخر سر تصمیم می‌دهد «بساز / بپرس / ببند» |

## ۲) جایگاه در معماری

این ماژول دقیقاً در ورودیِ پایپ‌لاین `chat → Proposal → ...` می‌ایستد: docstring سطر 2–21 می‌گوید پیش از وجود این ماژول، runner هرچه کاربر اول تایپ می‌کرد را مستقیم به `build_proposal()` می‌داد و «سلام» یک پراپوزال ۵۸-جوابیِ کامل تولید می‌کرد. مصرف‌کنندهٔ اصلی `proposal_runner.py` است که در خط 260 یک `IntakeSession()` می‌سازد، خروجی `feed()` هر پیام را به چت کاربر نشان می‌دهد و فقط وقتی `action == "build"` شد سراغ پراپوزال می‌رود. علاوه بر آن، لایهٔ وب (`modules/session.py:35` ماژول `intake` را import می‌کند) از `screen_message`/`detect_language`/`is_substantive`/`local_readiness`/`READY_SCORE`/`canned` برای نسخهٔ جلسه‌ای وب استفاده می‌کند و `proposal_engine.py:1106` در مسیر quick فقط `detect_language` را (import محلی داخل تابع) صدا می‌زند. مالکیت این فایل: واژگان اسکرین محلی (quit/force/greeting/about/smalltalk/filler/project-signals/detail-signals)، تشخیص زبان، امتیازدهی آمادگی 0–100 بدون API، پرامپت تریاژ مدل، ماشین حالت `IntakeSession` (nudge → example → template → warning → abort) و دو helper مود quick (`quick_admission`، `quick_summary`). این فایل هیچ I/O فایلی یا state سراسری ماندگار ندارد؛ تنها I/O بیرونی‌اش فراخوانی مدل از طریق `lib.ask_json`/`lib.ask_ai` و خواندن چهار متغیر محیطی در زمان import است.

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `os` | stdlib | خواندن چهار env var در خطوط 35، 38، 41، 44 (`LAZARUS_CLARIFY_ROUNDS`، `LAZARUS_MAX_USELESS`، `LAZARUS_MAX_REPEATS`، `LAZARUS_READY_SCORE`) |
| `re` | stdlib | regexهای `_looks_like_mash`: `re.fullmatch(r"(.)\1+", token)` خط 236 و `re.search(r"[aeiouy]", token)` خط 242 |
| `AIError` | `.lib` (خط 29) | نوع خطای مدل؛ در 393 و 397 raise می‌شود و در 560 و 667 گرفته می‌شود («تریاژ هرگز نباید پایپ‌لاین را ببندد») |
| `BudgetExceeded` | `.lib` (خط 29) | خطای سقف بودجه؛ در `quick_summary` خط 667 کنار `AIError` گرفته می‌شود تا به متن خام برگردد |
| `ask_ai` | `.lib` (خط 29) | تنها فراخوانی مدلِ `quick_summary` (خط 660) — خروجی متنی ساده |
| `ask_json` | `.lib` (خط 29) | فراخوانی مدلِ `assess_with_model` (خط 379) — خروجی JSON با `want="object"` |
| `has_key` | `.lib` (خط 29) | در `IntakeSession.__init__` خط 447: اگر کلید API نیست، `use_model` را False می‌کند |
| `CANNED as _CANNED` | `.gates_vocabulary` (خط 53–54) | جدول پاسخ‌های آمادهٔ سه‌زبانه — داخل همین ماژول مصرف نمی‌شود؛ صرفاً بازصادرات برای `tests/test_gate_vocabulary.py:107` (`intake._CANNED.items()`) |
| `LADDER as _LADDER` | `.gates_vocabulary` (خط 55) | نردبان تشدید `["greet", "again", "template", "warn"]` — مصرف در `_nudge` خط 490–491 |
| `canned` | `.gates_vocabulary` (خط 56) | تولید پاسخ آماده به زبان کاربر — مصرف در `_nudge` (480، 482، 485)، `_register_useless` (501)، `feed` (539، 543، 569، 595) و `_start_build` (506) |
| `normalize` | `.gates_vocabulary` (خط 57) | نرمال‌ساز مشترک (یک‌دست‌سازی خط‌الفبای فارسی، حذف نقطه‌گذاری/ایموجی، فاصلهٔ واحد، حروف کوچک) — مصرف در 87، 268، 311، 324، 529 و بازصادرات برای `tests/test_gate_vocabulary.py:73/85/160` |
| `norm_set as _norm_set` | `.gates_vocabulary` (خط 58) | ساخت مجموعه‌های واژگانی نرمال‌شده — مصرف در 67، 99، 106، 115، 131، 144، 153، 164، 188، 198 |
| `review_nudge` | `.gates_vocabulary` (خط 59) | داخل این ماژول هیچ مصرفی ندارد؛ بازصادراتی است که `proposal_runner.py:33` از مسیر `intake` وارد می‌کند |

نکتهٔ ترتیبی: import از `.gates_vocabulary` در خط 53، بعد از ثابت‌های tuning (خطوط 31–50) آمده، نه در بلوک بالای فایل — سبک عمدیِ «فقط برای بازصادرات» که با `noqa: F401` در 53 و 57 مستند شده است.

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `MAX_CLARIFY_ROUNDS` | int | `int(os.environ.get("LAZARUS_CLARIFY_ROUNDS", "2"))` (خط 35) | سقف دورهای سؤالِ شفاف‌سازی؛ بعد از آن `feed` با `forced=True` build می‌کند (خط 591–592). env نامعتبر (غیرعددی) در همان لحظهٔ import با `ValueError` کرش می‌کند |
| `MAX_USELESS` | int | `int(os.environ.get("LAZARUS_MAX_USELESS", "5"))` (خط 38) | سقف پیام‌های بی‌محتوای متوالی قبل از `abort` (خط 500). `proposal_runner.py:356` همین ثابت را برای منطق idle خودش مصرف می‌کند |
| `MAX_REPEATS` | int | `int(os.environ.get("LAZARUS_MAX_REPEATS", "3"))` (خط 41) | تکرار عین یک متن به این تعداد = اسپم عمدی → `abort` (خط 542) |
| `READY_SCORE` | int | `int(os.environ.get("LAZARUS_READY_SCORE", "55"))` (خط 44) | آستانهٔ «توضیح قابل‌ساخت است»؛ در `feed` خطوط 585 و 587 و در وب از طریق `session.py:468` |
| `_MODEL_PATIENCE` | int (خصوصی) | `2` (خط 47) | بعد از این‌همه بی‌فقیدی، تریاژ پولیِ مدل متوقف می‌شود و فقط اسکرین محلی حاکم است (شرط خط 555) |
| `USEFUL_KINDS` | tuple | `("project", "partial")` (خط 49) | **کد مرده** — در کل src/ و tests/ هیچ ارجاعی ندارد (فقط فهرست حذف در `prompts/agent-B.md:39`، کارت T6.1) |
| `USELESS_KINDS` | tuple | `("empty", "greeting", "smalltalk", "about", "nonsense", "filler")` (خط 50) | شش طبقهٔ «بی‌محتوا»؛ مبنای شمارش patience در `feed` (542، 550، 570) و لغو اسپم (542) |
| `_KINDS` | set (خصوصی) | `{"project","partial","greeting","smalltalk","about","nonsense","quit"}` (خط 333–334) | whitelistِ `kind` در جواب JSON مدل؛ هر مقدار دیگر → `AIError` (396–397). توجه: `"empty"` و `"filler"` عمداً جزو کلاس‌های مدل نیستند |
| `_PERSIAN_LETTERS` | str | `"پچژگ"` (خط 64) | حروفی که کیبورد فارسی می‌دهد ولی عربی نه — مبنای تمایز فارسی/عربی در `detect_language` (85) |
| `_ARABIC_LETTERS` | str | `"\u064a\u0643\u0629\u0623\u0625\u0624"` (ی، ك، ة، أ، إ، ؤ) (خط 66) | حروف املای عربی؛ بررسی روی متن خام «قبل از اینکه normalize فرم‌ها را یکی کند» (چون normalize آن‌ها را به فارسی می‌توند) — مصرف در 88 |
| `_ARABIC_WORDS` | set[str] | `_norm_set(["مرحبا","اهلا","شكرا","أريد","اريد","موقع","تطبيق","منصة","حجوزات","المطعم","كيف حالك","من انت","لدي","نحن"])` (خط 67–70) | واژه‌های عربی نرمال‌شده برای تشخیص عربی وقتی حروف متمایز نیستند — مصرف در 88 |
| `_QUIT` | set[str] | `_norm_set([...])` (خط 99–104) | واژگان خروج به سه زبان: EN («quit/exit/q/cancel/stop/bye/goodbye/nevermind/never mind/forget it») + FA («خروج، بیخیال، بی خیال، لغو، کنسل، خداحافظ، خدافظ، فعلا، ولش کن، خروج از برنامه، الغاء، وداعا») + AR («الغاء») — تطبیق دقیقِ کلِ نرمال در 275 |
| `_FORCE` | set[str] | (خط 106–113) | دستور «همین‌طوری بساز»: EN («go، go ahead، just build it، build it، build، start، begin، make it، proceed، continue، thats enough، that is enough، enough، same، just do it، do it، yes go، ok go») + FA («بساز، همینو بساز، شروع کن، بزن بریم، برو جلو، ادامه بده، همینه، همین کافیه، کافیه، کافی است، همین است، دیگه بسه، بسه، خودت تصمیم بگیر، خودت بنویس، ابدا، ابدأ») — تطبیق دقیق در 277 |
| `_GREETINGS` | set[str] | (خط 115–128) | سلام‌واحوال‌پرسی سه زبان؛ شامل «test»، «testing»، «ping» و «salam» هم هست (عمدی: پیام تست را رایگان جواب بدهد) |
| `_GREETING_TOKENS` | set[str] | `{g for g in _GREETINGS if " " not in g}` (خط 129) | زیرمجموعهٔ سلام‌های تک‌واژه‌ای؛ برای قانون «همهٔ توکن‌ها از سلام/فیلر و حداقل یکی سلام» (282–284) |
| `_ABOUT` | set[str] | (خط 131–142) | «تو کی هستی / این چیه / چطور کار می‌کنه»؛ کامنت 135–137 توضیح می‌دهد «چی هستی» برای پوشش what-are-you اضافه شده چون کاربر فارسی‌زبان به `unclear` می‌افتاد |
| `_SMALLTALK` | set[str] | (خط 144–151) | چت غیرساختنی («چطوری»، «یه جوک بگو»، «are you a robot»، …) |
| `_FILLER` | set[str] | (خط 153–161) | مکمل‌های بی‌اطلاع («ok، hmm، haha، yes، no، بله، نه، مرسی، …» و حتی `"..."` و `"،"`); فیلرِ خالص = پیام بی‌محتوا (292–293) |
| `_PROJECT_SIGNALS` | set[str] | (خط 164–185) | هر پیامِ دربرگیرندهٔ یکی از این‌ها «دربارهٔ ساختن چیزی» است: EN (website، shop، saas، crm، landing page، …) + FA (سایت، فروشگاه، پنل، نوبت دهی، …) + AR (موقع، متجر، تطبیق، …) |
| `_INTENT_VERBS` | set[str] | (خط 188–195) | فعلِ «می‌خواهم چیزی بسازم» حتی بدون نام بردن محصول («i want»، «بساز»، «میخوام»، «ارید»، «احتاج»، …) |
| `_DETAIL_SIGNALS` | set[str] | (خط 198–210) | جزئیات ملموس: تفاوت «یک فروشگاه» با بریف قابل‌استفاده (پرداخت، کاربر، ادمین، بودجه، …) |
| `_MASH_SEQUENCES` | tuple[str] | `("asdf","sdfg","qwer","werty","zxcv","jkl","hjkl","1234","asas","dsds","qqqq","wwww")` (خط 226–227) | دنباله‌های کیبورد-ماسِ هش — مصرف در `_looks_like_mash` (238) |
| `QUICK_MIN_CHARS` | int | `40` (خط 607) | حداقل نویسه برای ورود به build مود quick (`quick_admission` خط 621) |
| `_CANNED` | dict (بازصادرات) | = `gates_vocabulary.CANNED` | جدول canned سه‌زبانه (`Persian`/`English`/`Arabic` با کلیدهای `greet`، `again`، `template`، `warn`، `about`، `nonsense`، `smalltalk`، `repeat`، `abort`، `forced`، `bye`، `partial`، `review1`، `review2` و…) — داخل فایل مصرف ندارد (بخش ۷) |
| `_LADDER` | list (بازصادرات) | = `["greet", "again", "template", "warn"]` | پله‌های تشدید `_nudge` |

## ۵) کلاس‌ها و توابع

### `detect_language(text: str) -> str` — خط 73–92
- **ورودی:** متن خام پیام. **خروجی:** رشتهٔ `"English"` یا `"Persian"` یا `"Arabic"`. **raises:** ندارد.
- **منطق گام‌به‌گام:**
  1. متن خالی → `"English"` (79–80).
  2. شمارش نویسه‌های بازهٔ عربی `\u0600–\u06ff` و نویسه‌های ASCII-حرفی (81–82).
  3. اگر `arabic <= latin` → `"English"` (83–84) — یعنی متنِ عمدتاً لاتین انگلیسی حساب می‌شود.
  4. اگر هر یک از «پچژگ» در متن خام باشد → `"Persian"` (85–86).
  5. `normalize(text)`؛ اگر حرف عربیِ متمایز (`_ARABIC_LETTERS` روی متن خام) یا واژهٔ عربی (`_ARABIC_WORDS` روی نسخهٔ نرمال) باشد → `"Arabic"` (87–89).
  6. خط عربی بدون نشان متمایز → پیش‌فرض `"Persian"` چون «رایج‌ترین حالتِ این پروژه» است (90–92).
- **عوارض:** ندارد (خالص). docstring تصریح می‌کند عمداً coarse است چون فقط انتخاب canned reply مهم است و «مدل هر بار که مشورت شود ما را اصلاح می‌کند».

### `_hits(norm: str, needles: set[str]) -> int` — خط 213–223
- **ورودی:** متن نرمال‌شده + مجموعهٔ عبارت‌ها. **خروجی:** تعداد عبارت‌های **متمایز** حاضر در متن. **raises:** ندارد.
- **منطق:** توکن‌ها = `norm.split()`؛ عبارت چندواژه‌ای با substring در `norm` (219–220)، تک‌واژه‌ای با عضویت در مجموعهٔ توکن‌ها (221–222). یعنی هر عبارت حداکثر یک بار حساب می‌شود، نه به تعداد تکرار.

### `_looks_like_mash(norm: str) -> bool` — خط 230–244
- **ورودی:** متن نرمال. **خروجی:** bool. **raises:** ندارد.
- **منطق:**
  1. فقط پیام‌های 1 تا 4 توکنی بررسی می‌شوند؛ بیشتر از 4 توکن → `False` (232–234).
  2. توکنِ با طول ≥4 که کلش تکرار یک حرف است (`re.fullmatch(r"(.)\1+")` مثل `aaaaaa`) → `True` (235–237).
  3. توکنِ دربرگیرندهٔ یکی از `_MASH_SEQUENCES` → `True` (238–239).
  4. رانِ لاتینِ ≥5 حرفی بدون هیچ مصوت (`[aeiouy]`) → `True` (241–243).

### `_all_in(tokens: list[str], *sets: set[str]) -> bool` — خط 247–251
- **ورودی:** توکن‌ها + هر تعداد مجموعه. **خروجی:** bool. **raises:** ندارد.
- **منطق:** اجازه‌ها = اجتماع مجموعه‌ها؛ `True` فقط اگر توکن‌ها خالی نباشند **و** همهٔ توکن‌ها در اجتماع باشند.

### `screen_message(text: str) -> str` — خط 254–301
- **ورودی:** متن خام. **خروجی:** یکی از `"empty" | "quit" | "force" | "greeting" | "about" | "smalltalk" | "filler" | "nonsense" | "signal" | "unclear"`. **raises:** ندارد.
- **منطق گام‌به‌گام (ترتیب اولویت، هر گام ممکن است مراحل بعد را قفل کند):**
  1. `strip`؛ خالی → `"empty"` (264–266).
  2. `normalize`؛ اگر خالی شد (فقط ایموجی/نقطه‌گذاری/سیمبل) → `"nonsense"` (268–271).
  3. عین `_QUIT` → `"quit"` (275–276).
  4. عین `_FORCE` → `"force"` (277–278).
  5. عین `_GREETINGS` → `"greeting"` (280–281).
  6. همهٔ توکن‌ها ∈ (`_GREETING_TOKENS` ∪ `_FILLER`) و حداقل یک توکن سلام → `"greeting"` (282–284) — «سلام سلام سلام»، «hey ok».
  7. `short = len(tokens) <= 8`؛ عین `_ABOUT` یا (short و هر عبارت چندواژه‌ایِ `_ABOUT` به‌صورت substring) → `"about"` (286–288).
  8. مشابه گام 7 برای `_SMALLTALK` → `"smalltalk"` (289–290).
  9. همهٔ توکن‌ها فیلر → `"filler"` (292–293).
  10. `_looks_like_mash` → `"nonsense"` (295–296).
  11. `_hits(norm, _PROJECT_SIGNALS) > 0` → `"signal"` (298–299).
  12. هیچ‌کدام → `"unclear"` (301).
- **عوارض:** ندارد. `"force"` و `"quit"` جزو `USELESS_KINDS` نیستند و در `feed` شاخهٔ جدا دارند.

### `local_readiness(text: str) -> int` — خط 304–319
- **ورودی:** متن. **خروجی:** امتیاز 0–100. **raises:** ندارد.
- **منطق:** `norm` خالی → 0 (311–313)؛ `score = min(words, 34)` (314–315)؛ `+= 14 * min(_hits(_PROJECT_SIGNALS), 3)` (316)؛ `+= 8 * min(_hits(_DETAIL_SIGNALS), 3)` (317)؛ `+= 6` اگر `_INTENT_VERBS` بخورد (318)؛ سقف 100 (319). بیشینهٔ نظری 34+42+24+6=106 است که کپ می‌شود. docstring: «وقتی مدل در دسترس نیست، و وقتی هست، به‌عنوان کف» — یعنی طول به‌تنهایی کافی نیست؛ باید نامِ چیزی و کمی جزئیات باشد.

### `is_substantive(text: str) -> bool` — خط 322–324
- **ورودی:** متن. **خروجی:** `len(normalize(text).split()) >= 4` — «احتمالاً تلاش برای اطلاع‌رسانی واقعی». مصرف‌کنندگان: `feed` (526، 580)، `quick_admission` (625)، وب `session.py:399/435/982/990`.

### `assess_with_model(message: str, history: str, known: str) -> dict` — خط 337–417
- **ورودی:** جدیدترین پیام، digest تاریخچه، آنچه تاکنون دانسته شده. **خروجی:** dict با کلیدهای `kind`، `language`، `goal`، `missing`، `readiness`، `reply`. **raises:** `AIError` — docstring (341–342): callers آن را معادل «برو به اسکرین محلی» می‌بینند؛ «تریاژ هرگز نباید بتواند پایپ‌لاین را بلاک کند».
- **منطق گام‌به‌گام:**
  1. ساخت پرامپت f-string (344–377): تاریخچه (یا «(this is their first message)»)، دانسته‌ها (یا «(nothing yet)»)، پیام داخل `"""..."""`؛ تعریف هفت کلاس (`project/partial/greeting/smalltalk/about/nonsense/quit`)، معنای `readiness` 0–100 و قواعد `reply` («یک‌دو جملهٔ کوتاه به زبان خود کاربر، هرگز پراپوزال ننویس، هرگز فهرست تکنولوژی نیاور، بیشتر از دو چیز نپرس») و الزام جواب فوری به‌صورت فقط یک JSON object.
  2. `ask_json(prompt, system="You triage incoming chat messages. Do not think out loud. Reply with one JSON object and nothing else.", want="object", temperature=0.0, max_tokens=1500, attempts=2)` (379–390)؛ کامنت 385–388: بودجهٔ کوچک روی reasoning model اقتصاد کاذب است — کل سهمیه را فکر کردن می‌سوزاند و هر تریاژ سه کال و فال‌بک می‌شود.
  3. خروجی غیر-dict → `AIError("triage was not a JSON object")` (392–393).
  4. `kind = str(payload.get("kind","")).strip().lower()`؛ خارج از `_KINDS` → `AIError(f"unknown triage kind: {kind!r}")` (395–397).
  5. `readiness = int(float(payload.get("readiness", 0)))` با گرفتن `(TypeError, ValueError)` → 0 (399–402) — یعنی readiness رشته‌ای مثل `"70.5"` هم پذیرفته می‌شود.
  6. `missing` غیر-list → `[]` (404–406).
  7. خروجی نهایی با سقف‌گذاری سخت‌گیرانه (408–417): `goal[:300]`، حداکثر 4 آیتم `missing` هر یک `[:80]`، `readiness` بسته در `max(0, min(..., 100))`، `reply[:400]` با کامنت 414–415: «جواب تریاژِ بلند یعنی مدل شروع به نوشتن پراپوزال کرده؛ قطعش کن».
- **IO/کال API:** یک `ask_json` (تا 2 تلاش داخلیِ خود `ask_json`) به endpoint مدل.

### کلاس `IntakeSession` — خط 425–596
- **قرارداد (docstring 426–436):** همهٔ گفته‌های کاربر را نگه می‌دارد تا پروژه‌ای در کار باشد، و بعد از هر پیام تصمیم می‌دهد. خروجی `feed()` dict است با کلیدهای: `action` (`"build" | "ask" | "quit" | "abort"`)، `reply` (نمایش به کاربر؛ `""` یعنی چیزی نگو)، `description` (بریف ادغام‌شده، فقط وقتی `action == "build"`)، `language`، `kind`، `readiness` («diagnostics for the caller») و بسته به مسیر `forced` (bool).

#### صفات نمونه (جدول، ساخته‌شده در `__init__` خط 438–448)
| صفت | نوع | مقدار اولیه | نقش و اثر |
|---|---|---|---|
| `parts` | `list[str]` | `[]` | جمله‌های مفیدِ خودِ کاربر؛ منبع `description` |
| `exchanges` | `list[tuple[str, str]]` | `[]` | تاریخچهٔ دوطرفه `(role, text)` با role ∈ `{"user","system"}`؛ منبع `history_digest` |
| `seen` | `dict[str, int]` | `{}` | متن نرمال پیام → تعداد دفعات دیده‌شده (مبنای اسپم) |
| `useless_streak` | int | 0 | پیام‌های بی‌محتوای متوالی؛ با هر پیام مفید در `_add_part` صفر می‌شود |
| `useless_total` | int | 0 | شمارندهٔ تجمعی بی‌محتواها (فقط برای diagnostics) |
| `clarify_rounds` | int | 0 | دورهای سؤالِ شفاف‌سازی مصرف‌شده؛ سقف `MAX_CLARIFY_ROUNDS` |
| `turn` | int | 0 | شمارهٔ پیام (در `feed` خط 520 ++ می‌شود؛ مصرف دیگری در فایل ندارد) |
| `language` | str | `"English"` | زبان جاری پاسخ‌ها؛ با تشخیص محلی/مدل به‌روز می‌شود |
| `use_model` | bool | `bool(use_model and has_key())` (447) | درِ اصلیِ تریاژ پولی؛ بدون کلید API صفر می‌شود |
| `last` | dict | `{}` | آخرین result برگردانده (حافظهٔ آخرین وضعیت برای caller) |

#### متدها
- **`__init__(self, use_model: bool = True)` — خط 438–448:** فقط مقداردهی جدول بالا؛ هیچ IO.
- **`description` (@property) — خط 452–454:** `" ".join(self.parts).strip()` — بریف ادغام‌شده.
- **`history_digest(self, limit: int = 6) -> str` — خط 456–460:** 6 تبادل آخر (پیش‌فرض) به‌صورت خطوط `User: ...` / `System: ...` با هر متن بریده به 160 نویسه — همان چیزی که به پرامپت تریاژ می‌رود (558).
- **`_result(self, action: str, reply: str, **extra) -> dict` — خط 462–475:** dict پایه با `action/reply/description/language/kind/readiness` (کلیدهای kind/readiness از extra pop می‌شوند؛ kind پیش‌فرض `""` و readiness پیش‌فرض 0)؛ `description` فقط در action==`"build"` پر می‌شود، وگرنه `""` (466)؛ بعد `result.update(extra)` (پس کلید `forced` در مسیر build اضافه می‌شود)؛ اگر reply غیرخالی باشد `("system", reply)` به `exchanges` append می‌شود (472–473)؛ `self.last = result` (474)؛ return.
- **`_nudge(self, language: str, kind: str, repeated: bool) -> str` — خط 477–491:** تکراری → `canned(language, "repeat")`؛ `kind == "about"` → `canned(language, "about")`؛ اولین تخلف (`useless_streak == 1`) → جواب هم‌نوع (`greeting→"greet"`, `smalltalk→"smalltalk"`, `nonsense→"nonsense"`, پیش‌فرض `"greet"`) با کامنت 484 «اول تلافی کن، بعد سر اصل مطلب ببر»؛ پله‌های بعدی → `_LADDER[min(streak-1, 3)]` یعنی greet→again→template→warn.
- **`_register_useless(self, kind: str, repeated: bool) -> dict` — خط 493–503:** `useless_streak += 1` و `useless_total += 1`؛ اگر تکراری بود، **یک‌بار دیگر** streak اضافه می‌شود (496–498 — کامنت: «تکرار عمدی صبر را دوبرابر سریع می‌سوزاند»)؛ `streak >= MAX_USELESS` → `_result("abort", canned("abort"))`؛ وگرنه `_result("ask", self._nudge(...))`.
- **`_start_build(self, forced: bool, readiness: int, kind: str) -> dict` — خط 505–508:** reply = `canned(language, "forced")` فقط اگر forced؛ وگرنه `""`؛ خروجی `_result("build", reply, kind=kind, readiness=readiness, forced=forced)`.
- **`_add_part(self, text: str) -> None` — خط 510–514:** فاصله‌های چندگانه را به یکی می‌توند، dedup می‌کند (`cleaned not in self.parts`)، append؛ و `useless_streak = 0` — «هر جزء مفید، صبر را دوباره پر می‌کند».
- **`feed(self, message: str) -> dict` — خط 518–596 (قلب ماژول):**
  1. 519–523: `raw = (message or "").strip()`؛ `turn += 1`؛ اگر raw غیرخالی `("user", raw)` به exchanges.
  2. 525–527: زبان را دنبال می‌کند اما «نمی‌گذارد یک ok سرگردان آن را flip کند»: فقط وقتی `raw` هست و (هنوز `parts` نداریم یا پیام `is_substantive` است) `self.language = detected`.
  3. 529–534: `norm = normalize(raw)`؛ اگر ناخالی، `repeats = self.seen.get(norm, 0)` و `seen[norm] = repeats+1`؛ `repeated = repeats >= 1` (دومین بار به بعد).
  4. 536: `kind = screen_message(raw)`.
  5. 538–539: quit → `_result("quit", canned("bye"), kind="quit")`.
  6. 541–543: اسپم: `repeats + 1 >= MAX_REPEATS and kind in USELESS_KINDS` → `abort` با canned. (دقت: سومین ارسالِ عین پیام لغو می‌کند.)
  7. 545–548: force: اگر `self.parts` دارد → `_start_build(True, local_readiness(description), "force")` (با عین `description` که until-adding-raw است — خودِ «بساز» به parts اضافه نمی‌شود)؛ اگر چیزی ندارد → `_register_useless("greeting", repeated)` یعنی «بسازِ بی‌هیچ توضیحی» مثل سلام حساب می‌شود.
  8. 550–551: kind ∈ USELESS_KINDS → `_register_useless(kind, repeated)`.
  9. 553–561: پیام ممکن است پروژه ببرد: اگر `use_model` و `useless_streak < _MODEL_PATIENCE` → `assess_with_model(raw, self.history_digest(), self.description)`؛ گرفتن `AIError` → `assessment = None` (561 — «فال‌بک به قضاوت محلی»).
  10. 563–578 شاخهٔ مدل: اگر زبان گفت، اعمال (564–565)؛ `kind` را از assessment بردار (566)؛ مدل quit گفت → quit (568–569)؛ مدل useless گفت → replyِ مدل (یا nudge) و `_register_useless`؛ اگر نتیجه ask بود و مدل reply داده و تکراری نبود، `_result` دوباره با reply مدل برگردانده می‌شود (570–575)؛ در غیر این صورت `_add_part(raw)` و `readiness = max(assessment.readiness, local_readiness(description))` (577–578 — کفِ محلی همیشه حاضر).
  11. 579–585 شاخهٔ محلی (بدون مدل): `substantive = kind == "signal" or is_substantive(raw) or bool(self.parts)`؛ اگر هیچ‌کدام → `_register_useless("nonsense", repeated)`؛ وگرنه `_add_part(raw)`؛ `readiness = local_readiness(description)`؛ `kind = "project" if readiness >= READY_SCORE else "partial"` — یعنی وقتی کاربر شروع کرده، هر پیام غیر-useless به بریف اضافه می‌شود.
  12. 587–588: `readiness >= READY_SCORE` → `_start_build(False, readiness, kind)`.
  13. 590–596: هنوز کافی نیست اما پرسیدن محدود است: `clarify_rounds >= MAX_CLARIFY_ROUNDS` → `_start_build(True, readiness, kind)` (با پاسخ canned "forced")؛ وگرنه `clarify_rounds += 1`، reply = جواب مدل یا `canned(language, "partial")`، `_result("ask", reply, kind="partial", readiness=readiness)`.
- **عوارض:** append به `self.exchanges` (user: 522، system: 473)، تغییر 9 صفت نمونه، و در شاخهٔ مدل یک کال API.

### `quick_admission(text: str) -> dict` — خط 610–632
- **ورودی:** متن توضیح. **خروجی:** `{"ready": bool, "reasons": list[str], "language": str, "chars": int}`. **raises:** ندارد. **کال API: صفر** (docstring: «دروازهٔ صفر-کال مود quick؛ قوانین کاملاً محلی»).
- **منطق:** `clean = (text or "").strip()` (619)؛ اگر `len(clean) < 40` → reason با قالب `f"description too short ({len} chars, need 40+)"` (621–624)؛ `elif not is_substantive(clean)` → `"message is not a project description"` (625–626)؛ `ready = not reasons` (628). docstring 613–617: سخت‌گیری عمدی است چون buildِ quick کل بودجه‌اش را روی scaffolding خرج می‌کند و «make me a website»ی تک‌خطی باید با فهرستِ نقص برگردد نه با سوختن run.

### `quick_summary(description: str, history: str = "", *, budget=None) -> str` — خط 635–671
- **ورودی:** توضیح خام، تاریخچهٔ اختیاری، `budget` (شیء `lib.Budget`) به‌صورت keyword-only. **خروجی:** توضیح ادغام‌شده (رشته). **raises:** ندارد — docstring 642–645: «call روی متر intake شارژ می‌شود؛ endpoint مرده یا سقف خالی به متن خام degrade می‌کند با متر علامت‌خورده، پس caller همیشه چیزی برای build دارد».
- **منطق گام‌به‌گام:**
  1. 646: `meter = budget.meter("intake") if budget is not None else None` — مترِ مرحلهٔ `intake` که سقف quick آن `(1, 60)` است (`lib.py:651`).
  2. 648–649: اگر متر هست، `meter.charge()` — رزرو یک کال؛ در کالِ دوم `BudgetExceeded` می‌دهد (قرارداد `lib.py:687–696`).
  3. 650–659: پرامپت f-string: «این چت راک به ONE توضیحِ قابل‌ساخت ادغام کن»؛ تاریخچه + پیام داخل `"""..."""`؛ «فقط توضیح را بنویس: چه چیزی، برای چه کسانی، must-haveها. 3–6 جملهٔ قاطع، به همان زبانِ مشتری».
  4. 660–665: `ask_ai(prompt, system="You compress client chats into crisp project descriptions without losing any commitment they made.", max_tokens=700)` — بدون آرگومان temperature/retries (پیش‌فرض‌های lib).
  5. 666: `return out.strip() or description` — خروجی خالیِ مدل هم به متن خام برمی‌گردد.
  6. 667–670: گرفتن `(AIError, BudgetExceeded)` → اگر متر هست `meter.degrade(f"quick summary unavailable: {exc}")` و `return description`.
- **عوارض/IO:** یک کال API (مگر در degrade)؛ علامت‌گذاری `degraded`+`degrade_reasons` روی متر؛ دقت شود `meter.start()`/`meter.stop()` و `meter.beat()` هرگز صدا نمی‌شوند — اثرش در بخش ۷.

### توابع بازصادراتی
`canned(language, key)`، `normalize(text)` و `review_nudge(language, level)` پیاده‌سازی واقعی‌شان در `gates_vocabulary.py` است (به‌ترتیب خطوط 298، 31 و 303 آن فایل)؛ اینجا فقط گذرگاه مصرف‌کنندگان‌اند (`proposal_runner.py:29–34`، `tests/test_gate_vocabulary.py`).

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| 1–22 | docstring مأموریت گیت | تاریخچهٔ مسئله («سلام» → پراپوزال زبده) و پنج اصل طراحی: اسکرین محلی و رایگان، مدل فقط برای ابهام واقعی، انباشت اطلاعات در طول نوبت‌ها، تشدید محدود (nudge→example→template→warning) و کلید فرار کاربر («بساز») |
| 24–27 | `from __future__ import annotations` + `import os` + `import re` | type-hintهای تأخیری، env، regex |
| 29 | `from .lib import AIError, BudgetExceeded, ask_ai, ask_json, has_key` | لایهٔ AI و استثناها |
| 31–35 | ثابت `MAX_CLARIFY_ROUNDS` از env | بستن سؤال بی‌نهایت |
| 37–38 | `MAX_USELESS` از env | بستن جلسهٔ بی‌پایان |
| 40–41 | `MAX_REPEATS` از env | تشخیص اسپم عمدی |
| 43–44 | `READY_SCORE` از env | آستانهٔ build |
| 46–47 | `_MODEL_PATIENCE = 2` | قطع خرجِ مدل روی کاربر بی‌فقید |
| 49–50 | `USEFUL_KINDS` (مرده) و `USELESS_KINDS` | واژگان مشترک دامنه؛ اولی در عمل بلااستفاده |
| 53–60 | بازصادرات از `gates_vocabulary` | تک‌منبع بودن واژگان/canned برای همهٔ گیت‌ها و تست‌ها |
| 63–66 | `_PERSIAN_LETTERS` و `_ARABIC_LETTERS` | تمایز فارسی/عربی روی فرم حروف |
| 67–70 | `_ARABIC_WORDS` | تشخیص عربی با واژه وقتی حروف متمایز نیست |
| 73–92 | `detect_language` | انتخاب زبان canned reply |
| 95–97 | بنر کامنت «Vocabulary for the local screen» | فاصله‌گذاری منطقی فایل |
| 99–104 | `_QUIT` | خروج کاربر |
| 106–113 | `_FORCE` | کلید فرار «بساز» |
| 115–129 | `_GREETINGS` + `_GREETING_TOKENS` | پاسخ رایگان به سلام و تست |
| 131–142 | `_ABOUT` | «این سیستم چیه» |
| 144–151 | `_SMALLTALK` | چت بی‌ربط |
| 153–161 | `_FILLER` | مکمل‌های بی‌اطلاع |
| 163–185 | `_PROJECT_SIGNALS` | نشانهٔ «دربارهٔ ساختن است» |
| 187–195 | `_INTENT_VERBS` | قصد ساخت بدون نام محصول |
| 197–210 | `_DETAIL_SIGNALS` | جزئیات ملموس بریف |
| 213–223 | `_hits` | شمارش عبارت‌های متمایز |
| 226–227 | `_MASH_SEQUENCES` | دنباله‌های ماسِ هش |
| 230–244 | `_looks_like_mash` | کیبورد-ماس و حرف تکراری |
| 247–251 | `_all_in` | قانون «همهٔ توکن‌ها از این دسته» |
| 254–301 | `screen_message` | طبقه‌بندی ۱۰-خروجیِ رایگان |
| 304–319 | `local_readiness` | امتیاز 0–100 بدون API |
| 322–324 | `is_substantive` | آستانهٔ «تلاش برای اطلاعات واقعی» |
| 326–334 | فاصله + بنر «Model triage» + `_KINDS` | مرزِ بخش پولی و whitelist کلاس‌های مدل |
| 337–417 | `assess_with_model` | تریاژ JSON-محور با سقف‌های سخت |
| 420–424 | بنر «The session» | ورود به بخش ماشین حالت |
| 425–448 | docstring `IntakeSession` + `__init__` | قرارداد خروجی feed و ۱۰ صفت نمونه |
| 450–454 | `description` property | بریف ادغام‌شده |
| 456–460 | `history_digest` | تاریخچهٔ فشرده برای پرامپت |
| 462–475 | `_result` | سازندهٔ واحد خروجی + ثبت در exchanges + `self.last` |
| 477–491 | `_nudge` | تشدید پله‌پله |
| 493–503 | `_register_useless` | شمارش صبر + تصمیم abort/ask |
| 505–508 | `_start_build` | خروجی build (اجباری یا عادی) |
| 510–514 | `_add_part` | انباشت dedup-شده + reset صبر |
| 516–518 | بنر «the decision» + امضای `feed` | مرز تصمیم‌گیر |
| 519–527 | آماده‌سازی feed: raw/turn/exchanges/زبان | ثبت پیام و پایداری زبان |
| 529–536 | شمارش تکرار + اسکرین محلی | ورودی تصمیم |
| 538–543 | شاخه‌های quit و اسپم | خروج و لغو عمدی |
| 545–551 | شاخه‌های force و useless | کلید فرار و شمارش بی‌محتواها |
| 553–561 | تلاش برای تریاژ مدل + فال‌بک AIError | تنها نقطهٔ هزینهٔ پولیِ feed |
| 563–578 | شاخهٔ نتیجهٔ مدل (quit/useless/افزودن جزء + readiness ترکیبی) | اعمال قضاوت غنی با کف محلی |
| 579–585 | شاخهٔ محلی (substantive/add_part/kind) | مسیر بدون مدل و بدون کلید |
| 587–588 | تصمیم build با READY_SCORE | خروجی نهایی مفید |
| 590–596 | سقف clarify و ask نهایی | «پرسیدن محدود» |
| 599–605 | بلوک کامنت «Fast Mode intake helpers (FA)» | توجیه دو helper مود quick و degrade-هرگز-استثنا |
| 607 | `QUICK_MIN_CHARS = 40` | آستانهٔ طول ورود quick |
| 610–632 | `quick_admission` | دروازهٔ صفر-کال مود quick |
| 635–671 | `quick_summary` | ادغام تک-کالی چت به بریف با شارژ متر و degrade به متن خام |

## ۷) بازبینی سخت‌گیرانه

1. **کد مرده — `USEFUL_KINDS` (خط 49):** در کل `src/` و `tests/` هیچ ارجاعی ندارد (راستی‌آزمایی با Grep). در `prompts/agent-B.md:39` (کارت T6.1) رسماً در فهرست «حذف مرده‌های تأییدشده» است. بدهی شناخته‌شده، هنوز حذف نشده.
2. **import بی‌مصرف درون-ماژول — `_CANNED` (خط 54):** تنها مصرف‌کنندهٔ آن تست `tests/test_gate_vocabulary.py:107` است؛ یعنی یک API خصوصیِ ماژول عملاً به قرارداد تست گره خورده و بدون `noqa`-صرح فقط به لطف کامنت 53 از lint نجات یافته. `review_nudge` (خط 59) هم داخل فایل مصرف ندارد و فقط از مسیر `proposal_runner.py:33` مصرف می‌شود — بازصادرات مشروع اما مستندنشده در docstring.
3. **reply دورریز در شاخهٔ مدل (خطوط 570–575):** `_register_useless` یک `_result("ask", nudge)` می‌سازد که nudge را در `self.exchanges` ثبت و `self.last` را ست می‌کند؛ سپس در شرط 573–574 یک `_result` دوم با replyِ مدل همان را بازنویسی می‌کند. نتیجه: متنِ nudge‌ای که هرگز به کاربر نشان داده نشد در تاریخچه می‌ماند و در `history_digest` (پرامپت تریاژهای بعدی) به‌عنوان پیام System ظاهر می‌شود — آلودگی ظریف تاریخچه.
4. **سقف زمانی مرحلهٔ intake عملاً مرده است (خطوط 646–649 در برابر `lib.py:651/717–727`):** `quick_summary` متر را `start()` نمی‌کند و `beat()`/`stop()` هم صدا نمی‌زند؛ `_started_at` همیشه `None` می‌ماند، پس `seconds` در snapshot صفر می‌ماند و سقف `(1, 60)`ی `QUICK_STAGE_LIMITS["intake"]` هیچ‌وقت اجرا نمی‌شود. مقایسه کنید با `proposal_engine.py:1147` که `budget.meter("proposal").start()` می‌کند.
5. **retryهای مدل شارژ نمی‌شوند (خط 660):** `ask_ai` با پیش‌فرض retries صدا زده می‌شود اما `meter.count_retry()` (قرارداد `lib.py:698`) جایی فراخوانی نمی‌شود؛ یک «تک‌کال» وعده‌داده‌شدهٔ docstring می‌تواند در سطح HTTP چند تلاش کند بدون ثبت در متر.
6. **ناسازگاری ظریف با کامنت خودش (خطوط 524–527):** کامنت می‌گوید «نمی‌گذارد یک ok سرگردان زبان را flip کند»، اما شرط `not self.parts or is_substantive(raw)` قبل از اولین part همیشه True است؛ پس یک «اوکی» به‌عنوان اولین پیامِ جلسه، `language` را از تشخیصِ خودش می‌گیرد (که برای «اوکی» به‌حالت پیش‌فرض English می‌رود) — اثر عملی کم، اما با ادعای کامنت نمی‌خواند.
7. **env خراب = کرش در import (خطوط 35/38/41/44):** `int(os.environ.get(...))` بدون try/except؛ مقدار غیرعددی مثل `LAZARUS_MAX_USELESS=بسته` هر ماژولی که intake را import کند بالا می‌آورد.
8. **پرخطر prompt-injection کنترل‌شده (خطوط 354، 656):** متن خام کاربر بدون escape داخل triple-quote پرامپت می‌نشیند؛ کاربر می‌تواند در متن، انتهای پرامپت را جعل کند. خروجی به‌هرحال سخت اعتبارسنجی می‌شود (whitelist `_KINDS` خط 396، سقف‌های طول 408–417 و `want="object"`)، اما شاخهٔ `quick_summary` خروجی آزاد متنی برمی‌گرداند که مستقیم به توضیحِ build می‌رود — سطح حملهٔ injection اینجا عمداً پذیرفته‌شده است و باید در مراحل بعد (proposal/blueprint) گارد داشته باشد.
9. **substring matching چندواژه‌ای در `_hits` (خطوط 218–220):** عبارت‌های چندواژه‌ای با `in norm` بررسی می‌شوند و مرز کلمه ندارند؛ مثلاً needle چندواژه‌ای می‌تواند درون یک توکن طولانی هم بخورد. با واژگان فعلی اثر عملی ناچیز است اما اگر عبارت کوتاه چندحرفی اضافه شود false-positive می‌سازد.
10. **استثنای AssertionError کاربران env — نه؛ اما اسپمِ force بی‌پاسخ است (خطوط 541–548):** لغو اسپم فقط برای `USELESS_KINDS` است؛ اسپمِ بی‌نهایتِ «بساز» وقتی `parts` خالی است هر بار مسیر `_register_useless("greeting")` را می‌رود (شمرده می‌شود و بعد از MAX_USELESS لغو می‌شود — درست است)، اما وقتی `parts` پر باشد هر «بساز» یک build تازه شروع می‌کند؛ caller باید خودش جلوی ریسپانسیل build را بگیرد (در `proposal_runner.py` همین‌طور است).
11. **`turn` صفت بی‌مصرف (خط 445، 520):** در هر feed++ می‌شود ولی هیچ تصمیمی با آن گرفته نمی‌شود؛ فقط برای دیباگ/آینده.
12. **TODO/عطف مستند کهنه:** `project-map/ANALYSIS_CORE_MODULES.md.md` قدیمی شماره خطوط را کمی متفاوت (۲۶۹ به بعد) گزارش می‌کند؛ فایل فعلی با commit 00c699e همین شماره‌های این سند را دارد. باگ عملکردی دیگری در منطق محلی یافت نشد — آزمون خودگفتاری موتور (`test_runner.py:1293–1414`) رفتار screen/detect/readiness/session را با `use_model=False` پوشش می‌دهد و تطبیق دارد.

## ۸) اتصال‌ها

**چه کسانی این فایل را import/فراخوانی می‌کنند (src/):**

| فایل:خط | چه چیزی مصرف می‌شود |
|---|---|
| `src/lazarus/engine/proposal_runner.py:29–34` | `MAX_USELESS`، `IntakeSession`، `canned`، `review_nudge`، `screen_message` — مصرف‌کنندهٔ اصلی: `IntakeSession()` در 260، `screen_message` در 153، `MAX_USELESS` در 356 |
| `src/lazarus/modules/session.py:35` | ماژول کامل `intake` (داخل import چندتایی `from ..engine import (blueprint_engine, compiler_engine, intake, lib, ...)`) — `screen_message` در 424/980، `detect_language` در 398، `is_substantive` در 399/435/982/990، `local_readiness`+`READY_SCORE` در 468؛ کامنت 472 می‌گوید سقف خودش «Mirrors intake's MAX_CLARIFY_ROUNDS» است |
| `src/lazarus/engine/proposal_engine.py:1106–1108` | `detect_language` (import محلی داخل تابع quick-proposal) |
| `src/lazarus/modules/live_edit.py:43` و `:120` | `from ..engine import intake` — فقط `intake.normalize` برای توکن‌بندی پیام کاربر |
| `src/lazarus/engine/test_runner.py:1267–1269` | لایهٔ خودآزمون «INTAKE GATE»: `MAX_USELESS`، `IntakeSession`، `detect_language`، `local_readiness`، `screen_message` (مصرف در 1293–1414، همه با `use_model=False`) |

**tests/:**

| فایل:خط | چه چیزی مصرف می‌شود |
|---|---|
| `tests/test_session.py:23` | `intake.screen_message` (84/106/146/164/281)، `intake.canned` (170/183)، `intake.local_readiness`/`READY_SCORE` (194/198) |
| `tests/test_gate_vocabulary.py:26` (و docstring سطر 5) | `intake._CANNED` (107)، `intake.normalize` (73/85/160)، `intake._QUIT` (73/92/95) — قرارداد واژگان مشترک |
| `tests/test_quick_mode.py:15` | `intake.quick_admission` (298–312) و `intake.quick_summary` (323/336، شامل degrade به متن خام) |

**این فایل چه چیزهایی را مصرف می‌کند:**
- `lib.py`: `ask_json` (خط 379 — پرامپت تریاژ، `max_tokens=1500`، `attempts=2`)، `ask_ai` (خط 660 — خلاصهٔ quick، `max_tokens=700`)، `has_key` (447)، `AIError`/`BudgetExceeded` (393/397/560/667)؛ مترِ `budget.meter("intake")` از `Budget`/`StageMeter` همان `lib.py` (663–755) با سقف quick `(1, 60)` در `lib.py:651`.
- `gates_vocabulary.py`: `CANNED`/`LADDER`/`canned`/`normalize`/`norm_set`/`review_nudge` (خط 53–60؛ پیاده‌سازی در 31، 53، 112، 286، 298، 303 آن فایل).
- stdlib: `os` (env)، `re` (236، 242).

---

## به‌روزرسانی STATE — کارت ۰: رزرو اتمی در quick_summary() (2026-10-16)

> نویسنده: عامل STATE · PR: agent/state/budget-contract

`quick_summary()` (انتهای فایل) به‌جای `meter.charge()` اکنون `budget.reserve_call("intake")` می‌سازد و رزرو را با `set_call_reservation` روی thread می‌گذارد؛ `ask_ai` درون `try/finally` با `clear_call_reservation` اجرا می‌شود. وقتی budget برابر None است، همان رفتار قبل (بدون رزرو، بدون گیت). اثر: گیت total cap پیش از send، شمارش تلاش‌های فیزیکی در متر، و timeout HTTP محدود به زمان باقی‌مانده.
