"""
Reusable Antigravity `run_workflow` pipeline for 反重力 Superagent (Antigravity Superagent).

Automatically records BOTH Gemini and Codex steps, Fast Path gates, and Codex blind reviews
into the unified `recall.jsonl` ledger so the single Superagent side-pane dashboard renders
every phase live.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

CLI = args.get(
    "superagent_cli",
    os.environ.get(
        "SUPERAGENT_CLI",
        str(Path.home() / "Playground" / "antigravity-superagent" / "server" / "cli.py"),
    ),
)

cwd = args["cwd"]
mandate_id = args.get("mandate_id", "M-01")
mandate_summary = args.get("mandate_summary", "Bounded AITP research mandate")
tickets = args.get("tickets", [])
fast_path_checks = args.get("fast_path_checks", [])
review_files = args.get("review_files", [])
review_question = args.get("review_question", "Audit the produced derivation/code for correctness.")
spill_root = args.get(
    "spill_root",
    os.environ.get(
        "SUPERAGENT_SPILL_ROOT",
        str(Path.home() / "Playground" / "agent-workspace" / "superagent-runs"),
    ),
)

TICKET_RESULT_SCHEMA = {
    "type": "object",
    "required": ["ticket_id", "status", "summary", "artifacts", "checks_run", "proposed_implication"],
    "properties": {
        "ticket_id": {"type": "string"},
        "status": {"type": "string", "enum": ["done", "blocked", "needs_human"]},
        "summary": {"type": "string"},
        "artifacts": {"type": "array", "items": {"type": "string"}},
        "checks_run": {"type": "array", "items": {"type": "string"}},
        "proposed_implication": {"type": "string"},
    },
}

phase("0. Anchor Mandate on Unified Board")
subprocess.run(
    [
        sys.executable,
        CLI,
        "record-step",
        "--id",
        mandate_id,
        "--kind",
        "mandate",
        "--mandate",
        mandate_id,
        "--mandate-summary",
        mandate_summary,
        "--role",
        "Router (Gemini)",
        "--cwd",
        cwd,
        "--spill-root",
        spill_root,
        "--summary",
        mandate_summary,
    ],
    capture_output=True,
    text=True,
)


async def run_ticket(t):
    tid = t["ticket_id"]
    worker = t.get("worker", "gemini")
    role = t.get("role", f"{worker.title()} Worker")
    if worker == "codex":
        cmd = [
            sys.executable,
            CLI,
            "dispatch",
            "--cwd",
            cwd,
            "--mandate",
            mandate_id,
            "--mandate-summary",
            mandate_summary,
            "--ticket",
            tid,
            "--role",
            role,
            "--sandbox",
            t.get("sandbox", "read-only"),
            "--spill-root",
            spill_root,
            "--task",
            t["task"],
        ]
        if t.get("allowed_paths"):
            cmd.extend(["--allowed", *t["allowed_paths"]])
        if t.get("done_criteria"):
            cmd.extend(["--done", *t["done_criteria"]])
        proc = subprocess.run(cmd, capture_output=True, text=True)
        try:
            data = json.loads(proc.stdout)
        except Exception:
            data = {"exit_code": proc.returncode, "stdout": proc.stdout[-1500:], "stderr": proc.stderr[-1500:]}
        return {
            "ticket_id": tid,
            "status": "done" if data.get("exit_code") == 0 else "blocked",
            "summary": data.get("response", "")[:1500],
            "artifacts": data.get("changed_files", []),
            "checks_run": [f"codex exit_code={data.get('exit_code')}, spill={data.get('spill_dir')}"],
            "proposed_implication": f"See {data.get('response_path', 'spill')} (thread_id={data.get('thread_id')})",
        }

    prompt = (
        f"You are {role} executing Ticket [{tid}] under Mandate [{mandate_id}]: {mandate_summary}.\n"
        f"Working directory: {cwd}\n"
        f"Allowed paths: {t.get('allowed_paths', ['read-only'])}\n"
        "FORBIDDEN (Subscription Without Authority): Never edit research.md, AGENTS.md, or research-knowledge/.\n\n"
        f"Task:\n{t['task']}\n\n"
        "Return a compact structured summary via finish."
    )
    gem_res = await agent(
        prompt,
        schema=TICKET_RESULT_SCHEMA,
        role=f"[{tid}] {role}",
        workspace=t.get("workspace", "inherit"),
    )
    rec_cmd = [
        sys.executable,
        CLI,
        "record-step",
        "--id",
        tid,
        "--kind",
        "gemini_ticket",
        "--mandate",
        mandate_id,
        "--role",
        role,
        "--status",
        gem_res.get("status", "done"),
        "--cwd",
        cwd,
        "--spill-root",
        spill_root,
        "--summary",
        gem_res.get("summary", ""),
        "--implication",
        gem_res.get("proposed_implication", ""),
    ]
    if gem_res.get("artifacts"):
        rec_cmd.extend(["--artifacts", *gem_res["artifacts"]])
    subprocess.run(rec_cmd, capture_output=True, text=True)
    return gem_res


phase("1. Heterogeneous Worker Fan-Out (Gemini + Codex)")
worker_results = await parallel(tickets, run_ticket)
for wr in worker_results:
    log(f"[{wr['ticket_id']}] status={wr['status']} artifacts={wr['artifacts']}")

phase("2. Fast Path Gate (Zero-LLM)")
fp_result = {"passed": True, "skipped": True}
if fast_path_checks:
    fp_cmd = [
        sys.executable,
        CLI,
        "fast-path",
        "--cwd",
        cwd,
        "--mandate",
        mandate_id,
        "--spill-root",
        spill_root,
    ]
    for chk in fast_path_checks:
        fp_cmd.extend(["--check", f"{chk['name']}={chk['command']}"])
    proc = subprocess.run(fp_cmd, capture_output=True, text=True)
    try:
        fp_result = json.loads(proc.stdout)
    except Exception:
        fp_result = {"passed": False, "raw_stdout": proc.stdout[-1000:], "raw_stderr": proc.stderr[-1000:]}
    log(f"Fast Path passed={fp_result.get('passed')} failed={fp_result.get('failed_checks')}")

phase("3. Slow Path Blind Adversarial Review (Codex Read-Only)")
review_result = {"skipped": True}
if fp_result.get("passed") and review_files:
    rev_cmd = [
        sys.executable,
        CLI,
        "blind-review",
        "--cwd",
        cwd,
        "--mandate",
        mandate_id,
        "--spill-root",
        spill_root,
        "--files",
        *review_files,
        "--question",
        review_question,
    ]
    proc = subprocess.run(rev_cmd, capture_output=True, text=True)
    try:
        review_result = json.loads(proc.stdout)
    except Exception:
        review_result = {"exit_code": proc.returncode, "stderr": proc.stderr[-1000:]}
    verdict = (review_result.get("structured_response") or {}).get("verdict")
    log(f"Blind Review verdict={verdict} spill={review_result.get('spill_dir')}")
elif not fp_result.get("passed"):
    log("Skipping Slow Path blind review because Fast Path failed; bounce back to Worker first.")

phase("4. Router Integration Brief")
print(
    json.dumps(
        {
            "mandate_id": mandate_id,
            "workers": worker_results,
            "fast_path": fp_result,
            "blind_review": review_result,
        },
        indent=2,
        ensure_ascii=False,
    )
)
