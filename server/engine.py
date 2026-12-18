#!/usr/bin/env python3
"""
Unified execution, live streaming & AITP telemetry engine for 反重力 Superagent.

Unifies:
  - Real-time Work Status (streaming Codex JSONL events, live active timers, check progress)
  - Multi-Agent Division of Labor (5-lane responsibility, write authority, handoff state, workload split)
  - AITP Invocation & Backbone Telemetry (7 core + 4 extension skills, 5-stage research cycle, research.md live inspection)
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import threading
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


def _default_skills_dir() -> str:
    env_dir = os.environ.get("SUPERAGENT_SKILLS_DIR")
    if env_dir:
        return env_dir
    playground_skills = Path.home() / "Playground" / ".agents" / "skills"
    if playground_skills.exists():
        return str(playground_skills)
    repo_skills = Path(__file__).resolve().parent.parent / "skills"
    return str(repo_skills)


DEFAULT_CODEX_BIN = _resolve_codex_bin()
DEFAULT_SPILL_ROOT = _default_spill_root()
DEFAULT_SKILLS_DIR = _default_skills_dir()
DEFAULT_GEMINI_MODEL = os.environ.get("SUPERAGENT_GEMINI_MODEL", "gemini-4-neon")
DEFAULT_GEMINI_EFFORT = os.environ.get("SUPERAGENT_GEMINI_EFFORT", "high")

GEMINI_MODEL_FLEET: List[Dict[str, Any]] = [
    {
        "slug": "gemini-4-neon",
        "display_name": "Gemini 4 Neon",
        "tier": "pro / flagship",
        "efforts": ["low", "medium", "high", "xhigh"],
        "role_fit": "Router 主控规划、物理图像共创、跨分支总装回写 research.md",
    },
    {
        "slug": "gemini-4-carbon",
        "display_name": "Gemini 4 Carbon",
        "tier": "pro / frontier",
        "efforts": ["low", "medium", "high"],
        "role_fit": "重度长文献精读综合、跨课题知识对齐 (subagent Model='pro')",
    },
    {
        "slug": "gemini-4-hydrogen",
        "display_name": "Gemini 4 Hydrogen",
        "tier": "flash / fast",
        "efforts": ["low", "medium", "high", "xhigh"],
        "role_fit": "高速执行器、多源文献广度扫描、讲义初稿与浏览器检索 (subagent Model='flash')",
    },
    {
        "slug": "gemini-flash-lite",
        "display_name": "Gemini Flash-Lite",
        "tier": "flash_lite",
        "efforts": ["low"],
        "role_fit": "高频索引清洗、批量格式整理 (subagent Model='flash_lite')",
    },
]
DEFAULT_REGISTRY_PATH = os.environ.get(
    "SUPERAGENT_REGISTRY_PATH",
    str(Path(DEFAULT_SPILL_ROOT) / "roots_registry.json"),
)
DEFAULT_PAPERS_MANIFEST_PATH = os.environ.get(
    "SUPERAGENT_PAPERS_PATH",
    str(Path(DEFAULT_SPILL_ROOT) / "papers_manifest.json"),
)


_CACHED_CODEX_CLI_VERSION: Optional[str] = None


def _get_codex_cli_version() -> str:
    global _CACHED_CODEX_CLI_VERSION
    if _CACHED_CODEX_CLI_VERSION is not None:
        return _CACHED_CODEX_CLI_VERSION
    try:
        proc = subprocess.run(
            [DEFAULT_CODEX_BIN, "--version"],
            capture_output=True,
            text=True,
            timeout=2,
        )
        ver = (proc.stdout or proc.stderr or "").strip().splitlines()[0] if (proc.stdout or proc.stderr) else ""
        _CACHED_CODEX_CLI_VERSION = ver
    except Exception:
        _CACHED_CODEX_CLI_VERSION = ""
    return _CACHED_CODEX_CLI_VERSION


def inspect_codex_source() -> Dict[str, Any]:
    """Read non-secret model, reasoning_effort, and provider source metadata from local Codex config."""
    home_str = str(Path.home())
    bin_disp = (
        "~" + DEFAULT_CODEX_BIN[len(home_str) :]
        if DEFAULT_CODEX_BIN.startswith(home_str)
        else DEFAULT_CODEX_BIN
    )
    info: Dict[str, Any] = {
        "provider": "OpenAI",
        "auth_mode": "unknown",
        "base_url": "",
        "wire_api": "",
        "default_model": os.environ.get("SUPERAGENT_CODEX_MODEL", "gpt-5-codex"),
        "default_reasoning_effort": os.environ.get("SUPERAGENT_CODEX_EFFORT", "high"),
        "service_tier": "",
        "context_window": 0,
        "cli_version": _get_codex_cli_version(),
        "cli_bin": bin_disp,
        "source_label": "Local Codex CLI",
    }
    cfg_candidates = [
        Path.home() / ".codex" / "config.toml",
        Path.home() / "Playground" / "agent-homes" / "codex" / ".codex" / "config.toml",
    ]
    for cfg in cfg_candidates:
        if not cfg.exists():
            continue
        try:
            text = cfg.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        m_mod = re.search(r'^\s*model\s*=\s*"([^"]+)"', text, re.M)
        m_eff = re.search(r'^\s*model_reasoning_effort\s*=\s*"([^"]+)"', text, re.M)
        m_prv = re.search(r'^\s*model_provider\s*=\s*"([^"]+)"', text, re.M)
        m_url = re.search(r'^\s*base_url\s*=\s*"([^"]+)"', text, re.M)
        m_wir = re.search(r'^\s*wire_api\s*=\s*"([^"]+)"', text, re.M)
        m_tir = re.search(r'^\s*service_tier\s*=\s*"([^"]+)"', text, re.M)
        m_ctx = re.search(r'^\s*model_context_window\s*=\s*(\d+)', text, re.M)
        if m_mod:
            info["default_model"] = m_mod.group(1).strip()
        if m_eff:
            info["default_reasoning_effort"] = m_eff.group(1).strip()
        if m_prv:
            info["provider"] = m_prv.group(1).strip()
        if m_url:
            info["base_url"] = m_url.group(1).strip()
        if m_wir:
            info["wire_api"] = m_wir.group(1).strip()
        if m_tir:
            info["service_tier"] = m_tir.group(1).strip()
        if m_ctx:
            info["context_window"] = int(m_ctx.group(1))
        break

    auth_file = Path.home() / ".codex" / "auth.json"
    if auth_file.exists():
        try:
            ad = json.loads(auth_file.read_text(encoding="utf-8", errors="replace"))
            if isinstance(ad, dict) and ad.get("auth_mode"):
                info["auth_mode"] = str(ad["auth_mode"])
        except Exception:
            pass

    if "chatgpt.com" in info["base_url"] or info["auth_mode"] == "chatgpt":
        tier_sfx = f" · {info['service_tier']}" if info["service_tier"] else ""
        info["source_label"] = f"ChatGPT 官方直连 ({info['provider']}{tier_sfx})"
    elif info["base_url"]:
        info["source_label"] = f"{info['provider']} ({info['base_url']})"
    else:
        info["source_label"] = f"{info['provider']} ({info['auth_mode']})"

    # Inspect non-secret ~/.codex/models_cache.json for the full entitled Codex model fleet
    available_models: List[Dict[str, Any]] = []
    cache_candidates = [
        Path.home() / ".codex" / "models_cache.json",
        Path.home() / "Playground" / "agent-homes" / "codex" / ".codex" / "models_cache.json",
    ]
    for mc in cache_candidates:
        if not mc.exists():
            continue
        try:
            md = json.loads(mc.read_text(encoding="utf-8", errors="replace"))
            raw_list = md.get("models", []) if isinstance(md, dict) else []
            for m in raw_list:
                if not isinstance(m, dict) or m.get("visibility") != "list":
                    continue
                slug = str(m.get("slug") or m.get("id") or "").strip()
                if not slug:
                    continue
                effs = [
                    str(e.get("effort") if isinstance(e, dict) else e)
                    for e in (m.get("supported_reasoning_levels") or [])
                    if e
                ]
                available_models.append(
                    {
                        "slug": slug,
                        "display_name": str(m.get("display_name") or slug),
                        "default_effort": str(m.get("default_reasoning_level") or "medium"),
                        "efforts": effs or ["low", "medium", "high", "xhigh"],
                        "description": str(m.get("description") or "").strip()[:110],
                        "is_configured_default": slug == info["default_model"],
                    }
                )
            break
        except Exception:
            pass
    info["available_models"] = available_models
    info["recommended_routing"] = {
        "deep_theory_and_review": "gpt-6.3-astra (high / xhigh / max)",
        "fast_code_and_numerics": "gpt-6.2-sol (medium / high)",
        "multimodal_visual": "gpt-6.1-terra (medium / high)",
        "lightweight_batch": "gpt-6-luna (low / medium)",
    }
    return info


def _resolve_model_and_effort(
    kind: str,
    raw_model: Any,
    raw_effort: Any,
    codex_src: Optional[Dict[str, Any]] = None,
) -> Tuple[str, str]:
    """Normalize concrete worker_model and reasoning_effort across all live and historical nodes."""
    rm = str(raw_model or "").strip()
    rm_low = rm.lower()
    re_str = str(raw_effort or "").strip().lower()

    if kind == "fast_path_gate" or rm_low in ("deterministic", "zero-llm", "0-llm", "0-llm (bash/python)"):
        return "0-LLM (bash/python)", "deterministic"

    is_codex_explicit = any(tok in rm_low for tok in ("gpt", "codex", "o1", "o3", "o4"))
    is_codex_kind = kind in ("ticket", "ticket_reply", "blind_review") and "gemini" not in rm_low
    if is_codex_explicit or is_codex_kind:
        csrc = codex_src or inspect_codex_source()
        c_def_m = str(csrc.get("default_model") or "gpt-5-codex")
        c_def_e = str(csrc.get("default_reasoning_effort") or "high")
        model = c_def_m if rm_low in ("", "codex-default", "codex", "default") else rm
        effort = re_str if re_str else ("high" if kind == "blind_review" else c_def_e)
        return model, effort

    model = (
        DEFAULT_GEMINI_MODEL
        if rm_low in ("", "gemini", "antigravity", "default", "gemini-3.1-pro")
        else rm
    )
    effort = re_str if re_str else DEFAULT_GEMINI_EFFORT
    return model, effort

DEFAULT_FORBIDDEN_PATTERNS = (
    "research.md",
    "AGENTS.md",
    "research-knowledge/",
)

# Canonical AITP Core + Local Extension Catalog
AITP_SKILL_CATALOG: List[Dict[str, str]] = [
    {
        "name": "aitp-memory",
        "group": "core",
        "phase": "memory",
        "label": "记忆与研究循环",
        "purpose": "恢复课题上下文、锚定 Mandate、裁决回写 research.md",
    },
    {
        "name": "aitp-research",
        "group": "core",
        "phase": "research",
        "label": "理论推导与计算",
        "purpose": "解析推导、跨文献综合、判别计算、代码实现与基准测试",
    },
    {
        "name": "aitp-verify",
        "group": "core",
        "phase": "verify",
        "label": "科学核查与二读",
        "purpose": "独立路径验算、数字溯源、引用核查与跨模型盲审裁决",
    },
    {
        "name": "aitp-writing",
        "group": "core",
        "phase": "writing",
        "label": "主笔记与手稿写作",
        "purpose": "修订 research.md 论证结构、展开讲义推导与手稿输出",
    },
    {
        "name": "aitp-human-brainstorming",
        "group": "core",
        "phase": "brainstorm",
        "label": "科研路线共创",
        "purpose": "与研究者对齐关键物理假设、分叉路线与成功判据",
    },
    {
        "name": "aitp-human-learning",
        "group": "core",
        "phase": "brainstorm",
        "label": "概念推演伴学",
        "purpose": "按前置基础拆解物理概念难点与针对性反馈",
    },
    {
        "name": "aitp-distill",
        "group": "core",
        "phase": "distill",
        "label": "方法提炼沉淀",
        "purpose": "将实战验证过的非显见诊断与防错流程固化为新 Skill",
    },
    {
        "name": "aitp-superagent",
        "group": "extension",
        "phase": "memory",
        "label": "DSH-Superagent 编排",
        "purpose": "六大有界自治原语、Mandate/Ticket 门控与多模型调度",
    },
    {
        "name": "codex-collab",
        "group": "extension",
        "phase": "research",
        "label": "Gemini×Codex 协同",
        "purpose": "异构双脑派单、权限分级与 Fast-Path 失败自修闭环",
    },
    {
        "name": "experimental-data-analysis",
        "group": "extension",
        "phase": "research",
        "label": "实验数据分析",
        "purpose": "实验样品溯源、处理敏感性量化与候选物理点提炼",
    },
    {
        "name": "experimental-paper-development",
        "group": "extension",
        "phase": "writing",
        "label": "实验论文发展",
        "purpose": "围绕选定物理主线组织实验证据链与整篇手稿",
    },
]

LANE_DEFINITIONS: List[Dict[str, str]] = [
    {
        "lane": "router",
        "title": "Router / 交互规划与总装主控",
        "engine": "Gemini",
        "charter": "直面用户拆解目标、选择 0–3 档弹性 Loop、统筹并行派单与成果总装（科研线兼管 AITP 主笔记唯一回写）",
        "authority": "👑 全局调度与主线唯一写手",
        "handoff_to": "Codex 推演编码主力 / Gemini 并行支线",
    },
    {
        "lane": "codex_worker",
        "title": "核心数理推演与精密编码主力",
        "engine": "Codex (GPT)",
        "charter": "【深度推理与硬核编码主力】复杂工程架构实现、疑难 Bug 根因定位、严格公式推导、紧界证明与数值/自动化脚本攻坚",
        "authority": "🛠️ 受限模块/目录写入 (沙箱隔离)",
        "handoff_to": "Fast Path 门控 / 轻量直接闭环",
    },
    {
        "lane": "gemini_worker",
        "title": "广度调研、前端多模态与讲义支线",
        "engine": "Gemini",
        "charter": "并行代码库调研、多源文档/文献广度扫描、UI 多模态与浏览器交互、技术文档及直观物理讲义写作",
        "authority": "✍️ 支线模块/调研目录写入 (禁改主线)",
        "handoff_to": "Router 总装 / Codex 交叉核验",
    },
    {
        "lane": "fast_path",
        "title": "Fast Path 零LLM硬门控",
        "engine": "Zero-LLM",
        "charter": "零大模型确定性硬检查（编译构建、单元测试、类型/Lint 检查、闭合解误差断言），失败直接打回自修",
        "authority": "⚡ 零 LLM 自动校验沙箱",
        "handoff_to": "1档直接闭环 | 3档进盲审 | 失败打回",
    },
    {
        "lane": "blind_reviewer",
        "title": "零历史对抗盲审 / Code Review",
        "engine": "Codex (Ephemeral)",
        "charter": "3 档关键节点启用：零主会话记忆、只读临时会话独立 Code Review 与审稿级核查，专抓边界漏洞、并发隐患与逻辑越界",
        "authority": "🔒 严格只读 + Ephemeral 零记忆",
        "handoff_to": "Router 裁决合入 / 源头返修",
    },
]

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
        "checked_items": {"type": "array", "items": {"type": "string"}},
        "findings": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["severity", "location", "issue", "evidence", "suggested_fix"],
                "properties": {
                    "severity": {"type": "string", "enum": ["blocking", "important", "minor"]},
                    "location": {"type": "string"},
                    "issue": {"type": "string"},
                    "evidence": {"type": "string"},
                    "suggested_fix": {"type": "string"},
                },
            },
        },
        "unchecked_items": {"type": "array", "items": {"type": "string"}},
        "recommended_next_action": {"type": "string"},
    },
}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _parse_iso_epoch(ts: str) -> Optional[float]:
    if not ts:
        return None
    try:
        s = ts.replace("Z", "+00:00")
        return datetime.fromisoformat(s).timestamp()
    except Exception:
        return None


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


def _infer_aitp_metadata(
    kind: str,
    explicit_skills: Optional[List[str]] = None,
    explicit_phase: Optional[str] = None,
    track_kind: str = "research",
) -> Tuple[List[str], str]:
    if track_kind == "project":
        proj_phase_map = {
            "mandate": "plan",
            "gemini_ticket": "implement",
            "ticket": "implement",
            "ticket_reply": "repair",
            "fast_path_gate": "verify",
            "blind_review": "review",
            "integration": "integrate",
            "note": "plan",
        }
        if explicit_skills:
            return list(dict.fromkeys(explicit_skills)), explicit_phase or proj_phase_map.get(kind, "implement")
        default_proj_skills = ["codex-collab"] if kind in ("ticket", "ticket_reply", "blind_review") else []
        return default_proj_skills, explicit_phase or proj_phase_map.get(kind, "implement")

    default_map: Dict[str, Tuple[List[str], str]] = {
        "mandate": (["aitp-memory", "aitp-superagent"], "memory"),
        "gemini_ticket": (["aitp-research", "aitp-superagent"], "research"),
        "ticket": (["aitp-research", "codex-collab", "aitp-superagent"], "research"),
        "ticket_reply": (["aitp-research", "codex-collab"], "research"),
        "fast_path_gate": (["aitp-verify", "aitp-research"], "verify"),
        "blind_review": (["aitp-verify", "aitp-superagent", "codex-collab"], "verify"),
        "integration": (["aitp-memory", "aitp-writing"], "writing"),
        "note": (["aitp-memory"], "memory"),
    }
    def_skills, def_phase = default_map.get(kind, (["aitp-superagent"], "research"))
    skills = list(dict.fromkeys((explicit_skills or []) + def_skills)) if explicit_skills else list(def_skills)
    phase = explicit_phase or def_phase
    return skills, phase


# ---------------------------------------------------------------------------
# Spill-Root Registry & Real-Time Active Worker Streaming Telemetry
# ---------------------------------------------------------------------------


def register_spill_root(spill_root: Path, label: Optional[str] = None) -> None:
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
            roots.append({"path": resolved, "label": inferred_label, "updated_at": utc_now()})
        data["roots"] = roots[-40:]
        tmp = reg_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(reg_path)
    except OSError:
        pass


AMBIGUOUS_RESEARCH_LINE = "❓ 待确认研究线"
SYSTEM_TEST_RESEARCH_LINE = "🧪 系统测试样例"

# Multi-line shared repositories & generic workspace folders that MUST NEVER be treated as a bare research line or project name
SHARED_MULTI_LINE_DIRS = {
    "experiment-data-center",
    "playground",
    "workspace",
    "agent-workspace",
    "superagent-runs",
    "runs",
    "tmp",
    "temp",
    "paper",
    "papers",
    "iop",
    "baidusyncdisk",
    "reports",
    "ppt",
    "docs",
    "research",
    "research-knowledge",
    "output",
    "worktrees",
}

# Built-in non-research multi-agent engineering / workflow projects (`track_kind = "project"`)
KNOWN_PROJECT_TRACKS: List[Dict[str, Any]] = [
    {
        "slug": "antigravity-superagent",
        "label": "反重力Superagent",
        "status": "active",
        "description": "多Agent异构编排引擎、MCP Server 与自由画布进程树可视化面板开发",
        "aliases": [
            "antigravity-superagent",
            "反重力superagent",
            "superagent",
            "codex-superagent",
        ],
        "pattern": r"(?:/antigravity-superagent(?:[/\\]|$)|反重力\s*superagent|open_superagent_board|ui/dist/dashboard\.html)",
    },
    {
        "slug": "local-growth-hub",
        "label": "成长中枢 (Growth Hub)",
        "status": "active",
        "description": "日常成长工作流中枢、任务队列、飞书联动与自动化编排",
        "aliases": [
            "local-growth-hub",
            "growth-hub",
            "成长中枢",
            "成长中枢(growthhub)",
        ],
        "pattern": r"(?:/local-growth-hub(?:[/\\]|$)|local-growth-hub|成长工作流中枢)",
    },
    {
        "slug": "agent-infra",
        "label": "Agent编排与工具基建",
        "status": "active",
        "description": "Agent 技能库、Tmux 多智能体编排、PPT 自动化与通用工作流基建",
        "aliases": [
            "agent-infra",
            "agent编排与工具基建",
            "agent基建",
            "tmux-orchestra",
            "agent-lab",
        ],
        "pattern": r"(?:/(?:tmux-orchestra|agent-lab)(?:[/\\]|$)|html-ppt-skill|aitp-blue-fish)",
    },
]

CANONICAL_RESEARCH_LINES: List[Dict[str, Any]] = [
    {
        "slug": "cuc-superconducting",
        "label": "超薄CuC",
        "status": "active",
        "description": "CuC-1223 超薄膜超导、厚度相图、无盖层 XRR 定厚与面内/面外各向异性",
        "aliases": [
            "cuc-superconducting",
            "超薄cuc",
            "超薄cuc超导",
            "cuc",
            "cuc1223",
            "cuc-1223",
            "cuc_1223",
        ],
        "pattern": r"(?:cuc[\s_-]*1223|cuc_rt|cuc-superconducting|超薄\s*cuc|\bm-p[12]-\d+|paper2figure|v13_manuscript|si3_eight_rt|xrr_calibration_register)",
    },
    {
        "slug": "classical-shadows",
        "label": "经典阴影",
        "status": "active",
        "description": "量子信息 · 经典阴影测量方案、置信区间紧界与 SW-SSB 识别",
        "aliases": [
            "classical-shadows",
            "经典阴影",
            "classical_shadows",
            "classical-shadow",
            "sw-ssb",
            "swssb",
        ],
        "pattern": r"(?:classical[\s_-]*shadow|经典阴影|sw[\s_-]*ssb|\bm-c1-\d+|/classical-shadows(?:[/\\]|$))",
    },
    {
        "slug": "non-abelian-anyons",
        "label": "非阿贝尔任意子",
        "status": "retained",
        "description": "非阿贝尔任意子编织、融合规则与拓扑量子计算",
        "aliases": [
            "non-abelian-anyons",
            "非阿贝尔任意子",
            "non_abelian_anyons",
            "任意子",
        ],
        "pattern": r"(?:non[\s_-]*abelian[\s_-]*anyon|非阿贝尔任意子|(?:fibonacci|ising)\s+anyon|/non-abelian-anyons(?:[/\\]|$))",
    },
    {
        "slug": "topological-order",
        "label": "拓扑序",
        "status": "retained",
        "description": "拓扑序理论与 Lean 4 形式化验证 (Toric Code / 弦网凝聚)",
        "aliases": [
            "topological-order",
            "拓扑序",
            "topological_order",
            "topological-order-lean",
        ],
        "pattern": r"(?:topological[\s_-]*order|拓扑序|toric[\s_-]*code|/topological-order-lean(?:[/\\]|$))",
    },
    {
        "slug": "superconducting-diode",
        "label": "超导二极管",
        "status": "retained",
        "description": "超导二极管效应与约瑟夫森/隧道结非互易输运",
        "aliases": [
            "superconducting-diode",
            "超导二极管",
            "superconducting_diode",
            "超导二极管/隧道结",
            "隧道结",
        ],
        "pattern": r"(?:superconducting[\s_-]*diode|超导二极管|隧道结非互易|非互易临界电流|diode\s+effect)",
    },
    {
        "slug": "sc-magnetic",
        "label": "超导磁性",
        "status": "retained",
        "description": "LSCO/LMO 异质结、铜酸盐/锰氧化物界面电荷转移与超导-磁性耦合",
        "aliases": [
            "sc-magnetic",
            "超导磁性",
            "超导磁性材料",
            "sc_magnetic",
            "lsco/lmo",
            "lsco-lmo",
        ],
        "pattern": r"(?:sc[\s_-]*magnetic|超导磁性|lsco\s*[/\\_-]\s*lmo|lsmo[\s_-]*lmo|锰氧化物界面)",
    },
    {
        "slug": "lsco-single-layer",
        "label": "LSCO单层",
        "status": "retained",
        "description": "LSCO 单层极限外延生长、XRD/RHEED 表征与超导调控",
        "aliases": [
            "lsco-single-layer",
            "lsco单层",
            "lsco_single_layer",
            "lsco",
        ],
        "pattern": r"(?:lsco[\s_-]*single[\s_-]*layer|lsco\s*单层|lsco\s+manuscript|lsco_sampling|\blsco\b)",
    },
]


def discover_research_lines(cwd_hint: Optional[str] = None) -> List[Dict[str, Any]]:
    """Return canonical + dynamically discovered AITP research lines from workspace research-knowledge/lines/."""
    discovered: List[Dict[str, Any]] = [
        {
            "slug": item["slug"],
            "label": item["label"],
            "status": item["status"],
            "description": item["description"],
        }
        for item in CANONICAL_RESEARCH_LINES
    ]
    known_slugs = {item["slug"] for item in CANONICAL_RESEARCH_LINES}
    known_labels = {item["label"].lower() for item in CANONICAL_RESEARCH_LINES}

    candidates: List[Path] = []
    if cwd_hint:
        try:
            cp = Path(_normalize_cross_os_path(cwd_hint)).resolve()
            candidates.extend([cp, *list(cp.parents)[:3]])
        except Exception:
            pass
    try:
        sp = Path(DEFAULT_SPILL_ROOT).resolve()
        candidates.extend([sp.parent, *list(sp.parents)[:3]])
    except Exception:
        pass

    seen_dirs = set()
    for base in candidates:
        lines_dir = base / "research-knowledge" / "lines"
        if not lines_dir.is_dir() or str(lines_dir) in seen_dirs:
            continue
        seen_dirs.add(str(lines_dir))
        try:
            for child in sorted(lines_dir.iterdir()):
                if not child.is_dir() or child.name.startswith("."):
                    continue
                slug = child.name.strip()
                if slug in known_slugs:
                    continue
                label = slug
                state_md = child / "STATE.md"
                if state_md.exists():
                    try:
                        first_lines = state_md.read_text(encoding="utf-8", errors="replace").splitlines()[:8]
                        for ln in first_lines:
                            m = re.match(r"^#\s+(.+?)(?:\s*[—–-]\s*STATE.*)?$", ln.strip())
                            if m:
                                cand_lbl = m.group(1).strip()
                                if cand_lbl:
                                    label = cand_lbl
                                break
                    except OSError:
                        pass
                if label.lower() not in known_labels:
                    known_slugs.add(slug)
                    known_labels.add(label.lower())
                    discovered.append(
                        {
                            "slug": slug,
                            "label": label,
                            "status": "discovered",
                            "description": f"从 research-knowledge/lines/{slug} 自动发现的研究线",
                        }
                    )
        except OSError:
            pass

    return discovered


def discover_project_tracks() -> List[Dict[str, Any]]:
    """Return built-in non-research multi-agent engineering/general project tracks."""
    return [
        {
            "slug": item["slug"],
            "label": item["label"],
            "track_kind": "project",
            "status": item["status"],
            "description": item["description"],
        }
        for item in KNOWN_PROJECT_TRACKS
    ]


def normalize_project_track(raw_proj: Optional[str]) -> str:
    """Normalize an explicit non-research project/task name; reject bare multi-line shared container names."""
    s = re.sub(r"^[🛠️🔬📂🟢❓]+\s*", "", str(raw_proj or "").strip()).strip()
    if not s:
        return ""
    low = s.lower().replace(" ", "")
    if low in SHARED_MULTI_LINE_DIRS or s.lower() in SHARED_MULTI_LINE_DIRS:
        return ""
    for item in KNOWN_PROJECT_TRACKS:
        if low == item["label"].lower().replace(" ", "") or low == item["slug"].lower():
            return item["label"]
        for al in item["aliases"]:
            if low == al.lower().replace(" ", ""):
                return item["label"]
    return s


def normalize_research_line(raw_line: Optional[str], cwd_hint: Optional[str] = None) -> str:
    """Normalize an explicit research_line or project track alias to its display name; reject bare shared repo names."""
    raw_str = str(raw_line or "").strip()
    if not raw_str:
        return ""
    s = re.sub(r"^[🛠️🔬📂🟢]+\s*", "", raw_str).strip()
    if not s:
        return ""
    low = s.lower().replace(" ", "")
    if low in SHARED_MULTI_LINE_DIRS or s.lower() in SHARED_MULTI_LINE_DIRS:
        return ""
    if raw_str in (AMBIGUOUS_RESEARCH_LINE, "ambiguous", "unknown", "pending") or s.startswith("❓"):
        return ""
    if low in ("system-test", "系统测试样例", "🧪系统测试样例", "showcase", "smoke"):
        return SYSTEM_TEST_RESEARCH_LINE
    for item in CANONICAL_RESEARCH_LINES:
        if low == item["label"].lower().replace(" ", "") or low == item["slug"].lower():
            return item["label"]
        for al in item["aliases"]:
            if low == al.lower().replace(" ", ""):
                return item["label"]
    for proj in KNOWN_PROJECT_TRACKS:
        if low == proj["label"].lower().replace(" ", "") or low == proj["slug"].lower():
            return proj["label"]
        for al in proj["aliases"]:
            if low == al.lower().replace(" ", ""):
                return proj["label"]
    for item in discover_research_lines(cwd_hint):
        if low in (item["slug"].lower().replace(" ", ""), item["label"].lower().replace(" ", "")):
            return item["label"]
    return s


def is_known_project_label(label: str) -> bool:
    low = str(label or "").strip().lower().replace(" ", "")
    for proj in KNOWN_PROJECT_TRACKS:
        if low == proj["label"].lower().replace(" ", "") or low == proj["slug"].lower():
            return True
        for al in proj["aliases"]:
            if low == al.lower().replace(" ", ""):
                return True
    return False


def _lookup_mandate_paper_research_line(mandate_id: str) -> str:
    mid = str(mandate_id or "").strip()
    if not mid or mid == "M-00":
        return ""
    try:
        mf = Path(os.environ.get("SUPERAGENT_PAPERS_PATH") or DEFAULT_PAPERS_MANIFEST_PATH)
        if not mf.exists():
            return ""
        raw = json.loads(mf.read_text(encoding="utf-8", errors="replace"))
        for p in raw.get("papers") or []:
            if not isinstance(p, dict):
                continue
            p_line = normalize_research_line(p.get("research_line"))
            if not p_line:
                pid = str(p.get("paper_id") or "").lower()
                if "cuc" in pid:
                    p_line = "超薄CuC"
            if not p_line:
                continue
            for sl in p.get("slots") or []:
                if isinstance(sl, dict) and mid in (sl.get("linked_mandates") or []):
                    return p_line
    except Exception:
        pass
    return ""


def infer_track(
    summary_or_meta: Dict[str, Any],
    spill_root: Path,
    cwd: Optional[str] = None,
) -> Tuple[str, str, bool, bool]:
    """
    Auto-identify either a canonical AITP scientific research line ('research') OR a general
    non-research multi-agent project/engineering task ('project').
    Returns (track_label, track_kind, is_ambiguous, is_explicit) where track_kind is one of:
      'research' | 'project' | 'system_test' | 'ambiguous'
    NEVER emits shared multi-line repository folder names like 'experiment-data-center' or 'Playground'.
    """
    eff_cwd = str(cwd or summary_or_meta.get("cwd") or "")
    raw_tk = str(summary_or_meta.get("track_kind") or "").strip().lower()
    raw_proj = str(summary_or_meta.get("project_name") or "").strip()
    raw_rl = str(summary_or_meta.get("research_line") or "").strip()

    # 1a) Explicit non-research project_name or track_kind='project' (or '🛠️ ...' prefix)
    if raw_proj or raw_tk == "project" or raw_rl.startswith("🛠️"):
        proj_lbl = normalize_project_track(raw_proj or raw_rl)
        if proj_lbl:
            return proj_lbl, "project", False, True

    # 1b) Explicit research_line (or known project alias passed via research_line)
    explicit = normalize_research_line(raw_rl, eff_cwd)
    if explicit:
        if explicit == SYSTEM_TEST_RESEARCH_LINE:
            return explicit, "system_test", False, True
        if raw_tk != "research" and is_known_project_label(explicit):
            return explicit, "project", False, True
        return explicit, ("project" if raw_tk == "project" else "research"), False, True

    # 2) Non-research system showcase / smoke test fixtures
    spill_str = str(spill_root).replace("\\", "/")
    if re.search(r"superagent-(?:showcase|smoke)|/(?:showcase|smoke)-", spill_str, flags=re.IGNORECASE):
        return SYSTEM_TEST_RESEARCH_LINE, "system_test", False, False

    # 3) Check if Mandate is explicitly bound in papers_manifest.json
    mid = str(summary_or_meta.get("mandate_id") or summary_or_meta.get("id") or "")
    paper_line = _lookup_mandate_paper_research_line(mid)
    if paper_line:
        return paper_line, "research", False, False

    # 4) Semantic + path matching against canonical & discovered AITP research lines, then known engineering projects
    parts: List[str] = [
        mid,
        str(summary_or_meta.get("id") or summary_or_meta.get("ticket_id") or ""),
        str(summary_or_meta.get("mandate_summary") or ""),
        str(summary_or_meta.get("task_preview") or ""),
        str(summary_or_meta.get("live_action") or ""),
        str(summary_or_meta.get("proposed_implication") or ""),
        str(summary_or_meta.get("response") or summary_or_meta.get("response_preview") or "")[:900],
        eff_cwd,
        spill_str,
    ]
    for list_key in ("changed_files", "target_files", "allowed_paths"):
        vals = summary_or_meta.get(list_key)
        if isinstance(vals, list):
            parts.extend(str(v) for v in vals[:16])
    corpus = "\n".join(p for p in parts if p)

    for item in CANONICAL_RESEARCH_LINES:
        if re.search(item["pattern"], corpus, flags=re.IGNORECASE):
            return item["label"], "research", False, False

    if re.search(r"\bcuc\b", corpus, flags=re.IGNORECASE):
        return "超薄CuC", "research", False, False

    for extra in discover_research_lines(eff_cwd):
        if extra["status"] == "discovered":
            esc_slug = re.escape(extra["slug"])
            esc_lbl = re.escape(extra["label"])
            if re.search(rf"(?:{esc_slug}|{esc_lbl})", corpus, flags=re.IGNORECASE):
                return extra["label"], "research", False, False

    for proj in KNOWN_PROJECT_TRACKS:
        if re.search(proj["pattern"], corpus, flags=re.IGNORECASE):
            return proj["label"], "project", False, False

    # 5) Standalone external software project directory vs shared multi-line workspace
    cwd_orig_name = ""
    cwd_name = ""
    has_research_backbone = False
    if eff_cwd:
        try:
            cp = Path(_normalize_cross_os_path(eff_cwd))
            cwd_orig_name = cp.name.strip()
            cwd_name = cwd_orig_name.lower()
            has_research_backbone = (cp / "research.md").exists() or (cp / "knowledge" / "STATE.md").exists()
        except Exception:
            cwd_name = ""

    # Dedicated standalone software repo/folder (not a shared multi-line workspace and not a bare tmpXXXX dir)
    if (
        cwd_orig_name
        and cwd_name not in SHARED_MULTI_LINE_DIRS
        and not cwd_name.startswith("tmp")
        and not has_research_backbone
    ):
        return cwd_orig_name, "project", False, False

    spill_parent_name = spill_root.parent.name.strip()
    if (
        spill_root.name == "superagent-runs"
        or cwd_name in SHARED_MULTI_LINE_DIRS
        or spill_parent_name.lower() in SHARED_MULTI_LINE_DIRS
    ):
        return AMBIGUOUS_RESEARCH_LINE, "ambiguous", True, False

    # Isolated external single-topic spill directory (e.g. unit test / standalone external folder)
    if spill_root.name == "runs" and spill_parent_name:
        tk = "research" if (has_research_backbone or spill_parent_name.lower().startswith("tmp")) else "project"
        return spill_parent_name, tk, False, False
    return (spill_root.name or AMBIGUOUS_RESEARCH_LINE), "research", False, False


def infer_research_line(
    summary_or_meta: Dict[str, Any],
    spill_root: Path,
    cwd: Optional[str] = None,
) -> Tuple[str, bool, bool]:
    """Backward-compatible wrapper returning (track_label, is_ambiguous, is_explicit)."""
    lbl, _tk, ambig, exp = infer_track(summary_or_meta, spill_root, cwd=cwd)
    return lbl, ambig, exp


def set_mandate_research_line(
    *,
    mandate_id: str,
    research_line: str,
    track_kind: Optional[str] = None,
    spill_root: Optional[str] = None,
) -> Dict[str, Any]:
    """Assign or override the canonical research line OR non-research project track for all steps under a Mandate."""
    mid = str(mandate_id or "").strip()
    if not mid:
        raise ValueError("mandate_id is required.")
    raw_str = str(research_line or "").strip()
    req_tk = str(track_kind or "").strip().lower()
    if req_tk == "project" or raw_str.startswith("🛠️"):
        norm_line = normalize_project_track(raw_str)
        resolved_tk = "project"
    else:
        norm_line = normalize_research_line(raw_str)
        if norm_line == SYSTEM_TEST_RESEARCH_LINE:
            resolved_tk = "system_test"
        elif is_known_project_label(norm_line):
            resolved_tk = "project"
        else:
            resolved_tk = "research"

    if not norm_line:
        raise ValueError(
            f"Invalid research_line / project_name '{research_line}'. Shared multi-line folder names like 'experiment-data-center' cannot be used directly."
        )

    roots = list_registered_roots(
        include_root=spill_root if (spill_root and spill_root != "ALL") else None
    )
    target_paths = (
        [Path(r["path"]) for r in roots if Path(r["path"]).exists()]
        if (not spill_root or spill_root == "ALL")
        else [Path(spill_root).resolve()]
    )

    updated_files: List[str] = []
    for tp in target_paths:
        if not tp.exists():
            continue
        for child in sorted(tp.iterdir()):
            if not child.is_dir() or child.name.startswith("."):
                continue
            sf = child / "summary.json"
            if not sf.exists():
                continue
            try:
                sd = json.loads(sf.read_text(encoding="utf-8"))
                if sd.get("mandate_id") == mid or child.name == mid:
                    sd["research_line"] = norm_line
                    sd["project_name"] = norm_line if resolved_tk == "project" else ""
                    sd["track_kind"] = resolved_tk
                    sd["resolved_research_line"] = norm_line
                    sd["research_line_ambiguous"] = False
                    _write_json_atomic(sf, sd)
                    updated_files.append(str(sf))
            except Exception:
                pass
        act_dir = tp / ".active"
        if act_dir.is_dir():
            for af in sorted(act_dir.glob("*.json")):
                try:
                    ad = json.loads(af.read_text(encoding="utf-8"))
                    if ad.get("mandate_id") == mid or ad.get("id") == mid:
                        ad["research_line"] = norm_line
                        ad["project_name"] = norm_line if resolved_tk == "project" else ""
                        ad["track_kind"] = resolved_tk
                        _write_json_atomic(af, ad)
                except Exception:
                    pass

    return {
        "mandate_id": mid,
        "research_line": norm_line,
        "track_kind": resolved_tk,
        "updated_count": len(updated_files),
        "updated_files": updated_files,
    }


def _infer_root_label(root: Path) -> str:
    if root.name in ("runs", "superagent-runs") and root.parent.name:
        if root.name == "superagent-runs":
            return "workspace / superagent-runs"
        return f"{root.parent.name} / {root.name}"
    return root.name or str(root)


def _infer_topic_label(spill_root: Path, cwd: Optional[str] = None, meta: Optional[Dict[str, Any]] = None) -> str:
    """Derive canonical AITP research-line label without ever mislabeling shared multi-line repos."""
    line, _ambig, _exp = infer_research_line(meta or {}, spill_root, cwd=cwd)
    return line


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


def _active_marker_path(spill_root: Path, run_id: str) -> Path:
    active_dir = spill_root / ".active"
    active_dir.mkdir(parents=True, exist_ok=True)
    safe_id = re.sub(r"[^a-zA-Z0-9._-]+", "_", run_id)
    return active_dir / f"{safe_id}.json"


def _write_json_atomic(target: Path, payload: Dict[str, Any]) -> None:
    try:
        tmp = target.with_suffix(f".{os.getpid()}.tmp")
        tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(target)
    except OSError:
        pass


def _start_active_run(
    spill_root: Path,
    run_id: str,
    meta: Dict[str, Any],
    *,
    track_pid: bool = True,
) -> Path:
    marker = _active_marker_path(spill_root, run_id)
    now = utc_now()
    payload = {
        "id": run_id,
        "started_at": now,
        "heartbeat_at": now,
        "pid": os.getpid() if track_pid else None,
        "event_count": 0,
        "live_action": meta.get("live_action") or "Initializing worker...",
        "recent_actions": [meta.get("live_action") or "Initializing worker..."],
        **meta,
    }
    _write_json_atomic(marker, payload)
    register_spill_root(spill_root)
    return marker


def _update_active_run(
    marker: Optional[Path],
    *,
    live_action: Optional[str] = None,
    event_count: Optional[int] = None,
    thread_id: Optional[str] = None,
    extra: Optional[Dict[str, Any]] = None,
) -> None:
    if marker is None or not marker.exists():
        return
    try:
        payload = json.loads(marker.read_text(encoding="utf-8"))
    except Exception:
        return
    payload["heartbeat_at"] = utc_now()
    if live_action:
        payload["live_action"] = live_action
        recent = list(payload.get("recent_actions") or [])
        if not recent or recent[-1] != live_action:
            recent.append(live_action)
        payload["recent_actions"] = recent[-8:]
    if event_count is not None:
        payload["event_count"] = event_count
    if thread_id:
        payload["thread_id"] = thread_id
    if extra:
        payload.update(extra)
    _write_json_atomic(marker, payload)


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
    now_epoch = time.time()
    active: List[Dict[str, Any]] = []
    for p in sorted(active_dir.glob("*.json")):
        if p.name.endswith(".tmp"):
            continue
        try:
            rec = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        pid = rec.get("pid")
        if isinstance(pid, int) and pid > 0:
            try:
                os.kill(pid, 0)
            except ProcessLookupError:
                try:
                    p.unlink(missing_ok=True)
                except OSError:
                    pass
                continue
            except PermissionError:
                pass
        else:
            # Non-PID Gemini step markers expire automatically after 30 minutes if left open
            hb = _parse_iso_epoch(str(rec.get("heartbeat_at") or rec.get("started_at") or ""))
            if hb and (now_epoch - hb) > 1800:
                try:
                    p.unlink(missing_ok=True)
                except OSError:
                    pass
                continue
        started_ep = _parse_iso_epoch(str(rec.get("started_at") or ""))
        rec["elapsed_seconds"] = round(max(0.0, now_epoch - started_ep), 1) if started_ep else 0.0
        rec["spill_root"] = str(spill_root)
        rec["topic_label"] = _infer_topic_label(spill_root, str(rec.get("cwd") or ""), meta=rec)
        active.append(rec)
    return active


def _summarize_codex_live_event(ev: Dict[str, Any]) -> Tuple[Optional[str], Optional[str]]:
    """Return (live_action_description, thread_id_if_found) from a Codex JSONL event."""
    ev_type = str(ev.get("type") or "")
    tid: Optional[str] = None
    if ev_type == "thread.started":
        tid = ev.get("thread_id") or ev.get("threadId")
        return f"Session initialized ({str(tid)[:12]}…)", tid
    if ev_type == "turn.started":
        return "Analyzing context & planning turn...", None
    if ev_type in ("item.started", "item.updated", "item.completed"):
        item = ev.get("item") or {}
        itype = str(item.get("type") or "")
        verb = "Finished" if ev_type == "item.completed" else "Running"
        if itype == "reasoning":
            txt = str(item.get("text") or "").strip().splitlines()
            first = txt[0][:90] if txt else "deep reasoning"
            return f"Reasoning: {first}", None
        if itype in ("command_execution", "local_shell_call"):
            cmd = str(item.get("command") or item.get("action") or "").strip()
            cmd_one = " ".join(cmd.split())[:110]
            rc = item.get("exit_code")
            suffix = f" (exit {rc})" if (ev_type == "item.completed" and rc is not None) else ""
            return f"{verb} shell: $ {cmd_one}{suffix}", None
        if itype in ("file_change", "patch_apply"):
            changes = item.get("changes") or []
            if isinstance(changes, list) and changes:
                paths = [str(c.get("path") or "") for c in changes[:3] if isinstance(c, dict)]
                return f"{verb} file edit: {', '.join(paths)}", None
            return f"{verb} workspace file edit", None
        if itype == "mcp_tool_call":
            tname = item.get("tool") or item.get("name") or "mcp_tool"
            return f"{verb} MCP tool: {tname}", None
        if itype in ("agent_message", "message"):
            txt = str(item.get("text") or "").strip()
            preview = " ".join(txt.split())[:95]
            return f"Drafted response: {preview}", None
    if ev_type == "turn.completed":
        return "Turn completed; finalizing artifacts...", None
    return None, None


def _run_streaming_codex(
    *,
    cmd: List[str],
    prompt_text: str,
    cwd: Path,
    events_path: Path,
    stderr_path: Path,
    marker: Optional[Path],
    timeout_seconds: int,
) -> Tuple[int, bool, str, str]:
    """
    Execute Codex CLI while streaming JSONL stdout line-by-line to disk and updating
    the live `.active/<id>.json` telemetry marker in real time.
    """
    proc = subprocess.Popen(
        cmd,
        cwd=str(cwd),
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        bufsize=1,
        env=_clean_env(),
    )

    stdout_lines: List[str] = []
    stderr_chunks: List[str] = []

    def _feed_stdin() -> None:
        try:
            if proc.stdin:
                proc.stdin.write(prompt_text)
                proc.stdin.close()
        except Exception:
            pass

    def _drain_stderr() -> None:
        try:
            if proc.stderr:
                with stderr_path.open("w", encoding="utf-8") as ef:
                    for line in proc.stderr:
                        stderr_chunks.append(line)
                        ef.write(line)
                        ef.flush()
        except Exception:
            pass

    def _drain_stdout() -> None:
        ev_count = 0
        last_hb = 0.0
        try:
            if proc.stdout:
                with events_path.open("w", encoding="utf-8") as out_f:
                    for line in proc.stdout:
                        stdout_lines.append(line)
                        out_f.write(line)
                        out_f.flush()
                        s = line.strip()
                        if s.startswith("{"):
                            try:
                                ev = json.loads(s)
                            except json.JSONDecodeError:
                                continue
                            ev_count += 1
                            action, tid = _summarize_codex_live_event(ev)
                            now_m = time.monotonic()
                            if action or tid or (now_m - last_hb > 1.0):
                                _update_active_run(
                                    marker,
                                    live_action=action,
                                    event_count=ev_count,
                                    thread_id=tid,
                                )
                                last_hb = now_m
        except Exception:
            pass

    t_in = threading.Thread(target=_feed_stdin, daemon=True)
    t_err = threading.Thread(target=_drain_stderr, daemon=True)
    t_out = threading.Thread(target=_drain_stdout, daemon=True)
    t_in.start()
    t_err.start()
    t_out.start()

    timed_out = False
    try:
        exit_code = proc.wait(timeout=timeout_seconds)
    except subprocess.TimeoutExpired:
        timed_out = True
        exit_code = 124
        proc.kill()
        proc.wait(timeout=5)
        stderr_chunks.append(f"\n[superagent] Timed out after {timeout_seconds}s\n")

    t_out.join(timeout=3)
    t_err.join(timeout=3)

    stderr_full = "".join(stderr_chunks)
    if not stderr_full.strip() and stderr_path.exists():
        try:
            stderr_path.unlink(missing_ok=True)
        except OSError:
            pass
    elif timed_out:
        stderr_path.write_text(stderr_full, encoding="utf-8")

    return exit_code, timed_out, "".join(stdout_lines), stderr_full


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
    parent_ids: Optional[List[str]] = None,
    worker_role: str = "Router (Gemini)",
    worker_model: str = DEFAULT_GEMINI_MODEL,
    reasoning_effort: Optional[str] = None,
    status: str = "done",
    summary_text: str,
    cwd: Optional[str] = None,
    artifacts: Optional[List[str]] = None,
    aitp_skills: Optional[List[str]] = None,
    aitp_phase: Optional[str] = None,
    proposed_implication: Optional[str] = None,
    loop_mode: Optional[str] = None,
    research_line: Optional[str] = None,
    project_name: Optional[str] = None,
    track_kind: Optional[str] = None,
    human_goal: Optional[str] = None,
    human_outcome: Optional[str] = None,
    spill_root: str = DEFAULT_SPILL_ROOT,
) -> Dict[str, Any]:
    allowed_kinds = ("mandate", "gemini_ticket", "integration", "note")
    if kind not in allowed_kinds:
        raise ValueError(f"Unsupported step kind '{kind}'; must be one of {allowed_kinds}.")
    allowed_modes = (None, "", "auto", "explore", "quick_code", "milestone")
    if loop_mode not in allowed_modes:
        raise ValueError(f"Unsupported loop_mode '{loop_mode}'; must be auto, explore, quick_code, or milestone.")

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

    resolved_cwd = str(Path(cwd).resolve()) if cwd else str(Path.cwd())
    artifact_list = list(artifacts or [])
    eff_model = DEFAULT_GEMINI_MODEL if worker_model in ("", "gemini", "Gemini") else worker_model
    eff_effort = reasoning_effort or DEFAULT_GEMINI_EFFORT
    norm_proj = normalize_project_track(project_name) if project_name else ""
    norm_explicit_line = norm_proj or normalize_research_line(research_line, resolved_cwd)
    resolved_line, resolved_tk, line_ambiguous, _ = infer_track(
        {
            "id": sid,
            "mandate_id": mandate_id,
            "mandate_summary": mandate_summary or (summary_text[:180] if kind == "mandate" else ""),
            "research_line": norm_explicit_line,
            "project_name": norm_proj,
            "track_kind": track_kind or ("project" if norm_proj else ""),
            "changed_files": artifact_list,
            "proposed_implication": proposed_implication or "",
            "response": summary_text.strip(),
            "cwd": resolved_cwd,
        },
        spill_root_path,
        cwd=resolved_cwd,
    )
    skills_used, phase_used = _infer_aitp_metadata(kind, aitp_skills, aitp_phase, track_kind=resolved_tk)

    # Manage live active state when Gemini reports status="active" vs completion
    marker_path = _active_marker_path(spill_root_path, sid)
    if status == "active":
        _start_active_run(
            spill_root_path,
            sid,
            {
                "kind": kind,
                "mandate_id": mandate_id,
                "research_line": norm_explicit_line or ("" if line_ambiguous else resolved_line),
                "project_name": norm_proj or (resolved_line if resolved_tk == "project" else ""),
                "track_kind": resolved_tk,
                "worker_role": worker_role,
                "worker_model": eff_model,
                "reasoning_effort": eff_effort,
                "cwd": resolved_cwd,
                "aitp_skills": skills_used,
                "aitp_phase": phase_used,
                "live_action": summary_text.strip()[:160],
                "task_preview": summary_text.strip()[:220],
            },
            track_pid=False,
        )
    else:
        _finish_active_run(marker_path)

    now = utc_now()
    resp_path = run_dir / "response.md"
    resp_path.write_text(summary_text.strip() + "\n", encoding="utf-8")

    record_summary: Dict[str, Any] = {
        "kind": kind,
        "id": sid,
        "ticket_id": sid,
        "mandate_id": mandate_id,
        "mandate_summary": mandate_summary or (summary_text[:180] if kind == "mandate" else ""),
        "research_line": norm_explicit_line or ("" if line_ambiguous else resolved_line),
        "project_name": norm_proj or (resolved_line if resolved_tk == "project" else ""),
        "track_kind": resolved_tk,
        "resolved_research_line": resolved_line,
        "research_line_ambiguous": line_ambiguous,
        "parent_ticket_id": parent_ticket_id or ((parent_ids or [None])[0]),
        "parent_ids": list(parent_ids or ([parent_ticket_id] if parent_ticket_id else [])),
        "worker_role": worker_role,
        "worker_model": eff_model,
        "reasoning_effort": eff_effort,
        "status": status,
        "cwd": resolved_cwd,
        "aitp_skills": skills_used,
        "aitp_phase": phase_used,
        "exit_code": 0 if status in ("done", "active") else 1,
        "started_at": now,
        "finished_at": "" if status == "active" else now,
        "duration_seconds": 0.0,
        "changed_files": artifact_list,
        "authority_violations": {"forbidden_hits": [], "out_of_scope_hits": []},
        "proposed_implication": proposed_implication or "",
        "loop_mode": loop_mode or "",
        "human_goal": (human_goal or "").strip(),
        "human_outcome": (human_outcome or "").strip(),
        "spill_dir": str(run_dir),
        "response_path": str(resp_path),
        "response": summary_text.strip(),
    }
    (run_dir / "summary.json").write_text(
        json.dumps(record_summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    if status != "active":
        _append_recall(
            spill_root_path,
            {
                "ts": now,
                "id": sid,
                "kind": kind,
                "mandate_id": mandate_id,
                "mandate_summary": record_summary["mandate_summary"],
                "research_line": record_summary["research_line"],
                "parent_ticket_id": record_summary["parent_ticket_id"],
                "parent_ids": record_summary["parent_ids"],
                "worker_role": worker_role,
                "worker_model": eff_model,
                "reasoning_effort": eff_effort,
                "status": status,
                "aitp_skills": skills_used,
                "aitp_phase": phase_used,
                "exit_code": record_summary["exit_code"],
                "changed_files": artifact_list,
                "loop_mode": loop_mode or "",
                "authority_ok": True,
                "spill_dir": str(run_dir),
                "response_path": str(resp_path),
            },
        )
    if line_ambiguous:
        avail_lines = [item["label"] for item in discover_research_lines(resolved_cwd)]
        avail_projs = [item["label"] for item in discover_project_tracks()]
        record_summary["available_research_lines"] = avail_lines
        record_summary["available_project_tracks"] = avail_projs
        record_summary["action_required"] = (
            f"当前位于多课题共用目录，未能自动唯一定位归属。若为科研任务，请向用户确认所属研究线（{' / '.join(avail_lines)}）；"
            f"若为非科研多Agent工程/通用任务，请传入 track_kind='project' 与 project_name（如 {' / '.join(avail_projs)} 或具体工程名）更新本 Mandate。"
        )
    return record_summary


def codex_dispatch(
    *,
    task: str,
    cwd: str,
    mandate_id: str = "M-00",
    mandate_summary: str = "Ad-hoc bounded task",
    parent_ticket_id: Optional[str] = None,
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
    aitp_skills: Optional[List[str]] = None,
    aitp_phase: Optional[str] = None,
    output_schema: Optional[Dict[str, Any]] = None,
    worktree: bool = False,
    ephemeral: bool = False,
    timeout_seconds: int = 600,
    research_line: Optional[str] = None,
    project_name: Optional[str] = None,
    track_kind: Optional[str] = None,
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

    norm_proj = normalize_project_track(project_name) if project_name else ""
    norm_explicit_line = norm_proj or normalize_research_line(research_line, str(cwd_path))
    _disp_lbl, disp_tk, _, _ = infer_track(
        {
            "mandate_id": mandate_id,
            "mandate_summary": mandate_summary,
            "research_line": norm_explicit_line,
            "project_name": norm_proj,
            "track_kind": track_kind or ("project" if norm_proj else ""),
            "task_preview": task[:220],
            "cwd": str(cwd_path),
        },
        spill_root_path,
        cwd=str(cwd_path),
    )
    skills_used, phase_used = _infer_aitp_metadata(active_kind, aitp_skills, aitp_phase, track_kind=disp_tk)
    codex_src = inspect_codex_source()
    eff_model = model or codex_src["default_model"]
    eff_effort = reasoning_effort or ("high" if active_kind == "blind_review" else codex_src["default_reasoning_effort"])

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
    marker = _start_active_run(
        spill_root_path,
        tid,
        {
            "kind": active_kind,
            "mandate_id": mandate_id,
            "research_line": norm_explicit_line,
            "project_name": norm_proj,
            "track_kind": disp_tk,
            "parent_ticket_id": parent_ticket_id,
            "worker_role": worker_role,
            "worker_model": eff_model,
            "reasoning_effort": eff_effort,
            "sandbox": sandbox,
            "allowed_paths": allowed_paths or [],
            "aitp_skills": skills_used,
            "aitp_phase": phase_used,
            "cwd": str(cwd_path),
            "live_action": "Spawning Codex CLI process...",
            "task_preview": task.strip()[:220],
        },
    )
    try:
        exit_code, timed_out, stdout, _stderr = _run_streaming_codex(
            cmd=cmd,
            prompt_text=prompt_text,
            cwd=cwd_path,
            events_path=run_dir / "events.jsonl",
            stderr_path=run_dir / "stderr.log",
            marker=marker,
            timeout_seconds=timeout_seconds,
        )
    finally:
        _finish_active_run(marker)

    duration_s = round(time.monotonic() - t0, 2)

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
        "research_line": norm_explicit_line,
        "project_name": norm_proj,
        "track_kind": disp_tk,
        "parent_ticket_id": parent_ticket_id,
        "worker_role": worker_role,
        "worker_model": eff_model,
        "reasoning_effort": eff_effort,
        "sandbox": sandbox,
        "allowed_paths": allowed_paths or [],
        "aitp_skills": skills_used,
        "aitp_phase": phase_used,
        "model": eff_model,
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
                "research_line": norm_explicit_line,
                "parent_ticket_id": parent_ticket_id,
                "thread_id": parsed["thread_id"],
                "worker_role": worker_role,
                "worker_model": summary["worker_model"],
                "reasoning_effort": summary["reasoning_effort"],
                "sandbox": sandbox,
                "allowed_paths": allowed_paths or [],
                "aitp_skills": skills_used,
                "aitp_phase": phase_used,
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
    aitp_skills: Optional[List[str]] = None,
    aitp_phase: Optional[str] = None,
    output_schema: Optional[Dict[str, Any]] = None,
    timeout_seconds: int = 600,
    research_line: Optional[str] = None,
    project_name: Optional[str] = None,
    track_kind: Optional[str] = None,
    spill_root: str = DEFAULT_SPILL_ROOT,
    codex_bin: str = DEFAULT_CODEX_BIN,
) -> Dict[str, Any]:
    cwd_path = Path(cwd).resolve()
    norm_proj = normalize_project_track(project_name) if project_name else ""
    norm_explicit_line = norm_proj or normalize_research_line(research_line, str(cwd_path))
    tid = ticket_id or make_run_id("T-REPLY")
    spill_root_path = Path(spill_root).resolve()
    run_dir = spill_root_path / tid
    run_dir.mkdir(parents=True, exist_ok=True)

    _rep_lbl, rep_tk, _, _ = infer_track(
        {"mandate_id": mandate_id, "research_line": norm_explicit_line, "project_name": norm_proj, "track_kind": track_kind or "", "cwd": str(cwd_path)},
        spill_root_path,
        cwd=str(cwd_path),
    )
    skills_used, phase_used = _infer_aitp_metadata("ticket_reply", aitp_skills, aitp_phase, track_kind=rep_tk)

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

    codex_src = inspect_codex_source()
    eff_rep_model = model or codex_src["default_model"]
    eff_rep_effort = codex_src["default_reasoning_effort"]
    started_at = utc_now()
    t0 = time.monotonic()
    marker = _start_active_run(
        spill_root_path,
        tid,
        {
            "kind": "ticket_reply",
            "mandate_id": mandate_id,
            "research_line": norm_explicit_line,
            "worker_role": "Codex Worker (Repair/Reply)",
            "worker_model": eff_rep_model,
            "reasoning_effort": eff_rep_effort,
            "aitp_skills": skills_used,
            "aitp_phase": phase_used,
            "cwd": str(cwd_path),
            "live_action": f"Resuming Codex thread {thread_id[:12]}…",
            "task_preview": message.strip()[:220],
        },
    )
    try:
        exit_code, timed_out, stdout, _stderr = _run_streaming_codex(
            cmd=cmd,
            prompt_text=message,
            cwd=cwd_path,
            events_path=run_dir / "events.jsonl",
            stderr_path=run_dir / "stderr.log",
            marker=marker,
            timeout_seconds=timeout_seconds,
        )
    finally:
        _finish_active_run(marker)

    duration_s = round(time.monotonic() - t0, 2)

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
        "research_line": norm_explicit_line,
        "project_name": norm_proj,
        "track_kind": rep_tk,
        "parent_ticket_id": parent_ticket_id,
        "worker_role": "Codex Worker (Reply)",
        "worker_model": eff_rep_model,
        "reasoning_effort": eff_rep_effort,
        "aitp_skills": skills_used,
        "aitp_phase": phase_used,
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
            "reasoning_effort": summary["reasoning_effort"],
            "aitp_skills": skills_used,
            "aitp_phase": phase_used,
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
    aitp_skills: Optional[List[str]] = None,
    model: Optional[str] = None,
    reasoning_effort: Optional[str] = "high",
    timeout_seconds: int = 600,
    research_line: Optional[str] = None,
    project_name: Optional[str] = None,
    track_kind: Optional[str] = None,
    spill_root: str = DEFAULT_SPILL_ROOT,
    codex_bin: str = DEFAULT_CODEX_BIN,
) -> Dict[str, Any]:
    vid = review_id or make_run_id("V")
    _rev_lbl, rev_tk, _, _ = infer_track(
        {
            "mandate_id": mandate_id,
            "research_line": research_line or "",
            "project_name": project_name or "",
            "track_kind": track_kind or "",
            "target_files": target_files,
            "cwd": cwd,
        },
        Path(spill_root).resolve(),
        cwd=cwd,
    )
    skills_used, phase_used = _infer_aitp_metadata("blind_review", aitp_skills, "verify", track_kind=rev_tk)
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
        aitp_skills=skills_used,
        aitp_phase=phase_used,
        output_schema=BLIND_REVIEW_SCHEMA,
        ephemeral=True,
        timeout_seconds=timeout_seconds,
        research_line=research_line,
        project_name=project_name,
        track_kind=track_kind,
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
    result["aitp_skills"] = skills_used
    result["aitp_phase"] = phase_used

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
            "worker_model": result.get("worker_model"),
            "reasoning_effort": result.get("reasoning_effort", reasoning_effort or "high"),
            "aitp_skills": skills_used,
            "aitp_phase": phase_used,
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
    aitp_skills: Optional[List[str]] = None,
    research_line: Optional[str] = None,
    project_name: Optional[str] = None,
    track_kind: Optional[str] = None,
    spill_root: str = DEFAULT_SPILL_ROOT,
) -> Dict[str, Any]:
    gid = gate_id or make_run_id("FP")
    cwd_path = Path(cwd).resolve()
    norm_proj = normalize_project_track(project_name) if project_name else ""
    norm_explicit_line = norm_proj or normalize_research_line(research_line, str(cwd_path))
    spill_root_path = Path(spill_root).resolve()
    run_dir = spill_root_path / gid
    run_dir.mkdir(parents=True, exist_ok=True)

    _fp_lbl, fp_tk, _, _ = infer_track(
        {"mandate_id": mandate_id, "research_line": norm_explicit_line, "project_name": norm_proj, "track_kind": track_kind or "", "cwd": str(cwd_path)},
        spill_root_path,
        cwd=str(cwd_path),
    )
    skills_used, phase_used = _infer_aitp_metadata("fast_path_gate", aitp_skills, "verify", track_kind=fp_tk)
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
            "research_line": norm_explicit_line,
            "parent_ticket_id": parent_ticket_id,
            "worker_role": "Fast Path Gate (Zero-LLM)",
            "worker_model": "0-LLM (bash/python)",
            "reasoning_effort": "deterministic",
            "aitp_skills": skills_used,
            "aitp_phase": phase_used,
            "cwd": str(cwd_path),
            "live_action": f"Starting {len(checks)} deterministic check(s)...",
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

            _update_active_run(
                marker,
                live_action=f"[{idx}/{len(checks)}] Running {name}: $ {cmd_str[:90]}",
                event_count=idx,
            )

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
        "research_line": norm_explicit_line,
        "project_name": norm_proj,
        "track_kind": fp_tk,
        "parent_ticket_id": parent_ticket_id,
        "worker_role": "Fast Path Gate (Zero-LLM)",
        "worker_model": "0-LLM (bash/python)",
        "reasoning_effort": "deterministic",
        "aitp_skills": skills_used,
        "aitp_phase": phase_used,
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
            "worker_model": "0-LLM (bash/python)",
            "reasoning_effort": "deterministic",
            "aitp_skills": skills_used,
            "aitp_phase": phase_used,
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
# Unified Dashboard Aggregator: Live Status + Division Matrix + AITP Monitor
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
    if node.get("is_active") or node.get("status") == "active":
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
        if st == "done":
            return "pass"
        if st == "active":
            return "working"
        if st == "needs_human":
            return "pass_with_caveats"
        return "fail"
    auth = node.get("authority_violations") or {}
    if auth.get("forbidden_hits"):
        return "authority_alert"
    return "pass" if node.get("exit_code", 0) == 0 else "fail"


def _relativize_text_paths(text: str, cwd: str = "") -> str:
    out = str(text or "")
    if cwd:
        cwd_clean = cwd.rstrip("/") + "/"
        out = out.replace(cwd_clean, "")
    home_str = str(Path.home()).rstrip("/")
    if home_str:
        # Strip noisy leading workspace prefix in display strings while keeping relative subpath
        out = re.sub(
            re.escape(home_str) + r"/(?:Playground/)?(?:agent-workspace/codex-superagent/[^/\s]+/)?",
            "",
            out,
        )
    return out


def _strip_internal_agent_jargon(text: str, cwd: str = "") -> str:
    """Remove agent-internal bracket tags, SVG/DOM/XML patch IDs, and long sync-disk paths."""
    s = _relativize_text_paths(str(text or ""), cwd)
    if not s:
        return ""
    # Strip leading [超薄CuC · quick_code] / [超薄CuC · gemini-4-neon (high)] / [M-P1-18] tags
    s = re.sub(r"^\s*\[[^\]\n]{2,48}\]\s*", "", s)
    # Collapse long /mnt/<drive>/.../filename.ext paths to clean basename
    s = re.sub(r"/mnt/[a-zA-Z]/[^\s,;)）]+/([A-Za-z0-9_.\u4e00-\u9fa5-]+\.[A-Za-z0-9]{2,5})", r"\1", s)
    # Remove internal SVG/DOM element ID lists like (c-patch_5, c-patch_10, c-patch_14) or (b-guide_3, b-guide_1...)
    s = re.sub(r"\(\s*(?:[a-z]-?(?:patch|guide|art|node|layer|path|clip)_[A-Za-z0-9_,\s-]+)\)", "", s, flags=re.I)
    s = re.sub(r"\boutside\s+art-[a-z0-9_-]+(?:\s+at\s+\d+\s*dpi)?", "其余区域", s, flags=re.I)
    # Friendly phrasing for common English agent log patterns so historical & mixed logs read naturally in Chinese
    en_zh_phrases = [
        (r"^Remove(?:d)?\s+the\s+three\s+internal\s+horizontal\s+(?:straight|divider)\s+lines\s*", "去掉内部三条水平分割线 "),
        (r"^Remove(?:d)?\s+", "移除 "),
        (r"^Fine-tune(?:d)?\s+", "微调 "),
        (r"^Center(?:ed)?\s+", "居中对齐 "),
        (r"^Double(?:d)?\s+stroke-width\s*(?:\([^)]*\))?\s*of\s+", "加粗 "),
        (r"^Diagnose\s+why\s+", "排查原因：为何 "),
        (r"^Analyze\s+the\s+apparent\s+", "分析 "),
        (r"^Analyze\s+", "分析 "),
        (r"^Drop\s+unreliable\s+", "剔除不可靠的 "),
        (r"^Replace(?:d)?\s+", "替换 "),
        (r"^Update(?:d)?\s+", "更新 "),
        (r"^Embed(?:ded)?\s+new\s+", "嵌入新版 "),
        (r"^Produce\s+(?:publication-grade\s+)?(?:revised\s+)?", "绘制生成 "),
        (r"^Conduct\s+an\s+independent\s+zero-history\s+referee\s+audit\s+of\s+", "独立审稿核查 "),
        (r"^Audit\s+the\s+", "独立核查 "),
        (r"^Independently\s+verify\s+all\s+(\d+)\s+components\s+of\s+", r"独立验算全部 \1 个推导模块："),
        (r"^Completed\s+(.+?)\s+integration\b", r"已完成 \1 全部图文总装合稿"),
        (r"^Synced\s+(v\d+)\s+DOCX,\s*vector\s+PDF\s+preview,\s*and\s+engineering\s+archive\.?$", r"已同步生成 \1 Word 主稿、矢量 PDF 预览与工程归档"),
        (r"Verified\s+0\s+pixel\s+diff\s*(?:其余区域)?\s*(?:at\s+\d+\s*dpi)?\s*and\s+synced\s+(v\d+)\s+DOCX,\s*vector\s+PDF\s+preview,\s*and\s+engineering\s+archive\.?", r"其余面板零像素变动，已同步生成 \1 主稿与 PDF 预览"),
        (r"^Built\s+revised\s+(.+?)\s+as\s+SVG,\s*PDF,\s*and\s*\d+\s*dpi\s*PNG\.?$", r"已重新绘制 \1（输出矢量 PDF/SVG 与高清 PNG）"),
        (r"^Built\s+(CuC1223_Manuscript_Revised_v\d+)\.\{?docx,pdf\}?\s*", r"已生成 \1 主稿与 PDF 预览 "),
        (r"\bpeak-position\s+(?:dashed\s+)?guides\b", "衍射峰位蓝色虚线指示线"),
        (r"\bseparating\s+the\s+4\s+XRR\s+panels\s+in\s+Fig\.\s*1d\b", "（Fig. 1d 四个 XRR 子图之间）"),
    ]
    for pat, rep in en_zh_phrases:
        s = re.sub(pat, rep, s, flags=re.I)
    return s.strip()


def _split_top_level_colon(s: str, max_pos: int = 85) -> Optional[Tuple[str, str]]:
    """Split on the first top-level ':' or '：' NOT inside parentheses and NOT part of a timestamp/ratio (06:58)."""
    depth = 0
    limit = min(len(s), max_pos)
    for idx in range(limit):
        ch = s[idx]
        if ch in "（([":
            depth += 1
        elif ch in "）)]":
            depth = max(0, depth - 1)
        elif depth == 0 and ch in ("：", ":"):
            if ch == ":":
                prev_ch = s[idx - 1] if idx > 0 else ""
                next_ch = s[idx + 1] if (idx + 1) < len(s) else ""
                # Do NOT split timestamps like 06:58, URLs, or drive letters
                if (prev_ch.isdigit() and next_ch.isdigit()) or next_ch == "/":
                    continue
            head = s[:idx].strip()
            tail = s[idx + 1 :].strip()
            if len(head) >= 4 and len(tail) >= 4:
                return head, tail
    return None


def _humanize_check_names(checks: List[Dict[str, Any]]) -> str:
    """Convert raw snake_case Fast-Path check IDs into effortless plain-Chinese check descriptions."""
    if not checks:
        return "自动核对结果与规范约束"
    topics: List[str] = []
    raw_all = " ".join(str(c.get("name") or "") + " " + str(c.get("command") or "") for c in checks).lower()
    if any(k in raw_all for k in ("manuscript", "docx", "ooxml", "prose", "v13", "v14", "v15", "v16", "v17", "v18")):
        topics.append("主稿文字")
    if any(k in raw_all for k in ("fig", "svg", "pdf", "vector", "waterfall", "guide")):
        topics.append("图表版式")
    if any(k in raw_all for k in ("redline", "lock", "allowlist", "dedup")):
        topics.append("数据红线")
    if any(k in raw_all for k in ("unittest", "pytest", "test_")):
        topics.append("单元测试")
    if any(k in raw_all for k in ("hygiene", "lint", "schema")):
        topics.append("格式与规范")
    if any(k in raw_all for k in ("exact", "swssb", "sympy", "sanity", "limit", "bound")):
        topics.append("公式与数值精度")
    if topics:
        return "核对" + "、".join(topics[:3])
    cleaned: List[str] = []
    for c in checks[:2]:
        nm = str(c.get("name") or "检查项")
        nm = re.sub(r"^(?:FP-[A-Za-z0-9_-]+|verify)[_\s-]+", "", nm, flags=re.I)
        nm = re.sub(r"[_\s-]+gate$", "", nm, flags=re.I)
        nm = nm.replace("_", " ").strip()
        if nm:
            cleaned.append(nm)
    return "核对 " + "、".join(cleaned) if cleaned else "运行自动检查"


def _humanize_gate_failure(failed_items: List[Dict[str, Any]], cwd: str = "") -> str:
    """Turn raw Python AssertionError / traceback lines into plain human-readable failure reasons."""
    if not failed_items:
        return "✗ 检查未通过，已打回修正"
    tail_text = "\n".join(str(it.get("output_tail") or "") for it in failed_items)
    m_stale = re.search(r"Stale prose still present:\s*['\"]([^'\"]+)['\"]", tail_text, re.I)
    if m_stale:
        return f"✗ 未通过：正文仍残留旧写法「{m_stale.group(1)}」"
    if "word/media/" in tail_text:
        return "✗ 未通过：Word 内嵌插图尺寸或替换校验不符"
    lines = [ln.strip() for ln in tail_text.splitlines() if ln.strip()]
    err_ln = next(
        (
            ln
            for ln in reversed(lines)
            if any(k in ln for k in ("AssertionError:", "ValueError:", "FAIL:", "Mismatch", "Error:"))
        ),
        lines[-1] if lines else "",
    )
    err_ln = re.sub(r"^(?:AssertionError|ValueError|RuntimeError)\s*:?\s*", "", err_ln).strip()
    if not err_ln or err_ln.startswith("((") or err_ln.startswith("('"):
        return "✗ 自动检查发现不一致项，已打回修正"
    return _clean_human_line(f"✗ 未通过：{err_ln}", cwd=cwd, max_len=74)


def _clean_human_line(text: str, cwd: str = "", max_len: int = 86) -> str:
    """Convert raw markdown / LaTeX / prompt text into a crisp, readable 1-sentence summary."""
    s = _strip_internal_agent_jargon(str(text or ""), cwd)
    # Replace common LaTeX tokens with readable Unicode math
    latex_repls = [
        (r"\\max\b", "max"),
        (r"\\min\b", "min"),
        (r"\\sin\b", "sin"),
        (r"\\cos\b", "cos"),
        (r"\\tan\b", "tan"),
        (r"\\le\b|\\leq\b", "≤"),
        (r"\\ge\b|\\geq\b", "≥"),
        (r"\\neq\b|\\ne\b", "≠"),
        (r"\\equiv\b", "≡"),
        (r"\\approx\b", "≈"),
        (r"\\pm\b", "±"),
        (r"\\mp\b", "∓"),
        (r"\\times\b", "×"),
        (r"\\cdot\b", "·"),
        (r"\\to\b|\\rightarrow\b", "→"),
        (r"\\in\b", "∈"),
        (r"\\pi\b", "π"),
        (r"\\delta\b", "δ"),
        (r"\\eta\b", "η"),
        (r"\\varphi\b|\\phi\b", "φ"),
        (r"\\infty\b", "∞"),
    ]
    for pat, rep in latex_repls:
        s = re.sub(pat, rep, s)
    s = re.sub(r"\\\(|\\\)|\\\[|\\\]", "", s)
    s = s.replace("**", "").replace("`", "")
    s = re.sub(r"^\s*(?:[-*•]|\d+\.)\s*", "", s)
    s = re.sub(r"^(?:Result|Summary|Task|Mandate Summary)\s*:\s*", "", s, flags=re.I)
    s = " ".join(s.split())
    if s and s[0].islower() and s[0].isascii():
        s = s[0].upper() + s[1:]
    if len(s) > max_len:
        s = s[: max_len - 1].rstrip(" ,;:.，；：") + "…"
    return s


def _read_prompt_section(
    run_dir: Path,
    heading_prefixes: Tuple[str, ...],
    *,
    max_chars: int = 260,
    keep_newlines: bool = False,
) -> str:
    prompt_file = run_dir / "prompt.md"
    if not prompt_file.exists():
        return ""
    try:
        lines = prompt_file.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return ""
    capturing = False
    collected: List[str] = []
    total_len = 0
    for ln in lines:
        stripped = ln.strip()
        if stripped.startswith("## "):
            title = stripped[3:].strip().lower()
            if any(title.startswith(hp.lower()) for hp in heading_prefixes):
                capturing = True
                continue
            if capturing:
                break
        elif capturing and stripped:
            collected.append(stripped)
            total_len += len(stripped) + 1
            if total_len > max_chars:
                break
    return ("\n".join(collected) if keep_newlines else " ".join(collected))


def _strip_prompt_mechanics(text: str, cwd: str = "") -> str:
    """Strip script paths, CLI runtime flags, and file-extension lists so pure task content remains."""
    raw = _relativize_text_paths(str(text or "").strip(), cwd)
    if not raw:
        return ""
    # Remove runtime environment parentheticals like (using ... python ... cairo ...) or (generating ...json)
    raw = re.sub(r"\(\s*(?:using|generating|producing|saving)\s+[^)]*\)\s*(?:to\s+)?", "", raw, flags=re.I)
    # Remove redundant file-format parentheticals like (Figure2.svg, Figure2.pdf, Figure2.png at 600 dpi)
    raw = re.sub(r"\(\s*[A-Za-z0-9_.-]+\.(?:svg|pdf|png|json|docx|py)[^)]*\)", "", raw, flags=re.I)
    raw = re.sub(r"\.\{svg,pdf,png\}", "", raw, flags=re.I)
    raw = re.sub(r"^Read\s+`?research\.md`?\s+and\s+", "", raw, flags=re.I)
    raw = re.sub(
        r"^Write\s+and\s+run\s+(?:a\s+deterministic\s+)?(?:Python\s+)?(?:script\s+)?\S+\.py\s*(?:to\s+)?",
        "",
        raw,
        flags=re.I,
    )
    raw = re.sub(
        r"^Read\s+\S+\s+and\s+(?:implement|write|run)\s+\S+\s*(?:that\s+|to\s+)?",
        "",
        raw,
        flags=re.I,
    )
    raw = re.sub(r"\s+inside\s+[A-Za-z0-9_./-]+/?:?", "", raw, flags=re.I)
    raw = re.sub(r"\s*Do NOT edit\s+`?research\.md`?\.?", "", raw, flags=re.I)
    return raw.strip()


def _first_sentence(text: str, cwd: str = "", max_len: int = 94) -> str:
    raw = _strip_prompt_mechanics(text, cwd=cwd)
    if not raw:
        return ""
    non_empty = [ln.strip() for ln in raw.splitlines() if ln.strip()]
    if not non_empty:
        return ""
    first_line = non_empty[0].rstrip(":：")
    # If first line is short and followed by a concrete numbered item, append its brief essence
    if len(first_line) < 54 and len(non_empty) > 1:
        second = re.sub(r"^\d+[.)]\s*|^[-*•]\s*", "", non_empty[1]).strip()
        if second and not second.lower().startswith("read-only"):
            first_line = f"{first_line} · {second}"
    parts = re.split(r"(?:[。！？]|(?<![0-9A-Za-z_])\.[ \t]+)", first_line, maxsplit=1)
    sent = parts[0] if parts and parts[0] else first_line
    return _clean_human_line(sent, cwd=cwd, max_len=max_len)


def _extract_codex_result_content(resp: str, cwd: str = "", max_len: int = 96) -> str:
    """Extract actual substantive conclusion from Codex response, skipping bare '1. **Result**' headers and file links."""
    lines = [ln.strip() for ln in str(resp or "").splitlines() if ln.strip()]
    if not lines:
        return ""
    header_only_re = re.compile(
        r"^(?:#+\s*|\d+[.)]\s*|[-*]\s*)?\*{0,2}(?:Result|Summary|Outcome|Conclusion|结论|结果)\*{0,2}\s*[:：]?\s*$",
        re.I,
    )
    inline_res_re = re.compile(
        r"^(?:#+\s*|\d+[.)]\s*|[-*]\s*)?\*{0,2}(?:Result|Summary|结论|结果)\*{0,2}\s*[:：]\s*(.+)$",
        re.I,
    )
    stop_sec_re = re.compile(
        r"^(?:#+\s*|\d+[.)]\s*)\*{0,2}(?:Artifacts|Files|Checks Run|Assumptions|Proposed Parent)\b",
        re.I,
    )

    for idx, ln in enumerate(lines):
        if ln.startswith("{"):
            continue
        m_in = inline_res_re.match(ln)
        if m_in and m_in.group(1).strip():
            return _first_sentence(m_in.group(1).strip(), cwd=cwd, max_len=max_len)
        if header_only_re.match(ln):
            collected: List[str] = []
            for sub in lines[idx + 1 : idx + 4]:
                if stop_sec_re.match(sub) or header_only_re.match(sub):
                    break
                if "](" in sub and sub.startswith(("-", "*")):
                    continue
                collected.append(sub)
                if len(" ".join(collected)) >= max_len:
                    break
            if collected:
                return _first_sentence(" ".join(collected), cwd=cwd, max_len=max_len)

    # Fallback: first non-header, non-artifact-link line
    for ln in lines:
        if ln.startswith("{") or header_only_re.match(ln) or stop_sec_re.match(ln):
            continue
        if "](" in ln and ln.startswith(("-", "*")):
            continue
        return _first_sentence(ln, cwd=cwd, max_len=max_len)
    return ""


def _humanize_live_status(live_act: str, event_count: int = 0, cwd: str = "") -> str:
    """Summarize live worker state in plain content/logic terms without echoing raw bash commands."""
    s = str(live_act or "").strip()
    step_sfx = f"（已推进 {event_count} 步）" if event_count else ""
    if s.startswith("Reasoning:"):
        thought = s[len("Reasoning:") :].strip()
        return _clean_human_line(f"正在推演: {thought}", cwd=cwd, max_len=92)
    if "file edit:" in s:
        target = s.split("file edit:", 1)[1].strip()
        bname = Path(target.split(",")[0].strip()).name
        return f"正在编写更新 {bname} 内容{step_sfx}"
    if "shell:" in s:
        if "(exit 0)" in s:
            return f"阶段脚本运行与自检通过，继续推进下一步{step_sfx}"
        if "(exit " in s:
            return f"捕获中间脚本报错，正在定位原因并在线自修{step_sfx}"
        return f"正在运行脚本验算与定量质检{step_sfx}"
    if not s or "Spawning Codex" in s or "Initializing" in s:
        return "正在初始化上下文并规划执行步骤…"
    return _clean_human_line(s, cwd=cwd, max_len=90)


def _extract_goal_and_outcome(summary: Dict[str, Any], run_dir: Path, cwd: str = "") -> Tuple[str, str]:
    """
    Return (goal_line, outcome_line) focused strictly on CONTENT & SCIENTIFIC/TASK LOGIC.
    Never repeat tool names, AITP skill names, or produced file lists already shown in side mini-blocks.
    """
    kind = str(summary.get("kind") or "ticket")
    is_active = bool(summary.get("is_active") or summary.get("status") == "active")
    m_sum = str(summary.get("mandate_summary") or "").strip()
    if m_sum.lower() == "ad-hoc bounded task":
        m_sum = ""
    resp = str(summary.get("response") or "").strip()
    structured = (
        summary.get("structured_response")
        if isinstance(summary.get("structured_response"), dict)
        else {}
    )
    explicit_h_goal = str(summary.get("human_goal") or "").strip()
    explicit_h_outcome = str(summary.get("human_outcome") or "").strip()
    if explicit_h_goal:
        return (
            _clean_human_line(explicit_h_goal, cwd=cwd, max_len=96),
            _clean_human_line(explicit_h_outcome, cwd=cwd, max_len=96) if explicit_h_outcome else "",
        )

    if is_active:
        prompt_task = _read_prompt_section(run_dir, ("Task", "Review Question", "Follow-up"))
        preview = prompt_task or str(summary.get("task_preview") or m_sum or "正在执行当前步骤")
        goal = _first_sentence(preview, cwd=cwd, max_len=94)
        outcome = _humanize_live_status(
            str(summary.get("live_action") or ""),
            int(summary.get("event_count") or 0),
            cwd=cwd,
        )
        return goal, outcome

    if kind == "mandate":
        goal = _first_sentence(m_sum or resp or "确定本轮工作目标", cwd=cwd, max_len=112)
        outcome = ""
        if resp and resp != m_sum and len(resp) > 16:
            split_pair = _split_top_level_colon(resp, max_pos=95)
            cand = ""
            if split_pair and split_pair[0] in m_sum:
                cand = _first_sentence(split_pair[1], cwd=cwd, max_len=90)
            elif "；" in resp:
                cand = _first_sentence(resp.split("；", 1)[1], cwd=cwd, max_len=90)
            if cand and cand != goal and not cand.startswith("锁定任务边界"):
                outcome = cand
        return goal, outcome

    if kind == "gemini_ticket":
        split_pair = _split_top_level_colon(resp, max_pos=88) if not m_sum else None
        if split_pair:
            head, tail = split_pair
            goal = _first_sentence(head, cwd=cwd, max_len=92)
            outcome = _first_sentence(tail, cwd=cwd, max_len=94)
            return goal, (outcome if outcome != goal else "")
        goal = _first_sentence(m_sum or resp or "执行本步修改与整理", cwd=cwd, max_len=94)
        impl = str(summary.get("proposed_implication") or "").strip()
        if impl:
            outcome = _first_sentence(impl, cwd=cwd, max_len=94)
        else:
            sents = [
                s.strip()
                for s in re.split(r"(?:[。！？;\n]+|(?<![0-9A-Za-z_])\.[ \t]+)", resp)
                if s.strip()
            ]
            if len(sents) > 1:
                outcome = _first_sentence("；".join(sents[1:3]), cwd=cwd, max_len=94)
            elif sents and len(sents[0]) > 64 and "，" in sents[0]:
                parts_c = sents[0].split("，", 1)
                goal = _clean_human_line(parts_c[0].strip(), cwd=cwd, max_len=92)
                outcome = _clean_human_line(parts_c[1].strip(), cwd=cwd, max_len=94)
            else:
                outcome = ""
        if outcome == goal:
            outcome = ""
        return goal, outcome

    if kind in ("ticket", "ticket_reply"):
        sec_names = ("Follow-up", "Repair", "Task") if kind == "ticket_reply" else ("Task",)
        prompt_task = _read_prompt_section(run_dir, sec_names)
        goal = _first_sentence(prompt_task or m_sum or resp or "执行推导与代码计算", cwd=cwd, max_len=94)
        outcome = _extract_codex_result_content(resp, cwd=cwd, max_len=94)
        if not outcome:
            outcome = "✓ 计算与自检已完成" if summary.get("exit_code", 0) == 0 else "✗ 执行中断，待排查"
        return goal, outcome

    if kind == "fast_path_gate":
        checks = summary.get("checks") or []
        goal = _clean_human_line(_humanize_check_names(checks), cwd=cwd, max_len=90)
        if summary.get("passed"):
            outcome = f"✓ 检查通过（{len(checks)}/{len(checks)} 项全绿）" if checks else "✓ 检查通过"
        else:
            failed_items = [c for c in checks if not c.get("passed")]
            outcome = _humanize_gate_failure(failed_items, cwd=cwd)
        return goal, outcome

    if kind == "blind_review":
        rev_q = _read_prompt_section(run_dir, ("Review Question",))
        goal = _first_sentence(rev_q or m_sum or "零历史独立核查结论、数据与正文一致性", cwd=cwd, max_len=94)
        verdict = str(structured.get("verdict") or summary.get("verdict") or "").lower()
        rev_sum = str(structured.get("summary") or "").strip()
        findings = [fd for fd in (structured.get("findings") or []) if isinstance(fd, dict)]
        top_issue = str(findings[0].get("issue") or "").strip() if findings else ""

        if verdict in ("pass", "pass_with_caveats"):
            prefix = "✓ 审稿通过(附提醒)：" if verdict == "pass_with_caveats" else "✓ 审稿通过："
            body = _first_sentence(rev_sum or top_issue or "核心结论与数据核对一致", cwd=cwd, max_len=80)
            outcome = _clean_human_line(f"{prefix}{body}", cwd=cwd, max_len=94)
        elif verdict in ("revise", "block"):
            body = _first_sentence(top_issue or rev_sum or f"发现 {len(findings)} 处需完善的问题", cwd=cwd, max_len=78)
            outcome = _clean_human_line(f"⚠ 提出 {len(findings)} 条修改意见：{body}", cwd=cwd, max_len=96)
        else:
            outcome = _first_sentence(rev_sum or resp or "独立审稿完成", cwd=cwd, max_len=94)
        return goal, outcome

    if kind == "integration":
        goal = _first_sentence(m_sum or "汇总各分支结果并写入定稿", cwd=cwd, max_len=92)
        outcome = _first_sentence(resp or summary.get("proposed_implication") or "✓ 已完成汇总定稿", cwd=cwd, max_len=96)
        return goal, outcome

    if kind == "note":
        goal = _first_sentence(m_sum or resp or "阶段调研与记录", cwd=cwd, max_len=94)
        sents_n = [s.strip() for s in re.split(r"[。！？;\n]+", resp) if s.strip()]
        outcome = _first_sentence(sents_n[1], cwd=cwd, max_len=94) if len(sents_n) > 1 else ""
        return goal, outcome

    goal = _first_sentence(m_sum or resp or f"执行步骤 {kind}", cwd=cwd, max_len=92)
    outcome = _first_sentence(resp, cwd=cwd, max_len=94)
    return goal, outcome


def _clean_full_prose(text: str, cwd: str = "", max_chars: int = 1350) -> str:
    """Format multi-line scientific/task prose cleanly for hover reading without 90-char truncation."""
    raw = _strip_prompt_mechanics(text, cwd=cwd)
    if not raw:
        return ""
    latex_repls = [
        (r"\\le\b|\\leq\b", "≤"),
        (r"\\ge\b|\\geq\b", "≥"),
        (r"\\neq\b|\\ne\b", "≠"),
        (r"\\approx\b", "≈"),
        (r"\\pm\b", "±"),
        (r"\\times\b", "×"),
        (r"\\cdot\b", "·"),
        (r"\\to\b|\\rightarrow\b", "→"),
        (r"\\in\b", "∈"),
    ]
    for pat, rep in latex_repls:
        raw = re.sub(pat, rep, raw)
    raw = re.sub(r"\\\(|\\\)|\\\[|\\\]", "", raw)
    raw = raw.replace("**", "").replace("`", "")
    out_lines: List[str] = []
    for ln in raw.splitlines():
        s = " ".join(ln.strip().split())
        if not s:
            continue
        out_lines.append(s)
    joined = "\n".join(out_lines)
    if len(joined) > max_chars:
        cut = joined[:max_chars]
        last_nl = max(cut.rfind("。"), cut.rfind(". "), cut.rfind("\n"))
        joined = (cut[: last_nl + 1] if last_nl > int(max_chars * 0.55) else cut.rstrip()) + " …"
    return joined


def _extract_codex_full_prose(resp: str, cwd: str = "") -> str:
    """Extract complete Result + Checks/Findings + Caveats + Implication from Codex response, skipping file-link lists."""
    lines = [ln.strip() for ln in str(resp or "").splitlines() if ln.strip()]
    if not lines:
        return ""
    skip_artifacts = False
    kept: List[str] = []
    sec_hdr_re = re.compile(r"^(?:#+\s*|\d+[.)]\s*)\*{0,2}([A-Za-z\u4e00-\u9fa5 &]+)\*{0,2}\s*[:：]?(.*)$")
    for ln in lines:
        if ln.startswith("{"):
            continue
        m_sec = sec_hdr_re.match(ln)
        if m_sec:
            sec_title = m_sec.group(1).strip().lower()
            rest = m_sec.group(2).strip()
            if any(k in sec_title for k in ("artifact", "files", "产物", "文件")):
                skip_artifacts = True
                continue
            skip_artifacts = False
            if rest:
                kept.append(f"• {m_sec.group(1).strip()}: {rest}")
            continue
        if skip_artifacts:
            continue
        if "](" in ln and ln.startswith(("-", "*")):
            continue
        kept.append(ln)
    return _clean_full_prose("\n".join(kept), cwd=cwd, max_chars=1350)


def _extract_full_content_and_conclusion(
    summary: Dict[str, Any],
    run_dir: Path,
    cwd: str = "",
    fallback_goal: str = "",
    fallback_outcome: str = "",
) -> Tuple[str, str]:
    """Return untruncated (goal_full, outcome_full) for Main-Block Hover Cards (zero tools/AITP clutter)."""
    kind = str(summary.get("kind") or "ticket")
    is_active = bool(summary.get("is_active") or summary.get("status") == "active")
    m_sum = str(summary.get("mandate_summary") or "").strip()
    if m_sum.lower() == "ad-hoc bounded task":
        m_sum = ""
    resp = str(summary.get("response") or "").strip()
    impl = str(summary.get("proposed_implication") or "").strip()
    structured = (
        summary.get("structured_response")
        if isinstance(summary.get("structured_response"), dict)
        else {}
    )

    if is_active:
        p_task = _read_prompt_section(
            run_dir,
            ("Task", "Review Question", "Follow-up"),
            max_chars=1200,
            keep_newlines=True,
        )
        g_full = _clean_full_prose(p_task or str(summary.get("task_preview") or m_sum), cwd=cwd, max_chars=1100)
        return (g_full or fallback_goal), fallback_outcome

    if kind == "mandate":
        g_full = _clean_full_prose(m_sum or resp, cwd=cwd, max_chars=900)
        o_full = _clean_full_prose(resp, cwd=cwd, max_chars=1200) if (resp and resp != m_sum) else fallback_outcome
        return (g_full or fallback_goal), (o_full or fallback_outcome)

    if kind in ("gemini_ticket", "integration", "note"):
        if m_sum and resp and m_sum != resp:
            g_full = _clean_full_prose(m_sum, cwd=cwd, max_chars=800)
            o_full = _clean_full_prose(resp + (f"\n下一步影响: {impl}" if impl else ""), cwd=cwd, max_chars=1400)
            return g_full, o_full
        if "：" in resp[:110] or ":" in resp[:80]:
            sep = "：" if "：" in resp[:110] else ":"
            head, tail = resp.split(sep, 1)
            g_full = _clean_full_prose(head.strip(), cwd=cwd, max_chars=600)
            o_full = _clean_full_prose(tail.strip() + (f"\n下一步影响: {impl}" if impl else ""), cwd=cwd, max_chars=1400)
            return g_full, o_full
        full_body = _clean_full_prose(resp, cwd=cwd, max_chars=1400)
        o_body = _clean_full_prose(impl, cwd=cwd, max_chars=600) if impl else ""
        return (full_body or fallback_goal), o_body

    if kind in ("ticket", "ticket_reply"):
        sec_names = ("Follow-up", "Repair", "Task") if kind == "ticket_reply" else ("Task",)
        p_task = _read_prompt_section(run_dir, sec_names, max_chars=1200, keep_newlines=True)
        g_full = _clean_full_prose(p_task or m_sum, cwd=cwd, max_chars=1050)
        o_full = _extract_codex_full_prose(resp, cwd=cwd)
        return (g_full or fallback_goal), (o_full or fallback_outcome)

    if kind == "fast_path_gate":
        checks = summary.get("checks") or []
        g_lines = [f"• {c.get('name')}: {'通过' if c.get('passed') else '未通过'} ({c.get('duration_seconds', 0)}s)" for c in checks]
        g_full = "确定性硬核验项目:\n" + "\n".join(g_lines) if g_lines else fallback_goal
        if summary.get("passed"):
            o_full = f"全部 {len(checks)} 项定量与红线检验均零误差通过，放行进入下游环节。"
        else:
            fail_details: List[str] = []
            for c in checks:
                if not c.get("passed"):
                    tail_lines = [ln.strip() for ln in str(c.get("output_tail") or "").splitlines() if ln.strip()]
                    key_tail = "\n".join(tail_lines[-5:])
                    fail_details.append(f"[{c.get('name')}] 未通过:\n{_relativize_text_paths(key_tail, cwd)}")
            o_full = "\n\n".join(fail_details) or fallback_outcome
        return g_full, o_full

    if kind == "blind_review":
        rev_q = _read_prompt_section(run_dir, ("Review Question",), max_chars=1000, keep_newlines=True)
        g_full = _clean_full_prose(rev_q or m_sum, cwd=cwd, max_chars=950)
        verdict = str(structured.get("verdict") or summary.get("verdict") or "").upper()
        rev_sum = _clean_full_prose(str(structured.get("summary") or ""), cwd=cwd, max_chars=650)
        findings = [fd for fd in (structured.get("findings") or []) if isinstance(fd, dict)]
        o_parts: List[str] = []
        if rev_sum:
            o_parts.append(f"[{verdict}] {rev_sum}" if verdict else rev_sum)
        for idx, fd in enumerate(findings[:5], 1):
            sev = str(fd.get("severity") or "info").upper()
            loc = _relativize_text_paths(str(fd.get("location") or ""), cwd)
            iss = _clean_full_prose(str(fd.get("issue") or ""), cwd=cwd, max_chars=260)
            fix = _clean_full_prose(str(fd.get("suggested_fix") or ""), cwd=cwd, max_chars=200)
            o_parts.append(f"{idx}. [{sev}] {loc}: {iss}" + (f"\n   ↳ 修正建议: {fix}" if fix else ""))
        if len(findings) > 5:
            o_parts.append(f"…另有 {len(findings) - 5} 项细节意见（点击节点抽屉可看全量记录）")
        o_full = "\n".join(o_parts) or _clean_full_prose(resp, cwd=cwd, max_chars=1200)
        return (g_full or fallback_goal), (o_full or fallback_outcome)

    return fallback_goal, fallback_outcome


def _count_all_codex_commands(run_dir: Path, cwd: str = "") -> List[str]:
    """Extract all shell commands executed inside a Codex run's events.jsonl for hover inspection."""
    events_file = run_dir / "events.jsonl"
    if not events_file.exists():
        return []
    cmds: List[str] = []
    try:
        with events_file.open("r", encoding="utf-8", errors="replace") as ef:
            for idx, line in enumerate(ef):
                if idx > 1200:
                    break
                s = line.strip()
                if not s.startswith("{"):
                    continue
                try:
                    ev = json.loads(s)
                except json.JSONDecodeError:
                    continue
                if ev.get("type") == "item.completed":
                    item = ev.get("item") or {}
                    if item.get("type") in ("command_execution", "local_shell_call"):
                        raw_cmd = " ".join(str(item.get("command") or "").split())
                        # Strip outer /bin/bash -lc wrapper for clean readability
                        raw_cmd = re.sub(r"^/bin/bash\s+-lc\s+['\"]?", "", raw_cmd)
                        raw_cmd = re.sub(r"['\"]$", "", raw_cmd)
                        raw_cmd = _relativize_text_paths(raw_cmd, cwd)
                        rc = item.get("exit_code")
                        suffix = f" [exit {rc}]" if rc not in (None, 0) else ""
                        cmds.append(f"$ {raw_cmd[:110]}{suffix}")
    except OSError:
        pass
    return cmds


