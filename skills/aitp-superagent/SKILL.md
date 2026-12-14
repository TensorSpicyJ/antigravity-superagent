---
name: aitp-superagent
description: Theoretical-physics Superagent orchestration layer built on top of AITP (aitp-memory / aitp-research / aitp-verify) using DSH-Superagent's six bounded-autonomy primitives, heterogeneous Gemini + Codex execution, and the unified 反重力 Superagent visual dashboard. Use when running multi-step theoretical physics derivations, parallel ansatz/benchmark exploration, independent cross-model adversarial verification, or Lean 4 / symbolic-numerical research loops.
---

# AITP × DSH-Superagent Protocol (反重力 Superagent)

This skill layers DSH-Superagent's six bounded-autonomy primitives and heterogeneous **Gemini × Codex** collaboration cleanly above upstream AITP (`aitp-memory`, `aitp-research`, `aitp-verify`, `aitp-writing`), backed by a **single unified visual dashboard** (`open_superagent_board`). Upstream `aitp-*` skills remain untouched and `research.md` stays the sole scientific backbone.

## 1. The Six DSH-Superagent Primitives Mapped to AITP

| Primitive | Theoretical Physics AITP Implementation | Tool / Home |
| :--- | :--- | :--- |
| **1. Router vs Worker** | **Router** (Antigravity / Gemini main turn) holds the physical picture, frames Mandates, decomposes Tickets, and owns `research.md`. **Workers** (Codex via MCP/CLI, Gemini subagents, `run_workflow` agents) execute isolated tasks and exit cleanly. | Router = main session (`record_agent_step`); Workers = `codex_dispatch`, `invoke_subagent`, `run_workflow` |
| **2. Mandate vs Ticket** | **Mandate (`M-xx`)** anchors the researcher-approved route (question, physical assumptions, conventions, stop criteria, forbidden changes) inside `research.md`. **Ticket (`T-xx`)** is a single bounded work order bound to `M-xx`. | `M-xx` in `research.md` + `record_agent_step(kind="mandate")`; `T-xx` in `codex_dispatch` |
| **3. Fast Path → Slow Path** | **Fast Path (`FP-xx`, zero LLM)**: deterministic checks first—dimensional/unit checks, SymPy simplification, known limiting cases, small-$N$ exact diagonalization, `pytest`, Lean 4 `lake build`. Failures bounce back via `codex_reply`. **Slow Path (`V-xx`, cross-model)**: independent zero-history Codex adversarial reviewer; escalate to researcher only on genuine physics forks. | `fast_path_gate` → `codex_blind_review` → researcher decision |
| **4. Inline & Spill** | **Inline**: one-screen `research.md` opening + compact summaries. **Spill**: full prompts, Codex JSONL streams, check logs, and `V-xx` reviews spilled to `<topic>/runs/` (auto-registered in `roots_registry.json`). | Automatic in `engine.py` (`spill_dir`) |
| **5. Chain of Recall** | Every step carries a stable short ID forming `[M-xx] -> [T-xx] -> [FP-xx] -> [V-xx] -> [INT-xx]`, rendered live in the **反重力 Superagent** side pane. | `recall.jsonl` + `recall_lookup` + `open_superagent_board` |
| **6. Subscription Without Authority** | Workers read context (`research.md`, literature, code) but **cannot edit `research.md`, `AGENTS.md`, or `research-knowledge/`**. Router alone integrates verified conclusions. | Enforced by `check_authority_violations` |

## 2. Unified Visualization (Single Board, No Separate `/swarm` Needed)

- Call `open_superagent_board` (or open **反重力 Superagent** from the side-pane `+` menu / left sidebar) to view all 5 lanes in one place:
  1. `Router / Coordinator (Gemini)`
  2. `Theory & Lit Worker (Gemini)`
  3. `Compute & Formal Worker (Codex)`
  4. `Fast Path Gate (Zero-LLM)`
  5. `Adversarial Blind Review (Codex Read-Only)`
- Whenever Gemini performs a Mandate definition, subagent derivation/literature pass, or Router integration, call `record_agent_step` with the same `spill_root` and `mandate_id` so Gemini and Codex steps link seamlessly on the Chain-of-Recall graph.

## 3. Operating Procedure (Inside `aitp-memory`'s Research Cycle)

1. **Recover Context & Anchor Mandate (`M-xx`)**: Read `research.md`, agree on new independent branches with the researcher, anchor `M-xx` in `research.md`, and log `record_agent_step(kind="mandate", step_id="M-01", ...)`.
2. **Execute Bounded Tickets (`T-xx`)**:
   - Single task → `codex_dispatch` (compute/formal) or Gemini subagent + `record_agent_step(kind="gemini_ticket")`.
   - Multi-branch fan-out → `run_workflow` with `antigravity-superagent/workflows/superagent_research_cycle.py`.
3. **Gate via Fast Path (`FP-xx`)**: Run `fast_path_gate`. On failure, bounce via `codex_reply(thread_id=...)`.
4. **Audit via Slow Path (`V-xx`)**: For consequential claims, run `codex_blind_review`. Resolve `blocking` findings at their source; never average unresolved physics conflicts.
5. **Integrate & Close (`INT-xx`)**: Router updates `research.md` with `[M-xx] -> [T-xx] -> [FP-xx] -> [V-xx] -> [INT-xx]` and logs `record_agent_step(kind="integration")`.
