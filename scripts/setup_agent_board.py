#!/usr/bin/env python3
"""Bootstrap the LAZARUS GitHub agent board (idempotent).

Does:
  1. labels: agent:A..D + status:ready/in-progress/in-review/blocked/done
  2. milestones: فاز ۰..۸
  3. assign issues #6-#20 to milestones
  4. apply agent labels + status:ready on C1 cards
  5. post assignment comments on #7-#20 (marker-guarded)
  6. update TRACKER #6 body with the agent-board section (marker-guarded)

Re-run safe: every step checks existing state first.
"""
import json
import subprocess
import urllib.request
import urllib.error

REPO = "MohannaFateh/Lazarus-CMS"
CWD = "/home/z/my-project/lazarus-review/github-latest"
API = f"https://api.github.com/repos/{REPO}"

url = subprocess.run(["git", "remote", "get-url", "origin"], capture_output=True, text=True, cwd=CWD).stdout.strip()
TOKEN = url.split("://")[1].split("@")[0].split(":")[1]


def api(method, path, payload=None, ok=(200, 201)):
    req = urllib.request.Request(
        f"{API}{path}",
        data=json.dumps(payload).encode() if payload is not None else None,
        method=method,
        headers={"Authorization": f"token {TOKEN}", "Accept": "application/vnd.github+json"},
    )
    try:
        with urllib.request.urlopen(req) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        print(f"  ! HTTP {e.code} on {method} {path}: {e.read().decode()[:150]}")
        return None


def ensure_labels():
    want = {
        "agent:A": ("0969da", "مالک: ایجنت A — ناحیهٔ زبان/کامپایل + هماهنگی"),
        "agent:B": ("1a7f37", "مالک: ایجنت B — ناحیهٔ blueprint/زیرساخت تست"),
        "agent:C": ("bf8700", "مالک: ایجنت C — ناحیهٔ چرخهٔ محصول/اجرا"),
        "agent:D": ("8250df", "مالک: ایجنت D — ناحیهٔ وب/زیرساخت/امنیت"),
        "status:ready": ("a2eeef", "قابل شروع — بدون تصمیم مسدود"),
        "status:in-progress": ("dbab09", "claim شده — برنچ فعال"),
        "status:in-review": ("7057ff", "PR باز است — منتظر بازبینی"),
        "status:blocked": ("d73a4a", "منتظر تصمیم مالک پروژه (memo روی Issue)"),
        "status:done": ("0e8a16", "merge شد"),
    }
    have = {l["name"] for l in api("GET", "/labels?per_page=100") or []}
    for name, (color, desc) in want.items():
        if name in have:
            print(f"  = label {name}")
        elif api("POST", "/labels", {"name": name, "color": color, "description": desc}):
            print(f"  + label {name}")


def ensure_milestones():
    titles = ["فاز ۰ — هم‌آوری تیم", "فاز ۱ — فوریت‌های C1", "فاز ۲ — گاردها و CI",
              "فاز ۳ — اقتصاد بودجه", "فاز ۴ — گیت‌های صحت", "فاز ۵ — وب و امنیت",
              "فاز ۶ — مرده‌زدایی", "فاز ۷ — معماری", "فاز ۸ — build زنده"]
    have = {m["title"]: m["number"] for m in api("GET", "/milestones?state=all&per_page=100") or []}
    out = {}
    for t in titles:
        if t in have:
            out[t] = have[t]
            print(f"  = milestone {t} (#{have[t]})")
        else:
            m = api("POST", "/milestones", {"title": t})
            out[t] = m["number"] if m else None
            print(f"  + milestone {t} -> {out[t]}")
    return out


