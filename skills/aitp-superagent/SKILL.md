---
name: aitp-superagent
description: Scientific research & paper-development Superagent orchestration layer built on top of AITP (aitp-memory / aitp-research / aitp-verify / aitp-writing / experimental-paper-development) using DSH-Superagent's six bounded-autonomy primitives, heterogeneous Gemini 4 + Codex execution, and the unified 反重力 Superagent visual dashboard. Use for substantive paper/thesis revision, scientific figure regeneration & data-consistency gates, multi-step theoretical derivations, experimental data synthesis, independent referee/adversarial blind review, or Lean 4 / numerical research loops.
---

# AITP × DSH-Superagent Protocol (反重力 Superagent)

This skill layers DSH-Superagent's six bounded-autonomy primitives and heterogeneous **Gemini 4 × Codex** multi-model collaboration cleanly above upstream AITP (`aitp-memory`, `aitp-research`, `aitp-verify`, `aitp-writing`), backed by a **single unified visual dashboard** (`open_superagent_board`).

## 1. Multi-Model Fleet & Tiered Role Routing (Do NOT Use Just One Model!)

Both Antigravity (Gemini 4 family) and local Codex CLI expose **multiple specialized models and thinking levels**. Route each Ticket explicitly to the best-fit model + thinking effort:

### A. Codex Multi-Model Fleet (via ChatGPT Official Direct Backend)
| Model Slug | Thinking Levels | Scientific & Engineering Role |
| :--- | :--- | :--- |
| **`gpt-6.3-astra`** | `low / medium / high / xhigh / max / ultra` | **Flagship Theory & Proof Lead**: multi-step analytical derivations, tight inequality/variance bounds, subtle counterexamples, Lean 4 proofs, and Tier-3 zero-history blind reviews (`V-xx`, `high` or `xhigh`) |
| **`gpt-6.2-sol`** | `low / medium / high / xhigh / max / ultra` | **Fast Code & Numerics Workhorse**: SymPy/NumPy/SciPy check scripts, plotting, refactoring, Fast-Path self-repair (`medium` or `high`) |
| **`gpt-6.1-terra`** | `low / medium / high / xhigh / max / ultra` | **Visual & Computer-Use Specialist**: figure/plot inspection and multimodal diagnostics |
| **`gpt-6-luna`** | `low / medium / high / xhigh / max` | **Lightweight Batch Worker**: quick formatting, simple data parsing, boilerplate (`low` or `medium`) |
| *(`gpt-6.1-sol`)* | `low .. ultra` | *(Legacy previous-gen coding model; override with `-m gpt-6.3-astra` or `-m gpt-6.2-sol` on explicit dispatches)* |

### B. Antigravity (Gemini 4) Multi-Model Fleet
| Model / Tier | Thinking Levels | Scientific & Orchestration Role |
| :--- | :--- | :--- |
| **`Gemini 4 Neon` (`gemini-4-neon`)** | `low / medium / high / xhigh(Extra)` | **Router / Interactive & Memory Lead**: researcher dialogue, motivation alignment (`aitp-human-brainstorming`), `aitp-memory` navigation, Elastic Loop Tier selection (`0–3`), sole `research.md` / `STATE.md` writer |
| **`Gemini 4 Carbon` (`gemini-4-carbon`)** | `low / medium / high` | **Heavy Literature Synthesizer** (`invoke_subagent` `Model="pro"`): deep multi-paper synthesis & cross-topic alignment |
| **`Gemini 4 Hydrogen` (`gemini-4-hydrogen`)** | `low / medium / high / xhigh(Extra)` | **High-Speed Executor & Pedagogy Worker** (`invoke_subagent` `Model="flash"`, or Orchestrator executor): parallel arXiv scanning, browser lookups, intuitive beginner lesson drafts (`aitp-human-learning`) |
| **`Gemini Flash-Lite` (`flash_lite`)** | `low` | **High-Volume Indexer** (`invoke_subagent` `Model="flash_lite"`): bibliography cleanup & lightweight tagging |

**Iron Rule on Mathematical Derivations**: Never leave non-trivial multi-step algebra, general-state bounds, or subtle sign/factor proofs to Gemini solo writing. Dispatch core mathematical derivations to **`codex_dispatch(model="gpt-6.3-astra", reasoning_effort="high"|"xhigh")`** and routine numerical check scripts to **`codex_dispatch(model="gpt-6.2-sol", reasoning_effort="medium")`**.

## 2. Four-Tier Elastic Loop Routing (NEVER Force All 5 Steps!)

