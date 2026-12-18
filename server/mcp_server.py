#!/usr/bin/env python3
"""
Stdio MCP Server + MCP App UI Host for 反重力 Superagent (Antigravity Superagent).

Model-visible tools:
  - open_superagent_board : Open/refresh the unified Superagent side-pane / global dashboard
  - record_agent_step     : Log Gemini Router / Gemini Worker / Mandate / Integration steps
  - codex_dispatch        : Dispatch a bounded Ticket (T-xx) to Codex CLI
  - codex_reply           : Resume an existing Codex thread (multi-turn / Fast-Path self-repair)
  - codex_blind_review    : Independent read-only zero-history Codex adversarial review (V-xx)
  - fast_path_gate        : Deterministic zero-LLM check gate (FP-xx)
  - recall_lookup         : Query Chain-of-Recall records from recall.jsonl

App-only tools (hidden from model, callable by the UI iframe):
  - app_get_board_snapshot : Live poll for active runs, 5-lane roster, Mandates, and timeline
  - app_read_artifact      : Inspect spilled response.md / prompt.md / Fast-Path logs
"""

from __future__ import annotations

import importlib
import json
import os
import sys
import traceback
from pathlib import Path
from typing import Any, Dict, List, Tuple

THIS_DIR = Path(__file__).resolve().parent
REPO_ROOT = THIS_DIR.parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

import engine  # noqa: E402

_ENGINE_FILE = THIS_DIR / "engine.py"
_ENGINE_MTIME: float = _ENGINE_FILE.stat().st_mtime if _ENGINE_FILE.exists() else 0.0


def _ensure_fresh_engine() -> None:
    """Hot-reload engine.py automatically if updated on disk during a long-lived stdio MCP session."""
    global _ENGINE_MTIME
    try:
        cur = _ENGINE_FILE.stat().st_mtime
        if cur != _ENGINE_MTIME:
            importlib.reload(engine)
            _ENGINE_MTIME = cur
    except OSError:
        pass


SERVER_INFO = {
    "name": "codex-superagent",
    "version": "1.3.0",
}

SUPPORTED_PROTOCOL_VERSIONS = (
    "2025-11-25",
    "2025-06-18",
    "2025-03-26",
    "2024-11-05",
)

APP_URI = "ui://codex-superagent/dashboard.html"
APP_MIME = "text/html;profile=mcp-app"
DEFAULT_APP_HTML_PATH = REPO_ROOT / "ui" / "dist" / "dashboard.html"

PANE_META = {
    "ui": {
        "resourceUri": APP_URI,
        "visibility": ["model", "app"],
    },
    "com.google.antigravity/ui": {
        "entrypoints": [
            {"type": "aux_pane", "title": "反重力 Superagent"},
            {"type": "global", "title": "反重力 Superagent"},
        ]
    },
}

APP_ONLY_META = {
    "ui": {
        "visibility": ["app"],
    }
}