MILESTONE_OF = {13: 0, 7: 1, 8: 1, 9: 1, 10: 1, 11: 1, 12: 1, 14: 2, 15: 3, 16: 4, 17: 5, 18: 6, 19: 7, 20: 8}
AGENT_LABELS = {7: ["agent:B"], 8: ["agent:D"], 9: ["agent:C"], 10: ["agent:D"], 11: ["agent:A"], 12: ["agent:D"],
                13: ["agent:A"], 14: ["agent:A", "agent:B", "agent:C", "agent:D"], 15: ["agent:A", "agent:B", "agent:C"],
                16: ["agent:A", "agent:C"], 17: ["agent:A", "agent:B", "agent:D"], 18: ["agent:A", "agent:B"],
                19: ["agent:A", "agent:B", "agent:C"], 20: ["agent:A", "agent:B", "agent:C", "agent:D"]}
READY = [7, 8, 9, 10, 11, 12]


def assign_board(milestones):
    titles = ["فاز ۰ — هم‌آوری تیم", "فاز ۱ — فوریت‌های C1", "فاز ۲ — گاردها و CI",
              "فاز ۳ — اقتصاد بودجه", "فاز ۴ — گیت‌های صحت", "فاز ۵ — وب و امنیت",
              "فاز ۶ — مرده‌زدایی", "فاز ۷ — معماری", "فاز ۸ — build زنده"]
    issues = {i["number"]: i for i in api("GET", "/issues?state=open&per_page=100") or []}
    for num, midx in MILESTONE_OF.items():
        if num not in issues:
            print(f"  ! issue #{num} not open — skip")
            continue
        cur_ms = (issues[num].get("milestone") or {}).get("number")
        want_ms = milestones.get(titles[midx])
        if cur_ms == want_ms:
            print(f"  = #{num} milestone ok")
        elif want_ms and api("PATCH", f"/issues/{num}", {"milestone": want_ms}, ok=(200,)):
            print(f"  + #{num} -> {titles[midx]}")
        have_lbl = {l["name"] for l in issues[num]["labels"]}
        add = [l for l in AGENT_LABELS.get(num, []) if l not in have_lbl]
        if add and api("POST", f"/issues/{num}/labels", {"labels": add}):
            print(f"  + #{num} labels {add}")
        if num in READY and "status:ready" not in have_lbl:
            if api("POST", f"/issues/{num}/labels", {"labels": ["status:ready"]}):
                print(f"  + #{num} status:ready")


REF = "پروتکل: `docs/AGENT_WORKFLOW.md` • شرح کامل: `docs/TASKS.md` • پرامپت شروع: `prompts/agent-<X>.md`"
RING = "چرخهٔ بازبینی: B→A، C→B، D→C، A→D • هر ۶ PR فاز ۱ بازبینی دوم از A (هماهنگ‌کننده)."

C1 = {
    7: ("B", "C", "✅ آمادهٔ شروع — بالاترین اولویت تیم", "T1.1 توقف واقعی proposal/blueprint"),
    8: ("D", "A", "✅ آمادهٔ شروع (memo ج۱۶ داخل PR)", "T1.2 مرز اعتماد تولیدی↔ادمین + بستن خروج کلید"),
    9: ("C", "D", "⏸ اول memo تصمیم (پیوست ج سؤال ۱۱) سپس اجرا", "T1.3 حفظ progress در recompile"),
    10: ("D", "A", "✅ آمادهٔ شروع", "T1.4 ایمن‌سازی runtime.stop (PID recycling)"),
    11: ("A", "B", "✅ آمادهٔ شروع", "T1.5 قفل رگرسیون CSRF و امنیت وب"),
    12: ("D", "A", "⏸ کارت Active Model ✅ / اسلایدهای login پس از memo (ج۲۱)", "T1.6 صداقت UI باقی‌مانده"),
}