def _build_side_tools(
    summary: Dict[str, Any],
    run_dir: Path,
    skills_used: List[str],
    cwd: str = "",
) -> List[Dict[str, Any]]:
    """
    Build up to 4 compact Side-Mounted Tool Mini-Blocks for the process tree.
    Each mini-block renders minimal text beside the Main Block and reveals full details on hover.
    """
    kind = str(summary.get("kind") or "ticket")
    is_active = bool(summary.get("is_active") or summary.get("status") == "active")
    side: List[Dict[str, Any]] = []

    # 1. MCP / Orchestration Dispatch Primitive
    mcp_short_map = {
        "mandate": "mandate",
        "gemini_ticket": "subagent",
        "ticket": "codex_exec",
        "ticket_reply": "codex_reply",
        "fast_path_gate": "fast_gate",
        "blind_review": "blind_review",
        "integration": "integrate",
    }
    mcp_sig = _describe_mcp_tool_call(summary)
    sb = summary.get("sandbox") or ("Zero-LLM" if kind == "fast_path_gate" else "Router")
    side.append(
        {
            "icon": "🛠️",
            "label": mcp_short_map.get(kind, "tool_call"),
            "kind": "mcp",
            "status": "info",
            "detail_title": "Superagent 调度工具调用",
            "detail_lines": [
                mcp_sig,
                f"沙箱权限: {sb}",
            ],
            "open_file": "",
        }
    )

    # 2. AITP or Multi-Agent Collaboration Skills Invoked
    if skills_used:
        has_aitp_sk = any(sk.startswith("aitp-") or sk.startswith("experimental-") for sk in skills_used)
        first_sk = (
            skills_used[0]
            .replace("aitp-human-", "")
            .replace("aitp-", "")
            .replace("codex-", "")
        )
        sk_label = f"{first_sk}+{len(skills_used) - 1}" if len(skills_used) > 1 else first_sk
        side.append(
            {
                "icon": "🧭" if has_aitp_sk else "🤝",
                "label": sk_label[:12],
                "kind": "skill",
                "status": "pass",
                "detail_title": f"{'AITP 科研技能' if has_aitp_sk else '多Agent协同技能'} ({len(skills_used)})",
                "detail_lines": [f"• {sk}" for sk in skills_used],
                "open_file": "",
            }
        )

    # 3. Shell / Numerical Commands OR Fast-Path Deterministic Checks OR Live Stream
    if is_active:
        acts = [str(a) for a in (summary.get("recent_actions") or []) if a][-6:]
        if not acts and summary.get("live_action"):
            acts = [str(summary["live_action"])]
        if acts:
            side.append(
                {
                    "icon": "⏳",
                    "label": f"实时×{summary.get('event_count') or len(acts)}",
                    "kind": "live",
                    "status": "info",
                    "detail_title": "实时工具执行流",
                    "detail_lines": acts,
                    "open_file": "",
                }
            )
    elif kind == "fast_path_gate":
        checks = summary.get("checks") or []
        passed_n = sum(1 for c in checks if c.get("passed"))
        all_ok = passed_n == len(checks)
        side.append(
            {
                "icon": "⚡",
                "label": f"校验 {passed_n}/{len(checks)}",
                "kind": "check",
                "status": "pass" if all_ok else "fail",
                "detail_title": f"零 LLM 确定性校验 ({passed_n}/{len(checks)} 通过)",
                "detail_lines": [
                    f"[{'PASS' if c.get('passed') else 'FAIL'}] {c.get('name')} ({c.get('duration_seconds', 0)}s)\n  $ {_relativize_text_paths(str(c.get('command') or ''), cwd)[:100]}"
                    for c in checks
                ],
                "open_file": "",
            }
        )
    elif kind in ("ticket", "ticket_reply", "blind_review"):
        cmds = _count_all_codex_commands(run_dir, cwd=cwd)
        if cmds:
            has_err = any("[exit " in c for c in cmds)
            side.append(
                {
                    "icon": "💻",
                    "label": f"终端×{len(cmds)}",
                    "kind": "cmd",
                    "status": "warn" if has_err else "pass",
                    "detail_title": f"沙箱终端命令调用 ({len(cmds)} 次)",
                    "detail_lines": cmds[:8] + ([f"…共 {len(cmds)} 条命令（点击节点看完整日志）"] if len(cmds) > 8 else []),
                    "open_file": "",
                }
            )

    # 4. File Artifacts OR Blind-Review Structured Verdict
    structured = (
        summary.get("structured_response")
        if isinstance(summary.get("structured_response"), dict)
        else {}
    )
    if kind == "blind_review" and (structured.get("verdict") or summary.get("verdict")):
        verdict = str(structured.get("verdict") or summary.get("verdict"))
        find_n = len(structured.get("findings") or [])
        checked_n = len(structured.get("checked_items") or [])
        short_v = verdict.replace("pass_with_caveats", "caveat")
        t_files = [_relativize_text_paths(str(f), cwd) for f in (summary.get("target_files") or []) if f]
        lines = [f"裁决: {verdict} · 独立核验 {checked_n} 项 · 问题 {find_n} 项"]
        for fd in (structured.get("findings") or [])[:3]:
            if isinstance(fd, dict):
                lines.append(f"[{fd.get('severity', 'info')}] {fd.get('location', '')}: {str(fd.get('issue', ''))[:72]}")
        if t_files:
            lines.append("审计文件: " + ", ".join(t_files[:4]))
        side.append(
            {
                "icon": "🔍",
                "label": f"{short_v[:8]}" + (f"({find_n})" if find_n else ""),
                "kind": "verdict",
                "status": "pass" if verdict in ("pass", "pass_with_caveats") else "warn",
                "detail_title": "跨模型零历史盲审报告",
                "detail_lines": lines,
                "open_file": t_files[0] if t_files else "",
            }
        )
    else:
        files = [
            _relativize_text_paths(str(f), cwd)
            for f in (summary.get("changed_files") or summary.get("target_files") or [])
            if f
        ]
        if files:
            primary_name = Path(files[0]).name
            f_label = primary_name[:11] if len(files) == 1 else f"{primary_name[:8]}+{len(files) - 1}"
            side.append(
                {
                    "icon": "📝" if summary.get("changed_files") else "📄",
                    "label": f_label,
                    "kind": "file",
                    "status": "pass",
                    "detail_title": f"关联文件产物 ({len(files)} 份，点击打开)",
                    "detail_lines": [f"• {f}" for f in files[:6]],
                    "open_file": files[0],
                }
            )

    return side[:4]


