#!/usr/bin/env python3
"""Unit, live-telemetry, AITP-monitor, and MCP App protocol tests for antigravity-superagent."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SERVER_DIR = REPO_ROOT / "server"
sys.path.insert(0, str(SERVER_DIR))

import engine  # noqa: E402


class TestAntigravitySuperagent(unittest.TestCase):
    def test_authority_guard_and_spill_filter(self) -> None:
        cwd = Path("/tmp/demo-topic")
        spill = Path("/tmp/demo-topic/runs")
        filtered = engine._filter_spill_paths(
            ["derivations/a.py", "research.md", "runs/T-01/events.jsonl"],
            cwd,
            spill,
        )
        self.assertEqual(filtered, ["derivations/a.py", "research.md"])
        violations = engine.check_authority_violations(filtered, allowed_paths=["derivations/"])
        self.assertEqual(violations["forbidden_hits"], ["research.md"])
        self.assertEqual(violations["out_of_scope_hits"], ["research.md"])

    def test_live_active_state_division_and_aitp_telemetry(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            (td_path / "research.md").write_text(
                "# Demo Topic\n\n- **[M-01]** Verify spectrum\n\n## Verified Result\n- Chain of Recall: [V-01]\n",
                encoding="utf-8",
            )
            spill = td_path / "runs"
            os.environ["SUPERAGENT_REGISTRY_PATH"] = str(td_path / "roots_registry.json")
            engine.DEFAULT_REGISTRY_PATH = os.environ["SUPERAGENT_REGISTRY_PATH"]

            # 1) Start an active Gemini step and verify live working state + AITP active_now
            engine.record_agent_step(
                step_id="M-01",
                kind="mandate",
                mandate_id="M-01",
                status="active",
                aitp_skills=["aitp-memory", "aitp-human-brainstorming"],
                summary_text="Aligning physical conventions for M-01",
                cwd=td,
                spill_root=str(spill),
            )
            live_snap = engine.get_board_snapshot(spill_root=str(spill))
            self.assertEqual(live_snap["active_count"], 1)
            self.assertIn("正在运行", live_snap["collab_summary"]["baton_owner"])
            skills_by_name = {s["name"]: s for s in live_snap["aitp"]["skills"]}
            self.assertTrue(skills_by_name["aitp-human-brainstorming"]["active_now"])

            # 2) Complete M-01, T-GEM-01, FP-01, INT-01 and verify full cycle & backbone telemetry
            engine.record_agent_step(
                step_id="M-01",
                kind="mandate",
                mandate_id="M-01",
                status="done",
                mandate_summary="Verify exact spectrum",
                summary_text="Mandate M-01 anchored in research.md",
                cwd=td,
                spill_root=str(spill),
            )
            engine.record_agent_step(
                step_id="T-GEM-01",
                kind="gemini_ticket",
                mandate_id="M-01",
                worker_role="Theory Worker (Gemini)",
                summary_text="Mapped spin chain to Jordan-Wigner fermions",
                cwd=td,
                artifacts=["notes/jw.md"],
                spill_root=str(spill),
            )
            engine.fast_path_gate(
                checks=[{"name": "sanity", "command": "python3 -c 'print(42)'"}],
                cwd=td,
                mandate_id="M-01",
                parent_ticket_id="T-GEM-01",
                gate_id="FP-01",
                spill_root=str(spill),
            )
            engine.record_agent_step(
                step_id="INT-01",
                kind="integration",
                mandate_id="M-01",
                summary_text="Integrated verified result into research.md",
                cwd=td,
                spill_root=str(spill),
            )

            snap = engine.get_board_snapshot(spill_root=str(spill))
            self.assertEqual(snap["active_count"], 0)
            self.assertEqual(snap["total_nodes"], 4)
            chain_ids = [n["id"] for n in snap["mandates"][0]["nodes"]]
            self.assertEqual(chain_ids, ["M-01", "T-GEM-01", "FP-01", "INT-01"])

            # Verify division-of-labor and AITP sections
            self.assertEqual(snap["collab_summary"]["gemini_runs"], 3)
            self.assertEqual(snap["collab_summary"]["verify_and_gate_runs"], 1)
            self.assertGreaterEqual(snap["aitp"]["invoked_unique_count"], 4)
            self.assertEqual(len(snap["aitp"]["backbones"]), 1)
            self.assertEqual(snap["aitp"]["backbones"][0]["mandates"], ["M-01"])
            self.assertTrue(snap["aitp"]["backbones"][0]["has_verified_chain"])

    def test_mcp_app_resources_and_tools_protocol(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            spill = Path(td) / "runs"
            env = os.environ.copy()
            env["SUPERAGENT_REGISTRY_PATH"] = str(Path(td) / "roots_registry.json")
            reqs = [
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "initialize",
                    "params": {
                        "protocolVersion": "2025-03-26",
                        "capabilities": {},
                        "clientInfo": {"name": "unit-test", "version": "0.3"},
                    },
                },
                {"jsonrpc": "2.0", "method": "notifications/initialized"},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
                {"jsonrpc": "2.0", "id": 3, "method": "resources/list", "params": {}},
                {
                    "jsonrpc": "2.0",
                    "id": 4,
                    "method": "resources/read",
                    "params": {"uri": "ui://codex-superagent/dashboard.html"},
                },
                {
                    "jsonrpc": "2.0",
                    "id": 5,
                    "method": "tools/call",
                    "params": {
                        "name": "open_superagent_board",
                        "arguments": {"spill_root": str(spill)},
                    },
                },
            ]
            proc = subprocess.run(
                [sys.executable, str(SERVER_DIR / "mcp_server.py")],
                input="\n".join(json.dumps(r) for r in reqs) + "\n",
                capture_output=True,
                text=True,
                timeout=15,
                env=env,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            resps = [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]
            self.assertEqual(len(resps), 5)

            sc = resps[4]["result"]["structuredContent"]
            self.assertIn("collab_summary", sc)
            self.assertIn("aitp", sc)
            self.assertIn("roster", sc)


if __name__ == "__main__":
    unittest.main()
