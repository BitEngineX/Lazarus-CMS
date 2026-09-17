"""
The shared verdict layer: one vocabulary for every gate that asks the user
a yes/no/back question.

Three stacks read these tables -- the web session (`modules/session.py`), the
intake screen (`engine/intake.py`) and the CLI review loop
(`engine/proposal_runner.py`) -- and they used to carry three divergent
copies: the web session's `_YES` had 77 words, the CLI's had 39, with 9 and
13 one-sided words. The word the Arabic canned prompt told users to type
("اكتب «نعم» للتأكيد") was in the CLI table and not the web one, so the
same instruction produced a free confirmation in one stack and a paid
`apply_change` rewrite in the other (zone-3-crosscheck C1, probe-proven).

One table, one normaliser, one prompt source. A word is a verdict in every
stack or it is a verdict in none.
"""
from __future__ import annotations

import re
import unicodedata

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


def norm_set(words) -> set[str]:
    return {n for n in (normalize(w) for w in words) if n}


# ══════════════════════════════════════════════════════════════════════
#  The canonical verdict sets
# ══════════════════════════════════════════════════════════════════════
#
# The union of every word any stack understood before unification -- a word
# is a verdict everywhere now. `tests/test_gate_vocabulary.py` cross-checks
# these tables against the canned instructions that teach them.

YES = norm_set([
    "agreed", "approve", "approved", "build it", "confirm", "confirmed", 
    "continue", "deploy", "deploy it", "do it", "fine", "go", "go ahead", 
    "great", "install", "install it", "launch", "launch it", "lgtm", 
    "looks good", "ok", "okay", "perfect", "proceed", "publish", "run", 
    "run it", "set it up", "ship it", "sure", "y", "yeah", "yep", "yes", 
    "yup", "آره", "آری", "اجرا", "اجرا کن", "اجراش کن", "ادامه", 
    "ادامه بده", "ادامه بدهید", "ادامه بذه", "اره", "انتشار", "انجام بده", 
    "انجام بذه", "اوکی", "باشه", "بالا بیار", "برو", "بریم", "بساز", "بله", 
    "بلی", "تأیید", "تایید", "تاییده", "حله", "خوبه", "درست است", "درسته", 
    "دیپلوی", "دیپلوی کن", "راه انداز", "راه اندازی کن", "راه بنداز", 
    "شروع کن", "عالیه", "قبول", "منتشر کن", "موافقم", "نصب", "نصب کن", 
    "نصب کنید", "نصبش کن", "correct", "done", "good", "right", "تمام", 
    "خوب است", "عالی", "نعم", 
])

NO = norm_set([
    "abort", "cancel", "n", "nah", "never mind", "nevermind", "no", "nope", 
    "not yet", "stop", "بی خیال", "بیخیال", "توقف", "خیر", "لغو", "متوقف", 
    "نخیر", "نمی خوام", "نمیخوام", "نه", "نه خیر", "نه فعلا", "کنسل", 
    "bye", "exit", "forget it", "goodbye", "q", "quit", "الغاء", "خداحافظ", 
    "خدافظ", "خروج", "خروج از برنامه", "فعلا", "وداعا", "ولش کن", 
])

BACK = norm_set([
    "back", "change", "edit", "go back", "revise", "اصلاح", "بازگشت", 
    "برگرد", "برگردیم", "تغییر", "عقب", "عوض کن", "ویرایش", 
])

FILLER = norm_set([
    "all", "do", "is", "it", "now", "of course", "please", "thank you", 
    "thanks", "that", "then", "this", "totally", "very", "with", "است", 
    "البته", "این", "بکن", "حالا", "خب", "خیلی", "دیگه", "را", "رو", 
    "لطفا", "مرسی", "ممنون", "می کنم", "میکنم", "میکنیم", "هست", "همین", 
    "همینه", "پس", "کاملا", "کن", "کنید", "ah", "aha", "cool", "great", 
    "hah", "haha", "hehe", "hi5", "hm", "hmm", "idk", "k", "kk", "lol", 
    "maybe", "nice", "no", "nope", "oh", "ok", "okay", "okey", "sure", 
    "thx", "ty", "whatever", "xd", "yeah", "yep", "yes", "آره", "آها", 
    "اره", "اممم", "اها", "اوکی", "ایول", "باشه", "بله", "تشکر", "حله", 
    "خوب", "شاید", "نمیدونم", "نه", "هرچی", "هه", "ههه", "هههه", "چیزه", 
])


# ══════════════════════════════════════════════════════════════════════
#  The canned prompts
# ══════════════════════════════════════════════════════════════════════

CANNED = {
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
LADDER = ["greet", "again", "template", "warn"]


def lang_key(language: str) -> str:
    low = (language or "").strip().lower()
    if low.startswith(("persian", "farsi", "fa", "فارسی", "پارسی")):
        return "Persian"
    if low.startswith(("arabic", "ar", "عرب")):
        return "Arabic"
    return "English"


def canned(language: str, key: str) -> str:
    table = CANNED[lang_key(language)]
    return table.get(key, table["again"])


def review_nudge(language: str, level: int) -> str:
    """What to say when the user chats instead of reviewing the proposal."""
    return canned(language, "review1" if level <= 1 else "review2")
