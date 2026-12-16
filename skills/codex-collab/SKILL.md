---
name: codex-collab
description: Orchestrate multi-model collaboration between Antigravity (Gemini) and local Codex CLI (GPT) via the codex-superagent MCP server and unified Superagent dashboard. Use when dispatching hard-core coding, complex debugging, symbolic/numerical verification scripts, Lean 4 proof work, or independent read-only adversarial code/derivation reviews to Codex. Do not invoke for trivial edits or quick lookups.
---

# Gemini × Codex Multi-Model Collaboration Protocol

Antigravity (Gemini) acts as the **Router / Coordinator** and local Codex CLI (`0.166.0+`) acts as a **specialized Worker & Independent Reviewer**, connected through **反重力 Superagent** (`antigravity-superagent/server/mcp_server.py`). All Gemini and Codex steps converge into a single visual side-pane dashboard (`open_superagent_board`).

## 1. Capability Split

| Role | Primary Strengths | Typical Tasks |
| :--- | :--- | :--- |
| **Antigravity (Gemini) — Router & Synthesizer** | Global context integration, elastic tier selection, architecture/decomposition, research narrative & `research.md` stewardship, multimodal inspection, browser workflows, final acceptance | Selecting Loop Tier (`0/1/2/3`), framing Mandates & Tickets, logging Router/Gemini steps (`record_agent_step`), literature synthesis, UI/PPT/plots, final integration |
| **Codex (GPT) — Compute & Formal Worker (`workspace-write`)** | Precision coding, deep refactoring, tricky root-cause debugging, symbolic/numerical verification scripts (SymPy/NumPy/SciPy), Lean 4 proof engineering | Implementing bounded modules, writing independent numerical/symbolic check scripts, fixing subtle bugs, grinding Lean 4 tactics |
| **Codex (GPT) — Adversarial Blind Reviewer (`read-only`, `--ephemeral`)** | Independent second-brain auditing with zero producer conversation bias | **Tier-3 Milestone / Explicit Audit only**: auditing consequential derivations, sign/factor/limit checks, security/logic review, `aitp-verify` second reads |

## 2. Elastic Loop Tiers (Do NOT Run All 5 Steps by Default!)

Match the loop depth to the task's actual stakes instead of running a rigid 5-step pipeline every time:

1. **Tier 0 — Direct Turn (0 nodes)**: Concept explanations, motivation discussions, indexing notes, or small 1-file edits → **do NOT call Codex or Superagent**; handle directly.
2. **Tier 1 — Quick Code Loop (`loop_mode="quick_code"`, 2–3 steps)**: Coding, scripts, plotting, bugfixes → `M → T (codex_dispatch) → FP (fast_path_gate)` (with `codex_reply` self-repair if `FP` fails). **Stop as soon as `FP` passes — do NOT run `codex_blind_review`!**
3. **Tier 2 — Lightweight Exploration (`loop_mode="explore"`, 2 steps)**: Read-only codebase diagnosis, literature comparison, or schematic exploration without test scripts → `M → T`. **Stop when `T` delivers — skip `FP` and `V`!**
4. **Tier 3 — Milestone Verification (`loop_mode="milestone"`, full 5 steps)**: Consequential claims/code entering `research.md` / `STATE.md`, papers, or production releases → `M → T(parallel) → FP → V (codex_blind_review) → [repair] → INT`.

## 3. Unified MCP Tools

1. `open_superagent_board` — Open or refresh the unified **反重力 Superagent** side-pane dashboard (Vertical Time-Tree Homepage, Division Matrix, AITP Monitor, and Event Ledger).
2. `record_agent_step` — Log Gemini Router Mandates (`kind="mandate"`, `loop_mode="explore" | "quick_code" | "milestone"`), Gemini worker outputs (`kind="gemini_ticket"`), or Router integrations (`kind="integration"`).
3. `codex_dispatch` — Send a bounded Ticket (`T-xx`) bound to a Mandate (`M-xx`).
4. `codex_reply` — Resume an existing Codex `thread_id` (e.g., pass back Fast Path failures for Worker self-repair).
5. `fast_path_gate` — Run deterministic zero-LLM checks (`FP-xx`: `pytest`, SymPy/NumPy scripts, `lake build`, lint/schema checks).
6. `codex_blind_review` — Launch an independent `--ephemeral` + `read-only` zero-history reviewer returning structured `V-xx` findings (`blocking / important / minor`). Reserved for Tier-3 milestones or explicit user audit requests.
7. `recall_lookup` — Trace `[M-xx] -> [T-xx] ...` records from `recall.jsonl`.

**CLI Fallback** (for scripts, `run_workflow`, or long >3m runs):
```bash
python3 <path-to-antigravity-superagent>/server/cli.py <dispatch|reply|blind-review|fast-path|record-step|recall|board-data> ...
```

## 4. Permission Tiers & Safety Boundaries

| Tier | Sandbox Mode | When to Use | Guardrails |
| :--- | :--- | :--- | :--- |
| **Audit / Analysis (Default)** | `read-only` | Code review, derivation check, bug diagnosis, counterexample hunting | Zero workspace mutation; blind reviews also set `ephemeral=true` |
| **Bounded Implementation** | `workspace-write` | Writing scripts, modules, tests, or Lean proofs | Must pass explicit `allowed_paths` and `done_criteria`; use `worktree=true` for parallel git edits |
| **Forbidden** | `danger-full-access` | Never used | Rejected by engine |

**Subscription Without Authority**: Workers never edit `research.md`, `STATE.md`, `AGENTS.md`, or `research-knowledge/`. The engine automatically runs a post-run diff check and surfaces any violation on the Superagent board.
