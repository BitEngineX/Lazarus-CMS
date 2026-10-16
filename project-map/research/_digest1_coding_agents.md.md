# مستند کامل فایل `research/_digest1_coding_agents.md`
> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر نسبی | `research/_digest1_coding_agents.md` |
| تعداد خطوط واقعی | ۵۶ خط (پاراگراف‌های متراکم بلند؛ ۸ بخش شماره‌دار + ۲ بخش فرعی) |
| نوع فایل | Markdown — دایجست تحقیقاتی (digest منابع شروع) |
| زبان | انگلیسی (بخش یادداشت هماهنگ‌کننده در خط ۳ فارسی است) |
| جایگاه در پکیج | ورودی منبع رسمی ترک R1 از اسپرینت `research/README.md`؛ شمارهٔ ۱ از ۲ digest |
| نقش یک‌خطی | خلاصهٔ راستی‌آزمایی‌شده با جستجوی زندهٔ وب (۳۲ کوئری، ۲۰۲۶-۰۹) از ۸ حوزهٔ عامل‌های کدنویس + الگوها + ۸ درسِ مستقیم برای سازندهٔ سایت با ISA ثابت |

## ۲) جایگاه در معماری

این فایل یک «سند ورودی تحقیق» است: خروجی مرحلهٔ جمع‌آوری منابع و ورودی مرحلهٔ تحلیل عامل B در ترک R1 (خروجی انتظار: `research/R1_coding_agents.md`). در گراف اجرای کد هیچ جایگاهی ندارد؛ در گراف دانشِ ریپو، رابط بین جستجوی وبِ هماهنگ‌کننده و تحلیل عامل است. خط ۳ (فارسی) قاعدهٔ کاربرد را تعیین می‌کند: چون نقل‌قول‌ها و ارجاعات از منابع انگلیسی‌اند، دایجست انگلیسی مانده تا ترجمهٔ مجدد ارجاع را تحریف نکند؛ تحلیل و سنتز فارسی باید در گزارش خود عامل R1 نوشته شود. خط ۹ قاعدهٔ کیفیت را قفل می‌کند: هر عدد باید به snippet یا صفحهٔ نتیجهٔ جستجو ردیابی شود و هرچه قابل راستی‌آزمایی نیست صریحاً «unverified» برچسب بخورد — همان قاعدهٔ DoD در `research/README.md` (بخش ۵، بند ۱).

## ۳) وابستگی‌ها (ارجاع‌های مفهومی)

| ارجاع در متن | از کجا | برای چه |
|---|---|---|
| اسپرینت R1 / هماهنگ‌کننده | `research/README.md` + پرامپت `prompts/agent-B-research.md` | تعریف مخاطب و مصرف این digest |
| openhands.dev، openreview.net، docs.openhands.dev، arxiv.org (SDK Nov 5 2025)، securityboulevard.com، vibecoding.app | بیرونی | مستند OpenHands (بخش ۱) |
| github.com/SWE-agent، swe-agent.com، proceedings.neurips.cc، hal.cs.princeton.edu، HN | بیرونی | مستند SWE-agent و mini-SWE-agent (بخش ۲) |
| aider.chat، github.com/Aider-AI/aider | بیرونی | مستند Aider (بخش ۳) |
| huggingface.co/blog/smolagents، github.com/huggingface/smolagents، spheron.network | بیرونی | مستند smolagents (بخش ۴) |
| Hermes 4 Technical Report (arXiv)، hermes-agent.nousresearch.com، github.com/NousResearch/hermes-agent | بیرونی | مستند سه‌گانهٔ Hermes (بخش ۵) |
| code.claude.com | بیرونی | الگوهای Claude Code (بخش ۶) |
| arxiv.org/abs/2210.03629، promptingguide.ai، arxiv.org/abs/2305.10601، arxiv.org (Voyager)، github.com/MineDojo/Voyager | بیرونی | الگوهای ReAct/Reflexion/ToT/Voyager (بخش ۷) |
| modelcontextprotocol.io، thenewstack.io | بیرونی | استاندارد MCP (بخش ۷) |
| anthropic.com/engineering/building-effective-agents | بیرونی | پنج الگوی workflow (بخش ۸) |
| پروفایل‌ها / memory.json / ISA ۲۷ opcode / executor | مفهومی: `src/lazarus/engine/profiles/*`، `src/lazarus/core/memory.py`، `src/lazarus/engine/asm.py` و `executor` | بوم «Lessons for a fixed-ISA website-builder» (بخش پایانی) |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

