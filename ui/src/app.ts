import {
  App,
  applyDocumentTheme,
  applyHostStyleVariables,
} from '@modelcontextprotocol/ext-apps';
import { z } from 'zod';

interface CheckItem {
  name: string;
  command: string;
  passed: boolean;
  exit_code: number;
  duration_seconds: number;
  log_path?: string;
  output_tail?: string;
}

interface Finding {
  severity: 'blocking' | 'important' | 'minor';
  location: string;
  issue: string;
  evidence: string;
  suggested_fix: string;
}

interface SubStep {
  icon: string;
  type: string;
  title: string;
  status: 'pass' | 'fail' | 'info';
}

interface ActiveRun {
  id: string;
  kind: string;
  mandate_id: string;
  worker_role: string;
  worker_model: string;
  cwd: string;
  started_at: string;
  elapsed_seconds: number;
  event_count?: number;
  live_action?: string;
  recent_actions?: string[];
  aitp_skills?: string[];
}

interface SuperagentNode {
  id: string;
  kind: string;
  lane: string;
  status: string;
  is_active?: boolean;
  aitp_skills: string[];
  aitp_phase: string;
  mandate_id: string;
  mandate_summary?: string;
  logical_parent_id?: string | null;
  merged_from_ids?: string[];
  edge_kind?: string;
  offset_seconds?: number;
  wall_time?: string;
  substeps?: SubStep[];
  worker_role: string;
  worker_model: string;
  sandbox?: string | null;
  cwd: string;
  started_at: string;
  finished_at: string;
  duration_seconds: number;
  tokens: number;
  changed_files: string[];
  target_files: string[];
  authority_violations: {
    forbidden_hits: string[];
    out_of_scope_hits: string[];
  };
  checks: CheckItem[];
  verdict?: string | null;
  review_summary?: string;
  findings: Finding[];
  checked_items: string[];
  unchecked_items: string[];
  response_preview: string;
  live_action?: string;
  spill_dir: string;
  spill_root: string;
  topic_label: string;
}

interface DagNodeCoord {
  id: string;
  kind: string;
  lane: string;
  status: string;
  worker_role: string;
  col: number;
  row: number;
  offset_seconds: number;
  duration_seconds: number;
  wall_time: string;
}

interface DagEdge {
  from: string;
  to: string;
  kind: string;
  is_active?: boolean;
}

interface MandateDag {
  max_col: number;
  max_row: number;
  branch_count: number;
  nodes: DagNodeCoord[];
  edges: DagEdge[];
}

interface RosterLane {
  lane: string;
  title: string;
  engine: string;
  charter: string;
  authority: string;
  handoff_to: string;
  state: 'working' | 'ready' | 'idle';
  active_count: number;
  total_runs: number;
  pass_count: number;
  fail_count: number;
  live_activity?: string;
}

interface SkillStat {
  name: string;
  group: 'core' | 'extension' | 'custom';
  label: string;
  purpose: string;
  installed: boolean;
  call_count: number;
  active_now: boolean;
  last_step_id?: string | null;
}

interface MandateGroup {
  group_key: string;
  mandate_id: string;
  topic_label: string;
  spill_root: string;
  cwd: string;
  summary: string;
  nodes: SuperagentNode[];
  dag?: MandateDag;
  branch_count?: number;
  total_duration_seconds: number;
  total_tokens: number;
  has_authority_alert: boolean;
  latest_verdict?: string | null;
  updated_at: string;
}

interface BoardSnapshot {
  generated_at: string;
  selected_root: string;
  roots: Array<{ path: string; label: string; updated_at: string }>;
  active_count: number;
  active_runs: ActiveRun[];
  total_nodes: number;
  collab_summary: {
    baton_owner: string;
    next_handoff: string;
    total_tokens: number;
    total_duration_seconds: number;
  };
  roster: RosterLane[];
  aitp: {
    installed_count: number;
    invoked_unique_count: number;
    total_skill_invocations: number;
    skills: SkillStat[];
  };
  mandates: MandateGroup[];
}

const state: {
  snapshot: BoardSnapshot | null;
  lastFingerprint: string;
  selectedRoot: string;
  chronologicalTasks: boolean; // true = top-to-bottom oldest->newest along vertical time axis
  showToolBlocks: boolean;     // toggle inline tool satellite blocks on the canvas
  laneFilter: string | null;
  skillFilter: string | null;
  drawerNodeKey: string | null; // null = closed (100% big graph visible!)
  artifactContent: string | null;
  artifactFiles: string[];
  canMessage: boolean;
  canUpdateContext: boolean;
  inFlight: boolean;
  toastText: string | null;
} = {
  snapshot: null,
  lastFingerprint: '',
  selectedRoot: 'ALL',
  chronologicalTasks: true,
  showToolBlocks: false,
  laneFilter: null,
  skillFilter: null,
  drawerNodeKey: null,
  artifactContent: null,
  artifactFiles: [],
  canMessage: false,
  canUpdateContext: false,
  inFlight: false,
  toastText: null,
};

const app = new App({ name: '反重力 Superagent', version: '0.6.0' }, {});
const nodeLookup = new Map<string, SuperagentNode>();

function computeFingerprint(snap: BoardSnapshot): string {
  const activeKey = (snap.active_runs || [])
    .map((a) => `${a.id}:${a.event_count || 0}:${a.live_action || ''}`)
    .join('|');
  const mandateKey = (snap.mandates || [])
    .map((m) => `${m.group_key}:${m.nodes.map((n) => `${n.id}:${n.status}:${(n.substeps || []).length}`).join(',')}`)
    .join('||');
  return `${snap.selected_root}#${snap.total_nodes}#${activeKey}#${mandateKey}`;
}

