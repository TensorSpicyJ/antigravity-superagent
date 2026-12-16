---
name: codex-collab
description: Orchestrate multi-model collaboration between Antigravity (Gemini) and local Codex CLI (GPT) via the codex-superagent MCP server and unified Superagent dashboard. Use when dispatching mathematical derivations, tight bound proofs, hard-core coding, complex debugging, symbolic/numerical verification scripts, Lean 4 proof work, or independent read-only adversarial reviews to Codex. Do not invoke for trivial edits or quick lookups.
---

# Gemini × Codex Multi-Model Collaboration Protocol

Antigravity (**Gemini**, `gemini-3.1-pro`) acts as the **Interactive Router, Memory Keeper & Literature/Pedagogy Lead**, while local **Codex CLI** (`gpt-6.1-sol` via ChatGPT official direct backend) acts as the **Primary Deep-Reasoning, Math Proof & Precision Compute Engine** plus **Tier-3 Adversarial Blind Reviewer**, unified in **反重力 Superagent** (`open_superagent_board`).

## 1. Rebalanced Capability Split & Thinking Effort Routing

| Role & Concrete Model | Thinking Effort (`reasoning_effort`) | Primary Strengths & Owned Tasks |
| :--- | :--- | :--- |
| **Gemini (`gemini-3.1-pro`) — Router, Literature & Pedagogy** | `high` | User dialogue & research motivation alignment, `aitp-memory` navigation, Elastic Loop Tier selection (`0–3`), multi-paper arXiv breadth synthesis, multimodal figure reading, beginner-friendly teaching notes, final `research.md` integration |
| **Codex (`gpt-6.1-sol`) — Core Math Derivation & Proof Lead** | `high` (standard derivations/proofs) or `xhigh` (hardest theorems / subtle bounds) | **Primary mathematical/logical reasoning engine**: multi-step analytical derivations, tight inequality & variance bounds, quantifier/assumption audits, explicit counterexample construction, Lean 4 formal proof tactics |
| **Codex (`gpt-6.1-sol`) — Precision Code & Numerics Worker** | `medium` (routine scripts/tests) or `high` (tricky root-cause debugging) | Writing deterministic SymPy/NumPy/SciPy verification scripts, complex refactoring, subtle bug diagnosis, performance-critical modules |
| **Codex (`gpt-6.1-sol`) — Zero-History Blind Reviewer** | `high` (`--ephemeral`, `read-only`) | **Tier-3 Milestone / Explicit Audit only**: independent second-brain verification with zero producer conversation bias (`aitp-verify`) |

## 2. Elastic Loop Tiers (Do NOT Run All 5 Steps by Default!)

1. **Tier 0 — Direct Turn (0 nodes)**: Concept explanations, motivation discussions, indexing notes, or small 1-file edits → handle directly in main turn.
2. **Tier 1 — Quick Code Loop (`loop_mode="quick_code"`, 2–3 steps)**: Coding, numerical scripts, plotting, bugfixes → `M → T (codex_dispatch, effort="medium"|"high") → FP (fast_path_gate)` (with `codex_reply` self-repair if `FP` fails). **Stop as soon as `FP` passes — skip `V`!**
3. **Tier 2 — Lightweight Exploration (`loop_mode="explore"`, 2 steps)**: First-pass analytical derivation (`codex_dispatch, effort="high"`), codebase diagnosis, or literature comparison without test scripts → `M → T`. **Stop when `T` delivers — skip `FP` and `V`!**
4. **Tier 3 — Milestone Verification (`loop_mode="milestone"`, full 5 steps)**: Consequential theorems/bounds/code entering `research.md` / `STATE.md`, papers, or production releases → `M → T(parallel) → FP → V (codex_blind_review, effort="high") → [repair] → INT`.

## 3. Unified MCP Tools & >3m Long-Run Note

1. `open_superagent_board` — Open or refresh the unified **反重力 Superagent** side-pane dashboard (every Block displays concrete `worker_model` + `reasoning_effort`, and the header/Division Matrix displays the live Codex connection source).
2. `record_agent_step` — Log Gemini Mandates (`kind="mandate"`, `loop_mode=...`), Gemini literature/pedagogy tickets (`kind="gemini_ticket"`), or Router integrations (`kind="integration"`), passing concrete `worker_model` & `reasoning_effort`.
3. `codex_dispatch` — Dispatch a bounded Ticket (`T-xx`) to Codex with explicit `reasoning_effort` (`"medium" | "high" | "xhigh"`) and `allowed_paths`.
4. `codex_reply` — Resume an existing Codex `thread_id` (e.g. Fast Path self-repair).
5. `fast_path_gate` — Run deterministic zero-LLM checks (`FP-xx`: `0-LLM (bash/python) · deterministic`).
6. `codex_blind_review` — Launch an independent `--ephemeral` + `read-only` zero-history reviewer (`V-xx`, default `reasoning_effort="high"`).
7. `recall_lookup` — Trace `[M-xx] -> [T-xx] ...` records from `recall.jsonl`.

**CLI Fallback** (recommended whenever a `high` / `xhigh` derivation or `blind-review` may exceed the 3-minute MCP RPC timeout; streams live `.active/<id>.json` telemetry identically to the UI):
```bash
python3 <path-to-antigravity-superagent>/server/cli.py <dispatch|reply|blind-review|fast-path|record-step|recall|board-data> ...
```

## 4. Permission Tiers & Safety Boundaries

- **`read-only` (Default for audits/reviews)**: Zero workspace mutation; blind reviews also enforce `ephemeral=true`.
- **`workspace-write` (Bounded implementation & derivations)**: Must specify explicit `allowed_paths` (e.g. `["derivations/"]` or `["numerics/"]`) and `done_criteria`.
- **Subscription Without Authority**: Workers never edit `research.md`, `STATE.md`, `AGENTS.md`, or `research-knowledge/`. Violations are automatically flagged on the Superagent board.