TOOLS: List[Dict[str, Any]] = [
    {
        "name": "open_superagent_board",
        "title": "反重力 Superagent",
        "description": (
            "Open or refresh the unified 反重力 Superagent visualization panel in the side pane. "
            "Displays the 5-lane Gemini + Codex + Fast-Path + Blind-Review roster, active jobs, "
            "Mandate Chain-of-Recall graphs ([M-xx] -> [T-xx] -> [FP-xx] -> [V-xx]), and live timeline."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "spill_root": {
                    "type": "string",
                    "description": "Optional topic runs directory path, or 'ALL' (default) to merge all registered topics.",
                },
                "mandate_id": {
                    "type": "string",
                    "description": "Optional Mandate ID filter (e.g. 'M-01').",
                },
            },
        },
        "_meta": PANE_META,
    },
    {
        "name": "record_agent_step",
        "description": (
            "Record a Gemini Router Mandate ('mandate'), Gemini Subagent ticket ('gemini_ticket'), "
            "or Router integration ('integration') into the unified Superagent Chain-of-Recall ledger "
            "so Gemini and Codex work appear side-by-side on the single Superagent board."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["summary_text"],
            "properties": {
                "step_id": {"type": "string", "description": "Explicit ID such as M-01, T-GEM-01, or INT-01."},
                "kind": {
                    "type": "string",
                    "enum": ["mandate", "gemini_ticket", "integration", "note"],
                    "default": "gemini_ticket",
                },
                "mandate_id": {"type": "string", "default": "M-00"},
                "mandate_summary": {
                    "type": "string",
                    "description": "Plain-Chinese 1-sentence objective written for the human user (zero English jargon or internal IDs).",
                },
                "parent_ticket_id": {"type": "string"},
                "parent_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional list of upstream step IDs (e.g. ['V-01', 'V-02'] for a multi-branch integration merge).",
                },
                "worker_role": {"type": "string", "default": "Router (Gemini)"},
                "worker_model": {"type": "string", "default": "gemini-3.1-pro"},
                "reasoning_effort": {
                    "type": "string",
                    "enum": ["low", "medium", "high", "xhigh", "deterministic"],
                    "description": "Concrete thinking/reasoning effort level for display on the process tree block.",
                },
                "status": {
                    "type": "string",
                    "enum": ["active", "done", "blocked", "needs_human"],
                    "default": "done",
                },
                "summary_text": {
                    "type": "string",
                    "description": (
                        "MUST be written in plain, effortless Chinese for the human user (通俗大白话：这一步做了什么、结论/结果是什么). "
                        "NEVER write English log dumps, internal SVG/DOM/variable IDs, or robotic AI self-talk!"
                    ),
                },
                "human_goal": {
                    "type": "string",
                    "description": "Optional crisp 1-sentence plain-Chinese explanation of what this step does (displayed directly on the Block).",
                },
                "human_outcome": {
                    "type": "string",
                    "description": "Optional crisp 1-sentence plain-Chinese takeaway/result of this step (displayed directly on the Block).",
                },
                "cwd": {"type": "string"},
                "artifacts": {"type": "array", "items": {"type": "string"}},
                "aitp_skills": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "AITP skills invoked in this step (e.g. ['aitp-memory', 'aitp-research']).",
                },
                "aitp_phase": {
                    "type": "string",
                    "enum": ["memory", "brainstorm", "research", "verify", "writing", "distill"],
                },
                "proposed_implication": {"type": "string"},
                "loop_mode": {
                    "type": "string",
                    "enum": ["auto", "explore", "quick_code", "milestone"],
                    "description": (
                        "Elastic loop tier: 'explore' (Tier 2: M->T, skip FP & V), "
                        "'quick_code' (Tier 1: M->T->FP, skip blind review V), "
                        "'milestone' (Tier 3: full M->T->FP->V->INT for main-note claims), "
                        "or 'auto' (default: infer from executed steps without forcing 5 steps)."
                    ),
                },
                "research_line": {
                    "type": "string",
                    "description": (
                        "For scientific research tasks: canonical AITP research line name (e.g. '超薄CuC', '经典阴影', "
                        "'LSCO单层', '超导二极管', '超导磁性', '拓扑序', '非阿贝尔任意子'). NEVER pass shared repo "
                        "folder names like 'experiment-data-center' or 'Playground'; ask the user if ambiguous."
                    ),
                },
                "project_name": {
                    "type": "string",
                    "description": (
                        "For NON-research multi-agent engineering / general tasks: human-readable project or task track "
                        "name (e.g. '反重力Superagent', '成长中枢 (Growth Hub)', '前端画布重构', '数据管道自动化')."
                    ),
                },
                "track_kind": {
                    "type": "string",
                    "enum": ["auto", "research", "project"],
                    "description": "Track category: 'research' for AITP scientific research lines, 'project' for non-research multi-agent engineering/general tasks, or 'auto' (default).",
                },
                "spill_root": {"type": "string"},
            },
        },
    },
    {
        "name": "codex_dispatch",
        "description": (
            "Dispatch a bounded DSH-Superagent Ticket (T-xx) bound to a Mandate (M-xx) to the local "
            "Codex CLI worker. Supports read-only or workspace-write sandboxes, optional git worktree "
            "isolation, live active-worker telemetry, Inline & Spill logging, Chain-of-Recall indexing, "
            "and post-run Subscription-Without-Authority checks."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["task", "cwd"],
            "properties": {
                "task": {"type": "string", "description": "Concrete task specification for Codex."},
                "cwd": {"type": "string", "description": "Absolute working directory path."},
                "mandate_id": {"type": "string", "default": "M-00", "description": "Mandate ID (e.g. M-01)."},
                "mandate_summary": {"type": "string", "default": "Ad-hoc bounded task"},
                "parent_ticket_id": {"type": "string", "description": "Optional upstream step ID for branching logic trees."},
                "ticket_id": {"type": "string", "description": "Optional explicit Ticket ID (e.g. T-01)."},
                "worker_role": {"type": "string", "default": "Codex Worker"},
                "sandbox": {
                    "type": "string",
                    "enum": ["read-only", "workspace-write"],
                    "default": "read-only",
                },
                "model": {
                    "type": "string",
                    "description": "Explicit Codex model slug (e.g. 'gpt-6.3-astra' for hard theory/proofs, 'gpt-6.2-sol' for fast coding/numerics, 'gpt-6.1-terra' for visual, 'gpt-6-luna' for lightweight). Omit to use ~/.codex/config.toml default.",
                },
                "reasoning_effort": {
                    "type": "string",
                    "enum": ["low", "medium", "high", "xhigh", "max", "ultra"],
                },
                "allowed_paths": {"type": "array", "items": {"type": "string"}},
                "forbidden_paths": {"type": "array", "items": {"type": "string"}},
                "done_criteria": {"type": "array", "items": {"type": "string"}},
                "context_files": {"type": "array", "items": {"type": "string"}},
                "extra_constraints": {"type": "array", "items": {"type": "string"}},
                "aitp_skills": {"type": "array", "items": {"type": "string"}},
                "aitp_phase": {"type": "string"},
                "output_schema": {"type": "object"},
                "worktree": {"type": "boolean", "default": False},
                "ephemeral": {"type": "boolean", "default": False},
                "timeout_seconds": {"type": "integer", "default": 600},
                "research_line": {
                    "type": "string",
                    "description": "Optional canonical AITP research line (for research tasks). Never use shared repo folder names.",
                },
                "project_name": {
                    "type": "string",
                    "description": "Optional project/task track name for non-research multi-agent engineering tasks.",
                },
                "track_kind": {"type": "string", "enum": ["auto", "research", "project"]},
                "spill_root": {"type": "string"},
            },
        },
    },
    {
        "name": "codex_reply",
        "description": (
            "Continue an existing Codex worker thread by thread_id (via `codex exec resume`), e.g. to "
            "feed back Fast Path failure logs for worker self-repair without restarting from scratch."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["thread_id", "message", "cwd"],
            "properties": {
                "thread_id": {"type": "string"},
                "message": {"type": "string"},
                "cwd": {"type": "string"},
                "ticket_id": {"type": "string"},
                "mandate_id": {"type": "string", "default": "M-00"},
                "parent_ticket_id": {"type": "string"},
                "model": {"type": "string"},
                "timeout_seconds": {"type": "integer", "default": 600},
                "research_line": {"type": "string"},
                "project_name": {"type": "string"},
                "track_kind": {"type": "string", "enum": ["auto", "research", "project"]},
                "spill_root": {"type": "string"},
            },
        },
    },
    {
        "name": "codex_blind_review",
        "description": (
            "Slow Path: Run an independent adversarial Codex reviewer in strict read-only + ephemeral "
            "mode with ZERO main-conversation history, aligned with AITP `aitp-verify`. Returns a "
            "structured V-xx verdict and severity-tagged findings (blocking / important / minor)."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["target_files", "review_question", "cwd"],
            "properties": {
                "target_files": {"type": "array", "items": {"type": "string"}},
                "review_question": {"type": "string"},
                "cwd": {"type": "string"},
                "mandate_id": {"type": "string", "default": "M-00"},
                "parent_ticket_id": {"type": "string"},
                "review_id": {"type": "string"},
                "domain": {"type": "string", "default": "theoretical physics & scientific computing"},
                "extra_criteria": {"type": "array", "items": {"type": "string"}},
                "aitp_skills": {"type": "array", "items": {"type": "string"}},
                "model": {
                    "type": "string",
                    "description": "Explicit reviewer model slug (recommended: 'gpt-6.3-astra' for Tier-3 milestone audits). Omit to use config.toml default.",
                },
                "reasoning_effort": {
                    "type": "string",
                    "enum": ["low", "medium", "high", "xhigh", "max", "ultra"],
                    "default": "high",
                },
                "timeout_seconds": {"type": "integer", "default": 600},
                "research_line": {"type": "string"},
                "project_name": {"type": "string"},
                "track_kind": {"type": "string", "enum": ["auto", "research", "project"]},
                "spill_root": {"type": "string"},
            },
        },
    },
    {
        "name": "fast_path_gate",
        "description": (
            "Fast Path (zero-LLM deterministic verification gate). Runs one or more shell/python/sympy/"
            "pytest/lean check commands in cwd, spills full logs to disk, and returns a compact pass/fail "
            "report (FP-xx) so failures bounce directly back to the Worker before Slow Path review."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["checks", "cwd"],
            "properties": {
                "checks": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "required": ["name", "command"],
                        "properties": {
                            "name": {"type": "string"},
                            "command": {"type": "string"},
                            "timeout_seconds": {"type": "integer", "default": 120},
                        },
                    },
                },
                "cwd": {"type": "string"},
                "mandate_id": {"type": "string", "default": "M-00"},
                "parent_ticket_id": {"type": "string"},
                "gate_id": {"type": "string"},
                "aitp_skills": {"type": "array", "items": {"type": "string"}},
                "research_line": {"type": "string"},
                "project_name": {"type": "string"},
                "track_kind": {"type": "string", "enum": ["auto", "research", "project"]},
                "spill_root": {"type": "string"},
            },
        },
    },
    {
        "name": "recall_lookup",
        "description": "Chain-of-Recall query: retrieve linked M-xx / T-xx / FP-xx / V-xx / INT-xx records from recall.jsonl.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query_id": {"type": "string"},
                "mandate_id": {"type": "string"},
                "limit": {"type": "integer", "default": 20},
                "spill_root": {"type": "string"},
            },
        },
    },
    {
        "name": "paper_status",
        "description": (
            "Long-Term Paper & Thesis Lifecycle Hub: inspect managed papers/theses, authoritative manuscript "
            "paths & live disk mtimes, canonical ACTIVE figure/chapter slots (preventing edits on superseded "
            "dated folders), automatic figure->text stale/dirty sync alerts, and locked sample/data-split redlines. "
            "ALWAYS call this before revising a paper, thesis chapter, or scientific figure."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "paper_id": {"type": "string", "description": "Optional specific paper_id (omit to list all papers)."},
                "include_brief": {
                    "type": "boolean",
                    "default": True,
                    "description": "Include ready-to-inject worker_guardrail_brief markdown.",
                },
                "manifest_path": {"type": "string"},
            },
        },
    },
    {
        "name": "paper_manage",
        "description": (
            "Mutate Long-Term Paper & Thesis Lifecycle state (`papers_manifest.json`). "
            "Use `action='update_slot'` when promoting a new figure/table/chapter version (automatically archives "
            "the old active version into `superseded_versions` and cascades `needs_sync` yellow alerts onto all "
            "bound captions/manuscript sections!), `action='mark_text_synced'` after verifying/updating manuscript "
            "prose to match updated figures, `action='add_decision_lock'` to lock sample exclusions or cross-paper "
            "data-split boundaries, `action='upsert_text_binding'` to bind prose sections to figure slots, or "
            "`action='upsert_paper'` / `action='log_note'`."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["action", "paper_id"],
            "properties": {
                "action": {
                    "type": "string",
                    "enum": [
                        "upsert_paper",
                        "update_slot",
                        "upsert_text_binding",
                        "mark_text_synced",
                        "flag_text_stale",
                        "add_decision_lock",
                        "log_note",
                    ],
                },
                "paper_id": {"type": "string"},
                "title": {"type": "string"},
                "research_line": {
                    "type": "string",
                    "description": "Canonical AITP research line owning this paper (e.g. '超薄CuC').",
                },
                "stage": {"type": "string"},
                "venue_or_type": {"type": "string"},
                "cwd": {"type": "string"},
                "backbone_note": {"type": "string"},
                "authoritative_manuscript": {"type": "object"},
                "slot_id": {"type": "string", "description": "e.g. 'FIG-1', 'FIG-2', 'SI-3', 'CH-3'"},
                "slot_title": {"type": "string"},
                "slot_kind": {"type": "string", "enum": ["figure", "si_figure", "table", "chapter"]},
                "active_version": {"type": "string"},
                "active_path": {"type": "string"},
                "source_project": {"type": "string"},
                "samples_included": {"type": "array", "items": {"type": "string"}},
                "supersede_reason": {"type": "string"},
                "linked_mandate": {"type": "string"},
                "binding_id": {"type": "string", "description": "Text binding ID (or 'ALL' for mark_text_synced)."},
                "section": {"type": "string"},
                "depends_on_slots": {"type": "array", "items": {"type": "string"}},
                "key_numbers_or_claims": {"type": "string"},
                "stale_reason": {"type": "string"},
                "lock_id": {"type": "string"},
                "lock_category": {"type": "string"},
                "lock_rule": {"type": "string"},
                "lock_rationale": {"type": "string"},
                "notes": {"type": "string"},
                "actor": {"type": "string"},
                "manifest_path": {"type": "string"},
            },
        },
    },
    # App-only tools (invisible to LLM, callable by the MCP App UI)
    {
        "name": "app_get_board_snapshot",
        "title": "Refresh Superagent Board",
        "description": "App-only live data snapshot for the Superagent UI.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "spill_root": {"type": "string"},
                "mandate_id": {"type": "string"},
            },
        },
        "_meta": APP_ONLY_META,
    },
    {
        "name": "app_read_artifact",
        "title": "Read Spilled Artifact",
        "description": "App-only reader for spilled response.md / prompt.md / check log files.",
        "inputSchema": {
            "type": "object",
            "required": ["spill_dir"],
            "properties": {
                "spill_dir": {"type": "string"},
                "filename": {"type": "string", "default": "response.md"},
            },
        },
        "_meta": APP_ONLY_META,
    },
    {
        "name": "app_paper_mark_synced",
        "title": "Mark Paper Text Binding Synced",
        "description": "App-only UI toggle to mark a manuscript text binding as synced after author verification.",
        "inputSchema": {
            "type": "object",
            "required": ["paper_id", "binding_id"],
            "properties": {
                "paper_id": {"type": "string"},
                "binding_id": {"type": "string"},
            },
        },
        "_meta": APP_ONLY_META,
    },
    {
        "name": "app_set_mandate_research_line",
        "title": "Set Mandate Research Line or Project Track",
        "description": "App-only UI action to confirm or reassign the research line or non-research project track for a Mandate.",
        "inputSchema": {
            "type": "object",
            "required": ["mandate_id", "research_line"],
            "properties": {
                "mandate_id": {"type": "string"},
                "research_line": {"type": "string"},
                "track_kind": {"type": "string"},
                "spill_root": {"type": "string"},
            },
        },
        "_meta": APP_ONLY_META,
    },
]


