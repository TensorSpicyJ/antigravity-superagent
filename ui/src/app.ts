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

interface SideToolBlock {
  icon: string;
  label: string;
  kind: string;
  status: string;
  detail_title: string;
  detail_lines: string[];
  open_file?: string;
}

interface LoopSummary {
  loop_tier?: string;
  tier_badge?: string;
  is_closed: boolean;
  status: 'closed' | 'working' | 'partial';
  title: string;
  conclusion: string;
  loops_completed: string[];
  deliverables: string[];
}

interface ActiveRun {
  id: string;
  kind: string;
  mandate_id: string;
  worker_role: string;
  worker_model: string;
  reasoning_effort?: string;
  cwd: string;
  topic_label?: string;
  started_at: string;
  elapsed_seconds: number;
  event_count?: number;
  live_action?: string;
  recent_actions?: string[];
  aitp_skills?: string[];
}

interface CodexModelSpec {
  slug: string;
  display_name: string;
  default_effort: string;
  efforts: string[];
  description?: string;
  is_configured_default?: boolean;
}

interface GeminiModelSpec {
  slug: string;
  display_name: string;
  tier: string;
  efforts: string[];
  role_fit: string;
}

interface CodexSourceInfo {
  provider: string;
  auth_mode: string;
  base_url: string;
  wire_api: string;
  default_model: string;
  default_reasoning_effort: string;
  service_tier?: string;
  context_window?: number;
  cli_version?: string;
  cli_bin?: string;
  source_label: string;
  available_models?: CodexModelSpec[];
}

interface SuperagentNode {
  id: string;
  kind: string;
  lane: string;
  status: string;
  is_active?: boolean;
  goal_line?: string;
  outcome_line?: string;
  goal_full?: string;
  outcome_full?: string;
  subloop_note?: string;
  side_tools?: SideToolBlock[];
  aitp_skills: string[];
  aitp_phase: string;
  mandate_id: string;
  mandate_summary?: string;
  logical_parent_id?: string | null;
  merged_from_ids?: string[];
  edge_kind?: string;
  logic_tag?: string;
  offset_seconds?: number;
  wall_time?: string;
  substeps?: SubStep[];
  worker_role: string;
  worker_model: string;
  reasoning_effort?: string;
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
  track_kind?: 'research' | 'project' | 'system_test' | 'ambiguous' | string;
}

interface DagNodeCoord {
  id: string;
  kind: string;
  lane: string;
  status: string;
  worker_role: string;
  worker_model?: string;
  reasoning_effort?: string;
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
  default_model?: string;
  default_effort?: string;
  latest_model?: string;
  latest_effort?: string;
  charter: string;
  authority: string;
  handoff_to: string;
  state: 'working' | 'ready' | 'idle';
  active_count: number;
  total_runs: number;
  pass_count: number;
  fail_count: number;
  latest_id?: string | null;
  latest_mandate?: string | null;
  live_activity?: string;
  owned_files?: string[];
}

interface CycleStage {
  stage: string;
  title: string;
  primary_skill: string;
  trigger_hint?: string;
  state: 'working' | 'done' | 'attention' | 'pending';
  count: number;
  failed_count: number;
  latest_id?: string | null;
}