Markdown است؛ معادل ثابت‌ها = اعداد و تاریخ‌های راستی‌آزمایی‌شدهٔ سند:

| نام | نوع | مقدار | نقش |
|---|---|---|---|
| تاریخ تهیه | تاریخ | ۲۰۲۶-۰۹-۱۸ (خط ۹)؛ یادداشت فارسی: ۲۰۲۶-۰۹ | مهر روش‌شناسی |
| تعداد کوئری جستجو | عدد | ۳۲ | پیمانهٔ عمق جستجوی زنده |
| OpenHands شمار ستاره | عدد | ~38.8k در v0.38 (May 2025) → 70k+ و 490+ contributor در 2026 | نشانهٔ فعالیت |
| OpenHands مصرف توکن | بازه | 50k–200k توکن در نشست؛ ~$0.15–$0.60/task | نشانگر ضعف هزینه |
| CodeAct v2.1 SWE-bench Verified | درصد | 53% | بنچمارک گزارش‌شده (با هشدار repro) |
| SWE-agent ستاره / نسخه | عدد | ~19.0k؛ 1.0 در Feb 13 2025؛ SoTA SWE-bench Light | وضعیت پروژه |
| mini-SWE-agent | ترکیب | 65% SWE-bench Verified در ~۱۰۰ خط پایتون | اثبات کمینه‌گرایی |
| Aider ستاره / نصب | عدد | 40,712–41,600+ ستاره؛ 5.3M+ نصب PyPI | وضعیت پروژه |
| Aider Polyglot SOTA | درصد | R1+Sonnet 64.0% (Jan 24 2025)؛ Claude 3.7 Sonnet 60.4% | بنچمارک |
| smolagents اندازه منطق | عدد | ~۱,۰۰۰ خط | کمینه‌گرایی کتابخانه |
| smolagents ستاره | عدد | ~27k تا میانهٔ 2026 (تک‌منبع) | فعالیت |
| تاریخ‌های Hermes | تاریخ‌ها | Hermes 3: Aug 2024؛ Hermes 4: Aug 25–26 2025؛ Hermes Agent: Feb 2026 | مرز سه موجودیت همنام |
| Hermes Agent لایسنس / حافظه | رشته | MIT؛ MEMORY.md/USER.md + state.db | مکانیزم‌های قابل وام |
| ستارهٔ Hermes Agent (ادعا) | عدد | ~97k (Apr 2026) — تک‌منبع، unverified | هشدار اعتبار |
| Claude Code ۴ الگو | فهرست | subagents / hooks / CLAUDE.md / plan mode | منبع وام‌گیری |
| تاریخ MCP | تاریخ | Nov 25 2024؛ JSON-RPC 2.0 با سه primitive | ابزار-استاندارد |
| تاریخ مقالهٔ Anthropic | تاریخ | Dec 19 2024؛ ۵ الگوی workflow | مرجع معماری |

## ۵) فهرست کامل بخش‌ها + خلاصهٔ وفادار هر بخش

### یادداشت هماهنگ‌کننده (خط ۳، فارسی)
توضیح می‌دهد دایجست با جستجوی زندهٔ وب (۳۲ کوئری، ۲۰۲۶-۰۹) تهیه شده و عمداً انگلیسی است تا ارجاع تحریف نشود؛ تحلیل/مقایسه/سنتز فارسی باید در گزارش R1 نویسنده بیاید؛ اعداد «تأییدنشده» را دوباره راستی‌آزمایی کن.

### سرتیتر و قاعدهٔ روش (خط ۷–۹)
«Digest 1: Open-Source Coding/Engineering Agents + Agentic Patterns»؛ تهیه ۲۰۲۶-۰۹-۱۸ با جستجوی زندهٔ وب؛ همهٔ اعداد به snippet یا صفحهٔ لینک‌شده ردیابی می‌شوند؛ هرچه راستی‌آزمایی‌نشده «unverified» است.

