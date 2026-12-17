---
name: codex-collab
description: Orchestrate multi-model collaboration between Antigravity (Gemini 4 family) and local Codex CLI (GPT-6.3-Astra / GPT-6.2-Sol / Terra / Luna) via the codex-superagent MCP server and unified Superagent dashboard. Use for BOTH scientific research (paper/thesis/figure revisions, referee audits, mathematical derivations, tight bound proofs, symbolic/numerical checks, Lean 4) AND non-research multi-agent software engineering (multi-module feature development, frontend + backend parallel builds, complex root-cause debugging, automated test gates, and zero-history adversarial code reviews). Do not invoke for trivial typo fixes or quick lookups.
---

# Gemini 4 × Codex Multi-Model Collaboration Protocol

Antigravity (**Gemini 4 family**) and local **Codex CLI** (`0.166.0+` via ChatGPT official direct backend) each provide a **multi-model fleet with adjustable thinking effort**, unified in **反重力 Superagent** (`open_superagent_board`). Do **NOT** send all tasks to a single default model—pick the specific model + effort that matches the task!

## 1. Multi-Model Selection Matrix

### Codex Fleet (pass via `model` + `reasoning_effort` in `codex_dispatch` / `codex_blind_review`)
| Model Slug | Supported Efforts | Best For | Recommended Effort |
| :--- | :--- | :--- | :--- |
| **`gpt-6.3-astra`** | `low / medium / high / xhigh / max / ultra` | **Flagship mathematical derivations**, tight bounds, counterexample hunting, subtle root-cause debugging, Lean 4 proofs, Tier-3 blind reviews (`V-xx`) | `high` (standard proofs/reviews), `xhigh` / `max` (hardest open theorems) |
| **`gpt-6.2-sol`** | `low / medium / high / xhigh / max / ultra` | **Fast daily coding & numerics**: SymPy/NumPy verification scripts, refactoring, unit tests, Fast-Path self-repair | `medium` (routine scripts), `high` (complex implementation) |
| **`gpt-6.1-terra`** | `low / medium / high / xhigh / max / ultra` | Visual / plot inspection & computer-use tasks | `medium` / `high` |
| **`gpt-6-luna`** | `low / medium / high / xhigh / max` | Lightweight batch scripts, simple parsing, quick checks | `low` / `medium` |

*(Note: If `~/.codex/config.toml` still points to legacy `gpt-6.1-sol`, passing `model="gpt-6.3-astra"` or `model="gpt-6.2-sol"` overrides it cleanly per Ticket without touching global user config.)*

### Antigravity (Gemini 4) Fleet
- **Main Session Router**: **`Gemini 4 Neon`** (`low / medium / high / xhigh`) or **`Orchestrator`** (pairs `Gemini 4 Neon`/`Carbon` planner with `Gemini 4 Hydrogen` fast executor).
- **Subagents (`invoke_subagent` `Model` parameter)**:
  - `Model="pro"` → **`Gemini 4 Neon / Carbon`** for deep multi-paper literature synthesis.
  - `Model="flash"` → **`Gemini 4 Hydrogen`** for fast parallel arXiv scans, browser tasks, and beginner teaching drafts.
  - `Model="flash_lite"` → **`Gemini Flash-Lite`** for high-volume indexing and formatting.

## 2. Elastic Loop Tiers (Do NOT Run All 5 Steps by Default!)

1. **Tier 0 — Direct Turn (0 nodes)**: Concept explanations, motivation discussions, indexing notes, or small 1-file edits → handle directly in main turn.
2. **Tier 1 — Quick Code Loop (`loop_mode="quick_code"`, 2–3 steps)**: Coding, numerical scripts, bugfixes → `M → T (gpt-6.2-sol · medium) → FP (fast_path_gate)`. **Stop when `FP` passes — skip `V`!**
3. **Tier 2 — Lightweight Exploration (`loop_mode="explore"`, 2 steps)**: First-pass analytical derivation (`gpt-6.3-astra · high`) or literature scan (`gemini-4-hydrogen`) without test scripts → `M → T`. **Stop when `T` delivers — skip `FP` and `V`!**
4. **Tier 3 — Milestone Verification (`loop_mode="milestone"`, full 5 steps)**: Consequential theorems/bounds/code entering `research.md` / `STATE.md` or manuscripts → `M → T(parallel) → FP → V (gpt-6.3-astra · high, zero-history blind review) → [repair] → INT`.

## 3. Unified MCP Tools & >3m Long-Run Note

- `open_superagent_board`, `record_agent_step`, `codex_dispatch`, `codex_reply`, `fast_path_gate`, `codex_blind_review`, `recall_lookup`, **`paper_status`**, **`paper_manage`**.
- **Paper & Figure Guardrails**: Before dispatching a paper figure or manuscript ticket to Codex, call `paper_status(paper_id=..., include_brief=True)` and pass its `worker_guardrail_brief` (canonical active paths + locked sample/data-split redlines) into `extra_constraints` so Codex never edits a superseded folder or re-introduces excluded samples. After updating a figure slot, call `paper_manage(action="update_slot", ...)`.
- For long `gpt-6.3-astra` (`high`/`xhigh`/`max`) runs that may exceed the 3-minute MCP RPC timeout, invoke `server/cli.py` (or `engine.*`) via `run_command`; it streams live `.active/<id>.json` telemetry identically to the dashboard.
- **Dual-Track Tagging (`🔬 Research Line` vs `🛠️ Engineering Project`)**:
  - On scientific tasks, pass `track_kind="research"` and `research_line="<canonical AITP line>"`.
  - On **non-research multi-agent engineering / general tasks**, pass `track_kind="project"` and `project_name="<project or task name>"` (e.g. `"反重力Superagent"`, `"成长中枢 (Growth Hub)"`, `"全栈重构"`). The board renders a dedicated `🛠️ <project_name>` process tree and 5-lane division matrix without injecting physics AITP labels!
- **Subscription Without Authority**: Workers never edit `research.md`, `STATE.md`, `AGENTS.md`, or `research-knowledge/`.
