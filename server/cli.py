#!/usr/bin/env python3
"""
CLI entrypoint for 反重力 Superagent (Antigravity Superagent).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

import engine  # noqa: E402


def _parse_checks(raw_checks: List[str]) -> List[Dict[str, Any]]:
    checks: List[Dict[str, Any]] = []
    for idx, item in enumerate(raw_checks, 1):
        if "=" in item:
            name, cmd = item.split("=", 1)
        else:
            name, cmd = f"check_{idx}", item
        checks.append({"name": name.strip(), "command": cmd.strip()})
    return checks


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="antigravity-superagent")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_disp = sub.add_parser("dispatch", help="Dispatch a Ticket to Codex")
    p_disp.add_argument("--cwd", required=True)
    p_disp.add_argument("--task", required=True)
    p_disp.add_argument("--mandate", default="M-00")
    p_disp.add_argument("--mandate-summary", default="Ad-hoc bounded task")
    p_disp.add_argument("--parent-ticket", default=None)
    p_disp.add_argument("--ticket", default=None)
    p_disp.add_argument("--role", default="Codex Worker")
    p_disp.add_argument("--sandbox", choices=["read-only", "workspace-write"], default="read-only")
    p_disp.add_argument("--model", default=None)
    p_disp.add_argument("--effort", default=None)
    p_disp.add_argument("--allowed", nargs="*", default=None)
    p_disp.add_argument("--forbidden", nargs="*", default=None)
    p_disp.add_argument("--done", nargs="*", default=None)
    p_disp.add_argument("--context", nargs="*", default=None)
    p_disp.add_argument("--worktree", action="store_true")
    p_disp.add_argument("--ephemeral", action="store_true")
    p_disp.add_argument("--timeout", type=int, default=600)
    p_disp.add_argument("--research-line", default=None)
    p_disp.add_argument("--project", dest="project_name", default=None)
    p_disp.add_argument("--track-kind", choices=["auto", "research", "project"], default=None)
    p_disp.add_argument("--spill-root", default=engine.DEFAULT_SPILL_ROOT)

    p_rep = sub.add_parser("reply", help="Reply to an existing Codex thread")
    p_rep.add_argument("--cwd", required=True)
    p_rep.add_argument("--thread-id", required=True)
    p_rep.add_argument("--message", required=True)
    p_rep.add_argument("--mandate", default="M-00")
    p_rep.add_argument("--parent-ticket", default=None)
    p_rep.add_argument("--ticket", default=None)
    p_rep.add_argument("--model", default=None)
    p_rep.add_argument("--timeout", type=int, default=600)
    p_rep.add_argument("--research-line", default=None)
    p_rep.add_argument("--spill-root", default=engine.DEFAULT_SPILL_ROOT)

    p_rev = sub.add_parser("blind-review", help="Run independent read-only Codex blind review (V-xx)")
    p_rev.add_argument("--cwd", required=True)
    p_rev.add_argument("--files", nargs="+", required=True)
    p_rev.add_argument("--question", required=True)
    p_rev.add_argument("--mandate", default="M-00")
    p_rev.add_argument("--parent-ticket", default=None)
    p_rev.add_argument("--review", default=None)
    p_rev.add_argument("--domain", default="theoretical physics & scientific computing")
    p_rev.add_argument("--criteria", nargs="*", default=None)
    p_rev.add_argument("--model", default=None)
    p_rev.add_argument("--effort", default="high")
    p_rev.add_argument("--timeout", type=int, default=600)
    p_rev.add_argument("--research-line", default=None)
    p_rev.add_argument("--spill-root", default=engine.DEFAULT_SPILL_ROOT)

    p_fp = sub.add_parser("fast-path", help="Run deterministic zero-LLM Fast Path gate (FP-xx)")
    p_fp.add_argument("--cwd", required=True)
    p_fp.add_argument("--check", action="append", required=True, help="Format: name=command")
    p_fp.add_argument("--mandate", default="M-00")
    p_fp.add_argument("--parent-ticket", default=None)
    p_fp.add_argument("--gate", default=None)
    p_fp.add_argument("--research-line", default=None)
    p_fp.add_argument("--spill-root", default=engine.DEFAULT_SPILL_ROOT)

    p_step = sub.add_parser("record-step", help="Record a Gemini Mandate / Ticket / Integration step")
    p_step.add_argument("--id", dest="step_id", default=None)
    p_step.add_argument("--kind", choices=["mandate", "gemini_ticket", "integration", "note"], default="gemini_ticket")
    p_step.add_argument("--mandate", default="M-00")
    p_step.add_argument("--mandate-summary", default=None)
    p_step.add_argument("--parent-ticket", default=None)
    p_step.add_argument("--parents", nargs="*", default=None)
    p_step.add_argument("--role", default="Router (Gemini)")
    p_step.add_argument("--model", default=engine.DEFAULT_GEMINI_MODEL)
    p_step.add_argument("--effort", default=None, help="Thinking effort (low/medium/high/xhigh)")
    p_step.add_argument("--status", choices=["active", "done", "blocked", "needs_human"], default="done")
    p_step.add_argument("--summary", required=True)
    p_step.add_argument("--cwd", default=None)
    p_step.add_argument("--artifacts", nargs="*", default=None)
    p_step.add_argument("--aitp-skills", nargs="*", default=None)
    p_step.add_argument("--aitp-phase", default=None)
    p_step.add_argument("--implication", default=None)
    p_step.add_argument(
        "--loop-mode",
        choices=["auto", "explore", "quick_code", "milestone"],
        default=None,
        help="Elastic loop tier (explore=M->T, quick_code=M->T->FP, milestone=full M->T->FP->V->INT)",
    )
    p_step.add_argument("--research-line", default=None, help="Canonical AITP research line (e.g. 超薄CuC)")
    p_step.add_argument("--project", dest="project_name", default=None, help="Non-research multi-agent project name")
    p_step.add_argument("--track-kind", choices=["auto", "research", "project"], default=None)
    p_step.add_argument("--human-goal", default=None, help="Plain-Chinese 1-sentence goal for Block display")
    p_step.add_argument("--human-outcome", default=None, help="Plain-Chinese 1-sentence outcome for Block display")
    p_step.add_argument("--spill-root", default=engine.DEFAULT_SPILL_ROOT)

    p_line = sub.add_parser("set-line", help="Assign or override canonical research line or project track for a Mandate")
    p_line.add_argument("--mandate", required=True)
    p_line.add_argument("--research-line", required=True)
    p_line.add_argument("--track-kind", choices=["auto", "research", "project"], default=None)
    p_line.add_argument("--spill-root", default="ALL")

    p_rec = sub.add_parser("recall", help="Query Chain-of-Recall index")
    p_rec.add_argument("--id", dest="query_id", default=None)
    p_rec.add_argument("--mandate", default=None)
    p_rec.add_argument("--limit", type=int, default=20)
    p_rec.add_argument("--spill-root", default=engine.DEFAULT_SPILL_ROOT)

    p_board = sub.add_parser("board-data", help="Dump unified dashboard snapshot JSON")
    p_board.add_argument("--spill-root", default="ALL")
    p_board.add_argument("--mandate", default=None)

    p_pstat = sub.add_parser("paper-status", help="Inspect Long-Term Paper & Thesis Lifecycle Hub")
    p_pstat.add_argument("--paper-id", default=None)
    p_pstat.add_argument("--manifest", default=None)

    p_pmgr = sub.add_parser("paper-manage", help="Update canonical paper slot, sync state, or decision lock")
    p_pmgr.add_argument(
        "--action",
        required=True,
        choices=[
            "upsert_paper",
            "update_slot",
            "upsert_text_binding",
            "mark_text_synced",
            "flag_text_stale",
            "add_decision_lock",
            "log_note",
        ],
    )
    p_pmgr.add_argument("--paper-id", required=True)
    p_pmgr.add_argument("--title", default=None)
    p_pmgr.add_argument("--research-line", default=None)
    p_pmgr.add_argument("--stage", default=None)
    p_pmgr.add_argument("--slot-id", default=None)
    p_pmgr.add_argument("--slot-title", default=None)
    p_pmgr.add_argument("--slot-kind", default=None)
    p_pmgr.add_argument("--active-version", default=None)
    p_pmgr.add_argument("--active-path", default=None)
    p_pmgr.add_argument("--source-project", default=None)
    p_pmgr.add_argument("--samples", nargs="*", default=None)
    p_pmgr.add_argument("--supersede-reason", default=None)
    p_pmgr.add_argument("--mandate", default=None)
    p_pmgr.add_argument("--binding-id", default=None)
    p_pmgr.add_argument("--section", default=None)
    p_pmgr.add_argument("--depends", nargs="*", default=None)
    p_pmgr.add_argument("--claims", default=None)
    p_pmgr.add_argument("--stale-reason", default=None)
    p_pmgr.add_argument("--lock-id", default=None)
    p_pmgr.add_argument("--lock-category", default=None)
    p_pmgr.add_argument("--lock-rule", default=None)
    p_pmgr.add_argument("--notes", default=None)
    p_pmgr.add_argument("--manifest", default=None)

    args = parser.parse_args(argv)
    if args.cmd == "dispatch":
        res = engine.codex_dispatch(
            task=args.task,
            cwd=args.cwd,
            mandate_id=args.mandate,
            mandate_summary=args.mandate_summary,
            parent_ticket_id=args.parent_ticket,
            ticket_id=args.ticket,
            worker_role=args.role,
            sandbox=args.sandbox,
            model=args.model,
            reasoning_effort=args.effort,
            allowed_paths=args.allowed,
            forbidden_paths=args.forbidden,
            done_criteria=args.done,
            context_files=args.context,
            worktree=args.worktree,
            ephemeral=args.ephemeral,
            timeout_seconds=args.timeout,
            research_line=args.research_line,
            project_name=args.project_name,
            track_kind=args.track_kind,
            human_goal=args.human_goal,
            human_outcome=args.human_outcome,
            spill_root=args.spill_root,
        )
    elif args.cmd == "reply":
        res = engine.codex_reply(
            thread_id=args.thread_id,
            message=args.message,
            cwd=args.cwd,
            ticket_id=args.ticket,
            mandate_id=args.mandate,
            parent_ticket_id=args.parent_ticket,
            model=args.model,
            timeout_seconds=args.timeout,
            research_line=args.research_line,
            spill_root=args.spill_root,
        )
    elif args.cmd == "blind-review":
        res = engine.codex_blind_review(
            target_files=args.files,
            review_question=args.question,
            cwd=args.cwd,
            mandate_id=args.mandate,
            parent_ticket_id=args.parent_ticket,
            review_id=args.review,
            domain=args.domain,
            extra_criteria=args.criteria,
            model=args.model,
            reasoning_effort=args.effort,
            timeout_seconds=args.timeout,
            research_line=args.research_line,
            spill_root=args.spill_root,
        )
    elif args.cmd == "fast-path":
        res = engine.fast_path_gate(
            checks=_parse_checks(args.check),
            cwd=args.cwd,
            mandate_id=args.mandate,
            parent_ticket_id=args.parent_ticket,
            gate_id=args.gate,
            research_line=args.research_line,
            spill_root=args.spill_root,
        )
    elif args.cmd == "record-step":
        res = engine.record_agent_step(
            step_id=args.step_id,
            kind=args.kind,
            mandate_id=args.mandate,
            mandate_summary=args.mandate_summary,
            parent_ticket_id=args.parent_ticket,
            parent_ids=args.parents,
            worker_role=args.role,
            worker_model=args.model,
            reasoning_effort=args.effort,
            status=args.status,
            summary_text=args.summary,
            cwd=args.cwd,
            artifacts=args.artifacts,
            aitp_skills=args.aitp_skills,
            aitp_phase=args.aitp_phase,
            proposed_implication=args.implication,
            loop_mode=args.loop_mode,
            research_line=args.research_line,
            project_name=args.project_name,
            track_kind=args.track_kind,
            human_goal=args.human_goal,
            human_outcome=args.human_outcome,
            spill_root=args.spill_root,
        )
    elif args.cmd == "set-line":
        res = engine.set_mandate_research_line(
            mandate_id=args.mandate,
            research_line=args.research_line,
            track_kind=args.track_kind,
            spill_root=args.spill_root,
        )
    elif args.cmd == "board-data":
        res = engine.get_board_snapshot(
            spill_root=args.spill_root,
            mandate_id=args.mandate,
        )
    elif args.cmd == "paper-status":
        res = engine.get_papers_hub_snapshot(
            paper_id=args.paper_id,
            include_brief=True,
            manifest_path=args.manifest,
        )
    elif args.cmd == "paper-manage":
        res = engine.paper_manage(
            action=args.action,
            paper_id=args.paper_id,
            title=args.title,
            research_line=args.research_line,
            stage=args.stage,
            slot_id=args.slot_id,
            slot_title=args.slot_title,
            slot_kind=args.slot_kind,
            active_version=args.active_version,
            active_path=args.active_path,
            source_project=args.source_project,
            samples_included=args.samples,
            supersede_reason=args.supersede_reason,
            linked_mandate=args.mandate,
            binding_id=args.binding_id,
            section=args.section,
            depends_on_slots=args.depends,
            key_numbers_or_claims=args.claims,
            stale_reason=args.stale_reason,
            lock_id=args.lock_id,
            lock_category=args.lock_category,
            lock_rule=args.lock_rule,
            notes=args.notes,
            manifest_path=args.manifest,
        )
    else:
        res = engine.recall_lookup(
            query_id=args.query_id,
            mandate_id=args.mandate,
            limit=args.limit,
            spill_root=args.spill_root,
        )

    print(json.dumps(res, indent=2, ensure_ascii=False))
    if args.cmd == "fast-path" and not res.get("passed"):
        return 1
    if args.cmd in ("dispatch", "reply", "blind-review") and res.get("exit_code", 0) != 0:
        return int(res.get("exit_code") or 1)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