### بخش ۱ — OpenHands (خط ۱۱)
(a) پلتفرم/عامل توسعهٔ خودکار اوپن‌سورس؛ شروع 12 Mar 2024 با نام OpenDevin؛ نگهداری All Hands AI (MIT). (b) معماری: همکاری با مکانیزم event-streaming به‌جای یک ارکستراتور واحد؛ عامل CodeAct با نوشتن/اجرای پایتون در محیط sandboxed (Docker با shell؛ مقالهٔ ICLR، مرور وب و اجرای کد). OpenHands Software Agent SDK (arXiv، Nov 5 2025): مدل وضعیت event-sourced با deterministic replay، پیکربندی عاملِ تغییرناپذیر، سیستم ابزار typed با پشتیبانی MCP. (c) مکانیزم‌های شاخص: **condenser** برای محدود نگه‌داشتن مکالمه با حفظ اطلاعات ضروری؛ **microagents** — مهارت/دستورالعمل‌های تحریک‌شده با کلیدواژه (repo-level همیشه‌روشن با `AGENTS.md`، `CLAUDE.md`، `.openhands/microagents/repo.md`)؛ مدل **critic** آموزش‌دیده برای انتخاب بهترین از چند تلاش عامل. (d) ضعف‌ها: سوزاندن سنگین توکن (50k–200k/session؛ ~$0.15–0.60/task در یک بازبینی)؛ شکایت از بازتولیدِ نمرات SWE-bench. (e) فعالیت: ~38.8k ستاره در v0.38 (May 2025) → 70k+ ستاره و 490+ contributor در پوشش ۲۰۲۶؛ آخرین release دقیق main-repo unverified. (f) بنچمارک: CodeAct v2.1 → 53% SWE-bench Verified (گزارش docs؛ issue بازتولید)؛ اجرای critic+inference-scaling در 17 Apr 2025 ادعای صدر لیدربورد (درصد دقیق در snippet نیست — unverified). (g) منابع: openhands.dev، openreview.net، docs.openhands.dev، arxiv.org.

### بخش ۲ — SWE-agent و mini-SWE-agent (خط ۱۵)
(a) عامل پژوهشی Princeton NLP که LM را به مهندس نرم‌افزار برای رفع issueهای واقعی GitHub تبدیل می‌کند. (b)/(c) تز اصلی: **Agent-Computer Interface (ACI)** به‌اندازهٔ خود مدل مهم است — ACI اختصاصی «توانایی عامل برای ایجاد/ویرایش فایل کد و ناوبری کل ریپو» را به‌طور معناداری بالا می‌برد (مقالهٔ NeurIPS 2024، 2,628 استناد)؛ ابزارهای هدفمند کمینه (ویرایش یکپارچه با linter، file-viewer مهارشده) از ریختن bash خام بهترند. **mini-SWE-agent** حد رادیکال همین تز است: 65% SWE-bench Verified در ~۱۰۰ خط پایتون با اساساً یک shell ساده. (d) ضعف: مقید به scaffold؛ استدلال کمینه‌گرایی خود تیم یعنی scaffoldهای سنگین دیر یا زود کهنه می‌شوند. (e) فعالیت: ~19.0k ستاره؛ نسخهٔ 1.0 در Feb 13 2025 (SoTA روی SWE-bench Light)؛ «SWE-agent 1.0 + Claude 3.7 SoTA روی SWE-bench Verified» در Feb 25 2025. (f) mini-SWE-agent: 65%؛ نسخهٔ اصلی در ۲۰۲۴ با GPT-4 حدود 12%. (g) منابع ذکرشده.

### بخش ۳ — Aider (خط ۱۹)
(a) pair-programmer ترمینالی با لایسنس Apache-2.0. (b) عامل آزاد نیست: حلقهٔ edit→lint→test→commit. (c) مکانیزم‌ها: **repo-map** با پارس tree-sitter و رتبه‌بندی به سبک PageRank → نقشهٔ فشردهٔ رتبه‌دار کدبیس؛ سه فرمت ویرایش (diff / udiff / whole-file) با انتخاب خودکار؛ **auto-lint/auto-test** پس از هر ویرایش با بازگرداندن مستقیم خطا برای رفع (`--auto-lint`، `--auto-test`، `--lint-cmd`، `--test-cmd`)؛ auto-commit گیت‌محور برای هر تغییر. (d) ضعف: شکنندگی repo-map روی برخی زبان‌ها (crash TS، Mar 2025). (e) فعالیت: 40,712–41,600+ ستاره؛ 5.3M+ نصب PyPI؛ Aider «۷۰–۸۰٪ کد جدید هر release از خودش» را می‌نویسد. (f) بنچمارک Polyglot: R1+Sonnet (architect/editor) SOTA 64.0% (Jan 24 2025)؛ Claude 3.7 Sonnet 60.4%. (g) منابع.