| Tier | `loop_mode` | When to Use | Actual Steps Executed (What is Skipped) |
| :--- | :--- | :--- | :--- |
| **Tier 0 · Direct Chat** | *(none)* | Conceptual physics discussions, motivation alignment, Q&A, indexing readings, typo/wording polish or trivial 1-file formatting edits | **0 Superagent nodes** — handle directly in the main turn. |
| **Tier 1 · Quick Code / Figure & Numerics** | `"quick_code"` | **Paper figure plotting/revision scripts**, experimental data processing, numerical scans (`gpt-6.2-sol · medium` or Gemini `gemini_ticket`) with deterministic output/data checks | **`M → T → FP`** (self-repair if `FP` fails). **Closes when `FP` passes — SKIP `V` and `INT`!** |
| **Tier 2 · Lightweight Explore / Manuscript Section** | `"explore"` | **Substantive paper/thesis section rewriting (`aitp-writing` / `experimental-paper-development`)**, literature scans (`Gemini 4 Hydrogen`), or first-pass derivations (`gpt-6.3-astra · high`) without test scripts | **`M → T`**. **Closes when `T` finishes — SKIP `FP` and `V`!** |
| **Tier 3 · Milestone Claim / Referee Audit** | `"milestone"` | **ONLY** when a new theorem, decisive bound, **core paper/thesis claim (abstract/intro/main conclusion)**, or changed scientific conclusion is being finalized or audited | **`M → T(parallel) → FP → V(gpt-6.3-astra zero-history referee blind review) → [repair] → INT`** |

## 3. Concrete Model & Thinking Effort Discipline

Every Block on the **反重力 Superagent** vertical time-tree displays **exact model name + thinking effort**:
- Always pass explicit `model` (e.g. `"gpt-6.3-astra"` or `"gpt-6.2-sol"`) and `reasoning_effort` (`"low" | "medium" | "high" | "xhigh" | "max" | "ultra"`) to `codex_dispatch` / `codex_blind_review`.
- Pass concrete `worker_model` (e.g. `"gemini-4-neon"`, `"gemini-4-hydrogen"`) and `reasoning_effort` to `record_agent_step`, plus `loop_mode` on Mandates.

## 4. Long-Term Paper & Thesis Lifecycle Hub (`📄 论文总控`)

Long-running experimental/theoretical papers and graduation theses easily suffer from folder sprawl (dozens of dated figure folders), figure-vs-manuscript desynchronization, and forgotten sample/scope exclusions. Always enforce this 3-step lifecycle discipline via `codex-superagent` MCP:
1. **Before Revising Any Paper / Thesis / Figure (`paper_status`)**: Read the paper's **canonical ACTIVE manuscript & figure slots (`active_path` / `source_project`)**, pending `needs_sync` text sections, and **`locked_decisions` (sample exclusions, calibration limits, Paper 1 vs Paper 2 data-split redlines)**. **NEVER fork or edit a `superseded_versions` dated folder**, and inject `worker_guardrail_brief` into Worker prompts!
2. **When Promoting a New Figure / Table / Chapter Version (`paper_manage(action="update_slot")`)**: Register the new active version & path; the engine automatically seals the previous active version into `superseded_versions` and cascades **`needs_sync` (`⚠ 待同步正文`)** onto every bound caption & manuscript section.
3. **After Syncing Prose / Locking Decisions (`paper_manage(action="mark_text_synced" | "add_decision_lock")`)**: Clear `needs_sync` once the Word/TeX prose matches the new figure numbers, and persist new sample/scope exclusions as permanent `locked_decisions`.

## 5. Dual-Track Isolation: Canonical Research Lines (`🔬`) & General Multi-Agent Projects (`🛠️`)

The Superagent dashboard natively isolates **both scientific research lines and non-research multi-agent engineering projects** into dedicated per-track process trees:
- **Scientific Research Track (`track_kind="research"`)**: Pass the canonical AITP `research_line` from `<workspace>/research/research.md` & `<workspace>/research-knowledge/lines/` (e.g. `超薄CuC`, `经典阴影`, `LSCO单层`, `超导二极管`, `超导磁性`, `拓扑序`, `非阿贝尔任意子`).
- **Non-Research Multi-Agent Project Track (`track_kind="project"`)**: When orchestrating non-research multi-agent software engineering, refactoring, debugging, UI/backend builds, or workflow automation, pass `track_kind="project"` and `project_name="<project or feature track>"` (e.g. `"反重力Superagent"`, `"成长中枢 (Growth Hub)"`, `"前端重构"`). The engine automatically suppresses physics AITP badges while displaying the full 5-lane division of labor, concrete model + thinking effort, side tool calls, Fast-Path test gates, and zero-history Codex code reviews!
- **Shared Container Blacklist**: Multi-project repositories or monorepos **MUST NEVER** be emitted as a bare research line or project name. If ambiguous (`"research_line_ambiguous": true`), ask the user to confirm whether the task belongs to a specific research line or a named project track.
