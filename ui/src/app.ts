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
  sandbox?: string;
  cwd: string;
  started_at: string;
  heartbeat_at?: string;
  elapsed_seconds: number;
  event_count?: number;
  live_action?: string;
  recent_actions?: string[];
  aitp_skills?: string[];
  aitp_phase?: string;
  topic_label?: string;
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
  parent_ticket_id?: string | null;
  parent_ids?: string[];
  logical_parent_id?: string | null;
  merged_from_ids?: string[];
  edge_kind?: string;
  offset_seconds?: number;
  wall_time?: string;
  substeps?: SubStep[];
  worker_role: string;
  worker_model: string;
  sandbox?: string | null;
  allowed_paths?: string[];
  cwd: string;
  thread_id?: string | null;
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
  recommended_next_action?: string;
  proposed_implication?: string;
  response_preview: string;
  live_action?: string;
  recent_actions?: string[];
  event_count?: number;
  spill_dir: string;
  response_path: string;
  spill_root: string;
  topic_label: string;
}

interface TreeRowMeta {
  id: string;
  depth: number;
  guides: boolean[];
  is_last: boolean;
  child_count: number;
  is_fork: boolean;
  edge_kind: string;
  parent_id?: string | null;
  merged_from: string[];
  offset_seconds: number;
  wall_time: string;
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
  tokens: number;
  duration_seconds: number;
  latest_id?: string | null;
  latest_mandate?: string | null;
  latest_status?: string | null;
  latest_ts?: string | null;
  live_activity?: string;
  owned_files: string[];
}

interface CollabSummary {
  baton_owner: string;
  next_handoff: string;
  gemini_runs: number;
  codex_compute_runs: number;
  verify_and_gate_runs: number;
  gemini_pct: number;
  codex_pct: number;
  verify_pct: number;
  total_tokens: number;
  total_duration_seconds: number;
  authority_violations_count: number;
}

interface CycleStage {
  stage: string;
  title: string;
  primary_skill: string;
  state: 'working' | 'done' | 'attention' | 'pending';
  count: number;
  failed_count: number;
  latest_id?: string | null;
  latest_status?: string | null;
}

interface SkillStat {
  name: string;
  group: 'core' | 'extension' | 'custom';
  phase: string;
  label: string;
  purpose: string;
  installed: boolean;
  call_count: number;
  active_now: boolean;
  last_step_id?: string | null;
  last_ts: string;
  recent_steps: string[];
}

interface BackboneInfo {
  topic: string;
  cwd: string;
  path: string;
  title: string;
  line_count: number;
  mandates: string[];
  has_verified_chain: boolean;
  updated_at: string;
}

interface AitpTelemetry {
  skills_dir: string;
  installed_count: number;
  invoked_unique_count: number;
  total_skill_invocations: number;
  cycle_stages: CycleStage[];
  skills: SkillStat[];
  backbones: BackboneInfo[];
}

interface MandateGroup {
  group_key: string;
  mandate_id: string;
  topic_label: string;
  spill_root: string;
  cwd: string;
  summary: string;
  nodes: SuperagentNode[];
  tree_rows?: TreeRowMeta[];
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
  collab_summary: CollabSummary;
  roster: RosterLane[];
  aitp: AitpTelemetry;
  mandates: MandateGroup[];
  timeline: SuperagentNode[];
}

type TabKey = 'cockpit' | 'flow' | 'division' | 'aitp';

const state: {
  snapshot: BoardSnapshot | null;
  lastSyncedEpochMs: number;
  selectedRoot: string;
  activeTab: TabKey;
  flowMode: 'tree' | 'chrono';
  showSvgDag: boolean;
  expandedSubsteps: Record<string, boolean>;
  laneFilter: string | null;
  skillFilter: string | null;
  selectedNodeKey: string | null;
  artifactContent: string | null;
  artifactFilename: string;
  artifactFiles: string[];
  canMessage: boolean;
  canUpdateContext: boolean;
  inFlight: boolean;
  toastText: string | null;
} = {
  snapshot: null,
  lastSyncedEpochMs: 0,
  selectedRoot: 'ALL',
  activeTab: 'cockpit',
  flowMode: 'tree',
  showSvgDag: true,
  expandedSubsteps: {},
  laneFilter: null,
  skillFilter: null,
  selectedNodeKey: null,
  artifactContent: null,
  artifactFilename: 'response.md',
  artifactFiles: [],
  canMessage: false,
  canUpdateContext: false,
  inFlight: false,
  toastText: null,
};

const app = new App({ name: '反重力 Superagent', version: '0.4.0' }, {});

function showToast(msg: string) {
  state.toastText = msg;
  render();
  window.setTimeout(() => {
    if (state.toastText === msg) {
      state.toastText = null;
      render();
    }
  }, 2600);
}

function nodeKey(n: { spill_root: string; id: string }): string {
  return `${n.spill_root}::${n.id}`;
}

function matchesFilters(n: SuperagentNode): boolean {
  if (state.laneFilter && n.lane !== state.laneFilter) return false;
  if (state.skillFilter && !(n.aitp_skills || []).includes(state.skillFilter)) return false;
  return true;
}

function findSelectedNode(): SuperagentNode | null {
  if (!state.snapshot) return null;
  if (state.selectedNodeKey) {
    for (const m of state.snapshot.mandates) {
      for (const n of m.nodes) {
        if (nodeKey(n) === state.selectedNodeKey) return n;
      }
    }
  }
  const firstMandate = state.snapshot.mandates[0];
  if (firstMandate && firstMandate.nodes.length > 0) {
    const last = firstMandate.nodes[firstMandate.nodes.length - 1];
    state.selectedNodeKey = nodeKey(last);
    return last;
  }
  return null;
}

function applySnapshot(data: unknown) {
  if (!data || typeof data !== 'object') return;
  const snap = data as BoardSnapshot;
  if (!Array.isArray(snap.roster) || !Array.isArray(snap.mandates)) return;
  state.snapshot = snap;
  state.lastSyncedEpochMs = Date.now();
  if (snap.selected_root) {
    state.selectedRoot = snap.selected_root;
  }
  render();
}

app.ontoolinput = ({ arguments: args }) => {
  if (args && typeof args === 'object' && 'spill_root' in args && typeof args.spill_root === 'string') {
    state.selectedRoot = args.spill_root;
  }
};

app.ontoolresult = (result) => {
  if (result?.structuredContent) {
    applySnapshot(result.structuredContent);
  }
};