def _describe_mcp_tool_call(summary: Dict[str, Any]) -> str:
    """Reconstruct the exact top-level Superagent / MCP tool invocation for process-tree display."""
    kind = str(summary.get("kind") or "ticket")
    nid = str(
        summary.get("id")
        or summary.get("review_id")
        or summary.get("gate_id")
        or summary.get("ticket_id")
        or ""
    )
    if kind == "mandate":
        return f'record_agent_step(kind="mandate", step_id="{nid}")'
    if kind == "gemini_ticket":
        return f'invoke_subagent(Gemini Worker) + record_agent_step(step_id="{nid}")'
    if kind == "integration":
        return f'record_agent_step(kind="integration", step_id="{nid}") → research.md'
    if kind == "ticket":
        sb = summary.get("sandbox") or "read-only"
        ap = summary.get("allowed_paths") or []
        ap_str = f", allowed={ap}" if ap else ""
        return f'codex_dispatch(ticket="{nid}", sandbox="{sb}"{ap_str})'
    if kind == "ticket_reply":
        th = str(summary.get("thread_id") or "")[:12]
        return f'codex_reply(ticket="{nid}", thread="{th}…")'
    if kind == "fast_path_gate":
        n_chk = len(summary.get("checks") or [])
        return f'fast_path_gate(gate="{nid}", checks={n_chk})'
    if kind == "blind_review":
        tfs = summary.get("target_files") or []
        return f'codex_blind_review(review="{nid}", sandbox="read-only", ephemeral=True, files={tfs})'
    return f'record_agent_step(step_id="{nid}", kind="{kind}")'


