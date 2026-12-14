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

interface SuperagentNode {
  id: string;
  kind: string;
  lane: string;
  status: string;
  is_active?: boolean;
  mandate_id: string;
  mandate_summary?: string;
  parent_ticket_id?: string | null;
  worker_role: string;
  worker_model: string;
  sandbox?: string | null;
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
  spill_dir: string;
  response_path: string;
  spill_root: string;
  topic_label: string;
}

interface RosterLane {
  lane: string;
  title: string;
  engine: string;
  state: 'working' | 'ready' | 'idle';
  active_count: number;
  total_runs: number;
  latest_id?: string | null;
  latest_status?: string | null;
  latest_ts?: string | null;
}

interface MandateGroup {
  group_key: string;
  mandate_id: string;
  topic_label: string;
  spill_root: string;
  cwd: string;
  summary: string;
  nodes: SuperagentNode[];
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
  total_nodes: number;
  roster: RosterLane[];
  mandates: MandateGroup[];
  timeline: SuperagentNode[];
}

const state: {
  snapshot: BoardSnapshot | null;
  selectedRoot: string;
  activeTab: 'chains' | 'board';
  laneFilter: string | null;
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
  selectedRoot: 'ALL',
  activeTab: 'chains',
  laneFilter: null,
  selectedNodeKey: null,
  artifactContent: null,
  artifactFilename: 'response.md',
  artifactFiles: [],
  canMessage: false,
  canUpdateContext: false,
  inFlight: false,
  toastText: null,
};

const app = new App({ name: '反重力 Superagent', version: '0.2.0' }, {});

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

function nodeKey(n: SuperagentNode): string {
  return `${n.spill_root}::${n.id}`;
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
  if (snap.selected_root) {
    state.selectedRoot = snap.selected_root;
  }
  render();
}

// Register handlers BEFORE connect() so no initial notification is missed.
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
  } catch (err) {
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
      showToast(`Cannot open side tab on this surface: ${clean}`);
    }
  } catch {
    showToast(`Path: ${clean}`);
  }
}

async function attachNodeToChat(node: SuperagentNode) {
  if (!state.canUpdateContext) return;
  const text = [
    `[Superagent Recall ${node.mandate_id} / ${node.id}]`,
    `Kind: ${node.kind} | Role: ${node.worker_role} | Status: ${node.status}`,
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
    showToast(`Pinned ${node.id} to next chat message`);
  } catch {
    showToast('Could not attach context on this surface');
  }
}

async function sendFollowupPrompt(promptText: string) {
  if (!state.canMessage) return;
  try {
    await app.sendMessage({
      role: 'user',
      content: [{ type: 'text', text: promptText }],
    });
    showToast('Sent instruction to Router');
  } catch {
    showToast('Could not message conversation from this view');
  }
}