### بخش ۴ — smolagents (خط ۲۳)
(a) کتابخانهٔ agent بیرحم-کمینه از Hugging Face؛ معرفی 31 Dec 2024. (b) منطق عامل در ~۱,۰۰۰ خط؛ **CodeAgent** اکشن‌ها را به‌صورت کد پایتون قابل‌اجرا می‌نویسد در برابر **ToolCallingAgent** استاندارد که blobهای JSON tool-call تولید می‌کند (وبلاگ HF). (c) عامل‌ها «پایتون می‌نویسند تا ابزار صدا بزنند و عامل‌های دیگر را ارکستر کنند» — ترکیب agents-as-tools درجه‌یک است. (d) ضعف: اجرای کدِ نوشتهٔ LLM نیازمند sandbox؛ استقرارهای پیچیده بیشتر از «barebones» ساختار می‌خواهند. (e) ~27k ستاره تا میانهٔ ۲۰۲۶ (spheron.network). (f) بنچمارک شاخص در snippetها نیست — unverified. (g) منابع.

### بخش ۵ — Hermes (خط ۲۷)
«Hermes» امروز سه چیز متمایز است: (1) **Hermes 3** (Aug 2024): fine-tuneهای Llama 3.1 با اندازه‌های 8B/70B/405B عمدتاً روی دادهٔ synthetic با تأکید بر function calling و structured outputs مطمئن‌تر و توانمندی‌های agentic. (2) **Hermes 4** (جدیدترین خط LLM، ~Aug 25–26 2025): خانوادهٔ مدل‌های hybrid reasoning — 14B (بیس Qwen3-14B، Apache 2.0)، 70B و 405B (بیس Llama-3.1، Aug 26 2025) — آموزش با تولید دادهٔ synthetic، rejection sampling و کنترل طول (تکنیکال ریپورت روی arXiv)؛ لایسنس 70B/405B در snippetها صریح نشده (unverified). (3) **Hermes Agent** (github.com/NousResearch/hermes-agent، Feb 2026): عامل CLI خودبهبوددهندهٔ اوپن‌سورس MIT — «تنها عامل با حلقهٔ یادگیری داخلی — از تجربه skill می‌سازد و حین استفاده بهبودشان می‌دهد» — با حافظهٔ پایدار (MEMORY.md/USER.md + state.db)، backendهای حافظهٔ pluggable و نصب‌کنندهٔ ویندوزی همراه Git Bash. ریپوی مکمل `hermes-agent-self-evolution` با DSPy+GEPA skills/توضیحات ابزار را خودکار evolve می‌کند. ستاره: یک وبلاگ ~97k (Apr 2026) — تک‌منبع، unverified. جمع‌بندی سند: برای LAZARUS مهم است که «Hermesِ مالک» هم خط مدل function-calling-strong و هم محصول عامل skill-ساز حافظه‌دار است.

### بخش ۶ — الگوهای Claude Code (خط ۳۱)
(غیرمتن‌باز اما تأثیرگذار — ارزش وام مستقل از مدل): **subagents** — اجرای تسک در context ایزوله با پرامپت خودشان؛ **hooks** — دستورهای deterministic تعریف‌شدهٔ کاربر در رویدادهای lifecycle (مثل SubagentStart/Stop) برای «اجبار قواعد پروژه» (code.claude.com)؛ **CLAUDE.md** همیشه لود می‌شود — کوچک نگه‌اش دار، فقط context پروژه؛ **plan mode** برای بازبینی طرح پیش از تغییرهای نامطمئن/چندفایلی. قاعدهٔ سرانگشتی سند: قواعد اجباری → hooks؛ دانش زمینه‌ای → skills/فایل‌ها؛ مرز تفویض → subagents.