def _extract_node_substeps(summary: Dict[str, Any], run_dir: Path) -> List[Dict[str, str]]:
    """Extract explicit MCP tool calls, AITP skill calls, shell/file tool calls, and outputs."""
    kind = str(summary.get("kind") or "ticket")
    substeps: List[Dict[str, str]] = [
        {
            "icon": "🛠️",
            "type": "mcp_tool",
            "title": f"调度工具: {_describe_mcp_tool_call(summary)}",
            "status": "info",
        }
    ]

    skills = summary.get("aitp_skills") or []
    if skills:
        substeps.append(
            {
                "icon": "🧭",
                "type": "skill",
                "title": f"AITP 调用: {', '.join(skills)}",
                "status": "pass",
            }
        )

    # Parse Codex JSONL events when available
    events_file = run_dir / "events.jsonl"
    if events_file.exists() and kind in ("ticket", "ticket_reply", "blind_review"):
        try:
            with events_file.open("r", encoding="utf-8", errors="replace") as ef:
                for idx, line in enumerate(ef):
                    if idx > 500 or len(substeps) >= 14:
                        break
                    s = line.strip()
                    if not s.startswith("{"):
                        continue
                    try:
                        ev = json.loads(s)
                    except json.JSONDecodeError:
                        continue
                    ev_type = str(ev.get("type") or "")
                    if ev_type == "thread.started":
                        tid = str(ev.get("thread_id") or ev.get("threadId") or "")
                        substeps.append(
                            {
                                "icon": "🚀",
                                "type": "init",
                                "title": f"启动隔离会话 ({tid[:12]}…)" if tid else "启动隔离会话",
                                "status": "info",
                            }
                        )
                    elif ev_type == "item.completed":
                        item = ev.get("item") or {}
                        itype = str(item.get("type") or "")
                        if itype == "reasoning":
                            lines_txt = str(item.get("text") or "").strip().splitlines()
                            first = lines_txt[0][:95] if lines_txt else "模型内部推演"
                            substeps.append(
                                {
                                    "icon": "🧠",
                                    "type": "reason",
                                    "title": f"推演: {first}",
                                    "status": "info",
                                }
                            )
                        elif itype in ("command_execution", "local_shell_call"):
                            cmd = " ".join(str(item.get("command") or "").split())[:95]
                            rc = item.get("exit_code")
                            ok = rc in (0, None)
                            substeps.append(
                                {
                                    "icon": "💻",
                                    "type": "cmd",
                                    "title": f"$ {cmd}" + (f" (exit {rc})" if rc is not None else ""),
                                    "status": "pass" if ok else "fail",
                                }
                            )
                        elif itype == "mcp_tool_call":
                            tname = str(item.get("tool") or item.get("name") or "mcp_tool")
                            substeps.append(
                                {
                                    "icon": "🔌",
                                    "type": "mcp_inner",
                                    "title": f"内部工具调用: {tname}",
                                    "status": "pass",
                                }
                            )
                        elif itype in ("file_change", "patch_apply"):
                            changes = item.get("changes") or []
                            paths = [
                                str(c.get("path") or "")
                                for c in changes[:3]
                                if isinstance(c, dict) and c.get("path")
                            ]
                            label = ", ".join(paths) if paths else "工作区文件更新"
                            substeps.append(
                                {
                                    "icon": "📝",
                                    "type": "edit",
                                    "title": f"写入产物: {label}",
                                    "status": "pass",
                                }
                            )
        except OSError:
            pass

    # Fast Path checks as micro-leaves
    if kind == "fast_path_gate":
        for c in summary.get("checks") or []:
            ok = bool(c.get("passed"))
            substeps.append(
                {
                    "icon": "⚡",
                    "type": "check",
                    "title": f"[{'PASS' if ok else 'FAIL'}] {c.get('name')}: $ {str(c.get('command') or '')[:80]} ({c.get('duration_seconds', 0)}s)",
                    "status": "pass" if ok else "fail",
                }
            )

    # Blind review structured verdict leaf
    if kind == "blind_review":
        sr = summary.get("structured_response") if isinstance(summary.get("structured_response"), dict) else {}
        verdict = sr.get("verdict") or summary.get("verdict")
        if verdict:
            checked_n = len(sr.get("checked_items") or [])
            find_n = len(sr.get("findings") or [])
            substeps.append(
                {
                    "icon": "🔍",
                    "type": "verdict",
                    "title": f"盲审裁决: {verdict} ({checked_n} 条独立核验路径, {find_n} 项问题)",
                    "status": "pass" if verdict in ("pass", "pass_with_caveats") else "fail",
                }
            )

    # Changed / linked artifacts leaf for non-Codex or summary
    files = list(summary.get("changed_files") or [])
    if files and not any(st["type"] == "edit" for st in substeps):
        substeps.append(
            {
                "icon": "📄",
                "type": "artifact",
                "title": f"关联产物: {', '.join(files[:4])}",
                "status": "pass",
            }
        )

    # Live active actions when still running
    if summary.get("is_active") or summary.get("status") == "active":
        for act_line in (summary.get("recent_actions") or [])[-5:]:
            substeps.append(
                {
                    "icon": "⏳",
                    "type": "live",
                    "title": str(act_line),
                    "status": "info",
                }
            )

    return substeps[:14]


