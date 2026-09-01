"""
Lazarus Engine - the intake gate.

Before this module existed the runner handed whatever the user typed first
straight to build_proposal(). Typing "سلام" therefore produced a complete,
confident, 58-answer proposal for a product nobody had asked for, and ten junk
messages produced ten junk pipeline runs.

The gate sits in front of the pipeline and answers one question per message:
*is there a project in here yet?*

  * Screening is local and free. Greetings, small talk, filler, emoji-only
    messages and keyboard mash are recognised without a single API call, so a
    user hammering "سلام" ten times costs nothing.
  * The model is consulted only for messages that are genuinely ambiguous, and
    never once the user has proved they are just poking at the prompt.
  * Information accumulates across turns, so a description spread over four
    short replies still becomes one coherent brief.
  * Nagging is bounded. The gate escalates (nudge -> example -> template ->
    warning) and then closes the session instead of looping forever.
  * The user can always cut the questioning short ("just build it" / "بساز").
"""

from __future__ import annotations

import os
import re
import unicodedata

from .lib import AIError, ask_json, has_key

# ── tuning ────────────────────────────────────────────────────────────

# How many clarifying questions we are allowed to ask before we build with
# what we have. Without this the gate could interrogate forever.
MAX_CLARIFY_ROUNDS = int(os.environ.get("LAZARUS_CLARIFY_ROUNDS", "2"))

# Consecutive content-free messages before the session is closed.
MAX_USELESS = int(os.environ.get("LAZARUS_MAX_USELESS", "5"))

# The same text this many times counts as deliberate spam.
MAX_REPEATS = int(os.environ.get("LAZARUS_MAX_REPEATS", "3"))

# 0-100. At or above this the description is considered buildable as-is.
READY_SCORE = int(os.environ.get("LAZARUS_READY_SCORE", "55"))

# Once the user has been this unhelpful, stop paying for model triage.
_MODEL_PATIENCE = 2

USEFUL_KINDS = ("project", "partial")
USELESS_KINDS = ("empty", "greeting", "smalltalk", "about", "nonsense", "filler")


# ══════════════════════════════════════════════════════════════════════
#  Normalisation and language
# ══════════════════════════════════════════════════════════════════════

_ARABIC_TO_PERSIAN = {
    "\u064a": "\u06cc",  # Arabic yeh -> Farsi yeh
    "\u0643": "\u06a9",  # Arabic kaf -> keheh
    "\u0649": "\u06cc",  # alef maksura
}
_ARABIC_INDIC = {chr(0x0660 + n): str(n) for n in range(10)}
_PERSIAN_DIGITS = {chr(0x06F0 + n): str(n) for n in range(10)}


