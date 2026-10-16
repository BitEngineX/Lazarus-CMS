# نقشهٔ کامل پروژه LAZARUS-CMS (project-map)

> تولیدشده در بازبینی عمیق ۴-ناحیه‌ای (Agent A/B/C/D zones) · commit `00c699e` · tag `v5.13.3` · تاریخ 2026-10-16

> پوشش: **۱۳۹ از ۱۳۹ فایل tracked** — هیچ فایلی جا نمانده است.


## این چیست؟

این پوشه آینهٔ کامل ساختار ریپو است که برای **هر تک‌تک فایل‌های پروژه** یک سند markdown مستقل دارد.
قاعدهٔ نام‌گذاری: به انتهای «نام کامل فایل» یک `.md` اضافه شده و مسیر پوشه‌ها عیناً حفظ شده است:

| فایل اصلی | سند آن |
|---|---|
| `src/lazarus/modules/toolchain.py` | `project-map/src/lazarus/modules/toolchain.py.md` |
| `README.md` | `project-map/README.md.md` |
| `pyproject.toml` | `project-map/pyproject.toml.md` |

هر سند ۸ بخش اجباری دارد:
1. **شناسنامه** — مسیر، خطوط واقعی، نوع، نقش یک‌خطی
2. **جایگاه در معماری** — کجای پایپ‌لاین `chat → Proposal → Blueprint → ISA → ASM → executor → website`
3. **وابستگی‌ها** — هر import حتی داخل تابع
4. **ثابت‌ها و متغیرهای سطح ماژول** — بدون استثنا، dictهای بزرگ با کلیدهای درونی
5. **کلاس‌ها و توابع** — هر کلاس/تابع/متد با امضا، شمارهٔ خط، منطق گام‌به‌گام
6. **پوشش ترتیبی فایل** — جدول «خطوط X–Y» از خط ۱ تا آخر بدون شکاف
7. **بازبینی سخت‌گیرانه** — باگ بالقوه/کد مرده/ریسک/بدهی فنی با شمارهٔ خط
8. **اتصال‌ها** — چه کسی این فایل را مصرف می‌کند و این فایل چه چیزی را

## آمار

- فایل‌های مستندشده: **۱۳۹**
- خطوط سورس پوشش‌داده‌شده: **40828**
- حجم کل مستندها: **3.0 MB** (139 فایل md)
- یافته‌های سخت‌گیرانهٔ تجمیع‌شده: `_REVIEW_FINDINGS.md`

| ناحیه | مسئول مستندسازی | فایل | خط سورس |
|---|---|---|---|
| A | ناحیهٔ web + blueprint-core + tests مرتبط | 38 | 10194 |
| B | ناحیهٔ docs + assembler/isa/lib + session + tests مرتبط | 35 | 10214 |
| C | ناحیهٔ ریشه + core + compiler/proposal + executor/repair + tests مرتبط | 29 | 10203 |
| D | ناحیهٔ .github/prompts + blueprint_stages/test_runner + quickbuild/runtime + tests مرتبط | 37 | 10217 |

## پراکندگی فایل‌ها در ریشه‌ها

| مسیر ریشه | تعداد فایل |
|---|---|
| `src/` | 61 |
| `tests/` | 34 |
| `prompts/` | 16 |
| `docs/` | 15 |
| `<root>/` | 7 |
| `research/` | 3 |
| `.github/` | 2 |
| `scripts/` | 1 |

## راهنمای مطالعه (برای ورود رسمی به پروژه)