def _compact_node(
    summary: Dict[str, Any],
    spill_root: Path,
    codex_src: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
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
        "gemini_ticket": "Literature & Pedagogy Worker (Gemini)",
        "integration": "Router (Gemini)",
        "fast_path_gate": "Fast Path Gate (Zero-LLM)",
        "blind_review": "Independent Adversarial Reviewer (Codex)",
    }.get(kind, "Core Reasoning & Compute Worker (Codex)")
    raw_model = summary.get("worker_model") or summary.get("model") or ""
    model, effort = _resolve_model_and_effort(
        kind, raw_model, summary.get("reasoning_effort"), codex_src
    )
    lane = _classify_lane(kind, role, str(model))
    status = _node_status(summary)
    node_cwd_early = str(summary.get("cwd") or str(spill_root.parent))
    track_fields = _build_node_research_line_fields(summary, spill_root, node_cwd_early)
    skills_used, phase_used = _infer_aitp_metadata(
        kind,
        summary.get("aitp_skills"),
        summary.get("aitp_phase"),
        track_kind=str(track_fields.get("track_kind") or "research"),
    )

    usage = summary.get("usage") or {}
    tokens = int(usage.get("input_tokens") or 0) + int(usage.get("output_tokens") or 0)

    structured = (
        summary.get("structured_response")
        if isinstance(summary.get("structured_response"), dict)
        else None
    )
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
    node_cwd = summary.get("cwd") or str(spill_root.parent)
    clean_changed = _filter_spill_paths(
        list(summary.get("changed_files") or []),
        Path(node_cwd),
        spill_root,
    )
    summary_clean = {**summary, "changed_files": clean_changed}
    run_dir_path = Path(summary.get("spill_dir") or str(spill_root / nid))
    substeps = _extract_node_substeps(summary_clean, run_dir_path)
    goal_line, outcome_line = _extract_goal_and_outcome(summary_clean, run_dir_path, cwd=node_cwd)
    goal_full, outcome_full = _extract_full_content_and_conclusion(
        summary_clean,
        run_dir_path,
        cwd=node_cwd,
        fallback_goal=goal_line,
        fallback_outcome=outcome_line,
    )
    side_tools = _build_side_tools(summary_clean, run_dir_path, skills_used, cwd=node_cwd)
    raw_parents = list(summary.get("parent_ids") or [])
    if summary.get("parent_ticket_id") and summary["parent_ticket_id"] not in raw_parents:
        raw_parents.insert(0, summary["parent_ticket_id"])

    return {
        "id": nid,
        "kind": kind,
        "lane": lane,
        "status": status,
        "goal_line": goal_line,
        "outcome_line": outcome_line,
        "goal_full": goal_full,
        "outcome_full": outcome_full,
        "side_tools": side_tools,
        "aitp_skills": skills_used,
        "aitp_phase": phase_used,
        "mandate_id": summary.get("mandate_id") or "M-00",
        "mandate_summary": summary.get("mandate_summary") or "",
        "loop_mode": summary.get("loop_mode") or "",
        "parent_ticket_id": summary.get("parent_ticket_id"),
        "parent_ids": raw_parents,
        "substeps": substeps,
        "worker_role": role,
        "worker_model": model,
        "reasoning_effort": effort,
        "sandbox": summary.get("sandbox"),
        "allowed_paths": summary.get("allowed_paths") or [],
        "cwd": node_cwd,
        "thread_id": summary.get("thread_id"),
        "started_at": summary.get("started_at") or summary.get("ts") or "",
        "finished_at": summary.get("finished_at") or summary.get("ts") or "",
        "duration_seconds": summary.get("duration_seconds") or 0,
        "tokens": tokens,
        "usage": usage,
        "changed_files": clean_changed,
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
        "live_action": summary.get("live_action") or "",
        "recent_actions": summary.get("recent_actions") or [],
        "event_count": summary.get("event_count") or 0,
        "spill_dir": summary.get("spill_dir") or str(spill_root / nid),
        "response_path": summary.get("response_path") or "",
        "spill_root": str(spill_root),
        **_build_node_research_line_fields(summary_clean, spill_root, str(node_cwd)),
    }


def _build_node_research_line_fields(
    summary_or_meta: Dict[str, Any],
    spill_root: Path,
    cwd: str,
) -> Dict[str, Any]:
    r_line, r_tk, r_ambig, r_exp = infer_track(summary_or_meta, spill_root, cwd=cwd)
    return {
        "research_line": r_line,
        "track_kind": r_tk,
        "research_line_ambiguous": r_ambig,
        "explicit_research_line": r_line if r_exp else "",
        "topic_label": r_line,
    }