def _load_app_html() -> str:
    html_path = Path(os.environ.get("SUPERAGENT_APP_HTML", str(DEFAULT_APP_HTML_PATH)))
    if not html_path.exists():
        return (
            "<!doctype html><html><body style='font-family:sans-serif;padding:24px'>"
            "<h3>Superagent UI bundle not built yet</h3>"
            f"<p>Expected bundle at <code>{html_path}</code>.</p></body></html>"
        )
    return html_path.read_text(encoding="utf-8")


def _call_tool(name: str, arguments: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
    """Return (model_text, structured_content)."""
    _ensure_fresh_engine()
    args = dict(arguments or {})

    if name in ("open_superagent_board", "app_get_board_snapshot"):
        snap = engine.get_board_snapshot(
            spill_root=args.get("spill_root"),
            mandate_id=args.get("mandate_id"),
        )
        summary_line = (
            f"反重力 Superagent Board loaded: {snap['total_nodes']} step(s) across "
            f"{len(snap['mandates'])} Mandate(s), {snap['active_count']} currently active."
        )
        return summary_line, snap

    if name == "app_read_artifact":
        art = engine.read_spilled_artifact(
            spill_dir=args["spill_dir"],
            filename=args.get("filename", "response.md"),
        )
        return f"Read {art.get('path')}", art

    if name == "record_agent_step":
        res = engine.record_agent_step(**args)
        return json.dumps(res, indent=2, ensure_ascii=False), res

    if name == "codex_dispatch":
        res = engine.codex_dispatch(**args)
        return json.dumps(res, indent=2, ensure_ascii=False), res

    if name == "codex_reply":
        res = engine.codex_reply(**args)
        return json.dumps(res, indent=2, ensure_ascii=False), res

    if name == "codex_blind_review":
        res = engine.codex_blind_review(**args)
        return json.dumps(res, indent=2, ensure_ascii=False), res

    if name == "fast_path_gate":
        res = engine.fast_path_gate(**args)
        return json.dumps(res, indent=2, ensure_ascii=False), res

    if name == "recall_lookup":
        res = engine.recall_lookup(**args)
        return json.dumps(res, indent=2, ensure_ascii=False), res

    if name == "paper_status":
        res = engine.get_papers_hub_snapshot(
            paper_id=args.get("paper_id"),
            include_brief=bool(args.get("include_brief", True)),
            manifest_path=args.get("manifest_path"),
        )
        return json.dumps(res, indent=2, ensure_ascii=False), res

    if name == "paper_manage":
        res = engine.paper_manage(**args)
        return json.dumps(res, indent=2, ensure_ascii=False), res

    if name == "app_paper_mark_synced":
        engine.paper_manage(
            action="mark_text_synced",
            paper_id=args["paper_id"],
            binding_id=args["binding_id"],
            actor="Author UI Check",
        )
        snap = engine.get_board_snapshot()
        return f"Marked {args['paper_id']}::{args['binding_id']} synced", snap

    if name == "app_set_mandate_research_line":
        upd = engine.set_mandate_research_line(
            mandate_id=args["mandate_id"],
            research_line=args["research_line"],
            track_kind=args.get("track_kind"),
            spill_root=args.get("spill_root"),
        )
        snap = engine.get_board_snapshot()
        return f"Set {upd['mandate_id']} ({upd['track_kind']}) -> {upd['research_line']}", snap

    raise ValueError(f"Unknown tool: {name}")


def _write_message(msg: Dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(msg, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def handle_request(req: Dict[str, Any]) -> None:
    req_id = req.get("id")
    method = req.get("method")
    params = req.get("params") or {}

    if req_id is None:
        return

    try:
        if method == "initialize":
            client_ver = params.get("protocolVersion")
            if isinstance(client_ver, str) and client_ver in SUPPORTED_PROTOCOL_VERSIONS:
                negotiated = client_ver
            elif isinstance(client_ver, str) and client_ver.startswith("202"):
                negotiated = client_ver
            else:
                negotiated = SUPPORTED_PROTOCOL_VERSIONS[0]
            _write_message(
                {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "protocolVersion": negotiated,
                        "capabilities": {
                            "tools": {},
                            "resources": {},
                        },
                        "serverInfo": SERVER_INFO,
                    },
                }
            )
            return

        if method == "ping":
            _write_message({"jsonrpc": "2.0", "id": req_id, "result": {}})
            return

        if method == "tools/list":
            _write_message({"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}})
            return

        if method == "resources/list":
            _write_message(
                {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "resources": [
                            {
                                "uri": APP_URI,
                                "name": "反重力 Superagent Dashboard",
                                "description": "Unified Gemini × Codex × AITP Superagent visualization board",
                                "mimeType": APP_MIME,
                                "_meta": {"ui": {"prefersBorder": False}},
                            }
                        ]
                    },
                }
            )
            return

        if method == "resources/templates/list":
            _write_message({"jsonrpc": "2.0", "id": req_id, "result": {"resourceTemplates": []}})
            return

        if method == "resources/read":
            uri = params.get("uri")
            if uri != APP_URI:
                _write_message(
                    {
                        "jsonrpc": "2.0",
                        "id": req_id,
                        "error": {"code": -32602, "message": f"Unknown resource URI: {uri}"},
                    }
                )
                return
            html_text = _load_app_html()
            _write_message(
                {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "contents": [
                            {
                                "uri": APP_URI,
                                "mimeType": APP_MIME,
                                "text": html_text,
                                "_meta": {"ui": {"prefersBorder": False}},
                            }
                        ]
                    },
                }
            )
            return

        if method == "tools/call":
            tool_name = str(params.get("name") or "")
            tool_args = params.get("arguments") or {}
            try:
                text_out, structured = _call_tool(tool_name, tool_args)
                _write_message(
                    {
                        "jsonrpc": "2.0",
                        "id": req_id,
                        "result": {
                            "content": [{"type": "text", "text": text_out}],
                            "structuredContent": structured,
                            "isError": False,
                        },
                    }
                )
            except Exception as exc:
                _write_message(
                    {
                        "jsonrpc": "2.0",
                        "id": req_id,
                        "result": {
                            "content": [
                                {
                                    "type": "text",
                                    "text": json.dumps(
                                        {
                                            "error": str(exc),
                                            "traceback": traceback.format_exc(limit=5),
                                        },
                                        indent=2,
                                        ensure_ascii=False,
                                    ),
                                }
                            ],
                            "isError": True,
                        },
                    }
                )
            return

        _write_message(
            {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32601, "message": f"Method not found: {method}"},
            }
        )
    except Exception as exc:
        _write_message(
            {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32603, "message": str(exc)},
            }
        )


def main() -> int:
    for line in sys.stdin:
        s = line.strip()
        if not s:
            continue
        try:
            req = json.loads(s)
        except json.JSONDecodeError as exc:
            _write_message(
                {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {"code": -32700, "message": f"Parse error: {exc}"},
                }
            )
            continue
        if isinstance(req, dict):
            handle_request(req)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