def normalize(text: str) -> str:
    """
    Fold a message down to something comparable: one script for Persian
    letterforms, no punctuation, no emoji, single spaces, lower case.

    Comparing raw input is useless here - "سلام!!!" and "سلام" and "سـلام "
    are the same message, and a user spamming them should be recognised as
    repeating themselves.
    """
    if not text:
        return ""
    text = unicodedata.normalize("NFC", text)
    for src, dst in {**_ARABIC_TO_PERSIAN, **_ARABIC_INDIC, **_PERSIAN_DIGITS}.items():
        text = text.replace(src, dst)
    text = text.replace("\u200c", " ").replace("\u200f", "").replace("\u200e", "")
    # Drop everything that is not a letter, digit or space (emoji included).
    text = re.sub(r"[^\w\s]", " ", text, flags=re.UNICODE)
    text = re.sub(r"_+", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip().lower()


def _norm_set(words) -> set[str]:
    return {n for n in (normalize(w) for w in words) if n}


# Characters a Persian keyboard produces but an Arabic one does not.
_PERSIAN_LETTERS = "پچژگ"
# Characters typical of Arabic typing (before normalisation folds them).
_ARABIC_LETTERS = "\u064a\u0643\u0629\u0623\u0625\u0624"
_ARABIC_WORDS = _norm_set(
    ["مرحبا", "اهلا", "شكرا", "أريد", "اريد", "موقع", "تطبيق", "منصة",
     "حجوزات", "المطعم", "كيف حالك", "من انت", "لدي", "نحن"]
)


def detect_language(text: str) -> str:
    """
    Which human language to answer in. Deliberately coarse: the only thing
    that matters is picking the right canned reply, and the model corrects us
    whenever it is consulted.
    """
    if not text:
        return "English"
    arabic = sum(1 for c in text if "\u0600" <= c <= "\u06ff")
    latin = sum(1 for c in text if c.isascii() and c.isalpha())
    if arabic <= latin:
        return "English"
    if any(c in text for c in _PERSIAN_LETTERS):
        return "Persian"
    norm = normalize(text)
    if any(c in text for c in _ARABIC_LETTERS) or any(w in norm for w in _ARABIC_WORDS):
        return "Arabic"
    # Arabic script with no distinguishing marks: Persian is this project's
    # overwhelmingly common case, so default there rather than guessing wrong.
    return "Persian"


# ══════════════════════════════════════════════════════════════════════
#  Vocabulary for the local screen
# ══════════════════════════════════════════════════════════════════════

_QUIT = _norm_set([
    "quit", "exit", "q", "cancel", "stop", "bye", "goodbye", "nevermind",
    "never mind", "forget it",
    "خروج", "بیخیال", "بی خیال", "لغو", "کنسل", "خداحافظ", "خدافظ", "فعلا",
    "ولش کن", "خروج از برنامه", "الغاء", "وداعا",
])

_FORCE = _norm_set([
    "go", "go ahead", "just build it", "build it", "build", "start", "begin",
    "make it", "proceed", "continue", "thats enough", "that is enough",
    "enough", "same", "just do it", "do it", "yes go", "ok go",
    "بساز", "همینو بساز", "شروع کن", "بزن بریم", "برو جلو", "ادامه بده",
    "همینه", "همین کافیه", "کافیه", "کافی است", "همین است", "دیگه بسه",
    "بسه", "خودت تصمیم بگیر", "خودت بنویس", "ابدا", "ابدأ",
])

_GREETINGS = _norm_set([
    # Persian
    "سلام", "سلام علیکم", "سلام عليكم", "سلامم", "درود", "درود بر شما",
    "وقت بخیر", "صبح بخیر", "ظهر بخیر", "عصر بخیر", "شب بخیر", "روز بخیر",
    "خسته نباشید", "الو", "های", "هی", "یوهو", "کسی هست", "کسی اونجاست",
    "هستی", "هستید",
    # English
    "hi", "hii", "hiii", "hello", "helo", "hallo", "hey", "heyy", "yo",
    "hiya", "howdy", "sup", "wassup", "whats up", "good morning",
    "good afternoon", "good evening", "greetings", "hi there", "hello there",
    "anyone there", "anybody there", "ping", "test", "testing", "salam",
    # Arabic
    "مرحبا", "اهلا", "أهلا", "اهلا وسهلا", "هلا", "صباح الخیر", "مساء الخیر",
])
_GREETING_TOKENS = {g for g in _GREETINGS if " " not in g}

_ABOUT = _norm_set([
    "who are you", "what are you", "what is this", "what can you do",
    "what do you do", "how does this work", "how do you work", "help",
    "کی هستی", "تو کی هستی", "شما کی هستید", "اسمت چیه", "اسم شما چیه",
    # "چی هستی" as well as "کی هستی": the English side has both "who are you"
    # and "what are you", and a user asking the second one in Persian was
    # falling through to `unclear`.
    "چی هستی", "شما چی هستید", "تو چه هستی",
    "چیکار میکنی", "چه کار میکنی", "چیکار میتونی بکنی", "این چیه",
    "اینجا چه خبره", "چطور کار میکنه", "راهنما", "کمک",
    "من انت", "ماذا تفعل", "ما هذا",
])

_SMALLTALK = _norm_set([
    "how are you", "how r u", "hru", "how are things", "whats your name",
    "what is your name", "are you a robot", "are you human", "are you ai",
    "tell me a joke", "i am bored", "im bored", "nothing",
    "چطوری", "چطورید", "خوبی", "خوبید", "حالت چطوره", "حال شما",
    "چه خبر", "چخبر", "خبری نیست", "ربات هستی", "آدمی", "حوصلم سر رفته",
    "یه جوک بگو", "هیچی", "کیف حالک",
])

_FILLER = _norm_set([
    "ok", "okay", "okey", "k", "kk", "hmm", "hm", "aha", "ah", "oh", "lol",
    "haha", "hah", "hehe", "xd", "thanks", "thank you", "thx", "ty", "cool",
    "nice", "great", "yeah", "yep", "yes", "no", "nope", "sure", "idk",
    "whatever", "maybe", "hi5", "...", "،",
    "خب", "خوب", "اها", "آها", "اوکی", "باشه", "مرسی", "ممنون", "تشکر",
    "بله", "نه", "آره", "اره", "حله", "هه", "ههه", "هههه", "نمیدونم",
    "هرچی", "شاید", "چیزه", "اممم", "ایول",
])

# A message containing one of these is at least *about* building something.
_PROJECT_SIGNALS = _norm_set([
    # English
    "website", "web site", "webapp", "web app", "site", "app", "application",
    "platform", "dashboard", "shop", "store", "ecommerce", "e commerce",
    "blog", "weblog", "web log", "portfolio", "saas", "marketplace", "booking",
    "reservation", "crm", "erp", "panel", "landing page", "api", "system",
    "portal", "forum", "social network", "game", "bot", "mobile app",
    "software", "startup", "product", "service", "tool", "database", "backend",
    "frontend", "online store", "web page", "homepage", "cms", "clinic",
    "restaurant", "gym", "school", "course", "learning",
    # Persian
    "سایت", "وبسایت", "وب سایت", "وب اپ", "اپ", "اپلیکیشن", "برنامه",
    "نرم افزار", "فروشگاه", "وبلاگ", "وب لاگ", "بلاگ", "پنل", "داشبورد",
    "سامانه", "پورتال", "رزرو", "نوبت دهی", "نوبت", "درگاه", "سبد خرید",
    "انجمن", "شبکه اجتماعی", "بازی", "ربات", "پلتفرم", "استارتاپ", "پروژه",
    "طراحی سایت", "صفحه", "دیتابیس", "کلینیک", "رستوران", "باشگاه",
    "مدرسه", "آموزشگاه", "دوره", "شرکت", "کسب و کار", "مغازه",
    "وب لاگ شخصی", "سایت شخصی", "مجله", "خبرگزاری", "پادکست", "گالری عکس",
    # Arabic
    "موقع", "متجر", "تطبیق", "منصة", "مدونة", "لوحة", "نظام", "حجز",
    "متجر الکترونی", "برنامج",
])

# Wanting something built, even without naming what.
_INTENT_VERBS = _norm_set([
    "i want", "i need", "i would like", "id like", "build me", "make me",
    "create", "design", "develop", "looking for", "we need", "we want",
    "can you build", "help me build",
    "میخوام", "می خواهم", "میخواهم", "نیاز دارم", "لازم دارم", "بساز",
    "درست کن", "بسازی", "طراحی کن", "راه اندازی", "دنبال", "میخوایم",
    "قصد دارم", "ارید", "اريد", "احتاج",
])

# Concrete detail: the difference between "a shop" and a usable brief.
_DETAIL_SIGNALS = _norm_set([
    "payment", "pay", "checkout", "cart", "login", "sign up", "account",
    "user", "users", "customer", "customers", "admin", "role", "mobile",
    "responsive", "search", "filter", "upload", "gallery", "chat",
    "notification", "email", "sms", "report", "analytics", "multilingual",
    "budget", "deadline", "month", "week", "sell", "selling", "manage",
    "track", "book", "schedule", "subscription", "invoice", "inventory",
    "پرداخت", "درگاه پرداخت", "سبد خرید", "ورود", "ثبت نام", "حساب کاربری",
    "کاربر", "کاربران", "مشتری", "مشتریان", "مدیر", "ادمین", "موبایل",
    "واکنشگرا", "جستجو", "فیلتر", "آپلود", "گالری", "چت", "اعلان",
    "ایمیل", "پیامک", "گزارش", "آمار", "چندزبانه", "بودجه", "زمان",
    "ماه", "هفته", "فروش", "مدیریت", "پیگیری", "اشتراک", "فاکتور", "انبار",
])


def _hits(norm: str, needles: set[str]) -> int:
    """How many distinct phrases from `needles` appear in `norm`."""
    tokens = set(norm.split())
    count = 0
    for needle in needles:
        if " " in needle:
            if needle in norm:
                count += 1
        elif needle in tokens:
            count += 1
    return count


_MASH_SEQUENCES = ("asdf", "sdfg", "qwer", "werty", "zxcv", "jkl", "hjkl",
                   "1234", "asas", "dsds", "qqqq", "wwww")


def _looks_like_mash(norm: str) -> bool:
    """Keyboard smashing and single repeated characters."""
    tokens = norm.split()
    if not tokens or len(tokens) > 4:
        return False
    for token in tokens:
        if len(token) >= 4 and re.fullmatch(r"(.)\1+", token):
            return True
        if any(seq in token for seq in _MASH_SEQUENCES):
            return True
        # A long Latin run with no vowel at all is not a word.
        if token.isascii() and token.isalpha() and len(token) >= 5 \
                and not re.search(r"[aeiouy]", token):
            return True
    return False


def _all_in(tokens: list[str], *sets: set[str]) -> bool:
    allowed: set[str] = set()
    for group in sets:
        allowed |= group
    return bool(tokens) and all(t in allowed for t in tokens)


def screen_message(text: str) -> str:
    """
    Classify a message locally, for free.

    Returns one of: empty, quit, force, greeting, about, smalltalk, filler,
    nonsense, signal, unclear.

    "signal" means the message names something buildable; "unclear" means the
    screen cannot tell and a richer judgement is needed.
    """
    raw = (text or "").strip()
    if not raw:
        return "empty"

    norm = normalize(raw)
    if not norm:
        # Emoji, punctuation or symbols only.
        return "nonsense"

    tokens = norm.split()

    if norm in _QUIT:
        return "quit"
    if norm in _FORCE:
        return "force"

    if norm in _GREETINGS:
        return "greeting"
    if _all_in(tokens, _GREETING_TOKENS, _FILLER) and any(t in _GREETING_TOKENS for t in tokens):
        # "سلام سلام سلام", "hi hello", "hey ok"
        return "greeting"

    short = len(tokens) <= 8
    if norm in _ABOUT or (short and any(p in norm for p in _ABOUT if " " in p)):
        return "about"
    if norm in _SMALLTALK or (short and any(p in norm for p in _SMALLTALK if " " in p)):
        return "smalltalk"

    if _all_in(tokens, _FILLER):
        return "filler"

    if _looks_like_mash(norm):
        return "nonsense"

    if _hits(norm, _PROJECT_SIGNALS):
        return "signal"

    return "unclear"


def local_readiness(text: str) -> int:
    """
    A cheap 0-100 estimate of "could a proposal be built from this?".

    Used when the model is unavailable, and as a floor when it is: length
    alone is not enough, the message has to name a thing and some detail.
    """
    norm = normalize(text)
    if not norm:
        return 0
    words = len(norm.split())
    score = min(words, 34)
    score += 14 * min(_hits(norm, _PROJECT_SIGNALS), 3)
    score += 8 * min(_hits(norm, _DETAIL_SIGNALS), 3)
    score += 6 if _hits(norm, _INTENT_VERBS) else 0
    return min(score, 100)


def is_substantive(text: str) -> bool:
    """Enough words that it is probably an attempt at real information."""
    return len(normalize(text).split()) >= 4


# ══════════════════════════════════════════════════════════════════════
#  Canned replies (used whenever the model is not consulted)
# ══════════════════════════════════════════════════════════════════════

_CANNED = {
    "Persian": {
        "greet": (
            "سلام! من موتور لازاروس هستم و از توضیح شما یک پروپوزال فنی کامل "
            "می‌سازم. بگویید چه سایت یا اپلیکیشنی می‌خواهید؛ مثلاً «یک فروشگاه "
            "اینترنتی برای فروش لباس با درگاه پرداخت»."
        ),
        "again": (
            "هنوز نمی‌دانم چه چیزی باید ساخته شود. یک جمله کافی است: چه محصولی، "
            "برای چه کسانی، و کاربر با آن چه کاری انجام می‌دهد."
        ),
        "template": (
            "برای شروع فقط همین سه خط را بنویسید:\n"
            "      ۱) چه چیزی می‌خواهید ساخته شود؟\n"
            "      ۲) کاربرانش چه کسانی هستند؟\n"
            "      ۳) کاربر باید بتواند چه کارهایی انجام دهد؟"
        ),
        "warn": (
            "تا وقتی پروژه‌ای توضیح داده نشود چیزی ساخته نمی‌شود. اگر الان آماده "
            "نیستید اشکالی ندارد؛ با نوشتن «خروج» بیرون بروید و بعداً برگردید."
        ),
        "abort": (
            "گفتگو بسته شد، چون توضیحی دربارهٔ پروژه داده نشد. هر وقت آماده "
            "بودید دوباره اجرا کنید."
        ),
        "bye": "باشه، فعلاً! هر وقت خواستی برگرد.",
        "partial": (
            "خوب، این را متوجه شدم. برای اینکه پروپوزال دقیق دربیاید بگویید "
            "دقیقاً دربارهٔ چیست و کاربر باید بتواند چه کارهایی انجام دهد."
        ),
        "nonsense": (
            "این پیام برایم قابل فهم نبود. لطفاً پروژه‌ای را که می‌خواهید بسازم "
            "با یک جملهٔ ساده توضیح دهید."
        ),
        "smalltalk": (
            "ممنون! ولی کار من فقط ساختن پروپوزال پروژه است. بگویید چه چیزی "
            "می‌خواهید ساخته شود تا شروع کنم."
        ),
        "about": (
            "من لازاروس هستم؛ از توضیح شما یک پروپوزال فنی کامل می‌سازم: "
            "امکانات، تکنولوژی، دیتابیس، امنیت، زمان‌بندی و بودجه. فقط کافی است "
            "پروژه‌تان را در یک یا دو جمله توضیح دهید."
        ),
        "repeat": (
            "این پیام را چند بار فرستادید. برای شروع فقط باید بدانم چه چیزی "
            "می‌خواهید ساخته شود."
        ),
        "forced": (
            "با همین اطلاعات شروع می‌کنم و بقیه را با فرض حرفه‌ای پر می‌کنم؛ "
            "بعد از دیدن نتیجه می‌توانید هر چیزی را تغییر دهید."
        ),
        "review1": (
            "پروپوزال آماده است. اگر درست است «بله» بنویسید، وگرنه دقیقاً "
            "بگویید چه چیزی عوض شود."
        ),
        "review2": (
            "برای تأیید «بله»، برای تغییر مثلاً «دیتابیس را MySQL کن»، و برای "
            "بیرون رفتن «خروج» بنویسید."
        ),
        "review_end": (
            "پروپوزال ذخیره شد و گفتگو بسته شد. هر وقت خواستید دوباره اجرا کنید."
        ),
    },
    "English": {
        "greet": (
            "Hello! I am the Lazarus engine: I turn a description into a full "
            "technical proposal. Tell me what site or app you want - for "
            "example \"an online store for handmade bags with card payments\"."
        ),
        "again": (
            "I still do not know what to build. One sentence is enough: what "
            "the product is, who uses it, and what they do with it."
        ),
        "template": (
            "Just fill in these three lines:\n"
            "      1) What should be built?\n"
            "      2) Who are its users?\n"
            "      3) What must a user be able to do?"
        ),
        "warn": (
            "Nothing gets built until a project is described. If now is not a "
            "good time, type 'exit' and come back later."
        ),
        "abort": (
            "Closing the conversation - no project was described. Run it again "
            "whenever you are ready."
        ),
        "bye": "Alright, goodbye! Come back any time.",
        "partial": (
            "Got it. To make the proposal accurate, tell me what exactly it is "
            "about and what a user must be able to do with it."
        ),
        "nonsense": (
            "I could not make sense of that. Please describe the project you "
            "want in one plain sentence."
        ),
        "smalltalk": (
            "Thanks! My one job is writing project proposals though. Tell me "
            "what you want built and I will start."
        ),
        "about": (
            "I am Lazarus. From your description I write a complete technical "
            "proposal: features, stack, data model, security, timeline and "
            "budget. Just describe your project in a sentence or two."
        ),
        "repeat": (
            "That is the same message again. All I need to start is what you "
            "want built."
        ),
        "forced": (
            "I will start with what I have and fill the rest with sensible "
            "professional defaults - you can change anything afterwards."
        ),
        "review1": (
            "The proposal is ready. Type 'yes' to confirm, or tell me exactly "
            "what to change."
        ),
        "review2": (
            "Type 'yes' to confirm, name a change such as 'switch the database "
            "to MySQL', or type 'exit' to leave."
        ),
        "review_end": (
            "Proposal saved and the conversation is closed. Run it again "
            "whenever you like."
        ),
    },
    "Arabic": {
        "greet": (
            "مرحبا! أنا محرك لازاروس، أحوّل وصفك إلى عرض فني كامل. أخبرني أي "
            "موقع أو تطبيق تريد، مثلا: «متجر إلكتروني لبيع الملابس مع بوابة دفع»."
        ),
        "again": (
            "ما زلت لا أعرف ما الذي يجب بناؤه. جملة واحدة تكفي: ما هو المنتج، "
            "ومن يستخدمه، وماذا يفعل به."
        ),
        "template": (
            "اكتب هذه الأسطر الثلاثة فقط:\n"
            "      ١) ما الذي تريد بناءه؟\n"
            "      ٢) من هم المستخدمون؟\n"
            "      ٣) ماذا يجب أن يستطيع المستخدم أن يفعل؟"
        ),
        "warn": (
            "لن يُبنى شيء قبل وصف المشروع. إن لم يكن الوقت مناسبا اكتب «خروج» "
            "وعد لاحقا."
        ),
        "abort": "أُغلقت المحادثة لعدم وصف أي مشروع. عد متى شئت.",
        "bye": "حسنا، إلى اللقاء!",
        "partial": (
            "فهمت. لكي يكون العرض دقيقا، أخبرني عن ماذا بالضبط وماذا يجب أن "
            "يستطيع المستخدم أن يفعل."
        ),
        "nonsense": "لم أفهم هذه الرسالة. صف المشروع الذي تريده بجملة بسيطة.",
        "smalltalk": (
            "شكرا! لكن مهمتي هي كتابة عروض المشاريع فقط. أخبرني بما تريد بناءه."
        ),
        "about": (
            "أنا لازاروس، أكتب من وصفك عرضا فنيا كاملا: المزايا والتقنيات "
            "وقاعدة البيانات والأمان والجدول الزمني والميزانية."
        ),
        "repeat": "هذه الرسالة نفسها مرة أخرى. كل ما أحتاجه هو ما تريد بناءه.",
        "forced": (
            "سأبدأ بما لدي وأكمل الباقي بافتراضات مهنية، ويمكنك تغيير أي شيء لاحقا."
        ),
        "review1": (
            "العرض جاهز. اكتب «نعم» للتأكيد أو أخبرني بالضبط بما يجب تغييره."
        ),
        "review2": (
            "اكتب «نعم» للتأكيد، أو حدد تغييرا، أو اكتب «خروج» للمغادرة."
        ),
        "review_end": "تم حفظ العرض وإغلاق المحادثة.",
    },
}

# Escalation ladder for consecutive content-free messages.
_LADDER = ["greet", "again", "template", "warn"]


def _lang_key(language: str) -> str:
    low = (language or "").strip().lower()
    if low.startswith(("persian", "farsi", "fa", "فارسی", "پارسی")):
        return "Persian"
    if low.startswith(("arabic", "ar", "عرب")):
        return "Arabic"
    return "English"


def canned(language: str, key: str) -> str:
    table = _CANNED[_lang_key(language)]
    return table.get(key, table["again"])


def review_nudge(language: str, level: int) -> str:
    """What to say when the user chats instead of reviewing the proposal."""
    return canned(language, "review1" if level <= 1 else "review2")


# ══════════════════════════════════════════════════════════════════════
#  Model triage (only for genuinely ambiguous messages)
# ══════════════════════════════════════════════════════════════════════

_KINDS = {"project", "partial", "greeting", "smalltalk", "about",
          "nonsense", "quit"}


def assess_with_model(message: str, history: str, known: str) -> dict:
    """
    Ask the model what this message is and whether it is enough to build on.

    Raises AIError, which callers treat as "fall back to the local screen" -
    triage must never be able to block the pipeline.
    """
    prompt = f"""A user is chatting with a system whose only job is to write
software project proposals.

Conversation so far:
{history or "(this is their first message)"}

What we already know about their project:
{known or "(nothing yet)"}

Their newest message:
\"\"\"{message}\"\"\"

Classify the newest message:
- "project"   : describes something to build, with enough substance to start
- "partial"   : mentions a product but key facts are missing (what it is for,
                who uses it, what it must do)
- "greeting"  : only a greeting or pleasantry
- "smalltalk" : chat unrelated to building anything
- "about"     : asks what this system is or how it works
- "nonsense"  : random characters, empty of meaning, or a joke with no request
- "quit"      : wants to stop

"readiness" is 0-100: how confident you are that a useful proposal could be
written from everything known so far, including this message.

"reply" is what to say back, ONE or TWO short sentences, written in the user's
own language. If the message is not a project, steer them to describe one. If
it is partial, ask only for the most important missing fact. Never write a
proposal, never list technologies, never ask more than two things at once.

Do not explain your reasoning. Answer immediately with this object and nothing
else:
{{"kind":"...","language":"...","goal":"one line or empty",
"missing":["..."],"readiness":0,"reply":"..."}}"""

    payload = ask_json(
        prompt,
        "You triage incoming chat messages. Do not think out loud. "
        "Reply with one JSON object and nothing else.",
        want="object",
        temperature=0.0,
        # Small budgets are a false economy on a reasoning model: it spends the
        # whole allowance thinking, never reaches the JSON, and every triage
        # then costs three calls and falls back to the local screen anyway.
        max_tokens=1500,
        attempts=2,
    )

    if not isinstance(payload, dict):
        raise AIError("triage was not a JSON object")

    kind = str(payload.get("kind", "")).strip().lower()
    if kind not in _KINDS:
        raise AIError(f"unknown triage kind: {kind!r}")

    try:
        readiness = int(float(payload.get("readiness", 0)))
    except (TypeError, ValueError):
        readiness = 0

    missing = payload.get("missing")
    if not isinstance(missing, list):
        missing = []

    return {
        "kind": kind,
        "language": str(payload.get("language") or "").strip(),
        "goal": str(payload.get("goal") or "").strip()[:300],
        "missing": [str(m)[:80] for m in missing[:4]],
        "readiness": max(0, min(readiness, 100)),
        # A triage reply that runs long means the model started writing the
        # proposal instead of asking a question. Cut it off.
        "reply": str(payload.get("reply") or "").strip()[:400],
    }


# ══════════════════════════════════════════════════════════════════════
#  The session
# ══════════════════════════════════════════════════════════════════════


class IntakeSession:
    """
    Holds everything the user has said until there is a project worth
    building, and decides after each message whether to build, keep asking,
    or close the conversation.

    feed() returns:
        action  : "build" | "ask" | "quit" | "abort"
        reply   : what to show the user ("" means nothing to say)
        description : the merged brief, only when action == "build"
        language, kind, readiness : diagnostics for the caller
    """

    def __init__(self, use_model: bool = True):
        self.parts: list[str] = []          # the user's own useful sentences
        self.exchanges: list[tuple[str, str]] = []
        self.seen: dict[str, int] = {}
        self.useless_streak = 0
        self.useless_total = 0
        self.clarify_rounds = 0
        self.turn = 0
        self.language = "English"
        self.use_model = bool(use_model and has_key())
        self.last: dict = {}

    # ── helpers ──────────────────────────────────────────────────────

    @property
    def description(self) -> str:
        return " ".join(self.parts).strip()

    def history_digest(self, limit: int = 6) -> str:
        return "\n".join(
            f"{'User' if role == 'user' else 'System'}: {text[:160]}"
            for role, text in self.exchanges[-limit:]
        )

    def _result(self, action: str, reply: str, **extra) -> dict:
        result = {
            "action": action,
            "reply": reply,
            "description": self.description if action == "build" else "",
            "language": self.language,
            "kind": extra.pop("kind", ""),
            "readiness": extra.pop("readiness", 0),
        }
        result.update(extra)
        if reply:
            self.exchanges.append(("system", reply))
        self.last = result
        return result

    def _nudge(self, language: str, kind: str, repeated: bool) -> str:
        """Escalating reply for a message that carried no project."""
        if repeated:
            return canned(language, "repeat")
        if kind == "about":
            return canned(language, "about")
        if self.useless_streak == 1:
            # First offence: answer in kind, then point at the real task.
            return canned(language, {
                "greeting": "greet",
                "smalltalk": "smalltalk",
                "nonsense": "nonsense",
            }.get(kind, "greet"))
        step = min(self.useless_streak - 1, len(_LADDER) - 1)
        return canned(language, _LADDER[step])

    def _register_useless(self, kind: str, repeated: bool) -> dict:
        self.useless_streak += 1
        self.useless_total += 1
        if repeated:
            # Deliberate repetition burns patience twice as fast.
            self.useless_streak += 1

        if self.useless_streak >= MAX_USELESS:
            return self._result("abort", canned(self.language, "abort"), kind=kind)

        return self._result("ask", self._nudge(self.language, kind, repeated), kind=kind)

    def _start_build(self, forced: bool, readiness: int, kind: str) -> dict:
        reply = canned(self.language, "forced") if forced else ""
        return self._result("build", reply, kind=kind, readiness=readiness,
                            forced=forced)

    def _add_part(self, text: str) -> None:
        cleaned = " ".join(text.split())
        if cleaned and cleaned not in self.parts:
            self.parts.append(cleaned)
        self.useless_streak = 0

    # ── the decision ─────────────────────────────────────────────────

    def feed(self, message: str) -> dict:
        raw = (message or "").strip()
        self.turn += 1
        if raw:
            self.exchanges.append(("user", raw))

        # Track the user's language, but do not let a stray "ok" flip it.
        detected = detect_language(raw)
        if raw and (not self.parts or is_substantive(raw)):
            self.language = detected

        norm = normalize(raw)
        repeats = 0
        if norm:
            repeats = self.seen.get(norm, 0)
            self.seen[norm] = repeats + 1
        repeated = repeats >= 1

        kind = screen_message(raw)

        if kind == "quit":
            return self._result("quit", canned(self.language, "bye"), kind="quit")

        # Spamming one identical line is a decision, not an accident.
        if repeats + 1 >= MAX_REPEATS and kind in USELESS_KINDS:
            return self._result("abort", canned(self.language, "abort"), kind=kind)

        if kind == "force":
            if self.parts:
                return self._start_build(True, local_readiness(self.description), "force")
            return self._register_useless("greeting", repeated)

        if kind in USELESS_KINDS:
            return self._register_useless(kind, repeated)

        # ── the message might carry a project ────────────────────────
        assessment = None
        if self.use_model and self.useless_streak < _MODEL_PATIENCE:
            try:
                assessment = assess_with_model(
                    raw, self.history_digest(), self.description
                )
            except AIError:
                assessment = None  # fall through to the local judgement

        if assessment:
            if assessment["language"]:
                self.language = assessment["language"]
            kind = assessment["kind"]

            if kind == "quit":
                return self._result("quit", canned(self.language, "bye"), kind="quit")
            if kind in USELESS_KINDS:
                reply = assessment["reply"] or self._nudge(self.language, kind, repeated)
                outcome = self._register_useless(kind, repeated)
                if outcome["action"] == "ask" and assessment["reply"] and not repeated:
                    return self._result("ask", reply, kind=kind)
                return outcome

            self._add_part(raw)
            readiness = max(assessment["readiness"], local_readiness(self.description))
        else:
            substantive = kind == "signal" or is_substantive(raw) or bool(self.parts)
            if not substantive:
                return self._register_useless("nonsense", repeated)
            self._add_part(raw)
            readiness = local_readiness(self.description)
            kind = "project" if readiness >= READY_SCORE else "partial"

        if readiness >= READY_SCORE:
            return self._start_build(False, readiness, kind)

        # Not enough yet - but the questioning is bounded.
        if self.clarify_rounds >= MAX_CLARIFY_ROUNDS:
            return self._start_build(True, readiness, kind)

        self.clarify_rounds += 1
        reply = (assessment or {}).get("reply") or canned(self.language, "partial")
        return self._result("ask", reply, kind="partial", readiness=readiness)
