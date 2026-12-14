#!/usr/bin/env python3
"""
Unified execution & telemetry engine for 反重力 Superagent (Antigravity Superagent).

Unifies Gemini (Router / Theory & Literature Subagents / Workflows) and Codex CLI
(Compute & Formal Proof Workers / Zero-History Blind Reviewers) + deterministic
Fast Path gates into a single Chain-of-Recall ledger and live dashboard state.

Implements all six DSH-Superagent bounded-autonomy primitives:
  1. Router vs Worker separation
  2. Mandate (M-xx) vs Ticket (T-xx) separation
  3. Fast Path (FP-xx, zero-LLM) -> Slow Path (V-xx, blind adversarial review)
  4. Inline & Spill (compact inline summaries; full logs/artifacts on disk)
  5. Chain of Recall (recall.jsonl + active .active/ tracking across all models)
  6. Subscription Without Authority (automatic post-run forbidden_paths guard)
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


def _resolve_codex_bin() -> str:
    env_bin = os.environ.get("SUPERAGENT_CODEX_BIN")
    if env_bin:
        return env_bin
    local_bin = Path.home() / ".local" / "bin" / "codex"
    if local_bin.exists():
        return str(local_bin)
    found = shutil.which("codex")
    return found or str(local_bin)


def _default_spill_root() -> str:
    env_root = os.environ.get("SUPERAGENT_SPILL_ROOT")
    if env_root:
        return env_root
    playground_ws = Path.home() / "Playground" / "agent-workspace" / "superagent-runs"
    if playground_ws.parent.exists():
        return str(playground_ws)
    return str(Path.home() / ".cache" / "antigravity-superagent" / "runs")


DEFAULT_CODEX_BIN = _resolve_codex_bin()
DEFAULT_SPILL_ROOT = _default_spill_root()
DEFAULT_REGISTRY_PATH = os.environ.get(
    "SUPERAGENT_REGISTRY_PATH",
    str(Path(DEFAULT_SPILL_ROOT) / "roots_registry.json"),
)

DEFAULT_FORBIDDEN_PATTERNS = (
    "research.md",
    "AGENTS.md",
    "research-knowledge/",
)

BLIND_REVIEW_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": [
        "verdict",
        "summary",
        "checked_items",
        "findings",
        "unchecked_items",
        "recommended_next_action",
    ],
    "properties": {
        "verdict": {
            "type": "string",
            "enum": ["pass", "pass_with_caveats", "revise", "block"],
        },
        "summary": {"type": "string"},
        "checked_items": {
            "type": "array",
            "items": {"type": "string"},
        },
        "findings": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["severity", "location", "issue", "evidence", "suggested_fix"],
                "properties": {
                    "severity": {
                        "type": "string",
                        "enum": ["blocking", "important", "minor"],
                    },
                    "location": {"type": "string"},
                    "issue": {"type": "string"},
                    "evidence": {"type": "string"},
                    "suggested_fix": {"type": "string"},
                },
            },
        },
        "unchecked_items": {
            "type": "array",
            "items": {"type": "string"},
        },
        "recommended_next_action": {"type": "string"},
    },
}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def make_run_id(prefix: str) -> str:
    ts = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    suffix = f"{int(time.time() * 1000) % 1000:03d}"
    return f"{prefix}-{ts}-{suffix}"


def _clean_env(extra_env: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    env = os.environ.copy()
    if env.get("TERM") in (None, "", "dumb"):
        env["TERM"] = "xterm-256color"
    env.setdefault("LANG", "C.UTF-8")
    env.setdefault("LC_ALL", "C.UTF-8")
    if extra_env:
        env.update(extra_env)
    return env


# ---------------------------------------------------------------------------
# Spill-Root Registry & Race-Free Active Worker Tracking
# ---------------------------------------------------------------------------


def register_spill_root(spill_root: Path, label: Optional[str] = None) -> None:
    """Record a spill_root in roots_registry.json so the UI discovers all topics."""
    reg_path = Path(DEFAULT_REGISTRY_PATH)
    try:
        reg_path.parent.mkdir(parents=True, exist_ok=True)
        data: Dict[str, Any] = {"roots": []}
        if reg_path.exists():
            try:
                data = json.loads(reg_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                data = {"roots": []}
        roots: List[Dict[str, str]] = data.get("roots") or []
        resolved = str(spill_root.resolve())
        inferred_label = label or _infer_root_label(Path(resolved))
        updated = False
        for item in roots:
            if item.get("path") == resolved:
                item["updated_at"] = utc_now()
                if label:
                    item["label"] = label
                updated = True
                break
        if not updated:
            roots.append(
                {
                    "path": resolved,
                    "label": inferred_label,
                    "updated_at": utc_now(),
                }
            )
        data["roots"] = roots[-40:]
        tmp = reg_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(reg_path)
    except OSError:
        pass


def _infer_root_label(root: Path) -> str:
    if root.name in ("runs", "superagent-runs") and root.parent.name:
        if root.name == "superagent-runs":
            return "workspace / superagent-runs"
        return f"{root.parent.name} / {root.name}"
    return root.name or str(root)


def list_registered_roots(include_root: Optional[str] = None) -> List[Dict[str, str]]:
    reg_path = Path(DEFAULT_REGISTRY_PATH)
    seen: Dict[str, Dict[str, str]] = {}

    default_p = str(Path(DEFAULT_SPILL_ROOT).resolve())
    seen[default_p] = {
        "path": default_p,
        "label": _infer_root_label(Path(default_p)),
        "updated_at": "",
    }

    if reg_path.exists():
        try:
            raw = json.loads(reg_path.read_text(encoding="utf-8"))
            for item in raw.get("roots") or []:
                p = item.get("path")
                if p and Path(p).exists():
                    seen[p] = {
                        "path": p,
                        "label": item.get("label") or _infer_root_label(Path(p)),
                        "updated_at": item.get("updated_at") or "",
                    }
        except Exception:
            pass

    if include_root:
        inc = str(Path(include_root).resolve())
        if inc not in seen:
            seen[inc] = {
                "path": inc,
                "label": _infer_root_label(Path(inc)),
                "updated_at": utc_now(),
            }

    return sorted(seen.values(), key=lambda x: (x.get("updated_at") or "", x["path"]), reverse=True)


def _start_active_run(spill_root: Path, run_id: str, meta: Dict[str, Any]) -> Path:
    active_dir = spill_root / ".active"
    active_dir.mkdir(parents=True, exist_ok=True)
    safe_id = re.sub(r"[^a-zA-Z0-9._-]+", "_", run_id)
    marker = active_dir / f"{safe_id}.json"
    payload = {"id": run_id, "started_at": utc_now(), "pid": os.getpid(), **meta}
    marker.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    register_spill_root(spill_root)
    return marker


def _finish_active_run(marker: Optional[Path]) -> None:
    if marker is not None:
        try:
            marker.unlink(missing_ok=True)
        except OSError:
            pass


def _read_active_runs(spill_root: Path) -> List[Dict[str, Any]]:
    active_dir = spill_root / ".active"
    if not active_dir.exists():
        return []
    active: List[Dict[str, Any]] = []
    for p in sorted(active_dir.glob("*.json")):
        try:
            rec = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        pid = rec.get("pid")
        if isinstance(pid, int) and pid > 0:
            try:
                os.kill(pid, 0)
            except ProcessLookupError:
                # Clean up stale marker left by a killed process
                try:
                    p.unlink(missing_ok=True)
                except OSError:
                    pass
                continue
            except PermissionError:
                pass
        rec["spill_root"] = str(spill_root)
        active.append(rec)
    return active


# ---------------------------------------------------------------------------
# Workspace Snapshots & Subscription-Without-Authority Guard
# ---------------------------------------------------------------------------


def _git_status_snapshot(cwd: Path) -> Optional[Dict[str, str]]:
    try:
        proc = subprocess.run(
            ["git", "status", "--porcelain=v1", "-uall"],
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=10,
            env=_clean_env(),
        )
    except Exception:
        return None
    if proc.returncode != 0:
        return None
    snap: Dict[str, str] = {}
    for line in proc.stdout.splitlines():
        if len(line) < 4:
            continue
        code = line[:2]
        path = line[3:].strip()
        if " -> " in path:
            path = path.split(" -> ", 1)[1].strip()
        snap[path] = code
    return snap


def _file_mtime_snapshot(cwd: Path, max_files: int = 2000) -> Dict[str, Tuple[int, int]]:
    snap: Dict[str, Tuple[int, int]] = {}
    count = 0
    for root, dirs, files in os.walk(cwd):
        dirs[:] = [
            d
            for d in dirs
            if d not in {".git", "node_modules", "__pycache__", ".venv", "venv", ".active"}
        ]
        for fn in files:
            p = Path(root) / fn
            try:
                st = p.stat()
            except OSError:
                continue
            rel = str(p.relative_to(cwd))
            snap[rel] = (st.st_mtime_ns, st.st_size)
            count += 1
            if count >= max_files:
                return snap
    return snap


def _diff_changes(
    cwd: Path,
    before_git: Optional[Dict[str, str]],
    before_fs: Optional[Dict[str, Tuple[int, int]]],
) -> List[str]:
    if before_git is not None:
        after_git = _git_status_snapshot(cwd) or {}
        changed = sorted(p for p, st in after_git.items() if before_git.get(p) != st)
        if before_fs is not None:
            after_fs = _file_mtime_snapshot(cwd)
            for p, sig in after_fs.items():
                if before_fs.get(p) != sig and p not in changed:
                    changed.append(p)
        return sorted(set(changed))
    if before_fs is not None:
        after_fs = _file_mtime_snapshot(cwd)
        changed = [p for p, sig in after_fs.items() if before_fs.get(p) != sig]
        removed = [p for p in before_fs if p not in after_fs]
        return sorted(set(changed + removed))
    return []


def _filter_spill_paths(changed_files: List[str], cwd: Path, spill_root: Path) -> List[str]:
    try:
        rel_spill = spill_root.resolve().relative_to(cwd.resolve())
    except ValueError:
        return changed_files
    prefix = str(rel_spill).replace("\\", "/").strip("/")
    if not prefix or prefix == ".":
        return changed_files
    return [
        f
        for f in changed_files
        if not (f.replace("\\", "/") == prefix or f.replace("\\", "/").startswith(prefix + "/"))
    ]


def _matches_pattern(rel_path: str, pattern: str) -> bool:
    norm_p = rel_path.replace("\\", "/").lstrip("./")
    norm_pat = pattern.replace("\\", "/").lstrip("./")
    if not norm_pat:
        return False
    if norm_pat.endswith("/"):
        return norm_p.startswith(norm_pat) or f"/{norm_pat}" in f"/{norm_p}"
    return norm_p == norm_pat or norm_p.endswith(f"/{norm_pat}")


def check_authority_violations(
    changed_files: List[str],
    allowed_paths: Optional[List[str]] = None,
    forbidden_paths: Optional[List[str]] = None,
    enforce_default_forbidden: bool = True,
) -> Dict[str, List[str]]:
    effective_forbidden = list(forbidden_paths or [])
    if enforce_default_forbidden:
        for pat in DEFAULT_FORBIDDEN_PATTERNS:
            if pat not in effective_forbidden:
                effective_forbidden.append(pat)

    forbidden_hits: List[str] = []
    out_of_scope_hits: List[str] = []
    for f in changed_files:
        if any(_matches_pattern(f, pat) for pat in effective_forbidden):
            forbidden_hits.append(f)
        if allowed_paths:
            if not any(
                _matches_pattern(f, pat)
                or f.replace("\\", "/").startswith(pat.replace("\\", "/").rstrip("/") + "/")
                for pat in allowed_paths
            ):
                out_of_scope_hits.append(f)
    return {
        "forbidden_hits": forbidden_hits,
        "out_of_scope_hits": out_of_scope_hits,
    }


# ---------------------------------------------------------------------------
# Codex JSONL Parser & Ticket Prompt Builder
# ---------------------------------------------------------------------------


def _parse_codex_jsonl(raw_stdout: str) -> Dict[str, Any]:
    thread_id: Optional[str] = None
    last_agent_message: str = ""
    errors: List[str] = []
    usage: Optional[Dict[str, Any]] = None
    event_count = 0

    for line in raw_stdout.splitlines():
        s = line.strip()
        if not s or not s.startswith("{"):
            continue
        try:
            ev = json.loads(s)
        except json.JSONDecodeError:
            continue
        event_count += 1
        ev_type = ev.get("type", "")
        if ev_type == "thread.started":
            thread_id = ev.get("thread_id") or ev.get("threadId") or thread_id
        elif ev_type == "turn.completed":
            if isinstance(ev.get("usage"), dict):
                usage = ev["usage"]
        elif ev_type in ("error", "turn.failed"):
            msg = (
                ev.get("message")
                or (ev.get("error") or {}).get("message")
                or json.dumps(ev, ensure_ascii=False)
            )
            errors.append(str(msg))
        elif ev_type == "item.completed":
            item = ev.get("item") or {}
            if item.get("type") in ("agent_message", "message"):
                txt = item.get("text") or ""
                if txt:
                    last_agent_message = txt
        if not thread_id:
            for k in ("thread_id", "session_id", "conversation_id"):
                if isinstance(ev.get(k), str) and ev[k]:
                    thread_id = ev[k]
                    break

    return {
        "thread_id": thread_id,
        "last_agent_message": last_agent_message,
        "errors": errors,
        "usage": usage,
        "event_count": event_count,
    }


def _append_recall(spill_root: Path, record: Dict[str, Any]) -> Path:
    spill_root.mkdir(parents=True, exist_ok=True)
    register_spill_root(spill_root)
    recall_path = spill_root / "recall.jsonl"
    with recall_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    return recall_path


def build_ticket_prompt(
    *,
    ticket_id: str,
    mandate_id: str,
    mandate_summary: str,
    task: str,
    worker_role: str,
    allowed_paths: Optional[List[str]] = None,
    forbidden_paths: Optional[List[str]] = None,
    done_criteria: Optional[List[str]] = None,
    context_files: Optional[List[str]] = None,
    extra_constraints: Optional[List[str]] = None,
) -> str:
    lines = [
        f"# Superagent Ticket [{ticket_id}] (Bound to Mandate [{mandate_id}])",
        f"- **Worker Role**: {worker_role}",
        f"- **Mandate Summary**: {mandate_summary}",
        "",
        "## Task",
        task.strip(),
        "",
    ]
    if context_files:
        lines.append("## Context Files to Inspect")
        for cf in context_files:
            lines.append(f"- `{cf}`")
        lines.append("")
    if allowed_paths:
        lines.append("## Allowed Write Scope")
        for ap in allowed_paths:
            lines.append(f"- `{ap}`")
        lines.append("")
    eff_forbidden = list(forbidden_paths or [])
    for pat in DEFAULT_FORBIDDEN_PATTERNS:
        if pat not in eff_forbidden:
            eff_forbidden.append(pat)
    lines.append("## Forbidden Paths (Subscription Without Authority)")
    for fp in eff_forbidden:
        lines.append(f"- `{fp}` (DO NOT EDIT; return proposed implications to Router instead)")
    lines.append("")
    if done_criteria:
        lines.append("## Done Criteria & Self-Checks")
        for dc in done_criteria:
            lines.append(f"- {dc}")
        lines.append("")
    if extra_constraints:
        lines.append("## Additional Constraints")
        for ec in extra_constraints:
            lines.append(f"- {ec}")
        lines.append("")
    lines.extend(
        [
            "## Required Final Report Format (Inline Summary for Router)",
            "Keep your final reply concise and structured with:",
            "1. **Result**: Direct conclusion or deliverables produced.",
            "2. **Artifacts**: Exact file paths created or modified.",
            "3. **Checks Run**: Commands/tests/derivations actually verified and their outcomes.",
            "4. **Assumptions & Caveats**: Explicit assumptions, edge cases, or unresolved issues.",
            "5. **Proposed Parent Implication**: What Router should consider updating in the main note (do not edit it yourself).",
        ]
    )
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# Core Execution Primitives (Codex + Gemini + Fast Path + Blind Review)
# ---------------------------------------------------------------------------


def record_agent_step(
    *,
    step_id: Optional[str] = None,
    kind: str = "gemini_ticket",
    mandate_id: str = "M-00",
    mandate_summary: Optional[str] = None,
    parent_ticket_id: Optional[str] = None,
    worker_role: str = "Router (Gemini)",
    worker_model: str = "gemini",
    status: str = "done",
    summary_text: str,
    cwd: Optional[str] = None,
    artifacts: Optional[List[str]] = None,
    proposed_implication: Optional[str] = None,
    spill_root: str = DEFAULT_SPILL_ROOT,
) -> Dict[str, Any]:
    """
    Record a Gemini Router / Gemini Subagent / Mandate / Integration step into the
    exact same spill directory and recall.jsonl ledger as Codex runs, so the single
    Superagent dashboard renders all models and phases uniformly.
    """
    allowed_kinds = ("mandate", "gemini_ticket", "integration", "note")
    if kind not in allowed_kinds:
        raise ValueError(f"Unsupported step kind '{kind}'; must be one of {allowed_kinds}.")

    prefix_map = {
        "mandate": "M",
        "gemini_ticket": "T-GEM",
        "integration": "INT",
        "note": "NOTE",
    }
    sid = step_id or (mandate_id if kind == "mandate" else make_run_id(prefix_map[kind]))
    spill_root_path = Path(spill_root).resolve()
    run_dir = spill_root_path / sid
    run_dir.mkdir(parents=True, exist_ok=True)

    now = utc_now()
    resp_path = run_dir / "response.md"
    resp_path.write_text(summary_text.strip() + "\n", encoding="utf-8")

    resolved_cwd = str(Path(cwd).resolve()) if cwd else str(Path.cwd())
    artifact_list = list(artifacts or [])

    record_summary: Dict[str, Any] = {
        "kind": kind,
        "id": sid,
        "ticket_id": sid,
        "mandate_id": mandate_id,
        "mandate_summary": mandate_summary or (summary_text[:180] if kind == "mandate" else ""),
        "parent_ticket_id": parent_ticket_id,
        "worker_role": worker_role,
        "worker_model": worker_model,
        "status": status,
        "cwd": resolved_cwd,
        "exit_code": 0 if status in ("done", "active") else 1,
        "started_at": now,
        "finished_at": now,
        "duration_seconds": 0.0,
        "changed_files": artifact_list,
        "authority_violations": {"forbidden_hits": [], "out_of_scope_hits": []},
        "proposed_implication": proposed_implication or "",
        "spill_dir": str(run_dir),
        "response_path": str(resp_path),
        "response": summary_text.strip(),
    }
    (run_dir / "summary.json").write_text(
        json.dumps(record_summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    _append_recall(
        spill_root_path,
        {
            "ts": now,
            "id": sid,
            "kind": kind,
            "mandate_id": mandate_id,
            "mandate_summary": record_summary["mandate_summary"],
            "parent_ticket_id": parent_ticket_id,
            "worker_role": worker_role,
            "worker_model": worker_model,
            "status": status,
            "exit_code": record_summary["exit_code"],
            "changed_files": artifact_list,
            "authority_ok": True,
            "spill_dir": str(run_dir),
            "response_path": str(resp_path),
        },
    )
    return record_summary


def codex_dispatch(
    *,
    task: str,
    cwd: str,
    mandate_id: str = "M-00",
    mandate_summary: str = "Ad-hoc bounded task",
    ticket_id: Optional[str] = None,
    worker_role: str = "Codex Worker",
    sandbox: str = "read-only",
    model: Optional[str] = None,
    reasoning_effort: Optional[str] = None,
    allowed_paths: Optional[List[str]] = None,
    forbidden_paths: Optional[List[str]] = None,
    done_criteria: Optional[List[str]] = None,
    context_files: Optional[List[str]] = None,
    extra_constraints: Optional[List[str]] = None,
    output_schema: Optional[Dict[str, Any]] = None,
    worktree: bool = False,
    ephemeral: bool = False,
    timeout_seconds: int = 600,
    spill_root: str = DEFAULT_SPILL_ROOT,
    codex_bin: str = DEFAULT_CODEX_BIN,
    raw_prompt_override: Optional[str] = None,
    record_recall: bool = True,
    active_kind: str = "ticket",
) -> Dict[str, Any]:
    if sandbox not in ("read-only", "workspace-write"):
        raise ValueError(
            f"Unsupported sandbox mode '{sandbox}'; must be 'read-only' or 'workspace-write'."
        )

    cwd_path = Path(cwd).resolve()
    if not cwd_path.exists():
        raise FileNotFoundError(f"Working directory does not exist: {cwd_path}")

    tid = ticket_id or make_run_id("T")
    spill_root_path = Path(spill_root).resolve()
    run_dir = spill_root_path / tid
    run_dir.mkdir(parents=True, exist_ok=True)

    prompt_text = raw_prompt_override or build_ticket_prompt(
        ticket_id=tid,
        mandate_id=mandate_id,
        mandate_summary=mandate_summary,
        task=task,
        worker_role=worker_role,
        allowed_paths=allowed_paths,
        forbidden_paths=forbidden_paths,
        done_criteria=done_criteria,
        context_files=context_files,
        extra_constraints=extra_constraints,
    )
    prompt_path = run_dir / "prompt.md"
    prompt_path.write_text(prompt_text, encoding="utf-8")

    last_msg_path = run_dir / "response.md"
    schema_path: Optional[Path] = None
    if output_schema is not None:
        schema_path = run_dir / "output_schema.json"
        schema_path.write_text(
            json.dumps(output_schema, indent=2, ensure_ascii=False), encoding="utf-8"
        )

    cmd: List[str] = [
        codex_bin,
        "exec",
        "--json",
        "--color",
        "never",
        "--skip-git-repo-check",
        "-s",
        sandbox,
        "-C",
        str(cwd_path),
        "-o",
        str(last_msg_path),
    ]
    if model:
        cmd.extend(["-m", model])
    if reasoning_effort:
        cmd.extend(["-c", f'model_reasoning_effort="{reasoning_effort}"'])
    if worktree:
        cmd.append("--worktree")
    if ephemeral:
        cmd.append("--ephemeral")
    if schema_path is not None:
        cmd.extend(["--output-schema", str(schema_path)])
    cmd.append("-")

    before_git = _git_status_snapshot(cwd_path)
    before_fs = _file_mtime_snapshot(cwd_path) if sandbox == "workspace-write" else None

    started_at = utc_now()
    t0 = time.monotonic()
    timed_out = False
    marker = _start_active_run(
        spill_root_path,
        tid,
        {
            "kind": active_kind,
            "mandate_id": mandate_id,
            "worker_role": worker_role,
            "worker_model": model or "codex",
            "sandbox": sandbox,
            "cwd": str(cwd_path),
            "task_preview": task.strip()[:220],
        },
    )
    try:
        try:
            proc = subprocess.run(
                cmd,
                input=prompt_text,
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
                env=_clean_env(),
            )
            exit_code = proc.returncode
            stdout = proc.stdout
            stderr = proc.stderr
        except subprocess.TimeoutExpired as exc:
            timed_out = True
            exit_code = 124
            stdout = (
                exc.stdout.decode("utf-8", errors="replace")
                if isinstance(exc.stdout, bytes)
                else (exc.stdout or "")
            )
            stderr = (
                exc.stderr.decode("utf-8", errors="replace")
                if isinstance(exc.stderr, bytes)
                else (exc.stderr or "")
            ) + f"\n[superagent] Timed out after {timeout_seconds}s"
    finally:
        _finish_active_run(marker)

    duration_s = round(time.monotonic() - t0, 2)

    (run_dir / "events.jsonl").write_text(stdout, encoding="utf-8")
    if stderr:
        (run_dir / "stderr.log").write_text(stderr, encoding="utf-8")

    parsed = _parse_codex_jsonl(stdout)
    final_response = ""
    if last_msg_path.exists():
        final_response = last_msg_path.read_text(encoding="utf-8", errors="replace").strip()
    if not final_response:
        final_response = parsed["last_agent_message"].strip()
        if final_response:
            last_msg_path.write_text(final_response + "\n", encoding="utf-8")

    changed_files = (
        _filter_spill_paths(_diff_changes(cwd_path, before_git, before_fs), cwd_path, spill_root_path)
        if sandbox == "workspace-write"
        else []
    )
    authority = check_authority_violations(
        changed_files,
        allowed_paths=allowed_paths,
        forbidden_paths=forbidden_paths,
    )

    inline_preview = (
        final_response
        if len(final_response) <= 4000
        else final_response[:4000] + "\n...[truncated; see response_path]"
    )
    parsed_json_response: Any = None
    if output_schema is not None and final_response:
        try:
            parsed_json_response = json.loads(final_response)
        except json.JSONDecodeError:
            parsed_json_response = None

    summary: Dict[str, Any] = {
        "kind": "ticket",
        "ticket_id": tid,
        "mandate_id": mandate_id,
        "mandate_summary": mandate_summary,
        "worker_role": worker_role,
        "worker_model": model or "codex-default",
        "sandbox": sandbox,
        "model": model or "codex-default",
        "cwd": str(cwd_path),
        "thread_id": parsed["thread_id"],
        "exit_code": exit_code,
        "timed_out": timed_out,
        "duration_seconds": duration_s,
        "started_at": started_at,
        "finished_at": utc_now(),
        "changed_files": changed_files,
        "authority_violations": authority,
        "usage": parsed["usage"],
        "errors": parsed["errors"],
        "spill_dir": str(run_dir),
        "response_path": str(last_msg_path),
        "response": inline_preview,
    }
    if parsed_json_response is not None:
        summary["structured_response"] = parsed_json_response

    (run_dir / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    if record_recall:
        _append_recall(
            spill_root_path,
            {
                "ts": summary["finished_at"],
                "id": tid,
                "kind": "ticket",
                "mandate_id": mandate_id,
                "mandate_summary": mandate_summary,
                "thread_id": parsed["thread_id"],
                "worker_role": worker_role,
                "worker_model": summary["worker_model"],
                "sandbox": sandbox,
                "exit_code": exit_code,
                "duration_seconds": duration_s,
                "changed_files": changed_files,
                "authority_ok": not (
                    authority["forbidden_hits"] or authority["out_of_scope_hits"]
                ),
                "spill_dir": str(run_dir),
                "response_path": str(last_msg_path),
            },
        )
    return summary


def codex_reply(
    *,
    thread_id: str,
    message: str,
    cwd: str,
    ticket_id: Optional[str] = None,
    mandate_id: str = "M-00",
    parent_ticket_id: Optional[str] = None,
    model: Optional[str] = None,
    output_schema: Optional[Dict[str, Any]] = None,
    timeout_seconds: int = 600,
    spill_root: str = DEFAULT_SPILL_ROOT,
    codex_bin: str = DEFAULT_CODEX_BIN,
) -> Dict[str, Any]:
    cwd_path = Path(cwd).resolve()
    tid = ticket_id or make_run_id("T-REPLY")
    spill_root_path = Path(spill_root).resolve()
    run_dir = spill_root_path / tid
    run_dir.mkdir(parents=True, exist_ok=True)

    (run_dir / "prompt.md").write_text(message, encoding="utf-8")
    last_msg_path = run_dir / "response.md"

    cmd: List[str] = [
        codex_bin,
        "exec",
        "resume",
        "--json",
        "--skip-git-repo-check",
        "-o",
        str(last_msg_path),
    ]
    if model:
        cmd.extend(["-m", model])
    if output_schema is not None:
        schema_path = run_dir / "output_schema.json"
        schema_path.write_text(
            json.dumps(output_schema, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        cmd.extend(["--output-schema", str(schema_path)])
    cmd.extend([thread_id, "-"])

    before_git = _git_status_snapshot(cwd_path)
    before_fs = _file_mtime_snapshot(cwd_path)

    started_at = utc_now()
    t0 = time.monotonic()
    timed_out = False
    marker = _start_active_run(
        spill_root_path,
        tid,
        {
            "kind": "ticket_reply",
            "mandate_id": mandate_id,
            "worker_role": "Codex Worker (Repair/Reply)",
            "worker_model": model or "codex",
            "cwd": str(cwd_path),
            "task_preview": message.strip()[:220],
        },
    )
    try:
        try:
            proc = subprocess.run(
                cmd,
                cwd=str(cwd_path),
                input=message,
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
                env=_clean_env(),
            )
            exit_code = proc.returncode
            stdout = proc.stdout
            stderr = proc.stderr
        except subprocess.TimeoutExpired as exc:
            timed_out = True
            exit_code = 124
            stdout = (
                exc.stdout.decode("utf-8", errors="replace")
                if isinstance(exc.stdout, bytes)
                else (exc.stdout or "")
            )
            stderr = (
                exc.stderr.decode("utf-8", errors="replace")
                if isinstance(exc.stderr, bytes)
                else (exc.stderr or "")
            ) + f"\n[superagent] Timed out after {timeout_seconds}s"
    finally:
        _finish_active_run(marker)

    duration_s = round(time.monotonic() - t0, 2)

    (run_dir / "events.jsonl").write_text(stdout, encoding="utf-8")
    if stderr:
        (run_dir / "stderr.log").write_text(stderr, encoding="utf-8")

    parsed = _parse_codex_jsonl(stdout)
    final_response = ""
    if last_msg_path.exists():
        final_response = last_msg_path.read_text(encoding="utf-8", errors="replace").strip()
    if not final_response:
        final_response = parsed["last_agent_message"].strip()
        if final_response:
            last_msg_path.write_text(final_response + "\n", encoding="utf-8")

    changed_files = _filter_spill_paths(
        _diff_changes(cwd_path, before_git, before_fs), cwd_path, spill_root_path
    )
    authority = check_authority_violations(changed_files)
    inline_preview = (
        final_response
        if len(final_response) <= 4000
        else final_response[:4000] + "\n...[truncated; see response_path]"
    )

    summary: Dict[str, Any] = {
        "kind": "ticket_reply",
        "ticket_id": tid,
        "mandate_id": mandate_id,
        "parent_ticket_id": parent_ticket_id,
        "worker_role": "Codex Worker (Reply)",
        "worker_model": model or "codex-default",
        "thread_id": parsed["thread_id"] or thread_id,
        "cwd": str(cwd_path),
        "exit_code": exit_code,
        "timed_out": timed_out,
        "duration_seconds": duration_s,
        "started_at": started_at,
        "finished_at": utc_now(),
        "changed_files": changed_files,
        "authority_violations": authority,
        "usage": parsed["usage"],
        "errors": parsed["errors"],
        "spill_dir": str(run_dir),
        "response_path": str(last_msg_path),
        "response": inline_preview,
    }
    (run_dir / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    _append_recall(
        spill_root_path,
        {
            "ts": summary["finished_at"],
            "id": tid,
            "kind": "ticket_reply",
            "mandate_id": mandate_id,
            "parent_ticket_id": parent_ticket_id,
            "worker_role": summary["worker_role"],
            "worker_model": summary["worker_model"],
            "thread_id": summary["thread_id"],
            "exit_code": exit_code,
            "duration_seconds": duration_s,
            "changed_files": changed_files,
            "authority_ok": not authority["forbidden_hits"],
            "spill_dir": str(run_dir),
            "response_path": str(last_msg_path),
        },
    )
    return summary


def codex_blind_review(
    *,
    target_files: List[str],
    review_question: str,
    cwd: str,
    mandate_id: str = "M-00",
    parent_ticket_id: Optional[str] = None,
    review_id: Optional[str] = None,
    domain: str = "theoretical physics & scientific computing",
    extra_criteria: Optional[List[str]] = None,
    model: Optional[str] = None,
    reasoning_effort: Optional[str] = "high",
    timeout_seconds: int = 600,
    spill_root: str = DEFAULT_SPILL_ROOT,
    codex_bin: str = DEFAULT_CODEX_BIN,
) -> Dict[str, Any]:
    vid = review_id or make_run_id("V")
    lines = [
        f"# Independent Blind Review [{vid}] (Mandate [{mandate_id}])",
        f"You are an independent adversarial reviewer in {domain}.",
        "You have ZERO access to the producer's conversation history. Judge ONLY from the files on disk.",
        "",
        "## Review Question",
        review_question.strip(),
        "",
        "## Files to Inspect",
    ]
    for tf in target_files:
        lines.append(f"- `{tf}`")
    lines.extend(
        [
            "",
            "## Strict AITP Verification Discipline",
            "- Check by an independent route (different algebra, limiting cases, dimensional analysis, gauge/symmetry checks, small explicit counterexamples, or re-reading exact code/data).",
            "- Do NOT give generic praise, do NOT rewrite the document, and do NOT report stylistic preferences as scientific errors.",
            "- Every finding MUST include exact severity (`blocking`, `important`, or `minor`), exact `location` (file, section, line, or equation), concrete `evidence`, and `suggested_fix`.",
            "- Explicitly list what you actually checked and what remained unchecked.",
        ]
    )
    if extra_criteria:
        lines.append("")
        lines.append("## Extra Review Criteria")
        for c in extra_criteria:
            lines.append(f"- {c}")

    result = codex_dispatch(
        task=review_question,
        cwd=cwd,
        mandate_id=mandate_id,
        mandate_summary=f"Independent blind review of {', '.join(target_files)}",
        ticket_id=vid,
        worker_role="Independent Adversarial Reviewer (read-only)",
        sandbox="read-only",
        model=model,
        reasoning_effort=reasoning_effort,
        output_schema=BLIND_REVIEW_SCHEMA,
        ephemeral=True,
        timeout_seconds=timeout_seconds,
        spill_root=spill_root,
        codex_bin=codex_bin,
        raw_prompt_override="\n".join(lines) + "\n",
        record_recall=False,
        active_kind="blind_review",
    )
    result["kind"] = "blind_review"
    result["review_id"] = vid
    result["parent_ticket_id"] = parent_ticket_id
    result["target_files"] = target_files

    run_dir = Path(result["spill_dir"])
    (run_dir / "summary.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    _append_recall(
        Path(spill_root).resolve(),
        {
            "ts": result["finished_at"],
            "id": vid,
            "kind": "blind_review",
            "mandate_id": mandate_id,
            "parent_ticket_id": parent_ticket_id,
            "worker_role": result["worker_role"],
            "worker_model": result.get("worker_model", "codex-default"),
            "target_files": target_files,
            "verdict": (result.get("structured_response") or {}).get("verdict"),
            "exit_code": result["exit_code"],
            "duration_seconds": result["duration_seconds"],
            "spill_dir": result["spill_dir"],
            "response_path": result["response_path"],
        },
    )
    return result


def fast_path_gate(
    *,
    checks: List[Dict[str, Any]],
    cwd: str,
    mandate_id: str = "M-00",
    parent_ticket_id: Optional[str] = None,
    gate_id: Optional[str] = None,
    spill_root: str = DEFAULT_SPILL_ROOT,
) -> Dict[str, Any]:
    gid = gate_id or make_run_id("FP")
    cwd_path = Path(cwd).resolve()
    spill_root_path = Path(spill_root).resolve()
    run_dir = spill_root_path / gid
    run_dir.mkdir(parents=True, exist_ok=True)

    results: List[Dict[str, Any]] = []
    all_passed = True
    started_at = utc_now()
    t_total = time.monotonic()

    marker = _start_active_run(
        spill_root_path,
        gid,
        {
            "kind": "fast_path_gate",
            "mandate_id": mandate_id,
            "worker_role": "Fast Path Gate (Zero-LLM)",
            "worker_model": "deterministic",
            "cwd": str(cwd_path),
            "task_preview": ", ".join(str(c.get("name") or "check") for c in checks)[:220],
        },
    )
    try:
        for idx, chk in enumerate(checks, 1):
            name = str(chk.get("name") or f"check_{idx}")
            cmd_str = str(chk.get("command") or "").strip()
            timeout_s = int(chk.get("timeout_seconds") or 120)
            safe_name = re.sub(r"[^a-zA-Z0-9._-]+", "_", name).strip("_") or f"check_{idx}"
            log_path = run_dir / f"{idx:02d}-{safe_name}.log"

            t0 = time.monotonic()
            timed_out = False
            try:
                proc = subprocess.run(
                    ["bash", "-lc", cmd_str],
                    cwd=str(cwd_path),
                    capture_output=True,
                    text=True,
                    timeout=timeout_s,
                    env=_clean_env(),
                )
                rc = proc.returncode
                out = proc.stdout
                err = proc.stderr
            except subprocess.TimeoutExpired as exc:
                timed_out = True
                rc = 124
                out = (
                    exc.stdout.decode("utf-8", errors="replace")
                    if isinstance(exc.stdout, bytes)
                    else (exc.stdout or "")
                )
                err = (
                    exc.stderr.decode("utf-8", errors="replace")
                    if isinstance(exc.stderr, bytes)
                    else (exc.stderr or "")
                ) + f"\n[fast_path_gate] Timed out after {timeout_s}s"
            dur = round(time.monotonic() - t0, 2)

            log_body = (
                f"$ {cmd_str}\n[exit_code={rc}, duration={dur}s]\n\n"
                f"=== STDOUT ===\n{out}\n=== STDERR ===\n{err}\n"
            )
            log_path.write_text(log_body, encoding="utf-8")

            passed = rc == 0 and not timed_out
            if not passed:
                all_passed = False

            tail_preview = (out + ("\n" + err if err else "")).strip()
            if len(tail_preview) > 1200:
                tail_preview = "...[truncated]\n" + tail_preview[-1200:]

            results.append(
                {
                    "name": name,
                    "command": cmd_str,
                    "passed": passed,
                    "exit_code": rc,
                    "timed_out": timed_out,
                    "duration_seconds": dur,
                    "log_path": str(log_path),
                    "output_tail": tail_preview,
                }
            )
    finally:
        _finish_active_run(marker)

    total_dur = round(time.monotonic() - t_total, 2)
    summary = {
        "kind": "fast_path_gate",
        "gate_id": gid,
        "mandate_id": mandate_id,
        "parent_ticket_id": parent_ticket_id,
        "worker_role": "Fast Path Gate (Zero-LLM)",
        "worker_model": "deterministic",
        "cwd": str(cwd_path),
        "passed": all_passed,
        "total_checks": len(results),
        "failed_checks": [r["name"] for r in results if not r["passed"]],
        "duration_seconds": total_dur,
        "started_at": started_at,
        "finished_at": utc_now(),
        "spill_dir": str(run_dir),
        "checks": results,
    }
    (run_dir / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    _append_recall(
        spill_root_path,
        {
            "ts": summary["finished_at"],
            "id": gid,
            "kind": "fast_path_gate",
            "mandate_id": mandate_id,
            "parent_ticket_id": parent_ticket_id,
            "worker_role": summary["worker_role"],
            "worker_model": "deterministic",
            "passed": all_passed,
            "duration_seconds": total_dur,
            "failed_checks": summary["failed_checks"],
            "spill_dir": str(run_dir),
        },
    )
    return summary


def recall_lookup(
    *,
    query_id: Optional[str] = None,
    mandate_id: Optional[str] = None,
    limit: int = 20,
    spill_root: str = DEFAULT_SPILL_ROOT,
) -> Dict[str, Any]:
    recall_path = Path(spill_root).resolve() / "recall.jsonl"
    if not recall_path.exists():
        return {"recall_path": str(recall_path), "total_matches": 0, "matches": []}
    matches: List[Dict[str, Any]] = []
    for line in recall_path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s:
            continue
        try:
            rec = json.loads(s)
        except json.JSONDecodeError:
            continue
        if query_id and rec.get("id") != query_id and rec.get("parent_ticket_id") != query_id:
            continue
        if mandate_id and rec.get("mandate_id") != mandate_id:
            continue
        matches.append(rec)
    return {
        "recall_path": str(recall_path),
        "total_matches": len(matches),
        "matches": matches[-limit:],
    }


# ---------------------------------------------------------------------------
# Unified Dashboard Aggregator (for MCP App Side-Pane & Global UI)
# ---------------------------------------------------------------------------


def _classify_lane(kind: str, worker_role: str = "", worker_model: str = "") -> str:
    if kind in ("mandate", "integration"):
        return "router"
    if kind == "gemini_ticket" or "gemini" in worker_model.lower() or "gemini" in worker_role.lower():
        return "gemini_worker"
    if kind == "fast_path_gate":
        return "fast_path"
    if kind == "blind_review":
        return "blind_reviewer"
    return "codex_worker"


def _node_status(node: Dict[str, Any]) -> str:
    kind = node.get("kind", "")
    if node.get("is_active"):
        return "working"
    if kind == "fast_path_gate":
        return "pass" if node.get("passed") else "fail"
    if kind == "blind_review":
        verdict = (node.get("structured_response") or {}).get("verdict") or node.get("verdict")
        if verdict in ("pass", "pass_with_caveats", "revise", "block"):
            return str(verdict)
        return "pass" if node.get("exit_code", 0) == 0 else "fail"
    if kind in ("mandate", "gemini_ticket", "integration", "note"):
        st = node.get("status", "done")
        return "pass" if st in ("done", "active") else "fail"
    auth = node.get("authority_violations") or {}
    if auth.get("forbidden_hits"):
        return "authority_alert"
    return "pass" if node.get("exit_code", 0) == 0 else "fail"


def _compact_node(summary: Dict[str, Any], spill_root: Path) -> Dict[str, Any]:
    """Produce a bounded, UI-ready node dict (staying well under 1 MiB total result cap)."""
    nid = (
        summary.get("id")
        or summary.get("review_id")
        or summary.get("gate_id")
        or summary.get("ticket_id")
        or "UNKNOWN"
    )
    kind = summary.get("kind", "ticket")
    role = summary.get("worker_role") or {
        "mandate": "Router (Gemini)",
        "gemini_ticket": "Theory / Lit Worker (Gemini)",
        "integration": "Router (Gemini)",
        "fast_path_gate": "Fast Path Gate (Zero-LLM)",
        "blind_review": "Independent Adversarial Reviewer (Codex)",
    }.get(kind, "Compute Worker (Codex)")
    model = summary.get("worker_model") or summary.get("model") or (
        "gemini" if kind in ("mandate", "gemini_ticket", "integration") else (
            "deterministic" if kind == "fast_path_gate" else "codex-default"
        )
    )
    lane = _classify_lane(kind, role, str(model))
    status = _node_status(summary)

    usage = summary.get("usage") or {}
    tokens = int(usage.get("input_tokens") or 0) + int(usage.get("output_tokens") or 0)

    structured = summary.get("structured_response") if isinstance(summary.get("structured_response"), dict) else None
    resp_text = str(summary.get("response") or "")
    if len(resp_text) > 1800:
        resp_text = resp_text[:1800] + "\n...[truncated]"

    checks_compact = []
    for c in summary.get("checks") or []:
        checks_compact.append(
            {
                "name": c.get("name"),
                "command": c.get("command"),
                "passed": c.get("passed"),
                "exit_code": c.get("exit_code"),
                "duration_seconds": c.get("duration_seconds"),
                "log_path": c.get("log_path"),
                "output_tail": str(c.get("output_tail") or "")[-700:],
            }
        )

    auth = summary.get("authority_violations") or {"forbidden_hits": [], "out_of_scope_hits": []}
    return {
        "id": nid,
        "kind": kind,
        "lane": lane,
        "status": status,
        "mandate_id": summary.get("mandate_id") or "M-00",
        "mandate_summary": summary.get("mandate_summary") or "",
        "parent_ticket_id": summary.get("parent_ticket_id"),
        "worker_role": role,
        "worker_model": model,
        "sandbox": summary.get("sandbox"),
        "cwd": summary.get("cwd") or str(spill_root.parent),
        "thread_id": summary.get("thread_id"),
        "started_at": summary.get("started_at") or summary.get("ts") or "",
        "finished_at": summary.get("finished_at") or summary.get("ts") or "",
        "duration_seconds": summary.get("duration_seconds") or 0,
        "tokens": tokens,
        "usage": usage,
        "changed_files": summary.get("changed_files") or [],
        "target_files": summary.get("target_files") or [],
        "authority_violations": auth,
        "checks": checks_compact,
        "verdict": (structured or {}).get("verdict") or summary.get("verdict"),
        "review_summary": (structured or {}).get("summary") or "",
        "findings": (structured or {}).get("findings") or [],
        "checked_items": (structured or {}).get("checked_items") or [],
        "unchecked_items": (structured or {}).get("unchecked_items") or [],
        "recommended_next_action": (structured or {}).get("recommended_next_action") or "",
        "proposed_implication": summary.get("proposed_implication") or "",
        "response_preview": resp_text,
        "spill_dir": summary.get("spill_dir") or str(spill_root / nid),
        "response_path": summary.get("response_path") or "",
        "spill_root": str(spill_root),
        "topic_label": _infer_root_label(spill_root),
    }


def _load_nodes_from_root(spill_root: Path) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    active_runs = _read_active_runs(spill_root)
    nodes_by_id: Dict[str, Dict[str, Any]] = {}

    if spill_root.exists():
        # 1) Read recall.jsonl order first
        recall_path = spill_root / "recall.jsonl"
        ordered_ids: List[str] = []
        recall_fallback: Dict[str, Dict[str, Any]] = {}
        if recall_path.exists():
            for line in recall_path.read_text(encoding="utf-8", errors="replace").splitlines():
                s = line.strip()
                if not s:
                    continue
                try:
                    rec = json.loads(s)
                except json.JSONDecodeError:
                    continue
                rid = rec.get("id")
                if isinstance(rid, str) and rid:
                    if rid not in ordered_ids:
                        ordered_ids.append(rid)
                    # Prefer blind_review record over legacy duplicate ticket record
                    prev = recall_fallback.get(rid)
                    if prev is None or rec.get("kind") != "ticket" or prev.get("kind") == "ticket":
                        recall_fallback[rid] = rec

        # 2) Also discover any run subdirectories with summary.json
        for child in sorted(spill_root.iterdir()):
            if not child.is_dir() or child.name.startswith("."):
                continue
            sum_file = child / "summary.json"
            if sum_file.exists() and child.name not in ordered_ids:
                ordered_ids.append(child.name)

        for seq_idx, rid in enumerate(ordered_ids):
            sum_file = spill_root / rid / "summary.json"
            raw_summary: Optional[Dict[str, Any]] = None
            if sum_file.exists():
                try:
                    raw_summary = json.loads(sum_file.read_text(encoding="utf-8"))
                except Exception:
                    raw_summary = None
            if raw_summary is None:
                raw_summary = recall_fallback.get(rid)
            if raw_summary is not None:
                cn = _compact_node(raw_summary, spill_root)
                cn["_seq"] = seq_idx
                nodes_by_id[rid] = cn

    # Overlay any currently active runs as live working nodes
    for act in active_runs:
        aid = str(act.get("id") or "ACTIVE")
        nodes_by_id[aid] = {
            "id": aid,
            "kind": act.get("kind", "ticket"),
            "lane": _classify_lane(
                str(act.get("kind", "ticket")),
                str(act.get("worker_role", "")),
                str(act.get("worker_model", "")),
            ),
            "status": "working",
            "is_active": True,
            "mandate_id": act.get("mandate_id") or "M-00",
            "mandate_summary": "",
            "parent_ticket_id": None,
            "worker_role": act.get("worker_role") or "Worker",
            "worker_model": act.get("worker_model") or "codex",
            "sandbox": act.get("sandbox"),
            "cwd": act.get("cwd") or str(spill_root.parent),
            "thread_id": None,
            "started_at": act.get("started_at") or utc_now(),
            "finished_at": "",
            "duration_seconds": 0,
            "tokens": 0,
            "usage": {},
            "changed_files": [],
            "target_files": [],
            "authority_violations": {"forbidden_hits": [], "out_of_scope_hits": []},
            "checks": [],
            "verdict": None,
            "review_summary": "",
            "findings": [],
            "checked_items": [],
            "unchecked_items": [],
            "recommended_next_action": "",
            "proposed_implication": "",
            "response_preview": f"[Running] {act.get('task_preview', '')}",
            "spill_dir": str(spill_root / aid),
            "response_path": "",
            "spill_root": str(spill_root),
            "topic_label": _infer_root_label(spill_root),
        }

    def _chain_sort_key(n: Dict[str, Any]) -> Tuple[int, str, int, str]:
        kind = n.get("kind", "")
        phase_rank = 0 if kind == "mandate" else (2 if kind == "integration" else 1)
        return (
            phase_rank,
            n.get("started_at") or n.get("finished_at") or "",
            int(n.get("_seq", 999999)),
            n["id"],
        )

    nodes = sorted(nodes_by_id.values(), key=_chain_sort_key)
    for n in nodes:
        n.pop("_seq", None)
    return nodes, active_runs


def get_board_snapshot(
    *,
    spill_root: Optional[str] = None,
    mandate_id: Optional[str] = None,
    max_nodes: int = 80,
) -> Dict[str, Any]:
    """
    Build the unified Gemini + Codex Superagent board snapshot.
    When `spill_root` is None or `"ALL"`, aggregates across all registered topic roots!
    """
    roots = list_registered_roots(
        include_root=spill_root if (spill_root and spill_root != "ALL") else None
    )
    selected = spill_root or "ALL"

    target_paths: List[Path] = []
    if selected == "ALL":
        target_paths = [Path(r["path"]) for r in roots if Path(r["path"]).exists()]
        if not target_paths:
            target_paths = [Path(DEFAULT_SPILL_ROOT).resolve()]
    else:
        p = Path(selected).resolve()
        register_spill_root(p)
        roots = list_registered_roots(include_root=str(p))
        target_paths = [p]

    all_nodes: List[Dict[str, Any]] = []
    all_active: List[Dict[str, Any]] = []
    for tp in target_paths:
        n_list, a_list = _load_nodes_from_root(tp)
        all_nodes.extend(n_list)
        all_active.extend(a_list)

    if mandate_id:
        all_nodes = [n for n in all_nodes if n.get("mandate_id") == mandate_id]
        all_active = [a for a in all_active if a.get("mandate_id") == mandate_id]

    all_nodes.sort(
        key=lambda n: (
            0 if n.get("kind") == "mandate" else (2 if n.get("kind") == "integration" else 1),
            n.get("started_at") or n.get("finished_at") or "",
            n["id"],
        )
    )
    if len(all_nodes) > max_nodes:
        all_nodes = all_nodes[-max_nodes:]

    # Build 5-lane unified roster
    lane_defs = [
        ("router", "Router / Coordinator", "Gemini"),
        ("gemini_worker", "Theory & Lit Worker", "Gemini"),
        ("codex_worker", "Compute & Formal Worker", "Codex (GPT)"),
        ("fast_path", "Fast Path Gate", "Zero-LLM"),
        ("blind_reviewer", "Adversarial Blind Review", "Codex (Read-Only)"),
    ]
    roster: List[Dict[str, Any]] = []
    for lane_key, title, engine_label in lane_defs:
        lane_nodes = [n for n in all_nodes if n["lane"] == lane_key]
        working = [n for n in lane_nodes if n["status"] == "working"]
        latest = lane_nodes[-1] if lane_nodes else None
        roster.append(
            {
                "lane": lane_key,
                "title": title,
                "engine": engine_label,
                "state": "working" if working else ("ready" if lane_nodes else "idle"),
                "active_count": len(working),
                "total_runs": len(lane_nodes),
                "latest_id": latest["id"] if latest else None,
                "latest_status": latest["status"] if latest else None,
                "latest_ts": (latest.get("finished_at") or latest.get("started_at")) if latest else None,
            }
        )

    # Group into Mandate chains
    mandates_map: Dict[str, Dict[str, Any]] = {}
    for n in all_nodes:
        mid = n["mandate_id"]
        g_key = f"{n['topic_label']}::{mid}" if selected == "ALL" else mid
        if g_key not in mandates_map:
            mandates_map[g_key] = {
                "group_key": g_key,
                "mandate_id": mid,
                "topic_label": n["topic_label"],
                "spill_root": n["spill_root"],
                "cwd": n["cwd"],
                "summary": "",
                "nodes": [],
                "total_duration_seconds": 0.0,
                "total_tokens": 0,
                "has_authority_alert": False,
                "latest_verdict": None,
                "updated_at": "",
            }
        m = mandates_map[g_key]
        m["nodes"].append(n)
        if n.get("mandate_summary") and (n["kind"] == "mandate" or not m["summary"]):
            m["summary"] = n["mandate_summary"]
        m["total_duration_seconds"] = round(
            m["total_duration_seconds"] + float(n.get("duration_seconds") or 0), 2
        )
        m["total_tokens"] += int(n.get("tokens") or 0)
        if n["status"] == "authority_alert":
            m["has_authority_alert"] = True
        if n["kind"] == "blind_review" and n.get("verdict"):
            m["latest_verdict"] = n["verdict"]
        ts = n.get("finished_at") or n.get("started_at") or ""
        if ts >= m["updated_at"]:
            m["updated_at"] = ts

    mandates = sorted(mandates_map.values(), key=lambda m: m["updated_at"], reverse=True)
    timeline = list(reversed(all_nodes))[:40]

    return {
        "generated_at": utc_now(),
        "selected_root": selected,
        "roots": roots,
        "active_count": len(all_active),
        "total_nodes": len(all_nodes),
        "roster": roster,
        "mandates": mandates,
        "timeline": timeline,
    }


def read_spilled_artifact(
    *,
    spill_dir: str,
    filename: str = "response.md",
    max_chars: int = 24000,
) -> Dict[str, Any]:
    """Safe reader for spilled prompt.md / response.md / check logs inside a spill_dir."""
    base = Path(spill_dir).resolve()
    target = (base / filename).resolve()
    if base not in target.parents and target != base:
        raise ValueError("Path traversal outside spill_dir is not permitted.")
    if not target.exists() or not target.is_file():
        return {"exists": False, "path": str(target), "content": ""}
    text = target.read_text(encoding="utf-8", errors="replace")
    truncated = len(text) > max_chars
    if truncated:
        text = text[:max_chars] + f"\n\n...[truncated at {max_chars} chars]"
    return {
        "exists": True,
        "path": str(target),
        "filename": filename,
        "truncated": truncated,
        "available_files": sorted(
            p.name for p in base.iterdir() if p.is_file() and p.name != "events.jsonl"
        ),
        "content": text,
    }