### بخش ۷ — الگوهای طراحی (خط ۳۵–۴۱)
**ReAct** (Yao et al. 2022، Princeton+Google): درهم‌تنیدن ردپای استدلال با اکشن و بازخورد محیط؛ 15,617 استناد. **Reflexion** (۲۰۲۳): خودبازتابی کلامی ذخیره در حافظهٔ episodic برای retry تلاش‌های شکست‌خورده؛ ReAct+Reflexion → 130/134 HumanEval. **Tree of Thoughts** (۲۰۲۳): تعمیم CoT به جستجو — تولید/ارزیابی/کاوش شاخه‌های استدلال. **Voyager** (NVIDIA/Caltech ۲۰۲۳، 3,429 استناد): عامل GPT-4 ماینکرفت با curriculum خودکار + **کتابخانهٔ skill از کد قابل‌اجراهای قابل‌استفادهٔ مجدد** که با زمان انباشته می‌شود — آرکتایپ تبدیل مفهوم «profiles» به skill base رشدکننده. **MCP** (Anthropic، Nov 25 2024): استاندارد باز برای «اتصال امن دوسویه» بین AI و ابزار/داده؛ JSON-RPC 2.0 با سه primitive — tools، resources، prompts؛ پذیرش توسط OpenAI/Microsoft/Google → استاندارد de-facto ابزار AI.

### بخش ۸ — مقالهٔ Anthropic «Building Effective Agents» (خط ۴۳)
تمایز **workflows** (مسیرهای کدِ از پیش تعریف‌شده که کال‌های LLM را ارکستر می‌کنند) از **agents** (LLM خودش فرایند و ابزار را پویا هدایت می‌کند). پنج الگوی workflow: prompt chaining (گام‌های ترتیبی با گیت)، routing (طبقه‌بندی سپس dispatch)، parallelization (کال‌های همزمان با رأی/تجمیع)، orchestrator-workers (برنامه‌ریز تفویض به LLMهای کارگر)، evaluator-optimizer (حلقهٔ تولیدکننده + منتقد). توصیهٔ تیتر: از ساده‌ترین چیزِ کارا شروع کن — یک کال LLM خوب‌پرامپت‌شده — و پیچیدگی agentic را فقط وقتی با اندازه‌گیری سود داد اضافه کن.

### بخش پایانی — «Lessons for a fixed-ISA website-builder» (خط ۴۷–۵۶)
هشت درس مستقیم برای LAZARUS: (1) ISA را نگه‌دار، یک ACI اضافه کن — ممیزی ۲۷ opcode برای ویرایش یکپارچه با linter، viewهای کران‌دار و راستی‌آزمایی ارزان، دقیقاً مثل ابزارهای ACI مهارشده. (2) کمینه‌گرایی رادیکال معتبر است — حلقهٔ سادهٔ «برنامهٔ ISA تولید کن → اجرا کن → خطا ببین» یک baseline مشروع پیش از هر حلقهٔ فانتزی است (mini-SWE-agent: 65% در ~۱۰۰ خط). (3) executor شما از قبل بستر CodeAgent پایتونی است — «actions = code» کم‌مصرف‌ترین و ترکیب‌پذیرترین فضای عمل است؛ opcodeهای LAZARUS معادل sandboxed آن‌اند. (4) پروفایل‌ها را به کتابخانهٔ skill به سبک Voyager تبدیل کن — skills یادگرفته/نسخه‌دار/قابل‌یافتن با metadata تا هر build انباشته شود (memory.json → skill index). (5) condenser + microagents را به مرحله‌های پایپ‌لاین اضافه کن — context کران‌دار و instruction snippetهای تحریک‌شده با کلیدواژه، ارزان و پُربازده‌اند. (6) یک حلقهٔ evaluator-optimizer وارد کن — یک pass منتقد روی Blueprint/ASM پیش از اجرا + retryهای سبک Reflexion که درسِ مکتوب را در memory.json ذخیره کنند. (7) MCP server برای ابزارها expose کن — wrap کردن executor/proposal به‌صورت ابزارهای MCP آینده‌پذیر می‌کند. (8) توکن/هزینه را per-stage اندازه‌گیری کن — گیت‌های بودجه per-stage یک پایپ‌لاین قطعی را مقرون‌به‌صرفه نگه می‌دارد (نقد اصلی به OpenHands سوزاندن بی‌کران توکن است).

## ۶) پوشش ترتیبی فایل

