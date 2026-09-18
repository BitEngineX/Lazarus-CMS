# پیوست ۱ — دایجست عامل‌های کدنویس (منبع شروع R1)

> **یادداشت هماهنگ‌کننده:** این دایجست با جستجوی زنده وب (۳۲ کوئری، ۲۰۲۶-۰۹) تهیه شده و به انگلیسی است، چون نقل‌قول‌ها و ارجاعات مستقیم از منابع انگلیسی‌اند و ترجمهٔ مجدد خطر تحریف ارجاع دارد. تحلیل، مقایسه و سنتز فارسی در گزارش خودت (R1) نوشته می‌شود. اعدادِ «تأییدنشده» را دوباره راستی‌آزمایی کن.

---

# Digest 1: Open-Source Coding/Engineering Agents + Agentic Patterns

*Research compiled 2026-09-18 via live web search. All numbers trace to a search result snippet or the linked page; anything not verifiable is marked "unverified."*

## 1. OpenHands (formerly OpenDevin) — All Hands AI

**(a) What:** Open-source platform/agent for autonomous software development; began March 12, 2024 as OpenDevin, now maintained by All Hands AI (MIT license) (openhands.dev journey). **(b) Architecture:** collaboration via an **event-streaming mechanism** rather than a single orchestrator agent; agents (notably **CodeAct**, which acts by writing/executing Python) work against sandboxed environments (Docker runtime with shell; the platform paper also covers web browsing and code execution) (OpenHands ICLR paper, openreview.net); the newer **OpenHands Software Agent SDK** (arXiv, Nov 5, 2025) defines an *event-sourced state model with deterministic replay, immutable agent configuration, and a typed tool system with MCP support* (arxiv.org). **(c) Signature mechanisms:** the **condenser** keeps conversations bounded while preserving essential info (openhands.dev, Apr 9, 2025); **microagents** are keyword-triggered skills/instructions (repo-level always-on via `AGENTS.md`, `CLAUDE.md`, `.openhands/microagents/repo.md`) (docs.openhands.dev); a trained **critic model** picks the best of multiple agent attempts (blog, Apr 17, 2025). **(d) Weaknesses:** heavy token burn — typical sessions 50k–200k tokens, ~$0.15–$0.60/task per one review; reproduction complaints about claimed SWE-bench scores (vibecoding.app; GitHub issue). **(e) Activity:** ~38.8k stars at v0.38 (May 2025) growing to **70k+ stars, 490+ contributors** in 2026 coverage (securityboulevard.com); exact latest main-repo release unverified. **(f) Benchmarks:** CodeAct v2.1 reported **53% on SWE-bench Verified** (docs-reported; see reproduction issue); Apr 17, 2025 critic+inference-scaling run "tops the SWE-Bench Verified leaderboard" (exact % not shown in retrieved snippet — unverified). **(g)** URLs: openhands.dev, openreview.net, docs.openhands.dev, arxiv.org (SDK).

## 2. SWE-agent & mini-SWE-agent — Princeton NLP

**(a)** Research agent that turns LMs into software engineers fixing real GitHub issues (github.com/SWE-agent). **(b)/(c)** Core thesis: the **Agent-Computer Interface (ACI)** matters as much as the model — a custom ACI "significantly enhances an agent's ability to create and edit code files, navigate entire repositories" (NeurIPS 2024 paper, cited by 2,628). Minimal, purpose-built tools (linter-integrated editing, curated file-viewer) beat dumping raw bash on the model. **mini-SWE-agent** proves the radical end of this: **65% on SWE-bench Verified in ~100 lines of Python** using essentially just a plain shell — "the power of a simple idea" (swe-agent.com). **(d) Weaknesses:** scaffold-bound; the team's own minimality argument implies heavy config scaffolds age poorly. **(e) Activity:** ~19.0k stars; SWE-agent 1.0 released Feb 13, 2025 (SoTA on SWE-bench Light), "SWE-agent 1.0 + Claude 3.7 SoTA on SWE-bench Verified" Feb 25, 2025. **(f)** mini-SWE-agent: **65% SWE-bench Verified**; at launch in 2024 the original got ~12% with GPT-4 (HN). **(g)** swe-agent.com, proceedings.neurips.cc, github.com/princeton-nlp/SWE-agent, hal.cs.princeton.edu.

## 3. Aider — Paul Gauthier

**(a)** Apache-2.0 terminal pair-programmer. **(b)** Not a free-form agent: an edit→lint→test→commit loop. **(c)** **Repo-map**: tree-sitter parse + PageRank-style ranking produces a compressed, ranked map of the codebase; **three edit formats** (diff / udiff / whole-file) with auto-selection; **auto-lint/auto-test**: runs linter and tests after every edit and feeds failures straight back for fixing (`--auto-lint`, `--auto-test`, `--lint-cmd`, `--test-cmd`); git-native auto-commits per change. **(d)** Repo-map fragility on some languages (TS crash issue, Mar 2025). **(e)** **40,712–41,600+ stars**, 5.3M+ PyPI installs; actively released; aider writes "70–80% of the new code in each release" of itself (aider.chat). **(f)** Aider **Polyglot benchmark**: R1+Sonnet (architect/editor) SOTA 64.0% (Jan 24, 2025); Claude 3.7 Sonnet 60.4%. **(g)** aider.chat, github.com/Aider-AI/aider.

## 4. smolagents — Hugging Face

**(a)** Barebones agent library, introduced Dec 31, 2024. **(b)** Agent logic fits in **~1,000 lines**; **CodeAgent** writes its actions as Python code that is executed, versus the standard **ToolCallingAgent** that emits JSON tool-call blobs (HF blog). **(c)** Agents "write python code to call tools and orchestrate other agents" — agents-as-tools composition is first-class. **(d)** Executing LLM-written code demands sandboxing; complex deployments want more structure than "barebones". **(e)** **~27k stars by mid-2026** (spheron.network). **(f)** No headline benchmark in retrieved snippets — unverified. **(g)** huggingface.co/blog/smolagents, github.com/huggingface/smolagents.

