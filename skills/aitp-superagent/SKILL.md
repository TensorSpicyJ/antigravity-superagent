---
name: aitp-superagent
description: Theoretical-physics Superagent orchestration layer built on top of AITP (aitp-memory / aitp-research / aitp-verify) using DSH-Superagent's six bounded-autonomy primitives, heterogeneous Gemini + Codex execution, and the unified 反重力 Superagent visual dashboard. Use when running multi-step theoretical physics derivations, parallel ansatz/benchmark exploration, independent cross-model adversarial verification, or Lean 4 / symbolic-numerical research loops.
---

# AITP × DSH-Superagent Protocol (反重力 Superagent)

This skill layers DSH-Superagent's six bounded-autonomy primitives and heterogeneous **Gemini × Codex** collaboration cleanly above upstream AITP (`aitp-memory`, `aitp-research`, `aitp-verify`, `aitp-writing`), backed by a **single unified visual dashboard** (`open_superagent_board`). Upstream `aitp-*` skills remain untouched and `research.md` / `STATE.md` stays the sole scientific backbone.

## 1. The Six DSH-Superagent Primitives Mapped to AITP

| Primitive | Theoretical Physics AITP Implementation | Tool / Home |
| :--- | :--- | :--- |
| **1. Router vs Worker** | **Router** (Antigravity / Gemini main turn) holds the physical picture, selects the Elastic Loop Tier, frames Mandates, decomposes Tickets, and owns `research.md`. **Workers** (Codex via MCP/CLI, Gemini subagents, `run_workflow` agents) execute isolated tasks and exit cleanly. | Router = main session (`record_agent_step`); Workers = `codex_dispatch`, `invoke_subagent`, `run_workflow` |
| **2. Mandate vs Ticket** | **Mandate (`M-xx`)** anchors an agreed unit of tracked work (`loop_mode`: `explore`, `quick_code`, or `milestone`). **Ticket (`T-xx`)** is a single bounded work order bound to `M-xx`. | `record_agent_step(kind="mandate", loop_mode=...)`; `T-xx` in `codex_dispatch` |
| **3. Fast Path → Slow Path** | **Fast Path (`FP-xx`, zero LLM, on-demand)**: deterministic checks whenever executable tests/scripts exist—dimensional checks, SymPy, small-$N$ exact diagonalization, `pytest`, Lean 4 `lake build`. Failures bounce back via `codex_reply`. **Slow Path (`V-xx`, cross-model, Tier-3 only)**: independent zero-history Codex adversarial reviewer reserved strictly for consequential milestone claims. | `fast_path_gate` (Tier 1 & 3) → `codex_blind_review` (Tier 3 only) |
| **4. Inline & Spill** | **Inline**: one-screen main-note opening + compact summaries. **Spill**: full prompts, Codex JSONL streams, check logs, and `V-xx` reviews spilled to `<topic>/runs/` (auto-registered in `roots_registry.json`). | Automatic in `engine.py` (`spill_dir`) |
| **5. Chain of Recall** | Every tracked step carries a stable short ID (`[M-xx] -> [T-xx] [-> FP-xx] [-> V-xx -> INT-xx]`), rendered live on the **反重力 Superagent** vertical time-tree homepage. | `recall.jsonl` + `recall_lookup` + `open_superagent_board` |
| **6. Subscription Without Authority** | Workers read context (`research.md`, literature, code) but **cannot edit `research.md`, `STATE.md`, `AGENTS.md`, or `research-knowledge/`**. Router alone integrates verified conclusions. | Enforced by `check_authority_violations` |

## 2. Four-Tier Elastic Loop Routing (Iron Rule: NEVER Force All 5 Steps!)

Just as modern AITP abolished rigid 6-phase gates, Superagent nodes are **modular Lego blocks, NOT a mandatory 5-step pipeline**. Before starting work, the Router MUST pick the lightest tier that matches the task's actual risk:

| Tier | `loop_mode` | When to Use | Actual Steps Executed (What is Skipped) |
| :--- | :--- | :--- | :--- |
| **Tier 0 · Direct Chat** | *(none)* | Conceptual physics discussions, motivation alignment, Q&A, indexing existing readings, trivial single-file edits | **0 Superagent nodes** — answer or edit directly in the main turn without creating a Mandate or ledger entry. |
| **Tier 1 · Quick Code / Numerics** | `"quick_code"` | Exploratory scripts, plotting, numerical scans, routine coding & debugging where deterministic checks exist | **`M → T → FP`** (bounce `FP` failures via `codex_reply` self-repair). **Closes immediately when `FP` passes — SKIP `V` and `INT`!** |
| **Tier 2 · Lightweight Explore** | `"explore"` | Literature cross-checks, brainstorming memos, schematic derivations with no executable test script | **`M → T-GEM / T`** (plus optional archive edit). **Closes immediately when `T` finishes — SKIP `FP` and `V`!** |
| **Tier 3 · Milestone Claim** | `"milestone"` | **ONLY** when a new theorem, decisive benchmark, or changed conclusion is about to enter `research.md` / `STATE.md` or a manuscript, where an undetected error would misdirect future work | **`M → T(parallel) → FP → V(zero-history blind review) → [repair if needed] → INT`** |

**Decision Rule**:
- Attach **`fast_path_gate` (`FP-xx`)** ONLY when there is a deterministic command/test/script to run.
- Attach **`codex_blind_review` (`V-xx`)** ONLY for Tier-3 milestone claims or explicit user audit requests (a high-effort blind review takes 2–4 minutes and ~300k tokens; never run it reflexively on routine exploration).

## 3. Unified Visualization (Single Board, No Separate `/swarm` Needed)

- Call `open_superagent_board` (or open **反重力 Superagent** from the side-pane `+` menu) to view the live Vertical Time-Tree Homepage (`🌲 实时进程`) alongside the 5-role Division Matrix, AITP On-Demand Module Monitor, and Event Ledger.
- Pass `loop_mode="explore" | "quick_code" | "milestone"` when calling `record_agent_step(kind="mandate", ...)` so the dashboard immediately marks 2-step and 3-step loops as **cleanly closed (`🏁`)** upon completion without nagging for blind review.