| خطوط | چی هست | چرا |
|---|---|---|
| ۱–۵ | سرتیتر فارسی + یادداشت هماهنگ‌کننده | مجوز انگلیسی بودن سند + قاعدهٔ مصرف |
| ۷–۹ | تیتر انگلیسی + مهر روش‌شناسی | قاعدهٔ ردیابی اعداد و برچسب unverified |
| ۱۱ | بخش ۱ OpenHands (پاراگراف a–g) | مورد عامل‌محور ۱ |
| ۱۵ | بخش ۲ SWE-agent + mini | تز ACI |
| ۱۹ | بخش ۳ Aider | repo-map + auto-lint/test |
| ۲۳ | بخش ۴ smolagents | CodeAgent در برابر ToolCallingAgent |
| ۲۷ | بخش ۵ Hermes سه‌گانه | منبع نام‌بردارِ مالک؛ پیوند مدل+عامل |
| ۳۱ | بخش ۶ Claude Code | چهار الگوی harness غیرمتن‌باز |
| ۳۵–۴۱ | بخش ۷ پنج الگوی پژوهشی/استاندارد | ReAct/Reflexion/ToT/Voyager/MCP |
| ۴۳ | بخش ۸ مقالهٔ Anthropic | واژگان workflow/agent + ۵ الگو |
| ۴۷–۵۶ | بخش درس‌ها برای سازندهٔ سایت ISA-ثابت | پل از تحقیق به معماری LAZARUS |

## ۷) بازبینی سخت‌گیرانه

- **عددهای خود-برچسب unverified** (سند خودش اعلام می‌کند): آخرین release دقیق OpenHands (خط ۱۱)، درصد دقیق اجرای critic+inference-scaling (خط ۱۱)، لایسنس 70B/405B در Hermes 4 (خط ۲۷)، ستارهٔ ~97k Hermes Agent — تک‌منبع (خط ۲۷)، بنچمارک smolagents (خط ۲۳). اینها هنگام نقل باید با همان برچسب منتقل شوند.
- **تک‌منبعی دیگر:** عدد ستارهٔ smolagents فقط از spheron.network (خط ۲۳)؛ در برابر ستاره‌های دوبدیهٔ OpenHands/SWE-agent/Aider که با بازه ذکر شده‌اند — ناهمگونی منبع عددی، ولی صادقانه گزارش شده.
- **اختلاف ظریف تاریخ بین دو سرتیتر:** یادداشت فارسی «۲۰۲۶-۰۹» و مهر انگلیسی «2026-09-18» (خط ۳ در برابر ۹) — ناسازگاری واقعی نیست (روز دقیق در یادداشت فارسی حذف شده) اما نقل‌کننده باید تاریخ دقیق خط ۹ را بگیرد.
- **ادعای «cited by 2,628» برای مقالهٔ ACI و «15,617»/«3,429»** (خط ۱۷، ۳۷، ۴۰): تاریخ‌دار و نسبت به لحظهٔ جستجو؛ رشد استناد یعنی این اعداد کهنه‌اند — سند با قاعدهٔ «trace to snippet» محافظتشان کرده.
- **کد مرده / TODO / ریسک امنیتی:** یافت نشد — سند تحلیلی است و توصیهٔ امنیتی آن (sandbox برای کد LLM، خط ۲۳) با معماری executor LAZARUS سازگار است.
- **ریسک مفهومی:** درس ۴ (تبدیل profiles به skill library) و درس ۶ (evaluator-optimizer) مستقیماً با دارایی «پایپ‌لاین قطعی + دو دروازهٔ سبز» کشمکش بالقوه دارند؛ سند خودش در `research/README.md` این را با قید «بدون دور ریختن دارایی‌ها» مهار کرده.

## ۸) اتصال‌ها

**چه کسی این را می‌خواند:** `research/README.md` (خط ۴۷ آن را «منبع شروع راستی‌آزمایی‌شدهٔ» ترک‌ها معرفی می‌کند)، پرامپت ترک R1 (`prompts/agent-B-research.md`)، و ترک R3 که digest ۲ (هم‌خانوادهٔ این فایل) را مصرف می‌کند؛ همچنین بازبینی‌تر C (بازبین R1). Grep در `src/` هیچ ارجاعی از کد پایتون به این فایل نشان نمی‌دهد — مصرف آن کاملاً انسانی/فرایندی است.

**این چه چیزی را می‌خواند:** فقط مفهومی — به کد LAZARUS در بوم درس‌ها ارجاع می‌دهد (profiles، memory.json، ISA ۲۷ opcode، executor، proposal) و به ~۲۵ URL بیرونی. جفت رسمی آن `research/_digest2_frameworks_aima.md` است که فریم‌ورک‌ها/حافظه/ارزیابی و نظریهٔ AIMA را پوشش می‌دهد.
