---
name: aitp-superagent
description: Theoretical-physics Superagent orchestration layer built on top of AITP (aitp-memory / aitp-research / aitp-verify) using DSH-Superagent's six bounded-autonomy primitives, heterogeneous Gemini + Codex execution, and the unified 反重力 Superagent visual dashboard. Use when running multi-step theoretical physics derivations, parallel ansatz/benchmark exploration, independent cross-model adversarial verification, or Lean 4 / symbolic-numerical research loops.
---

# AITP × DSH-Superagent Protocol (反重力 Superagent)

This skill layers DSH-Superagent's six bounded-autonomy primitives and heterogeneous **Gemini × Codex** collaboration cleanly above upstream AITP (`aitp-memory`, `aitp-research`, `aitp-verify`, `aitp-writing`), backed by a **single unified visual dashboard** (`open_superagent_board`). Upstream `aitp-*` skills remain untouched and `research.md` / `STATE.md` stays the sole scientific backbone.

## 1. Rebalanced Heterogeneous Role Allocation (Codex = Core Math/Reasoning Lead)

| Role | Default Engine & Effort | What It Owns (Play to True Model Strengths!) | Write Authority |
| :--- | :--- | :--- | :--- |
| **1. Router / Interactive & Memory Lead** | `gemini-3.1-pro` · `high` | Direct researcher dialogue, motivation alignment (`aitp-human-brainstorming`), `aitp-memory` recovery, Elastic Loop Tier selection (`0–3`), ticket decomposition, and sole `research.md` / `STATE.md` integration | Crown: `research.md`, `STATE.md` |
| **2. Core Theory, Proof & Compute Lead** | `gpt-6.1-sol` · `high` / `xhigh` (theory) or `medium` (scripts) | **Primary deep-reasoning engine**: strict multi-step mathematical derivations, tight inequality/variance bounds, quantifier checks, counterexample construction, SymPy/NumPy exact checks, and Lean 4 proofs | Bounded `allowed_paths` (e.g. `derivations/`, `numerics/`) |
| **3. Literature Breadth & Pedagogy Worker** | `gemini-3.1-pro` · `high` | Multi-paper arXiv breadth scanning, equation-to-literature mapping, multimodal figure reading, and beginner-friendly physical intuition / teaching notes (`aitp-human-learning`) | Bounded `literature/`, `knowledge/` lessons (never `research.md`) |
| **4. Fast Path Deterministic Gate** | `0-LLM (bash/python)` · `deterministic` | Zero-LLM hard assertions (`pytest`, closed-form vs density-matrix error checks, limiting cases, `lake build`); bounces failures back via `codex_reply` | Zero-LLM check sandbox |
| **5. Zero-History Adversarial Reviewer** | `gpt-6.1-sol` · `high` (`--ephemeral`, `read-only`) | **Tier-3 Milestone only**: zero-conversation-history independent second-route derivation & code audit (`aitp-verify`), hunting quantifier overclaims and hidden assumptions | Strictly `read-only` |

**Iron Rule on Mathematical Derivations**: Never leave non-trivial multi-step algebra, general-state bounds, or subtle sign/factor proofs to Gemini solo writing. Dispatch core mathematical derivations and proof checks to **Codex (`reasoning_effort="high"` or `"xhigh"`)**, while Gemini handles physical framing, literature synthesis, and intuitive exposition.

## 2. The Six DSH-Superagent Primitives Mapped to AITP

1. **Router vs Worker**: Router (`record_agent_step`) holds global context & owns `research.md`; Workers (`codex_dispatch`, subagents) execute bounded tasks with concrete `model` + `reasoning_effort` and exit cleanly.
2. **Mandate vs Ticket**: **Mandate (`M-xx`)** anchors an agreed unit of tracked work (`loop_mode`: `explore`, `quick_code`, or `milestone`); **Ticket (`T-xx`)** is a bounded work order under `M-xx`.
3. **Fast Path → Slow Path**: **Fast Path (`FP-xx`, 0-LLM)** runs deterministic scripts whenever available; **Slow Path (`V-xx`, zero-history Codex blind review)** runs strictly on Tier-3 milestone claims.
4. **Inline & Spill**: Compact 1-sentence goal/outcome + concrete model/effort badges inline on every Block; full JSONL streams, prompts, and logs spilled to `<topic>/runs/`.
5. **Chain of Recall**: Stable IDs (`[M-xx] -> [T-xx] [-> FP-xx] [-> V-xx -> INT-xx]`) rendered live on the Vertical Time-Tree Homepage.
6. **Subscription Without Authority**: Workers read `research.md` / `STATE.md` / `AGENTS.md` / `research-knowledge/` but cannot modify them (`check_authority_violations`).

## 3. Four-Tier Elastic Loop Routing (NEVER Force All 5 Steps!)

Pick the lightest tier matching the task's actual risk:

| Tier | `loop_mode` | When to Use | Actual Steps Executed (What is Skipped) |
| :--- | :--- | :--- | :--- |
| **Tier 0 · Direct Chat** | *(none)* | Conceptual physics discussions, motivation alignment, Q&A, indexing readings, trivial 1-file edits | **0 Superagent nodes** — answer or edit directly in the main turn. |
| **Tier 1 · Quick Code / Numerics** | `"quick_code"` | Scripts, plotting, numerical scans, routine coding (`reasoning_effort="medium"`) with deterministic checks | **`M → T → FP`** (self-repair via `codex_reply` if `FP` fails). **Closes when `FP` passes — SKIP `V` and `INT`!** |
| **Tier 2 · Lightweight Explore** | `"explore"` | Literature cross-checks, brainstorming memos, first-pass derivations (`Codex high` or `Gemini high`) without test scripts | **`M → T`**. **Closes when `T` finishes — SKIP `FP` and `V`!** |
| **Tier 3 · Milestone Claim** | `"milestone"` | **ONLY** when a new theorem, decisive bound, or changed conclusion is about to enter `research.md` / `STATE.md` or a manuscript | **`M → T(parallel) → FP → V(zero-history blind review) → [repair if needed] → INT`** |

## 4. Concrete Model & Thinking Effort Discipline

Every Block on the **反重力 Superagent** process tree displays **exact model name + thinking effort**:
- When calling `codex_dispatch` or `codex_blind_review`, explicitly choose `reasoning_effort`: `"medium"` (routine code/numerics), `"high"` (mathematical derivations, proofs, blind reviews), or `"xhigh"` (hardest theorem proving / adversarial counterexamples).
- When calling `record_agent_step`, pass concrete `worker_model` (default `gemini-3.1-pro`) and `reasoning_effort` (default `high`), plus `loop_mode` on Mandates so 2-step and 3-step loops close cleanly (`🏁`).