app.onhostcontextchanged = (ctx) => {
  if (ctx.theme) applyDocumentTheme(ctx.theme);
  if (ctx.styles?.variables) applyHostStyleVariables(ctx.styles.variables);
};

async function refreshBoard(explicitRoot?: string) {
  if (state.inFlight) return;
  state.inFlight = true;
  const targetRoot = explicitRoot ?? state.selectedRoot;
  try {
    const res = await app.callServerTool({
      name: 'app_get_board_snapshot',
      arguments: { spill_root: targetRoot },
    });
    if (res?.structuredContent) {
      applySnapshot(res.structuredContent);
    }
  } catch {
    // View may be closing or server reloading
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
      | { exists?: boolean; content?: string; filename?: string; available_files?: string[] }
      | undefined;
    if (sc) {
      state.artifactFilename = sc.filename || filename;
      state.artifactContent = sc.exists ? sc.content || '(empty file)' : `(file ${filename} not found)`;
      state.artifactFiles = sc.available_files || [];
      render();
    }
  } catch {
    showToast(`Failed to read ${filename}`);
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
    if (res?.isError) {
      showToast(`已在全局视图：请在会话侧栏打开 ${clean}`);
    }
  } catch {
    showToast(`路径: ${clean}`);
  }
}

async function attachNodeToChat(node: SuperagentNode) {
  if (!state.canUpdateContext) return;
  const text = [
    `[Superagent Recall ${node.mandate_id} / ${node.id}]`,
    `Kind: ${node.kind} | Role: ${node.worker_role} | Status: ${node.status}`,
    `AITP Skills: ${(node.aitp_skills || []).join(', ')}`,
    `CWD: ${node.cwd}`,
    `Spill: ${node.spill_dir}`,
    node.verdict ? `Verdict: ${node.verdict}` : '',
    node.review_summary ? `Review Summary: ${node.review_summary}` : '',
    node.response_preview ? `Summary:\n${node.response_preview.slice(0, 1200)}` : '',
  ]
    .filter(Boolean)
    .join('\n');

  try {
    await app.updateModelContext({
      content: [
        {
          type: 'text',
          text,
          _meta: {
            'com.google.antigravity/ui': {
              label: `${node.mandate_id} · ${node.id}`,
            },
          },
        } as never,
      ],
    });
    showToast(`已将 ${node.id} 挂载到下一条消息`);
  } catch {
    showToast('当前视图不支持挂载对话上下文');
  }
}

async function sendFollowupPrompt(promptText: string) {
  if (!state.canMessage) return;
  try {
    await app.sendMessage({
      role: 'user',
      content: [{ type: 'text', text: promptText }],
    });
    showToast('已向主对话发送指令');
  } catch {
    showToast('全局页面无绑定会话，请在右侧栏打开面板后发送');
  }
}

