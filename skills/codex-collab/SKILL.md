---
name: codex-collab
description: Orchestrate multi-model collaboration between Antigravity (Gemini) and local Codex CLI (GPT) via the codex-superagent MCP server and unified Superagent dashboard. Use when dispatching hard-core coding, complex debugging, symbolic/numerical verification scripts, Lean 4 proof work, or independent read-only adversarial code/derivation reviews to Codex. Do not invoke for trivial edits or quick lookups.
---

# Gemini × Codex Multi-Model Collaboration Protocol

Antigravity (Gemini) acts as the **Router / Coordinator** and local Codex CLI (`0.166.0+`) acts as a **specialized Worker & Independent Reviewer**, connected through **反重力 Superagent** (`antigravity-superagent/server/mcp_server.py`). All Gemini and Codex steps converge into a single visual side-pane dashboard (`open_superagent_board`).

## 1. Capability Split

| Role | Primary Strengths | Typical Tasks |
| :--- | :--- | :--- |
| **Antigravity (Gemini) — Router & Synthesizer** | Global context integration, architecture/decomposition, research narrative & `research.md` stewardship, multimodal inspection (figures/PDFs/UI), browser workflows, final acceptance | Framing Mandates & Tickets, logging Router/Gemini steps (`record_agent_step`), literature synthesis, UI/PPT/plots, final integration |
| **Codex (GPT) — Compute & Formal Worker (`workspace-write`)** | Precision coding, deep refactoring, tricky root-cause debugging, symbolic/numerical verification scripts (SymPy/NumPy/SciPy), Lean 4 proof engineering | Implementing bounded modules, writing independent numerical/symbolic check scripts, fixing subtle bugs, grinding Lean 4 tactics |
| **Codex (GPT) — Adversarial Blind Reviewer (`read-only`, `--ephemeral`)** | Independent second-brain auditing with zero producer conversation bias | Auditing derivations, sign/factor/limit checks, code review, constructing counterexamples, `aitp-verify` second reads |

## 2. Trigger Thresholds

- **Do NOT call Codex** for single-file trivial edits, routine formatting, simple lookups, or quick Q&A.
- **DO call Codex** when:
  1. A task needs an **independent adversarial audit** (fresh model, zero main-chat history).
  2. A task involves **dense algorithmic implementation, numerical/symbolic verification, tricky debugging, or Lean 4 formal proofs**.
  3. Work splits cleanly into **non-overlapping file scopes** (or `worktree=true`) where parallel execution pays off.

## 3. Unified MCP Tools

1. `open_superagent_board` — Open or refresh the unified **反重力 Superagent** side-pane dashboard (5-lane roster, Chain of Recall, live active status, and timeline).
2. `record_agent_step` — Log Gemini Router Mandates (`kind="mandate"`), Gemini worker outputs (`kind="gemini_ticket"`), or Router integrations (`kind="integration"`) into the shared ledger.
3. `codex_dispatch` — Send a bounded Ticket (`T-xx`) bound to a Mandate (`M-xx`).
4. `codex_reply` — Resume an existing Codex `thread_id` (e.g., pass back Fast Path failures for Worker self-repair).
5. `codex_blind_review` — Launch an independent `--ephemeral` + `read-only` reviewer returning structured `V-xx` findings (`blocking / important / minor`).
6. `fast_path_gate` — Run deterministic zero-LLM checks (`FP-xx`: `pytest`, SymPy scripts, `lake build`, lint/schema checks) before waking Slow Path review.
7. `recall_lookup` — Trace `[M-xx] -> [T-xx] -> [FP-xx] -> [V-xx] -> [INT-xx]` from `recall.jsonl`.

**CLI Fallback** (for scripts or `run_workflow`):
```bash
python3 <path-to-antigravity-superagent>/server/cli.py <dispatch|reply|blind-review|fast-path|record-step|recall|board-data> ...
```

## 4. Permission Tiers & Safety Boundaries

| Tier | Sandbox Mode | When to Use | Guardrails |
| :--- | :--- | :--- | :--- |
| **Audit / Analysis (Default)** | `read-only` | Code review, derivation check, bug diagnosis, counterexample hunting | Zero workspace mutation; blind reviews also set `ephemeral=true` |
| **Bounded Implementation** | `workspace-write` | Writing scripts, modules, tests, or Lean proofs | Must pass explicit `allowed_paths` and `done_criteria`; use `worktree=true` for parallel git edits |
| **Forbidden** | `danger-full-access` | Never used | Rejected by engine |

**Subscription Without Authority**: Workers never edit `research.md`, `AGENTS.md`, or `research-knowledge/`. The engine automatically runs a post-run diff check and surfaces any violation on the Superagent board.

## 5. Standard Execution Loop

1. **Anchor Mandate (`M-xx`)**: Log via `record_agent_step(kind="mandate", step_id="M-01", ...)` (and open `open_superagent_board` when the user wants visual tracking).
2. **Dispatch (`T-xx`)**: Call `codex_dispatch` (or `record_agent_step(kind="gemini_ticket")` for Gemini subagent work).
3. **Fast Path Gate (`FP-xx`)**: Run `fast_path_gate` on deterministic checks. Bounce failures via `codex_reply(thread_id=...)` (max 2 auto-repairs).
4. **Slow Path Review (`V-xx`)**: Run `codex_blind_review` on consequential deliverables.
5. **Adjudicate & Integrate (`INT-xx`)**: Never average model disagreements; test deterministically or escalate to the user. Router integrates accepted results into `research.md` and logs `record_agent_step(kind="integration")`.