## 5. Hermes — Nous Research

"Hermes" today is **three distinct things**: **(1) Hermes 3** (Aug 2024): fine-tunes of Llama 3.1 8B/70B/405B on mostly synthetic data, emphasizing "more powerful and reliable function calling and structured outputs" and agentic capabilities. **(2) Hermes 4** (latest LLM line, released ~Aug 25–26, 2025): a family of **hybrid reasoning** models — 14B (Qwen3-14B base, **Apache 2.0**), 70B and 405B (Llama-3.1 base, released Aug 26, 2025) — trained with synthetic data generation, rejection sampling, and length control (Hermes 4 Technical Report, arXiv). Strong for agentic use because of hybrid toggleable reasoning plus the Hermes line's hallmark reliable function calling/structured output; 70B/405B license not explicitly confirmed in retrieved snippets (unverified). **(3) Hermes Agent** (github.com/NousResearch/hermes-agent, launched Feb 2026): an open-source, **MIT-licensed** self-improving CLI agent — "the only agent with a built-in learning loop — it creates skills from experience, improves them during use," with **persistent memory** (MEMORY.md/USER.md + state.db), pluggable memory backends, and a Windows installer bundling Git Bash (hermes-agent.nousresearch.com). A companion repo, hermes-agent-self-evolution, uses DSPy+GEPA to auto-evolve its skills/tool descriptions. Stars: one blog claims ~97k (Apr 2026) — single source, unverified. **This matters for LAZARUS: the owner-named "Hermes" is both a function-calling-strong open model line and a skill-creating, memory-backed agent product.**

## 6. Claude Code harness patterns (closed-source, influential)

Worth stealing regardless of model: **subagents** run tasks in isolated contexts with their own prompts; **hooks** are deterministic user-defined commands at lifecycle events (e.g., SubagentStart/Stop) to "enforce project rules" (code.claude.com); **CLAUDE.md** is always loaded — keep it small, project context only; **plan mode** for reviewing a plan before uncertain/multi-file changes. Rule of thumb: enforced rules → hooks; contextual knowledge → skills/files; delegation boundaries → subagents.

## 7. Design patterns

- **ReAct** (Yao et al., 2022, Princeton+Google): interleave reasoning traces with actions + environment feedback; cited by 15,617 (arxiv.org/abs/2210.03629).
- **Reflexion** (2023): verbal self-reflection stored in episodic memory to retry failed trials; ReAct+Reflexion solved 130/134 HumanEval tasks (promptingguide.ai).
- **Tree of Thoughts** (2023): generalizes CoT into search — generate, evaluate, and explore multiple reasoning branches (arxiv.org/abs/2305.10601).
- **Voyager** (NVIDIA/Caltech, 2023, cited by 3,429): GPT-4 Minecraft agent with automatic curriculum + a **skill library of reusable executable code** that compounds over time — the archetype for turning a "profiles" concept into a growing skill base (arxiv.org; github.com/MineDojo/Voyager).
- **MCP** (Anthropic, Nov 25, 2024): open standard for "secure, two-way connections" between AI and tools/data; JSON-RPC 2.0 with three primitives — **tools, resources, prompts** (modelcontextprotocol.io spec). Adopted by OpenAI, Microsoft, Google, positioning it as the de-facto AI-tool standard (thenewstack.io, Dec 7, 2025).

## 8. Anthropic, "Building Effective Agents" (Dec 19, 2024)

Distinguishes **workflows** (predefined code paths orchestrate LLM calls) from **agents** (the LLM dynamically directs its own process and tool use). Five workflow patterns: **prompt chaining** (sequential steps with gates), **routing** (classify then dispatch), **parallelization** (concurrent calls, voting/aggregation), **orchestrator-workers** (a planner delegates to worker LLMs), **evaluator-optimizer** (generator + critic loop) (anthropic.com/engineering/building-effective-agents). Its headline advice is to start with the simplest thing that works — a single well-prompted LLM call — and add agentic complexity only when measurably needed.

## Lessons for a fixed-ISA website-builder

- **Keep the ISA, add an ACI.** SWE-agent's lesson: interface design beats model cleverness — audit the 27 opcodes for linter-integrated edits, bounded views, and cheap verification exactly like curated ACI tools.
- **Radical minimality is credible.** mini-SWE-agent's 65% in ~100 lines says a plain loop over "emit ISA program → execute → observe errors" is a legitimate baseline before any fancy loop.
- **Your executor is already a Python CodeAgent substrate.** smolagents shows "actions = code" is the most token-efficient and composable action space; LAZARUS opcodes are the sandboxed equivalent.
- **Convert profiles into a Voyager skill library.** Make profiles learned, versioned, retrievable skills with metadata, so each build compounds (memory.json → skill index).
- **Add a condenser + microagents to the pipeline stages.** OpenHands proves bounded context (condenser) and keyword-triggered instruction snippets (microagents ≈ CLAUDE.md) are cheap, high-leverage context management.
- **Insert one evaluator-optimizer loop.** Anthropic's simplest agentic upgrade: a critic pass over Blueprint/ASM before execution, plus Reflexion-style retries that store a written lesson in memory.json.
- **Expose MCP servers for tools.** MCP is the adoption winner; wrapping the executor/proposal stages as MCP tools future-proofs external integrations.
- **Instrument tokens/cost per stage.** OpenHands' main criticism is unbounded token burn; budget gates per pipeline stage keep a deterministic pipeline affordable.