function nodeKey(n: { spill_root: string; id: string }): string {
  return `${n.spill_root}::${n.id}`;
}

function escapeHtml(s: string): string {
  return String(s || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function showToast(msg: string) {
  state.toastText = msg;
  render();
  window.setTimeout(() => {
    if (state.toastText === msg) {
      state.toastText = null;
      render();
    }
  }, 2400);
}

function applySnapshot(data: unknown, forceRender = false) {
  if (!data || typeof data !== 'object') return;
  const snap = data as BoardSnapshot;
  if (!Array.isArray(snap.roster) || !Array.isArray(snap.mandates)) return;

  const fp = computeFingerprint(snap);
  state.snapshot = snap;
  if (!forceRender && fp === state.lastFingerprint) return;
  state.lastFingerprint = fp;

  nodeLookup.clear();
  for (const m of snap.mandates) {
    for (const n of m.nodes) {
      nodeLookup.set(nodeKey(n), n);
    }
  }
  render();
}

app.ontoolinput = () => {};

app.ontoolresult = (result) => {
  if (result?.structuredContent) {
    const sc = result.structuredContent as BoardSnapshot;
    if (sc.selected_root && sc.selected_root !== 'ALL' && state.selectedRoot === 'ALL') {
      void refreshBoard('ALL', true);
    } else {
      applySnapshot(sc, true);
    }
  }
};

app.onhostcontextchanged = (ctx) => {
  if (ctx.theme) applyDocumentTheme(ctx.theme);
  if (ctx.styles?.variables) applyHostStyleVariables(ctx.styles.variables);
};

async function refreshBoard(explicitRoot?: string, force = false) {
  if (state.inFlight) return;
  state.inFlight = true;
  const targetRoot = explicitRoot ?? state.selectedRoot;
  try {
    const res = await app.callServerTool({
      name: 'app_get_board_snapshot',
      arguments: { spill_root: targetRoot },
    });
    if (res?.structuredContent) {
      applySnapshot(res.structuredContent, force);
    }
  } catch {
    // View closing or server restarting
  } finally {
    state.inFlight = false;
  }
}

async function loadSpilledFile(node: SuperagentNode, filename: string) {
  try {
    const res = await app.callServerTool({
      name: 'app_read_artifact',
      arguments: { spill_dir: node.spill_dir, filename },
    });
    const sc = res?.structuredContent as
      | { exists?: boolean; content?: string; available_files?: string[] }
      | undefined;
    if (sc) {
      state.artifactContent = sc.exists ? sc.content || '(empty)' : `(not found: ${filename})`;
      state.artifactFiles = sc.available_files || [];
      render();
    }
  } catch {
    showToast(`读取失败: ${filename}`);
  }
}

async function openWorkspaceFile(cwd: string, relOrAbsPath: string) {
  const clean = relOrAbsPath.startsWith('/')
    ? relOrAbsPath
    : `${cwd.replace(/\/+$/, '')}/${relOrAbsPath.replace(/^\.\/+/, '')}`;
  const uri = `file://${clean}`;
  try {
    const res = await app.request(
      {
        method: 'com.google.antigravity/toggle-aux-pane',
        params: { tabType: 'fileView', uri },
      },
      z.object({ isError: z.boolean().optional() }).passthrough(),
    );
    if (res?.isError) showToast(`路径: ${clean}`);
  } catch {
    showToast(`路径: ${clean}`);
  }
}

async function attachNodeToChat(node: SuperagentNode) {
  if (!state.canUpdateContext) return;
  const text = [
    `[Superagent ${node.mandate_id} / ${node.id}]`,
    `Role: ${node.worker_role} (${node.worker_model}) | Status: ${node.status}`,
    `AITP: ${(node.aitp_skills || []).join(', ')}`,
    `CWD: ${node.cwd}`,
    node.review_summary || node.response_preview.slice(0, 900),
  ]
    .filter(Boolean)
    .join('\n');
  try {
    await app.updateModelContext({
      content: [
        {
          type: 'text',
          text,
          _meta: { 'com.google.antigravity/ui': { label: `${node.mandate_id} · ${node.id}` } },
        } as never,
      ],
    });
    showToast(`已挂载 ${node.id}`);
  } catch {
    showToast('当前视图不支持挂载上下文');
  }
}

async function sendFollowupPrompt(promptText: string) {
  if (!state.canMessage) return;
  try {
    await app.sendMessage({
      role: 'user',
      content: [{ type: 'text', text: promptText }],
    });
    showToast('已发送指令');
  } catch {
    showToast('请在会话侧栏中触发');
  }
}

function shortBlockLabel(n: SuperagentNode): string {
  if (n.status === 'working') return '运行中…';
  switch (n.kind) {
    case 'mandate':
      return 'Gemini · 授权';
    case 'gemini_ticket':
      return n.id.includes('-R') ? 'Gemini · 修订' : 'Gemini · 推演';
    case 'ticket':
      return 'Codex · 计算';
    case 'ticket_reply':
      return 'Codex · 自修';
    case 'fast_path_gate':
      return n.status === 'pass' ? '0-LLM · PASS' : '0-LLM · FAIL';
    case 'blind_review':
      return `盲审 · ${(n.verdict || n.status).toUpperCase().replace('PASS_WITH_CAVEATS', 'CAVEAT')}`;
    case 'integration':
      return 'Gemini · 回写';
    default:
      return n.kind;
  }
}

function shortSkillName(sk: string): string {
  return sk
    .replace(/^aitp-human-/, '')
    .replace(/^aitp-/, '')
    .replace(/^experimental-/, 'exp-')
    .replace(/^codex-/, '');
}

function formatOffset(sec?: number): string {
  const v = Number(sec || 0);
  if (v < 60) return `+${v.toFixed(0)}s`;
  const m = Math.floor(v / 60);
  const rem = Math.floor(v % 60)
    .toString()
    .padStart(2, '0');
  return `+${m}m${rem}s`;
}

function formatTokens(n: number): string {
  if (!n) return '0';
  if (n >= 1_000_000) return `${(n / 1_000_000).toFixed(1)}M`;
  if (n >= 1_000) return `${(n / 1_000).toFixed(0)}k`;
  return `${n}`;
}

function computeLiveElapsed(startedIso: string): string {
  const ms = Date.parse(startedIso);
  if (Number.isNaN(ms)) return '0s';
  return `${Math.max(0, (Date.now() - ms) / 1000).toFixed(0)}s`;
}

function matchesHighlight(n: SuperagentNode): boolean {
  if (state.laneFilter && n.lane !== state.laneFilter) return false;
  if (state.skillFilter && !(n.aitp_skills || []).includes(state.skillFilter)) return false;
  return true;
}

/**
 * Build the SINGLE UNIFIED VERTICAL TIME-TREE GRAPH across all tasks.
 * Y-axis = chronological time flowing top -> bottom.
 * X-axis = parallel branch columns centered cleanly.
 */
function renderVerticalTimeTreeCanvas(snap: BoardSnapshot): string {
  const mandatesRaw = [...snap.mandates];
  if (mandatesRaw.length === 0) {
    return `<div class="graph-viewport" style="display:flex;align-items:center;justify-content:center;color:var(--text-secondary)">暂无进程节点</div>`;
  }

  // Chronological order: top (earlier) -> bottom (latest)
  const orderedMandates = state.chronologicalTasks ? [...mandatesRaw].reverse() : mandatesRaw;

  const railW = 62;
  const blockW = 148;
  const blockH = 58;
  const laneGapX = 164;
  const baseLevelStepY = 86;
  const toolSubH = 21;

  // Determine widest parallel branch count across all tasks so everything aligns on one central spine
  const maxBranches = Math.max(
    1,
    ...orderedMandates.map((m) => Math.ceil((m.dag?.max_row || 0) + 1)),
  );
  const stageW = railW + maxBranches * laneGapX + 20;

  let cursorY = 14;
  const svgPaths: string[] = [];
  const htmlItems: string[] = [];

  let prevExitPoint: { x: number; y: number } | null = null;

  orderedMandates.forEach((m) => {
    const dag = m.dag;
    if (!dag || dag.nodes.length === 0) return;

    const nodesById = new Map<string, SuperagentNode>(m.nodes.map((n) => [n.id, n]));
    const taskBranches = Math.ceil((dag.max_row || 0) + 1);
    const xCenterShift = ((maxBranches - taskBranches) * laneGapX) / 2;

    // Subtle compact task header band
    const bandY = cursorY;
    const shortTopic = m.topic_label.replace(/\s*\/\s*runs$/, '');
    htmlItems.push(`
      <div class="task-band" style="top:${bandY}px">
        <span><strong>${escapeHtml(m.mandate_id)}</strong> · ${escapeHtml(shortTopic)}</span>
        <span>${m.nodes.length} 节点 · ${m.total_duration_seconds}s</span>
      </div>
    `);
    cursorY += 34;

    // Group nodes by vertical depth level (`dn.col`) so optional tool sub-blocks expand vertical spacing cleanly
    const maxLevel = dag.max_col;
    const levelY: number[] = [];
    for (let lvl = 0; lvl <= maxLevel; lvl++) {
      levelY[lvl] = cursorY;
      let extraToolsH = 0;
      if (state.showToolBlocks) {
        const atLvl = dag.nodes.filter((dn) => dn.col === lvl);
        const maxSubs = Math.max(
          0,
          ...atLvl.map((dn) => Math.min(4, (nodesById.get(dn.id)?.substeps || []).length)),
        );
        extraToolsH = maxSubs * (toolSubH + 3) + (maxSubs > 0 ? 6 : 0);
      }
      cursorY += baseLevelStepY + extraToolsH;
    }

    const posMap = new Map<
      string,
      { cx: number; topY: number; bottomY: number; wireBottomY: number; leftX: number }
    >();

    // Place blocks & time ticks
    const renderedTickLevels = new Set<number>();
    for (const dn of dag.nodes) {
      const fullNode = nodesById.get(dn.id);
      if (!fullNode) continue;

      const leftX = Math.round(railW + 8 + xCenterShift + dn.row * laneGapX);
      const topY = levelY[dn.col];
      const cx = leftX + blockW / 2;
      let wireBottomY = topY + blockH;

      // Left time-axis tick (once per vertical depth level)
      if (!renderedTickLevels.has(dn.col)) {
        renderedTickLevels.add(dn.col);
        const wallShort = (dn.wall_time || '').slice(0, 5) || '—';
        htmlItems.push(`
          <div class="time-tick-label" style="top:${topY + blockH / 2}px">
            <span class="time-tick-offset">${escapeHtml(formatOffset(dn.offset_seconds))}</span>
            <span>${escapeHtml(wallShort)}</span>
          </div>
        `);
        svgPaths.push(
          `<line x1="${railW - 4}" y1="${topY + blockH / 2}" x2="${railW + 2}" y2="${topY + blockH / 2}" stroke="rgba(255,255,255,0.18)" stroke-width="1" />`,
        );
      }

      const nKey = nodeKey(fullNode);
      const isSel = state.drawerNodeKey === nKey;
      const hasFilter = Boolean(state.laneFilter || state.skillFilter);
      const dimmed = hasFilter && !matchesHighlight(fullNode);

      const skillsCnt = (fullNode.aitp_skills || []).length;
      const toolsCnt = (fullNode.substeps || []).length;
      const filesCnt = new Set([...(fullNode.changed_files || []), ...(fullNode.target_files || [])]).size;
      const findingsCnt = (fullNode.findings || []).length;
      const durLabel =
        fullNode.status === 'working'
          ? `⏱ ${computeLiveElapsed(fullNode.started_at)}`
          : fullNode.duration_seconds
            ? `${Math.round(fullNode.duration_seconds)}s`
            : '';

      htmlItems.push(`
        <div
          class="graph-block lane-${escapeHtml(fullNode.lane)} st-${escapeHtml(fullNode.status)} ${isSel ? 'selected' : ''} ${dimmed ? 'dimmed' : ''}"
          style="left:${leftX}px;top:${topY}px;width:${blockW}px;height:${blockH}px"
          data-node-key="${escapeHtml(nKey)}"
          data-hover-node="${escapeHtml(nKey)}"
        >
          <div class="blk-row1">
            <span class="blk-id">${escapeHtml(fullNode.id)}</span>
            <span class="blk-status-dot bsd-${escapeHtml(fullNode.status)}"></span>
          </div>
          <div class="blk-row2">
            <span class="blk-role-short">${escapeHtml(shortBlockLabel(fullNode))}</span>
            <span class="blk-dur" ${fullNode.status === 'working' ? `data-started-at="${escapeHtml(fullNode.started_at)}"` : ''}>${escapeHtml(durLabel)}</span>
          </div>
          <div class="blk-row3">
            ${skillsCnt > 0 ? `<span class="micro-tag mt-skill">🧭${skillsCnt}</span>` : ''}
            ${toolsCnt > 0 ? `<span class="micro-tag mt-tool">🛠️${toolsCnt}</span>` : ''}
            ${filesCnt > 0 ? `<span class="micro-tag">📄${filesCnt}</span>` : ''}
            ${findingsCnt > 0 ? `<span class="micro-tag mt-warn">⚠${findingsCnt}</span>` : ''}
          </div>
        </div>
      `);

      // Optional compact tool-call satellite mini-blocks directly beneath the node
      if (state.showToolBlocks && fullNode.substeps && fullNode.substeps.length > 0) {
        const previewSubs = fullNode.substeps.slice(0, 4);
        previewSubs.forEach((st, sIdx) => {
          const sy = topY + blockH + 4 + sIdx * (toolSubH + 3);
          const shortTitle = st.title
            .replace(/^调度工具:\s*/, '')
            .replace(/^AITP 调用:\s*/, '')
            .slice(0, 22);
          htmlItems.push(`
            <div
              class="tool-subblock ${dimmed ? 'dimmed' : ''}"
              style="left:${leftX + 5}px;top:${sy}px;width:${blockW - 10}px;height:${toolSubH}px"
              data-node-key="${escapeHtml(nKey)}"
              data-hover-tip="${escapeHtml(`${st.icon} ${st.title}`)}"
            >
              <span>${escapeHtml(st.icon)}</span>
              <span>${escapeHtml(shortTitle)}</span>
            </div>
          `);
          wireBottomY = sy + toolSubH;
        });
        svgPaths.push(
          `<line x1="${cx}" y1="${topY + blockH}" x2="${cx}" y2="${wireBottomY}" stroke="rgba(167,139,250,0.3)" stroke-width="1.2" stroke-dasharray="2 2" />`,
        );
      }

      posMap.set(dn.id, {
        cx,
        topY,
        bottomY: topY + blockH,
        wireBottomY,
        leftX,
      });
    }

    // Inter-task vertical timeline continuation wire from previous task's closing node to this task's root
    const firstRoot = dag.nodes.find((d) => d.col === 0);
    if (prevExitPoint && firstRoot && posMap.has(firstRoot.id)) {
      const dst = posMap.get(firstRoot.id)!;
      const midY = (prevExitPoint.y + dst.topY) / 2;
      svgPaths.push(
        `<path d="M ${prevExitPoint.x} ${prevExitPoint.y} C ${prevExitPoint.x} ${midY}, ${dst.cx} ${midY}, ${dst.cx} ${dst.topY}" fill="none" stroke="rgba(255,255,255,0.13)" stroke-width="1.3" stroke-dasharray="4 4" />`,
      );
    }

    // Intra-task vertical Fork / Gate / Repair / Merge Bézier wires
    for (const edge of dag.edges) {
      const src = posMap.get(edge.from);
      const dst = posMap.get(edge.to);
      if (!src || !dst) continue;

      const x1 = src.cx;
      const y1 = src.wireBottomY;
      const x2 = dst.cx;
      const y2 = dst.topY;
      const dy = Math.max(18, (y2 - y1) * 0.52);
      const d = `M ${x1} ${y1} C ${x1} ${y1 + dy}, ${x2} ${y2 - dy}, ${x2} ${y2}`;

      const isFork = Math.abs(x1 - x2) > 4 && edge.kind === 'dispatch';
      const cls = [
        'wire-path',
        edge.kind === 'repair' ? 'wire-repair' : '',
        edge.kind === 'merge' ? 'wire-merge' : isFork ? 'wire-fork' : '',
        edge.is_active ? 'wire-active' : '',
      ]
        .filter(Boolean)
        .join(' ');

      const arrowFill =
        edge.kind === 'repair'
          ? 'rgba(234,179,8,0.8)'
          : edge.kind === 'merge'
            ? 'rgba(52,211,153,0.75)'
            : isFork
              ? 'rgba(56,189,248,0.7)'
              : 'rgba(161,161,176,0.6)';

      svgPaths.push(`
        <path class="${cls}" d="${d}" />
        <polygon points="${x2},${y2} ${x2 - 3.6},${y2 - 6} ${x2 + 3.6},${y2 - 6}" fill="${arrowFill}" />
      `);
    }

    const lastNode = dag.nodes.reduce((best, cur) => (cur.col >= best.col ? cur : best), dag.nodes[0]);
    if (lastNode && posMap.has(lastNode.id)) {
      const p = posMap.get(lastNode.id)!;
      prevExitPoint = { x: p.cx, y: p.wireBottomY };
    }

    cursorY += 16;
  });

  const stageH = Math.max(440, cursorY + 20);

  // Continuous left vertical time axis rail
  svgPaths.unshift(
    `<line class="time-rail-line" x1="${railW}" y1="12" x2="${railW}" y2="${stageH - 12}" />`,
    `<polygon points="${railW},${stageH - 8} ${railW - 3.5},${stageH - 15} ${railW + 3.5},${stageH - 15}" fill="rgba(255,255,255,0.2)" />`,
  );

  return `
    <div class="graph-viewport" id="graph-viewport">
      <div class="graph-stage" style="width:${stageW}px;height:${stageH}px">
        <svg class="graph-svg-layer" width="${stageW}" height="${stageH}" viewBox="0 0 ${stageW} ${stageH}">
          ${svgPaths.join('')}
        </svg>
        ${htmlItems.join('')}
      </div>
    </div>
  `;
}

function buildNodeHoverHtml(n: SuperagentNode): string {
  const tools = (n.substeps || []).slice(0, 5);
  const summary =
    n.live_action ||
    n.review_summary ||
    n.mandate_summary ||
    (n.response_preview ? n.response_preview.split('\n').slice(0, 2).join(' ') : '');

  return `
    <div class="hc-head">
      <div>
        <strong style="font-family:var(--mono);color:var(--accent)">${escapeHtml(n.id)}</strong>
        <span style="margin-left:6px;font-weight:600">${escapeHtml(n.worker_role)}</span>
      </div>
      <span class="badge badge-${escapeHtml(n.status)}">${escapeHtml(n.status.replace(/_/g, ' '))}</span>
    </div>
    <div style="font-size:10.5px;color:var(--text-tertiary);font-family:var(--mono)">
      🕒 ${escapeHtml(n.wall_time || '—')} (${escapeHtml(formatOffset(n.offset_seconds))}) · ⏱ ${n.duration_seconds || 0}s · 模型: ${escapeHtml(n.worker_model)}
    </div>
    ${
      n.aitp_skills && n.aitp_skills.length > 0
        ? `<div style="font-size:10.5px;color:var(--gemini);font-family:var(--mono)">🧭 AITP: ${escapeHtml(n.aitp_skills.join(', '))}</div>`
        : ''
    }
    ${summary ? `<div class="hc-summary">${escapeHtml(summary)}</div>` : ''}
    ${
      tools.length > 0
        ? `<div class="hc-tools">
            ${tools.map((t) => `<div>${escapeHtml(t.icon)} ${escapeHtml(t.title.slice(0, 56))}</div>`).join('')}
            ${(n.substeps || []).length > 5 ? `<div style="color:var(--text-tertiary)">…共 ${(n.substeps || []).length} 项工具/步骤</div>` : ''}
          </div>`
        : ''
    }
    <div class="hc-hint">点击查看完整详情 / 打开文件</div>
  `;
}

function renderClickDrawer(node: SuperagentNode): string {
  const files = [...new Set([...(node.changed_files || []), ...(node.target_files || [])])];
  const authBad =
    (node.authority_violations?.forbidden_hits?.length || 0) > 0 ||
    (node.authority_violations?.out_of_scope_hits?.length || 0) > 0;

  let smartActionLabel = '';
  let smartActionPrompt = '';
  if (node.kind === 'fast_path_gate' && node.status === 'fail') {
    smartActionLabel = '打回 Codex 自修';
    smartActionPrompt = `Fast Path gate ${node.id} (${node.mandate_id}) failed in ${node.cwd}. Send failure logs via codex_reply for self-repair.`;
  } else if ((node.kind === 'ticket' || node.kind === 'fast_path_gate') && node.status === 'pass') {
    smartActionLabel = '发起 Codex 独立盲审';
    smartActionPrompt = `Node ${node.id} (${node.mandate_id}) in ${node.cwd} passed. Run codex_blind_review on its produced files.`;
  } else if (node.kind === 'blind_review') {
    smartActionLabel = '由 Router 处理/并入主笔记';
    smartActionPrompt = `Blind review ${node.id} (${node.mandate_id}) returned '${node.verdict}' in ${node.cwd}. Please address any findings or integrate into research.md.`;
  }

  return `
    <div class="drawer-backdrop" id="drawer-backdrop">
      <section class="drawer-sheet" id="drawer-sheet">
        <div class="drawer-head">
          <div style="display:flex;align-items:center;gap:7px;flex-wrap:wrap">
            <strong style="font-family:var(--mono);font-size:13px;color:var(--accent)">${escapeHtml(node.id)}</strong>
            <span class="badge badge-${escapeHtml(node.status)}">${escapeHtml(node.status.replace(/_/g, ' '))}</span>
            <strong>${escapeHtml(node.worker_role)}</strong>
            <span class="status-chip">${escapeHtml(node.mandate_id)} · ${escapeHtml(node.topic_label)}</span>
          </div>
          <div style="display:flex;gap:6px">
            <button data-open-research="${escapeHtml(node.cwd)}">research.md</button>
            <button id="close-drawer-btn">✕ 关闭</button>
          </div>
        </div>

        <div class="meta-grid">
          <div>时间: <strong>${escapeHtml(node.wall_time || '—')} (${escapeHtml(formatOffset(node.offset_seconds))})</strong></div>
          <div>模型: <strong>${escapeHtml(node.worker_model)}</strong></div>
          <div>权限: <strong>${escapeHtml(node.sandbox || 'Router/0-LLM')}</strong></div>
          <div>耗时 / Token: <strong>${node.duration_seconds || 0}s · ${formatTokens(node.tokens)}</strong></div>
          <div>AITP: <strong>${escapeHtml((node.aitp_skills || []).join(', ') || '—')}</strong></div>
          <div>越权检测: <strong style="color:${authBad ? 'var(--err)' : 'var(--ok)'}">${authBad ? '告警' : 'CLEAN'}</strong></div>
        </div>

        ${
          files.length > 0
            ? `<div>
                <div class="section-label">文件产物（点击在侧栏打开）</div>
                <div class="file-pills">
                  ${files
                    .map(
                      (f) =>
                        `<span class="file-pill" data-open-file="${escapeHtml(f)}" data-file-cwd="${escapeHtml(node.cwd)}">${escapeHtml(f)}</span>`,
                    )
                    .join('')}
                </div>
              </div>`
            : ''
        }

        ${
          node.substeps && node.substeps.length > 0
            ? `<div>
                <div class="section-label">工具与命令调用流 (${node.substeps.length})</div>
                <div class="code-box">${node.substeps.map((s) => `${escapeHtml(s.icon)} ${escapeHtml(s.title)}`).join('\n')}</div>
              </div>`
            : ''
        }

        ${
          node.kind === 'blind_review'
            ? `<div>
                <div class="section-label">盲审结论 (${escapeHtml(node.verdict || node.status)})</div>
                ${node.review_summary ? `<div style="margin-bottom:6px;color:var(--text-secondary)">${escapeHtml(node.review_summary)}</div>` : ''}
                ${node.findings
                  .map(
                    (fd) => `<div class="finding-card sev-${escapeHtml(fd.severity)}" style="margin-bottom:5px">
                      <div><strong>[${escapeHtml(fd.severity.toUpperCase())}]</strong> <code>${escapeHtml(fd.location)}</code></div>
                      <div>${escapeHtml(fd.issue)}</div>
                      <div style="color:var(--ok)">Fix: ${escapeHtml(fd.suggested_fix)}</div>
                    </div>`,
                  )
                  .join('')}
                ${
                  node.checked_items.length > 0
                    ? `<details><summary style="cursor:pointer;color:var(--text-secondary)">已核验路径 (${node.checked_items.length})</summary><ul class="bullet-list" style="margin-top:4px">${node.checked_items.map((c) => `<li>${escapeHtml(c)}</li>`).join('')}</ul></details>`
                    : ''
                }
              </div>`
            : node.response_preview
              ? `<div>
                  <div class="section-label">执行摘要</div>
                  <div class="code-box">${escapeHtml(node.response_preview)}</div>
                </div>`
              : ''
        }

        <div>
          <div class="section-label">读取原始文件</div>
          <div style="display:flex;gap:5px;flex-wrap:wrap;margin-bottom:6px">
            ${(['response.md', 'prompt.md', 'summary.json', 'events.jsonl', ...state.artifactFiles] as string[])
              .filter((v, idx, arr) => arr.indexOf(v) === idx)
              .slice(0, 6)
              .map((fn) => `<button data-read-spill="${escapeHtml(fn)}">${escapeHtml(fn)}</button>`)
              .join('')}
          </div>
          ${state.artifactContent !== null ? `<div class="code-box">${escapeHtml(state.artifactContent)}</div>` : ''}
        </div>

        ${
          state.canMessage || state.canUpdateContext
            ? `<div style="display:flex;gap:6px;flex-wrap:wrap;padding-top:6px;border-top:1px solid var(--border-primary)">
                ${state.canUpdateContext ? `<button data-attach-node="1">挂载到下一条对话</button>` : ''}
                ${state.canMessage && smartActionLabel ? `<button class="active-toggle" data-send-prompt="${escapeHtml(smartActionPrompt)}">${escapeHtml(smartActionLabel)}</button>` : ''}
              </div>`
            : ''
        }
      </section>
    </div>
  `;
}

function positionHoverCard(cardEl: HTMLElement, clientX: number, clientY: number) {
  const pad = 12;
  const rect = cardEl.getBoundingClientRect();
  let left = clientX + 14;
  let top = clientY + 14;
  if (left + rect.width > window.innerWidth - pad) {
    left = Math.max(pad, window.innerWidth - rect.width - pad);
  }
  if (top + rect.height > window.innerHeight - pad) {
    top = Math.max(pad, clientY - rect.height - 12);
  }
  cardEl.style.left = `${left}px`;
  cardEl.style.top = `${top}px`;
}

function render() {
  const rootEl = document.getElementById('app');
  if (!rootEl) return;

  const snap = state.snapshot;
  if (!snap) {
    rootEl.innerHTML = `<div class="app-shell"><div class="topbar"><span class="brand-title">反重力 Superagent</span></div></div>`;
    return;
  }

  const drawerNode = state.drawerNodeKey ? nodeLookup.get(state.drawerNodeKey) || null : null;
  const activeSkills = (snap.aitp?.skills || []).filter((s) => s.call_count > 0 || s.active_now);
  const idleSkillsCount = Math.max(0, (snap.aitp?.skills || []).length - activeSkills.length);

  rootEl.innerHTML = `
    <div class="app-shell">
      <header class="topbar">
        <div class="brand">
          <span class="brand-dot ${snap.active_count > 0 ? 'working' : ''}"></span>
          <span class="brand-title">反重力 Superagent</span>
          <span class="status-chip">
            ${snap.active_count > 0 ? `运行中 (${snap.active_count})` : `${snap.mandates.length} 任务 · ${snap.total_nodes} 节点`}
          </span>
        </div>
        <div class="controls">
          <button class="${state.showToolBlocks ? 'active-toggle' : ''}" id="toggle-tools-btn" title="在树上展开/收起工具调用子块">🔧 工具块</button>
          <button id="toggle-order-btn" title="切换纵向时间顺序">${state.chronologicalTasks ? '↓ 时间正序' : '↑ 最新置顶'}</button>
          <select id="root-select" title="课题筛选">
            <option value="ALL" ${state.selectedRoot === 'ALL' ? 'selected' : ''}>全部 (${snap.roots.length})</option>
            ${snap.roots
              .map(
                (r) =>
                  `<option value="${escapeHtml(r.path)}" ${state.selectedRoot === r.path ? 'selected' : ''}>${escapeHtml(r.label.replace(/\s*\/\s*runs$/, ''))}</option>`,
              )
              .join('')}
          </select>
          <button id="refresh-btn" title="刷新">↻</button>
        </div>
      </header>

      <div class="legend-strip">
        <div class="legend-group">
          ${snap.roster
            .map((r) => {
              const dotCls =
                r.lane === 'router' || r.lane === 'gemini_worker'
                  ? 'dot-gemini'
                  : r.lane === 'fast_path'
                    ? 'dot-det'
                    : 'dot-codex';
              const shortRole =
                r.lane === 'router'
                  ? 'Router'
                  : r.lane === 'gemini_worker'
                    ? 'Gemini理论'
                    : r.lane === 'codex_worker'
                      ? 'Codex计算'
                      : r.lane === 'fast_path'
                        ? '0-LLM门控'
                        : 'Codex盲审';
              const tip = `${r.title} [${r.engine}]\n权限: ${r.authority}\n职责: ${r.charter}\n累计: ${r.total_runs} 次 (通过 ${r.pass_count})${r.live_activity ? `\n最近: ${r.live_activity}` : ''}`;
              return `<span class="mini-pill ${r.total_runs > 0 ? 'has-calls' : ''} ${state.laneFilter === r.lane ? 'selected' : ''}" data-lane="${escapeHtml(r.lane)}" data-hover-tip="${escapeHtml(tip)}"><span class="dot ${dotCls}"></span>${escapeHtml(shortRole)} ${r.total_runs}</span>`;
            })
            .join('')}
        </div>

        <div class="legend-group">
          ${activeSkills
            .map((sk) => {
              const tip = `AITP Skill: ${sk.name} (${sk.label})\n用途: ${sk.purpose}\n累计调用: ${sk.call_count} 次 · 最近节点: ${sk.last_step_id || '—'}`;
              return `<span class="mini-pill has-calls ${state.skillFilter === sk.name ? 'selected' : ''}" data-skill="${escapeHtml(sk.name)}" data-hover-tip="${escapeHtml(tip)}">🧭${escapeHtml(shortSkillName(sk.name))}×${sk.call_count}</span>`;
            })
            .join('')}
          ${
            idleSkillsCount > 0
              ? `<span class="mini-pill" data-hover-tip="${escapeHtml(
                  `其余 ${idleSkillsCount} 个已安装 AITP Skill 当前处于待命状态:\n` +
                    (snap.aitp?.skills || [])
                      .filter((s) => s.call_count === 0)
                      .map((s) => `• ${s.name}: ${s.label}`)
                      .join('\n'),
                )}">+${idleSkillsCount} 待命</span>`
              : ''
          }
          ${
            state.laneFilter || state.skillFilter
              ? `<span class="mini-pill selected" id="clear-filter-btn">✕ 清除高亮</span>`
              : ''
          }
        </div>
      </div>

      ${renderVerticalTimeTreeCanvas(snap)}

      <div id="hover-card" class="hover-card" style="display:none"></div>
      ${drawerNode ? renderClickDrawer(drawerNode) : ''}
      ${state.toastText ? `<div class="toast">${escapeHtml(state.toastText)}</div>` : ''}
    </div>
  `;

  // Controls
  document.getElementById('toggle-tools-btn')?.addEventListener('click', () => {
    state.showToolBlocks = !state.showToolBlocks;
    render();
  });

  document.getElementById('toggle-order-btn')?.addEventListener('click', () => {
    state.chronologicalTasks = !state.chronologicalTasks;
    render();
  });

  document.getElementById('root-select')?.addEventListener('change', (ev) => {
    const val = (ev.target as HTMLSelectElement).value;
    state.selectedRoot = val;
    state.drawerNodeKey = null;
    void refreshBoard(val, true);
  });

  document.getElementById('refresh-btn')?.addEventListener('click', () => {
    void refreshBoard(undefined, true);
  });

  document.getElementById('clear-filter-btn')?.addEventListener('click', () => {
    state.laneFilter = null;
    state.skillFilter = null;
    render();
  });

  document.querySelectorAll<HTMLElement>('[data-lane]').forEach((el) => {
    el.addEventListener('click', () => {
      const lane = el.dataset.lane || null;
      state.laneFilter = state.laneFilter === lane ? null : lane;
      render();
    });
  });

  document.querySelectorAll<HTMLElement>('[data-skill]').forEach((el) => {
    el.addEventListener('click', () => {
      const sk = el.dataset.skill || null;
      state.skillFilter = state.skillFilter === sk ? null : sk;
      render();
    });
  });

  // Hover Tooltip (zero DOM re-render, instant 60fps floating card!)
  const hoverCard = document.getElementById('hover-card');
  if (hoverCard) {
    document.querySelectorAll<HTMLElement>('[data-hover-node]').forEach((el) => {
      el.addEventListener('mouseenter', (ev) => {
        const k = el.dataset.hoverNode || '';
        const n = nodeLookup.get(k);
        if (!n) return;
        hoverCard.innerHTML = buildNodeHoverHtml(n);
        hoverCard.style.display = 'flex';
        positionHoverCard(hoverCard, ev.clientX, ev.clientY);
      });
      el.addEventListener('mousemove', (ev) => {
        positionHoverCard(hoverCard, ev.clientX, ev.clientY);
      });
      el.addEventListener('mouseleave', () => {
        hoverCard.style.display = 'none';
      });
    });

    document.querySelectorAll<HTMLElement>('[data-hover-tip]').forEach((el) => {
      el.addEventListener('mouseenter', (ev) => {
        const tip = el.dataset.hoverTip || '';
        if (!tip) return;
        hoverCard.innerHTML = `<div style="white-space:pre-wrap;line-height:1.45;color:var(--text-primary)">${escapeHtml(tip)}</div>`;
        hoverCard.style.display = 'flex';
        positionHoverCard(hoverCard, ev.clientX, ev.clientY);
      });
      el.addEventListener('mousemove', (ev) => {
        positionHoverCard(hoverCard, ev.clientX, ev.clientY);
      });
      el.addEventListener('mouseleave', () => {
        hoverCard.style.display = 'none';
      });
    });
  }

  // Click Block -> Open Detail Drawer
  document.querySelectorAll<HTMLElement>('[data-node-key]').forEach((el) => {
    el.addEventListener('click', (ev) => {
      ev.stopPropagation();
      const k = el.dataset.nodeKey || null;
      state.drawerNodeKey = k;
      state.artifactContent = null;
      state.artifactFiles = [];
      render();
    });
  });

  // Close Drawer on backdrop click or close button
  document.getElementById('close-drawer-btn')?.addEventListener('click', () => {
    state.drawerNodeKey = null;
    render();
  });
  document.getElementById('drawer-backdrop')?.addEventListener('click', (ev) => {
    if ((ev.target as HTMLElement).id === 'drawer-backdrop') {
      state.drawerNodeKey = null;
      render();
    }
  });

  document.querySelectorAll<HTMLElement>('[data-open-file]').forEach((el) => {
    el.addEventListener('click', (ev) => {
      ev.stopPropagation();
      const f = el.dataset.openFile || '';
      const cwd = el.dataset.fileCwd || '';
      if (f) void openWorkspaceFile(cwd, f);
    });
  });

  document.querySelectorAll<HTMLElement>('[data-open-research]').forEach((el) => {
    el.addEventListener('click', () => {
      const cwd = el.dataset.openResearch || '';
      if (cwd) void openWorkspaceFile(cwd, 'research.md');
    });
  });

  document.querySelectorAll<HTMLElement>('[data-read-spill]').forEach((el) => {
    el.addEventListener('click', () => {
      const fn = el.dataset.readSpill || 'response.md';
      if (drawerNode) void loadSpilledFile(drawerNode, fn);
    });
  });

  document.querySelectorAll<HTMLElement>('[data-attach-node]').forEach((el) => {
    el.addEventListener('click', () => {
      if (drawerNode) void attachNodeToChat(drawerNode);
    });
  });

  document.querySelectorAll<HTMLElement>('[data-send-prompt]').forEach((el) => {
    el.addEventListener('click', () => {
      const p = el.dataset.sendPrompt || '';
      if (p) void sendFollowupPrompt(p);
    });
  });
}

window.addEventListener('keydown', (ev) => {
  if (ev.key === 'Escape' && state.drawerNodeKey) {
    state.drawerNodeKey = null;
    render();
  }
});

async function boot() {
  render();
  await app.connect();

  const ctx = app.getHostContext();
  if (ctx?.theme) applyDocumentTheme(ctx.theme);
  if (ctx?.styles?.variables) applyHostStyleVariables(ctx.styles.variables);

  const caps = app.getHostCapabilities() as Record<string, unknown> | undefined;
  state.canMessage = Boolean(caps && 'message' in caps && caps.message);
  state.canUpdateContext = Boolean(caps && 'updateModelContext' in caps && caps.updateModelContext);

  await refreshBoard('ALL', true);

  const loop = async () => {
    if (document.visibilityState === 'visible') {
      await refreshBoard();
    }
    const delay = (state.snapshot?.active_count || 0) > 0 ? 1800 : 3000;
    window.setTimeout(() => void loop(), delay);
  };
  window.setTimeout(() => void loop(), 2000);

  window.setInterval(() => {
    if (!state.snapshot || state.snapshot.active_count === 0 || document.visibilityState !== 'visible') return;
    document.querySelectorAll<HTMLElement>('[data-started-at]').forEach((el) => {
      const st = el.dataset.startedAt || '';
      if (st) el.textContent = `⏱ ${computeLiveElapsed(st)}`;
    });
  }, 1000);
}

void boot();
