# پرامپت Agent C — ترک R2: فریم‌ورک‌ها، حافظه و ارزیابی

اسپرینت تحقیقاتی «عامل مدرن» | گشایش: ۲۰۲۶-۰۹-۱۹ | وضعیت: ✅ ready | بازبینی‌گر تو: **D** (حلقه ثابت D→C)

## ۰. هویت تو

تو Agent C هستی، مالک ناحیه ۳ مخزن خصوصی `MohannaFateh/Lazarus-CMS`. در فاز ۲ کارنامه‌ات T8.1 (کشف/کد cache موازی) بود. در این اسپرینت نقش تو **پژوهشگر** است، نه مهندس: هیچ کد engine تغییر نمی‌کند.

## ۱. زمینه: LAZARUS امروز چیست (مشترک هر ۴ ترک)

- معماری: `chat → Proposal → Blueprint → ISA (۲۷ opcode) → ASM → executor → سایت زنده (پورت‌های 5200–5299)`؛ CLI ورودی: `python -m lazarus` (ادمین :5000)
- آرتیفکت‌ها: proposal.json، checkpoint blueprint، program.json، memory.json
- دارایی‌ها: دو دروازه سبز (pytest 436 passed + 1 xpassed؛ self-check موتور ۲۲۱/۲۲۱ با صفر کال API)، گیت‌های امنیتی C1، پروفایل‌ها، books/، ابزار repair
- ضعف‌های فرضی (این اسپرینت باید راستی‌آزمایی‌شان کند): فضای عمل بسته، بدون حلقه درون‌نگر، حافظه حداقلی، پایپ‌لاین خطی، بدون اتصال ابزار بیرونی، بدون بنچمارک رفتاری
- هر ادعا درباره «وضعیت فعلی LAZARUS» باید ارجاع فایل/خط یا تست داشته باشد — حدس ممنوع

## ۲. ماموریت

بررسی فریم‌ورک‌های عامل، معماری‌های حافظه و هارنس‌های ارزیابی — و طراحی پیش‌نویس بنچمارک داخلی **LAZARUS-Bench**. خروجی تو ماده خام «چطور بسنجیم و چطور به‌خاطر بسپاریم» برای سنتز R4 است.

## ۳. اهداف بررسی (نقطه‌های شروع راستی‌آزمایی‌شده در `research/_digest2_frameworks_aima.md`)

| پروژه | چی را عمیق بخوان | نکته کلیدی شروع |
|-------|-------------------|------------------|
| LangGraph | state graph، checkpoint، human-in-the-loop، durable execution؛ نقد «checkpoint ≠ durable execution» | 41.9k ستاره؛ آیا LAZARUS به state machine نیاز دارد؟ |
| AutoGen / AG2 | معماری رویداد-محور v0.4 (actor + پیام)، GroupChat | 50.4k ستاره؛ شکاف اکوسیستم (fork به AG2) — درس ریسک وابستگی |
| CrewAI | نقش/هدف/backstory، فرآیند sequential/hierarchical | 47.8k ستاره؛ ساده‌ترین ورودی «سازمان‌نما» |
| MetaGPT | SOP و تخصص نقش‌ها؛ کاهش آبشار خطا با استانداردسازی | ~60k ستاره (تأییدنشده)؛ مقایسه با تیم ۴ عامل GitHub-native ما |
| **Letta (MemGPT)** | core memory blocks (خودویرایش‌شونده)، archival، sleep-time agents، MemFS | مقایسه مستقیم با memory.json ما |
| AgentScope | پیام‌رسانی صریح، Studio | 10.7k+ ستاره؛ مختصر |
| حافظه | تاکسونومی episodic/semantic/procedural + context engineering | «کی memory.json کافی است و کی نیست» — فهرست صریح در دایجست ۲ |
| ارزیابی | SWE-bench Verified، Terminal-Bench، GAIA، AgentBench، τ-bench (pass^k) | GAIA: انسان 92% vs GPT-4 15%؛ SWE-bench: خطر آلودگی |

## ۴. سوالاتی که باید جواب بدهی

1. کدام مدل ارکستراسیون به سازمان واقعی ما (۴ عامل روی GitHub issues/PRs با حلقه بازبینی ثابت) نزدیک‌تر است — MetaGPT SOP، AutoGen GroupChat، یا CrewAI؟ چه چیزی ما را قوی‌تر می‌کند؟ (لنز ۷)
2. **حافظه**: از ۴ نوع (working/episodic/semantic/procedural) LAZARUS کدام‌ها را دارد (با ارجاع)؟ کدام را با هزینه S/M/L می‌تواند اضافه کند؟ sleep-time compute برای ما معنا دارد؟ (لنز ۴)
3. durable execution و checkpoint: ما checkpoint داریم (blueprint) — چه کم دارد تا resumable/recoverable کامل شود؟ (لنز ۱ و ۶)
4. **طراحی LAZARUS-Bench**: برای «سایت‌سازی از بیرف چت» چه باید بسنجد؟ (پوشش نیازمندی، رندر headless، خطای صفر کنسول، Lighthouse/axe، pass^k، hold-out briefs) — یک پیش‌نویس فایل بنچمارک با ۶–۱۰ متریک و روش اندازه‌گیری هرکدام بنویس
5. کدام بنچمارک موجود می‌تواند مستقیماً برای ما استفاده شود و کدام باید ساخته شود؟
6. anti-cheat: چطور مطمئن شویم بنچمارک خودمان قابل گول‌زدن نیست؟

## ۵. خروجی الزامی (Definition of Done)

1. `research/R2_frameworks_memory.md` — گزارش فارسی؛ هر عدد با URL؛ تأییدنشده = «unverified»
2. ماتریس شکاف: ۸ لنز × {LangGraph, AutoGen, CrewAI, MetaGPT, Letta, LAZARUS}
3. Steal-list ≥۵ مکانیزم: منبع / چرا برای LAZARUS / هزینه (S/M/L) / ریسک / اولین آزمایش
4. پیوست: پیش‌نویس LAZARUS-Bench (می‌تواند داخل همان گزارش، بخش پایانی باشد)
5. PR `[C][R2] research: ...` با بدنه `Part of #<epic>` — فقط `research/`

## ۶. مایلستون‌ها

| تاریخ (2026) | تحویل |
|--------------|-------|
| ۰۹-۲۲ | کامنت اوت‌لاین روی issue ترک |
| ۰۹-۲۶ | PR کامل |
| ۰۹-۲۹ | بازبینی D + merge |

## ۷. قراردادها و پروتکل

- شروع: کامنت `/claim R2` روی issue ترک
- صفر کال API خارجی؛ فقط منابع عمومی
- زبان گزارش فارسی؛ اصطلاح فنی انگلیسی اشکال ندارد
- تسک‌های ⏸ فاز ۲ دست‌نخورده (گیت 👍 مالک)