EPIC = {
    13: [("T0.1", "مالک پروژه", "merge PRهای #1–#5"), ("T0.2", "تیم کامل — راهبر A", "جلسهٔ جمع‌بندی + ۲۶ سؤال پیوست ج"),
         ("T0.3", "مالک پروژه", "branch protection"), ("T0.4", "مالک پروژه", "rotate توکن"), ("T0.5", "A", "نام بازبین‌ها در REVIEW_PLAN")],
    14: [("T2.1", "B", "خودآزمایی به CI"), ("T2.2", "A", "بازنویسی تسولوژی"), ("T2.3", "C", "پوشش editor و گیت‌ها"),
         ("T2.4", "C", "تست جدولی واژگان گیت"), ("T2.5", "D", "تصمیم import_check کامل (memo ج۲۴)")],
    15: [("T3.1", "B", "refund calls_used"), ("T3.2", "B", "گیت attempts context/architecture"), ("T3.3", "C", "attempts برای VERIFY"),
         ("T3.4", "C", "سیاست retirement (memo ج۱۳)"), ("T3.5", "C", "بستهٔ اقتصاد toolchain/repair"), ("T3.6", "A", "صداقت quick (memo ج۱۷)")],
    16: [("T4.1", "C", "چهار پچ گیت import/decorator"), ("T4.2", "C", "گریت سطح-ماژول"), ("T4.3", "C", "تصمیم کلاس A/F (memo ج۲۳)"),
         ("T4.4", "A", "تکلیف گیت usecase (memo ج۲)"), ("T4.5", "A", "شفافیت حذف‌ها و هیوریستیک‌ها")],
    17: [("T5.1", "D", "کوکی/استقرار (memo ج۲۰)"), ("T5.2", "D", "هاردنینگ auth"), ("T5.3", "D", "هویت پایدار مدل‌ها (memo ج۱۴)"),
         ("T5.4", "D", "کاتالوگ خطا"), ("T5.5", "D", "بهداشت state/حافظه"), ("T5.6", "D", "lifecycle سایت زنده (memo ج۲۲)"),
         ("T5.7", "A", "DEFAULT_URL fail-closed (memo ج۵)"), ("T5.8", "B", "فونت self-host")],
    18: [("T6.1", "B", "حذف مرده‌های تأییدشده (proposal_runner: memo ج۱۲)"), ("T6.2", "A", "تکلیف demo (memo ج۱۸)"),
         ("T6.3", "B", "اعداد افسانه‌ای ۸۱/۷۵"), ("T6.4", "B", "اسناد نادرست + skills.md")],
    19: [("T7.1", "B", "تجزیهٔ blueprint_engine (پس از T2.1)"), ("T7.2", "C", "واژگان مشترک گیت‌ها"), ("T7.3", "A", "ابزارهای مشترک"),
         ("T7.4", "A", "پروفایل‌محوری (memo ج۱)"), ("T7.5", "A", "determinism program.json"), ("T7.6", "A", "قرارداد ISA"),
         ("T7.7", "A", "ثابت‌های جادویی (env: memo ج۴)"), ("T7.8", "A", "ادغام admin در EMIT_PAGE (memo)"),
         ("T7.9", "B", "مالکیت فیکسچرها (memo ج۷/ج۸)"), ("T7.10", "C", "editor undo (memo ج۲۶)"),
         ("T7.11", "C", "بهداشت session"), ("T7.12", "B", "بهداشت builder/runner")],
    20: [("T8.1", "C", "موازی‌سازی/کش (پس از فاز ۲)"), ("T8.2", "تیم کامل — راهبر A", "اولین build زنده (نیازمند کلید مالک)"),
         ("T8.3", "همه — هر ایجنت C1های خودش", "ممیزی نهایی ۶ C1 روی محیط واقعی")],
}