ترتیب پیشنهادی برای شناخت کل سیستم:
1. `README.md.md` و `pyproject.toml.md` — هویت و بسته‌بندی
2. `src/lazarus/core/config.py.md` و `src/lazarus/core/memory.py.md` — پیکربندی و حافظه
3. `src/lazarus/web/app.py.md` — همهٔ routeهای بک‌اند
4. `src/lazarus/modules/session.py.md` — قلب state و گفتگو
5. زنجیرهٔ موتور: `engine/proposal_engine.py.md` → `engine/blueprint_engine.py.md` → `engine/blueprint_stages.py.md` → `engine/compiler_engine.py.md` → `engine/assembler.py.md`
6. `engine/isa.py.md` + `engine/lib.py.md` — قراردادها و بودجه‌ها
7. `modules/executor.py.md` + `modules/toolchain.py.md` + `modules/runtime.py.md` — اجرا و تعمیر
8. تست‌ها: `tests/conftest.py.md` سپس هر `tests/*.py.md`
9. یافته‌های کلیدی: `_REVIEW_FINDINGS.md`

## ایندهٔ کامل (۱۳۹ فایل)

| مسیر فایل اصلی | خط سورس | ناحیه | حجم سند |
|---|---|---|---|
| `.github/pull_request_template.md` | 28 | D | 9 KB |
| `.github/workflows/ci.yml` | 30 | D | 9 KB |
| `.gitignore` | 18 | C | 10 KB |
| `ANALYSIS_CORE_MODULES.md` | 457 | C | 19 KB |
| `CONTRIBUTING.md` | 67 | C | 10 KB |
| `LICENSE` | 21 | C | 8 KB |
| `README.md` | 53 | C | 10 KB |
| `docs/AGENT_BRIEFING.md` | 204 | B | 21 KB |
| `docs/AGENT_WORKFLOW.md` | 121 | B | 18 KB |
| `docs/REVIEW_PLAN.md` | 176 | B | 20 KB |
| `docs/T8.2_LIVE_BUILD_PLAYBOOK.md` | 98 | B | 21 KB |
| `docs/TASKS.md` | 457 | B | 39 KB |
| `docs/fast-mode-spec.md` | 85 | B | 19 KB |
| `docs/reviews/.gitkeep` | 0 | B | 5 KB |
| `docs/reviews/crosscheck-A.md` | 89 | B | 20 KB |
| `docs/reviews/zone-1.md` | 100 | B | 19 KB |
| `docs/reviews/zone-2-crosscheck.md` | 177 | B | 31 KB |
| `docs/reviews/zone-2.md` | 68 | B | 22 KB |
| `docs/reviews/zone-3-crosscheck.md` | 79 | B | 28 KB |
| `docs/reviews/zone-3.md` | 158 | B | 28 KB |
| `docs/reviews/zone-4-crosscheck.md` | 79 | B | 32 KB |
| `docs/reviews/zone-4.md` | 166 | B | 37 KB |
| `lazarus-deep-analysis.md` | 561 | C | 22 KB |
| `prompts/agent-A-fastmode.md` | 40 | D | 13 KB |
| `prompts/agent-A-phase2.md` | 50 | D | 13 KB |
| `prompts/agent-A-research.md` | 69 | D | 12 KB |
| `prompts/agent-A.md` | 80 | D | 13 KB |
| `prompts/agent-B-fastmode.md` | 33 | D | 12 KB |
| `prompts/agent-B-phase2.md` | 47 | D | 12 KB |
| `prompts/agent-B-research.md` | 64 | D | 12 KB |
| `prompts/agent-B.md` | 75 | D | 11 KB |
| `prompts/agent-C-fastmode.md` | 38 | D | 12 KB |
| `prompts/agent-C-phase2.md` | 50 | D | 12 KB |
| `prompts/agent-C-research.md` | 64 | D | 11 KB |
| `prompts/agent-C.md` | 77 | D | 10 KB |
| `prompts/agent-D-fastmode.md` | 32 | D | 11 KB |
| `prompts/agent-D-phase2.md` | 45 | D | 11 KB |
| `prompts/agent-D-research.md` | 66 | D | 12 KB |
| `prompts/agent-D.md` | 74 | D | 10 KB |
| `pyproject.toml` | 48 | C | 10 KB |
| `research/README.md` | 71 | A | 14 KB |
| `research/_digest1_coding_agents.md` | 56 | A | 22 KB |
| `research/_digest2_frameworks_aima.md` | 61 | A | 25 KB |
| `scripts/setup_agent_board.py` | 218 | B | 21 KB |
| `src/lazarus/__init__.py` | 3 | A | 5 KB |
| `src/lazarus/__main__.py` | 92 | A | 12 KB |
| `src/lazarus/core/__init__.py` | 5 | C | 5 KB |
| `src/lazarus/core/config.py` | 294 | C | 20 KB |
| `src/lazarus/core/memory.py` | 107 | C | 12 KB |
| `src/lazarus/engine/__init__.py` | 46 | D | 9 KB |
| `src/lazarus/engine/assembler.py` | 1186 | B | 59 KB |
| `src/lazarus/engine/blueprint_engine.py` | 618 | A | 27 KB |
| `src/lazarus/engine/blueprint_runner.py` | 252 | A | 12 KB |
| `src/lazarus/engine/blueprint_stages.py` | 1863 | D | 49 KB |
| `src/lazarus/engine/blueprint_store.py` | 360 | B | 33 KB |
| `src/lazarus/engine/blueprint_units.py` | 316 | A | 17 KB |
| `src/lazarus/engine/blueprint_validate.py` | 473 | B | 30 KB |
| `src/lazarus/engine/compiler_engine.py` | 1896 | C | 50 KB |
| `src/lazarus/engine/compiler_runner.py` | 332 | C | 17 KB |
| `src/lazarus/engine/editor.py` | 475 | D | 22 KB |
| `src/lazarus/engine/gates_vocabulary.py` | 305 | C | 14 KB |
| `src/lazarus/engine/intake.py` | 670 | D | 45 KB |
| `src/lazarus/engine/isa.py` | 572 | B | 34 KB |
| `src/lazarus/engine/json/blueprint_blank.json` | 39 | A | 9 KB |
| `src/lazarus/engine/json/program_blank.json` | 32 | B | 11 KB |
| `src/lazarus/engine/json/proposal_blank.json` | 93 | C | 12 KB |
| `src/lazarus/engine/lib.py` | 889 | B | 45 KB |
| `src/lazarus/engine/paths.py` | 76 | B | 11 KB |
| `src/lazarus/engine/profiles/__init__.py` | 39 | D | 14 KB |
| `src/lazarus/engine/profiles/flask_react_sqlite.py` | 659 | C | 29 KB |
| `src/lazarus/engine/profiles/quick.py` | 44 | B | 10 KB |
| `src/lazarus/engine/proposal_engine.py` | 1453 | C | 71 KB |
| `src/lazarus/engine/proposal_runner.py` | 510 | B | 36 KB |
| `src/lazarus/engine/reference_rom.py` | 1180 | A | 18 KB |
| `src/lazarus/engine/test_runner.py` | 1766 | D | 69 KB |
| `src/lazarus/modules/__init__.py` | 20 | C | 9 KB |
| `src/lazarus/modules/budget.py` | 176 | C | 20 KB |
| `src/lazarus/modules/executor.py` | 1047 | C | 59 KB |
| `src/lazarus/modules/jobs.py` | 310 | A | 17 KB |
| `src/lazarus/modules/live_edit.py` | 418 | A | 21 KB |
| `src/lazarus/modules/projects.py` | 235 | C | 27 KB |
| `src/lazarus/modules/quickbuild.py` | 539 | D | 33 KB |
| `src/lazarus/modules/repair.py` | 572 | C | 44 KB |
| `src/lazarus/modules/runtime.py` | 641 | D | 37 KB |
| `src/lazarus/modules/runtime_agent.py` | 216 | C | 25 KB |
| `src/lazarus/modules/session.py` | 1353 | B | 60 KB |
| `src/lazarus/modules/toolchain.py` | 841 | A | 29 KB |
| `src/lazarus/skills.md` | 122 | A | 10 KB |
| `src/lazarus/web/__init__.py` | 1 | A | 3 KB |
| `src/lazarus/web/app.py` | 1176 | A | 60 KB |
| `src/lazarus/web/static/fonts/JetBrainsMono-Variable.woff2` | باینری | A | 11 KB |
| `src/lazarus/web/static/fonts/README.md` | 16 | A | 14 KB |
| `src/lazarus/web/static/fonts/SpaceGrotesk-Variable.ttf` | باینری | A | 9 KB |
| `src/lazarus/web/static/fonts/Vazirmatn-Variable.ttf` | باینری | A | 10 KB |
| `src/lazarus/web/static/fonts/fonts.css` | 36 | A | 18 KB |
| `src/lazarus/web/templates/admin.html` | 162 | A | 19 KB |
| `src/lazarus/web/templates/api_settings.html` | 296 | A | 25 KB |
| `src/lazarus/web/templates/base.html` | 227 | A | 20 KB |
| `src/lazarus/web/templates/chat.html` | 701 | A | 45 KB |
| `src/lazarus/web/templates/error.html` | 11 | A | 10 KB |
| `src/lazarus/web/templates/index.html` | 257 | A | 18 KB |
| `src/lazarus/web/templates/login.html` | 231 | A | 21 KB |
| `src/lazarus/web/templates/settings.html` | 174 | A | 17 KB |
| `src/lazarus/web/templates/setup.html` | 183 | A | 17 KB |
| `src/lazarus/web/templates/user.html` | 17 | A | 11 KB |
| `tests/conftest.py` | 118 | B | 18 KB |
| `tests/test_artifacts.py` | 132 | D | 14 KB |
| `tests/test_ask_ai.py` | 125 | D | 15 KB |
| `tests/test_blueprint_quick.py` | 503 | A | 26 KB |
| `tests/test_blueprint_split.py` | 214 | B | 17 KB |
| `tests/test_brief_guarantees.py` | 147 | A | 14 KB |
| `tests/test_budget_gates.py` | 178 | B | 18 KB |
| `tests/test_cleanup.py` | 59 | D | 11 KB |
| `tests/test_config.py` | 117 | C | 18 KB |
| `tests/test_editor.py` | 307 | D | 27 KB |
| `tests/test_engine_selftest.py` | 54 | B | 12 KB |
| `tests/test_executor.py` | 365 | B | 30 KB |
| `tests/test_executor_gates.py` | 194 | A | 19 KB |
| `tests/test_extract.py` | 151 | B | 19 KB |
| `tests/test_fast_mode_ui.py` | 435 | C | 33 KB |
| `tests/test_fastmode_fc.py` | 682 | C | 45 KB |
| `tests/test_fonts.py` | 53 | C | 15 KB |
| `tests/test_gate_vocabulary.py` | 162 | C | 20 KB |
| `tests/test_isa_contract.py` | 96 | A | 14 KB |
| `tests/test_match_transparency.py` | 176 | D | 18 KB |
| `tests/test_memory.py` | 44 | C | 12 KB |
| `tests/test_migration.py` | 99 | B | 17 KB |
| `tests/test_program_determinism.py` | 53 | A | 11 KB |
| `tests/test_proposal_gates.py` | 301 | B | 22 KB |
| `tests/test_quick_mode.py` | 401 | A | 26 KB |
| `tests/test_quick_stage_notes.py` | 248 | D | 19 KB |
| `tests/test_retry_visibility.py` | 311 | D | 25 KB |
| `tests/test_runner_hygiene.py` | 114 | D | 16 KB |
| `tests/test_runtime_repair.py` | 1141 | D | 56 KB |
| `tests/test_session.py` | 964 | B | 59 KB |
| `tests/test_shared_tools.py` | 75 | C | 16 KB |
| `tests/test_stop_signal.py` | 393 | D | 25 KB |
| `tests/test_web.py` | 933 | A | 52 KB |
| `tests/test_web_security.py` | 210 | D | 23 KB |