function escapeHtml(s: string): string {
  return s
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function kindShortLabel(kind: string): string {
  switch (kind) {
    case 'mandate':
      return 'Mandate';
    case 'gemini_ticket':
      return 'Gemini';
    case 'ticket':
      return 'Codex';
    case 'ticket_reply':
      return 'Repair';
    case 'fast_path_gate':
      return 'FastPath';
    case 'blind_review':
      return 'BlindRev';
    case 'integration':
      return 'Integrate';
    default:
      return kind;
  }
}

function engineBadgeClass(engineName: string): string {
  const low = engineName.toLowerCase();
  if (low.includes('gemini')) return 'engine-gemini';
  if (low.includes('zero-llm') || low.includes('deterministic')) return 'engine-det';
  return 'engine-codex';
}

function formatTokens(n: number): string {
  if (!n) return '—';
  if (n >= 1_000_000) return `${(n / 1_000_000).toFixed(2)}M tok`;
  if (n >= 1_000) return `${(n / 1_000).toFixed(1)}k tok`;
  return `${n} tok`;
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
        <div class="inspector-title">
          <span class="mandate-badge">${escapeHtml(node.id)}</span>
          <span class="badge badge-${escapeHtml(node.status)}">${escapeHtml(node.status.replace(/_/g, ' '))}</span>
          <strong>${escapeHtml(node.worker_role)}</strong>
          <span class="topic-pill">${escapeHtml(node.topic_label)}</span>
        </div>
        <button data-open-research="${escapeHtml(node.cwd)}">打开 research.md</button>
      </div>

      <div class="meta-grid">
        <div class="meta-item">Mandate: <strong>${escapeHtml(node.mandate_id)}</strong></div>
        <div class="meta-item">Model: <strong>${escapeHtml(node.worker_model)}</strong></div>
        <div class="meta-item">Sandbox: <strong>${escapeHtml(node.sandbox || 'n/a')}</strong></div>
        <div class="meta-item">Duration: <strong>${node.duration_seconds ? `${node.duration_seconds}s` : '—'}</strong></div>
        <div class="meta-item">Tokens: <strong>${formatTokens(node.tokens)}</strong></div>
        <div class="meta-item">Authority Guard: <strong style="color:${authBad ? 'var(--err)' : 'var(--ok)'}">${authBad ? 'VIOLATION' : 'CLEAN'}</strong></div>
      </div>

      ${
        authBad
          ? `<div class="finding-card sev-blocking">
              <strong>Subscription-Without-Authority Alert</strong>
              <div>Forbidden hits: ${escapeHtml((node.authority_violations.forbidden_hits || []).join(', ') || 'none')}</div>
              <div>Out-of-scope hits: ${escapeHtml((node.authority_violations.out_of_scope_hits || []).join(', ') || 'none')}</div>
            </div>`
          : ''
      }

      ${
        files.length > 0
          ? `<div>
              <div class="section-label">Touched / Audited Files (click to open in side pane)</div>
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
              <div class="section-label">Independent Blind Review (${escapeHtml(node.verdict || node.status)})</div>
              ${node.review_summary ? `<p style="margin:4px 0 8px">${escapeHtml(node.review_summary)}</p>` : ''}
              ${
                node.findings.length > 0
                  ? node.findings
                      .map(
                        (fd) => `<div class="finding-card sev-${escapeHtml(fd.severity)}">
                          <div><strong>[${escapeHtml(fd.severity.toUpperCase())}]</strong> <code>${escapeHtml(fd.location)}</code></div>
                          <div>${escapeHtml(fd.issue)}</div>
                          <div style="color:var(--text-secondary)">Evidence: ${escapeHtml(fd.evidence)}</div>
                          <div style="color:var(--ok)">Fix: ${escapeHtml(fd.suggested_fix)}</div>
                        </div>`,
                      )
                      .join('')
                  : `<div style="color:var(--ok);font-size:12px">✓ 0 scientific or blocking findings reported.</div>`
              }
              ${
                node.checked_items.length > 0
                  ? `<details style="margin-top:6px">
                      <summary style="cursor:pointer;color:var(--text-secondary);font-size:12px">Checked Routes (${node.checked_items.length})</summary>
                      <ul class="bullet-list" style="margin-top:5px">
                        ${node.checked_items.map((ci) => `<li>${escapeHtml(ci)}</li>`).join('')}
                      </ul>
                    </details>`
                  : ''
              }
              ${
                node.unchecked_items.length > 0
                  ? `<details style="margin-top:4px">
                      <summary style="cursor:pointer;color:var(--warn);font-size:12px">Caveats / Unchecked Scope (${node.unchecked_items.length})</summary>
                      <ul class="bullet-list" style="margin-top:5px">
                        ${node.unchecked_items.map((ui) => `<li>${escapeHtml(ui)}</li>`).join('')}
                      </ul>
                    </details>`
                  : ''
              }
              ${
                node.recommended_next_action
                  ? `<div style="margin-top:6px;font-size:12px;color:var(--accent)"><strong>Next:</strong> ${escapeHtml(node.recommended_next_action)}</div>`
                  : ''
              }
            </div>`
          : ''
      }

      ${
        node.checks && node.checks.length > 0
          ? `<div>
              <div class="section-label">Fast Path Deterministic Checks (${node.checks.length})</div>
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
              <div class="section-label">Inline Report</div>
              <div class="code-box">${escapeHtml(node.response_preview)}</div>
            </div>`
          : ''
      }

      <div>
        <div class="section-label">Spilled Disk Artifacts (<code>${escapeHtml(node.spill_dir)}</code>)</div>
        <div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:6px">
          ${(['response.md', 'prompt.md', 'summary.json', ...state.artifactFiles] as string[])
            .filter((v, idx, arr) => arr.indexOf(v) === idx)
            .slice(0, 6)
            .map(
              (fn) =>
                `<button data-read-spill="${escapeHtml(fn)}">${escapeHtml(fn)}</button>`,
            )
            .join('')}
        </div>
        ${
          state.artifactContent !== null
            ? `<div class="code-box">${escapeHtml(state.artifactContent)}</div>`
            : ''
        }
      </div>

      ${
        state.canMessage || state.canUpdateContext
          ? `<div class="action-bar">
              ${
                state.canUpdateContext
                  ? `<button data-attach-node="1">引用到下一条对话 (${escapeHtml(node.id)})</button>`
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
            <span class="brand-sub">Connecting...</span>
          </div>
        </div>
        <div class="empty-state">Loading unified Gemini × Codex Chain-of-Recall telemetry…</div>
      </div>
    `;
    return;
  }

  const selectedNode = findSelectedNode();
  const visibleMandates = snap.mandates.filter((m) =>
    state.laneFilter ? m.nodes.some((n) => n.lane === state.laneFilter) : true,
  );
  const visibleTimeline = snap.timeline.filter((n) =>
    state.laneFilter ? n.lane === state.laneFilter : true,
  );

  rootEl.innerHTML = `
    <div class="app-shell">
      <header class="topbar">
        <div class="brand">
          <span class="brand-dot ${snap.active_count > 0 ? 'working' : ''}"></span>
          <span class="brand-title">反重力 Superagent</span>
          <span class="brand-sub">
            ${snap.active_count > 0 ? `LIVE · ${snap.active_count} running` : `${snap.total_nodes} steps · ${snap.mandates.length} mandates`}
          </span>
        </div>
        <div class="controls">
          <select id="root-select" title="Select research topic / spill root">
            <option value="ALL" ${state.selectedRoot === 'ALL' ? 'selected' : ''}>全部课题 (All Topics)</option>
            ${snap.roots
              .map(
                (r) =>
                  `<option value="${escapeHtml(r.path)}" ${state.selectedRoot === r.path ? 'selected' : ''}>${escapeHtml(r.label)}</option>`,
              )
              .join('')}
          </select>
          <button id="refresh-btn">刷新</button>
        </div>
      </header>

      <section class="roster-grid">
        ${snap.roster
          .map(
            (r) => `
          <div class="lane-card ${r.state === 'working' ? 'working' : ''} ${state.laneFilter === r.lane ? 'active-filter' : ''}" data-lane="${escapeHtml(r.lane)}">
            <div class="lane-top">
              <span class="engine-tag ${engineBadgeClass(r.engine)}">${escapeHtml(r.engine)}</span>
              <span class="lane-state ${r.state === 'working' ? 'working' : ''}">${r.state === 'working' ? `WORKING (${r.active_count})` : r.state.toUpperCase()}</span>
            </div>
            <div class="lane-title" title="${escapeHtml(r.title)}">${escapeHtml(r.title)}</div>
            <div class="lane-meta">
              <span>${r.total_runs} run${r.total_runs === 1 ? '' : 's'}</span>
              <span>${escapeHtml(r.latest_id || '—')}</span>
            </div>
          </div>
        `,
          )
          .join('')}
      </section>

      <nav class="tabs-bar">
        <div class="tab-group">
          <button class="tab-btn ${state.activeTab === 'chains' ? 'active' : ''}" data-tab="chains">Chain of Recall 链路</button>
          <button class="tab-btn ${state.activeTab === 'board' ? 'active' : ''}" data-tab="board">统一协作流 (${visibleTimeline.length})</button>
        </div>
        ${
          state.laneFilter
            ? `<button id="clear-filter-btn" style="font-size:11px;padding:3px 8px">清除筛选: ${escapeHtml(state.laneFilter)}</button>`
            : `<span class="filter-hint">点击上方角色卡可按分工筛选</span>`
        }
      </nav>

      ${
        state.activeTab === 'chains'
          ? `<div class="mandates-list">
              ${
                visibleMandates.length === 0
                  ? `<div class="empty-state">暂无记录。在对话中调用 <code>codex_dispatch</code>、<code>record_agent_step</code>、<code>fast_path_gate</code> 或 <code>codex_blind_review</code> 后会自动实时汇聚到这里。</div>`
                  : visibleMandates
                      .map(
                        (m) => `
                      <article class="mandate-card">
                        <div class="mandate-head">
                          <div class="mandate-title-row">
                            <span class="mandate-badge">${escapeHtml(m.mandate_id)}</span>
                            <span class="topic-pill">${escapeHtml(m.topic_label)}</span>
                            ${m.latest_verdict ? `<span class="badge badge-${escapeHtml(m.latest_verdict)}">Review: ${escapeHtml(m.latest_verdict)}</span>` : ''}
                            ${m.has_authority_alert ? `<span class="badge badge-authority_alert">Authority Alert</span>` : ''}
                          </div>
                          <span class="mandate-stats">${m.total_duration_seconds}s · ${formatTokens(m.total_tokens)}</span>
                        </div>
                        ${m.summary ? `<div class="mandate-summary">${escapeHtml(m.summary)}</div>` : ''}
                        <div class="chain-track">
                          ${m.nodes
                            .map(
                              (n, idx) => `
                              ${idx > 0 ? `<span class="chain-arrow">──▶</span>` : ''}
                              <div class="node-chip ${selectedNode && nodeKey(selectedNode) === nodeKey(n) ? 'selected' : ''}" data-node-key="${escapeHtml(nodeKey(n))}">
                                <span class="status-dot st-${escapeHtml(n.status)}"></span>
                                <span class="node-id">${escapeHtml(n.id)}</span>
                                <span class="node-kind">${escapeHtml(kindShortLabel(n.kind))}</span>
                              </div>
                            `,
                            )
                            .join('')}
                        </div>
                      </article>
                    `,
                      )
                      .join('')
              }
            </div>`
          : `<div class="board-feed">
              ${
                visibleTimeline.length === 0
                  ? `<div class="empty-state">暂无协作事件流。</div>`
                  : visibleTimeline
                      .map(
                        (n) => `
                      <div class="feed-item" data-node-key="${escapeHtml(nodeKey(n))}">
                        <div class="feed-top">
                          <div style="display:flex;align-items:center;gap:7px;flex-wrap:wrap">
                            <span class="mandate-badge">${escapeHtml(n.id)}</span>
                            <strong>${escapeHtml(n.worker_role)}</strong>
                            <span class="badge badge-${escapeHtml(n.status)}">${escapeHtml(n.status)}</span>
                            <span class="topic-pill">${escapeHtml(n.mandate_id)} · ${escapeHtml(n.topic_label)}</span>
                          </div>
                          <span class="mandate-stats">${escapeHtml((n.finished_at || n.started_at || '').replace('T', ' ').replace('Z', ''))}</span>
                        </div>
                        <div class="feed-snippet">${escapeHtml(n.review_summary || n.response_preview || (n.checks?.map((c) => `${c.name}: ${c.passed ? 'PASS' : 'FAIL'}`).join(' | ')) || '')}</div>
                      </div>
                    `,
                      )
                      .join('')
              }
            </div>`
      }

      ${selectedNode ? renderInspector(selectedNode) : ''}
      ${state.toastText ? `<div class="toast">${escapeHtml(state.toastText)}</div>` : ''}
    </div>
  `;

  // Wire event listeners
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
    render();
  });

  document.querySelectorAll<HTMLElement>('[data-lane]').forEach((el) => {
    el.addEventListener('click', () => {
      const lane = el.dataset.lane || null;
      state.laneFilter = state.laneFilter === lane ? null : lane;
      render();
    });
  });

  document.querySelectorAll<HTMLElement>('[data-tab]').forEach((el) => {
    el.addEventListener('click', () => {
      const tab = el.dataset.tab as 'chains' | 'board';
      state.activeTab = tab;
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

  window.setInterval(() => {
    if (document.visibilityState === 'visible') {
      void refreshBoard();
    }
  }, 3500);
}

void boot();
