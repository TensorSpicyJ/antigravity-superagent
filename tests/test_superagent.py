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

    def test_fork_repair_and_merge_logic_tree(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            spill = Path(td) / "runs"
            os.environ["SUPERAGENT_REGISTRY_PATH"] = str(Path(td) / "roots_registry.json")
            engine.DEFAULT_REGISTRY_PATH = os.environ["SUPERAGENT_REGISTRY_PATH"]

            # Root Mandate M-02
            engine.record_agent_step(
                step_id="M-02",
                kind="mandate",
                mandate_id="M-02",
                mandate_summary="Parallel derivation + numerics with repair",
                summary_text="Anchor M-02",
                cwd=td,
                spill_root=str(spill),
            )
            # Branch A: Gemini ticket
            engine.record_agent_step(
                step_id="T-GEM-A",
                kind="gemini_ticket",
                mandate_id="M-02",
                worker_role="Theory Worker (Gemini)",
                summary_text="Analytic perturbation series",
                cwd=td,
                spill_root=str(spill),
            )
            # Branch B: Simulated Codex ticket -> failed Fast Path -> Repair reply -> passing Fast Path
            engine.record_agent_step(
                step_id="T-CODEX-B",
                kind="gemini_ticket",
                mandate_id="M-02",
                worker_role="Compute Worker (Codex)",
                worker_model="codex-default",
                summary_text="Initial numerical check",
                cwd=td,
                spill_root=str(spill),
            )
            engine.fast_path_gate(
                checks=[{"name": "broken_limit", "command": "python3 -c 'import sys; sys.exit(1)'"}],
                cwd=td,
                mandate_id="M-02",
                parent_ticket_id="T-CODEX-B",
                gate_id="FP-B1",
                spill_root=str(spill),
            )
            # Simulate repair step attached to T-CODEX-B (should auto-chain under failed FP-B1!)
            t_rep_dir = spill / "T-CODEX-B-R1"
            t_rep_dir.mkdir(parents=True, exist_ok=True)
            (t_rep_dir / "summary.json").write_text(
                json.dumps(
                    {
                        "kind": "ticket_reply",
                        "ticket_id": "T-CODEX-B-R1",
                        "mandate_id": "M-02",
                        "parent_ticket_id": "T-CODEX-B",
                        "worker_role": "Codex Worker (Reply)",
                        "worker_model": "codex-default",
                        "exit_code": 0,
                        "started_at": engine.utc_now(),
                        "finished_at": engine.utc_now(),
                        "response": "Fixed sign factor",
                    }
                ),
                encoding="utf-8",
            )
            engine.fast_path_gate(
                checks=[{"name": "fixed_limit", "command": "python3 -c 'assert 1 == 1'"}],
                cwd=td,
                mandate_id="M-02",
                parent_ticket_id="T-CODEX-B-R1",
                gate_id="FP-B2",
                spill_root=str(spill),
            )
            # Converging Router integration merging both parallel branches
            engine.record_agent_step(
                step_id="INT-02",
                kind="integration",
                mandate_id="M-02",
                summary_text="Merged analytic + repaired numerical branches",
                cwd=td,
                spill_root=str(spill),
            )

            snap = engine.get_board_snapshot(spill_root=str(spill))
            m = snap["mandates"][0]
            self.assertEqual(m["branch_count"], 2)

            rows_by_id = {r["id"]: r for r in m["tree_rows"]}
            self.assertTrue(rows_by_id["M-02"]["is_fork"])
            self.assertEqual(rows_by_id["M-02"]["child_count"], 3)  # 2 parallel branches + closing INT-02 merge
            self.assertEqual(m["tree_rows"][-1]["id"], "INT-02")
            self.assertEqual(rows_by_id["T-CODEX-B-R1"]["parent_id"], "FP-B1")
            self.assertEqual(rows_by_id["T-CODEX-B-R1"]["edge_kind"], "repair")
            self.assertEqual(set(rows_by_id["INT-02"]["merged_from"]), {"T-GEM-A", "FP-B2"})

            dag_nodes = {dn["id"]: dn for dn in m["dag"]["nodes"]}
            self.assertGreater(dag_nodes["INT-02"]["col"], dag_nodes["FP-B2"]["col"])
            self.assertEqual(dag_nodes["INT-02"]["row"], 0.5)

            # Verify v0.7.0 1-line goals, side tool mini-blocks, subloop closure notes, and loop summary
            nodes_by_id = {n["id"]: n for n in m["nodes"]}
            self.assertTrue(nodes_by_id["M-02"]["goal_line"])
            self.assertGreaterEqual(len(nodes_by_id["FP-B2"]["side_tools"]), 2)
            self.assertIn("小闭环", nodes_by_id["T-CODEX-B-R1"]["subloop_note"])
            self.assertIn("小闭环", nodes_by_id["FP-B2"]["subloop_note"])
            self.assertTrue(m["loop_summary"]["is_closed"])
            self.assertIn("M-02", m["loop_summary"]["title"])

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

    def test_elastic_loop_tiers_close_without_mandatory_five_steps(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            spill = Path(td) / "runs"
            os.environ["SUPERAGENT_REGISTRY_PATH"] = str(Path(td) / "roots_registry.json")
            engine.DEFAULT_REGISTRY_PATH = os.environ["SUPERAGENT_REGISTRY_PATH"]

            # 1) Tier 2 (Explore): 2-step M -> T-GEM closes cleanly without FP or Blind Review
            engine.record_agent_step(
                step_id="M-EXP",
                kind="mandate",
                mandate_id="M-EXP",
                loop_mode="explore",
                summary_text="Quick literature exploration",
                cwd=td,
                spill_root=str(spill),
            )
            engine.record_agent_step(
                step_id="T-EXP-01",
                kind="gemini_ticket",
                mandate_id="M-EXP",
                parent_ticket_id="M-EXP",
                summary_text="Summarized 3 papers",
                cwd=td,
                spill_root=str(spill),
            )
            snap_exp = engine.get_board_snapshot(spill_root=str(spill), mandate_id="M-EXP")
            m_exp = snap_exp["mandates"][0]
            self.assertEqual(m_exp["loop_tier"], "explore")
            self.assertTrue(m_exp["loop_summary"]["is_closed"])
            self.assertEqual(m_exp["loop_summary"]["status"], "closed")
            self.assertIn("2档", snap_exp["collab_summary"]["baton_owner"])

            # 2) Tier 1 (Quick Code): 3-step M -> T -> FP closes cleanly without Blind Review
            engine.record_agent_step(
                step_id="M-CODE",
                kind="mandate",
                mandate_id="M-CODE",
                summary_text="Quick script check",
                cwd=td,
                spill_root=str(spill),
            )
            engine.record_agent_step(
                step_id="T-CODE-01",
                kind="gemini_ticket",
                mandate_id="M-CODE",
                parent_ticket_id="M-CODE",
                summary_text="Wrote quick script",
                cwd=td,
                spill_root=str(spill),
            )
            engine.fast_path_gate(
                checks=[{"name": "quick_ok", "command": "python3 -c 'assert 2 + 2 == 4'"}],
                cwd=td,
                mandate_id="M-CODE",
                parent_ticket_id="T-CODE-01",
                gate_id="FP-CODE-01",
                spill_root=str(spill),
            )
            snap_code = engine.get_board_snapshot(spill_root=str(spill), mandate_id="M-CODE")
            m_code = snap_code["mandates"][0]
            self.assertEqual(m_code["loop_tier"], "quick_code")
            self.assertTrue(m_code["loop_summary"]["is_closed"])
            self.assertEqual(m_code["loop_summary"]["status"], "closed")
            self.assertIn("1档", snap_code["collab_summary"]["baton_owner"])

            # 3) Explicit Tier 3 (Milestone): remains open after FP until Blind Review / Integration
            engine.record_agent_step(
                step_id="M-MS",
                kind="mandate",
                mandate_id="M-MS",
                loop_mode="milestone",
                summary_text="Main-note theorem milestone",
                cwd=td,
                spill_root=str(spill),
            )
            engine.fast_path_gate(
                checks=[{"name": "ms_fp", "command": "python3 -c 'print(1)'"}],
                cwd=td,
                mandate_id="M-MS",
                parent_ticket_id="M-MS",
                gate_id="FP-MS-01",
                spill_root=str(spill),
            )
            snap_ms = engine.get_board_snapshot(spill_root=str(spill), mandate_id="M-MS")
            m_ms = snap_ms["mandates"][0]
            self.assertEqual(m_ms["loop_tier"], "milestone")
            self.assertFalse(m_ms["loop_summary"]["is_closed"])
            self.assertEqual(m_ms["loop_summary"]["status"], "partial")

    def test_concrete_model_reasoning_effort_and_codex_source(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            spill = Path(td) / "runs"
            os.environ["SUPERAGENT_REGISTRY_PATH"] = str(Path(td) / "roots_registry.json")
            engine.DEFAULT_REGISTRY_PATH = os.environ["SUPERAGENT_REGISTRY_PATH"]

            # 1) Legacy "gemini" Mandate -> should resolve to concrete gemini-3.1-pro + high
            engine.record_agent_step(
                step_id="M-MOD",
                kind="mandate",
                mandate_id="M-MOD",
                worker_model="gemini",
                summary_text="Test concrete model resolution",
                cwd=td,
                spill_root=str(spill),
            )
            # 2) Legacy "codex-default" Ticket + custom medium effort
            t_dir = spill / "T-MOD-01"
            t_dir.mkdir(parents=True, exist_ok=True)
            (t_dir / "summary.json").write_text(
                json.dumps(
                    {
                        "kind": "ticket",
                        "ticket_id": "T-MOD-01",
                        "mandate_id": "M-MOD",
                        "parent_ticket_id": "M-MOD",
                        "worker_model": "codex-default",
                        "reasoning_effort": "medium",
                        "exit_code": 0,
                        "started_at": engine.utc_now(),
                        "finished_at": engine.utc_now(),
                        "response": "Derived tight bound",
                    }
                ),
                encoding="utf-8",
            )
            # 3) Fast Path 0-LLM deterministic check
            engine.fast_path_gate(
                checks=[{"name": "det_chk", "command": "python3 -c 'assert True'"}],
                cwd=td,
                mandate_id="M-MOD",
                parent_ticket_id="T-MOD-01",
                gate_id="FP-MOD-01",
                spill_root=str(spill),
            )

            snap = engine.get_board_snapshot(spill_root=str(spill), mandate_id="M-MOD")
            csrc = snap["codex_source"]
            self.assertTrue(csrc["default_model"])
            self.assertNotEqual(csrc["default_model"], "codex-default")
            self.assertTrue(csrc["source_label"])

            nodes = {n["id"]: n for n in snap["mandates"][0]["nodes"]}
            self.assertEqual(nodes["M-MOD"]["worker_model"], engine.DEFAULT_GEMINI_MODEL)
            self.assertEqual(nodes["M-MOD"]["reasoning_effort"], engine.DEFAULT_GEMINI_EFFORT)
            self.assertEqual(nodes["T-MOD-01"]["worker_model"], csrc["default_model"])
            self.assertEqual(nodes["T-MOD-01"]["reasoning_effort"], "medium")
            self.assertEqual(nodes["FP-MOD-01"]["worker_model"], "0-LLM (bash/python)")
            self.assertEqual(nodes["FP-MOD-01"]["reasoning_effort"], "deterministic")

            roster_by_lane = {r["lane"]: r for r in snap["roster"]}
            self.assertIn("数理推演", roster_by_lane["codex_worker"]["title"])
            self.assertTrue(roster_by_lane["codex_worker"]["default_model"])
            self.assertEqual(roster_by_lane["fast_path"]["default_effort"], "deterministic")
            self.assertIn("available_models", csrc)
            self.assertGreaterEqual(len(snap["gemini_default"]["fleet"]), 3)

    def test_long_term_paper_lifecycle_hub_dirty_cascade_and_locks(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            manifest_file = str(td_path / "papers_manifest.json")
            ms_file = td_path / "Manuscript_v1.docx"
            fig_v1 = td_path / "fig2_v1.pdf"
            fig_v2 = td_path / "fig2_v2.pdf"
            ms_file.write_text("draft v1", encoding="utf-8")
            fig_v1.write_text("fig v1", encoding="utf-8")
            fig_v2.write_text("fig v2", encoding="utf-8")

            # 1) Create paper + slot + synced text binding + decision lock
            engine.paper_manage(
                action="upsert_paper",
                paper_id="demo-paper",
                title="Demo Superconducting Paper",
                stage="Revision",
                cwd=td,
                authoritative_manuscript={
                    "label": "Main Word Draft",
                    "version_tag": "v1",
                    "path": str(ms_file),
                },
                manifest_path=manifest_file,
            )
            engine.paper_manage(
                action="update_slot",
                paper_id="demo-paper",
                slot_id="FIG-2",
                slot_title="Phase Diagram",
                slot_kind="figure",
                active_version="v1.0",
                active_path=str(fig_v1),
                samples_included=["#238", "#310"],
                manifest_path=manifest_file,
            )
            engine.paper_manage(
                action="upsert_text_binding",
                paper_id="demo-paper",
                binding_id="TB-FIG2",
                section="Results 2.2 & Fig.2 Caption",
                depends_on_slots=["FIG-2"],
                key_numbers_or_claims="Samples #238, #310",
                manifest_path=manifest_file,
            )
            engine.paper_manage(
                action="add_decision_lock",
                paper_id="demo-paper",
                lock_id="LOCK-01",
                lock_category="剔除样品锁",
                lock_rule="Exclude #299 due to missing thickness anchor",
                manifest_path=manifest_file,
            )

            initial_hub = engine.get_papers_hub_snapshot(paper_id="demo-paper", manifest_path=manifest_file)
            p0 = initial_hub["papers"][0]
            self.assertEqual(p0["stats"]["stale_bindings_count"], 0)
            self.assertEqual(p0["stats"]["locked_decisions_count"], 1)

            # 2) Promote FIG-2 to v2.0 -> must archive v1.0 into superseded_versions AND auto-cascade TB-FIG2 to needs_sync!
            upd = engine.paper_manage(
                action="update_slot",
                paper_id="demo-paper",
                slot_id="FIG-2",
                active_version="v2.0",
                active_path=str(fig_v2),
                samples_included=["#238", "#310", "#317"],
                supersede_reason="Replaced #59 with #317",
                manifest_path=manifest_file,
            )
            self.assertEqual(upd["cascaded_stale_bindings"], ["TB-FIG2"])
            p1 = upd["paper"]
            self.assertEqual(len(p1["slots"][0]["superseded_versions"]), 1)
            self.assertEqual(p1["slots"][0]["superseded_versions"][0]["version"], "v1.0")
            self.assertEqual(p1["stats"]["stale_bindings_count"], 1)
            self.assertEqual(p1["text_bindings"][0]["effective_status"], "needs_sync")
            self.assertIn("LOCK-01", p1["worker_guardrail_brief"])

            # 3) Mark prose synced -> clears yellow alert
            synced = engine.paper_manage(
                action="mark_text_synced",
                paper_id="demo-paper",
                binding_id="TB-FIG2",
                manifest_path=manifest_file,
            )
            self.assertEqual(synced["paper"]["stats"]["stale_bindings_count"], 0)

    def test_canonical_research_line_auto_recognition_ambiguity_and_reassignment(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            shared_repo = td_path / "experiment-data-center"
            shared_repo.mkdir(parents=True, exist_ok=True)
            spill = td_path / "superagent-runs"
            os.environ["SUPERAGENT_REGISTRY_PATH"] = str(td_path / "roots_registry.json")
            engine.DEFAULT_REGISTRY_PATH = os.environ["SUPERAGENT_REGISTRY_PATH"]
            prev_papers_env = os.environ.get("SUPERAGENT_PAPERS_PATH")
            os.environ["SUPERAGENT_PAPERS_PATH"] = str(td_path / "empty_papers.json")
            try:
                # 1) CuC-1223 Mandate inside shared experiment-data-center -> MUST resolve to '超薄CuC', NEVER 'experiment-data-center'
                m_cuc = engine.record_agent_step(
                    step_id="M-P1-99",
                    kind="mandate",
                    mandate_id="M-P1-99",
                    summary_text="Update CuC-1223 Fig. 2 R-T phase diagram and uncapped XRR thickness anchors",
                    cwd=str(shared_repo),
                    spill_root=str(spill),
                )
                self.assertEqual(m_cuc["resolved_research_line"], "超薄CuC")
                self.assertFalse(m_cuc["research_line_ambiguous"])
                self.assertNotEqual(m_cuc["resolved_research_line"], "experiment-data-center")

                # Child Fast-Path step with generic command in experiment-data-center inherits '超薄CuC' from M-P1-99!
                engine.fast_path_gate(
                    checks=[{"name": "pdf_exists", "command": "python3 -c 'print(123)'"}],
                    cwd=str(shared_repo),
                    mandate_id="M-P1-99",
                    parent_ticket_id="M-P1-99",
                    gate_id="FP-99",
                    spill_root=str(spill),
                )

                # 2) Ambiguous generic task inside shared experiment-data-center -> MUST flag ambiguous ('❓ 待确认研究线') + action_required
                m_amb = engine.record_agent_step(
                    step_id="M-GEN-01",
                    kind="mandate",
                    mandate_id="M-GEN-01",
                    summary_text="Reformat raw transport curve CSV columns and check missing headers",
                    cwd=str(shared_repo),
                    spill_root=str(spill),
                )
                self.assertTrue(m_amb["research_line_ambiguous"])
                self.assertEqual(m_amb["resolved_research_line"], engine.AMBIGUOUS_RESEARCH_LINE)
                self.assertIn("action_required", m_amb)
                self.assertIn("超薄CuC", m_amb["available_research_lines"])

                snap1 = engine.get_board_snapshot(spill_root=str(spill))
                by_mid = {m["mandate_id"]: m for m in snap1["mandates"]}
                self.assertEqual(by_mid["M-P1-99"]["research_line"], "超薄CuC")
                self.assertTrue(all(n["topic_label"] == "超薄CuC" for n in by_mid["M-P1-99"]["nodes"]))
                self.assertEqual(by_mid["M-GEN-01"]["research_line"], engine.AMBIGUOUS_RESEARCH_LINE)
                self.assertTrue(by_mid["M-GEN-01"]["research_line_ambiguous"])

                # 3) Reject repo folder name if mistakenly passed, then reassign cleanly to user-confirmed line ('超薄CuC')
                with self.assertRaises(ValueError):
                    engine.set_mandate_research_line(
                        mandate_id="M-GEN-01",
                        research_line="experiment-data-center",
                        spill_root=str(spill),
                    )
                reassigned = engine.set_mandate_research_line(
                    mandate_id="M-GEN-01",
                    research_line="cuc-superconducting",
                    spill_root=str(spill),
                )
                self.assertEqual(reassigned["research_line"], "超薄CuC")

                snap2 = engine.get_board_snapshot(spill_root=str(spill))
                by_mid2 = {m["mandate_id"]: m for m in snap2["mandates"]}
                self.assertEqual(by_mid2["M-GEN-01"]["research_line"], "超薄CuC")
                self.assertFalse(by_mid2["M-GEN-01"]["research_line_ambiguous"])
            finally:
                if prev_papers_env is None:
                    os.environ.pop("SUPERAGENT_PAPERS_PATH", None)
                else:
                    os.environ["SUPERAGENT_PAPERS_PATH"] = prev_papers_env

    def test_non_research_multi_agent_project_tracks_and_clean_non_aitp_telemetry(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            standalone_app = td_path / "fullstack-portal"
            standalone_app.mkdir(parents=True, exist_ok=True)
            shared_ws = td_path / "Playground"
            shared_ws.mkdir(parents=True, exist_ok=True)
            spill = td_path / "superagent-runs"
            os.environ["SUPERAGENT_REGISTRY_PATH"] = str(td_path / "roots_registry.json")
            engine.DEFAULT_REGISTRY_PATH = os.environ["SUPERAGENT_REGISTRY_PATH"]

            # 1) Standalone software project repo (no research.md) -> auto-detected as track_kind='project'
            m_app = engine.record_agent_step(
                step_id="M-APP-01",
                kind="mandate",
                mandate_id="M-APP-01",
                loop_mode="quick_code",
                summary_text="Parallel frontend + backend API refactor with unit test gate",
                cwd=str(standalone_app),
                spill_root=str(spill),
            )
            self.assertEqual(m_app["track_kind"], "project")
            self.assertEqual(m_app["resolved_research_line"], "fullstack-portal")
            self.assertFalse(m_app["research_line_ambiguous"])
            # Must NOT inject physics AITP skills onto a pure software engineering task!
            self.assertEqual(m_app["aitp_skills"], [])

            engine.record_agent_step(
                step_id="T-APP-UI",
                kind="gemini_ticket",
                mandate_id="M-APP-01",
                parent_ticket_id="M-APP-01",
                worker_role="Frontend Subagent (Gemini)",
                worker_model="gemini-4-hydrogen",
                reasoning_effort="high",
                summary_text="Implemented responsive split-pane React layout",
                cwd=str(standalone_app),
                spill_root=str(spill),
            )
            engine.fast_path_gate(
                checks=[{"name": "unit_suite", "command": "python3 -c 'assert 3 * 7 == 21'"}],
                cwd=str(standalone_app),
                mandate_id="M-APP-01",
                parent_ticket_id="T-APP-UI",
                gate_id="FP-APP-01",
                spill_root=str(spill),
            )

            # 2) Explicit project_name inside shared Playground workspace -> track_kind='project'
            m_infra = engine.record_agent_step(
                step_id="M-INFRA-01",
                kind="mandate",
                mandate_id="M-INFRA-01",
                track_kind="project",
                project_name="飞书自动化流水线",
                loop_mode="explore",
                summary_text="Multi-agent webhook router and retry queue design",
                cwd=str(shared_ws),
                spill_root=str(spill),
            )
            self.assertEqual(m_infra["track_kind"], "project")
            self.assertEqual(m_infra["resolved_research_line"], "飞书自动化流水线")

            snap = engine.get_board_snapshot(spill_root=str(spill))
            topics_by_name = {t["topic"]: t for t in snap["topics"]}
            self.assertEqual(topics_by_name["fullstack-portal"]["track_kind"], "project")
            self.assertEqual(topics_by_name["飞书自动化流水线"]["track_kind"], "project")

            app_mandate = next(m for m in snap["mandates"] if m["mandate_id"] == "M-APP-01")
            self.assertEqual(app_mandate["track_kind"], "project")
            self.assertTrue(app_mandate["loop_summary"]["is_closed"])
            for node in app_mandate["nodes"]:
                self.assertEqual(node["aitp_skills"], [])

    def test_multi_loop_dag_transitive_merge_reduction_and_zero_box_overlap(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            spill = Path(td) / "runs"
            os.environ["SUPERAGENT_REGISTRY_PATH"] = str(Path(td) / "roots_registry.json")
            engine.DEFAULT_REGISTRY_PATH = os.environ["SUPERAGENT_REGISTRY_PATH"]

            # Loop 1: Deep multi-branch tree where INT redundantly lists upstream ancestors in parent_ids
            engine.record_agent_step(step_id="M-L1", kind="mandate", mandate_id="M-L1", summary_text="Root", cwd=td, spill_root=str(spill))
            engine.record_agent_step(step_id="T-A1", kind="gemini_ticket", mandate_id="M-L1", parent_ticket_id="M-L1", summary_text="A1", cwd=td, spill_root=str(spill))
            engine.record_agent_step(step_id="T-A2", kind="gemini_ticket", mandate_id="M-L1", parent_ticket_id="T-A1", summary_text="A2", cwd=td, spill_root=str(spill))
            engine.record_agent_step(step_id="T-B1", kind="gemini_ticket", mandate_id="M-L1", parent_ticket_id="M-L1", summary_text="B1", cwd=td, spill_root=str(spill))
            engine.fast_path_gate(checks=[{"name": "ok", "command": "python3 -c 'print(1)'"}], cwd=td, mandate_id="M-L1", parent_ticket_id="T-B1", gate_id="FP-B1", spill_root=str(spill))
            engine.record_agent_step(
                step_id="INT-L1",
                kind="integration",
                mandate_id="M-L1",
                parent_ids=["T-A1", "T-A2", "T-B1", "FP-B1"],
                summary_text="Converge without redundant ancestor bypass wires",
                cwd=td,
                spill_root=str(spill),
            )

            # Loop 2: Rootless sequential rounds (no M-L2 mandate node) -> must chain sequentially, not pile at col=0
            engine.fast_path_gate(checks=[{"name": "r1", "command": "python3 -c 'print(1)'"}], cwd=td, mandate_id="M-L2", gate_id="FP-R1", spill_root=str(spill))
            engine.record_agent_step(step_id="T-R2", kind="gemini_ticket", mandate_id="M-L2", summary_text="Round 2", cwd=td, spill_root=str(spill))
            engine.fast_path_gate(checks=[{"name": "r2", "command": "python3 -c 'print(2)'"}], cwd=td, mandate_id="M-L2", parent_ticket_id="T-R2", gate_id="FP-R2", spill_root=str(spill))

            snap = engine.get_board_snapshot(spill_root=str(spill))
            by_mid = {m["mandate_id"]: m for m in snap["mandates"]}

            # Verify transitive reduction dropped upstream ancestors T-A1 and T-B1 from INT-L1 merge edges
            l1_merge_sources = {e["from"] for e in by_mid["M-L1"]["dag"]["edges"] if e["to"] == "INT-L1"}
            self.assertEqual(l1_merge_sources, {"T-A2", "FP-B1"})

            # Verify rootless rounds in M-L2 chained sequentially (col 0 -> 1 -> 2)
            l2_cols = {n["id"]: n["col"] for n in by_mid["M-L2"]["dag"]["nodes"]}
            self.assertEqual(l2_cols, {"FP-R1": 0, "T-R2": 1, "FP-R2": 2})

            # Verify strict horizontal separation >= 1.0 between any two nodes sharing a depth column
            for m in snap["mandates"]:
                dnodes = m["dag"]["nodes"]
                for i in range(len(dnodes)):
                    for j in range(i + 1, len(dnodes)):
                        if dnodes[i]["col"] == dnodes[j]["col"]:
                            self.assertGreaterEqual(abs(dnodes[i]["row"] - dnodes[j]["row"]), 1.0)

    def test_plain_chinese_humanizer_timestamp_safety_and_retry_gate_closure(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            spill = Path(td) / "runs"
            os.environ["SUPERAGENT_REGISTRY_PATH"] = str(Path(td) / "roots_registry.json")
            engine.DEFAULT_REGISTRY_PATH = os.environ["SUPERAGENT_REGISTRY_PATH"]

            # 1) Mandate with internal bracket prefix -> stripped cleanly, zero robotic filler outcome_line
            engine.record_agent_step(
                step_id="M-TXT-01",
                kind="mandate",
                mandate_id="M-TXT-01",
                loop_mode="quick_code",
                summary_text="[超薄CuC · quick_code] Remove the three internal horizontal divider lines (c-patch_5, c-patch_10) in Fig. 1d",
                cwd=td,
                spill_root=str(spill),
            )
            # 2) Worker containing timestamp '06:58' -> must NEVER chop '06:58' at the colon!
            engine.record_agent_step(
                step_id="T-TXT-01",
                kind="gemini_ticket",
                mandate_id="M-TXT-01",
                parent_ticket_id="M-TXT-01",
                human_goal="嵌入 06:58 新版电镜图并删除图 1d 内部三条横线",
                human_outcome="已同步更新 v18 Word 主稿与矢量 PDF 预览",
                summary_text="Built Figure 1 (untouched Dec 17 06:58 Fig1ef.pptx) and synced v18 DOCX.",
                cwd=td,
                spill_root=str(spill),
            )
            # 3) Failed Fast Path followed by passing retry Fast Path on same parent -> chains sequentially & closes Loop!
            engine.fast_path_gate(
                checks=[{"name": "FP-1_v18_manuscript_gate", "command": "python3 -c \"raise AssertionError(\\\"Stale prose still present: '~30'\\\")\""}],
                cwd=td,
                mandate_id="M-TXT-01",
                parent_ticket_id="T-TXT-01",
                gate_id="FP-TXT-1",
                spill_root=str(spill),
            )
            engine.fast_path_gate(
                checks=[{"name": "FP-2_v18_manuscript_gate", "command": "python3 -c 'assert True'"}],
                cwd=td,
                mandate_id="M-TXT-01",
                parent_ticket_id="T-TXT-01",
                gate_id="FP-TXT-2",
                spill_root=str(spill),
            )

            snap = engine.get_board_snapshot(spill_root=str(spill), mandate_id="M-TXT-01")
            m = snap["mandates"][0]
            nodes = {n["id"]: n for n in m["nodes"]}

            self.assertNotIn("[超薄CuC", nodes["M-TXT-01"]["goal_line"])
            self.assertNotIn("c-patch_5", nodes["M-TXT-01"]["goal_line"])
            self.assertEqual(nodes["M-TXT-01"]["outcome_line"], "")
            self.assertEqual(nodes["M-TXT-01"]["logic_tag"], "🎯 本轮目标")

            self.assertIn("06:58", nodes["T-TXT-01"]["goal_line"])
            self.assertIn("「~30」", nodes["FP-TXT-1"]["outcome_line"])
            self.assertEqual(nodes["FP-TXT-2"]["logic_tag"], "🛡️ 重新检查")
            self.assertIn("✓ 检查通过", nodes["FP-TXT-2"]["outcome_line"])

            # Sequential retry gates must chain (branch_count == 1) and close the Loop with substantive worker summary!
            self.assertEqual(m["branch_count"], 1)
            self.assertTrue(m["loop_summary"]["is_closed"])
            self.assertIn("06:58", m["loop_summary"]["conclusion"])
            self.assertNotIn("放行下游", m["loop_summary"]["conclusion"])


if __name__ == "__main__":
    unittest.main()
