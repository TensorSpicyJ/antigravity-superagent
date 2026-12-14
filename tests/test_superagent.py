#!/usr/bin/env python3
"""Unit, board-aggregation, and MCP App protocol tests for antigravity-superagent."""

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

    def test_unified_gemini_and_fast_path_board_snapshot(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            spill = Path(td) / "runs"
            os.environ["SUPERAGENT_REGISTRY_PATH"] = str(Path(td) / "roots_registry.json")
            engine.DEFAULT_REGISTRY_PATH = os.environ["SUPERAGENT_REGISTRY_PATH"]

            engine.record_agent_step(
                step_id="M-01",
                kind="mandate",
                mandate_id="M-01",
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
            self.assertEqual(snap["total_nodes"], 4)
            self.assertEqual(len(snap["mandates"]), 1)
            chain_ids = [n["id"] for n in snap["mandates"][0]["nodes"]]
            self.assertEqual(chain_ids, ["M-01", "T-GEM-01", "FP-01", "INT-01"])

            art = engine.read_spilled_artifact(spill_dir=str(spill / "T-GEM-01"), filename="response.md")
            self.assertTrue(art["exists"])
            self.assertIn("Jordan-Wigner", art["content"])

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
                        "clientInfo": {"name": "unit-test", "version": "0.2"},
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

            # 1) initialize capabilities include both tools and resources
            caps = resps[0]["result"]["capabilities"]
            self.assertIn("tools", caps)
            self.assertIn("resources", caps)

            # 2) tools/list includes open_superagent_board with aux_pane + global entrypoints
            tools = {t["name"]: t for t in resps[1]["result"]["tools"]}
            self.assertIn("open_superagent_board", tools)
            self.assertIn("record_agent_step", tools)
            self.assertIn("app_get_board_snapshot", tools)
            board_meta = tools["open_superagent_board"]["_meta"]
            self.assertEqual(board_meta["ui"]["resourceUri"], "ui://codex-superagent/dashboard.html")
            ep_types = [e["type"] for e in board_meta["com.google.antigravity/ui"]["entrypoints"]]
            self.assertEqual(ep_types, ["aux_pane", "global"])

            # 3) resources/list + resources/read serve text/html;profile=mcp-app
            res_list = resps[2]["result"]["resources"]
            self.assertEqual(res_list[0]["mimeType"], "text/html;profile=mcp-app")
            res_contents = resps[3]["result"]["contents"][0]
            self.assertEqual(res_contents["mimeType"], "text/html;profile=mcp-app")
            self.assertIn("<html", res_contents["text"].lower())

            # 4) open_superagent_board returns structuredContent snapshot
            call_res = resps[4]["result"]
            self.assertIn("structuredContent", call_res)
            self.assertIn("roster", call_res["structuredContent"])


if __name__ == "__main__":
    unittest.main()
