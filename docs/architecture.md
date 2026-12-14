# 反重力 Superagent Architecture & Protocol Spec

See `README.md` for quickstart. This document records the wire contracts between the unified Python MCP engine (`server/engine.py`, `server/mcp_server.py`), the AITP research cycle (`skills/aitp-superagent/SKILL.md`), and the single-file MCP App UI (`ui/dist/dashboard.html`).

## 1. Unified 5-Lane Model

| Lane ID | Display Role | Underlying Engine | Entry Tool |
| :--- | :--- | :--- | :--- |
| `router` | Router / Coordinator | Gemini (Main Session) | `record_agent_step(kind="mandate" \| "integration")` |
| `gemini_worker` | Theory & Lit Worker | Gemini Subagent / Workflow | `record_agent_step(kind="gemini_ticket")` |
| `codex_worker` | Compute & Formal Worker | Codex CLI (`workspace-write` / `read-only`) | `codex_dispatch`, `codex_reply` |
| `fast_path` | Fast Path Gate | Deterministic Shell / Python / Lean (Zero-LLM) | `fast_path_gate` |
| `blind_reviewer` | Adversarial Blind Review | Codex CLI (`read-only`, `--ephemeral`, schema-enforced) | `codex_blind_review` |

## 2. Live Telemetry & Multi-Topic Discovery

- **Race-free active markers**: Every running `codex_dispatch`, `codex_reply`, `codex_blind_review`, or `fast_path_gate` creates `<spill_root>/.active/<id>.json` with its OS `pid` and removes it in `finally:`. `get_board_snapshot` verifies `os.kill(pid, 0)` so crashed processes never leave stuck `"working"` badges.
- **Topic auto-registry**: Whenever any tool writes to a custom `spill_root` (such as `<topic>/runs`), `register_spill_root` records that path in `roots_registry.json`, allowing the dashboard selector to switch per-topic or view `ALL` topics merged.

## 3. MCP App Contract (SEP-1865 + Antigravity Extensions)

- Resource URI: `ui://codex-superagent/dashboard.html` (`mimeType: "text/html;profile=mcp-app"`).
- Entrypoints on `open_superagent_board`: `aux_pane` and `global` (titled `"反重力 Superagent"`), accepting `{}` empty arguments.
- App-only tools (`_meta.ui.visibility = ["app"]`): `app_get_board_snapshot` (polled every 3.5s while visible) and `app_read_artifact` (on-demand reader for spilled `response.md` / `prompt.md` / `.log` files).
- Reverse host integration: `com.google.antigravity/toggle-aux-pane` opens workspace files directly in side tabs; `app.updateModelContext` attaches Recall pills; `app.sendMessage` triggers follow-up actions in the conversation.