def _load_nodes_from_root(
    spill_root: Path,
    codex_src: Optional[Dict[str, Any]] = None,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    csrc = codex_src or inspect_codex_source()
    active_runs = _read_active_runs(spill_root)
    nodes_by_id: Dict[str, Dict[str, Any]] = {}

    if spill_root.exists():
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
                    prev = recall_fallback.get(rid)
                    if prev is None or rec.get("kind") != "ticket" or prev.get("kind") == "ticket":
                        recall_fallback[rid] = rec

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
                cn = _compact_node(raw_summary, spill_root, csrc)
                cn["_seq"] = seq_idx
                nodes_by_id[rid] = cn

    # Auto-retire non-PID Mandate framing markers once downstream child steps already exist under that Mandate
    filtered_active: List[Dict[str, Any]] = []
    for act in active_runs:
        aid = str(act.get("id") or "")
        akind = str(act.get("kind") or "")
        mid = str(act.get("mandate_id") or aid)
        if akind == "mandate" and not act.get("pid"):
            has_children = any(
                (nid != aid and n.get("mandate_id") == mid) for nid, n in nodes_by_id.items()
            ) or any(
                (str(other.get("id") or "") != aid and str(other.get("mandate_id") or "") == mid)
                for other in active_runs
            )
            if has_children:
                _finish_active_run(_active_marker_path(spill_root, aid))
                sum_p = spill_root / aid / "summary.json"
                if sum_p.exists():
                    try:
                        sd = json.loads(sum_p.read_text(encoding="utf-8"))
                        if sd.get("status") == "active":
                            sd["status"] = "done"
                            sd["finished_at"] = sd.get("started_at") or utc_now()
                            sum_p.write_text(json.dumps(sd, indent=2, ensure_ascii=False), encoding="utf-8")
                            nodes_by_id[aid] = _compact_node(sd, spill_root, csrc)
                            nodes_by_id[aid]["_seq"] = -1
                    except Exception:
                        pass
                continue
        filtered_active.append(act)
    active_runs = filtered_active

    for act in active_runs:
        aid = str(act.get("id") or "ACTIVE")
        akind = str(act.get("kind") or "ticket")
        act_model, act_effort = _resolve_model_and_effort(
            akind, act.get("worker_model"), act.get("reasoning_effort"), csrc
        )
        act["worker_model"] = act_model
        act["reasoning_effort"] = act_effort
        act_cwd = str(act.get("cwd") or str(spill_root.parent))
        act_track = _build_node_research_line_fields({**act, "cwd": act_cwd}, spill_root, act_cwd)
        skills_used, phase_used = _infer_aitp_metadata(
            akind,
            act.get("aitp_skills"),
            act.get("aitp_phase"),
            track_kind=str(act_track.get("track_kind") or "research"),
        )
        live_act = str(act.get("live_action") or act.get("task_preview") or "Running...")
        act_summary_stub = {
            "id": aid,
            "kind": akind,
            "is_active": True,
            "task_preview": act.get("task_preview") or "",
            "live_action": live_act,
            "recent_actions": act.get("recent_actions") or [live_act],
            "event_count": act.get("event_count") or 0,
            "sandbox": act.get("sandbox"),
            "allowed_paths": act.get("allowed_paths") or [],
        }
        act_goal, act_outcome = _extract_goal_and_outcome(act_summary_stub, spill_root / aid, cwd=act_cwd)
        act_goal_full, act_outcome_full = _extract_full_content_and_conclusion(
            act_summary_stub,
            spill_root / aid,
            cwd=act_cwd,
            fallback_goal=act_goal,
            fallback_outcome=act_outcome,
        )
        act_side_tools = _build_side_tools(act_summary_stub, spill_root / aid, skills_used, cwd=act_cwd)
        nodes_by_id[aid] = {
            "id": aid,
            "kind": akind,
            "lane": _classify_lane(
                akind,
                str(act.get("worker_role", "")),
                str(act.get("worker_model", "")),
            ),
            "status": "working",
            "is_active": True,
            "goal_line": act_goal,
            "outcome_line": act_outcome,
            "goal_full": act_goal_full,
            "outcome_full": act_outcome_full,
            "side_tools": act_side_tools,
            "aitp_skills": skills_used,
            "aitp_phase": phase_used,
            "mandate_id": act.get("mandate_id") or "M-00",
            "mandate_summary": "",
            "parent_ticket_id": act.get("parent_ticket_id"),
            "parent_ids": [act["parent_ticket_id"]] if act.get("parent_ticket_id") else [],
            "substeps": _extract_node_substeps(
                {"is_active": True, "recent_actions": act.get("recent_actions") or [live_act]},
                spill_root / aid,
            ),
            "worker_role": act.get("worker_role") or "Worker",
            "worker_model": act_model,
            "reasoning_effort": act_effort,
            "sandbox": act.get("sandbox"),
            "allowed_paths": act.get("allowed_paths") or [],
            "cwd": act.get("cwd") or str(spill_root.parent),
            "thread_id": act.get("thread_id"),
            "started_at": act.get("started_at") or utc_now(),
            "finished_at": "",
            "duration_seconds": act.get("elapsed_seconds") or 0.0,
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
            "response_preview": f"[LIVE] {live_act}\nTask: {act.get('task_preview', '')}",
            "live_action": live_act,
            "recent_actions": act.get("recent_actions") or [live_act],
            "event_count": act.get("event_count") or 0,
            "spill_dir": str(spill_root / aid),
            "response_path": "",
            "spill_root": str(spill_root),
            **_build_node_research_line_fields(
                {**act, "cwd": act_cwd},
                spill_root,
                act_cwd,
            ),
            "_seq": 999999,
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


def _inspect_research_backbones(cwds: List[str]) -> List[Dict[str, Any]]:
    """Inspect active `research.md` / `STATE.md` backbone notes across participating directories."""
    seen: set[str] = set()
    backbones: List[Dict[str, Any]] = []
    for raw_cwd in cwds:
        if not raw_cwd:
            continue
        p = Path(raw_cwd)
        if not p.is_dir():
            continue
        candidate_notes = [
            p / "research.md",
            p / "knowledge" / "STATE.md",
            p / "reports" / "ppms" / "cuc1223" / "research.md",
        ]
        for rmd in candidate_notes:
            if not rmd.exists():
                continue
            rp = str(rmd.resolve())
            if rp in seen:
                continue
            seen.add(rp)
            try:
                text = rmd.read_text(encoding="utf-8", errors="replace")
                st = rmd.stat()
            except OSError:
                continue
            lines = text.splitlines()
            title = next((ln.lstrip("# ").strip() for ln in lines if ln.startswith("# ")), p.name)
            mandates_found = sorted(set(re.findall(r"\[(M-[A-Za-z0-9_-]+)\]", text)))
            has_verified = bool(re.search(r"(Verified Result|Chain of Recall|\[V-\d+)", text, re.I))
            updated_iso = datetime.fromtimestamp(st.st_mtime, tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
            inferred_line, is_ambig, _ = infer_research_line(
                {"mandate_summary": title, "response": rp, "cwd": str(p)},
                rmd.parent,
                cwd=str(p),
            )
            topic_disp = p.name if is_ambig else inferred_line
            backbones.append(
                {
                    "topic": topic_disp,
                    "cwd": str(rmd.parent.resolve()),
                    "path": rp,
                    "title": title,
                    "line_count": len(lines),
                    "mandates": mandates_found,
                    "has_verified_chain": has_verified,
                    "updated_at": updated_iso,
                }
            )
    return backbones


LOOP_TIER_CATALOG: List[Dict[str, str]] = [
    {
        "tier": "direct",
        "badge": "0档 · 直通对话",
        "flow": "主会话直答 / 顺手小改（0 节点，不上树）",
        "when": "概念讨论、动机对齐、文献索引整理、单文件微调",
    },
    {
        "tier": "quick_code",
        "badge": "1档 · 代码门控闭环",
        "flow": "M → T → FP（失败则打回自修，免盲审 V）",
        "when": "写脚本跑数据、画图、日常编码调试与确定性校验",
    },
    {
        "tier": "explore",
        "badge": "2档 · 轻量探索闭环",
        "flow": "M → T-GEM / T（按需归档，免 FP 与盲审 V）",
        "when": "多源文献梳理、方案草推、无测试脚本的快速探索",
    },
    {
        "tier": "milestone",
        "badge": "3档 · 里程碑盲审闭环",
        "flow": "M → T(可并行) → FP → V(零历史盲审) → [返修] → INT",
        "when": "仅在新定理、核心判别结论拟正式写入主笔记或论文稿时启用",
    },
]


def _resolve_mandate_loop_tier(nodes: List[Dict[str, Any]], explicit_mode: str = "") -> Tuple[str, str]:
    mode = str(explicit_mode or "").strip().lower()
    if not mode or mode == "auto":
        for n in nodes:
            nm = str(n.get("loop_mode") or "").strip().lower()
            if nm and nm != "auto":
                mode = nm
                break
    has_v_or_int = any(n.get("kind") in ("blind_review", "integration") for n in nodes)
    has_fp = any(n.get("kind") == "fast_path_gate" for n in nodes)

    if has_v_or_int or mode == "milestone":
        return "milestone", "3档·里程碑闭环"
    if has_fp or mode == "quick_code":
        return "quick_code", "1档·代码门控闭环"
    return "explore", "2档·轻量探索闭环"


def _build_aitp_telemetry(
    all_nodes: List[Dict[str, Any]],
    all_active: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Compute AITP skill invocation metrics, 5-stage research cycle status, and research.md health."""
    skills_dir = Path(DEFAULT_SKILLS_DIR)
    skill_stats: Dict[str, Dict[str, Any]] = {}

    for item in AITP_SKILL_CATALOG:
        sname = item["name"]
        installed = (skills_dir / sname / "SKILL.md").exists()
        skill_stats[sname] = {
            **item,
            "installed": installed,
            "call_count": 0,
            "active_now": False,
            "last_step_id": None,
            "last_ts": "",
            "recent_steps": [],
        }

    for n in all_nodes:
        ts = n.get("finished_at") or n.get("started_at") or ""
        is_work = n.get("status") == "working"
        for sk in n.get("aitp_skills") or []:
            if sk not in skill_stats:
                skill_stats[sk] = {
                    "name": sk,
                    "group": "custom",
                    "phase": n.get("aitp_phase") or "research",
                    "label": sk,
                    "purpose": "Custom workspace skill",
                    "installed": (skills_dir / sk / "SKILL.md").exists(),
                    "call_count": 0,
                    "active_now": False,
                    "last_step_id": None,
                    "last_ts": "",
                    "recent_steps": [],
                }
            entry = skill_stats[sk]
            entry["call_count"] += 1
            if is_work:
                entry["active_now"] = True
            if n["id"] not in entry["recent_steps"]:
                entry["recent_steps"].append(n["id"])
                entry["recent_steps"] = entry["recent_steps"][-5:]
            if ts >= entry["last_ts"]:
                entry["last_ts"] = ts
                entry["last_step_id"] = n["id"]

    # Modular on-demand AITP & Superagent capabilities (NOT a mandatory 5-step checklist!)
    stage_specs = [
        ("memory", "🧭 记忆与立项 (Mandate)", "aitp-memory", ("mandate",), "按需触发：开启需追踪的任务时 (1/2/3档)"),
        ("research", "⚙️ 推演与实现 (Worker)", "aitp-research", ("gemini_ticket", "ticket", "ticket_reply"), "核心执行：单线或并行拆解工单 (1/2/3档)"),
        ("fast_path", "⚡ 零LLM硬门控 (Fast Path)", "fast_path_gate", ("fast_path_gate",), "按需挂载：有可执行脚本/测试/编译时 (1/3档)"),
        ("verify", "🔍 零历史盲审 (Blind Review)", "aitp-verify", ("blind_review",), "重武器按需：仅结论拟入主笔记/论文时 (仅3档)"),
        ("writing", "📝 主笔记收敛 (Integration)", "aitp-writing", ("integration",), "按需回写：核心结论或研究路线实质改变时"),
    ]
    cycle_stages: List[Dict[str, Any]] = []
    for st_key, st_title, primary_skill, kinds, trigger_hint in stage_specs:
        matching = [n for n in all_nodes if n["kind"] in kinds]
        working = [n for n in matching if n["status"] == "working"]
        failed = [n for n in matching if n["status"] in ("fail", "block", "revise", "authority_alert")]
        latest = matching[-1] if matching else None
        if working:
            st_state = "working"
        elif latest and latest["status"] in ("fail", "block", "revise", "authority_alert"):
            st_state = "attention"
        elif matching:
            st_state = "done"
        else:
            st_state = "pending"
        cycle_stages.append(
            {
                "stage": st_key,
                "title": st_title,
                "primary_skill": primary_skill,
                "trigger_hint": trigger_hint,
                "state": st_state,
                "count": len(matching),
                "failed_count": len(failed),
                "latest_id": latest["id"] if latest else None,
                "latest_status": latest["status"] if latest else None,
            }
        )

    cwds = [n.get("cwd") or "" for n in reversed(all_nodes)]
    backbones = _inspect_research_backbones(cwds)
    invoked_skills = sum(1 for s in skill_stats.values() if s["call_count"] > 0)
    total_invocations = sum(s["call_count"] for s in skill_stats.values())

    return {
        "skills_dir": str(skills_dir),
        "installed_count": sum(1 for s in skill_stats.values() if s["installed"]),
        "invoked_unique_count": invoked_skills,
        "total_skill_invocations": total_invocations,
        "loop_tiers": LOOP_TIER_CATALOG,
        "cycle_stages": cycle_stages,
        "skills": list(skill_stats.values()),
        "backbones": backbones,
    }


def _build_division_summary(
    all_nodes: List[Dict[str, Any]],
    all_active: List[Dict[str, Any]],
    codex_src: Optional[Dict[str, Any]] = None,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Build detailed 5-lane division-of-labor cards + global handoff/workload summary."""
    csrc = codex_src or inspect_codex_source()
    c_mod = str(csrc.get("default_model") or "gpt-6.2-sol")
    c_eff = str(csrc.get("default_reasoning_effort") or "high")
    avail_slugs = {m.get("slug") for m in (csrc.get("available_models") or [])}
    theory_codex = "gpt-6.3-astra" if "gpt-6.3-astra" in avail_slugs else c_mod
    code_codex = "gpt-6.2-sol" if "gpt-6.2-sol" in avail_slugs else c_mod
    lane_model_defaults: Dict[str, Tuple[str, str]] = {
        "router": (DEFAULT_GEMINI_MODEL, DEFAULT_GEMINI_EFFORT),
        "codex_worker": (f"{theory_codex} / {code_codex}", "推导 high·xhigh / 代码 medium"),
        "gemini_worker": ("gemini-4-hydrogen / carbon", "flash·high / pro·high"),
        "fast_path": ("0-LLM (bash/python)", "deterministic"),
        "blind_reviewer": (theory_codex, "high / xhigh"),
    }
    roster: List[Dict[str, Any]] = []
    gemini_runs = 0
    codex_runs = 0
    verify_runs = 0
    total_tokens = 0
    total_duration = 0.0
    violation_count = 0

    for n in all_nodes:
        total_tokens += int(n.get("tokens") or 0)
        total_duration += float(n.get("duration_seconds") or 0.0)
        if n["status"] == "authority_alert":
            violation_count += 1
        if n["lane"] in ("router", "gemini_worker"):
            gemini_runs += 1
        elif n["lane"] == "codex_worker":
            codex_runs += 1
        else:
            verify_runs += 1

    for ldef in LANE_DEFINITIONS:
        lkey = ldef["lane"]
        lnodes = [n for n in all_nodes if n["lane"] == lkey]
        working = [n for n in lnodes if n["status"] == "working"]
        latest = working[-1] if working else (lnodes[-1] if lnodes else None)

        lane_tokens = sum(int(n.get("tokens") or 0) for n in lnodes)
        lane_dur = round(sum(float(n.get("duration_seconds") or 0.0) for n in lnodes), 1)
        pass_cnt = sum(1 for n in lnodes if n["status"] in ("pass", "pass_with_caveats"))
        fail_cnt = sum(1 for n in lnodes if n["status"] in ("fail", "block", "revise", "authority_alert"))

        recent_files: List[str] = []
        for n in reversed(lnodes):
            for f in (n.get("changed_files") or []) + (n.get("target_files") or []):
                if f not in recent_files:
                    recent_files.append(f)
                if len(recent_files) >= 4:
                    break
            if len(recent_files) >= 4:
                break

        live_desc = ""
        if working:
            w = working[-1]
            live_desc = w.get("live_action") or w.get("response_preview") or "Executing..."
        elif latest:
            live_desc = (
                latest.get("review_summary")
                or latest.get("mandate_summary")
                or latest.get("response_preview", "").splitlines()[0]
                if latest.get("response_preview")
                else ""
            )[:140]

        def_m, def_e = lane_model_defaults.get(lkey, (c_mod, c_eff))
        roster.append(
            {
                **ldef,
                "default_model": def_m,
                "default_effort": def_e,
                "state": "working" if working else ("ready" if lnodes else "idle"),
                "active_count": len(working),
                "total_runs": len(lnodes),
                "pass_count": pass_cnt,
                "fail_count": fail_cnt,
                "tokens": lane_tokens,
                "duration_seconds": lane_dur,
                "latest_id": latest["id"] if latest else None,
                "latest_mandate": latest["mandate_id"] if latest else None,
                "latest_status": latest["status"] if latest else None,
                "latest_model": latest.get("worker_model") if latest else def_m,
                "latest_effort": latest.get("reasoning_effort") if latest else def_e,
                "latest_ts": (latest.get("finished_at") or latest.get("started_at")) if latest else None,
                "live_activity": live_desc,
                "owned_files": recent_files,
            }
        )

    # Determine current baton / handoff state from latest node (elastic loop-tier aware, never nagging!)
    if all_active:
        act = all_active[-1]
        baton_owner = f"🟢 正在运行: {act.get('worker_role', 'Worker')} [{act.get('id')}]"
        next_handoff = str(act.get("live_action") or "等待当前 Worker 完成输出")
    elif all_nodes:
        last = all_nodes[-1]
        lk = last["kind"]
        lst = last["status"]
        same_m_nodes = [
            n
            for n in all_nodes
            if n.get("mandate_id") == last.get("mandate_id") and n.get("spill_root") == last.get("spill_root")
        ]
        exp_mode = next(
            (str(n.get("loop_mode")).lower() for n in same_m_nodes if n.get("loop_mode") and n.get("loop_mode") != "auto"),
            "",
        )
        if lk == "mandate":
            baton_owner = f"⏳ Mandate [{last['id']}] 已立项，按需派发探索或代码工单"
            next_handoff = "派发轻量工单 (T-xx)；日常任务无需走满 5 步"
        elif lk in ("ticket", "ticket_reply", "gemini_ticket"):
            if lst == "pass":
                if exp_mode == "quick_code":
                    baton_owner = f"⚡ 代码工单 [{last['id']}] 已产出，待跑 0-LLM 硬门控"
                    next_handoff = f"对 [{last['id']}] 运行 fast_path_gate (FP-xx) 完成 1档闭环"
                elif exp_mode == "milestone":
                    baton_owner = f"⚡ 里程碑工单 [{last['id']}] 已产出，进入核验环节"
                    next_handoff = f"先运行 fast_path_gate，通过后再发起零历史盲审 (V-xx)"
                else:
                    baton_owner = f"✅ 2档轻量探索闭环完成: [{last['id']}] 已交付"
                    next_handoff = "轻量探索已可直接收尾；若有测试脚本可按需挂 FP 门控 (免盲审)"
            else:
                baton_owner = f"🔴 Worker [{last['id']}] 异常/受阻"
                next_handoff = "使用 codex_reply 修复或由 Router 调整方案"
        elif lk == "fast_path_gate":
            if lst == "pass":
                if exp_mode == "milestone":
                    baton_owner = f"🔍 硬门控 [{last['id']}] 已通过 · 里程碑档继续盲审"
                    next_handoff = "调用 codex_blind_review (V-xx) 进行零历史独立二读"
                else:
                    baton_owner = f"✅ 1档代码门控闭环完成: [{last['id']}] 校验全绿"
                    next_handoff = "日常代码/数值任务已闭环，无需盲审；仅结论拟正式入主笔记时再按需挂 V-xx"
            else:
                baton_owner = f"↩️ Fast Path [{last['id']}] 未通过，打回自修中"
                next_handoff = "通过 codex_reply 把失败日志打回原 Worker 自修"
        elif lk == "blind_review":
            if lst in ("pass", "pass_with_caveats"):
                baton_owner = f"👑 里程碑盲审 [{last['id']}] ({lst}) 放行，可收敛回写"
                next_handoff = "由 Gemini Router 按需将定论写入主笔记 (INT-xx)"
            else:
                baton_owner = f"⚠️ 盲审 [{last['id']}] 抓出问题 ({lst})"
                next_handoff = "触发源头返修小闭环修复 blocking/important 项"
        elif lk == "integration":
            baton_owner = f"✅ 3档里程碑闭环完成: [{last['mandate_id']}] 已收敛回写主笔记"
            next_handoff = "全套核验与回写已收尾，可自由继续对话或开启下一任务"
        else:
            baton_owner = f"就绪 · 最近步骤 [{last['id']}]"
            next_handoff = "等待新指令"
    else:
        baton_owner = "待命 · 尚无运行记录"
        next_handoff = "在对话中发起科研/工程任务即可自动激活全链路追踪"

    denom = max(1, gemini_runs + codex_runs + verify_runs)
    collab_summary = {
        "baton_owner": baton_owner,
        "next_handoff": next_handoff,
        "gemini_runs": gemini_runs,
        "codex_compute_runs": codex_runs,
        "verify_and_gate_runs": verify_runs,
        "gemini_pct": round(100 * gemini_runs / denom),
        "codex_pct": round(100 * codex_runs / denom),
        "verify_pct": max(0, 100 - round(100 * gemini_runs / denom) - round(100 * codex_runs / denom)),
        "total_tokens": total_tokens,
        "total_duration_seconds": round(total_duration, 1),
        "authority_violations_count": violation_count,
    }
    return roster, collab_summary


def _format_wall_clock(iso_ts: str) -> str:
    if not iso_ts:
        return "—"
    m = re.search(r"T(\d{2}:\d{2}:\d{2})", iso_ts)
    return m.group(1) if m else iso_ts[-8:]


def _build_mandate_logic_tree(mandate: Dict[str, Any]) -> Dict[str, Any]:
    """
    Construct a causal logic & timeline tree + 2D Fork-Join DAG layout for a Mandate.

    Handles:
      - Parallel worker fan-out (1 Mandate -> N sibling Tickets)
      - Sequential verification gates (Ticket -> Fast Path -> Blind Review)
      - Self-repair loops (Failed Fast Path -> Codex Reply -> Retry Fast Path)
      - Multi-branch Router convergence (N verified leaf branches -> ⑃ Integration)
    """
    nodes: List[Dict[str, Any]] = mandate.get("nodes") or []
    if not nodes:
        return {"tree_rows": [], "dag": {"max_col": 0, "max_row": 0, "nodes": [], "edges": []}}

    # 1) Compute timeline base epoch (using earliest non-backfilled timestamp)
    exec_epochs = [
        ep
        for n in nodes
        if n.get("kind") not in ("mandate", "integration")
        for ep in (_parse_iso_epoch(n.get("started_at") or n.get("finished_at") or ""),)
        if ep is not None
    ]
    all_epochs = [
        ep
        for n in nodes
        for ep in (_parse_iso_epoch(n.get("started_at") or n.get("finished_at") or ""),)
        if ep is not None
    ]
    t_base = min(exec_epochs) if exec_epochs else (min(all_epochs) if all_epochs else time.time())

    nodes_by_id: Dict[str, Dict[str, Any]] = {n["id"]: n for n in nodes}
    root_id: Optional[str] = next((n["id"] for n in nodes if n.get("kind") == "mandate"), None)

    seen_ids: List[str] = []
    children_map: Dict[Optional[str], List[str]] = {None: []}
    parent_of: Dict[str, Optional[str]] = {}
    merge_parents_of: Dict[str, List[str]] = {}
    edge_kind_of: Dict[str, str] = {}

    latest_gate_for_ticket: Dict[str, str] = {}
    latest_node_for_thread: Dict[str, str] = {}

    def _add_child(pid: Optional[str], cid: str) -> None:
        children_map.setdefault(pid, [])
        if cid not in children_map[pid]:
            children_map[pid].append(cid)
        children_map.setdefault(cid, [])

    def _creates_cycle(child_id: str, candidate_parent: Optional[str]) -> bool:
        cur = candidate_parent
        visited: set[str] = {child_id}
        while cur:
            if cur in visited:
                return True
            visited.add(cur)
            cur = parent_of.get(cur)
        return False

    # First pass: non-integration nodes so all work/gate/review branches build their full chains first
    non_int_nodes = [n for n in nodes if str(n.get("kind")) != "integration"]
    int_nodes = [n for n in nodes if str(n.get("kind")) == "integration"]

    for n in non_int_nodes:
        nid = n["id"]
        kind = str(n.get("kind") or "ticket")
        exp_parent = n.get("parent_ticket_id")
        if exp_parent not in nodes_by_id or exp_parent == nid:
            exp_parent = None

        p: Optional[str] = None
        ek = "dispatch"

        if kind == "mandate":
            if nid == root_id:
                p = None
                ek = "root"
            else:
                p = root_id if root_id in seen_ids else None
                ek = "dispatch"

        elif kind in ("ticket", "gemini_ticket"):
            if exp_parent:
                p = exp_parent
            else:
                prev_id = seen_ids[-1] if seen_ids else None
                prev_node = nodes_by_id.get(prev_id) if prev_id else None
                if (
                    prev_id
                    and prev_node
                    and len(children_map.get(prev_id, [])) == 0
                    and (
                        (prev_node.get("kind") == "fast_path_gate" and prev_node.get("status") == "fail")
                        or (prev_node.get("kind") == "blind_review" and prev_node.get("status") in ("revise", "block"))
                    )
                ):
                    p = prev_id
                elif (
                    root_id is None
                    and prev_id
                    and prev_node
                    and len(children_map.get(prev_id, [])) == 0
                    and prev_node.get("kind") in ("fast_path_gate", "blind_review")
                ):
                    # Rootless multi-round Mandate (no M-xx node): chain sequential follow-up round under prior gate
                    prev_fin = _parse_iso_epoch(prev_node.get("finished_at") or prev_node.get("started_at") or "")
                    cur_st = _parse_iso_epoch(n.get("started_at") or n.get("finished_at") or "")
                    if prev_fin is None or cur_st is None or cur_st >= (prev_fin - 1.0):
                        p = prev_id
                    else:
                        p = None
                else:
                    p = root_id if root_id in nodes_by_id else None
            p_node = nodes_by_id.get(p) if p else None
            if (
                p_node
                and (
                    p_node.get("kind") == "blind_review"
                    or (p_node.get("kind") == "fast_path_gate" and p_node.get("status") == "fail")
                )
            ) or re.search(r"-R\d+$", nid):
                ek = "repair"
            else:
                ek = "dispatch"

        elif kind == "fast_path_gate":
            if exp_parent:
                prev_gate = latest_gate_for_ticket.get(exp_parent)
                if prev_gate and prev_gate in nodes_by_id and nodes_by_id[prev_gate].get("status") == "fail":
                    p = prev_gate
                else:
                    p = exp_parent
            else:
                p = next(
                    (
                        sid
                        for sid in reversed(seen_ids)
                        if nodes_by_id[sid].get("kind") in ("ticket_reply", "ticket", "gemini_ticket")
                    ),
                    root_id if root_id in nodes_by_id else None,
                )
            ek = "gate"
            if exp_parent:
                latest_gate_for_ticket[exp_parent] = nid
            if p:
                latest_gate_for_ticket[p] = nid
                p_thread = nodes_by_id[p].get("thread_id")
                if p_thread:
                    latest_node_for_thread[str(p_thread)] = nid

        elif kind == "ticket_reply":
            th = str(n.get("thread_id") or "")
            if exp_parent:
                p = latest_gate_for_ticket.get(exp_parent, exp_parent)
            elif th and th in latest_node_for_thread and latest_node_for_thread[th] in nodes_by_id:
                p = latest_node_for_thread[th]
            else:
                p = next(
                    (
                        sid
                        for sid in reversed(seen_ids)
                        if nodes_by_id[sid].get("kind") == "fast_path_gate"
                        and nodes_by_id[sid].get("status") == "fail"
                    ),
                    next(
                        (
                            sid
                            for sid in reversed(seen_ids)
                            if nodes_by_id[sid].get("kind") in ("ticket", "ticket_reply")
                        ),
                        root_id if root_id in nodes_by_id else None,
                    ),
                )
            ek = "repair"

        elif kind == "blind_review":
            if exp_parent:
                p = latest_gate_for_ticket.get(exp_parent, exp_parent)
            else:
                p = next(
                    (
                        sid
                        for sid in reversed(seen_ids)
                        if nodes_by_id[sid].get("kind") == "fast_path_gate"
                        and nodes_by_id[sid].get("status") == "pass"
                    ),
                    next(
                        (
                            sid
                            for sid in reversed(seen_ids)
                            if nodes_by_id[sid].get("kind") in ("ticket", "ticket_reply", "gemini_ticket")
                        ),
                        root_id if root_id in nodes_by_id else None,
                    ),
                )
            ek = "review"

        else:
            p = exp_parent or (seen_ids[-1] if seen_ids else None)
            ek = "note"

        if _creates_cycle(nid, p):
            p = root_id if (root_id and root_id != nid) else None

        parent_of[nid] = p
        edge_kind_of[nid] = ek
        _add_child(p, nid)
        seen_ids.append(nid)

        th_now = n.get("thread_id")
        if th_now:
            latest_node_for_thread[str(th_now)] = nid

    def _is_tree_ancestor(anc_id: str, desc_id: str) -> bool:
        cur = parent_of.get(desc_id)
        visited: set[str] = set()
        while cur and cur not in visited:
            if cur == anc_id:
                return True
            visited.add(cur)
            cur = parent_of.get(cur)
        return False

    # Second pass: integration merge nodes attach after all work/verify leaf branches are complete
    for n in int_nodes:
        nid = n["id"]
        valid_exp = [pid for pid in (n.get("parent_ids") or []) if pid in nodes_by_id and pid != nid]
        leaves = [
            sid
            for sid in seen_ids
            if sid != root_id
            and nodes_by_id[sid].get("kind") != "integration"
            and len(children_map.get(sid, [])) == 0
        ]
        raw_merged = list(dict.fromkeys(valid_exp + leaves)) if len(leaves) > 1 else (
            valid_exp or leaves or ([root_id] if root_id in nodes_by_id else [])
        )
        # Transitive reduction: drop any upstream ancestor that already flows into a downstream node in raw_merged
        # so merge wires connect ONLY from true branch tips and never slice diagonally through intermediate blocks!
        merged = [
            cand
            for cand in raw_merged
            if not any(other != cand and _is_tree_ancestor(cand, other) for other in raw_merged)
        ] or raw_merged
        # When converging multiple parallel branches, place under root_id as the final closing child
        # so all parallel branches render cleanly above the final convergence node.
        if len(merged) > 1 and root_id and root_id in nodes_by_id:
            p = root_id
        else:
            p = merged[-1] if merged else (root_id if root_id in nodes_by_id else None)
        if _creates_cycle(nid, p):
            p = root_id if (root_id and root_id != nid) else None
        merge_parents_of[nid] = merged
        parent_of[nid] = p
        edge_kind_of[nid] = "merge"
        _add_child(p, nid)
        seen_ids.append(nid)

    # Compute timeline offsets on nodes
    for n in nodes:
        ep = _parse_iso_epoch(n.get("started_at") or n.get("finished_at") or "")
        if n.get("kind") == "mandate" and exec_epochs and ep and ep > min(exec_epochs):
            offset_s = 0.0
        else:
            offset_s = round(max(0.0, (ep - t_base)), 1) if ep is not None else 0.0
        n["offset_seconds"] = offset_s
        n["wall_time"] = _format_wall_clock(n.get("started_at") or n.get("finished_at") or "")
        n["logical_parent_id"] = parent_of.get(n["id"])
        n["merged_from_ids"] = merge_parents_of.get(n["id"], [])
        n["edge_kind"] = edge_kind_of.get(n["id"], "dispatch")

        # Build plain-Chinese, human-friendly step label for the Block header (zero internal IDs!)
        ek_now = n["edge_kind"]
        lp_id = n["logical_parent_id"]
        p_node = nodes_by_id.get(lp_id) if lp_id else None
        merged_ids = n["merged_from_ids"]
        work_siblings = [
            cid
            for cid in (children_map.get(lp_id, []) if lp_id else [])
            if not (nodes_by_id[cid].get("kind") == "integration" and len(merge_parents_of.get(cid, [])) > 1)
        ]
        is_proj_node = n.get("track_kind") == "project"
        if n.get("kind") == "mandate" and lp_id is None:
            n["logic_tag"] = "🎯 本轮目标"
        elif n.get("kind") == "integration":
            if len(merged_ids) > 1:
                n["logic_tag"] = f"🏁 汇总 {len(merged_ids)} 条分支"
            else:
                n["logic_tag"] = "🏁 汇总定稿"
        elif ek_now == "repair":
            if p_node and p_node.get("kind") == "blind_review":
                n["logic_tag"] = "🔧 按审稿修改"
            else:
                n["logic_tag"] = "🔧 修复问题"
        elif n.get("kind") == "fast_path_gate":
            if p_node and p_node.get("kind") == "fast_path_gate":
                n["logic_tag"] = "🛡️ 重新检查"
            else:
                n["logic_tag"] = "🛡️ 自动检查"
        elif n.get("kind") == "blind_review":
            n["logic_tag"] = "🔍 代码审查" if is_proj_node else "🔍 独立审稿"
        elif n.get("kind") == "note":
            n["logic_tag"] = "📝 调研记录"
        elif len(work_siblings) > 1:
            idx_sib = work_siblings.index(n["id"]) + 1 if n["id"] in work_siblings else 1
            n["logic_tag"] = f"⑂ 并行分工 {idx_sib}/{len(work_siblings)}"
        elif n.get("lane") == "codex_worker":
            n["logic_tag"] = "⚙️ 编码实现" if is_proj_node else "🔬 推导与计算"
        else:
            n["logic_tag"] = "⚙️ 执行修改"

        # Mark explicit sub-loop closure milestones so small finished loops show clear notes on the graph
        if ek_now == "repair" and n.get("status") == "pass":
            origin = "盲审返修" if (p_node and p_node.get("kind") == "blind_review") else "门控自修"
            n["subloop_note"] = f"⟳ {origin}小闭环完成：{n.get('outcome_line') or '问题已修复收敛'}"
        elif (
            n.get("kind") == "fast_path_gate"
            and n.get("status") == "pass"
            and p_node
            and edge_kind_of.get(p_node["id"]) == "repair"
        ):
            n["subloop_note"] = f"⟳ 自修验证小闭环通过：{n.get('outcome_line') or '复测全绿'}"
        else:
            n["subloop_note"] = ""

    # 2) DFS Pre-order traversal for structured tree rows
    tree_rows: List[Dict[str, Any]] = []

    def _dfs_rows(nid: str, depth: int, guides: List[bool], is_last: bool) -> None:
        n = nodes_by_id[nid]
        kids = children_map.get(nid, [])
        tree_rows.append(
            {
                "id": nid,
                "depth": depth,
                "guides": list(guides),
                "is_last": is_last,
                "children_ids": list(kids),
                "child_count": len(kids),
                "is_fork": len(kids) > 1,
                "edge_kind": edge_kind_of.get(nid, "dispatch"),
                "parent_id": parent_of.get(nid),
                "merged_from": merge_parents_of.get(nid, []),
                "offset_seconds": n["offset_seconds"],
                "wall_time": n["wall_time"],
            }
        )
        for idx, cid in enumerate(kids):
            last_child = idx == (len(kids) - 1)
            next_guides = guides + ([] if depth == 0 else [not is_last])
            _dfs_rows(cid, depth + 1, next_guides, last_child)

    top_roots = children_map.get(None, [])
    for r_idx, rid in enumerate(top_roots):
        _dfs_rows(rid, 0, [], r_idx == (len(top_roots) - 1))

    # 3) 2D Fork-Join DAG coordinates (col = logical depth, row = parallel branch swimlane)
    col_of: Dict[str, int] = {}
    row_of: Dict[str, float] = {}
    next_leaf_row = 0

    def _assign_cols(nid: str, c: int) -> None:
        col_of[nid] = max(col_of.get(nid, 0), c)
        for cid in children_map.get(nid, []):
            _assign_cols(cid, c + 1)

    for rid in top_roots:
        _assign_cols(rid, 0)

    # Push multi-parent merge nodes to the right of ALL their merged upstream branches
    for nid, mparents in merge_parents_of.items():
        if len(mparents) > 1:
            max_p_col = max((col_of.get(mp, 0) for mp in mparents), default=0)
            col_of[nid] = max(col_of.get(nid, 0), max_p_col + 1)

    def _assign_rows(nid: str) -> float:
        nonlocal next_leaf_row
        # Exclude multi-branch integration nodes when allocating parallel worker swimlanes
        work_kids = [
            cid
            for cid in children_map.get(nid, [])
            if not (nodes_by_id[cid].get("kind") == "integration" and len(merge_parents_of.get(cid, [])) > 1)
        ]
        if not work_kids:
            r = float(next_leaf_row)
            next_leaf_row += 1
            row_of[nid] = r
            return r
        child_rows = [_assign_rows(cid) for cid in work_kids]
        r = round((child_rows[0] + child_rows[-1]) / 2.0, 2)
        row_of[nid] = r
        return r

    for rid in top_roots:
        _assign_rows(rid)

    # Place multi-parent integration nodes at the vertical center of all branches they merge
    for nid, mparents in merge_parents_of.items():
        if nid not in row_of or len(mparents) > 1:
            valid_rows = [row_of[mp] for mp in mparents if mp in row_of]
            row_of[nid] = round(sum(valid_rows) / len(valid_rows), 2) if valid_rows else 0.0

    # Enforce strict per-depth-level horizontal separation (min delta_row >= 1.0 at identical col)
    by_col: Dict[int, List[str]] = {}
    for nid, c_val in col_of.items():
        by_col.setdefault(c_val, []).append(nid)
    for c_nodes in by_col.values():
        if len(c_nodes) <= 1:
            continue
        c_nodes.sort(key=lambda x: (row_of.get(x, 0.0), x))
        for idx in range(1, len(c_nodes)):
            prev_r = row_of.get(c_nodes[idx - 1], 0.0)
            cur_r = row_of.get(c_nodes[idx], 0.0)
            if cur_r - prev_r < 1.0:
                row_of[c_nodes[idx]] = round(prev_r + 1.0, 2)

    dag_nodes = []
    dag_edges = []
    for n in nodes:
        nid = n["id"]
        dag_nodes.append(
            {
                "id": nid,
                "kind": n["kind"],
                "lane": n["lane"],
                "status": n["status"],
                "worker_role": n["worker_role"],
                "worker_model": n["worker_model"],
                "reasoning_effort": n.get("reasoning_effort") or "",
                "col": col_of.get(nid, 0),
                "row": row_of.get(nid, 0.0),
                "offset_seconds": n["offset_seconds"],
                "duration_seconds": n.get("duration_seconds") or 0,
                "wall_time": n["wall_time"],
            }
        )
        mparents = merge_parents_of.get(nid, [])
        if len(mparents) > 1:
            for mp in mparents:
                dag_edges.append(
                    {
                        "from": mp,
                        "to": nid,
                        "kind": "merge",
                        "is_active": n.get("status") == "working",
                    }
                )
        elif parent_of.get(nid):
            dag_edges.append(
                {
                    "from": parent_of[nid],
                    "to": nid,
                    "kind": edge_kind_of.get(nid, "dispatch"),
                    "is_active": n.get("status") == "working",
                }
            )

    max_col = max((dn["col"] for dn in dag_nodes), default=0)
    max_row = max((dn["row"] for dn in dag_nodes), default=0.0)
    return {
        "root_ids": list(top_roots),
        "tree_rows": tree_rows,
        "dag": {
            "max_col": max_col,
            "max_row": max_row,
            "branch_count": max(1, next_leaf_row),
            "nodes": dag_nodes,
            "edges": dag_edges,
        },
    }


def _build_mandate_loop_summary(mandate: Dict[str, Any]) -> Dict[str, Any]:
    """Summarize elastic loop tier, completion status, sub-loops closed, and deliverables."""
    nodes: List[Dict[str, Any]] = mandate.get("nodes") or []
    cwd = str(mandate.get("cwd") or "")
    mid = str(mandate.get("mandate_id") or "M-00")
    loop_tier, tier_badge = _resolve_mandate_loop_tier(nodes, str(mandate.get("loop_mode") or ""))

    has_working = any(n.get("status") == "working" for n in nodes)
    # Only count UNRESOLVED leaf failures (historical failed gates already superseded by a passing retry do not block closure!)
    parent_refs = {n.get("logical_parent_id") for n in nodes if n.get("logical_parent_id")}
    unresolved_failures = [
        n
        for n in nodes
        if n.get("status") in ("fail", "block", "authority_alert") and n.get("id") not in parent_refs
    ]
    has_failure = len(unresolved_failures) > 0
    worker_nodes = [n for n in nodes if n.get("kind") in ("ticket", "ticket_reply", "gemini_ticket")]
    int_nodes = [n for n in nodes if n.get("kind") == "integration" and n.get("status") == "pass"]
    rev_nodes = [n for n in nodes if n.get("kind") == "blind_review"]
    fp_nodes = [n for n in nodes if n.get("kind") == "fast_path_gate"]
    repair_nodes = [n for n in nodes if n.get("edge_kind") == "repair"]

    deliverables: List[str] = []
    for n in nodes:
        for f in (n.get("changed_files") or []):
            rel = _relativize_text_paths(str(f), cwd)
            if rel and rel not in deliverables:
                deliverables.append(rel)

    loops_completed: List[str] = []
    branch_cnt = int(mandate.get("branch_count") or 1)
    if branch_cnt > 1:
        loops_completed.append(f"⑂ {branch_cnt} 路并行")
    if fp_nodes:
        last_fp = fp_nodes[-1]
        if last_fp.get("status") == "pass":
            loops_completed.append("✓ 自动检查通过")
        else:
            loops_completed.append("✗ 检查未通过")
    if rev_nodes:
        last_rev = rev_nodes[-1]
        v = str(last_rev.get("verdict") or last_rev.get("status") or "")
        if v in ("pass", "pass_with_caveats"):
            loops_completed.append("✓ 独立审稿通过")
        elif repair_nodes:
            loops_completed.append("🔧 审稿意见已修完")
        else:
            loops_completed.append("⚠ 审稿待修改")
    elif repair_nodes:
        loops_completed.append("🔧 问题已修复")

    # Build a meaningful human summary of what THIS loop actually achieved (never echo generic '检查通过' gate slogans!)
    substantive_text = ""
    if int_nodes:
        substantive_text = str(int_nodes[-1].get("outcome_line") or int_nodes[-1].get("response_preview") or "")
    elif has_failure:
        bad = unresolved_failures[-1]
        substantive_text = str(bad.get("outcome_line") or bad.get("goal_line") or "")
    elif worker_nodes:
        last_w = worker_nodes[-1]
        w_goal = str(last_w.get("goal_line") or "").strip()
        w_out = str(last_w.get("outcome_line") or "").strip()
        if w_goal and w_out and w_out not in w_goal:
            substantive_text = f"{w_goal}；{w_out}"
        else:
            substantive_text = w_out or w_goal
    if not substantive_text:
        last_n = nodes[-1] if nodes else {}
        substantive_text = str(mandate.get("summary") or last_n.get("goal_line") or last_n.get("outcome_line") or "本轮步骤已执行完毕")

    default_conc = _clean_human_line(substantive_text, cwd=cwd, max_len=142)
    last_n = nodes[-1] if nodes else {}

    if has_working:
        act = next((n for n in reversed(nodes) if n.get("status") == "working"), last_n)
        conclusion = _clean_human_line(
            f"当前正在执行：{act.get('goal_line') or act.get('outcome_line') or ''}",
            cwd=cwd,
            max_len=135,
        )
        is_closed = False
        status = "working"
        title = f"⏳ 正在进行 · {mid}"
    elif loop_tier == "milestone":
        is_proj_track = mandate.get("track_kind") == "project"
        if int_nodes:
            loops_completed.append("✅ 已汇总定稿" if is_proj_track else "✅ 已写入主笔记")
            conclusion = default_conc
            is_closed = True
            status = "closed"
            title = f"✅ 里程碑定稿 · {mid}"
        elif rev_nodes and rev_nodes[-1].get("status") in ("pass", "pass_with_caveats") and not has_failure:
            conclusion = default_conc
            is_closed = True
            status = "closed"
            title = f"✅ 审稿通过 · {mid}"
        else:
            conclusion = default_conc
            is_closed = False
            status = "partial"
            title = f"⚠️ 待继续处理 · {mid}" if has_failure else f"📌 推进中 · {mid}"
    elif loop_tier == "quick_code":
        if fp_nodes and fp_nodes[-1].get("status") == "pass" and not has_failure:
            conclusion = default_conc
            is_closed = True
            status = "closed"
            title = f"✅ 本轮完成 · {mid}"
        else:
            conclusion = default_conc
            is_closed = False
            status = "partial"
            title = f"⚠️ 检查未过待修 · {mid}" if has_failure else f"⏳ 待检查收尾 · {mid}"
    else:
        # 2档 · 轻量探索闭环 (explore): closes cleanly right after worker ticket(s) succeed!
        if worker_nodes and not has_failure:
            conclusion = default_conc
            is_closed = True
            status = "closed"
            title = f"✅ 本轮完成 · {mid}"
        else:
            conclusion = default_conc
            is_closed = False
            status = "partial"
            title = f"⚠️ 执行受阻 · {mid}" if has_failure else f"⏳ 待执行 · {mid}"

    return {
        "loop_tier": loop_tier,
        "tier_badge": tier_badge,
        "is_closed": is_closed,
        "status": status,
        "title": title,
        "conclusion": conclusion,
        "loops_completed": loops_completed,
        "deliverables": deliverables[:6],
    }


def get_board_snapshot(
    *,
    spill_root: Optional[str] = None,
    mandate_id: Optional[str] = None,
    max_nodes: int = 80,
) -> Dict[str, Any]:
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

    codex_src = inspect_codex_source()
    all_nodes: List[Dict[str, Any]] = []
    all_active: List[Dict[str, Any]] = []
    for tp in target_paths:
        n_list, a_list = _load_nodes_from_root(tp, codex_src)
        all_nodes.extend(n_list)
        all_active.extend(a_list)

    if mandate_id:
        all_nodes = [n for n in all_nodes if n.get("mandate_id") == mandate_id]
        all_active = [a for a in all_active if a.get("mandate_id") == mandate_id]

    indexed_nodes = list(enumerate(all_nodes))
    indexed_nodes.sort(
        key=lambda pair: (
            0 if pair[1].get("kind") == "mandate" else (2 if pair[1].get("kind") == "integration" else 1),
            pair[1].get("started_at") or pair[1].get("finished_at") or "",
            pair[0],
        )
    )
    all_nodes = [pair[1] for pair in indexed_nodes]
    if len(all_nodes) > max_nodes:
        all_nodes = all_nodes[-max_nodes:]

    # Step 1: Group nodes by (spill_root, mandate_id) so a single Mandate never splits across labels,
    # then unify the Mandate's canonical research_line and propagate to all sibling steps & active runs.
    raw_mandates: Dict[str, List[Dict[str, Any]]] = {}
    for n in all_nodes:
        raw_key = f"{n['spill_root']}::{n['mandate_id']}" if selected == "ALL" else n["mandate_id"]
        raw_mandates.setdefault(raw_key, []).append(n)

    resolved_mandate_line: Dict[Tuple[str, str], Tuple[str, str, bool]] = {}
    for m_nodes in raw_mandates.values():
        exp_node = next(
            (n for n in m_nodes if n.get("kind") == "mandate" and n.get("explicit_research_line")),
            None,
        ) or next(
            (n for n in m_nodes if n.get("explicit_research_line")),
            None,
        )
        if exp_node:
            u_line = str(exp_node["explicit_research_line"])
            u_tk = str(exp_node.get("track_kind") or "research")
            u_ambig = False
        else:
            root_non_ambig = next(
                (
                    n
                    for n in m_nodes
                    if n.get("kind") == "mandate"
                    and not n.get("research_line_ambiguous")
                    and n.get("research_line")
                ),
                None,
            )
            child_real = next(
                (
                    n
                    for n in m_nodes
                    if not n.get("research_line_ambiguous")
                    and n.get("research_line")
                    and n.get("research_line") != SYSTEM_TEST_RESEARCH_LINE
                ),
                None,
            )
            child_any = next(
                (
                    n
                    for n in m_nodes
                    if not n.get("research_line_ambiguous") and n.get("research_line")
                ),
                None,
            )
            chosen_n = root_non_ambig or child_real or child_any
            if chosen_n:
                u_line = str(chosen_n["research_line"])
                u_tk = str(chosen_n.get("track_kind") or "research")
                u_ambig = False
            else:
                u_line = str(m_nodes[0].get("research_line") or AMBIGUOUS_RESEARCH_LINE)
                u_tk = str(m_nodes[0].get("track_kind") or "ambiguous")
                u_ambig = bool(m_nodes[0].get("research_line_ambiguous", u_line == AMBIGUOUS_RESEARCH_LINE))

        for n in m_nodes:
            n["research_line"] = u_line
            n["topic_label"] = u_line
            n["track_kind"] = u_tk
            n["research_line_ambiguous"] = u_ambig
            resolved_mandate_line[(n["spill_root"], n["mandate_id"])] = (u_line, u_tk, u_ambig)

    for act in all_active:
        act_root = str(act.get("spill_root") or "")
        act_mid = str(act.get("mandate_id") or "")
        matched = resolved_mandate_line.get((act_root, act_mid))
        if not matched:
            matched = next(
                (val for (sr, mid), val in resolved_mandate_line.items() if mid == act_mid),
                None,
            )
        if matched:
            act["topic_label"] = matched[0]
            act["research_line"] = matched[0]
            act["track_kind"] = matched[1]
        elif not act.get("topic_label"):
            r_l, r_tk, _, _ = infer_track(act, Path(act_root or DEFAULT_SPILL_ROOT), str(act.get("cwd") or ""))
            act["topic_label"] = r_l
            act["research_line"] = r_l
            act["track_kind"] = r_tk

    roster, collab_summary = _build_division_summary(all_nodes, all_active, codex_src)
    aitp_telemetry = _build_aitp_telemetry(all_nodes, all_active)

    mandates_map: Dict[str, Dict[str, Any]] = {}
    for n in all_nodes:
        mid = n["mandate_id"]
        g_key = f"{n['topic_label']}::{n['spill_root']}::{mid}" if selected == "ALL" else mid
        if g_key not in mandates_map:
            mandates_map[g_key] = {
                "group_key": g_key,
                "mandate_id": mid,
                "topic_label": n["topic_label"],
                "research_line": n["research_line"],
                "track_kind": n.get("track_kind") or "research",
                "research_line_ambiguous": bool(n.get("research_line_ambiguous")),
                "spill_root": n["spill_root"],
                "cwd": n["cwd"],
                "summary": "",
                "loop_mode": "",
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
        if n.get("loop_mode") and (n["kind"] == "mandate" or not m["loop_mode"]):
            m["loop_mode"] = n["loop_mode"]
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

    for m in mandates_map.values():
        logic = _build_mandate_logic_tree(m)
        m["root_ids"] = logic["root_ids"]
        m["tree_rows"] = logic["tree_rows"]
        m["dag"] = logic["dag"]
        m["branch_count"] = logic["dag"]["branch_count"]
        m["loop_summary"] = _build_mandate_loop_summary(m)
        m["loop_tier"] = m["loop_summary"]["loop_tier"]
        m["tier_badge"] = m["loop_summary"]["tier_badge"]

    mandates = sorted(
        mandates_map.values(),
        key=lambda m: (
            1 if any(n.get("status") == "working" for n in m["nodes"]) else 0,
            0 if m["research_line"] == SYSTEM_TEST_RESEARCH_LINE else 1,
            m["updated_at"],
        ),
        reverse=True,
    )
    topics_acc: Dict[str, Dict[str, Any]] = {}
    for m in mandates:
        tshort = str(m["research_line"] or m["topic_label"]).strip() or AMBIGUOUS_RESEARCH_LINE
        tk = str(m.get("track_kind") or "research")
        m_act = sum(1 for n in m["nodes"] if n.get("status") == "working")
        if tshort not in topics_acc:
            topics_acc[tshort] = {
                "topic": tshort,
                "topic_label": tshort,
                "track_kind": tk,
                "is_test_topic": tk == "system_test" or tshort == SYSTEM_TEST_RESEARCH_LINE,
                "is_ambiguous": tk == "ambiguous" or tshort == AMBIGUOUS_RESEARCH_LINE,
                "mandate_count": 0,
                "node_count": 0,
                "active_count": 0,
                "updated_at": "",
            }
        te = topics_acc[tshort]
        if tk == "project" and te["track_kind"] not in ("research",):
            te["track_kind"] = "project"
        te["mandate_count"] += 1
        te["node_count"] += len(m["nodes"])
        te["active_count"] += m_act
        if m["updated_at"] >= te["updated_at"]:
            te["updated_at"] = m["updated_at"]
    topics_list = sorted(
        topics_acc.values(),
        key=lambda t: (
            1 if t["active_count"] > 0 else 0,
            1 if t["is_ambiguous"] else 0,
            0 if t["is_test_topic"] else 1,
            t["updated_at"],
        ),
        reverse=True,
    )

    timeline = sorted(
        all_nodes,
        key=lambda n: (1 if n.get("status") == "working" else 0, n.get("finished_at") or n.get("started_at") or ""),
        reverse=True,
    )[:40]

    return {
        "generated_at": utc_now(),
        "selected_root": selected,
        "roots": roots,
        "topics": topics_list,
        "available_research_lines": discover_research_lines(),
        "available_project_tracks": discover_project_tracks(),
        "codex_source": codex_src,
        "gemini_default": {
            "model": DEFAULT_GEMINI_MODEL,
            "reasoning_effort": DEFAULT_GEMINI_EFFORT,
            "fleet": GEMINI_MODEL_FLEET,
        },
        "active_count": len(all_active),
        "active_runs": all_active,
        "total_nodes": len(all_nodes),
        "collab_summary": collab_summary,
        "roster": roster,
        "aitp": aitp_telemetry,
        "papers_hub": get_papers_hub_snapshot(),
        "mandates": mandates,
        "timeline": timeline,
    }


# ---------------------------------------------------------------------------
# Long-Term Paper & Thesis Lifecycle Hub (Canonical Slots + Dirty Cascade + Locks)
# ---------------------------------------------------------------------------


def _normalize_cross_os_path(raw_path: str) -> str:
    s = str(raw_path or "").strip()
    if not s:
        return ""
    m_win = re.match(r"^([A-Za-z]):[\\/](.*)$", s)
    if m_win and os.name != "nt":
        drive = m_win.group(1).lower()
        rest = m_win.group(2).replace("\\", "/")
        mnt_candidate = Path(f"/mnt/{drive}/{rest}")
        if mnt_candidate.parent.exists() or Path(f"/mnt/{drive}").exists():
            return str(mnt_candidate)
    return s


def _probe_disk_path(raw_path: str) -> Dict[str, Any]:
    norm = _normalize_cross_os_path(raw_path)
    if not norm:
        return {
            "path": "",
            "exists": False,
            "is_dir": False,
            "mtime_epoch": 0.0,
            "mtime_iso": "",
            "size_kb": 0.0,
        }
    p = Path(norm)
    try:
        if not p.exists():
            return {
                "path": norm,
                "exists": False,
                "is_dir": False,
                "mtime_epoch": 0.0,
                "mtime_iso": "",
                "size_kb": 0.0,
            }
        st = p.stat()
        mtime_ep = float(st.st_mtime)
        if p.is_dir():
            # For figure folders, inspect top-level artifacts so newest PDF/PNG/OPJ mtime reflects actual edits
            child_mtimes = [mtime_ep]
            try:
                for ch in p.iterdir():
                    if ch.is_file() and not ch.name.startswith("."):
                        child_mtimes.append(float(ch.stat().st_mtime))
            except OSError:
                pass
            mtime_ep = max(child_mtimes)
        mtime_str = datetime.fromtimestamp(mtime_ep, tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        return {
            "path": str(p),
            "exists": True,
            "is_dir": p.is_dir(),
            "mtime_epoch": round(mtime_ep, 2),
            "mtime_iso": mtime_str,
            "size_kb": round(st.st_size / 1024.0, 1) if p.is_file() else 0.0,
        }
    except OSError:
        return {
            "path": norm,
            "exists": False,
            "is_dir": False,
            "mtime_epoch": 0.0,
            "mtime_iso": "",
            "size_kb": 0.0,
        }


def _resolve_papers_manifest_file(manifest_path: Optional[str] = None) -> Path:
    raw = manifest_path or os.environ.get("SUPERAGENT_PAPERS_PATH") or DEFAULT_PAPERS_MANIFEST_PATH
    return Path(raw).resolve()


def _load_raw_papers_manifest(manifest_path: Optional[str] = None) -> Dict[str, Any]:
    mf = _resolve_papers_manifest_file(manifest_path)
    if not mf.exists():
        return {"version": "1.0", "updated_at": "", "papers": []}
    try:
        data = json.loads(mf.read_text(encoding="utf-8", errors="replace"))
        if isinstance(data, dict) and isinstance(data.get("papers"), list):
            return data
    except Exception:
        pass
    return {"version": "1.0", "updated_at": "", "papers": []}


def _save_raw_papers_manifest(data: Dict[str, Any], manifest_path: Optional[str] = None) -> Path:
    mf = _resolve_papers_manifest_file(manifest_path)
    mf.parent.mkdir(parents=True, exist_ok=True)
    data["version"] = "1.0"
    data["updated_at"] = utc_now()
    tmp = mf.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(mf)
    return mf


def _build_worker_paper_brief(paper_view: Dict[str, Any]) -> str:
    lines = [
        f"# Paper Lifecycle Guardrails: {paper_view.get('title')} [{paper_view.get('paper_id')}]",
        f"- Stage: {paper_view.get('stage') or 'Active Revision'}",
    ]
    ms = paper_view.get("authoritative_manuscript") or {}
    if ms.get("path"):
        lines.append(f"- Authoritative Manuscript: `{ms.get('path')}` ({ms.get('version_tag') or 'current'})")
    if paper_view.get("backbone_note"):
        lines.append(f"- AITP Backbone Note: `{paper_view.get('backbone_note')}`")
    lines.append("")
    lines.append("## Canonical Active Slots (NEVER edit or fork superseded folders!)")
    for sl in paper_view.get("slots") or []:
        smp = f" | samples: {', '.join(sl.get('samples_included') or [])}" if sl.get("samples_included") else ""
        lines.append(
            f"- **{sl.get('slot_id')}** ({sl.get('title')}): ACTIVE `{sl.get('active_version')}` -> `{sl.get('active_path')}`{smp}"
        )
    locks = paper_view.get("locked_decisions") or []
    if locks:
        lines.append("")
        lines.append("## Locked Decisions & Sample/Data-Split Redlines")
        for lk in locks:
            lines.append(f"- **[{lk.get('id')}] ({lk.get('category')})**: {lk.get('rule')}")
    stale = [tb for tb in (paper_view.get("text_bindings") or []) if tb.get("effective_status") == "needs_sync"]
    if stale:
        lines.append("")
        lines.append("## Pending Manuscript Text / Caption Sync Items")
        for tb in stale:
            lines.append(f"- ⚠ **{tb.get('section')}**: {tb.get('effective_reason')}")
    return "\n".join(lines)


def get_papers_hub_snapshot(
    *,
    paper_id: Optional[str] = None,
    include_brief: bool = False,
    manifest_path: Optional[str] = None,
) -> Dict[str, Any]:
    raw = _load_raw_papers_manifest(manifest_path)
    mf = _resolve_papers_manifest_file(manifest_path)
    papers_out: List[Dict[str, Any]] = []
    total_stale = 0
    total_slots_all = 0
    total_superseded_all = 0

    for p in raw.get("papers") or []:
        if not isinstance(p, dict):
            continue
        pid = str(p.get("paper_id") or "").strip()
        if not pid:
            continue
        if paper_id and pid != paper_id:
            continue

        ms_raw = p.get("authoritative_manuscript") if isinstance(p.get("authoritative_manuscript"), dict) else {}
        ms_probe = _probe_disk_path(str(ms_raw.get("path") or ""))
        ms_epoch = float(ms_probe.get("mtime_epoch") or 0.0)
        ms_view = {
            "label": str(ms_raw.get("label") or "主稿文件"),
            "version_tag": str(ms_raw.get("version_tag") or "current"),
            "notes": str(ms_raw.get("notes") or ""),
            **ms_probe,
        }
        bb_probe = _probe_disk_path(str(p.get("backbone_note") or ""))

        slots_out: List[Dict[str, Any]] = []
        slot_by_id: Dict[str, Dict[str, Any]] = {}
        newer_slots: List[str] = []
        superseded_cnt = 0

        for sl in p.get("slots") or []:
            if not isinstance(sl, dict):
                continue
            sid = str(sl.get("slot_id") or "").strip()
            if not sid:
                continue
            act_probe = _probe_disk_path(str(sl.get("active_path") or ""))
            proj_probe = _probe_disk_path(str(sl.get("source_project") or ""))
            sl_epoch = max(float(act_probe.get("mtime_epoch") or 0.0), float(proj_probe.get("mtime_epoch") or 0.0))
            is_newer_than_ms = bool(ms_epoch > 0 and sl_epoch > (ms_epoch + 3600))
            if is_newer_than_ms and sl.get("kind") != "chapter":
                newer_slots.append(sid)
            sup_list = list(sl.get("superseded_versions") or [])
            superseded_cnt += len(sup_list)
            sl_view = {
                "slot_id": sid,
                "title": str(sl.get("title") or sid),
                "kind": str(sl.get("kind") or "figure"),
                "status": str(sl.get("status") or "active"),
                "active_version": str(sl.get("active_version") or "v1"),
                "active_path": act_probe["path"] or str(sl.get("active_path") or ""),
                "active_exists": act_probe["exists"],
                "active_mtime_iso": act_probe["mtime_iso"],
                "active_mtime_epoch": sl_epoch,
                "source_project": proj_probe["path"] or str(sl.get("source_project") or ""),
                "source_exists": proj_probe["exists"],
                "samples_included": list(sl.get("samples_included") or []),
                "notes": str(sl.get("notes") or ""),
                "newer_than_manuscript": is_newer_than_ms,
                "linked_mandates": list(sl.get("linked_mandates") or []),
                "superseded_versions": sup_list,
            }
            slots_out.append(sl_view)
            slot_by_id[sid] = sl_view

        bindings_out: List[Dict[str, Any]] = []
        stale_cnt = 0
        synced_cnt = 0
        for tb in p.get("text_bindings") or []:
            if not isinstance(tb, dict):
                continue
            bid = str(tb.get("binding_id") or tb.get("section") or "TB").strip()
            raw_st = str(tb.get("sync_status") or "synced").strip().lower()
            deps = [str(d) for d in (tb.get("depends_on_slots") or []) if d]
            last_sync_iso = str(tb.get("last_synced_at") or "")
            last_sync_ep = _parse_iso_epoch(last_sync_iso) or 0.0
            eff_st = raw_st
            eff_reason = str(tb.get("stale_reason") or "").strip()

            # Disk-level automatic stale detection when a bound figure changed on disk after last sync / manuscript mtime
            if eff_st == "synced":
                for dep_id in deps:
                    dep_sl = slot_by_id.get(dep_id)
                    if not dep_sl:
                        continue
                    dep_ep = float(dep_sl.get("active_mtime_epoch") or 0.0)
                    if last_sync_ep > 0 and dep_ep > (last_sync_ep + 60):
                        eff_st = "needs_sync"
                        eff_reason = (
                            f"检测到现役图 [{dep_id}] 磁盘更新时间 ({dep_sl.get('active_mtime_iso')}) 晚于上次正文同步记录"
                        )
                        break
                    if last_sync_ep == 0.0 and dep_sl.get("newer_than_manuscript"):
                        eff_st = "needs_sync"
                        eff_reason = (
                            f"现役图 [{dep_id}] ({dep_sl.get('active_mtime_iso')}) 晚于当前主稿 ({ms_view.get('mtime_iso')})，待核对合稿"
                        )
                        break

            if eff_st == "needs_sync":
                stale_cnt += 1
            else:
                synced_cnt += 1

            bindings_out.append(
                {
                    "binding_id": bid,
                    "section": str(tb.get("section") or bid),
                    "depends_on_slots": deps,
                    "key_numbers_or_claims": str(tb.get("key_numbers_or_claims") or ""),
                    "sync_status": raw_st,
                    "effective_status": eff_st,
                    "effective_reason": eff_reason,
                    "last_synced_at": last_sync_iso,
                    "last_synced_version": str(tb.get("last_synced_version") or ""),
                }
            )

        locks_out = [
            {
                "id": str(lk.get("id") or f"LOCK-{idx}"),
                "category": str(lk.get("category") or "修稿红线"),
                "rule": str(lk.get("rule") or ""),
                "rationale": str(lk.get("rationale") or ""),
                "date": str(lk.get("date") or ""),
            }
            for idx, lk in enumerate(p.get("locked_decisions") or [], 1)
            if isinstance(lk, dict)
        ]

        rev_log = list(p.get("revision_log") or [])[-25:]
        rev_log.reverse()

        total_stale += stale_cnt
        total_slots_all += len(slots_out)
        total_superseded_all += superseded_cnt

        p_line = normalize_research_line(p.get("research_line"), str(p.get("cwd") or ""))
        if not p_line:
            inferred_pl, p_ambig, _ = infer_research_line(
                {
                    "mandate_summary": str(p.get("title") or ""),
                    "response": str(p.get("backbone_note") or ""),
                    "cwd": str(p.get("cwd") or ""),
                },
                Path(DEFAULT_SPILL_ROOT),
                cwd=str(p.get("cwd") or ""),
            )
            p_line = "" if p_ambig else inferred_pl

        p_view: Dict[str, Any] = {
            "paper_id": pid,
            "title": str(p.get("title") or pid),
            "research_line": p_line,
            "stage": str(p.get("stage") or "持续修订中"),
            "venue_or_type": str(p.get("venue_or_type") or ""),
            "cwd": _normalize_cross_os_path(str(p.get("cwd") or "")),
            "backbone_note": bb_probe["path"] or str(p.get("backbone_note") or ""),
            "backbone_exists": bb_probe["exists"],
            "authoritative_manuscript": ms_view,
            "slots": slots_out,
            "text_bindings": bindings_out,
            "locked_decisions": locks_out,
            "revision_log": rev_log,
            "stats": {
                "total_slots": len(slots_out),
                "active_on_disk": sum(1 for s in slots_out if s["active_exists"]),
                "superseded_count": superseded_cnt,
                "stale_bindings_count": stale_cnt,
                "synced_bindings_count": synced_cnt,
                "locked_decisions_count": len(locks_out),
                "newer_figures_than_manuscript": newer_slots,
            },
        }
        if include_brief:
            p_view["worker_guardrail_brief"] = _build_worker_paper_brief(p_view)
        papers_out.append(p_view)

    return {
        "manifest_path": str(mf),
        "paper_count": len(papers_out),
        "total_slots": total_slots_all,
        "total_superseded_versions": total_superseded_all,
        "total_stale_bindings": total_stale,
        "papers": papers_out,
    }


def paper_manage(
    *,
    action: str,
    paper_id: str,
    title: Optional[str] = None,
    research_line: Optional[str] = None,
    stage: Optional[str] = None,
    venue_or_type: Optional[str] = None,
    cwd: Optional[str] = None,
    backbone_note: Optional[str] = None,
    authoritative_manuscript: Optional[Dict[str, Any]] = None,
    slot_id: Optional[str] = None,
    slot_title: Optional[str] = None,
    slot_kind: Optional[str] = None,
    active_version: Optional[str] = None,
    active_path: Optional[str] = None,
    source_project: Optional[str] = None,
    samples_included: Optional[List[str]] = None,
    supersede_reason: Optional[str] = None,
    linked_mandate: Optional[str] = None,
    binding_id: Optional[str] = None,
    section: Optional[str] = None,
    depends_on_slots: Optional[List[str]] = None,
    key_numbers_or_claims: Optional[str] = None,
    stale_reason: Optional[str] = None,
    lock_id: Optional[str] = None,
    lock_category: Optional[str] = None,
    lock_rule: Optional[str] = None,
    lock_rationale: Optional[str] = None,
    notes: Optional[str] = None,
    actor: str = "Superagent Router",
    manifest_path: Optional[str] = None,
) -> Dict[str, Any]:
    """Atomic long-term paper & thesis lifecycle mutation with automatic figure->text dirty cascade."""
    act = str(action or "").strip().lower()
    pid = str(paper_id or "").strip()
    if not pid:
        raise ValueError("paper_id is required.")

    data = _load_raw_papers_manifest(manifest_path)
    papers: List[Dict[str, Any]] = data.setdefault("papers", [])
    paper = next((p for p in papers if isinstance(p, dict) and p.get("paper_id") == pid), None)

    if paper is None:
        if act not in ("upsert_paper", "update_slot"):
            raise ValueError(f"Paper '{pid}' not found in papers_manifest.json.")
        paper = {
            "paper_id": pid,
            "title": title or pid,
            "stage": stage or "持续修订中",
            "venue_or_type": venue_or_type or "",
            "cwd": cwd or "",
            "backbone_note": backbone_note or "",
            "authoritative_manuscript": authoritative_manuscript or {},
            "slots": [],
            "text_bindings": [],
            "locked_decisions": [],
            "revision_log": [],
        }
        papers.append(paper)

    now_iso = utc_now()
    today_short = now_iso[:10]
    rev_log: List[Dict[str, Any]] = paper.setdefault("revision_log", [])
    cascaded_bindings: List[str] = []

    if act == "upsert_paper":
        if title is not None:
            paper["title"] = title
        if research_line is not None:
            norm_pl = normalize_research_line(research_line, cwd)
            if norm_pl:
                paper["research_line"] = norm_pl
        if stage is not None:
            paper["stage"] = stage
        if venue_or_type is not None:
            paper["venue_or_type"] = venue_or_type
        if cwd is not None:
            paper["cwd"] = cwd
        if backbone_note is not None:
            paper["backbone_note"] = backbone_note
        if authoritative_manuscript is not None:
            paper["authoritative_manuscript"] = authoritative_manuscript
        rev_log.append(
            {
                "ts": now_iso,
                "actor": actor,
                "slot_id": "MANUSCRIPT",
                "action": "upsert_paper",
                "summary": notes or f"更新论文基础配置与权威主稿指针 ({paper.get('title')})",
            }
        )

    elif act == "update_slot":
        if not slot_id:
            raise ValueError("slot_id is required for action='update_slot'.")
        slots: List[Dict[str, Any]] = paper.setdefault("slots", [])
        sl = next((s for s in slots if isinstance(s, dict) and s.get("slot_id") == slot_id), None)
        version_changed = False
        if sl is None:
            sl = {
                "slot_id": slot_id,
                "title": slot_title or slot_id,
                "kind": slot_kind or "figure",
                "status": "active",
                "active_version": active_version or "v1",
                "active_path": active_path or "",
                "source_project": source_project or "",
                "samples_included": samples_included or [],
                "notes": notes or "",
                "linked_mandates": [linked_mandate] if linked_mandate else [],
                "superseded_versions": [],
            }
            slots.append(sl)
            version_changed = True
        else:
            old_ver = str(sl.get("active_version") or "")
            old_path = str(sl.get("active_path") or "")
            new_ver = active_version or old_ver
            new_path = active_path if active_path is not None else old_path
            if (active_version and active_version != old_ver) or (
                active_path is not None and active_path != old_path and old_path
            ):
                version_changed = True
                sup = sl.setdefault("superseded_versions", [])
                sup.insert(
                    0,
                    {
                        "version": old_ver or "prev",
                        "path": old_path,
                        "date": today_short,
                        "reason": supersede_reason or f"升版至 {new_ver}",
                    },
                )
            sl["active_version"] = new_ver
            sl["active_path"] = new_path
            if slot_title is not None:
                sl["title"] = slot_title
            if slot_kind is not None:
                sl["kind"] = slot_kind
            if source_project is not None:
                sl["source_project"] = source_project
            if samples_included is not None:
                sl["samples_included"] = samples_included
            if notes is not None:
                sl["notes"] = notes
            if linked_mandate:
                lms = sl.setdefault("linked_mandates", [])
                if linked_mandate not in lms:
                    lms.append(linked_mandate)

        # Automatic Dirty Cascade: any bound text/caption depending on this slot turns 'needs_sync'
        if version_changed:
            for tb in paper.get("text_bindings") or []:
                if not isinstance(tb, dict):
                    continue
                if slot_id in (tb.get("depends_on_slots") or []):
                    tb["sync_status"] = "needs_sync"
                    tb["stale_reason"] = (
                        stale_reason
                        or f"席位 [{slot_id}] 已更新至 {sl['active_version']}，请核对同步图注、正文数字与样品口径"
                    )
                    cascaded_bindings.append(str(tb.get("binding_id") or tb.get("section")))

        rev_log.append(
            {
                "ts": now_iso,
                "actor": actor,
                "slot_id": slot_id,
                "action": "update_slot",
                "summary": (
                    f"[{slot_id}] 现役版设为 {sl['active_version']}"
                    + (f"（自动标黄 {len(cascaded_bindings)} 处关联正文待同步）" if cascaded_bindings else "")
                    + (f"：{notes}" if notes else "")
                ),
            }
        )

    elif act == "upsert_text_binding":
        bid = str(binding_id or section or "").strip()
        if not bid:
            raise ValueError("binding_id or section is required for action='upsert_text_binding'.")
        tbs: List[Dict[str, Any]] = paper.setdefault("text_bindings", [])
        tb = next((t for t in tbs if isinstance(t, dict) and t.get("binding_id") == bid), None)
        if tb is None:
            tb = {
                "binding_id": bid,
                "section": section or bid,
                "depends_on_slots": depends_on_slots or ([slot_id] if slot_id else []),
                "key_numbers_or_claims": key_numbers_or_claims or "",
                "sync_status": "needs_sync" if stale_reason else "synced",
                "stale_reason": stale_reason or "",
                "last_synced_at": "" if stale_reason else now_iso,
                "last_synced_version": active_version or "",
            }
            tbs.append(tb)
        else:
            if section is not None:
                tb["section"] = section
            if depends_on_slots is not None:
                tb["depends_on_slots"] = depends_on_slots
            if key_numbers_or_claims is not None:
                tb["key_numbers_or_claims"] = key_numbers_or_claims
            if stale_reason is not None:
                tb["stale_reason"] = stale_reason
                if stale_reason:
                    tb["sync_status"] = "needs_sync"

    elif act == "mark_text_synced":
        target_bid = str(binding_id or "ALL").strip()
        matched = 0
        for tb in paper.get("text_bindings") or []:
            if not isinstance(tb, dict):
                continue
            if target_bid == "ALL" or tb.get("binding_id") == target_bid or tb.get("section") == target_bid:
                tb["sync_status"] = "synced"
                tb["stale_reason"] = ""
                tb["last_synced_at"] = now_iso
                if active_version:
                    tb["last_synced_version"] = active_version
                matched += 1
        rev_log.append(
            {
                "ts": now_iso,
                "actor": actor,
                "slot_id": target_bid,
                "action": "mark_text_synced",
                "summary": notes or f"已完成图文一致性核对并消除待同步黄灯 ({target_bid}, 共 {matched} 项)",
            }
        )

    elif act == "flag_text_stale":
        target_bid = str(binding_id or "").strip()
        if not target_bid:
            raise ValueError("binding_id is required for action='flag_text_stale'.")
        for tb in paper.get("text_bindings") or []:
            if isinstance(tb, dict) and (tb.get("binding_id") == target_bid or tb.get("section") == target_bid):
                tb["sync_status"] = "needs_sync"
                tb["stale_reason"] = stale_reason or notes or "需与最新图件/数据重新核对一致性"
        rev_log.append(
            {
                "ts": now_iso,
                "actor": actor,
                "slot_id": target_bid,
                "action": "flag_text_stale",
                "summary": f"标记正文段落 [{target_bid}] 待同步：{stale_reason or notes or ''}",
            }
        )

    elif act == "add_decision_lock":
        if not lock_rule:
            raise ValueError("lock_rule is required for action='add_decision_lock'.")
        locks: List[Dict[str, Any]] = paper.setdefault("locked_decisions", [])
        lid = lock_id or f"LOCK-{len(locks) + 1:02d}"
        existing = next((l for l in locks if isinstance(l, dict) and l.get("id") == lid), None)
        entry = {
            "id": lid,
            "category": lock_category or "修稿红线",
            "rule": lock_rule,
            "rationale": lock_rationale or notes or "",
            "date": today_short,
        }
        if existing is not None:
            existing.update(entry)
        else:
            locks.append(entry)
        rev_log.append(
            {
                "ts": now_iso,
                "actor": actor,
                "slot_id": lid,
                "action": "add_decision_lock",
                "summary": f"锁定修稿红线 [{lid}] ({entry['category']})：{lock_rule[:80]}",
            }
        )

    elif act == "log_note":
        rev_log.append(
            {
                "ts": now_iso,
                "actor": actor,
                "slot_id": slot_id or "NOTE",
                "action": "log_note",
                "summary": notes or "记录阶段性修稿进展",
            }
        )
    else:
        raise ValueError(
            f"Unsupported paper_manage action '{action}'. Expected one of: "
            "upsert_paper, update_slot, upsert_text_binding, mark_text_synced, flag_text_stale, add_decision_lock, log_note."
        )

    saved_path = _save_raw_papers_manifest(data, manifest_path)
    snap = get_papers_hub_snapshot(paper_id=pid, include_brief=True, manifest_path=str(saved_path))
    return {
        "ok": True,
        "action": act,
        "paper_id": pid,
        "cascaded_stale_bindings": cascaded_bindings,
        "manifest_path": str(saved_path),
        "paper": snap["papers"][0] if snap["papers"] else None,
    }


def read_spilled_artifact(
    *,
    spill_dir: str,
    filename: str = "response.md",
    max_chars: int = 24000,
) -> Dict[str, Any]:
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
        "available_files": sorted(p.name for p in base.iterdir() if p.is_file()),
        "content": text,
    }