interface LoopTierSpec {
  tier: string;
  badge: string;
  flow: string;
  when: string;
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

interface MandateGroup {
  group_key: string;
  mandate_id: string;
  topic_label: string;
  research_line?: string;
  track_kind?: 'research' | 'project' | 'system_test' | 'ambiguous' | string;
  research_line_ambiguous?: boolean;
  spill_root: string;
  cwd: string;
  summary: string;
  nodes: SuperagentNode[];
  dag?: MandateDag;
  branch_count?: number;
  loop_tier?: string;
  tier_badge?: string;
  loop_summary?: LoopSummary;
  total_duration_seconds: number;
  total_tokens: number;
  has_authority_alert: boolean;
  latest_verdict?: string | null;
  updated_at: string;
}

interface PaperSupersededItem {
  version: string;
  path: string;
  date?: string;
  reason?: string;
}

interface PaperSlot {
  slot_id: string;
  title: string;
  kind: string;
  status: string;
  active_version: string;
  active_path: string;
  active_exists: boolean;
  active_mtime_iso: string;
  source_project?: string;
  source_exists?: boolean;
  samples_included: string[];
  notes?: string;
  newer_than_manuscript?: boolean;
  linked_mandates?: string[];
  superseded_versions: PaperSupersededItem[];
}

interface PaperTextBinding {
  binding_id: string;
  section: string;
  depends_on_slots: string[];
  key_numbers_or_claims: string;
  sync_status: string;
  effective_status: 'synced' | 'needs_sync' | string;
  effective_reason: string;
  last_synced_at?: string;
  last_synced_version?: string;
}

interface PaperDecisionLock {
  id: string;
  category: string;
  rule: string;
  rationale?: string;
  date?: string;
}

interface PaperRevisionLogItem {
  ts: string;
  actor: string;
  slot_id: string;
  action: string;
  summary: string;
}

interface ManagedPaper {
  paper_id: string;
  title: string;
  research_line?: string;
  stage: string;
  venue_or_type?: string;
  cwd: string;
  backbone_note?: string;
  backbone_exists?: boolean;
  authoritative_manuscript: {
    label: string;
    version_tag: string;
    notes?: string;
    path: string;
    exists: boolean;
    mtime_iso: string;
    size_kb: number;
  };
  slots: PaperSlot[];
  text_bindings: PaperTextBinding[];
  locked_decisions: PaperDecisionLock[];
  revision_log: PaperRevisionLogItem[];
  stats: {
    total_slots: number;
    active_on_disk: number;
    superseded_count: number;
    stale_bindings_count: number;
    synced_bindings_count: number;
    locked_decisions_count: number;
    newer_figures_than_manuscript: string[];
  };
}

interface PapersHubSnapshot {
  manifest_path: string;
  paper_count: number;
  total_slots: number;
  total_superseded_versions: number;
  total_stale_bindings: number;
  papers: ManagedPaper[];
}

interface ResearchLineSpec {
  slug: string;
  label: string;
  track_kind?: string;
  status: string;
  description?: string;
}

interface TopicSummary {
  topic: string;
  topic_label: string;
  track_kind?: 'research' | 'project' | 'system_test' | 'ambiguous' | string;
  is_test_topic?: boolean;
  is_ambiguous?: boolean;
  mandate_count: number;
  node_count: number;
  active_count: number;
  updated_at: string;
}

interface BoardSnapshot {
  generated_at: string;
  selected_root: string;
  roots: Array<{ path: string; label: string; updated_at: string }>;
  topics?: TopicSummary[];
  available_research_lines?: ResearchLineSpec[];
  available_project_tracks?: ResearchLineSpec[];
  codex_source?: CodexSourceInfo;
  gemini_default?: { model: string; reasoning_effort: string; fleet?: GeminiModelSpec[] };
  active_count: number;
  active_runs: ActiveRun[];
  total_nodes: number;
  collab_summary: {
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
  };
  roster: RosterLane[];
  aitp: {
    installed_count: number;
    invoked_unique_count: number;
    total_skill_invocations: number;
    loop_tiers?: LoopTierSpec[];
    cycle_stages: CycleStage[];
    skills: SkillStat[];
    backbones: BackboneInfo[];
  };
  papers_hub?: PapersHubSnapshot;
  mandates: MandateGroup[];
  timeline?: SuperagentNode[];
}

interface CanvasFocusAnchor {
  nodeKey: string;
  nodeId: string;
  cx: number;
  cy: number;
  zoneTopY: number;
  zoneBottomY: number;
  loopContentW: number;
}

type TabId = 'tree' | 'papers' | 'division' | 'aitp' | 'ledger';

const state: {
  snapshot: BoardSnapshot | null;
  lastFingerprint: string;
  activeTab: TabId;
  selectedTopic: string;
  userPinnedTopic: boolean;
  selectedPaperId: string | null;
  chronologicalTasks: boolean;
  showSideTools: boolean;
  laneFilter: string | null;
  skillFilter: string | null;
  drawerNodeKey: string | null;
  artifactContent: string | null;
  artifactFiles: string[];
  canMessage: boolean;
  canUpdateContext: boolean;
  inFlight: boolean;
  pendingRender: boolean;
  toastText: string | null;
  canvas: {
    scale: number;
    panX: number;
    panY: number;
    fittedTopic: string;
    userPanned: boolean;
    lastFocusedNodeKey: string;
    latestFocus: CanvasFocusAnchor | null;
    firstFocus: CanvasFocusAnchor | null;
    stageW: number;
    stageH: number;
    isDragging: boolean;
    didMove: boolean;
    startClientX: number;
    startClientY: number;
    startPanX: number;
    startPanY: number;
    suppressClickUntil: number;
  };
} = {
  snapshot: null,
  lastFingerprint: '',
  activeTab: 'tree',
  selectedTopic: '',
  userPinnedTopic: false,
  selectedPaperId: null,
  chronologicalTasks: true,
  showSideTools: true,
  laneFilter: null,
  skillFilter: null,
  drawerNodeKey: null,
  artifactContent: null,
  artifactFiles: [],
  canMessage: false,
  canUpdateContext: false,
  inFlight: false,
  pendingRender: false,
  toastText: null,
  canvas: {
    scale: 1,
    panX: 10,
    panY: 8,
    fittedTopic: '',
    userPanned: false,
    lastFocusedNodeKey: '',
    latestFocus: null,
    firstFocus: null,
    stageW: 600,
    stageH: 520,
    isDragging: false,
    didMove: false,
    startClientX: 0,
    startClientY: 0,
    startPanX: 0,
    startPanY: 0,
    suppressClickUntil: 0,
  },
};

const app = new App({ name: '反重力 Superagent', version: '1.3.0' }, {});
const nodeLookup = new Map<string, SuperagentNode>();
const sideToolLookup = new Map<string, { node: SuperagentNode; tool: SideToolBlock }>();

function computeFingerprint(snap: BoardSnapshot): string {
  const activeKey = (snap.active_runs || [])
    .map((a) => `${a.id}:${a.event_count || 0}:${a.live_action || ''}:${a.worker_model || ''}:${a.reasoning_effort || ''}`)
    .join('|');
  const mandateKey = (snap.mandates || [])
    .map(
      (m) =>
        `${m.group_key}:${m.track_kind || 'research'}:${m.research_line || m.topic_label}:${m.nodes
          .map(
            (n) =>
              `${n.id}:${n.status}:${n.worker_model || ''}:${n.reasoning_effort || ''}:${(n.side_tools || []).length}:${n.outcome_line || ''}`,
          )
          .join(',')}`,
    )
    .join('||');
  const papersKey = (snap.papers_hub?.papers || [])
    .map(
      (p) =>
        `${p.paper_id}:${p.stats.stale_bindings_count}:${p.slots.map((s) => `${s.slot_id}@${s.active_version}`).join(',')}:${p.revision_log.length}`,
    )
    .join('|');
  return `${snap.selected_root}#${snap.total_nodes}#${activeKey}#${mandateKey}#${papersKey}`;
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
  if (state.canvas.isDragging) {
    state.pendingRender = true;
    return;
  }
  state.pendingRender = false;
  render();
}

app.ontoolinput = () => {};

app.ontoolresult = (result) => {
  if (result?.structuredContent) {
    const sc = result.structuredContent as BoardSnapshot;
    if (sc.selected_root && sc.selected_root !== 'ALL') {
      void refreshBoard(true);
    } else {
      applySnapshot(sc, true);
    }
  }
};

app.onhostcontextchanged = (ctx) => {
  if (ctx.theme) applyDocumentTheme(ctx.theme);
  if (ctx.styles?.variables) applyHostStyleVariables(ctx.styles.variables);
};

async function refreshBoard(force = false) {
  if (state.inFlight) return;
  state.inFlight = true;
  try {
    const res = await app.callServerTool({
      name: 'app_get_board_snapshot',
      arguments: { spill_root: 'ALL' },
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
    `Role: ${node.worker_role} | Model: ${node.worker_model} (effort: ${node.reasoning_effort || 'high'}) | Status: ${node.status}`,
    `Goal: ${node.goal_line || ''}`,
    `Outcome: ${node.outcome_line || ''}`,
    `AITP: ${(node.aitp_skills || []).join(', ')}`,
    `CWD: ${node.cwd}`,
    node.review_summary || node.response_preview.slice(0, 800),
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

async function markPaperBindingSynced(paperId: string, bindingId: string) {
  try {
    const res = await app.callServerTool({
      name: 'app_paper_mark_synced',
      arguments: { paper_id: paperId, binding_id: bindingId },
    });
    if (res?.structuredContent) {
      applySnapshot(res.structuredContent, true);
      showToast(`已标记同步: ${bindingId}`);
    }
  } catch {
    showToast('标记失败，请刷新重试');
  }
}

async function reassignMandateResearchLine(
  mandateId: string,
  encodedSelection: string,
  spillRoot: string,
) {
  if (!mandateId || !encodedSelection) return;
  let trackKind = 'auto';
  let targetLabel = encodedSelection;
  if (encodedSelection.startsWith('project::')) {
    trackKind = 'project';
    targetLabel = encodedSelection.slice('project::'.length);
  } else if (encodedSelection.startsWith('research::')) {
    trackKind = 'research';
    targetLabel = encodedSelection.slice('research::'.length);
  } else if (encodedSelection.startsWith('system_test::')) {
    trackKind = 'system_test';
    targetLabel = encodedSelection.slice('system_test::'.length);
  }
  try {
    const res = await app.callServerTool({
      name: 'app_set_mandate_research_line',
      arguments: {
        mandate_id: mandateId,
        research_line: targetLabel,
        track_kind: trackKind,
        spill_root: spillRoot || 'ALL',
      },
    });
    if (res?.structuredContent) {
      state.selectedTopic = targetLabel;
      state.userPinnedTopic = true;
      state.canvas.fittedTopic = '';
      applySnapshot(res.structuredContent, true);
      showToast(
        `已将 ${mandateId} 归属到${trackKind === 'project' ? '工程任务' : '研究线'}：${targetLabel}`,
      );
    }
  } catch {
    showToast('归属修改失败，请刷新重试');
  }
}

function basenameOf(p: string): string {
  const clean = String(p || '').replace(/\/+$/, '');
  const idx = clean.lastIndexOf('/');
  return idx >= 0 ? clean.slice(idx + 1) : clean;
}

function shortBlockLabel(n: SuperagentNode): string {
  if (n.logic_tag) return n.logic_tag;
  if (n.logical_parent_id) return `↳ 承接 ← ${n.logical_parent_id}`;
  if (n.kind === 'mandate') return '🎯 总目标立项';
  return '↳ 推进';
}

function modelPillClass(model: string, kind = ''): string {
  const low = (model || '').toLowerCase();
  if (kind === 'fast_path_gate' || low.includes('0-llm') || low.includes('deterministic')) return 'mp-det';
  if (low.includes('gemini')) return 'mp-gemini';
  return 'mp-codex';
}

function normalizeEffortKey(effort?: string, kind = ''): string {
  const e = (effort || '').trim().toLowerCase();
  if (kind === 'fast_path_gate' || e === 'deterministic' || e === '0-llm') return 'deterministic';
  if (e === 'ultra' || e === 'max' || e === 'xhigh' || e === 'high' || e === 'medium' || e === 'low') return e;
  return e || 'high';
}

function formatEffortBadge(effort?: string, kind = ''): string {
  const k = normalizeEffortKey(effort, kind);
  if (k === 'deterministic') return '确定性·无推理';
  return `思考:${k}`;
}

function buildCodexSourceTip(cs?: CodexSourceInfo): string {
  if (!cs) return '';
  const ctxK = cs.context_window ? `${Math.round(cs.context_window / 1000)}K` : '—';
  const fleetSlugs = (cs.available_models || []).slice(0, 6).map((m) => m.slug).join(', ');
  return [
    `Codex 接入源: ${cs.source_label}`,
    `后端端点: ${cs.base_url || 'default'} (wire: ${cs.wire_api || 'responses'})`,
    `认证模式: ${cs.auth_mode}${cs.service_tier ? ` · tier=${cs.service_tier}` : ''}`,
    `config.toml 默认: ${cs.default_model} · ${cs.default_reasoning_effort} (${ctxK} ctx)`,
    fleetSlugs ? `可用模型矩阵 (${(cs.available_models || []).length}): ${fleetSlugs}` : '',
    cs.cli_version || cs.cli_bin ? `本地 CLI: ${cs.cli_bin || 'codex'} (${cs.cli_version || ''})` : '',
  ]
    .filter(Boolean)
    .join('\n');
}

function outcomeToneClass(n: SuperagentNode): string {
  if (n.status === 'working') return 'out-work';
  if (n.status === 'fail' || n.status === 'block' || n.status === 'authority_alert') return 'out-fail';
  if (n.status === 'revise' || n.status === 'pass_with_caveats') return 'out-warn';
  if (n.kind === 'mandate') return '';
  return 'out-pass';
}

function shortSkillName(sk: string): string {
  return sk
    .replace(/^aitp-human-/, '')
    .replace(/^aitp-/, '')
    .replace(/^experimental-/, 'exp-')
    .replace(/^codex-/, '');
}

function engineBadgeClass(eng: string): string {
  const low = eng.toLowerCase();
  if (low.includes('gemini')) return 'eng-gemini';
  if (low.includes('codex')) return 'eng-codex';
  return 'eng-det';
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

const SHARED_REPO_FOLDER_NAMES = new Set([
  'experiment-data-center',
  'playground',
  'workspace',
  'agent-workspace',
  'superagent-runs',
  'runs',
  'tmp',
]);

function shortTopicOf(rawLabel?: string, cwd?: string): string {
  const cleaned = String(rawLabel || '')
    .replace(/\s*\/\s*runs$/, '')
    .trim();
  if (cleaned && cleaned !== 'workspace / superagent-runs' && !SHARED_REPO_FOLDER_NAMES.has(cleaned.toLowerCase())) {
    return cleaned;
  }
  if (cwd) {
    const b = basenameOf(cwd);
    if (b && !SHARED_REPO_FOLDER_NAMES.has(b.toLowerCase())) return b;
  }
  return '❓ 待确认研究线';
}

function topicIconOf(t: {
  topic: string;
  track_kind?: string;
  active_count?: number;
  is_test_topic?: boolean;
  is_ambiguous?: boolean;
}): string {
  if ((t.active_count || 0) > 0) return '🟢';
  if (t.is_ambiguous || t.track_kind === 'ambiguous' || t.topic.startsWith('❓')) return '❓';
  if (t.is_test_topic || t.track_kind === 'system_test' || t.topic.startsWith('🧪')) return '🧪';
  if (t.track_kind === 'project') return '🛠️';
  return '🔬';
}

function getAvailableTopics(snap: BoardSnapshot): TopicSummary[] {
  if (snap.topics && snap.topics.length > 0) return snap.topics;
  const map = new Map<string, TopicSummary>();
  for (const m of snap.mandates) {
    const tp = shortTopicOf(m.topic_label, m.cwd);
    const act = m.nodes.filter((n) => n.status === 'working').length;
    const prev = map.get(tp) || {
      topic: tp,
      topic_label: m.topic_label,
      mandate_count: 0,
      node_count: 0,
      active_count: 0,
      updated_at: '',
    };
    prev.mandate_count += 1;
    prev.node_count += m.nodes.length;
    prev.active_count += act;
    if (m.updated_at >= prev.updated_at) prev.updated_at = m.updated_at;
    map.set(tp, prev);
  }
  return [...map.values()];
}

function resolveCurrentTopic(snap: BoardSnapshot): string {
  const topics = getAvailableTopics(snap);
  if (topics.length === 0) return '';
  const validNames = new Set(topics.map((t) => t.topic));
  const runningTopic = topics.find((t) => t.active_count > 0);
  if (!state.userPinnedTopic) {
    const autoPick = runningTopic ? runningTopic.topic : topics[0].topic;
    state.selectedTopic = autoPick;
    return autoPick;
  }
  if (state.selectedTopic && validNames.has(state.selectedTopic)) {
    return state.selectedTopic;
  }
  state.selectedTopic = (runningTopic || topics[0]).topic;
  return state.selectedTopic;
}

function renderTopicTreeBar(snap: BoardSnapshot, currentTopic: string): string {
  const topics = getAvailableTopics(snap);
  if (topics.length === 0) return '';
  return `
    <div class="topic-tree-bar">
      <div class="topic-tree-pills">
        <span style="font-size:10.8px;color:var(--text-tertiary);font-weight:600;margin-right:2px">独立进程树:</span>
        ${topics
          .map((t) => {
            const isSel = t.topic === currentTopic;
            const isRun = t.active_count > 0;
            const isTest = Boolean(t.is_test_topic || t.track_kind === 'system_test' || t.topic.startsWith('🧪'));
            const isAmbig = Boolean(t.is_ambiguous || t.track_kind === 'ambiguous' || t.topic.startsWith('❓'));
            const isProj = t.track_kind === 'project';
            const icon = topicIconOf(t);
            const cleanName = t.topic.replace(/^[🧪❓📂🟢🔬🛠️]\s*/, '');
            const kindHint = isProj
              ? '非科研 · 多Agent工程/通用任务'
              : isTest
                ? '系统测试样例'
                : isAmbig
                  ? '待确认归属'
                  : 'AITP 科研研究线';
            return `
              <button
                class="topic-tree-btn ${isSel ? 'active' : ''} ${isRun ? 'has-running' : ''} ${isProj ? 'is-project-topic' : ''} ${isTest ? 'is-test-topic' : ''} ${isAmbig ? 'is-ambiguous-topic' : ''}"
                data-select-topic="${escapeHtml(t.topic)}"
                title="切换到「${escapeHtml(cleanName)}」的独立进程树（${kindHint}）"
              >
                <span>${icon} ${escapeHtml(cleanName)}</span>
                <span class="status-chip">${t.mandate_count}任务 · ${t.node_count}节点${isRun ? ' · 运行中' : ''}</span>
              </button>
            `;
          })
          .join('')}
      </div>
    </div>
  `;
}

function renderActiveLiveStrip(snap: BoardSnapshot, currentTopic: string): string {
  if (!snap.active_runs || snap.active_runs.length === 0) return '';
  return `
    <section class="live-banner">
      ${snap.active_runs
        .map((act) => {
          const latest =
            act.recent_actions && act.recent_actions.length > 0
              ? act.recent_actions[act.recent_actions.length - 1]
              : act.live_action || '正在执行…';
          const actTopic = shortTopicOf(act.topic_label, act.cwd);
          const isOtherTopic = currentTopic !== actTopic;
          return `
            <div class="live-banner-row">
              <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap">
                <span class="dot dot-gemini"></span>
                <strong>实时运行: ${escapeHtml(act.id)}</strong>
                <span class="model-pill ${modelPillClass(act.worker_model, act.kind)}">${escapeHtml(act.worker_model)}</span>
                <span class="effort-pill ef-${escapeHtml(normalizeEffortKey(act.reasoning_effort, act.kind))}">${escapeHtml(formatEffortBadge(act.reasoning_effort, act.kind))}</span>
                <span class="status-chip">📂 课题: ${escapeHtml(actTopic)} · ${escapeHtml(act.mandate_id)}</span>
              </div>
              <div style="display:flex;align-items:center;gap:6px">
                <button class="${isOtherTopic ? 'active-toggle' : ''}" data-focus-topic="${escapeHtml(actTopic)}">
                  ${isOtherTopic ? `🎯 切到 ${escapeHtml(actTopic)} 进程树` : '🎯 定位当前节点'}
                </button>
                <span class="status-chip" data-started-at="${escapeHtml(act.started_at)}">
                  ⏱ ${computeLiveElapsed(act.started_at)} · ${act.event_count || 0} events
                </span>
              </div>
            </div>
            <div class="live-stream-tail">▸ ${escapeHtml(latest)}</div>
          `;
        })
        .join('')}
    </section>
  `;
}

/**
 * HOMEPAGE: Per-Topic Dedicated Vertical Time-Tree Process Graph
 * - Strictly 1 Research Topic = 1 Isolated Process Tree (different topics NEVER mix on one tree!)
 * - Inside the selected topic, Y-axis = chronological time flowing top -> bottom
 * - Tool calls are mounted directly to the SIDE of each Block as mini-Blocks (hover for full detail)
 */
function renderVerticalTimeTreeCanvas(snap: BoardSnapshot, currentTopic: string): string {
  sideToolLookup.clear();
  const mandatesFiltered = snap.mandates.filter(
    (m) => !currentTopic || shortTopicOf(m.topic_label, m.cwd) === currentTopic,
  );
  if (mandatesFiltered.length === 0) {
    return `<div class="graph-viewport" style="display:flex;align-items:center;justify-content:center;color:var(--text-secondary)">该课题下暂无进程记录</div>`;
  }

  const orderedMandates = state.chronologicalTasks
    ? [...mandatesFiltered].reverse()
    : [...mandatesFiltered];

  // Identify the newest / currently active focal node in this topic (mandatesFiltered[0] is always the newest Mandate)
  const newestMandate = mandatesFiltered[0];
  let targetLatestNodeKey = '';
  if (newestMandate && newestMandate.nodes.length > 0) {
    const workingNode = newestMandate.nodes.find((n) => n.status === 'working');
    if (workingNode) {
      targetLatestNodeKey = nodeKey(workingNode);
    } else {
      const sortedNewest = [...newestMandate.nodes].sort((a, b) =>
        (a.finished_at || a.started_at || '').localeCompare(b.finished_at || b.started_at || ''),
      );
      targetLatestNodeKey = nodeKey(sortedNewest[sortedNewest.length - 1]);
    }
  }
  state.canvas.latestFocus = null;
  state.canvas.firstFocus = null;

  const railW = 58;
  const blockW = 262;
  const blockH = 122;
  const sideWireW = 12;
  const sideBlockW = 92;
  const sideBlockH = 19;
  const sideGapY = 3;
  const unitW = state.showSideTools ? blockW + sideWireW + sideBlockW : blockW;
  const laneGapX = state.showSideTools ? 398 : 290;
  const baseLevelStepY = 156;
  const subloopStepBonusY = 38;
  const interLoopGapY = 48;

  const maxBranches = Math.max(
    1,
    ...orderedMandates.map((m) => Math.ceil((m.dag?.max_row || 0) + 1)),
  );
  const stageW = Math.max(540, railW + maxBranches * laneGapX + 28);
  const availContentW = stageW - railW - 28;

  let cursorY = 16;
  const zoneBgItems: string[] = [];
  const svgPaths: string[] = [];
  const htmlItems: string[] = [];

  let prevLoopAnchor: { x: number; zoneBottomY: number } | null = null;

  orderedMandates.forEach((m, loopIdx) => {
    const dag = m.dag;
    if (!dag || dag.nodes.length === 0) return;

    const nodesById = new Map<string, SuperagentNode>(m.nodes.map((n) => [n.id, n]));
    const taskBranches = Math.ceil((dag.max_row || 0) + 1);
    const taskContentW = (taskBranches - 1) * laneGapX + unitW;
    const xCenterShift = Math.max(0, Math.round((availContentW - taskContentW) / 2));

    const zoneTopY = cursorY;
    const zoneLeftX = railW + 6;
    const zoneW = stageW - railW - 14;

    // Inter-loop separator wire & label in the dedicated 48px gap between consecutive Loop Zones
    if (prevLoopAnchor) {
      const gapMidY = Math.round((prevLoopAnchor.zoneBottomY + zoneTopY) / 2);
      const cxStage = Math.round(zoneLeftX + zoneW / 2);
      svgPaths.push(`
        <path d="M ${prevLoopAnchor.x} ${prevLoopAnchor.zoneBottomY} C ${prevLoopAnchor.x} ${gapMidY}, ${cxStage} ${gapMidY}, ${cxStage} ${zoneTopY}" fill="none" stroke="rgba(148,163,184,0.28)" stroke-width="1.5" stroke-dasharray="5 4" />
        <polygon points="${cxStage},${zoneTopY} ${cxStage - 3.6},${zoneTopY - 6} ${cxStage + 3.6},${zoneTopY - 6}" fill="rgba(148,163,184,0.45)" />
      `);
    }

    // Task header band (strict single-row 32px height inside top of Loop Zone — never wraps onto blocks!)
    const shortTopic = shortTopicOf(m.research_line || m.topic_label, m.cwd);
    const isTaskWorking = m.nodes.some((n) => n.status === 'working');
    const isAmbig = Boolean(m.research_line_ambiguous || m.track_kind === 'ambiguous' || shortTopic.startsWith('❓'));
    const isProj = m.track_kind === 'project';
    const isSysTest = m.track_kind === 'system_test' || shortTopic.startsWith('🧪');
    const tierCls = m.loop_tier || m.loop_summary?.loop_tier || 'explore';
    const tierBadge = m.tier_badge || m.loop_summary?.tier_badge || '';

    const researchCatalog = [...new Set([
      ...(snap.available_research_lines || []).map((rl) => rl.label),
      ...(!isProj && !isAmbig && !isSysTest ? [shortTopic] : []),
    ])];
    const projectCatalog = [...new Set([
      ...(snap.available_project_tracks || []).map((pt) => pt.label),
      ...snap.mandates.filter((om) => om.track_kind === 'project').map((om) => shortTopicOf(om.research_line || om.topic_label, om.cwd)),
      ...(isProj ? [shortTopic] : []),
    ])];
    const kindPrefixLabel = isAmbig ? '归属:' : isProj ? '🛠️ 工程:' : isSysTest ? '归属:' : '🔬 研究线:';
    const bandTopY = zoneTopY + 10;

    htmlItems.push(`
      <div class="task-band ${isAmbig ? 'task-band-ambig' : ''} ${isProj ? 'task-band-proj' : ''}" style="left:${zoneLeftX + 10}px;width:${zoneW - 20}px;right:auto;top:${bandTopY}px;${isTaskWorking ? 'border-color:var(--gemini);background:rgba(56,189,248,0.09);color:var(--text-primary)' : ''}">
        <span class="task-band-left">
          <span class="loop-seq-chip">Loop ${loopIdx + 1}</span>
          ${isTaskWorking ? '<span style="color:var(--gemini);font-weight:700">🟢 运行中 ·</span>' : ''}
          <strong>${escapeHtml(m.mandate_id)}</strong>
          <span>· ${kindPrefixLabel}</span>
          <select
            class="line-retag-select ${isAmbig ? 'is-ambig' : ''}"
            data-retag-mandate="${escapeHtml(m.mandate_id)}"
            data-retag-root="${escapeHtml(m.spill_root)}"
            title="自动识别当前归属（支持科研研究线与非科研多Agent工程任务，点击可一键切换）"
          >
            ${isAmbig ? `<option value="${escapeHtml(shortTopic)}" selected disabled>${escapeHtml(shortTopic)}</option>` : ''}
            <optgroup label="🔬 科研研究线 (AITP)">
              ${researchCatalog
                .map(
                  (lbl) =>
                    `<option value="research::${escapeHtml(lbl)}" ${!isProj && !isSysTest && lbl === shortTopic ? 'selected' : ''}>🔬 ${escapeHtml(lbl)}</option>`,
                )
                .join('')}
            </optgroup>
            <optgroup label="🛠️ 工程 / 通用多Agent任务">
              ${projectCatalog
                .map(
                  (lbl) =>
                    `<option value="project::${escapeHtml(lbl)}" ${isProj && lbl === shortTopic ? 'selected' : ''}>🛠️ ${escapeHtml(lbl)}</option>`,
                )
                .join('')}
            </optgroup>
            <optgroup label="🧪 系统测试">
              <option value="system_test::🧪 系统测试样例" ${isSysTest ? 'selected' : ''}>🧪 系统测试样例</option>
            </optgroup>
          </select>
          ${isAmbig ? '<span class="ambig-hint">← 请确认</span>' : ''}
          ${tierBadge ? `<span class="tier-chip tier-${escapeHtml(tierCls)}">${escapeHtml(tierBadge)}</span>` : ''}
        </span>
        <span class="task-band-right">${m.nodes.length} 节点 · ${Math.round(m.total_duration_seconds)}s</span>
      </div>
    `);
    cursorY = bandTopY + 32 + 16;

    // Compute vertical Y positions per DAG depth level (adding room when a level has a sub-loop closure pill)
    const maxLevel = dag.max_col;
    const levelY: number[] = [];
    for (let lvl = 0; lvl <= maxLevel; lvl++) {
      levelY[lvl] = cursorY;
      const atLvl = dag.nodes.filter((dn) => dn.col === lvl);
      const hasSubloopNote = atLvl.some((dn) => Boolean(nodesById.get(dn.id)?.subloop_note));
      cursorY += baseLevelStepY + (hasSubloopNote ? subloopStepBonusY : 0);
    }

    const posMap = new Map<
      string,
      { cx: number; topY: number; bottomY: number; wireBottomY: number; leftX: number; rightX: number }
    >();

    const renderedTickLevels = new Set<number>();
    for (const dn of dag.nodes) {
      const fullNode = nodesById.get(dn.id);
      if (!fullNode) continue;

      const leftX = Math.round(railW + 14 + xCenterShift + dn.row * laneGapX);
      const topY = levelY[dn.col];
      const cx = leftX + blockW / 2;
      let wireBottomY = topY + blockH;

      // Left vertical time-axis tick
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
          `<line x1="${railW - 4}" y1="${topY + blockH / 2}" x2="${railW + 2}" y2="${topY + blockH / 2}" stroke="rgba(255,255,255,0.2)" stroke-width="1" />`,
        );
      }

      const nKey = nodeKey(fullNode);
      const isSel = state.drawerNodeKey === nKey;
      const hasFilter = Boolean(state.laneFilter || state.skillFilter);
      const dimmed = hasFilter && !matchesHighlight(fullNode);

      const durLabel =
        fullNode.status === 'working'
          ? `⏱ ${computeLiveElapsed(fullNode.started_at)}`
          : fullNode.duration_seconds
            ? `${Math.round(fullNode.duration_seconds)}s`
            : '';

      const goalText = fullNode.goal_line || fullNode.mandate_summary || fullNode.worker_role;
      const rawOutcomeText = (fullNode.outcome_line || '').trim();
      const hasOutcomePrefix = /^[✓✗⚠→✦]/.test(rawOutcomeText);
      const formattedOutcome = rawOutcomeText
        ? hasOutcomePrefix
          ? rawOutcomeText
          : `→ ${rawOutcomeText}`
        : '';
      const outCls = outcomeToneClass(fullNode);
      const effKey = normalizeEffortKey(fullNode.reasoning_effort, fullNode.kind);
      const effLabel = formatEffortBadge(fullNode.reasoning_effort, fullNode.kind);
      const mpCls = modelPillClass(fullNode.worker_model, fullNode.kind);
      const isLatestNode = nKey === targetLatestNodeKey;

      // 1) Main Process Node Block (Human-first Chinese step label + readable goal & takeaway)
      htmlItems.push(`
        <div
          class="graph-block lane-${escapeHtml(fullNode.lane)} st-${escapeHtml(fullNode.status)} ${isSel ? 'selected' : ''} ${isLatestNode ? 'is-latest-node' : ''} ${dimmed ? 'dimmed' : ''}"
          style="left:${leftX}px;top:${topY}px;width:${blockW}px;height:${blockH}px"
          data-node-key="${escapeHtml(nKey)}"
          data-hover-node="${escapeHtml(nKey)}"
        >
          <div class="blk-row1">
            <div class="blk-head-left">
              <span class="blk-human-role">${escapeHtml(shortBlockLabel(fullNode))}</span>
              ${isLatestNode ? `<span class="latest-pin-chip">${fullNode.status === 'working' ? '🟢 进行中' : '📍 最新'}</span>` : ''}
            </div>
            <div class="blk-head-right">
              <span class="blk-id-muted">${escapeHtml(fullNode.id)}</span>
              ${durLabel ? `<span class="blk-dur" ${fullNode.status === 'working' ? `data-started-at="${escapeHtml(fullNode.started_at)}"` : ''}>· ${escapeHtml(durLabel)}</span>` : ''}
              <span class="blk-status-dot bsd-${escapeHtml(fullNode.status)}"></span>
            </div>
          </div>
          <div class="blk-model-row">
            <span class="model-pill ${mpCls}">${escapeHtml(fullNode.worker_model)}</span>
            <span class="effort-pill ef-${escapeHtml(effKey)}">${escapeHtml(effLabel)}</span>
          </div>
          <div class="blk-goal ${formattedOutcome ? '' : 'blk-goal-solo'}">${escapeHtml(goalText)}</div>
          ${formattedOutcome ? `<div class="blk-outcome ${outCls}">${escapeHtml(formattedOutcome)}</div>` : ''}
        </div>
      `);

      // 2) Side-Mounted Mini Tool Blocks (wired horizontally to the right flank of the Main Block)
      const sideTools = (fullNode.side_tools || []).slice(0, 4);
      if (state.showSideTools && sideTools.length > 0) {
        const totalStackH = sideTools.length * sideBlockH + (sideTools.length - 1) * sideGapY;
        const startSideY = Math.round(topY + (blockH - totalStackH) / 2);
        const anchorX = leftX + blockW;
        const anchorY = Math.round(topY + blockH / 2);
        const busX = anchorX + 6;
        const sideLeftX = anchorX + sideWireW;

        const midYs: number[] = [];
        sideTools.forEach((st, idx) => {
          const sy = startSideY + idx * (sideBlockH + sideGapY);
          const midY = Math.round(sy + sideBlockH / 2);
          midYs.push(midY);

          const stKey = `${nKey}::st::${idx}`;
          sideToolLookup.set(stKey, { node: fullNode, tool: st });

          const kindCls =
            st.status === 'fail' || st.status === 'warn'
              ? `sk-${st.status}`
              : `sk-${st.kind}`;

          htmlItems.push(`
            <div
              class="side-tool-block ${escapeHtml(kindCls)} ${dimmed ? 'dimmed' : ''}"
              style="left:${sideLeftX}px;top:${sy}px;width:${sideBlockW}px;height:${sideBlockH}px"
              data-side-tool-key="${escapeHtml(stKey)}"
            >
              <span>${escapeHtml(st.icon)}</span>
              <span class="side-tool-label">${escapeHtml(st.label)}</span>
            </div>
          `);
        });

        if (midYs.length === 1) {
          svgPaths.push(
            `<path class="side-wire" d="M ${anchorX} ${anchorY} L ${busX} ${anchorY} L ${busX} ${midYs[0]} L ${sideLeftX} ${midYs[0]}" />`,
          );
        } else if (midYs.length > 1) {
          const ticks = midYs.map((my) => `M ${busX} ${my} L ${sideLeftX} ${my}`).join(' ');
          svgPaths.push(
            `<path class="side-wire" d="M ${anchorX} ${anchorY} L ${busX} ${anchorY} M ${busX} ${midYs[0]} L ${busX} ${midYs[midYs.length - 1]} ${ticks}" />`,
          );
        }
      }

      // 3) Sub-Loop Closure Callout Pill (when a small repair/revision sub-loop finishes on this node)
      if (fullNode.subloop_note) {
        const pillY = topY + blockH + 5;
        htmlItems.push(`
          <div
            class="subloop-pill ${dimmed ? 'dimmed' : ''}"
            style="left:${leftX}px;top:${pillY}px;width:${unitW}px;height:22px"
            data-node-key="${escapeHtml(nKey)}"
            data-hover-tip="${escapeHtml(fullNode.subloop_note)}"
          >
            ${escapeHtml(fullNode.subloop_note)}
          </div>
        `);
        svgPaths.push(
          `<line x1="${cx}" y1="${topY + blockH}" x2="${cx}" y2="${pillY}" stroke="rgba(52,211,153,0.45)" stroke-width="1.3" />`,
        );
        wireBottomY = pillY + 22;
      }

      posMap.set(dn.id, {
        cx,
        topY,
        bottomY: topY + blockH,
        wireBottomY,
        leftX,
        rightX: leftX + unitW,
      });
    }

    // Intra-task causal Fork / Gate / Repair / Merge wires (orthogonal swimlane corridor on multi-level spans!)
    const allPlacedBoxes = [...posMap.entries()];
    for (const edge of dag.edges) {
      const src = posMap.get(edge.from);
      const dst = posMap.get(edge.to);
      if (!src || !dst) continue;

      const x1 = src.cx;
      const y1 = src.wireBottomY;
      const x2 = dst.cx;
      const y2 = dst.topY;
      const spanY = y2 - y1;
      let d = '';

      if (Math.abs(x1 - x2) > 8 && spanY > baseLevelStepY * 1.15) {
        // Multi-level cross-branch wire: drop straight down source branch's empty lane first, then curve in the final corridor above dst
        const turnY = Math.max(y1 + 14, y2 - 34);
        d = `M ${x1} ${y1} L ${x1} ${turnY} C ${x1} ${y2 - 12}, ${x2} ${y2 - 20}, ${x2} ${y2}`;
      } else if (Math.abs(x1 - x2) <= 8 && spanY > baseLevelStepY * 1.15) {
        // Same-lane multi-level wire: check if any intermediate block sits directly in the vertical path
        const blocker = allPlacedBoxes.find(
          ([bid, box]) =>
            bid !== edge.from &&
            bid !== edge.to &&
            box.topY > y1 + 4 &&
            box.bottomY < y2 - 4 &&
            x1 >= box.leftX - 8 &&
            x1 <= box.leftX + blockW + 8,
        );
        if (blocker) {
          const detourX = Math.max(zoneLeftX + 8, blocker[1].leftX - 14);
          d = `M ${x1} ${y1} C ${x1} ${y1 + 18}, ${detourX} ${y1 + 18}, ${detourX} ${y1 + 36} L ${detourX} ${y2 - 34} C ${detourX} ${y2 - 16}, ${x2} ${y2 - 18}, ${x2} ${y2}`;
        } else {
          d = `M ${x1} ${y1} L ${x2} ${y2}`;
        }
      } else {
        const dy = Math.max(16, spanY * 0.52);
        d = `M ${x1} ${y1} C ${x1} ${y1 + dy}, ${x2} ${y2 - dy}, ${x2} ${y2}`;
      }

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
          ? 'rgba(234,179,8,0.85)'
          : edge.kind === 'merge'
            ? 'rgba(52,211,153,0.78)'
            : isFork
              ? 'rgba(56,189,248,0.72)'
              : 'rgba(161,161,176,0.62)';

      svgPaths.push(`
        <path class="${cls}" d="${d}" />
        <polygon points="${x2},${y2} ${x2 - 3.6},${y2 - 6} ${x2 + 3.6},${y2 - 6}" fill="${arrowFill}" />
      `);
    }

    // 4) Loop Closure & Deliverable Outcome Summary Card (strictly fixed height, single-line basename pills, zero overflow!)
    const lastNode = dag.nodes.reduce((best, cur) => (cur.col >= best.col ? cur : best), dag.nodes[0]);
    const lastPos = lastNode ? posMap.get(lastNode.id) : null;
    const ls = m.loop_summary;
    const showLoopCard = Boolean(ls && lastPos && (dag.nodes.length > 1 || ls.is_closed));
    let zoneBottomY = cursorY;

    if (showLoopCard && ls && lastPos) {
      const cardY = cursorY - 10;
      const cardW = Math.min(
        zoneW - 20,
        Math.max(unitW, 430, taskContentW),
      );
      const cardLeftX = Math.max(
        zoneLeftX + 10,
        Math.round(zoneLeftX + (zoneW - cardW) / 2),
      );
      const cardCenterX = Math.min(cardLeftX + cardW - 20, Math.max(cardLeftX + 20, lastPos.cx));
      const filesAll = ls.deliverables || [];
      const hasFiles = filesAll.length > 0;
      const cardH = hasFiles ? 104 : 78;
      const shownTags = (ls.loops_completed || []).slice(0, 3);
      const extraTagCnt = Math.max(0, (ls.loops_completed || []).length - shownTags.length);
      const shownFiles = filesAll.slice(0, 3);
      const extraFileCnt = Math.max(0, filesAll.length - shownFiles.length);

      svgPaths.push(`
        <line x1="${lastPos.cx}" y1="${lastPos.wireBottomY}" x2="${cardCenterX}" y2="${cardY}" stroke="rgba(52,211,153,0.5)" stroke-width="1.7" />
        <polygon points="${cardCenterX},${cardY} ${cardCenterX - 3.5},${cardY - 5.5} ${cardCenterX + 3.5},${cardY - 5.5}" fill="rgba(52,211,153,0.75)" />
      `);

      htmlItems.push(`
        <div
          class="loop-summary-card ls-${escapeHtml(ls.status)}"
          style="left:${cardLeftX}px;top:${cardY}px;width:${cardW}px;height:${cardH}px"
          data-hover-tip="${escapeHtml(`${ls.title}\n${(ls.loops_completed || []).join(' · ')}\n\n${ls.conclusion}${hasFiles ? `\n\n产出文件 (${filesAll.length}):\n• ${filesAll.join('\n• ')}` : ''}`)}"
        >
          <div class="loop-head">
            <span class="loop-title">${escapeHtml(ls.title)}</span>
            <div class="loop-tags">
              ${shownTags.map((tg) => `<span class="loop-tag">${escapeHtml(tg)}</span>`).join('')}
              ${extraTagCnt > 0 ? `<span class="loop-tag">+${extraTagCnt}</span>` : ''}
            </div>
          </div>
          <div class="loop-conclusion">${escapeHtml(ls.conclusion)}</div>
          ${
            hasFiles
              ? `<div class="loop-deliverables">
                  <span style="flex-shrink:0">📦 产出:</span>
                  ${shownFiles
                    .map(
                      (f) =>
                        `<span class="file-pill loop-file-pill" title="${escapeHtml(f)}" data-open-file="${escapeHtml(f)}" data-file-cwd="${escapeHtml(m.cwd)}">📄 ${escapeHtml(basenameOf(f) || f)}</span>`,
                    )
                    .join('')}
                  ${extraFileCnt > 0 ? `<span class="status-chip" style="flex-shrink:0">+${extraFileCnt} 项</span>` : ''}
                </div>`
              : ''
          }
        </div>
      `);

      zoneBottomY = cardY + cardH + 14;
      prevLoopAnchor = { x: cardCenterX, zoneBottomY };
    } else if (lastPos) {
      zoneBottomY = lastPos.wireBottomY + 16;
      prevLoopAnchor = { x: lastPos.cx, zoneBottomY };
    }

    zoneBgItems.push(`
      <div
        class="loop-zone ${isTaskWorking ? 'loop-zone-working' : ''} ${isProj ? 'loop-zone-proj' : ''}"
        style="left:${zoneLeftX}px;top:${zoneTopY}px;width:${zoneW}px;height:${zoneBottomY - zoneTopY}px"
      ></div>
    `);

    // Record camera anchors for First Loop (top of history) and Latest/Running Node
    for (const dn of dag.nodes) {
      const fn = nodesById.get(dn.id);
      const p = posMap.get(dn.id);
      if (!fn || !p) continue;
      const nk = nodeKey(fn);
      if (!state.canvas.firstFocus && loopIdx === 0 && dn.col === 0) {
        state.canvas.firstFocus = {
          nodeKey: nk,
          nodeId: fn.id,
          cx: p.cx,
          cy: p.topY + blockH / 2,
          zoneTopY,
          zoneBottomY,
          loopContentW: taskContentW,
        };
      }
      if (nk === targetLatestNodeKey) {
        state.canvas.latestFocus = {
          nodeKey: nk,
          nodeId: fn.id,
          cx: p.cx,
          cy: p.topY + blockH / 2,
          zoneTopY,
          zoneBottomY,
          loopContentW: taskContentW,
        };
      }
    }

    cursorY = zoneBottomY + interLoopGapY;
  });

  const stageH = Math.max(480, cursorY + 18);
  state.canvas.stageW = stageW;
  state.canvas.stageH = stageH;

  svgPaths.unshift(
    `<line class="time-rail-line" x1="${railW}" y1="12" x2="${railW}" y2="${stageH - 12}" />`,
    `<polygon points="${railW},${stageH - 8} ${railW - 3.5},${stageH - 15} ${railW + 3.5},${stageH - 15}" fill="rgba(255,255,255,0.22)" />`,
  );

  const tf = `translate(${Math.round(state.canvas.panX)}px, ${Math.round(state.canvas.panY)}px) scale(${state.canvas.scale.toFixed(3)})`;

  return `
    <div class="graph-viewport" id="graph-viewport">
      <div class="graph-stage" id="graph-stage" style="width:${stageW}px;height:${stageH}px;transform:${tf}">
        ${zoneBgItems.join('')}
        <svg class="graph-svg-layer" width="${stageW}" height="${stageH}" viewBox="0 0 ${stageW} ${stageH}">
          ${svgPaths.join('')}
        </svg>
        ${htmlItems.join('')}
      </div>
      <div class="canvas-hint">按住拖动画布 · 滚轮缩放 · 默认自动定位最新节点</div>
      <div class="canvas-hud" id="canvas-hud">
        <button id="hud-latest-btn" class="hud-focus-btn" title="一键定位到最新/正在运行的节点（舒适阅读字号）">🎯 最新节点</button>
        <button id="hud-first-btn" title="跳到历史最开头的第 1 轮 Loop">⏫ 开头</button>
        <button id="zoom-out-btn" title="缩小">−</button>
        <button id="zoom-reset-btn" title="重置为 100% 原始比例">${Math.round(state.canvas.scale * 100)}%</button>
        <button id="zoom-in-btn" title="放大">+</button>
        <button id="zoom-fit-btn" title="缩放查看整棵进程树全局总览">⊡ 全局</button>
      </div>
    </div>
  `;
}

function applyCanvasTransformDom() {
  const stageEl = document.getElementById('graph-stage');
  if (stageEl) {
    stageEl.style.transform = `translate(${Math.round(state.canvas.panX)}px, ${Math.round(state.canvas.panY)}px) scale(${state.canvas.scale.toFixed(3)})`;
  }
  const resetBtn = document.getElementById('zoom-reset-btn');
  if (resetBtn) {
    resetBtn.textContent = `${Math.round(state.canvas.scale * 100)}%`;
  }
}

function zoomCanvasAtPoint(newScaleRaw: number, focalX: number, focalY: number) {
  const oldScale = state.canvas.scale;
  const newScale = Math.max(0.25, Math.min(2.2, newScaleRaw));
  if (Math.abs(newScale - oldScale) < 0.001) return;
  state.canvas.panX = focalX - (focalX - state.canvas.panX) * (newScale / oldScale);
  state.canvas.panY = focalY - (focalY - state.canvas.panY) * (newScale / oldScale);
  state.canvas.scale = newScale;
  state.canvas.userPanned = true;
  applyCanvasTransformDom();
}

function focusAnchorOnCanvas(anchor: CanvasFocusAnchor | null, topicForRecord?: string, isTopAnchor = false) {
  const vp = document.getElementById('graph-viewport');
  if (!vp) return;
  const vw = vp.clientWidth;
  const vh = vp.clientHeight;
  if (vw <= 20 || vh <= 20) {
    window.requestAnimationFrame(() => focusAnchorOnCanvas(anchor, topicForRecord, isTopAnchor));
    return;
  }
  if (!anchor) {
    fitEntireTreeToViewport(topicForRecord);
    return;
  }
  // Size zoom comfortably to the target Loop's own width (never crushed to 35% by an older 3-branch Loop!)
  const neededW = Math.max(360, anchor.loopContentW + 86);
  const targetScale = Math.max(0.78, Math.min(1.0, (vw - 20) / neededW));
  state.canvas.scale = targetScale;
  state.canvas.panX = Math.round(vw / 2 - anchor.cx * targetScale);

  if (isTopAnchor) {
    state.canvas.panY = Math.round(14 - anchor.zoneTopY * targetScale);
    state.canvas.userPanned = true;
  } else {
    let targetPanY = Math.round(vh * 0.44 - anchor.cy * targetScale);
    const minBottomPanY = Math.round(vh - 52 - anchor.zoneBottomY * targetScale);
    if (targetPanY < minBottomPanY) {
      targetPanY = minBottomPanY;
    }
    if (state.canvas.stageH * targetScale <= vh - 24) {
      targetPanY = 12;
    }
    state.canvas.panY = targetPanY;
    state.canvas.userPanned = false;
    state.canvas.lastFocusedNodeKey = anchor.nodeKey;
  }
  if (topicForRecord !== undefined) {
    state.canvas.fittedTopic = topicForRecord;
  }
  applyCanvasTransformDom();
}

function focusLatestNodeOnCanvas(topicForRecord?: string) {
  focusAnchorOnCanvas(state.canvas.latestFocus, topicForRecord, false);
}

function focusFirstNodeOnCanvas() {
  focusAnchorOnCanvas(state.canvas.firstFocus, undefined, true);
}

function fitEntireTreeToViewport(topicForRecord?: string) {
  const vp = document.getElementById('graph-viewport');
  if (!vp) return;
  const vw = vp.clientWidth;
  if (vw <= 20) {
    window.requestAnimationFrame(() => fitEntireTreeToViewport(topicForRecord));
    return;
  }
  const sw = Math.max(200, state.canvas.stageW);
  const fitX = (vw - 20) / sw;
  const targetScale = Math.max(0.34, Math.min(1.0, fitX));
  state.canvas.scale = targetScale;
  state.canvas.panX = Math.round((vw - sw * targetScale) / 2);
  state.canvas.panY = 8;
  state.canvas.userPanned = true;
  if (topicForRecord !== undefined) {
    state.canvas.fittedTopic = topicForRecord;
  }
  applyCanvasTransformDom();
}

function buildNodeHoverHtml(n: SuperagentNode): string {
  const goalBody = (n.goal_full || n.goal_line || '').trim();
  const rawOutcome = (n.outcome_full || n.outcome_line || '').trim();
  const outcomeBody = rawOutcome && rawOutcome !== goalBody ? rawOutcome : '';
  const logicBadge = shortBlockLabel(n);

  return `
    <div class="hc-head">
      <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap">
        <strong style="font-family:var(--mono);font-size:12.5px;color:var(--accent)">${escapeHtml(n.id)}</strong>
        <span class="status-chip">${escapeHtml(logicBadge)}</span>
      </div>
      <span class="badge badge-${escapeHtml(n.status)}">${escapeHtml(n.status.replace(/_/g, ' '))}</span>
    </div>
    <div style="display:flex;align-items:center;justify-content:space-between;gap:6px;flex-wrap:wrap">
      <div style="display:flex;align-items:center;gap:5px">
        <span class="model-pill ${modelPillClass(n.worker_model, n.kind)}">${escapeHtml(n.worker_model)}</span>
        <span class="effort-pill ef-${escapeHtml(normalizeEffortKey(n.reasoning_effort, n.kind))}">${escapeHtml(formatEffortBadge(n.reasoning_effort, n.kind))}</span>
      </div>
      <span style="font-size:10px;color:var(--text-tertiary);font-family:var(--mono)">
        ${escapeHtml(n.wall_time || '—')} (${escapeHtml(formatOffset(n.offset_seconds))}) · ${Math.round(n.duration_seconds || 0)}s
      </span>
    </div>
    ${
      goalBody
        ? `<div class="hc-section-box">
            <div style="font-size:10.2px;font-weight:700;color:var(--accent)">🎯 任务内容与逻辑承接</div>
            <div class="hc-summary">${escapeHtml(goalBody)}</div>
          </div>`
        : ''
    }
    ${
      outcomeBody
        ? `<div class="hc-section-box">
            <div style="font-size:10.2px;font-weight:700;color:${
              n.status === 'fail' || n.status === 'block'
                ? 'var(--err)'
                : n.status === 'revise' || n.status === 'pass_with_caveats'
                  ? 'var(--warn)'
                  : 'var(--ok)'
            }">✦ 核心结论与结果</div>
            <div class="hc-summary">${escapeHtml(outcomeBody)}</div>
          </div>`
        : ''
    }
    <div class="hc-hint">点击方块可查看原始文件与完整日志（工具/AITP 见右侧小方块）</div>
  `;
}

function buildSideToolHoverHtml(n: SuperagentNode, tool: SideToolBlock): string {
  return `
    <div class="hc-head">
      <div>
        <span>${escapeHtml(tool.icon)}</span>
        <strong style="margin-left:4px">${escapeHtml(tool.detail_title)}</strong>
      </div>
      <span class="status-chip">${escapeHtml(n.id)}</span>
    </div>
    <div class="hc-tools">${(tool.detail_lines || []).map((ln) => `<div>${escapeHtml(ln)}</div>`).join('')}</div>
    <div class="hc-hint">${tool.open_file ? `点击直接打开 ${escapeHtml(tool.open_file)}` : '点击打开所属节点完整日志'}</div>
  `;
}

/* =========================================================================
   RESTORED DETAIL TABS (Division Matrix, AITP Monitor, Event Ledger)
   ========================================================================= */

function renderDivisionTab(snap: BoardSnapshot): string {
  const cs = snap.collab_summary;
  const csrc = snap.codex_source;
  const gdef = snap.gemini_default || { model: 'gemini-4-neon', reasoning_effort: 'high', fleet: [] };
  const ctxLabel = csrc?.context_window ? `${Math.round(csrc.context_window / 1000)}K ctx` : '';
  const codexFleet = (csrc?.available_models || []).slice(0, 6);
  const geminiFleet = gdef.fleet || [];
  return `
    <section class="panel-box">
      <div class="baton-box">
        <div><strong>当前接力状态:</strong> ${escapeHtml(cs.baton_owner)}</div>
        <div style="color:var(--text-secondary)"><strong>下一步交接:</strong> ${escapeHtml(cs.next_handoff)}</div>
      </div>

      ${
        csrc
          ? `<div class="source-box">
              <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap">
                <div>
                  <strong style="color:#ddd6fe">🔌 Codex 接入源:</strong>
                  <span>${escapeHtml(csrc.source_label)}</span>
                  <span class="model-pill mp-codex" style="margin-left:5px">config默认: ${escapeHtml(csrc.default_model)}</span>
                  <span class="effort-pill ef-${escapeHtml(normalizeEffortKey(csrc.default_reasoning_effort))}" style="margin-left:3px">默认思考:${escapeHtml(csrc.default_reasoning_effort)}</span>
                </div>
                <span style="font-family:var(--mono);font-size:10px;color:var(--text-secondary)">
                  ${escapeHtml(csrc.cli_version || 'codex-cli')} · ${escapeHtml(ctxLabel)}
                </span>
              </div>
              <div style="font-family:var(--mono);font-size:10px;color:var(--text-secondary)">
                endpoint: ${escapeHtml(csrc.base_url || 'default')} (wire: ${escapeHtml(csrc.wire_api || 'responses')}, auth: ${escapeHtml(csrc.auth_mode)})
              </div>
              ${
                codexFleet.length > 0
                  ? `<div style="display:flex;align-items:center;gap:5px;flex-wrap:wrap;padding-top:2px">
                      <span style="font-size:10.2px;color:var(--text-secondary)">Codex 可选梯队 (${(csrc.available_models || []).length}):</span>
                      ${codexFleet
                        .map(
                          (cm) =>
                            `<span class="model-pill mp-codex" data-hover-tip="${escapeHtml(`${cm.display_name} (${cm.slug})\n${cm.description || ''}\n支持思考档位: ${cm.efforts.join(' / ')}`)}">${escapeHtml(cm.slug)}${cm.is_configured_default ? '★' : ''}</span>`,
                        )
                        .join('')}
                    </div>`
                  : ''
              }
              ${
                geminiFleet.length > 0
                  ? `<div style="display:flex;align-items:center;gap:5px;flex-wrap:wrap;padding-top:1px">
                      <span style="font-size:10.2px;color:var(--text-secondary)">Gemini 4 可选梯队:</span>
                      ${geminiFleet
                        .map(
                          (gm) =>
                            `<span class="model-pill mp-gemini" data-hover-tip="${escapeHtml(`${gm.display_name} [${gm.tier}]\n定位: ${gm.role_fit}\n支持思考档位: ${gm.efforts.join(' / ')}`)}">${escapeHtml(gm.slug)}</span>`,
                        )
                        .join('')}
                    </div>`
                  : ''
              }
            </div>`
          : ''
      }

      <div class="panel-head">
        <div class="panel-title">⚡ 异构多 Agent 5 角色分工状态矩阵（Codex 数理推理主力化）</div>
        <div class="panel-sub">
          总耗时 ${cs.total_duration_seconds}s · Token ${formatTokens(cs.total_tokens)} · 越权拦截 ${cs.authority_violations_count === 0 ? '0 (CLEAN)' : `${cs.authority_violations_count} 告警`}
        </div>
      </div>

      <div class="split-wrap">
        <div class="split-bar">
          <div class="split-seg-gemini" style="width:${cs.gemini_pct || 0}%"></div>
          <div class="split-seg-codex" style="width:${cs.codex_pct || 0}%"></div>
          <div class="split-seg-verify" style="width:${cs.verify_pct || 0}%"></div>
        </div>
        <div class="split-legend">
          <span><strong style="color:var(--gemini)">● Gemini 路由/文献/讲义:</strong> ${cs.gemini_runs || 0} 步 (${cs.gemini_pct || 0}%)</span>
          <span><strong style="color:var(--codex)">● Codex 数理推演/计算主力:</strong> ${cs.codex_compute_runs || 0} 步 (${cs.codex_pct || 0}%)</span>
          <span><strong style="color:var(--ok)">● 零LLM门控 + 独立盲审:</strong> ${cs.verify_and_gate_runs || 0} 步 (${cs.verify_pct || 0}%)</span>
        </div>
      </div>

      <div class="division-grid">
        ${snap.roster
          .map(
            (r) => `
            <div class="role-card ${r.state === 'working' ? 'working' : ''}" data-jump-lane="${escapeHtml(r.lane)}">
              <div class="role-top">
                <span class="role-name">${escapeHtml(r.title)}</span>
                <span class="badge badge-${escapeHtml(r.state)}">${r.state === 'working' ? `运行中 (${r.active_count})` : r.state === 'ready' ? '已执行' : '待命'}</span>
              </div>
              <div style="display:flex;align-items:center;justify-content:space-between;gap:6px;flex-wrap:wrap">
                <span class="engine-tag ${engineBadgeClass(r.engine)}">${escapeHtml(r.engine)}</span>
                <span class="role-authority">${escapeHtml(r.authority)}</span>
              </div>
              ${
                r.default_model
                  ? `<div style="display:flex;align-items:center;gap:5px;flex-wrap:wrap">
                      <span class="model-pill ${modelPillClass(r.default_model, r.lane === 'fast_path' ? 'fast_path_gate' : '')}">${escapeHtml(r.default_model)}</span>
                      <span class="effort-pill ef-${escapeHtml(normalizeEffortKey(r.latest_effort || r.default_effort, r.lane === 'fast_path' ? 'fast_path_gate' : ''))}">${escapeHtml(r.default_effort === 'deterministic' ? '确定性·无推理' : `思考:${r.default_effort || 'high'}`)}</span>
                    </div>`
                  : ''
              }
              <div class="role-charter">${escapeHtml(r.charter)}</div>
              <div class="role-live">${escapeHtml(r.live_activity ? `最近: ${r.live_activity}` : '尚无该角色执行记录')}</div>
              ${
                r.owned_files && r.owned_files.length > 0
                  ? `<div class="file-pills">${r.owned_files.slice(0, 3).map((f) => `<span class="status-chip">📄 ${escapeHtml(f)}</span>`).join('')}</div>`
                  : ''
              }
              <div class="role-foot">
                <span>累计 ${r.total_runs} 次 (✓${r.pass_count}${r.fail_count ? ` / ⚠${r.fail_count}` : ''})</span>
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

function renderAitpTab(snap: BoardSnapshot): string {
  const aitp = snap.aitp;
  if (!aitp) return '';
  return `
    <section class="panel-box">
      <div class="panel-head">
        <div class="panel-title">🧭 AITP 科研循环 & Skill 调用监控</div>
        <div class="panel-sub">
          已安装 ${aitp.installed_count} 个 Skill · 已激活 ${aitp.invoked_unique_count} 类 · 累计挂载 ${aitp.total_skill_invocations} 次
        </div>
      </div>

      <div>
        <div class="section-label">四档弹性 Loop 裁剪规则（按需拼装，拒绝死板五步门控）</div>
        <div class="tiers-grid">
          ${(aitp.loop_tiers || [])
            .map(
              (tr) => `
              <div class="tier-card tc-${escapeHtml(tr.tier)}">
                <div style="font-weight:700;font-size:11.5px;color:var(--text-primary)">${escapeHtml(tr.badge)}</div>
                <div style="font-family:var(--mono);font-size:10px;color:var(--accent)">${escapeHtml(tr.flow)}</div>
                <div style="font-size:10.6px;color:var(--text-secondary)">${escapeHtml(tr.when)}</div>
              </div>
            `,
            )
            .join('')}
        </div>
      </div>

      <div>
        <div class="section-label">按需挂载能力模块（非必过关卡，按任务档位自由选用）</div>
        <div class="cycle-track">
          ${(aitp.cycle_stages || [])
            .map(
              (st) => `
              <div class="cycle-step st-${escapeHtml(st.state)}">
                <div class="cycle-step-title">${escapeHtml(st.title)}</div>
                ${st.trigger_hint ? `<div style="font-size:10px;color:var(--text-tertiary)">${escapeHtml(st.trigger_hint)}</div>` : ''}
                <div class="cycle-step-meta">
                  <span class="badge badge-${escapeHtml(st.state)}">${st.state === 'working' ? '运行中' : st.state === 'done' ? '已启用' : st.state === 'attention' ? '待修订' : '按需待命'}</span>
                  <span>${st.count} 步${st.latest_id ? ` · ${escapeHtml(st.latest_id)}` : ''}</span>
                </div>
              </div>
            `,
            )
            .join('')}
        </div>
      </div>

      <div>
        <div class="section-label">AITP 核心与扩展 Skill 调用明细（点击跳转进程树高亮对应节点）</div>
        <div class="skills-grid">
          ${(aitp.skills || [])
            .map(
              (sk) => `
              <div class="skill-chip ${sk.call_count > 0 ? 'used' : ''} ${state.skillFilter === sk.name ? 'selected-skill' : ''}" data-jump-skill="${escapeHtml(sk.name)}" data-hover-tip="${escapeHtml(`${sk.name} (${sk.label})\n${sk.purpose}`)}">
                <div class="skill-top">
                  <span class="skill-id">${escapeHtml(sk.name)}</span>
                  <span class="skill-count">${sk.active_now ? '运行中' : sk.call_count > 0 ? `×${sk.call_count}` : '待命'}</span>
                </div>
                <div style="font-size:10.8px;color:var(--text-secondary)">${escapeHtml(sk.label)}</div>
                <div style="font-size:9.8px;color:var(--text-tertiary);font-family:var(--mono)">${sk.last_step_id ? `最近节点: ${escapeHtml(sk.last_step_id)}` : '尚未触发'}</div>
              </div>
            `,
            )
            .join('')}
        </div>
      </div>

      ${
        aitp.backbones && aitp.backbones.length > 0
          ? `<div>
              <div class="section-label">课题主笔记 (research.md) 状态检查</div>
              <div class="backbone-list">
                ${aitp.backbones
                  .map(
                    (b) => `
                    <div class="backbone-card">
                      <div style="display:flex;align-items:center;justify-content:space-between;gap:6px">
                        <strong>${escapeHtml(b.topic)}</strong>
                        <button data-open-research="${escapeHtml(b.cwd)}">打开 research.md</button>
                      </div>
                      <div style="font-size:11px;color:var(--text-secondary)">${escapeHtml(b.title)}</div>
                      <div style="display:flex;align-items:center;justify-content:space-between;font-family:var(--mono);font-size:10px;color:var(--text-tertiary)">
                        <span>${b.line_count} 行 · Mandate: ${escapeHtml(b.mandates.join(', ') || '—')}</span>
                        <span style="color:${b.has_verified_chain ? 'var(--ok)' : 'var(--text-tertiary)'}">${b.has_verified_chain ? '✓ 含验证回溯链' : '进行中'}</span>
                      </div>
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

function renderLedgerTab(snap: BoardSnapshot): string {
  const items =
    snap.timeline && snap.timeline.length > 0
      ? snap.timeline
      : snap.mandates.flatMap((m) => m.nodes);

  return `
    <section class="panel-box">
      <div class="panel-head">
        <div class="panel-title">📋 全链路事件与产出台账</div>
        <div class="panel-sub">共 ${items.length} 条节点记录（点击任意记录打开详情抽屉）</div>
      </div>

      <div class="ledger-list">
        ${items
          .map((n) => {
            const nKey = nodeKey(n);
            const shortTopic = n.topic_label.replace(/\s*\/\s*runs$/, '');
            return `
              <div class="ledger-row" data-node-key="${escapeHtml(nKey)}">
                <div class="ledger-top">
                  <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap">
                    <strong style="font-family:var(--mono);color:var(--accent)">${escapeHtml(n.id)}</strong>
                    <span class="badge badge-${escapeHtml(n.status)}">${escapeHtml(n.status.replace(/_/g, ' '))}</span>
                    <span class="model-pill ${modelPillClass(n.worker_model, n.kind)}">${escapeHtml(n.worker_model)}</span>
                    <span class="effort-pill ef-${escapeHtml(normalizeEffortKey(n.reasoning_effort, n.kind))}">${escapeHtml(formatEffortBadge(n.reasoning_effort, n.kind))}</span>
                    <strong>${escapeHtml(n.worker_role)}</strong>
                    <span class="status-chip">${escapeHtml(n.mandate_id)} · ${escapeHtml(shortTopic)}</span>
                  </div>
                  <span style="font-family:var(--mono);font-size:10px;color:var(--text-tertiary)">
                    ${escapeHtml(n.wall_time || '—')} · ${n.duration_seconds || 0}s
                  </span>
                </div>
                ${n.goal_line ? `<div style="font-size:11.5px;color:var(--text-primary)"><strong>目标:</strong> ${escapeHtml(n.goal_line)}</div>` : ''}
                ${n.outcome_line ? `<div style="font-size:11px;color:var(--text-secondary)"><strong>产出/结论:</strong> ${escapeHtml(n.outcome_line)}</div>` : ''}
                <div style="display:flex;flex-wrap:wrap;gap:5px;margin-top:2px">
                  ${(n.side_tools || [])
                    .map((st) => `<span class="status-chip">${escapeHtml(st.icon)} ${escapeHtml(st.label)}</span>`)
                    .join('')}
                </div>
              </div>
            `;
          })
          .join('')}
      </div>
    </section>
  `;
}

function renderPapersTab(snap: BoardSnapshot): string {
  const hub = snap.papers_hub;
  const papers = hub?.papers || [];
  if (papers.length === 0) {
    return `
      <section class="panel-box">
        <div class="panel-head">
          <div class="panel-title">📄 论文与毕业论文长期总控台</div>
        </div>
        <div style="color:var(--text-secondary)">尚未登记论文台账，可通过 <code>paper_manage</code> 导入现役手稿与图组席位。</div>
      </section>
    `;
  }

  const activePaper =
    papers.find((p) => p.paper_id === state.selectedPaperId) || papers[0];
  state.selectedPaperId = activePaper.paper_id;
  const ms = activePaper.authoritative_manuscript;
  const newerIds = activePaper.stats.newer_figures_than_manuscript || [];
  const sortedBindings = [...(activePaper.text_bindings || [])].sort((a, b) =>
    a.effective_status === 'needs_sync' && b.effective_status !== 'needs_sync'
      ? -1
      : b.effective_status === 'needs_sync' && a.effective_status !== 'needs_sync'
        ? 1
        : 0,
  );

  return `
    <section class="panel-box">
      <div class="panel-head">
        <div>
          <div class="panel-title">📄 论文与毕业论文长期生命周期总控</div>
          <div style="font-size:11px;color:var(--text-secondary);margin-top:2px">
            唯一现役席位（封存 ${hub?.total_superseded_versions || 0} 个历史淘汰目录防误改） · 图改自动标黄待同步正文 · 样品与跨稿红线锁
          </div>
        </div>
        <div class="panel-sub">
          纳管 ${papers.length} 套论文 · ${hub?.total_slots || 0} 个现役席位 · ${
            (hub?.total_stale_bindings || 0) > 0
              ? `⚠ ${hub?.total_stale_bindings} 处待同步正文`
              : '✓ 全部图文一致'
          }
        </div>
      </div>

      <div class="paper-switcher">
        ${papers
          .map((p) => {
            const stCnt = p.stats.stale_bindings_count;
            const isAct = p.paper_id === activePaper.paper_id;
            return `
              <button class="paper-pill ${isAct ? 'active' : ''}" data-select-paper="${escapeHtml(p.paper_id)}">
                <span>${escapeHtml(p.title)}</span>
                ${p.research_line ? `<span class="status-chip">📂 ${escapeHtml(p.research_line)}</span>` : ''}
                <span class="status-chip">${escapeHtml(p.stage)}</span>
                <span class="badge ${stCnt > 0 ? 'badge-attention' : 'badge-pass'}">
                  ${stCnt > 0 ? `⚠ ${stCnt}待同步` : '✓ 一致'}
                </span>
              </button>
            `;
          })
          .join('')}
      </div>

      <div class="paper-ms-box">
        <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap">
          <div style="display:flex;align-items:center;gap:7px;flex-wrap:wrap">
            <strong>👑 权威主稿:</strong>
            <span class="model-pill mp-gemini">${escapeHtml(ms.version_tag)}</span>
            <span style="font-family:var(--mono);font-size:11.2px;color:var(--text-primary)">${escapeHtml(basenameOf(ms.path) || ms.label)}</span>
            <span class="badge ${ms.exists ? 'badge-pass' : 'badge-attention'}">
              ${ms.exists ? `✓ 在盘${ms.size_kb ? ` · ${ms.size_kb} KB` : ''}` : '路径待挂载'}
            </span>
          </div>
          <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap">
            ${ms.mtime_iso ? `<span style="font-family:var(--mono);font-size:10px;color:var(--text-tertiary)">主稿修改: ${escapeHtml(ms.mtime_iso)}</span>` : ''}
            ${ms.path ? `<button data-open-file="${escapeHtml(ms.path)}" data-file-cwd="${escapeHtml(activePaper.cwd)}">打开主稿</button>` : ''}
            ${
              activePaper.backbone_note
                ? `<button data-open-file="${escapeHtml(activePaper.backbone_note)}" data-file-cwd="${escapeHtml(activePaper.cwd)}">主笔记 research.md</button>`
                : ''
            }
          </div>
        </div>
        ${ms.notes ? `<div style="font-size:11px;color:var(--text-secondary)">${escapeHtml(ms.notes)}</div>` : ''}
      </div>

      ${
        newerIds.length > 0
          ? `<div class="paper-drift-banner">
              <strong>⚠ 跨周图文时间差提醒：</strong>检测到现役席位 <strong>${escapeHtml(newerIds.join(', '))}</strong> 在磁盘上的最新修改时间晚于当前主稿 (<code>${escapeHtml(ms.version_tag)}</code>)。下次合稿或投递前，请按下方黄色待同步项逐条核对图注、正文样品数与温标数字。
            </div>`
          : ''
      }

      ${
        sortedBindings.length > 0
          ? `<div>
              <div style="display:flex;align-items:center;justify-content:space-between;gap:6px;margin-bottom:5px">
                <div class="section-label" style="margin-bottom:0">🔗 图 ↔ 图注 ↔ 正文联动同步表 (${activePaper.stats.stale_bindings_count} 待同步 / ${sortedBindings.length} 总计)</div>
                ${
                  activePaper.stats.stale_bindings_count > 1
                    ? `<button data-mark-paper-synced="ALL" data-paper-id="${escapeHtml(activePaper.paper_id)}">✓ 全部标为已核对同步</button>`
                    : ''
                }
              </div>
              <div class="sync-list">
                ${sortedBindings
                  .map((tb) => {
                    const isStale = tb.effective_status === 'needs_sync';
                    return `
                      <div class="sync-row ${isStale ? 'needs-sync' : 'synced'}">
                        <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap">
                          <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap">
                            <span class="badge ${isStale ? 'badge-attention' : 'badge-pass'}">${isStale ? '⚠ 待同步正文' : '✓ 图文一致'}</span>
                            <strong>${escapeHtml(tb.section)}</strong>
                            ${tb.depends_on_slots.map((d) => `<span class="status-chip">← ${escapeHtml(d)}</span>`).join('')}
                          </div>
                          <div style="display:flex;align-items:center;gap:5px">
                            ${
                              isStale
                                ? `<button class="active-toggle" data-mark-paper-synced="${escapeHtml(tb.binding_id)}" data-paper-id="${escapeHtml(activePaper.paper_id)}">✓ 核对完毕·消灯</button>`
                                : `<span style="font-family:var(--mono);font-size:9.8px;color:var(--text-tertiary)">${tb.last_synced_at ? `已核对 ${escapeHtml(tb.last_synced_at.slice(0, 10))}` : '已对齐'}</span>`
                            }
                          </div>
                        </div>
                        ${
                          tb.key_numbers_or_claims
                            ? `<div style="font-size:11px;color:var(--text-secondary)"><strong>核对锚点:</strong> ${escapeHtml(tb.key_numbers_or_claims)}</div>`
                            : ''
                        }
                        ${
                          isStale && tb.effective_reason
                            ? `<div style="font-size:10.8px;color:#fde047">↳ 原因: ${escapeHtml(tb.effective_reason)}</div>`
                            : ''
                        }
                      </div>
                    `;
                  })
                  .join('')}
              </div>
            </div>`
          : ''
      }

      <div>
        <div class="section-label">🖼️ 唯一现役席位表 (${activePaper.slots.length} 个现役席位 · 严禁新会话在淘汰目录上分叉)</div>
        <div class="slots-grid">
          ${activePaper.slots
            .map(
              (sl) => `
              <div class="slot-card kind-${escapeHtml(sl.kind)}">
                <div style="display:flex;align-items:center;justify-content:space-between;gap:6px;flex-wrap:wrap">
                  <div>
                    <strong style="font-family:var(--mono);color:var(--accent)">${escapeHtml(sl.slot_id)}</strong>
                    <strong style="margin-left:5px">${escapeHtml(sl.title)}</strong>
                  </div>
                  <div style="display:flex;align-items:center;gap:4px">
                    ${sl.newer_than_manuscript ? `<span class="badge badge-attention">新于主稿</span>` : ''}
                    <span class="badge badge-pass">现役 ${escapeHtml(sl.active_version)}</span>
                  </div>
                </div>

                <div class="file-pills">
                  ${
                    sl.active_path
                      ? `<span class="file-pill" data-open-file="${escapeHtml(sl.active_path)}" data-file-cwd="${escapeHtml(activePaper.cwd)}" data-hover-tip="${escapeHtml(`现役路径: ${sl.active_path}\n状态: ${sl.active_exists ? `在盘 (${sl.active_mtime_iso})` : '未检出'}`)}">📄 ${escapeHtml(basenameOf(sl.active_path))}</span>`
                      : ''
                  }
                  ${
                    sl.source_project
                      ? `<span class="file-pill" style="color:var(--codex)" data-open-file="${escapeHtml(sl.source_project)}" data-file-cwd="${escapeHtml(activePaper.cwd)}" data-hover-tip="${escapeHtml(`可编辑工程/脚本: ${sl.source_project}`)}">🛠️ ${escapeHtml(basenameOf(sl.source_project))}</span>`
                      : ''
                  }
                </div>

                ${
                  sl.samples_included && sl.samples_included.length > 0
                    ? `<div style="display:flex;flex-wrap:wrap;gap:4px">
                        ${sl.samples_included.map((smp) => `<span class="status-chip">🧪 ${escapeHtml(smp)}</span>`).join('')}
                      </div>`
                    : ''
                }

                ${sl.notes ? `<div style="font-size:10.9px;color:var(--text-secondary);line-height:1.36">${escapeHtml(sl.notes)}</div>` : ''}

                ${
                  sl.superseded_versions && sl.superseded_versions.length > 0
                    ? `<details class="slot-superseded">
                        <summary style="cursor:pointer">🕘 已封存淘汰版 (${sl.superseded_versions.length} 版历史迭代，禁止继续修改)</summary>
                        <div style="display:flex;flex-direction:column;gap:3px;margin-top:5px">
                          ${sl.superseded_versions
                            .map(
                              (sv) =>
                                `<div style="font-family:var(--mono);font-size:9.8px;line-height:1.35">• <strong>${escapeHtml(sv.version)}</strong> (${escapeHtml(basenameOf(sv.path))})${sv.reason ? ` — ${escapeHtml(sv.reason)}` : ''}</div>`,
                            )
                            .join('')}
                        </div>
                      </details>`
                    : ''
                }
              </div>
            `,
            )
            .join('')}
        </div>
      </div>

      ${
        activePaper.locked_decisions && activePaper.locked_decisions.length > 0
          ? `<div>
              <div class="section-label">🔒 不可逆修稿红线与样品/跨稿隔离锁 (${activePaper.locked_decisions.length})</div>
              <div class="locks-grid">
                ${activePaper.locked_decisions
                  .map(
                    (lk) => `
                    <div class="lock-card">
                      <div style="display:flex;align-items:center;justify-content:space-between;gap:6px">
                        <strong style="font-family:var(--mono);color:#fca5a5">${escapeHtml(lk.id)} · ${escapeHtml(lk.category)}</strong>
                        ${lk.date ? `<span style="font-family:var(--mono);font-size:9.5px;color:var(--text-tertiary)">${escapeHtml(lk.date)}</span>` : ''}
                      </div>
                      <div style="color:var(--text-primary);line-height:1.38">${escapeHtml(lk.rule)}</div>
                      ${lk.rationale ? `<div style="font-size:10.4px;color:var(--text-secondary)">依据: ${escapeHtml(lk.rationale)}</div>` : ''}
                    </div>
                  `,
                  )
                  .join('')}
              </div>
            </div>`
          : ''
      }

      ${
        activePaper.revision_log && activePaper.revision_log.length > 0
          ? `<div>
              <div class="section-label">📜 长期修稿演进里程碑 (${activePaper.revision_log.length})</div>
              <div class="code-box" style="max-height:150px">${activePaper.revision_log
                .map(
                  (lg) =>
                    `[${(lg.ts || '').slice(0, 16).replace('T', ' ')}] (${lg.slot_id}) ${lg.summary}`,
                )
                .join('\n')}</div>
            </div>`
          : ''
      }
    </section>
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
    smartActionLabel = '升级为 3档里程碑盲审 (可选)';
    smartActionPrompt = `Node ${node.id} (${node.mandate_id}) in ${node.cwd} passed. Escalate to Tier-3 milestone codex_blind_review on its produced files.`;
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
            ${node.track_kind === 'project' ? '' : `<button data-open-research="${escapeHtml(node.cwd)}">research.md</button>`}
            <button id="close-drawer-btn">✕ 关闭</button>
          </div>
        </div>

        ${
          node.goal_line || node.outcome_line
            ? `<div style="background:var(--bg-tertiary);border-radius:8px;padding:8px 10px;display:flex;flex-direction:column;gap:4px;font-size:11.5px">
                ${node.goal_line ? `<div><strong>🎯 工作目标:</strong> ${escapeHtml(node.goal_line)}</div>` : ''}
                ${node.outcome_line ? `<div style="color:var(--ok)"><strong>✦ 成果/结论:</strong> ${escapeHtml(node.outcome_line)}</div>` : ''}
              </div>`
            : ''
        }

        <div class="meta-grid">
          <div>时间: <strong>${escapeHtml(node.wall_time || '—')} (${escapeHtml(formatOffset(node.offset_seconds))})</strong></div>
          <div>具体模型: <strong>${escapeHtml(node.worker_model)}</strong></div>
          <div>思考强度: <strong>${escapeHtml(formatEffortBadge(node.reasoning_effort, node.kind))}</strong></div>
          <div>权限: <strong>${escapeHtml(node.sandbox || 'Router/0-LLM')}</strong></div>
          <div>耗时 / Token: <strong>${node.duration_seconds || 0}s · ${formatTokens(node.tokens)}</strong></div>
          <div>${node.track_kind === 'project' ? '任务轨道' : 'AITP'}: <strong>${escapeHtml(node.track_kind === 'project' ? `🛠️ 工程任务 (${node.topic_label})` : (node.aitp_skills || []).join(', ') || '—')}</strong></div>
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
                        `<span class="file-pill" data-open-file="${escapeHtml(f)}" data-file-cwd="${escapeHtml(node.cwd)}">📄 ${escapeHtml(f)}</span>`,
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
            : node.kind === 'fast_path_gate' && node.checks.length > 0
              ? `<div>
                  <div class="section-label">零 LLM 确定性校验明细 (${node.checks.length})</div>
                  ${node.checks
                    .map(
                      (c) => `<div class="finding-card" style="border-left-color:${c.passed ? 'var(--ok)' : 'var(--err)'};margin-bottom:5px">
                        <div style="display:flex;justify-content:space-between">
                          <strong>${escapeHtml(c.name)}</strong>
                          <span class="badge badge-${c.passed ? 'pass' : 'fail'}">${c.passed ? 'PASS' : `EXIT ${c.exit_code}`} · ${c.duration_seconds}s</span>
                        </div>
                        <code style="font-size:10.5px;color:var(--text-secondary)">$ ${escapeHtml(c.command)}</code>
                        ${c.output_tail ? `<div class="code-box">${escapeHtml(c.output_tail)}</div>` : ''}
                      </div>`,
                    )
                    .join('')}
                </div>`
              : node.response_preview
                ? `<div>
                    <div class="section-label">执行摘要</div>
                    <div class="code-box">${escapeHtml(node.response_preview)}</div>
                  </div>`
                : ''
        }

        <div>
          <div class="section-label">读取原始落盘文件</div>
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

function renderHomepageLegend(snap: BoardSnapshot, currentTopic: string): string {
  const topicNodes = snap.mandates
    .filter((m) => !currentTopic || shortTopicOf(m.topic_label, m.cwd) === currentTopic)
    .flatMap((m) => m.nodes);
  const laneCounts = new Map<string, number>();
  const skillCounts = new Map<string, number>();
  for (const n of topicNodes) {
    laneCounts.set(n.lane, (laneCounts.get(n.lane) || 0) + 1);
    for (const sk of n.aitp_skills || []) {
      skillCounts.set(sk, (skillCounts.get(sk) || 0) + 1);
    }
  }
  const activeSkills = (snap.aitp?.skills || []).filter((s) => (skillCounts.get(s.name) || 0) > 0);
  const idleSkillsCount = Math.max(0, (snap.aitp?.skills || []).length - activeSkills.length);

  return `
    <div class="legend-strip">
      <div class="legend-group">
        ${snap.roster
          .map((r) => {
            const cnt = laneCounts.get(r.lane) || 0;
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
                  ? 'Gemini文献'
                  : r.lane === 'codex_worker'
                    ? 'Codex推理主力'
                    : r.lane === 'fast_path'
                      ? '0-LLM门控'
                      : 'Codex盲审';
            const tip = `${r.title} [${r.default_model || r.engine} · 思考:${r.default_effort || 'high'}]\n权限: ${r.authority}\n职责: ${r.charter}\n本课题调用: ${cnt} 次 (全库累计 ${r.total_runs} 次)`;
            return `<span class="mini-pill ${cnt > 0 ? 'has-calls' : ''} ${state.laneFilter === r.lane ? 'selected' : ''}" data-lane="${escapeHtml(r.lane)}" data-hover-tip="${escapeHtml(tip)}"><span class="dot ${dotCls}"></span>${escapeHtml(shortRole)} ${cnt}</span>`;
          })
          .join('')}
      </div>

      <div class="legend-group">
        ${activeSkills
          .map((sk) => {
            const scnt = skillCounts.get(sk.name) || 0;
            const tip = `AITP Skill: ${sk.name} (${sk.label})\n用途: ${sk.purpose}\n本课题调用: ${scnt} 次`;
            return `<span class="mini-pill has-calls ${state.skillFilter === sk.name ? 'selected' : ''}" data-skill="${escapeHtml(sk.name)}" data-hover-tip="${escapeHtml(tip)}">🧭${escapeHtml(shortSkillName(sk.name))}×${scnt}</span>`;
          })
          .join('')}
        ${
          idleSkillsCount > 0
            ? `<span class="mini-pill" data-hover-tip="${escapeHtml(
                `其余 ${idleSkillsCount} 个已安装 AITP Skill 待命中:\n` +
                  (snap.aitp?.skills || [])
                    .filter((s) => s.call_count === 0)
                    .map((s) => `• ${s.name}: ${s.label}`)
                    .join('\n'),
              )}">+${idleSkillsCount} 待命</span>`
            : ''
        }
        ${
          state.laneFilter || state.skillFilter
            ? `<span class="mini-pill selected" id="clear-filter-btn">✕ 清除筛选</span>`
            : ''
        }
      </div>
    </div>
  `;
}

function render() {
  const rootEl = document.getElementById('app');
  if (!rootEl) return;

  const snap = state.snapshot;
  if (!snap) {
    rootEl.innerHTML = `<div class="app-shell"><div class="topbar"><span class="brand-title">反重力 Superagent</span></div></div>`;
    return;
  }

  const currentTopic = resolveCurrentTopic(snap);
  const availTopics = getAvailableTopics(snap);
  const drawerNode = state.drawerNodeKey ? nodeLookup.get(state.drawerNodeKey) || null : null;

  rootEl.innerHTML = `
    <div class="app-shell">
      <header class="topbar">
        <div class="brand">
          <span class="brand-dot ${snap.active_count > 0 ? 'working' : ''}"></span>
          <span class="brand-title">反重力 Superagent</span>
          <span class="status-chip">
            ${(() => {
              if (snap.active_count > 0) return `实时运行中 (${snap.active_count})`;
              const rCnt = availTopics.filter((t) => !t.is_test_topic && t.track_kind !== 'project').length;
              const pCnt = availTopics.filter((t) => t.track_kind === 'project').length;
              if (rCnt > 0 && pCnt > 0) return `${rCnt} 研究线 · ${pCnt} 工程任务 · ${snap.total_nodes} 节点`;
              if (pCnt > 0) return `${pCnt} 工程任务 · ${snap.total_nodes} 节点`;
              return `${rCnt || availTopics.length} 条研究线 · ${snap.total_nodes} 节点`;
            })()}
          </span>
          ${
            snap.codex_source
              ? `<span class="source-chip" data-hover-tip="${escapeHtml(buildCodexSourceTip(snap.codex_source))}">🔌 Codex: ChatGPT直连 · ${escapeHtml(snap.codex_source.default_model)} (${escapeHtml(snap.codex_source.default_reasoning_effort)})</span>`
              : ''
          }
        </div>
        <div class="controls">
          <select id="root-select" title="切换当前研究线或工程任务的独立进程树">
            ${availTopics
              .map((t) => {
                const icon = topicIconOf(t);
                const cleanName = t.topic.replace(/^[🧪❓📂🟢🔬🛠️]\s*/, '');
                return `<option value="${escapeHtml(t.topic)}" ${currentTopic === t.topic ? 'selected' : ''}>${icon} ${escapeHtml(cleanName)} (${t.mandate_count}任务 · ${t.node_count}节点)</option>`;
              })
              .join('')}
          </select>
          <button id="refresh-btn" title="刷新快照">↻</button>
        </div>
      </header>

      <nav class="tabs-bar">
        <div class="tab-group">
          <button class="tab-btn ${state.activeTab === 'tree' ? 'active' : ''}" data-tab="tree">🌲 实时进程 (主页)</button>
          <button class="tab-btn ${state.activeTab === 'papers' ? 'active' : ''}" data-tab="papers">📄 论文总控 (${snap.papers_hub?.paper_count || 0}${(snap.papers_hub?.total_stale_bindings || 0) > 0 ? ` · ⚠${snap.papers_hub?.total_stale_bindings}` : ''})</button>
          <button class="tab-btn ${state.activeTab === 'division' ? 'active' : ''}" data-tab="division">⚡ 分工矩阵 (5)</button>
          <button class="tab-btn ${state.activeTab === 'aitp' ? 'active' : ''}" data-tab="aitp">🧭 AITP 监控 (${snap.aitp?.invoked_unique_count || 0}/${snap.aitp?.installed_count || 11})</button>
          <button class="tab-btn ${state.activeTab === 'ledger' ? 'active' : ''}" data-tab="ledger">📋 事件台账 (${snap.total_nodes})</button>
        </div>
        ${
          state.activeTab === 'tree'
            ? `<div class="controls">
                <button class="active-toggle" id="toolbar-latest-btn" title="一键跳转到最新/正在运行的节点">🎯 最新节点</button>
                <button class="${state.showSideTools ? 'active-toggle' : ''}" id="toggle-tools-btn" title="显示/隐藏节点右侧的工具调用小方块">🛠️ 侧边工具</button>
                <button id="toggle-order-btn" title="切换历史任务排列顺序（正在运行的任务始终置顶）">${state.chronologicalTasks ? '↓ 历史时间正序' : '↑ 运行中/最新置顶'}</button>
              </div>`
            : ''
        }
      </nav>

      ${renderActiveLiveStrip(snap, currentTopic)}

      ${
        state.activeTab === 'tree'
          ? `${renderTopicTreeBar(snap, currentTopic)}${renderHomepageLegend(snap, currentTopic)}${renderVerticalTimeTreeCanvas(snap, currentTopic)}`
          : state.activeTab === 'papers'
            ? renderPapersTab(snap)
            : state.activeTab === 'division'
              ? renderDivisionTab(snap)
              : state.activeTab === 'aitp'
                ? renderAitpTab(snap)
                : renderLedgerTab(snap)
      }

      <div id="hover-card" class="hover-card" style="display:none"></div>
      ${drawerNode ? renderClickDrawer(drawerNode) : ''}
      ${state.toastText ? `<div class="toast">${escapeHtml(state.toastText)}</div>` : ''}
    </div>
  `;

  // Tab switching
  document.querySelectorAll<HTMLElement>('[data-tab]').forEach((el) => {
    el.addEventListener('click', () => {
      const tab = (el.dataset.tab || 'tree') as TabId;
      state.activeTab = tab;
      render();
    });
  });

  // Homepage controls
  document.getElementById('toggle-tools-btn')?.addEventListener('click', () => {
    state.showSideTools = !state.showSideTools;
    state.canvas.fittedTopic = '';
    render();
  });

  document.getElementById('toggle-order-btn')?.addEventListener('click', () => {
    state.chronologicalTasks = !state.chronologicalTasks;
    state.canvas.fittedTopic = '';
    render();
  });

  document.getElementById('toolbar-latest-btn')?.addEventListener('click', () => {
    focusLatestNodeOnCanvas(currentTopic);
  });

  document.getElementById('root-select')?.addEventListener('change', (ev) => {
    const val = (ev.target as HTMLSelectElement).value;
    state.selectedTopic = val;
    state.userPinnedTopic = true;
    state.drawerNodeKey = null;
    render();
  });

  document.querySelectorAll<HTMLElement>('[data-select-topic]').forEach((el) => {
    el.addEventListener('click', () => {
      const tp = el.dataset.selectTopic || '';
      if (tp) {
        state.selectedTopic = tp;
        state.userPinnedTopic = true;
        state.drawerNodeKey = null;
        render();
      }
    });
  });

  document.getElementById('refresh-btn')?.addEventListener('click', () => {
    void refreshBoard(true);
  });

  document.querySelectorAll<HTMLElement>('[data-focus-topic]').forEach((el) => {
    el.addEventListener('click', () => {
      const tp = el.dataset.focusTopic || '';
      state.activeTab = 'tree';
      if (tp) {
        state.selectedTopic = tp;
        state.userPinnedTopic = true;
      }
      state.canvas.fittedTopic = '';
      render();
    });
  });

  // Free Infinite Canvas: Auto-focus on Latest Node upon opening/topic-switch or live new-step spawn!
  if (state.activeTab === 'tree' && currentTopic) {
    const lfKey = state.canvas.latestFocus?.nodeKey || '';
    if (state.canvas.fittedTopic !== currentTopic) {
      focusLatestNodeOnCanvas(currentTopic);
    } else if (lfKey && lfKey !== state.canvas.lastFocusedNodeKey && !state.canvas.userPanned) {
      focusLatestNodeOnCanvas(currentTopic);
    }
  }

  const vpEl = document.getElementById('graph-viewport');
  if (vpEl) {
    vpEl.addEventListener(
      'wheel',
      (ev) => {
        ev.preventDefault();
        const rect = vpEl.getBoundingClientRect();
        const mx = ev.clientX - rect.left;
        const my = ev.clientY - rect.top;
        const factor = Math.exp(-ev.deltaY * 0.0014);
        zoomCanvasAtPoint(state.canvas.scale * factor, mx, my);
      },
      { passive: false },
    );

    vpEl.addEventListener('pointerdown', (ev) => {
      if (ev.button !== 0 && ev.button !== 1) return;
      const target = ev.target as HTMLElement | null;
      if (target && (target.closest('#canvas-hud') || target.closest('.line-retag-select'))) return;
      state.canvas.isDragging = true;
      state.canvas.didMove = false;
      state.canvas.startClientX = ev.clientX;
      state.canvas.startClientY = ev.clientY;
      state.canvas.startPanX = state.canvas.panX;
      state.canvas.startPanY = state.canvas.panY;
    });
  }

  document.getElementById('zoom-in-btn')?.addEventListener('click', (ev) => {
    ev.stopPropagation();
    const vp = document.getElementById('graph-viewport');
    const cx = vp ? vp.clientWidth / 2 : 240;
    const cy = vp ? vp.clientHeight / 2 : 220;
    zoomCanvasAtPoint(state.canvas.scale * 1.22, cx, cy);
  });

  document.getElementById('zoom-out-btn')?.addEventListener('click', (ev) => {
    ev.stopPropagation();
    const vp = document.getElementById('graph-viewport');
    const cx = vp ? vp.clientWidth / 2 : 240;
    const cy = vp ? vp.clientHeight / 2 : 220;
    zoomCanvasAtPoint(state.canvas.scale / 1.22, cx, cy);
  });

  document.getElementById('zoom-reset-btn')?.addEventListener('click', (ev) => {
    ev.stopPropagation();
    const vp = document.getElementById('graph-viewport');
    const cx = vp ? vp.clientWidth / 2 : 240;
    const cy = vp ? vp.clientHeight / 2 : 220;
    zoomCanvasAtPoint(1.0, cx, cy);
  });

  document.getElementById('hud-latest-btn')?.addEventListener('click', (ev) => {
    ev.stopPropagation();
    focusLatestNodeOnCanvas(currentTopic);
  });

  document.getElementById('hud-first-btn')?.addEventListener('click', (ev) => {
    ev.stopPropagation();
    focusFirstNodeOnCanvas();
  });

  document.getElementById('zoom-fit-btn')?.addEventListener('click', (ev) => {
    ev.stopPropagation();
    fitEntireTreeToViewport(currentTopic);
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

  // Jump from Division / AITP tabs straight to Homepage filtered view
  document.querySelectorAll<HTMLElement>('[data-jump-lane]').forEach((el) => {
    el.addEventListener('click', () => {
      state.laneFilter = el.dataset.jumpLane || null;
      state.activeTab = 'tree';
      render();
    });
  });

  document.querySelectorAll<HTMLElement>('[data-jump-skill]').forEach((el) => {
    el.addEventListener('click', () => {
      state.skillFilter = el.dataset.jumpSkill || null;
      state.activeTab = 'tree';
      render();
    });
  });

  // Instant 60fps Floating Hover Tooltips (Main Blocks, Side Tool Mini-Blocks, Loop Cards)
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
      el.addEventListener('mousemove', (ev) => positionHoverCard(hoverCard, ev.clientX, ev.clientY));
      el.addEventListener('mouseleave', () => {
        hoverCard.style.display = 'none';
      });
    });

    document.querySelectorAll<HTMLElement>('[data-side-tool-key]').forEach((el) => {
      el.addEventListener('mouseenter', (ev) => {
        const sk = el.dataset.sideToolKey || '';
        const entry = sideToolLookup.get(sk);
        if (!entry) return;
        hoverCard.innerHTML = buildSideToolHoverHtml(entry.node, entry.tool);
        hoverCard.style.display = 'flex';
        positionHoverCard(hoverCard, ev.clientX, ev.clientY);
      });
      el.addEventListener('mousemove', (ev) => positionHoverCard(hoverCard, ev.clientX, ev.clientY));
      el.addEventListener('mouseleave', () => {
        hoverCard.style.display = 'none';
      });
      el.addEventListener('click', (ev) => {
        if (Date.now() < state.canvas.suppressClickUntil) return;
        ev.stopPropagation();
        const sk = el.dataset.sideToolKey || '';
        const entry = sideToolLookup.get(sk);
        if (!entry) return;
        if (entry.tool.open_file) {
          void openWorkspaceFile(entry.node.cwd, entry.tool.open_file);
        } else {
          state.drawerNodeKey = nodeKey(entry.node);
          state.artifactContent = null;
          state.artifactFiles = [];
          render();
        }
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
      el.addEventListener('mousemove', (ev) => positionHoverCard(hoverCard, ev.clientX, ev.clientY));
      el.addEventListener('mouseleave', () => {
        hoverCard.style.display = 'none';
      });
    });
  }

  // Click Main Block / Ledger Row -> Open Detail Drawer (suppressed right after a pan drag!)
  document.querySelectorAll<HTMLElement>('[data-node-key]').forEach((el) => {
    el.addEventListener('click', (ev) => {
      if (Date.now() < state.canvas.suppressClickUntil) return;
      ev.stopPropagation();
      const k = el.dataset.nodeKey || null;
      state.drawerNodeKey = k;
      state.artifactContent = null;
      state.artifactFiles = [];
      render();
    });
  });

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
    el.addEventListener('click', (ev) => {
      ev.stopPropagation();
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

  document.querySelectorAll<HTMLElement>('[data-select-paper]').forEach((el) => {
    el.addEventListener('click', () => {
      state.selectedPaperId = el.dataset.selectPaper || null;
      render();
    });
  });

  document.querySelectorAll<HTMLElement>('[data-mark-paper-synced]').forEach((el) => {
    el.addEventListener('click', () => {
      const bid = el.dataset.markPaperSynced || '';
      const pid = el.dataset.paperId || state.selectedPaperId || '';
      if (pid && bid) void markPaperBindingSynced(pid, bid);
    });
  });

  document.querySelectorAll<HTMLSelectElement>('[data-retag-mandate]').forEach((sel) => {
    sel.addEventListener('click', (ev) => ev.stopPropagation());
    sel.addEventListener('change', (ev) => {
      ev.stopPropagation();
      const mid = sel.dataset.retagMandate || '';
      const sr = sel.dataset.retagRoot || 'ALL';
      const newLine = (ev.target as HTMLSelectElement).value;
      if (mid && newLine && !newLine.startsWith('❓')) {
        void reassignMandateResearchLine(mid, newLine, sr);
      }
    });
  });
}

window.addEventListener('keydown', (ev) => {
  if (ev.key === 'Escape' && state.drawerNodeKey) {
    state.drawerNodeKey = null;
    render();
  }
});

window.addEventListener('pointermove', (ev) => {
  if (!state.canvas.isDragging) return;
  const dx = ev.clientX - state.canvas.startClientX;
  const dy = ev.clientY - state.canvas.startClientY;
  if (!state.canvas.didMove && Math.hypot(dx, dy) > 4) {
    state.canvas.didMove = true;
    document.getElementById('graph-viewport')?.classList.add('is-panning');
    const hc = document.getElementById('hover-card');
    if (hc) hc.style.display = 'none';
  }
  if (state.canvas.didMove) {
    state.canvas.panX = state.canvas.startPanX + dx;
    state.canvas.panY = state.canvas.startPanY + dy;
    applyCanvasTransformDom();
  }
});

function finishCanvasDrag() {
  if (!state.canvas.isDragging) return;
  const moved = state.canvas.didMove;
  state.canvas.isDragging = false;
  state.canvas.didMove = false;
  document.getElementById('graph-viewport')?.classList.remove('is-panning');
  if (moved) {
    state.canvas.userPanned = true;
    state.canvas.suppressClickUntil = Date.now() + 140;
  }
  if (state.pendingRender) {
    state.pendingRender = false;
    render();
  }
}

window.addEventListener('pointerup', finishCanvasDrag);
window.addEventListener('pointercancel', finishCanvasDrag);

async function boot() {
  render();
  await app.connect();

  const ctx = app.getHostContext();
  if (ctx?.theme) applyDocumentTheme(ctx.theme);
  if (ctx?.styles?.variables) applyHostStyleVariables(ctx.styles.variables);

  const caps = app.getHostCapabilities() as Record<string, unknown> | undefined;
  state.canMessage = Boolean(caps && 'message' in caps && caps.message);
  state.canUpdateContext = Boolean(caps && 'updateModelContext' in caps && caps.updateModelContext);

  await refreshBoard(true);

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
