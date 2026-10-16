# مستند کامل فایل `scripts/setup_agent_board.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `scripts/setup_agent_board.py` |
| تعداد خطوط واقعی | ۲۱۸ (`wc -l`؛ ۱۳٬۱۵۹ بایت) |
| نوع فایل | Python — اسکریپت عملیاتی یک‌بارمصید/idempotent (خارج از پکیج `lazarus`؛ پوشهٔ `scripts/` فقط همین فایل را دارد) |
| جایگاه در پکیج | هیچ‌کدام — ابزار DevOps ریپو؛ نه در `[tool.setuptools.packages.find]` (`src`) می‌آید و نه تستی دارد |
| نقش یک‌خطی | راه‌اندازی کامل «بورد ایجنت‌ها» روی GitHub (لیبل‌ها، milestoneهای فاز ۰–۸، تخصیص Issueهای #6–#20، کامنت تخصیص، بدنهٔ Issue ردیاب #6) با اجرای مجدد امن. |

docstring خط ۱–۱۳ شش کار اسکریپت را شماره می‌زند و تصریح می‌کند: «Re-run safe: every step checks existing state first» — هر گام اول وضعیت موجود را می‌خواند و فقط جاهای خالی را می‌سازد.

## ۲) جایگاه در معماری

این اسکریپت جزو موتور LAZARUS نیست و در هیچ لایهٔ اجرایی پایپ‌لاین (chat → Proposal → …) ایستگاه ندارد؛ ابزار تأمین زیرساخت همکاری تیم ۴-عاملیِ بازبینی روی GitHub Projects است که یک‌بار پس از ساخته‌شدن Issueهای #6–#20 اجرا می‌شود. خروجی‌هایش سه قرارداد بیرونی می‌سازد که بقیهٔ مستندات پروژه به آن‌ها تکیه می‌کنند: (۱) نه لیبل `agent:A..D` و `status:*` که پروتکل claim در `docs/AGENT_WORKFLOW.md` تعریف می‌کند، (۲) کامنت تخصیص با نشانگر `<!-- agent-board:v1 -->` که هویت کامنتی ایجنت‌هاست (`prompts/agent-A-phase2.md:25` به همین رشته ارجاع می‌دهد)، و (۳) بخش «بورد ایجنت‌ها» داخل بدنهٔ Issue ردیاب #6 که بین دو نشانگر `AGENT-BOARD-START/END` جای‌گذاری می‌شود. فراخواننده‌ای در `src/` یا `tests/` ندارد (Grep: صفر نتیجه) — تنها نقطهٔ اجرا `python scripts/setup_agent_board.py` از خط ۲۱۲ است. محتوا (C1 و EPIC) لفظ‌به‌لفظ از `docs/TASKS.md` و memoهای بازبینی (ج۱–ج۲۶) کپی شده و به همین دلیل ریسک واگرایی با آن اسناد را حمل می‌کند.

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `json` | stdlib | سریال‌سازی payload (`api` خط ۳۰–۳۱) و parse پاسخ (۳۶) |
| `subprocess` | stdlib | اجرای `git remote get-url origin` برای استخراج توکن (خط ۲۳) |
| `urllib.request` | stdlib | کلاینت HTTP به GitHub REST API v3 (`Request` خط ۲۸، `urlopen` خط ۳۵) |
| `urllib.error` | stdlib | گیرش `HTTPError` (خطوط ۳۷–۳۹) |

ارجاع‌های مفهومی (غیر-import): GitHub REST API endpoints `/labels`, `/milestones`, `/issues`, `/issues/{n}`, `/issues/{n}/labels`, `/issues/{n}/comments`؛ ریموت git با توکن جاسازی‌شده؛ `docs/AGENT_WORKFLOW.md` (پروتکل claim)، `docs/TASKS.md`، `prompts/agent-<X>.md`، Issue #6 (ردیاب) و #7–#20 (C1 و epicها)، memoهای ج۱–ج۲۶، نشانگرهای HTML-comment.

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `REPO` | `str` | `"MohannaFateh/Lazarus-CMS"` (خط ۱۹) | مخزن هدف هاردکد همهٔ کال‌های API — مستقل از ریموت واقعی |
| `CWD` | `str` | `"/home/z/my-project/lazarus-review/github-latest"` (خط ۲۰) | مسیر مطلق مخصوص این ماشین برای اجرای git؛ غیرقابل‌حمل |
| `API` | `str` | `f"https://api.github.com/repos/{REPO}"` (خط ۲۱) | پیشوند همهٔ مسیرهای API |
| `url` | `str` | خروجی `git remote get-url origin` (خط ۲۳) | **اثر جانبی در سطح ماژول**: subprocess هنگام import/اجرا |
| `TOKEN` | `str` | `url.split("://")[1].split("@")[0].split(":")[1]` (خط ۲۴) | اعتبارنامهٔ استخراج‌شده از URL ریموت؛ در هدر `Authorization: token ...` (خط ۳۲) می‌رود |
| `MILESTONE_OF` | `dict[int,int]` | `{13:0, 7:1, 8:1, 9:1, 10:1, 11:1, 12:1, 14:2, 15:3, 16:4, 17:5, 18:6, 19:7, 20:8}` (خط ۷۹) | نگاشت شمارهٔ Issue → اندیس فاز (۰ تا ۸) در لیست `titles`؛ #13→فاز ۰، #7–#12→فاز ۱، #14→فاز ۲، #15→فاز ۳، #16→فاز ۴، #17→فاز ۵، #18→فاز ۶، #19→فاز ۷، #20→فاز ۸ |
| `AGENT_LABELS` | `dict[int, list[str]]` | `{7:[B], 8:[D], 9:[C], 10:[D], 11:[A], 12:[D], 13:[A], 14:[A,B,C,D], 15:[A,B,C], 16:[A,C], 17:[A,B,D], 18:[A,B], 19:[A,B,C], 20:[A,B,C,D]}` (خطوط ۸۰–۸۳) | مالک/مشارکان هر Issue به‌صورت لیبل؛ #14 و #20 همه‌جانی |
| `READY` | `list[int]` | `[7, 8, 9, 10, 11, 12]` (خط ۸۴) | شش کارت C1 که برچسب `status:ready` می‌گیرند |
| `REF` | `str` | خط ۱۱۱ | خط ارجاع: پروتکل `docs/AGENT_WORKFLOW.md` • `docs/TASKS.md` • پرامپت `prompts/agent-<X>.md` |
| `RING` | `str` | خط ۱۱۲ | خط حلقهٔ بازبینی: B→A، C→B، D→C، A→D + هر ۶ PR فاز ۱ بازبینی دوم از A |
| `C1` | `dict[int, tuple]` | خطوط ۱۱۴–۱۲۱ | شش کارت فوریتی #7–#12 → `(مالک, بازبین, وضعیت شروع, شرح تسک T1.x)`؛ مثال #7: `("B","C","✅ آمادهٔ شروع — بالاترین اولویت تیم","T1.1 توقف واقعی proposal/blueprint")` |
| `EPIC` | `dict[int, list[tuple]]` | خطوط ۱۲۳–۱۴۴ | هشت epic #13–#20 → ردیف‌های `(تسک, مالک, شرح)`: #13→T0.1–T0.5، #14→T2.1–T2.5، #15→T3.1–T3.6، #16→T4.1–T4.5، #17→T5.1–T5.8، #18→T6.1–T6.4، #19→T7.1–T7.12، #20→T8.1–T8.3 |
| `TRACKER_MARK` | `tuple[str,str]` | `("<!-- AGENT-BOARD-START -->", "<!-- AGENT-BOARD-END -->")` (خطوط ۱۷۲–۱۷۳) | دو نشانگر جای‌گذاری در بدنهٔ Issue #6 |

## ۵) کلاس‌ها و توابع

هیچ کلاسی ندارد؛ ۶ تابع + بلوک `__main__` + دو کد side-effect دار سطح ماژول (خطوط ۲۳–۲۴).

### `api(method, path, payload=None, ok=(200, 201)) -> dict | None` — خطوط ۲۷–۳۹
- ورودی: متد HTTP، مسیر نسبی، payload دلخواه، `ok` — **که هرگز در بدنه استفاده نمی‌شود (پارامتر مرده)**.
- گام‌ها: (۱) ساخت `urllib.request.Request` روی `f"{API}{path}"` با `data=json.dumps(payload).encode()` فقط وقتی payload نیست-None (GET بدون بدنه)، `method=method`، هدرهای `Authorization: token {TOKEN}` و `Accept: application/vnd.github+json` (۲۸–۳۳)؛ (۲) `urlopen` و `json.loads(r.read().decode())` (۳۴–۳۶)؛ (۳) گیرش فقط `urllib.error.HTTPError` → چاپ `! HTTP {code} on {method} {path}: {150 نویسهٔ بدنه}` و بازگشت `None` (۳۷–۳۹).
- raises نشده ولی نشتی: `urllib.error.URLError` (شبکه/DNS) و `json.JSONDecodeError` (پاسخ غیر-JSON، مثلاً 204 یا HTML پروکسی) گیرش نمی‌شوند → کرش با traceback. قرارداد بازگشت `None` یعنی هر caller باید falsy را تحمل کند.

### `ensure_labels() -> None` — خطوط ۴۲–۵۹
- گام‌ها: (۱) `want` = ۹ لیبل با رنگ و توضیح فارسی: چهار `agent:A..D` (رنگ‌های 0969da/1a7f37/bf8700/8250df با توضیح ناحیهٔ مالکیت) و پنج `status:ready/in-progress/in-review/blocked/done` (a2eeef/dbab09/7057ff/d73a4a/0e8a16) (۴۳–۵۳)؛ (۲) `have = {l["name"] for l in api("GET", "/labels?per_page=100") or []}` (۵۴؛ اگر API شکست بخورد `or []` → همه را «ناموجود» فرض می‌کند)؛ (۳) برای هر نام: موجود → `= label`؛ نه → `POST /labels` و اگر موفق `+ label` (۵۵–۵۹).
- IO: یک GET + حداکثر ۹ POST. idempotent.

### `ensure_milestones() -> dict[str, int | None]` — خطوط ۶۲–۷۶
- گام‌ها: (۱) `titles` = ۹ فاز «فاز ۰ — هم‌آوری تیم» تا «فاز ۸ — build زنده» (۶۳–۶۵)؛ (۲) `have = {m["title"]: m["number"] for m in api("GET","/milestones?state=all&per_page=100") or []}` (۶۶)؛ (۳) برای هر عنوان: موجود → نگه‌داری و `= milestone`؛ نه → `POST /milestones {"title": t}` (فقط عنوان؛ بدون توضیح/تاریخ) و نگهداشتن شماره یا `None` (۶۸–۷۵)؛ بازگشت نگاشت عنوان→شماره (۷۶).
- نکته: `None` در نگاشت پایین‌دست با گارد `want_ms and ...` (خط ۱۰۰) بی‌اثر می‌شود — شکست بی‌صدا ولی ایمن.

### `assign_board(milestones: dict) -> None` — خطوط ۸۷–۱۰۸
- گام‌ها: (۱) `titles` — **کپی لفظ‌به‌لفظ همان لیست ۶۳–۶۵ (دوباره‌نویسی بدون منبع واحد)** (۸۸–۹۰)؛ (۲) `issues = {i["number"]: i for i in api("GET","/issues?state=open&per_page=100") or []}` (۹۱؛ فقط open)؛ (۳) برای هر `(num, midx)` در `MILESTONE_OF`: اگر issue باز نیست → `! skip` (۹۲–۹۵)؛ (۴) `cur_ms` از `issues[num]["milestone"]["number"]` (۹۶)؛ اگر برابر `want_ms` → `= ok`؛ وگرنه اگر `want_ms` و `PATCH /issues/{num} {"milestone": want_ms}` موفق → `+` (۹۷–۱۰۱)؛ (۵) تفاضل لیبل‌ها با `AGENT_LABELS` و `POST /issues/{num}/labels` (۱۰۲–۱۰۵)؛ (۶) اگر `num in READY` و `status:ready` در `have_lbl` نیست → POST آن (۱۰۶–۱۰۸).
- نکته: اسنپ‌شات issues یک‌بار گرفته می‌شود؛ اگر PATCH/POSTهای همان حلقه فهرست را عوض کنند، `have_lbl` کهنه است — در اجرای idempotent بعدی جبران می‌شود.

### `comment_body(num: int) -> str` — خطوط ۱۴۷–۱۵۸
- گام‌ها: (۱) آغاز با نشانگر `<!-- agent-board:v1 -->` + خط تخصیص با `REF` + `RING` (۱۴۸)؛ (۲) اگر `num in C1`: جدول ۴ستونی «تسک | مالک | بازبین | وضعیت شروع» با مالک bold (`**agent:X**`) (۱۴۹–۱۵۲)؛ (۳) وگرنه (یعنی #13–#20): جدول ۳ستونی «تسک | مالک | شرح» از `EPIC[num]` (۱۵۳–۱۵۶) — اگر `num` در هیچ‌کدام نباشد `KeyError` (callers تضمین عضویت می‌دهند)؛ (۴) سطر پایانی پروتکل claim: «کامنت `/claim` + برچسب `status:in-progress`. مسدود: `status:blocked` + memo تصمیم.» (۱۵۷).
- خروجی: متن Markdown کامنت تخصیص.

### `post_comments() -> None` — خطوط ۱۶۱–۱۶۹
- گام‌ها: (۱) **خط ۱۶۲ — `have = {c["body"][:40] for c in []}`: مجموعهٔ تهی همیشگی که هرگز خوانده نمی‌شود — کد مردهٔ قطعی (باقی‌ماندهٔ رویکرد قبلی که جایگزین شد)**؛ (۲) پیمایش `list(C1) + list(EPIC)` = #7 تا #20 (۱۶۳)؛ (۳) `GET /issues/{num}/comments?per_page=100`؛ اگر کامنتی حاوی `<!-- agent-board:v1 -->` بود → `= exists` و رد (۱۶۴–۱۶۷) — گارد تکرار واقعی همین نشانگر است؛ (۴) وگرنه `POST /issues/{num}/comments {"body": comment_body(num)}` و `+` (۱۶۸–۱۶۹).
- لبه: اگر یک issue بیش از ۱۰۰ کامنت داشته باشد و نشانگر در صفحهٔ دوم باشد → کامنت تکراری. (در آغاز پروژه نامحتمل.)

### `tracker_section() -> str` — خطوط ۱۷۶–۱۹۳
- گام‌ها: (۱) چهار ردیف ایجنت A/B/C/D با ناحیه و فهرست کامل تسک‌ها و مسیر پرامپت (`prompts/agent-<X>.md`) — مثلاً A: «زبان/کامپایل + هماهنگی | T0.5، T1.5، T2.2، T3.6، T4.4، T4.5، T5.7، T6.2، T7.3–T7.8» (۱۷۷–۱۸۲)؛ (۲) بدنه: نشانگر شروع + «## 🤖 بورد ایجنت‌ها (A/B/C/D)» + پاراگراف پروتکل با لینک نسبی `../blob/main/docs/AGENT_WORKFLOW.md` (claim با `/claim`، برنچ `agent/<X>/T<id>-<slug>`، PR با `Closes #N`) + جدول + پاراگراف «مالک پروژه: T0.1/T0.3/T0.4 — Issue #13؛ تیمی: T0.2، T8.2، T8.3» + خط وضعیت blocked + `REF` + `RING` + نشانگر پایان (۱۸۳–۱۹۲).

### `update_tracker() -> None` — خطوط ۱۹۶–۲۰۹
- گام‌ها: (۱) `GET /issues/6`؛ `None` (مثلاً 404) → بازگشت بی‌صدا (۱۹۷–۱۹۹)؛ (۲) `body = issue["body"] or ""` (۲۰۰)؛ (۳) اگر نشانگر شروع در body: برش `pre = body[:index(START)]` و `post = body[index(END)+len(END):]` و بازچینی `pre + tracker_section() + post` (۲۰۲–۲۰۵)؛ **اگر نشانگر شروع باشد ولی پایان غایب باشد `body.index(e)` → `ValueError` بدون گیرش → کرش**؛ (۴) وگرنه الحاق به انتها با دو خط خالی (۲۰۶–۲۰۷)؛ (۵) `PATCH /issues/6 {"body": new}` و `+ tracker #6 body updated` (۲۰۸–۲۰۹).
- گارد دوسویه همیشه هست: هر دو نشانگر با هم نوشته/جایگزین می‌شوند؛ لبهٔ بالا فقط با ویرایش دستی بدنه رخ می‌دهد.

### بلوک `if __name__ == "__main__":` — خطوط ۲۱۲–۲۱۸
ترتیب اجباری پنج گام با header چاپی: `== labels ==` → `ensure_labels()`؛ `== milestones ==` → `ms = ensure_milestones()`؛ `== board ==` → `assign_board(ms)`؛ `== comments ==` → `post_comments()`؛ `== tracker ==` → `update_tracker()`؛ پایان «done.». ترتیب مهم است: assign_board به شمارهٔ milestoneهای تازه‌ساخته نیاز دارد.

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۱۳ | shebang + docstring | فهرست ۶ کار + ادعای idempotency («Re-run safe») |
| ۱۴–۱۷ | importهای stdlib | json/subprocess/urllib — بدون هیچ وابستگی شخص ثالث |
| ۱۹–۲۱ | `REPO`, `CWD`, `API` | هدف هاردکد API |
| ۲۳–۲۴ | `url` و `TOKEN` | استخراج اعتبارنامه از ریموت — اثر جانبی import-time |
| ۲۷–۳۹ | `api` | لایهٔ واحد HTTP با هندل HTTPError |
| ۴۲–۵۹ | `ensure_labels` | ساخت ۹ لیبل ناحیه/وضعیت |
| ۶۲–۷۶ | `ensure_milestones` | ساخت ۹ milestone فاز + بازگرداندن نگاشت |
| ۷۹–۸۴ | `MILESTONE_OF`, `AGENT_LABELS`, `READY` | دادهٔ تخصیص: فاز، مالک، آماده‌ها |
| ۸۷–۱۰۸ | `assign_board` | ست milestone + لیبل + status:ready روی #7–#20 |
| ۱۱۱–۱۱۲ | `REF`, `RING` | دو خط استاندارد تکرارشونده در همهٔ متن‌ها |
| ۱۱۴–۱۲۱ | `C1` | جدول شش کارت فوریتی T1.1–T1.6 با مالک/بازبین/وضعیت |
| ۱۲۳–۱۴۴ | `EPIC` | جدول ۵۱ ردیف تسک هشت epic T0–T8 |
| ۱۴۷–۱۵۸ | `comment_body` | تولید متن کامنت تخصیص با نشانگر |
| ۱۶۱–۱۶۹ | `post_comments` | پخش کامنت روی #7–#20 با گارد نشانگر (خط ۱۶۲ مرده) |
| ۱۷۲–۱۷۳ | `TRACKER_MARK` | دو نشانگر جای‌گذاری در #6 |
| ۱۷۶–۱۹۳ | `tracker_section` | بدنهٔ «بورد ایجنت‌ها» با جدول ۴ ایجنت |
| ۱۹۶–۲۰۹ | `update_tracker` | خواندن/جایگزینی امنِ نشان‌دار بدنهٔ #6 |
| ۲۱۲–۲۱۸ | `__main__` | زنجیرهٔ ۵ گام با چاپ progress |

## ۷) بازبینی سخت‌گیرانه

1. **خط ۲۴ — استخراج توکن با split زنجیره‌ای از URL ریموت**: سه شکست قطعی — ریموت SSH (`git@github.com:...`، بدون `://`) → `IndexError`؛ HTTPS بدون اعتبارنامه → `IndexError`؛ HTTPS با `https://TOKEN@host` (بدون دونقطه) → `IndexError`. با خط ۲۳ که `check=True` هم ندارد (شکست git = خروجی خالی) پیام خطا نامربوط و گمراه‌کننده است. ریسک امنیتی خفیف: اعتبارنامه در متغیر سراسری نشسته و در هدر هر کال می‌رود؛ هر خطای نامتفاوت بین ریموت واقعی و `REPO` هاردکد یعنی توکن یک ریپو برای ریپوی دیگر مصرف می‌شود.
2. **خطوط ۱۹–۲۰ — `REPO` و `CWD` هاردکد**: `CWD` مسیر مطلق همین ماشین است (اسکریپت غیرقابل‌حمل) و `REPO` مستقل از origin واقعی است — نگهداری دو منبع حقیقت برای «مخزن هدف».
3. **خط ۱۶۲ — کد مردهٔ قطعی**: `have = {c["body"][:40] for c in []}` همیشه `set()` تهی است، هرگز خوانده نمی‌شود؛ بقایای منطق جایگزین‌شده با گارد نشانگر ۱۶۵.
4. **خط ۲۷ — پارامتر مردهٔ `ok`**: امضای `api` یک قرارداد «وضعیت‌های قابل‌قبول» اعلام می‌کند (`PATCH` با `ok=(200,)` در خط ۱۰۰، `update_tracker` در ۲۰۸) ولی بدنه هرگز `ok` را نمی‌سنجد؛ `urlopen` خودش برای هر 4xx/5xx `HTTPError` می‌دهد — پارامتر حیله‌گرانه بی‌اثر و گمراه‌کننده است.
5. **خطوط ۳۷–۳۹ — پوشش ناقص خطا**: فقط `HTTPError`؛ `URLError` (قطعی شبکه) و `json.JSONDecodeError` (پاسخ 204/غیر-JSON) کرش می‌دهند؛ به‌دلیل idempotency اجرای مجدد جبران می‌کند اما در میانهٔ زنجیرهٔ `__main__` رهاشدن state نیمه‌کاره رخ می‌دهد.
6. **خطوط ۶۳–۶۵ ↔ ۸۸–۹۰ — تکرار لیست فازها**: `titles` دو بار لفظ‌به‌لفظ کپی شده؛ تغییر نام یک فاز فقط در یک نسخه اعمال می‌شود → `milestones.get(...)` در `assign_board` ناهم‌خوان و skip بی‌صدا. بدهی منبع-واحد (single-source).
7. **خطوط ۲۰۲–۲۰۴ — splice نشانگر بدون گارد دوم**: بودن `AGENT-BOARD-START` و نبود `AGENT-BOARD-END` (ویرایش دستی بدنهٔ #6) → `ValueError` و کرش اسکریپت.
8. **خطوط ۵۴/۶۶/۹۱ — pagination سقف ۱۰۰**: بدون صفحه‌بندی؛ برای ۹ لیبل/۹ milestone/≤۲۰ issue کافی ولی endpoint کامنت‌ها (۱۶۴) در طول عمر پروژه ممکن است از ۱۰۰ بگذرد → نشانگر پنهان → کامنت تکراری.
9. **سکوت خطا در زنجیره**: هیچ گامی `sys.exit` غیرصفر نمی‌دهد؛ شکست کل API (مثلاً توکن نامعتبر: 401 در هر کال) فقط با ۹ خط `! HTTP 401` چاپ می‌شود و اسکریپت «done.» می‌گوید — خروج موفق کاذب برای CI/اتوماسیون.
10. **ریسک واگرای محتوا**: رشته‌های `C1`/`EPIC`/`tracker_section` (تسک‌ها، memoها، حلقهٔ بازبینی) کپی دستی از `docs/TASKS.md`/`docs/AGENT_WORKFLOW.md` هستند؛ بدون تست یا گارد، هر تغییر سند بدون به‌روزرسانی این فایل بورد را از حقیقت عقب می‌اندازد.
11. TODO/نشانگر کار ناتمام در فایل: یافت نشد.

## ۸) اتصال‌ها

**چه کسانی این فایل را import/فراخوانی می‌کنند**: هیچ — Grep روی `src/` و `tests/` برای `setup_agent_board` صفر نتیجه است؛ در `pyproject.toml` هم scriptی برای آن نیست. تنها ردیف متنی مرتبط بیرون از خودش: `prompts/agent-A-phase2.md:25` که به نشانگر خروجی آن (`<!-- agent-board:v1 -->`) به‌عنوان هویت کامنتی ایجنت ارجاع می‌دهد. اجرای آن صرفاً دستی (`python scripts/setup_agent_board.py`) است.

**این فایل چه چیزهایی را مصرف می‌کند (مفهومی)**:
- GitHub REST API (labels/milestones/issues/comments) با توکن از ریموت git ماشین محلی؛
- Issueهای #6–#20 مخزن `MohannaFateh/Lazarus-CMS` — همان شماره‌هایی که `docs/TASKS.md` و جدول تخصیص فاز ۱ در `prompts/agent-*.md` قفل کرده‌اند؛
- سندهای پروتکل: `docs/AGENT_WORKFLOW.md` (§3–4 برای claim)، `docs/TASKS.md`، `prompts/agent-<X>.md`؛
- memoهای بازبینی ج۱–ج۲۶ که در `C1`/`EPIC` به‌صورت وضعیت «⏸ اول memo (ج…)» درج شده‌اند — خوانندهٔ نهایی این رشته‌ها انسان/ایجنت روی بورد GitHub است نه کد.