function escapeHtml(s: string): string {
  return String(s || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function kindShortLabel(kind: string): string {
  switch (kind) {
    case 'mandate':
      return 'Mandate 授权';
    case 'gemini_ticket':
      return 'Gemini 推演';
    case 'ticket':
      return 'Codex 计算';
    case 'ticket_reply':
      return 'Codex 自修';
    case 'fast_path_gate':
      return '零LLM门控';
    case 'blind_review':
      return '只读盲审';
    case 'integration':
      return '主笔记回写';
    default:
      return kind;
  }
}

function edgeActionLabel(edgeKind: string): string {
  switch (edgeKind) {
    case 'root':
      return '⚓ 授权锚点';
    case 'dispatch':
      return '🚀 派发工单';
    case 'gate':
      return '⚡ 确定性门控';
    case 'repair':
      return '↩ 失败打回自修';
    case 'review':
      return '🔍 跨模型盲审';
    case 'merge':
      return '⑃ 收敛回写';
    default:
      return '▸ 推进';
  }
}

function statusHexColor(status: string): string {
  switch (status) {
    case 'pass':
    case 'done':
      return '#34d399';
    case 'working':
      return '#ffc799';
    case 'pass_with_caveats':
    case 'revise':
      return '#fbbf24';
    case 'fail':
    case 'block':
    case 'authority_alert':
      return '#f87171';
    default:
      return '#a7a7b3';
  }
}

function engineBadgeClass(engineName: string): string {
  const low = engineName.toLowerCase();
  if (low.includes('gemini')) return 'engine-gemini';
  if (low.includes('zero-llm') || low.includes('deterministic')) return 'engine-det';
  return 'engine-codex';
}

function formatTokens(n: number): string {
  if (!n) return '0 tok';
  if (n >= 1_000_000) return `${(n / 1_000_000).toFixed(2)}M tok`;
  if (n >= 1_000) return `${(n / 1_000).toFixed(1)}k tok`;
  return `${n} tok`;
}

function formatOffset(sec?: number): string {
  const v = Number(sec || 0);
  if (v < 60) return `+${v.toFixed(1)}s`;
  const m = Math.floor(v / 60);
  const rem = (v % 60).toFixed(0).padStart(2, '0');
  return `+${m}m${rem}s`;
}

function computeLiveElapsed(startedIso: string, fallbackSec: number): string {
  if (!startedIso) return `${fallbackSec.toFixed(1)}s`;
  const ms = Date.parse(startedIso);
  if (Number.isNaN(ms)) return `${fallbackSec.toFixed(1)}s`;
  const sec = Math.max(0, (Date.now() - ms) / 1000);
  return `${sec.toFixed(1)}s`;
}

function renderLiveStatusBanner(snap: BoardSnapshot): string {
  const cs = snap.collab_summary;
  const activeRuns = snap.active_runs || [];
  const isWorking = activeRuns.length > 0;

  return `
    <section class="baton-banner ${isWorking ? 'is-working' : ''}">
      <div class="baton-row">
        <div class="baton-main">${escapeHtml(cs?.baton_owner || '就绪')}</div>
        <div class="baton-next"><strong>下一步交接:</strong> ${escapeHtml(cs?.next_handoff || '—')}</div>
      </div>

      ${activeRuns
        .map((act) => {
          const lines = (
            act.recent_actions && act.recent_actions.length > 0
              ? act.recent_actions
              : [act.live_action || 'Running...']
          ).slice(-4);
          return `
            <div class="active-worker-card">
              <div class="active-worker-top">
                <div style="display:flex;align-items:center;gap:7px;flex-wrap:wrap">
                  <span class="status-dot st-working"></span>
                  <strong>${escapeHtml(act.worker_role)}</strong>
                  <span class="mandate-badge">${escapeHtml(act.id)}</span>
                  <span class="topic-pill">${escapeHtml(act.mandate_id)} · ${escapeHtml(act.worker_model)}</span>
                  ${(act.aitp_skills || [])
                    .map((sk) => `<span class="aitp-tag">${escapeHtml(sk)}</span>`)
                    .join('')}
                </div>
                <span class="live-timer" data-started-at="${escapeHtml(act.started_at)}">
                  ⏱ ${computeLiveElapsed(act.started_at, act.elapsed_seconds || 0)} · ${act.event_count || 0} events
                </span>
              </div>
              <div class="live-stream-lines">
                ${lines
                  .map(
                    (ln, idx) =>
                      `<div class="${idx === lines.length - 1 ? 'latest-line' : ''}">▸ ${escapeHtml(ln)}</div>`,
                  )
                  .join('')}
              </div>
            </div>
          `;
        })
        .join('')}
    </section>
  `;
}

/**
 * Render an interactive SVG Fork-Join Topology & Timeline Flow Diagram for a Mandate.
 */
function renderMandateSvgDag(m: MandateGroup, selectedNode: SuperagentNode | null): string {
  const dag = m.dag;
  if (!dag || !dag.nodes || dag.nodes.length === 0) return '';

  const nodeW = 144;
  const nodeH = 50;
  const colStep = 182;
  const rowStep = 68;
  const padX = 14;
  const padY = 14;

  const width = padX * 2 + dag.max_col * colStep + nodeW;
  const height = padY * 2 + Math.ceil(dag.max_row) * rowStep + nodeH;

  const coordMap = new Map<string, { x: number; y: number; dn: DagNodeCoord }>();
  for (const dn of dag.nodes) {
    const x = padX + dn.col * colStep;
    const y = padY + dn.row * rowStep;
    coordMap.set(dn.id, { x, y, dn });
  }

  const edgesSvg = dag.edges
    .map((e) => {
      const src = coordMap.get(e.from);
      const dst = coordMap.get(e.to);
      if (!src || !dst) return '';
      const x1 = src.x + nodeW;
      const y1 = src.y + nodeH / 2;
      const x2 = dst.x;
      const y2 = dst.y + nodeH / 2;
      const dx = Math.max(26, (x2 - x1) * 0.5);
      const pathD = `M ${x1} ${y1} C ${x1 + dx} ${y1}, ${x2 - dx} ${y2}, ${x2} ${y2}`;
      const cls = [
        'dag-edge',
        e.kind === 'repair' ? 'edge-repair' : '',
        e.kind === 'merge' ? 'edge-merge' : '',
        e.is_active ? 'edge-active' : '',
      ]
        .filter(Boolean)
        .join(' ');
      const arrowColor =
        e.kind === 'repair' ? '#fbbf24' : e.kind === 'merge' ? '#7dd3fc' : 'rgba(167,167,179,0.65)';
      const midX = (x1 + x2) / 2;
      const midY = (y1 + y2) / 2 - 5;
      return `
        <path class="${cls}" d="${pathD}" />
        <polygon points="${x2},${y2} ${x2 - 6},${y2 - 3.5} ${x2 - 6},${y2 + 3.5}" fill="${arrowColor}" />
        ${
          e.kind === 'repair'
            ? `<text x="${midX}" y="${midY}" fill="#fbbf24" font-size="9.5" text-anchor="middle" font-family="monospace">自修</text>`
            : e.kind === 'merge' && Math.abs(y1 - y2) > 4
              ? `<text x="${midX}" y="${midY}" fill="#7dd3fc" font-size="9.5" text-anchor="middle" font-family="monospace">汇聚</text>`
              : ''
        }
      `;
    })
    .join('');

  const nodesSvg = dag.nodes
    .map((dn) => {
      const pos = coordMap.get(dn.id)!;
      const nKey = `${m.spill_root}::${dn.id}`;
      const isSel = selectedNode && nodeKey(selectedNode) === nKey;
      const isWork = dn.status === 'working';
      const dotColor = statusHexColor(dn.status);
      const shortId = dn.id.length > 13 ? `${dn.id.slice(0, 12)}…` : dn.id;
      const durTxt = dn.duration_seconds ? `${dn.duration_seconds}s` : '';
      const subTxt = `${kindShortLabel(dn.kind)}${durTxt ? ` · ${durTxt}` : ''}`;

      return `
        <g class="dag-node-group ${isSel ? 'selected' : ''} ${isWork ? 'working' : ''}" data-node-key="${escapeHtml(nKey)}" transform="translate(${pos.x}, ${pos.y})">
          <rect class="dag-node-rect" width="${nodeW}" height="${nodeH}" rx="8" ry="8" />
          <circle cx="12" cy="17" r="4" fill="${dotColor}" />
          <text x="22" y="21" fill="#f4f4f6" font-size="11.5" font-weight="700" font-family="ui-monospace, monospace">${escapeHtml(shortId)}</text>
          <text x="${nodeW - 8}" y="20" fill="#ffc799" font-size="9.5" text-anchor="end" font-family="ui-monospace, monospace">${escapeHtml(formatOffset(dn.offset_seconds))}</text>
          <text x="12" y="38" fill="#a7a7b3" font-size="10.2">${escapeHtml(subTxt)}</text>
        </g>
      `;
    })
    .join('');

  return `
    <div class="dag-scroll">
      <svg class="dag-svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}">
        ${edgesSvg}
        ${nodesSvg}
      </svg>
    </div>
  `;
}

/**
 * Render the Time-Aligned Indented Tree Flow (with expandable micro-step subtrees).
 */
function renderMandateTreeRows(m: MandateGroup, selectedNode: SuperagentNode | null): string {
  const nodesById = new Map<string, SuperagentNode>(m.nodes.map((n) => [n.id, n]));
  const rows: TreeRowMeta[] =
    m.tree_rows && m.tree_rows.length > 0
      ? m.tree_rows
      : m.nodes.map((n, idx) => ({
          id: n.id,
          depth: idx === 0 ? 0 : 1,
          guides: [],
          is_last: idx === m.nodes.length - 1,
          child_count: 0,
          is_fork: false,
          edge_kind: n.edge_kind || 'dispatch',
          parent_id: n.logical_parent_id,
          merged_from: n.merged_from_ids || [],
          offset_seconds: n.offset_seconds || 0,
          wall_time: n.wall_time || '—',
        }));

  const maxDur = Math.max(1, ...m.nodes.map((n) => Number(n.duration_seconds || 0)));

  return `
    <div class="tree-flow">
      ${rows
        .map((row) => {
          const n = nodesById.get(row.id);
          if (!n || !matchesFilters(n)) return '';

          const nKey = nodeKey(n);
          const isSel = Boolean(selectedNode && nodeKey(selectedNode) === nKey);
          const substeps = n.substeps || [];
          // Default-expand substeps on the currently selected node unless explicitly collapsed
          const isSubOpen =
            nKey in state.expandedSubsteps ? state.expandedSubsteps[nKey] : isSel && substeps.length > 0;

          // Build ASCII/Unicode tree trunk prefix
          let guidePrefix = '';
          if (row.depth > 0) {
            for (const hasMore of row.guides) {
              guidePrefix += hasMore ? '│  ' : '   ';
            }
            guidePrefix += row.is_last ? '└─ ' : '├─ ';
          }

          const durPct = Math.min(100, Math.round((Number(n.duration_seconds || 0) / maxDur) * 100));
          const snippet =
            n.live_action ||
            n.review_summary ||
            n.mandate_summary ||
            (n.response_preview ? n.response_preview.split('\n')[0] : '') ||
            '';

          return `
            <div class="tree-row">
              <div class="time-gutter">
                <span class="time-wall">${escapeHtml(row.wall_time || '—')}</span>
                <span class="time-offset">${escapeHtml(formatOffset(row.offset_seconds))}</span>
                ${
                  n.duration_seconds > 0
                    ? `<div class="dur-track" title="耗时 ${n.duration_seconds}s"><div class="dur-fill" style="width:${Math.max(8, durPct)}%"></div></div>`
                    : ''
                }
              </div>

              <div class="tree-branch-cell">
                ${row.depth > 0 ? `<span class="tree-guides">${escapeHtml(guidePrefix)}</span>` : ''}
                <div class="tree-node-card ${isSel ? 'selected' : ''}" data-node-key="${escapeHtml(nKey)}">
                  <div class="tree-node-head">
                    <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap">
                      <span class="status-dot st-${escapeHtml(n.status)}"></span>
                      <span class="mandate-badge">${escapeHtml(n.id)}</span>
                      <span class="edge-tag ek-${escapeHtml(row.edge_kind)}">${escapeHtml(edgeActionLabel(row.edge_kind))}</span>
                      <strong>${escapeHtml(n.worker_role)}</strong>
                      <span class="badge badge-${escapeHtml(n.status)}">${escapeHtml(n.status.replace(/_/g, ' '))}</span>
                      ${
                        row.is_fork
                          ? `<span class="topic-pill" style="color:var(--accent)">⑂ 并行分叉 ×${row.child_count}</span>`
                          : ''
                      }
                      ${
                        row.merged_from && row.merged_from.length > 1
                          ? `<span class="topic-pill" style="color:var(--gemini)">⑃ 汇聚自 ${escapeHtml(row.merged_from.join(', '))}</span>`
                          : ''
                      }
                      ${(n.aitp_skills || [])
                        .slice(0, 3)
                        .map((sk) => `<span class="aitp-tag">${escapeHtml(sk)}</span>`)
                        .join('')}
                    </div>

                    <div style="display:flex;align-items:center;gap:6px">
                      <span class="mandate-stats">${n.duration_seconds ? `${n.duration_seconds}s` : ''}${n.tokens ? ` · ${formatTokens(n.tokens)}` : ''}</span>
                      ${
                        substeps.length > 0
                          ? `<button class="substeps-toggle" data-toggle-substeps="${escapeHtml(nKey)}">${isSubOpen ? '▴ 收起子树' : `▾ 子步骤 (${substeps.length})`}</button>`
                          : ''
                      }
                    </div>
                  </div>

                  ${snippet ? `<div class="tree-node-desc">${escapeHtml(snippet)}</div>` : ''}

                  ${
                    isSubOpen && substeps.length > 0
                      ? `<div class="substeps-tree">
                          ${substeps
                            .map(
                              (st, sIdx) => `
                            <div class="substep-leaf st-${escapeHtml(st.status)}">
                              <span class="substep-branch-char">${sIdx === substeps.length - 1 ? '└─' : '├─'}</span>
                              <span>${escapeHtml(st.icon)}</span>
                              <span title="${escapeHtml(st.title)}">${escapeHtml(st.title)}</span>
                            </div>
                          `,
                            )
                            .join('')}
                        </div>`
                      : ''
                  }
                </div>
              </div>
            </div>
          `;
        })
        .join('')}
    </div>
  `;
}

function renderLogicTimelineSection(
  visibleMandates: MandateGroup[],
  visibleTimeline: SuperagentNode[],
  selectedNode: SuperagentNode | null,
): string {
  return `
    <section class="panel-box">
      <div class="panel-head">
        <div class="panel-title">
          <span>🌳 时空逻辑流程树 (Time × Logic Flow Tree)</span>
        </div>
        <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap">
          <button class="${state.flowMode === 'tree' ? 'primary' : ''}" data-flow-mode="tree">🌳 逻辑树 + 时间线</button>
          <button class="${state.flowMode === 'chrono' ? 'primary' : ''}" data-flow-mode="chrono">⏱ 纯时间序列表</button>
          ${
            state.flowMode === 'tree'
              ? `<button data-toggle-dag="1">${state.showSvgDag ? '隐藏拓扑图' : '显示拓扑图'}</button>`
              : ''
          }
        </div>
      </div>

      ${
        state.flowMode === 'tree'
          ? `<div class="mandates-list">
              ${
                visibleMandates.length === 0
                  ? `<div class="empty-state">当前筛选条件下暂无流程树记录。</div>`
                  : visibleMandates
                      .map(
                        (m) => `
                      <article class="mandate-card">
                        <div class="mandate-head">
                          <div class="mandate-title-row">
                            <span class="mandate-badge">${escapeHtml(m.mandate_id)}</span>
                            <span class="topic-pill">${escapeHtml(m.topic_label)}</span>
                            <span class="topic-pill">${m.branch_count && m.branch_count > 1 ? `⑂ ${m.branch_count} 条并行分支` : '单主干闭环'}</span>
                            ${m.latest_verdict ? `<span class="badge badge-${escapeHtml(m.latest_verdict)}">盲审: ${escapeHtml(m.latest_verdict)}</span>` : ''}
                            ${m.has_authority_alert ? `<span class="badge badge-authority_alert">越权告警</span>` : ''}
                          </div>
                          <span class="mandate-stats">总耗时 ${m.total_duration_seconds}s · ${formatTokens(m.total_tokens)}</span>
                        </div>
                        ${m.summary ? `<div style="font-size:12px;color:var(--text-secondary)">${escapeHtml(m.summary)}</div>` : ''}
                        ${state.showSvgDag ? renderMandateSvgDag(m, selectedNode) : ''}
                        ${renderMandateTreeRows(m, selectedNode)}
                      </article>
                    `,
                      )
                      .join('')
              }
            </div>`
          : `<div class="board-feed">
              ${
                visibleTimeline.length === 0
                  ? `<div class="empty-state">暂无事件流。</div>`
                  : visibleTimeline
                      .map(
                        (n) => `
                      <div class="feed-item" data-node-key="${escapeHtml(nodeKey(n))}">
                        <div class="feed-top">
                          <div style="display:flex;align-items:center;gap:7px;flex-wrap:wrap">
                            <span class="mandate-badge">${escapeHtml(n.id)}</span>
                            <strong>${escapeHtml(n.worker_role)}</strong>
                            <span class="badge badge-${escapeHtml(n.status)}">${escapeHtml(n.status)}</span>
                            ${(n.aitp_skills || []).map((sk) => `<span class="aitp-tag">${escapeHtml(sk)}</span>`).join('')}
                          </div>
                          <span class="mandate-stats">${escapeHtml((n.finished_at || n.started_at || '').replace('T', ' ').replace('Z', ''))}</span>
                        </div>
                        <div class="feed-snippet">${escapeHtml(n.live_action || n.review_summary || n.response_preview || '')}</div>
                      </div>
                    `,
                      )
                      .join('')
              }
            </div>`
      }
    </section>
  `;
}

function renderDivisionSection(snap: BoardSnapshot): string {
  const cs = snap.collab_summary;
  return `
    <section class="panel-box">
      <div class="panel-head">
        <div class="panel-title">
          <span>⚡ 异构多 Agent 实时分工状态</span>
        </div>
        <div class="panel-sub">
          耗时 ${cs.total_duration_seconds}s · ${formatTokens(cs.total_tokens)} · 越权拦截 ${cs.authority_violations_count === 0 ? '0 (全绿)' : `${cs.authority_violations_count} 告警`}
        </div>
      </div>

      <div class="split-wrap">
        <div class="split-bar">
          <div class="split-seg-gemini" style="width:${cs.gemini_pct}%" title="Gemini: ${cs.gemini_runs} 步"></div>
          <div class="split-seg-codex" style="width:${cs.codex_pct}%" title="Codex 计算: ${cs.codex_compute_runs} 步"></div>
          <div class="split-seg-verify" style="width:${cs.verify_pct}%" title="门控+盲审: ${cs.verify_and_gate_runs} 步"></div>
        </div>
        <div class="split-legend">
          <span><strong style="color:var(--gemini)">● Gemini 主控/理论:</strong> ${cs.gemini_runs} 步 (${cs.gemini_pct}%)</span>
          <span><strong style="color:var(--codex)">● Codex 计算/证明:</strong> ${cs.codex_compute_runs} 步 (${cs.codex_pct}%)</span>
          <span><strong style="color:var(--ok)">● 零LLM门控 + 独立盲审:</strong> ${cs.verify_and_gate_runs} 步 (${cs.verify_pct}%)</span>
        </div>
      </div>

      <div class="division-grid">
        ${snap.roster
          .map(
            (r) => `
          <div class="role-card ${r.state === 'working' ? 'working' : ''} ${state.laneFilter === r.lane ? 'active-filter' : ''}" data-lane="${escapeHtml(r.lane)}">
            <div class="role-top">
              <span class="role-name">${escapeHtml(r.title)}</span>
              <span class="badge badge-${escapeHtml(r.state)}">${r.state === 'working' ? `运行中 (${r.active_count})` : r.state === 'ready' ? '已执行' : '待命'}</span>
            </div>
            <div style="display:flex;align-items:center;justify-content:space-between;gap:6px;flex-wrap:wrap">
              <span class="engine-tag ${engineBadgeClass(r.engine)}">${escapeHtml(r.engine)}</span>
              <span class="role-authority">${escapeHtml(r.authority)}</span>
            </div>
            <div class="role-charter">${escapeHtml(r.charter)}</div>
            <div class="role-live" title="${escapeHtml(r.live_activity || '暂无执行记录')}">
              ${escapeHtml(r.live_activity ? `最近: ${r.live_activity}` : '尚无该角色工单')}
            </div>
            ${
              r.owned_files && r.owned_files.length > 0
                ? `<div class="file-pills">
                    ${r.owned_files
                      .slice(0, 2)
                      .map((f) => `<span class="topic-pill" style="font-family:var(--mono);font-size:10px">${escapeHtml(f)}</span>`)
                      .join('')}
                  </div>`
                : ''
            }
            <div class="role-foot">
              <span>${r.total_runs} 次 (✓${r.pass_count}${r.fail_count ? ` / ✗${r.fail_count}` : ''})</span>
              <span>交接 → ${escapeHtml(r.handoff_to)}</span>
            </div>
          </div>
        `,
          )
          .join('')}
      </div>
    </section>
  `;
}

function renderAitpSection(snap: BoardSnapshot): string {
  const aitp = snap.aitp;
  if (!aitp) return '';

  return `
    <section class="panel-box">
      <div class="panel-head">
        <div class="panel-title">
          <span>🧭 AITP 科研循环 & Skill 调用监控</span>
        </div>
        <div class="panel-sub">
          已装 ${aitp.installed_count} 个 Skill · 已激活 ${aitp.invoked_unique_count} 类 · 累计调用 ${aitp.total_skill_invocations} 次
        </div>
      </div>

      <div>
        <div class="section-label">AITP 5 阶段闭环进度</div>
        <div class="cycle-track">
          ${aitp.cycle_stages
            .map(
              (st) => `
            <div class="cycle-step st-${escapeHtml(st.state)}">
              <div class="cycle-step-title">${escapeHtml(st.title)}</div>
              <div class="cycle-step-meta">
                <span class="badge badge-${escapeHtml(st.state)}">${st.state === 'working' ? '进行中' : st.state === 'done' ? '已完成' : st.state === 'attention' ? '需处理' : '待触发'}</span>
                <span>${st.count} 步 ${st.latest_id ? `· ${escapeHtml(st.latest_id)}` : ''}</span>
              </div>
            </div>
          `,
            )
            .join('')}
        </div>
      </div>

      <div>
        <div class="section-label">AITP 核心与本地扩展 Skill 调用矩阵（点击可按 Skill 过滤流程树）</div>
        <div class="skills-grid">
          ${aitp.skills
            .map(
              (sk) => `
            <div class="skill-chip ${sk.call_count > 0 ? 'used' : ''} ${sk.active_now ? 'active-now' : ''} ${state.skillFilter === sk.name ? 'selected-skill' : ''}" data-skill="${escapeHtml(sk.name)}" title="${escapeHtml(sk.purpose)}">
              <div class="skill-top">
                <span class="skill-id">${escapeHtml(sk.name)}</span>
                <span class="skill-count">${sk.active_now ? '● 运行中' : sk.call_count > 0 ? `×${sk.call_count}` : '待命'}</span>
              </div>
              <div class="skill-label">
                <span>${escapeHtml(sk.label)}</span>
                <span style="font-family:var(--mono);font-size:10px;color:var(--text-tertiary)">${escapeHtml(sk.last_step_id || (sk.group === 'core' ? 'Core' : 'Ext'))}</span>
              </div>
            </div>
          `,
            )
            .join('')}
        </div>
      </div>

      ${
        aitp.backbones && aitp.backbones.length > 0
          ? `<div>
              <div class="section-label">活跃课题主笔记 (research.md Backbone)</div>
              <div style="display:flex;flex-direction:column;gap:6px">
                ${aitp.backbones
                  .map(
                    (bb) => `
                  <div class="backbone-row">
                    <div style="display:flex;align-items:center;gap:7px;flex-wrap:wrap">
                      <strong>${escapeHtml(bb.title)}</strong>
                      <span class="topic-pill">${bb.line_count} lines · ${escapeHtml(bb.updated_at)}</span>
                      ${bb.mandates.map((m) => `<span class="mandate-badge">${escapeHtml(m)}</span>`).join('')}
                      <span class="badge badge-${bb.has_verified_chain ? 'pass' : 'pending'}">${bb.has_verified_chain ? '已含核查证据链' : '进行中'}</span>
                    </div>
                    <button data-open-research="${escapeHtml(bb.cwd)}">打开 research.md</button>
                  </div>
                `,
                  )
                  .join('')}
              </div>
            </div>`
          : ''
      }
    </section>
  `;
}

function renderInspector(node: SuperagentNode): string {
  const files = [...new Set([...(node.changed_files || []), ...(node.target_files || [])])];
  const authBad =
    (node.authority_violations?.forbidden_hits?.length || 0) > 0 ||
    (node.authority_violations?.out_of_scope_hits?.length || 0) > 0;

  let smartActionLabel = '';
  let smartActionPrompt = '';
  if (node.kind === 'fast_path_gate' && node.status === 'fail') {
    smartActionLabel = '打回 Codex 自修 (Fast Path Fail)';
    smartActionPrompt = `Fast Path gate ${node.id} (Mandate ${node.mandate_id}, parent ${node.parent_ticket_id || 'ticket'}) failed in ${node.cwd}. Inspect ${node.spill_dir}/summary.json and send the failure logs via codex_reply for worker self-repair.`;
  } else if ((node.kind === 'ticket' || node.kind === 'fast_path_gate') && node.status === 'pass') {
    smartActionLabel = '发起 Codex 独立盲审 (Slow Path)';
    smartActionPrompt = `Ticket/Gate ${node.id} under Mandate ${node.mandate_id} in ${node.cwd} passed. Run codex_blind_review on its produced files to perform an independent AITP verification read.`;
  } else if (node.kind === 'blind_review' && (node.status === 'pass' || node.status === 'pass_with_caveats')) {
    smartActionLabel = '由 Router 并入 research.md';
    smartActionPrompt = `Blind review ${node.id} (Mandate ${node.mandate_id}) returned '${node.verdict}' in ${node.cwd}. Please integrate the verified conclusion and Chain-of-Recall pointer into research.md and log an integration step.`;
  }

  return `
    <section class="inspector">
      <div class="inspector-head">
        <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">
          <span class="mandate-badge">${escapeHtml(node.id)}</span>
          <span class="badge badge-${escapeHtml(node.status)}">${escapeHtml(node.status.replace(/_/g, ' '))}</span>
          <strong>${escapeHtml(node.worker_role)}</strong>
          ${(node.aitp_skills || []).map((sk) => `<span class="aitp-tag">${escapeHtml(sk)}</span>`).join('')}
        </div>
        <button data-open-research="${escapeHtml(node.cwd)}">打开 research.md</button>
      </div>

      <div class="meta-grid">
        <div class="meta-item">Mandate / 上游: <strong>${escapeHtml(node.mandate_id)} ${node.logical_parent_id ? `← ${escapeHtml(node.logical_parent_id)}` : '(Root)'}</strong></div>
        <div class="meta-item">时间坐标: <strong>${escapeHtml(node.wall_time || '—')} (${escapeHtml(formatOffset(node.offset_seconds))})</strong></div>
        <div class="meta-item">模型引擎: <strong>${escapeHtml(node.worker_model)}</strong></div>
        <div class="meta-item">沙箱权限: <strong>${escapeHtml(node.sandbox || 'Router/Deterministic')}</strong></div>
        <div class="meta-item">耗时 / Token: <strong>${node.duration_seconds ? `${node.duration_seconds}s` : '0s'} · ${formatTokens(node.tokens)}</strong></div>
        <div class="meta-item">越权守卫: <strong style="color:${authBad ? 'var(--err)' : 'var(--ok)'}">${authBad ? '发现越权' : 'CLEAN (合规)'}</strong></div>
      </div>

      ${
        authBad
          ? `<div class="finding-card sev-blocking">
              <strong>Subscription-Without-Authority 越权告警</strong>
              <div>触碰禁区: ${escapeHtml((node.authority_violations.forbidden_hits || []).join(', ') || '无')}</div>
              <div>超出授权目录: ${escapeHtml((node.authority_violations.out_of_scope_hits || []).join(', ') || '无')}</div>
            </div>`
          : ''
      }

      ${
        files.length > 0
          ? `<div>
              <div class="section-label">关联/产出文件（点击直接在侧栏打开）</div>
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
        node.kind === 'blind_review'
          ? `<div>
              <div class="section-label">独立对抗盲审结论 (${escapeHtml(node.verdict || node.status)})</div>
              ${node.review_summary ? `<p style="margin:4px 0 8px">${escapeHtml(node.review_summary)}</p>` : ''}
              ${
                node.findings.length > 0
                  ? node.findings
                      .map(
                        (fd) => `<div class="finding-card sev-${escapeHtml(fd.severity)}">
                          <div><strong>[${escapeHtml(fd.severity.toUpperCase())}]</strong> <code>${escapeHtml(fd.location)}</code></div>
                          <div>${escapeHtml(fd.issue)}</div>
                          <div style="color:var(--text-secondary)">证据: ${escapeHtml(fd.evidence)}</div>
                          <div style="color:var(--ok)">建议修复: ${escapeHtml(fd.suggested_fix)}</div>
                        </div>`,
                      )
                      .join('')
                  : `<div style="color:var(--ok);font-size:12px">✓ 零科学/逻辑阻塞问题（0 findings）。</div>`
              }
              ${
                node.checked_items.length > 0
                  ? `<details style="margin-top:6px" open>
                      <summary style="cursor:pointer;color:var(--text-secondary);font-size:12px">已独立核验路径 (${node.checked_items.length})</summary>
                      <ul class="bullet-list" style="margin-top:5px">
                        ${node.checked_items.map((ci) => `<li>${escapeHtml(ci)}</li>`).join('')}
                      </ul>
                    </details>`
                  : ''
              }
              ${
                node.unchecked_items.length > 0
                  ? `<details style="margin-top:4px">
                      <summary style="cursor:pointer;color:var(--warn);font-size:12px">未覆盖边界 / 注意事项 (${node.unchecked_items.length})</summary>
                      <ul class="bullet-list" style="margin-top:5px">
                        ${node.unchecked_items.map((ui) => `<li>${escapeHtml(ui)}</li>`).join('')}
                      </ul>
                    </details>`
                  : ''
              }
            </div>`
          : ''
      }

      ${
        node.checks && node.checks.length > 0
          ? `<div>
              <div class="section-label">Fast Path 零 LLM 确定性门控 (${node.checks.length})</div>
              <div style="display:flex;flex-direction:column;gap:6px">
                ${node.checks
                  .map(
                    (c) => `<div class="check-row">
                      <div style="display:flex;justify-content:space-between;align-items:center;gap:6px">
                        <strong>${escapeHtml(c.name)}</strong>
                        <span class="badge badge-${c.passed ? 'pass' : 'fail'}">${c.passed ? 'PASS' : `EXIT ${c.exit_code}`} · ${c.duration_seconds}s</span>
                      </div>
                      <code style="font-size:11px;color:var(--text-secondary)">$ ${escapeHtml(c.command)}</code>
                      ${c.output_tail ? `<div class="code-box">${escapeHtml(c.output_tail)}</div>` : ''}
                    </div>`,
                  )
                  .join('')}
              </div>
            </div>`
          : ''
      }

      ${
        node.kind !== 'blind_review' && node.kind !== 'fast_path_gate' && node.response_preview
          ? `<div>
              <div class="section-label">节点执行摘要</div>
              <div class="code-box">${escapeHtml(node.response_preview)}</div>
            </div>`
          : ''
      }

      <div>
        <div class="section-label">落盘原始记录 (Spill: <code>${escapeHtml(node.spill_dir)}</code>)</div>
        <div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:6px">
          ${(['response.md', 'prompt.md', 'summary.json', 'events.jsonl', ...state.artifactFiles] as string[])
            .filter((v, idx, arr) => arr.indexOf(v) === idx)
            .slice(0, 7)
            .map((fn) => `<button data-read-spill="${escapeHtml(fn)}">${escapeHtml(fn)}</button>`)
            .join('')}
        </div>
        ${state.artifactContent !== null ? `<div class="code-box">${escapeHtml(state.artifactContent)}</div>` : ''}
      </div>

      ${
        state.canMessage || state.canUpdateContext
          ? `<div class="action-bar">
              ${
                state.canUpdateContext
                  ? `<button data-attach-node="1">挂载到下一条消息 (${escapeHtml(node.id)})</button>`
                  : ''
              }
              ${
                state.canMessage && smartActionLabel
                  ? `<button class="primary" data-send-prompt="${escapeHtml(smartActionPrompt)}">${escapeHtml(smartActionLabel)}</button>`
                  : ''
              }
            </div>`
          : ''
      }
    </section>
  `;
}

function render() {
  const rootEl = document.getElementById('app');
  if (!rootEl) return;

  const snap = state.snapshot;
  if (!snap) {
    rootEl.innerHTML = `
      <div class="app-shell">
        <div class="topbar">
          <div class="brand">
            <span class="brand-dot working"></span>
            <span class="brand-title">反重力 Superagent</span>
            <span class="heartbeat-pill">连接实时遥测中…</span>
          </div>
        </div>
        <div class="empty-state">正在加载时空逻辑流程树、异构多 Agent 分工矩阵与 AITP 调用监控…</div>
      </div>
    `;
    return;
  }

  const selectedNode = findSelectedNode();
  const visibleMandates = snap.mandates.filter((m) => m.nodes.some(matchesFilters));
  const visibleTimeline = snap.timeline.filter(matchesFilters);
  const agoSec = state.lastSyncedEpochMs ? ((Date.now() - state.lastSyncedEpochMs) / 1000).toFixed(1) : '0.0';

  rootEl.innerHTML = `
    <div class="app-shell">
      <header class="topbar">
        <div class="brand">
          <span class="brand-dot ${snap.active_count > 0 ? 'working' : ''}"></span>
          <span class="brand-title">反重力 Superagent 指挥舱</span>
          <span class="heartbeat-pill" id="heartbeat-label">
            ${snap.active_count > 0 ? `🟢 实时运行中 (${snap.active_count})` : `● 实时在线`} · 同步 ${agoSec}s 前
          </span>
        </div>
        <div class="controls">
          <select id="root-select" title="选择课题">
            <option value="ALL" ${state.selectedRoot === 'ALL' ? 'selected' : ''}>全部课题 (${snap.roots.length})</option>
            ${snap.roots
              .map(
                (r) =>
                  `<option value="${escapeHtml(r.path)}" ${state.selectedRoot === r.path ? 'selected' : ''}>${escapeHtml(r.label)}</option>`,
              )
              .join('')}
          </select>
          <button id="refresh-btn">立即刷新</button>
        </div>
      </header>

      ${renderLiveStatusBanner(snap)}

      <nav class="tabs-bar">
        <div class="tab-group">
          <button class="tab-btn ${state.activeTab === 'cockpit' ? 'active' : ''}" data-tab="cockpit">总览指挥舱</button>
          <button class="tab-btn ${state.activeTab === 'flow' ? 'active' : ''}" data-tab="flow">🌳 逻辑流程树 (${snap.total_nodes})</button>
          <button class="tab-btn ${state.activeTab === 'division' ? 'active' : ''}" data-tab="division">分工矩阵 (5)</button>
          <button class="tab-btn ${state.activeTab === 'aitp' ? 'active' : ''}" data-tab="aitp">AITP 监控 (${snap.aitp?.invoked_unique_count || 0}/${snap.aitp?.installed_count || 11})</button>
        </div>
        ${
          state.laneFilter || state.skillFilter
            ? `<button id="clear-filter-btn" style="font-size:11px;padding:3px 8px">清除过滤 (${escapeHtml(state.laneFilter || '')} ${escapeHtml(state.skillFilter || '')})</button>`
            : ''
        }
      </nav>

      ${state.activeTab === 'cockpit' || state.activeTab === 'flow' ? renderLogicTimelineSection(visibleMandates, visibleTimeline, selectedNode) : ''}
      ${state.activeTab === 'cockpit' || state.activeTab === 'division' ? renderDivisionSection(snap) : ''}
      ${state.activeTab === 'cockpit' || state.activeTab === 'aitp' ? renderAitpSection(snap) : ''}

      ${selectedNode ? renderInspector(selectedNode) : ''}
      ${state.toastText ? `<div class="toast">${escapeHtml(state.toastText)}</div>` : ''}
    </div>
  `;

  document.getElementById('root-select')?.addEventListener('change', (ev) => {
    const val = (ev.target as HTMLSelectElement).value;
    state.selectedRoot = val;
    state.selectedNodeKey = null;
    state.artifactContent = null;
    void refreshBoard(val);
  });

  document.getElementById('refresh-btn')?.addEventListener('click', () => {
    void refreshBoard();
  });

  document.getElementById('clear-filter-btn')?.addEventListener('click', () => {
    state.laneFilter = null;
    state.skillFilter = null;
    render();
  });

  document.querySelectorAll<HTMLElement>('[data-flow-mode]').forEach((el) => {
    el.addEventListener('click', () => {
      state.flowMode = (el.dataset.flowMode as 'tree' | 'chrono') || 'tree';
      render();
    });
  });

  document.querySelectorAll<HTMLElement>('[data-toggle-dag]').forEach((el) => {
    el.addEventListener('click', () => {
      state.showSvgDag = !state.showSvgDag;
      render();
    });
  });

  document.querySelectorAll<HTMLElement>('[data-toggle-substeps]').forEach((el) => {
    el.addEventListener('click', (ev) => {
      ev.stopPropagation();
      const k = el.dataset.toggleSubsteps || '';
      if (!k) return;
      const cur =
        k in state.expandedSubsteps
          ? state.expandedSubsteps[k]
          : Boolean(selectedNode && nodeKey(selectedNode) === k);
      state.expandedSubsteps[k] = !cur;
      render();
    });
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

  document.querySelectorAll<HTMLElement>('[data-tab]').forEach((el) => {
    el.addEventListener('click', () => {
      state.activeTab = el.dataset.tab as TabKey;
      render();
    });
  });

  document.querySelectorAll<HTMLElement>('[data-node-key]').forEach((el) => {
    el.addEventListener('click', () => {
      const k = el.dataset.nodeKey || null;
      if (k !== state.selectedNodeKey) {
        state.selectedNodeKey = k;
        state.artifactContent = null;
        state.artifactFiles = [];
        render();
      }
    });
  });

  document.querySelectorAll<HTMLElement>('[data-open-file]').forEach((el) => {
    el.addEventListener('click', () => {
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
      if (selectedNode) void loadSpilledFile(selectedNode, fn);
    });
  });

  document.querySelectorAll<HTMLElement>('[data-attach-node]').forEach((el) => {
    el.addEventListener('click', () => {
      if (selectedNode) void attachNodeToChat(selectedNode);
    });
  });

  document.querySelectorAll<HTMLElement>('[data-send-prompt]').forEach((el) => {
    el.addEventListener('click', () => {
      const p = el.dataset.sendPrompt || '';
      if (p) void sendFollowupPrompt(p);
    });
  });
}

async function boot() {
  render();
  await app.connect();

  const ctx = app.getHostContext();
  if (ctx?.theme) applyDocumentTheme(ctx.theme);
  if (ctx?.styles?.variables) applyHostStyleVariables(ctx.styles.variables);

  const caps = app.getHostCapabilities() as Record<string, unknown> | undefined;
  state.canMessage = Boolean(caps && 'message' in caps && caps.message);
  state.canUpdateContext = Boolean(caps && 'updateModelContext' in caps && caps.updateModelContext);

  if (!state.snapshot) {
    await refreshBoard();
  } else {
    render();
  }

  const loop = async () => {
    if (document.visibilityState === 'visible') {
      await refreshBoard();
    }
    const delay = (state.snapshot?.active_count || 0) > 0 ? 1500 : 2500;
    window.setTimeout(() => void loop(), delay);
  };
  window.setTimeout(() => void loop(), 1800);

  window.setInterval(() => {
    if (!state.snapshot || document.visibilityState !== 'visible') return;
    const hb = document.getElementById('heartbeat-label');
    if (hb && state.lastSyncedEpochMs) {
      const ago = ((Date.now() - state.lastSyncedEpochMs) / 1000).toFixed(1);
      hb.textContent = `${state.snapshot.active_count > 0 ? `🟢 实时运行中 (${state.snapshot.active_count})` : '● 实时在线'} · 同步 ${ago}s 前`;
    }
    document.querySelectorAll<HTMLElement>('[data-started-at]').forEach((el) => {
      const st = el.dataset.startedAt || '';
      if (st) {
        const prev = el.textContent || '';
        const evPart = prev.includes('·') ? prev.slice(prev.indexOf('·')) : '';
        el.textContent = `⏱ ${computeLiveElapsed(st, 0)} ${evPart}`;
      }
    });
  }, 500);
}

void boot();