def comment_body(num):
    lines = ["<!-- agent-board:v1 -->", f"**تخصیص ایجنت‌ها** — {REF}", "", RING, ""]
    if num in C1:
        owner, rev, status, task = C1[num]
        lines += [f"| تسک | مالک | بازبین | وضعیت شروع |", f"|-----|------|--------|--------------|",
                  f"| {task} | **agent:{owner}** | agent:{rev} | {status} |", ""]
    else:
        lines += ["| تسک | مالک | شرح |", "|-----|------|-----|"]
        lines += [f"| {t} | agent:{a} | {d} |" for t, a, d in EPIC[num]]
        lines += [""]
    lines.append("ادعای کار: کامنت `/claim` + برچسب `status:in-progress`. مسدود: `status:blocked` + memo تصمیم. جزئیات: AGENT_WORKFLOW.md §3–4.")
    return "\n".join(lines)


def post_comments():
    have = {c["body"][:40] for c in []}
    for num in list(C1) + list(EPIC):
        comments = api("GET", f"/issues/{num}/comments?per_page=100") or []
        if any("<!-- agent-board:v1 -->" in (c.get("body") or "") for c in comments):
            print(f"  = #{num} comment exists")
            continue
        if api("POST", f"/issues/{num}/comments", {"body": comment_body(num)}):
            print(f"  + #{num} assignment comment")


TRACKER_MARK = ("<!-- AGENT-BOARD-START -->",
                "<!-- AGENT-BOARD-END -->")


def tracker_section():
    rows = []
    for x, zone, tasks in [("A", "زبان/کامپایل + هماهنگی", "T0.5، T1.5، T2.2، T3.6، T4.4، T4.5، T5.7، T6.2، T7.3–T7.8"),
                           ("B", "blueprint/زیرساخت تست", "T1.1، T2.1، T3.1، T3.2، T5.8، T6.1، T6.3، T6.4، T7.1، T7.9، T7.12"),
                           ("C", "چرخهٔ محصول/اجرا", "T1.3، T2.3، T2.4، T3.3–T3.5، T4.1–T4.3، T7.2، T7.10، T7.11، T8.1"),
                           ("D", "وب/زیرساخت/امنیت", "T1.2، T1.4، T1.6، T2.5، T5.1–T5.6")]:
        rows.append(f"| agent:{x} | {zone} | {tasks} | `prompts/agent-{x}.md` |")
    body = "\n".join([
        TRACKER_MARK[0], "## 🤖 بورد ایجنت‌ها (A/B/C/D)", "",
        "**پروتکل برداشتن کار:** [`docs/AGENT_WORKFLOW.md`](../blob/main/docs/AGENT_WORKFLOW.md) — claim با `/claim`، "
        "برچسب‌های `agent:*` و `status:*`، برنچ `agent/<X>/T<id>-<slug>`، PR با `Closes #N`.", "",
        "| ایجنت | ناحیه | تسک‌ها | پرامپت شروع |", "|---|---|---|---|", *rows, "",
        f"**مالک پروژه:** T0.1 (merge PRهای #1–#5)، T0.3 (branch protection)، T0.4 (rotate توکن) — Issue #13. "
        f"**تیمی:** T0.2 (جلسهٔ تصمیم)، T8.2 (build زنده)، T8.3 (ممیزی C1).", "",
        "وضعیت: برچسب `status:blocked` = منتظر تصمیم شما (memo روی Issue). فازها = Milestoneها.",
        REF, RING, TRACKER_MARK[1],
    ])
    return body


def update_tracker():
    issue = api("GET", "/issues/6")
    if not issue:
        return
    body = issue["body"] or ""
    s, e = TRACKER_MARK
    if s in body:
        pre = body[:body.index(s)]
        post = body[body.index(e) + len(e):]
        new = pre + tracker_section() + post
    else:
        new = body + "\n\n" + tracker_section()
    if api("PATCH", "/issues/6", {"body": new}, ok=(200,)):
        print("  + tracker #6 body updated")


if __name__ == "__main__":
    print("== labels =="); ensure_labels()
    print("== milestones =="); ms = ensure_milestones()
    print("== board =="); assign_board(ms)
    print("== comments =="); post_comments()
    print("== tracker =="); update_tracker()
    print("done.")
