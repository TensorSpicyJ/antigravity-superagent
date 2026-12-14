# 反重力 Superagent (`antigravity-superagent`)

> **Gemini × Codex 异构多模型协同 + DSH-Superagent 六大原语 + AITP 理论物理科研编排 + 单一可视化侧边栏大盘**

`antigravity-superagent` 把 **Google Antigravity (Gemini)** 的全局上下文、文献综合、物理建构能力与本机 **Codex CLI (GPT)** 的硬核数值/符号编码及零历史独立盲审能力合二为一，并在 Antigravity 内提供**单一统一的可视化侧边栏面板（MCP App）**——无需在 `/swarm` 与外部终端之间来回切换。

---

## 核心特性

1. **DSH-Superagent 六大有界自治（Bounded Autonomy）原语代码级落地**
   - **Router vs Worker 分离**：Gemini 主会话担任 Router（执掌 `research.md`），Gemini 子代理与 Codex CLI 担任隔离 Worker。
   - **Mandate (`M-xx`) vs Ticket (`T-xx`) 分离**：每张执行工单绑定明确授权锚点与停止判据。
   - **Fast Path (`FP-xx`) → Slow Path (`V-xx`)**：先跑零 LLM 确定性脚本门控（SymPy / NumPy / `pytest` / Lean 4 `lake build`），失败直接通过 `codex_reply` 打回自修；通过后再拉起独立只读、零主对话历史的 Codex 对抗盲审。
   - **Inline & Spill**：主对话只收精炼结构化摘要，完整提示词、JSONL 事件流、审稿全文与日志自动溢出落盘。
   - **Chain of Recall**：统一 `recall.jsonl` 追踪链 `[M-xx] ──▶ [T-xx] ──▶ [FP-xx] ──▶ [V-xx] ──▶ [INT-xx]`。
   - **Subscription Without Authority**：自动对比前后工作区快照，硬拦截 Worker 私改 `research.md`、`AGENTS.md` 或跨线知识库。

2. **单一统一侧边栏可视化面板（MCP App `ui://`）**
   - **5 栏异构花名册**：`Router (Gemini)` · `Theory & Lit Worker (Gemini)` · `Compute & Formal Worker (Codex)` · `Fast Path Gate (Zero-LLM)` · `Adversarial Blind Review (Codex Read-Only)` 实时状态（含 `.active/` 运行中脉搏灯）。
   - **多课题自动汇聚**：自动发现并切换所有课题的 `runs/` 目录，或一键合并查看全部课题。
   - **交互式下钻与反向控制**：点击任意节点查看盲审分级 `findings`（`blocking` / `important` / `minor`）与 Fast Path 输出；点击文件名直接在侧栏打开源码或 `research.md`；一键将节点附着到下一条消息或直接向 Router 发送「打回自修 / 发起盲审 / 并入主笔记」指令。

---

## 目录结构

```text
antigravity-superagent/
├── plugin.json               # Antigravity 插件清单（支持一键挂载到 ~/.gemini/config/plugins/）
├── mcp_config.json           # 插件模式 MCP 配置
├── assets/logo.svg           # 插件图标
├── server/
│   ├── engine.py             # Gemini + Codex + Fast-Path + Blind-Review 统一执行与聚合引擎
│   ├── mcp_server.py         # 零外部依赖 Python stdio MCP 服务 + MCP App UI 资源宿主
│   └── cli.py                # 命令行与 run_workflow 直调入口
├── ui/
│   ├── src/app.ts            # 基于 @modelcontextprotocol/ext-apps 的前端应用
│   ├── src/styles.css        # 自适应宿主主题（默认 Vesper 深色回退）
│   ├── build.mjs             # esbuild 单文件内联打包脚本
│   └── dist/dashboard.html   # 构建好的自包含单文件 MCP App（开箱即用）
├── skills/
│   ├── codex-collab/         # 通用 Gemini × Codex 分工与权限分级 Skill
│   └── aitp-superagent/      # 理论物理 AITP × DSH-Superagent 编排 Skill
├── workflows/
│   └── superagent_research_cycle.py  # Antigravity `run_workflow` 并行扇出模板
├── docs/
│   └── architecture.md       # 架构与协议规范
└── tests/
    └── test_superagent.py    # 引擎、越权守卫、面板聚合与 MCP App 协议测试
```

---

## 快速使用

### 1. 全局 MCP 挂载（推荐开发态）

在 `~/.gemini/config/mcp_config.json` 注册：

```json
{
  "mcpServers": {
    "codex-superagent": {
      "command": "/usr/bin/python3",
      "args": [
        "/path/to/antigravity-superagent/server/mcp_server.py"
      ],
      "env": {
        "SUPERAGENT_CODEX_BIN": "codex",
        "SUPERAGENT_SPILL_ROOT": "/path/to/superagent-runs"
      }
    }
  }
}
```

（或将整个仓库目录软链/复制到 `~/.gemini/config/plugins/antigravity-superagent` 作为原生 Antigravity 插件自动发现。）

打开面板的三种方式：
- 在对话中直接说：**“打开 Superagent 面板”**（调用 `open_superagent_board`）；
- 点击 Antigravity 右侧辅助栏顶部的 **`+` → `反重力 Superagent`**；
- 点击左侧全局导航栏的 **`反重力 Superagent`**。

### 2. 重新构建前端与运行测试

```bash
cd ui && npm install && npm run build
python3 -m unittest -v tests/test_superagent.py
```
