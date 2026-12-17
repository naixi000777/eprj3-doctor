/* ═══════════════════════════════════════════════════════════════════════
 * EPRJ3 Doctor Studio — 主控制器（零依赖 ES module）
 * 数据契约：docs/rc3/STUDIO_GUIDE.md（HTTP API / IR 字段 / 测试结果 / 图层 ID）
 * 原则：所有 PASS/FAIL/verdict 均来自后端；前端只展示，不自行推导正式判定。
 * ═══════════════════════════════════════════════════════════════════════ */
import { buildScene, PcbCanvas, layerInfo, MM_PER_MIL } from './canvas.js';

const $ = id => document.getElementById(id);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const clone = o => (o == null ? o : JSON.parse(JSON.stringify(o)));
const fx = (v, n = 3) => (typeof v === 'number' && isFinite(v) ? v.toFixed(n) : '—');

/* ── 全局状态 ── */
const S = {
  state: null, before: null, after: null,
  projectAvailable: false,
  scenes: { before: null, after: null },
  padMaps: { before: new Map(), after: new Map() },
  boardUuid: null,
  mode: 'inspect', view: 'single',
  visibleLayers: new Set(), allLayers: [],
  netName: null,
  selection: [],            // [{kind, id}]
  selTest: null, selSpecIdx: null, selDiff: null,
  results: null, spec: null, specDirty: false,
  specGen: 0,                  // 规格变更代际：运行中再编辑时丢弃迟到结果（rc3-win3）
  diffEntries: [], diffOpen: new Set(), diffMultiScope: false, focusOverlay: null,
  logs: [],
  settings: {
    grid: true, rulers: true, labels: true, silk: true, dim: true,
    unit: 'mm', labelThreshold: 22, showLocks: true,
  },
};
try { Object.assign(S.settings, JSON.parse(localStorage.getItem('eprj3-studio-settings') || '{}')); } catch { /* 默认值 */ }

/* 共享视图：双画布统一工程坐标系、同步缩放平移（契约要求） */
const view = { scale: 18, cx: 20, cy: 12, fitScale: 18 };
const opts = {
  visibleLayers: S.visibleLayers, netName: null,
  selectionIds: new Set(), hoverId: null, overlays: {}, settings: S.settings,
  lockedIds: new Map(),  // compId → [lock types]（约束锁图标）
};

let cvBefore = null, cvAfter = null;

/* ── 工具 ── */
function errorText(err, fallback = '操作失败') {
  if (err == null) return fallback;
  if (typeof err === 'string') return err.trim() || fallback;
  const msg = err.message ?? err.error ?? err.reason;
  return typeof msg === 'string' && msg.trim() ? msg.trim() : fallback;
}
function apiError(message, status, code, data) {
  const err = new Error(message);
  err.name = 'ApiError';
  err.status = status;
  err.code = code;
  err.data = data;
  return err;
}
function toast(msg, kind = 'ok', ms = 3600) {
  const el = document.createElement('div');
  const k = kind === 'error' || kind === 'warn' ? kind : 'ok';
  el.className = 'toast' + (k !== 'ok' ? ' ' + k : '');
  el.textContent = errorText(msg, '操作完成');
  $('toasts').appendChild(el);
  setTimeout(() => el.remove(), ms);
}
function log(msg, level = 'info') {
  const t = new Date();
  const ts = [t.getHours(), t.getMinutes(), t.getSeconds()].map(n => String(n).padStart(2, '0')).join(':');
  const lv = ['info', 'ok', 'warn', 'error'].includes(level) ? level : 'info';
  S.logs.unshift({ ts, msg: errorText(msg, '（无消息）'), level: lv });
  if (S.logs.length > 300) S.logs.pop();
  renderLog();
}
async function api(path, body) {
  let r;
  try {
    r = await fetch(path, body === undefined ? {} : {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
    });
  } catch (e) {
    throw apiError('本地服务连接失败: ' + errorText(e), 0, 'network_error', null);
  }
  const raw = await r.text();
  let data = null;
  let parseFailed = false;
  if (raw.trim()) {
    try { data = JSON.parse(raw); } catch { parseFailed = true; }
  }
  if (!r.ok) {
    const msg = data && typeof data === 'object'
      ? (typeof data.message === 'string' && data.message ? data.message : (typeof data.error === 'string' ? data.error : ''))
      : '';
    const code = data && typeof data === 'object' && typeof data.error === 'string' && data.error ? data.error : `http_${r.status}`;
    throw apiError(msg || `请求失败（HTTP ${r.status}）`, r.status, code, data);
  }
  if (parseFailed || data === null || typeof data !== 'object' || Array.isArray(data)) {
    throw apiError('服务返回了无效的 JSON 响应', r.status, 'invalid_response', data);
  }
  return data;
}
function fmtLen(mm) {
  if (typeof mm !== 'number' || !isFinite(mm)) return '—';
  return S.settings.unit === 'mil' ? `${(mm / MM_PER_MIL).toFixed(1)} mil` : `${mm.toFixed(3)} mm`;
}
const finiteNum = v => typeof v === 'number' && Number.isFinite(v);
function isStandalonePad(p) { return !p.component_id || p.source === 'standalone'; }
function padDisplayLabel(p) {
  if (isStandalonePad(p)) return p.num != null ? `独立焊盘 #${p.num}` : '独立焊盘';
  const designator = p.component_designator || '—';
  return p.num != null ? `${designator}:${p.num}` : designator;
}
function padGeometryKind(p) {
  const shape = String(p.shape || '').toUpperCase();
  if (p.geometry_type === 'polygon') {
    const n = Array.isArray(p.polygon_points_mm) ? p.polygon_points_mm.length : 0;
    return `线性多边形 · ${n} 顶点`;
  }
  if (p.geometry_type === 'circle') return '圆形路径';
  return shape || '—';
}
function padSizeInfo(p) {
  const native = p.geometry_type === 'polygon' || p.geometry_type === 'circle' || String(p.shape || '').toUpperCase() === 'POLYGON';
  if (!native && finiteNum(p.width_mm) && finiteNum(p.height_mm)) {
    return { label: '尺寸', w: p.width_mm, h: p.height_mm };
  }
  const b = p.bbox_mm;
  if (Array.isArray(b) && b.length >= 4 && b.slice(0, 4).every(finiteNum)) {
    const w = b[2] - b[0], h = b[3] - b[1];
    if (finiteNum(w) && finiteNum(h) && w >= 0 && h >= 0 && w + h > 0) return { label: '外接框', w, h };
  }
  if (finiteNum(p.width_mm) && finiteNum(p.height_mm)) {
    return { label: '尺寸', w: p.width_mm, h: p.height_mm };
  }
  return null;
}
const STATUS_ICONS = Object.freeze({
  PASS: ['i-check', 'PASS'], FAIL: ['i-x', 'FAIL'], INCONCLUSIVE: ['i-help', 'INCONCL.'],
  ERROR: ['i-alert', 'ERROR'], SKIP: ['i-dash', 'SKIP'],
  PASS_WITH_REMAINING: ['i-alert', 'PASS*'],
  warning: ['i-alert', '警告'], error: ['i-x', '错误'], info: ['i-help', '提示'],
});
function statusIcon(status) {
  // 只把白名单 key 写进 class / 图标引用；未知严重度只作为转义后的纯文本展示。
  const key = typeof status === 'string' ? status : '';
  if (Object.prototype.hasOwnProperty.call(STATUS_ICONS, key)) {
    const [ic, txt] = STATUS_ICONS[key];
    return `<span class="st st-${key}"><svg class="ic" aria-hidden="true"><use href="#${ic}"/></svg>${txt}</span>`;
  }
  return `<span class="st st-unknown"><svg class="ic" aria-hidden="true"><use href="#i-help"/></svg>${esc(key || '—')}</span>`;
}
function download(filename, text, mime = 'application/json') {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([text], { type: mime + ';charset=utf-8' }));
  a.download = filename;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 4000);
}

/* ── 弹窗焦点管理：进入弹窗、Tab 陷阱、Esc 关闭、归还触发控件 ── */
const modalReturnFocus = new Map();
const FOCUSABLE = 'button:not([disabled]), a[href], area[href], input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';
function modalFocusable(mask) {
  return [...mask.querySelectorAll(FOCUSABLE)].filter(el => !el.closest('[hidden]') && el.getAttribute('aria-hidden') !== 'true');
}
function openModal(id, preferredSelector = '') {
  const mask = $(id);
  if (!mask) return;
  if (mask.hidden) {
    const active = document.activeElement;
    modalReturnFocus.set(id, active && active !== document.body ? active : null);
  }
  mask.hidden = false;
  const preferred = preferredSelector ? mask.querySelector(preferredSelector) : null;
  const target = preferred || modalFocusable(mask)[0] || mask.querySelector('.modal') || mask;
  if (target && typeof target.focus === 'function') target.focus();
}
function closeModal(id) {
  const mask = $(id);
  if (!mask || mask.hidden) return;
  mask.hidden = true;
  const previous = modalReturnFocus.get(id);
  modalReturnFocus.delete(id);
  if (previous && previous.isConnected && typeof previous.focus === 'function') previous.focus();
}
function topOpenModal() {
  return [...document.querySelectorAll('.modal-mask')].find(m => !m.hidden) || null;
}
function trapModalFocus(mask, e) {
  if (e.key !== 'Tab') return;
  const items = modalFocusable(mask);
  if (!items.length) {
    e.preventDefault();
    mask.querySelector('.modal')?.focus();
    return;
  }
  const first = items[0], last = items[items.length - 1];
  const active = document.activeElement;
  if (e.shiftKey) {
    if (active === first || !mask.contains(active)) { e.preventDefault(); last.focus(); }
  } else if (active === last || !mask.contains(active)) {
    e.preventDefault();
    first.focus();
  }
}

/* ── 场景与布局 ── */
function rebuildScenes() {
  S.scenes.before = S.before ? buildScene(S.before, S.boardUuid) : null;
  S.scenes.after = S.after ? buildScene(S.after, S.boardUuid) : null;
  for (const side of ['before', 'after']) {
    S.padMaps[side] = new Map((S.scenes[side]?.pads || []).map(p => [p.id, p]));
  }
  // 图层开关：仅 IR 实际出现的 layer_id（before ∪ after）
  const counts = new Map();
  for (const side of ['before', 'after']) {
    for (const [id, n] of S.scenes[side]?.layerCounts || []) counts.set(id, (counts.get(id) || 0) + n);
  }
  S.allLayers = [...counts.keys()].sort((a, b) => a - b);
  const prev = new Set(S.visibleLayers);
  S.visibleLayers.clear();
  for (const id of S.allLayers) {
    if (!S._layersInit || prev.has(id)) S.visibleLayers.add(id); // 首次全开；之后保留用户开关状态
  }
  S._layersInit = true;
  opts.visibleLayers = S.visibleLayers;
  buildDiffEntries();
}

function paneConfig() {
  const hasAfter = !!S.scenes.after;
  if (S.mode === 'inspect' || !hasAfter) {
    return { before: { scene: 'before', label: '工程视图 · before（基线工程）' }, after: null };
  }
  if (S.mode === 'tests') {
    return { before: { scene: 'after', label: '测试对象 · after（当前修改版本）' }, after: null };
  }
  if (S.view === 'dual') {
    return {
      before: { scene: 'before', label: 'before · 基线版本' },
      after: { scene: 'after', label: 'after · 修改版本' },
    };
  }
  if (S.view === 'overlay') {
    return { before: { scene: 'after', label: '差异叠加 · after（虚线轮廓 = before 原始位置）' }, after: null };
  }
  return { before: { scene: 'after', label: '单视图 · after（当前修改版本）' }, after: null };
}

function activeBounds() {
  const cfg = paneConfig();
  let b = null;
  const eat = sc => {
    if (!sc) return;
    const bb = sc.bounds;
    b = b ? { x0: Math.min(b.x0, bb.x0), y0: Math.min(b.y0, bb.y0), x1: Math.max(b.x1, bb.x1), y1: Math.max(b.y1, bb.y1) } : { ...bb };
  };
  eat(S.scenes[cfg.before.scene]);
  if (cfg.after) eat(S.scenes[cfg.after.scene]);
  return b || { x0: 0, y0: 0, x1: 40, y1: 25 };
}

function applyLayout(refit = false) {
  const cfg = paneConfig();
  $('pane-after').hidden = !cfg.after;
  $('pane-before-label').textContent = cfg.before.label;
  if (cfg.after) $('pane-after-label').textContent = cfg.after.label;
  const sub = sc => sc ? `${sc.comps.length} 器件 · ${sc.pads.length} 焊盘 · ${sc.tracks.length} 走线` : '';
  $('pane-before-sub').textContent = sub(S.scenes[cfg.before.scene]);
  $('pane-after-sub').textContent = cfg.after ? sub(S.scenes[cfg.after.scene]) : '';
  computeOverlays();
  cvBefore.setScene(S.scenes[cfg.before.scene]);
  cvAfter.setScene(cfg.after ? S.scenes[cfg.after.scene] : null);
  requestAnimationFrame(() => {
    cvBefore.resize(); cvAfter.resize();
    if (refit) cvBefore.fit(activeBounds());
    renderLegend(); updateStatusbar();
  });
  document.querySelectorAll('#view-btns .tb-toggle').forEach(b => {
    const v = b.dataset.view;
    const allowed = (S.mode === 'compare' || S.mode === 'verify') && S.scenes.after;
    b.disabled = !allowed && v !== 'single';
    b.classList.toggle('active', S.view === v);
    b.setAttribute('aria-pressed', String(S.view === v));
  });
}

function renderLegend() {
  const parts = [];
  for (const id of S.allLayers) {
    if (!S.visibleLayers.has(id)) continue;
    const li = layerInfo(id);
    parts.push(`<span class="lg"><span class="sw" style="background:${li.color}"></span>${esc(li.name)}</span>`);
  }
  if ((S.mode === 'compare' || S.mode === 'verify') && S.view !== 'single') {
    parts.push('<span class="lg"><span class="sw ghost"></span>原始位置</span>');
    parts.push('<span class="lg"><span class="sw added"></span>新增</span>');
    parts.push('<span class="lg"><span class="sw deleted"></span>删除</span>');
  }
  $('legend').innerHTML = parts.join('');
}

/* ── 差异条目（semantic_diff.changes 按语义对象聚合 + 增删）──
 * v0.2.1：后端为 changes / added_objects / deleted_objects / unexpected_changes
 * 提供 semantic_key（含板/物理文档/原理图页作用域）与 scope。前端只按其分组，
 * object_id 保留原始值；旧单板载荷缺少 semantic_key 时回退 category|object_id。 */
function diffSemanticKey(item) {
  const k = item?.semantic_key;
  if (typeof k !== 'string' && typeof k !== 'number') return null;
  const s = String(k);
  return s.trim() ? s : null;
}
function diffRawId(item) {
  return item?.object_id == null ? '' : String(item.object_id);
}
function diffKey(item) {
  // category 仍参与键，避免同一原始 id 在不同对象类别间碰撞；作用域消歧交给 semantic_key。
  return String(item?.category ?? '') + '|' + (diffSemanticKey(item) ?? diffRawId(item));
}
function diffCanonical(v) {
  if (v === null || typeof v !== 'object') return JSON.stringify(v === undefined ? null : v);
  if (Array.isArray(v)) return '[' + v.map(diffCanonical).join(',') + ']';
  return '{' + Object.keys(v).sort().filter(k => v[k] !== undefined)
    .map(k => JSON.stringify(k) + ':' + diffCanonical(v[k])).join(',') + '}';
}
function diffScopeToken(item) {
  const sc = item?.scope;
  if (sc == null) return '';
  if (typeof sc === 'string') return sc.trim();
  if (typeof sc !== 'object') return String(sc);
  try { const s = diffCanonical(sc); return s === '{}' ? '' : s; } catch { return String(sc); }
}
function diffScopeFlat(obj, out = [], depth = 0) {
  if (!obj || typeof obj !== 'object' || depth > 3) return out;
  for (const [k, v] of Object.entries(obj)) {
    if (typeof v === 'string' || typeof v === 'number') {
      const s = String(v).trim();
      if (s) out.push([k, s]);
    } else if (v && typeof v === 'object' && !Array.isArray(v)) {
      diffScopeFlat(v, out, depth + 1);
    }
  }
  return out;
}
function diffShortId(v) {
  const s = String(v);
  return s.length > 14 ? s.slice(0, 8) + '…' : s;
}
function diffScopeDocumentTitle(scope, id) {
  if (!id || !scope || typeof scope !== 'object') return '';
  const flat = diffScopeFlat(scope);
  const kind = (flat.find(([k]) => k === 'kind' || k === 'scope_kind') || [])[1] || '';
  if (kind === 'schematic') {
    for (const side of ['before', 'after']) {
      const hit = (S[side]?.schematics?.pages || []).find(p => String(p?.uuid ?? p?.page_uuid ?? '') === id);
      if (hit?.title) return String(hit.title);
    }
  } else if (kind === 'pcb') {
    for (const side of ['before', 'after']) {
      const hit = (S[side]?.pcb?.documents || []).find(d => String(d?.uuid ?? d?.pcb_uuid ?? '') === id);
      if (hit?.title) return String(hit.title);
    }
  }
  return '';
}
function diffScopeLabel(scope) {
  if (scope == null) return '';
  if (typeof scope !== 'object') return String(scope).trim();
  const flat = diffScopeFlat(scope);
  const scopeKind = (flat.find(([k]) => k === 'kind' || k === 'scope_kind') || [])[1] || '';
  if (scopeKind === 'legacy') return ''; // 旧式无作用域兼容：不展示无意义的作用域标签
  if (scopeKind === 'unscoped') return '未定域';
  const looksLikeId = v => /^[0-9a-f]{16,}$/i.test(v) || /^[0-9a-f]{8}-[0-9a-f-]{20,}$/i.test(v);
  const titleKeys = ['label', 'display', 'display_name', 'title', 'name', 'pcb_title', 'pcbTitle',
    'board_title', 'boardTitle', 'sheet_title', 'page_title', 'doc_title', 'pcb_name', 'board_name',
    'document', 'doc', 'pcb', 'board', 'sheet', 'page', 'file', 'path'];
  const idKeys = scopeKind === 'schematic'
    ? ['page_uuid', 'pageUuid', 'sheet_uuid', 'sheetUuid', 'scope_id', 'schematic_uuid', 'schematicUuid', 'uuid', 'id', 'key']
    : ['pcb_uuid', 'pcbUuid', 'scope_id', 'board_uuid', 'boardUuid', 'doc_uuid', 'document_uuid', 'uuid', 'id', 'key'];
  let title = '';
  for (const key of titleKeys) {
    const hit = flat.find(([k, v]) => k === key && !looksLikeId(v));
    if (hit) { title = hit[1]; break; }
  }
  let id = '';
  for (const key of idKeys) {
    const hit = flat.find(([k]) => k === key);
    if (hit) { id = hit[1]; break; }
  }
  if (title) return id && !title.includes(id) ? `${title} · ${diffShortId(id)}` : title;
  if (id) {
    // 后端 scope 只带稳定文档 id；用当前已加载的真实 PCB/原理图页标题补充人读标签。
    const docTitle = diffScopeDocumentTitle(scope, id);
    return docTitle && !docTitle.includes(id) ? `${docTitle} · ${diffShortId(id)}` : (docTitle || diffShortId(id));
  }
  const skip = new Set(['kind', 'type', 'domain', 'category', 'entity', 'scope_kind', 'doc_type']);
  const fallback = flat.find(([k]) => !skip.has(k));
  if (fallback) return fallback[0] === 'file' || fallback[0] === 'path' ? fallback[1] : diffShortId(fallback[1]);
  const compact = diffCanonical(scope);
  return compact === '{}' ? '' : compact;
}
function diffKind(category) {
  return category === 'components' ? 'component' : category === 'pads' ? 'pad' : 'other';
}
function diffMakeEntry(item, type) {
  return {
    key: diffKey(item), category: item.category, object_id: item.object_id,
    semantic_key: diffSemanticKey(item), scope: item.scope ?? null,
    scopeToken: diffScopeToken(item), scopeLabel: diffScopeLabel(item.scope),
    sourceDesignator: item.designator, fields: {}, kind: diffKind(item.category), type,
    unexpected: false, mappingSuppressed: false,
  };
}
function diffPhysicalPcbIds() {
  const ids = new Set();
  for (const side of ['before', 'after']) {
    const pcb = S[side]?.pcb || {};
    for (const d of pcb.documents || []) {
      const k = d?.uuid ?? d?.pcb_uuid;
      if (k != null && String(k) !== '') ids.add(String(k));
    }
    for (const c of pcb.components || []) {
      const k = c?.pcb_uuid ?? c?.pcb ?? c?.file ?? c?.board_uuid;
      if (k != null && String(k) !== '') ids.add(String(k));
    }
  }
  return ids;
}
function diffEntryLooksSchematic(e) {
  const sc = e?.scope;
  if (typeof sc === 'string') return /(^|[:_\s/-])(schematic|sch|page|sheet)([:_\s/-]|$)/i.test(sc);
  if (!sc || typeof sc !== 'object') return false;
  const flat = diffScopeFlat(sc);
  const kindKeys = new Set(['kind', 'type', 'domain', 'category', 'entity', 'scope_kind', 'doc_type']);
  if (flat.some(([k, v]) => kindKeys.has(k) && /sch|schematic|page|sheet/i.test(v))) return true;
  const keys = flat.map(([k]) => k.toLowerCase());
  const hasPage = keys.some(k => ['page_uuid', 'pageuuid', 'sheet_uuid', 'sheetuuid'].includes(k));
  const hasPcb = keys.some(k => ['pcb_uuid', 'pcbuuid'].includes(k));
  return hasPage && !hasPcb;
}
function diffEntryLooksUnscoped(e) {
  const sc = e?.scope;
  if (!sc || typeof sc !== 'object') return false;
  const flat = diffScopeFlat(sc);
  const kind = (flat.find(([k]) => k === 'kind' || k === 'scope_kind') || [])[1] || '';
  return kind.toLowerCase() === 'unscoped';
}
function diffEntryMappingBlocked(e) {
  return diffEntryLooksSchematic(e) || diffEntryLooksUnscoped(e);
}
function buildDiffEntries() {
  S.diffEntries = [];
  S.diffOpen = new Set();
  S.diffMultiScope = false;
  S.selDiff = null;
  const sd = S.state?.diff?.semantic_diff;
  if (!sd) return;
  const groups = new Map();
  for (const ch of sd.changes || []) {
    const key = diffKey(ch);
    if (!groups.has(key)) groups.set(key, diffMakeEntry(ch, 'changed'));
    const g = groups.get(key);
    if (g.sourceDesignator == null && ch.designator != null) g.sourceDesignator = ch.designator;
    g.fields[ch.field] = { before: ch.before, after: ch.after };
  }
  const unexpected = new Set((sd.unexpected_changes || []).map(c => diffKey(c) + '|' + String(c.field)));
  for (const g of groups.values()) {
    g.unexpected = Object.keys(g.fields).some(f => unexpected.has(g.key + '|' + f));
    S.diffEntries.push(g);
  }
  // 后端也会为未获白名单允许的新增/删除生成 field=add/delete 的 unexpected 行；
  // 保留该事实（UI 的“新增/删除”主标签不变），匹配仍严格按 semantic_key+field。
  for (const a of sd.added_objects || []) {
    const e = diffMakeEntry(a, 'added');
    e.unexpected = unexpected.has(e.key + '|add');
    S.diffEntries.push(e);
  }
  for (const d of sd.deleted_objects || []) {
    const e = diffMakeEntry(d, 'deleted');
    e.unexpected = unexpected.has(e.key + '|delete');
    S.diffEntries.push(e);
  }

  // 多板/多 PCB 物理文档/多个 PCB 作用域时，旧 scene 的 raw-id 映射（compItemById / padMaps）
  // 可能指向另一块板。此时只展示带 scope 的语义行，不生成 bbox/from/to，也不画跨板箭头。
  // 原理图页/未定域条目另行逐项停用映射：单板同时改原理图与 PCB 时，PCB 行仍可正常定位。
  const pcbEntries = S.diffEntries.filter(e => !diffEntryMappingBlocked(e));
  const tokens = new Set(pcbEntries.map(e => e.scopeToken).filter(Boolean));
  const rawCounts = new Map();
  for (const e of pcbEntries) {
    const k = e.kind + '|' + diffRawId(e);
    rawCounts.set(k, (rawCounts.get(k) || 0) + 1);
  }
  // 新后端 scope_model.multi_board 是权威多板信号；缺失时（旧载荷）仍按物理文档/作用域推断。
  const declaredMulti = sd.scope_model?.multi_board === true;
  S.diffMultiScope = declaredMulti || tokens.size > 1 || diffPhysicalPcbIds().size > 1 || [...rawCounts.values()].some(n => n > 1);
  for (const e of S.diffEntries) decorateEntry(e);
}
function decorateEntry(e) {
  const suppress = S.diffMultiScope || diffEntryMappingBlocked(e);
  e.mappingSuppressed = suppress;
  delete e.from; delete e.to; delete e.bboxBefore; delete e.bboxAfter; delete e.disp;
  if (suppress) {
    e.designator = e.sourceDesignator ?? (e.object_id == null ? '—' : e.object_id);
  } else {
    const sb = S.scenes.before, sa = S.scenes.after;
    if (e.kind === 'component') {
      const cb = sb?.compItemById.get(e.object_id), ca = sa?.compItemById.get(e.object_id);
      e.designator = (ca?.comp || cb?.comp)?.designator || e.sourceDesignator || e.object_id;
      e.bboxBefore = cb?.bbox; e.bboxAfter = ca?.bbox;
      if (cb && ca) { e.from = [cb.comp.x_mm, cb.comp.y_mm]; e.to = [ca.comp.x_mm, ca.comp.y_mm]; }
    } else if (e.kind === 'pad') {
      const pb = S.padMaps.before.get(e.object_id), pa = S.padMaps.after.get(e.object_id);
      const pp = pa || pb;
      e.designator = pp?.component_designator || e.sourceDesignator || (pp ? padDisplayLabel(pp) : e.object_id);
      e.bboxBefore = pb?._bbox; e.bboxAfter = pa?._bbox;
      if (pb && pa) { e.from = [pb.center_x_mm, pb.center_y_mm]; e.to = [pa.center_x_mm, pa.center_y_mm]; }
    } else {
      e.designator = e.sourceDesignator ?? e.object_id;
    }
    if (e.from && e.to) e.disp = Math.hypot(e.to[0] - e.from[0], e.to[1] - e.from[1]);
  }
  // 位移量可由 Diff 字段本身给出，与画布坐标映射无关，多板语义行仍可展示 Δ。
  const dx = e.fields.x_mm || e.fields.center_x_mm, dy = e.fields.y_mm || e.fields.center_y_mm;
  if (!e.disp && (dx || dy)) {
    const d = Math.hypot(dx ? dx.after - dx.before : 0, dy ? dy.after - dy.before : 0);
    if (Number.isFinite(d)) e.disp = d;
  }
}

/* ── 画布叠加层（幽灵/箭头/容差圈/定位标记）── */
function computeOverlays() {
  const ov = { ghosts: [], arrows: [], rings: [], marks: [] };
  const cfg = paneConfig();
  // 双画布时 after pane 存在 → 测试/证据叠加按 after 计算并只挂到 after pane
  const showingAfter = cfg.before.scene === 'after' || !!cfg.after;
  const isCompare = (S.mode === 'compare' || S.mode === 'verify') && S.scenes.after;

  const pushMove = (e, strong) => {
    // 多板/多作用域语义条目未建立可信画布映射：保守地不画任何跨板幽灵/箭头/旋转标记。
    if (S.diffMultiScope || e?.mappingSuppressed) return;
    if (e.type === 'changed' && e.from && e.to && e.disp > 1e-9) {
      if (e.bboxBefore) ov.ghosts.push({ bbox: e.bboxBefore, color: '#f5a623', label: strong ? `${e.designator} 原位` : null });
      ov.arrows.push({ from: e.from, to: e.to, color: '#f5a623', label: `Δ ${e.disp.toFixed(3)}mm` });
    } else if (e.type === 'added' && e.bboxAfter) {
      ov.ghosts.push({ bbox: e.bboxAfter, color: '#2dd4bf', label: `${e.designator} 新增` });
    } else if (e.type === 'deleted' && e.bboxBefore) {
      ov.ghosts.push({ bbox: e.bboxBefore, color: '#f0564f', label: `${e.designator} 已删除` });
    }
    if (e.fields.angle) {
      const p = e.to || e.from;
      if (p) ov.marks.push({ x: p[0], y: p[1], color: '#a78bfa', label: `旋转 ${fx(e.fields.angle.before, 1)}°→${fx(e.fields.angle.after, 1)}°` });
    }
  };

  if (isCompare && S.view === 'overlay') {
    // 差异叠加：全部变更对象（组件级优先，焊盘级跟随）
    for (const e of S.diffEntries) pushMove(e, e.kind === 'component');
  } else if (isCompare && S.selDiff) {
    pushMove(S.selDiff, true);
  }

  // 失败/未决测试定位（仅叠加在测试对象所在画布）
  const targetSide = S.after ? 'after' : 'before';
  const marksAllowed = showingAfter || (!S.after && cfg.before.scene === 'before') || S.mode === 'tests';
  if (S.results && marksAllowed && S.mode !== 'inspect') {
    for (const r of S.results.results || []) {
      if (r.status === 'PASS' || r.status === 'SKIP') continue;
      const loc = r.location || {};
      if (typeof loc.x_mm !== 'number') continue;
      const col = r.status === 'FAIL' || r.status === 'ERROR' ? '#f0564f' : '#a78bfa';
      ov.marks.push({ x: loc.x_mm, y: loc.y_mm, color: col, label: `${r.id} ${r.status}` });
    }
  }
  // 选中测试的精确证据叠加（容差圈 + 位移向量）
  if (S.focusOverlay && (showingAfter || !S.after)) {
    ov.rings.push(...(S.focusOverlay.rings || []));
    ov.arrows.push(...(S.focusOverlay.arrows || []));
    ov.ghosts.push(...(S.focusOverlay.ghosts || []));
  }
  opts.overlays = ov;
  if (cfg.after) {
    // 双画布：before pane 只画选中差异的原始位置幽灵（不画箭头/测试标记，避免误导），
    // after pane 画完整叠加（幽灵 + 位移箭头 + 容差圈 + 失败定位）。
    const beforeOv = { ghosts: [], arrows: [], rings: [], marks: [] };
    if (S.selDiff && S.selDiff.bboxBefore) {
      beforeOv.ghosts.push({ bbox: S.selDiff.bboxBefore, color: '#f5a623', label: `${S.selDiff.designator} 原始位置` });
    }
    cvBefore.overlays = beforeOv;
    cvAfter.overlays = ov;
  } else {
    cvBefore.overlays = ov;
    cvAfter.overlays = null;
  }
  void targetSide;
}

/* ── 选择 ── */
function selectionIds() {
  const set = new Set();
  const pref = { component: 'c:', pad: 'p:', track: 't:', silk: 's:', outline: 'o:' };
  for (const s of S.selection) set.add((pref[s.kind] || '') + s.id);
  return set;
}
function setSelection(items, focus = false) {
  S.selection = items;
  opts.selectionIds = selectionIds();
  if (focus && items.length) focusSelection(items[0]);
  renderInspector(); updateStatusbar(); renderCompList(); drawAll();
}
function findObj(kind, id) {
  for (const side of ['after', 'before']) {
    const sc = S.scenes[side];
    if (!sc) continue;
    if (kind === 'component' && sc.compItemById.has(id)) return { side, ci: sc.compItemById.get(id) };
    if (kind === 'pad' && S.padMaps[side].has(id)) return { side, pad: S.padMaps[side].get(id) };
  }
  return null;
}
function focusSelection(item) {
  if (item.kind === 'component') {
    const f = findObj('component', item.id);
    if (f) {
      const b = f.ci.bbox;
      focusWorld((b.x0 + b.x1) / 2, (b.y0 + b.y1) / 2, Math.max(b.x1 - b.x0, b.y1 - b.y0, 3));
      return;
    }
  }
  if (item.kind === 'pad') {
    const f = findObj('pad', item.id);
    if (f) focusWorld(f.pad.center_x_mm, f.pad.center_y_mm, 4);
  }
}
function drawAll() { cvBefore.draw(); cvAfter.draw(); }
/** 聚焦世界坐标：委托给当前可见画布（共享 view → 双画布同步移动）。 */
function focusWorld(x, y, span = 6) {
  const cv = cvBefore.cssW ? cvBefore : cvAfter;
  if (cv && cv.cssW) cv.focus(x, y, span);
  else { view.cx = x; view.cy = y; drawAll(); }
}

/* ── 左侧列表渲染 ── */
function renderTree() {
  const b = S.before;
  if (!b) { $('tree-box').innerHTML = ''; return; }
  const sm = b.summary || {};
  const schPages = (b.project?.files?.sch_pages || []);
  const docs = b.pcb?.documents || [];
  const node = (icon, label, count, children = '') =>
    `<div class="tree-node"><div class="tree-row"><svg class="ic"><use href="#${icon}"/></svg><span>${esc(label)}</span>${count != null ? `<span class="tcount">${esc(count)}</span>` : ''}</div>${children ? `<div class="tree-children">${children}</div>` : ''}</div>`;
  $('tree-box').innerHTML =
    node('i-logo', b.project?.name || '工程', null,
      node('i-doc', '原理图', `${sm.schematic_pages ?? 0} 页`,
        schPages.map(p => node('i-doc', p.replace(/^sch[\\/]/, ''), null)).join('') +
        node('i-net', '原理图网络', sm.schematic_nets ?? 0)) +
      node('i-box', 'PCB', `${sm.pcb_documents ?? 0} 文档`,
        docs.map(d => node('i-box', d.title || d.uuid, `${d.component_count}C/${d.pad_count}P`)).join('')) +
      node('i-chip', '器件库 / 封装库', `${Object.keys(b.devices || {}).length} / ${Object.keys(b.footprints || {}).length}`));
}

function renderCompList() {
  const sc = S.scenes.before || S.scenes.after;
  const q = $('comp-search').value.trim().toLowerCase();
  const items = sc ? [...sc.compItemById.values()] : [];
  const shown = items.filter(ci => !q || (ci.comp.designator || '').toLowerCase().includes(q) ||
    (ci.comp.value || '').toLowerCase().includes(q) || (ci.comp.name || '').toLowerCase().includes(q));
  $('comp-count').textContent = `${shown.length}/${items.length}`;
  const selIds = new Set(S.selection.filter(s => s.kind === 'component').map(s => s.id));
  $('comp-list').innerHTML = shown.length ? shown.map(ci => {
    const c = ci.comp;
    return `<button type="button" class="row${selIds.has(c.id) ? ' active' : ''}" data-comp="${esc(c.id)}">
      <span class="desig">${esc(c.designator)}</span>
      <span class="main-txt sub">${esc(c.value || c.name || '')}</span>
      <span class="sub">${esc(c.footprint_title || '')}</span></button>`;
  }).join('') : '<div class="empty-note">无匹配元件</div>';
  $('comp-list').querySelectorAll('[data-comp]').forEach(el => {
    el.addEventListener('click', () => { S.selDiff = null; setSelection([{ kind: 'component', id: el.dataset.comp }], true); });
  });
}

function renderNetList() {
  const nets = S.before?.nets || [];
  $('net-count').textContent = String(nets.length);
  $('net-list').innerHTML = nets.length ? nets.map(n =>
    `<button type="button" class="row${S.netName === n.name ? ' active' : ''}" data-net="${esc(n.name)}" aria-pressed="${S.netName === n.name}">
      <span class="desig" style="min-width:0">${esc(n.name)}</span>
      <span class="sub" style="margin-left:auto">${n.pcb_pad_count}P · ${n.pcb_track_count}T</span></button>`).join('')
    : '<div class="empty-note">无网络数据</div>';
  $('net-list').querySelectorAll('[data-net]').forEach(el => {
    el.addEventListener('click', () => {
      S.netName = S.netName === el.dataset.net ? null : el.dataset.net;
      opts.netName = S.netName;
      renderNetList(); renderInspector(); drawAll();
      if (S.netName) log(`网络高亮: ${S.netName}`);
    });
  });
}

function renderLayerList() {
  const counts = new Map();
  for (const side of ['before', 'after']) {
    for (const [id, n] of S.scenes[side]?.layerCounts || []) counts.set(id, (counts.get(id) || 0) + n);
  }
  $('layer-list').innerHTML = S.allLayers.map(id => {
    const li = layerInfo(id);
    const on = S.visibleLayers.has(id);
    return `<label class="layer-row${on ? '' : ' off'}" data-layer="${id}">
      <input type="checkbox"${on ? ' checked' : ''}>
      <span class="layer-chip" style="background:${li.color}"></span>
      <span class="lname">${esc(li.name)}</span>
      <span class="lcount">${counts.get(id) || 0}</span></label>`;
  }).join('') || '<div class="empty-note">IR 中无图层对象</div>';
  $('layer-list').querySelectorAll('[data-layer]').forEach(el => {
    el.querySelector('input').addEventListener('change', ev => {
      const id = Number(el.dataset.layer);
      if (ev.target.checked) S.visibleLayers.add(id); else S.visibleLayers.delete(id);
      renderLayerList(); renderLegend(); updateStatusbar(); drawAll();
    });
  });
}

function testStatus(id) {
  const r = (S.results?.results || []).find(x => x.id === id);
  return r ? r.status : null;
}
function renderSpecList() {
  const tests = S.spec?.tests || [];
  $('spec-count').textContent = String(tests.length) + (S.specDirty ? ' •' : '');
  $('spec-count').classList.toggle('spec-dirty', S.specDirty);
  computeLocks();
  const lockGlyph = { position_unchanged: '位', footprint_unchanged: '封', no_unexpected_deletions: '禁', component_value_equals: '值', preserve_pad_net: '网', component_unchanged: '属', pad_distance_max: '距' };
  $('spec-list').innerHTML = tests.length ? tests.map((t, i) => {
    const st = testStatus(t.id);
    const dis = t.skip ? ' skip' : '';
    return `<div class="row spec-row${S.selSpecIdx === i ? ' active' : ''}${dis}">
      <button type="button" class="spec-main" data-spec="${i}">
      ${st ? statusIcon(st) : '<span class="st st-SKIP"><svg class="ic"><use href="#i-dash"/></svg>未跑</span>'}
      <span class="lock-glyph" title="${esc(t.assert)}">${lockGlyph[t.assert] || '约'}</span>
      <span class="desig">${esc(t.id)}</span>
      <span class="main-txt sub" title="${esc(t.assert)}">${esc(t.name || t.assert)}</span>
      </button>
      <button type="button" class="mini-toggle" data-toggle="${i}" title="${t.skip ? '启用' : '停用'}约束" aria-label="${t.skip ? '启用' : '停用'}约束 ${esc(t.id)}" aria-pressed="${!t.skip}">${t.skip ? '○' : '●'}</button></div>`;
  }).join('') : '<div class="empty-note">暂无约束 — 选中元件右键「锁定」，或点「生成」/「硬件约束」</div>';
  $('spec-list').querySelectorAll('[data-spec]').forEach(el => {
    el.addEventListener('click', (ev) => {
      if (ev.target.closest('[data-toggle]')) return;
      S.selSpecIdx = Number(el.dataset.spec);
      const t = S.spec.tests[S.selSpecIdx];
      S.selTest = (S.results?.results || []).find(r => r.id === t?.id) || null;
      // 点击约束定位元件
      const desig = t?.target?.designator;
      if (desig) { const sc = S.scenes.after || S.scenes.before; const ci = sc && [...sc.compItemById.values()].find(c => c.comp.designator === desig); if (ci) { setSelection([{ kind: 'component', id: ci.comp.id }], true); } }
      renderSpecList(); renderInspector();
    });
  });
  $('spec-list').querySelectorAll('[data-toggle]').forEach(b => b.addEventListener('click', (ev) => {
    ev.stopPropagation();
    const t = S.spec.tests[Number(b.dataset.toggle)];
    t.skip = !t.skip; if (t.skip) t.skip_reason = '用户停用'; else delete t.skip_reason;
    computeLocks(); renderSpecList(); invalidateResultsForSpecChange();
    toast(`约束 ${t.id} 已${t.skip ? '停用' : '启用'}（未保存）`);
  }));
  const p = S.state?.meta?.spec_path;
  const blSha = S.state?.baseline?.semantic_sha256;
  $('spec-path').innerHTML = `${p ? `规格路径: ${esc(p)}` : '启动未指定 --spec（可下载 JSON）'}<br>
    <span class="fp">规格指纹 <b>${specFingerprint()}</b>${S.specDirty ? ' <span class="dirty-mark">• 未保存</span>' : ''}</span><br>
    <span class="fp">基线哈希 <b>${blSha ? blSha.slice(0, 16) + '…' : '未绑定'}</b> · 完整锚 <b>${S.spec?.baseline?.full_sha256 ? S.spec.baseline.full_sha256.slice(0, 16) + '…' : '未绑定'}</b></span>`;
}
function computeLocks() {
  opts.lockedIds.clear();
  const sc = S.scenes.after || S.scenes.before;
  if (!sc) return;
  const all = [...sc.compItemById.values()];
  const byDesig = new Map(all.map(c => [c.comp.designator, c.comp.id]));
  for (const t of S.spec?.tests || []) {
    if (t.skip) continue;
    const lt = { position_unchanged: '位置', footprint_unchanged: '封装', component_value_equals: '值', preserve_pad_net: '网络', component_unchanged: '属性', pad_distance_max: '距离' }[t.assert];
    if (t.assert === 'no_unexpected_deletions') { for (const c of all) { const a = opts.lockedIds.get(c.comp.id) || []; a.push('禁删'); opts.lockedIds.set(c.comp.id, a); } continue; }
    const desig = t.target?.designator; const cid = desig && byDesig.get(desig);
    if (cid && lt) { const a = opts.lockedIds.get(cid) || []; a.push(lt); opts.lockedIds.set(cid, a); }
  }
}
function specFingerprint() {
  const s = JSON.stringify(S.spec?.tests || []);
  let h = 0x811c9dc5;
  for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; }
  return h.toString(16).padStart(8, '0');
}
/* 统一规格变更失效（rc3-win3 P0-2）：任何实际改变规格的入口都调用此函数。
   撤销旧徽标与依赖旧结果的列表/统计/叠图；不以是否写盘判定结果有效性。 */
function invalidateResultsForSpecChange() {
  S.specGen++;
  S.specDirty = true;
  S.results = null;
  if (S.state) S.state.results = null;
  S.selTest = null;
  updateBadges(); renderResultList(); renderIssues(); renderStats();
  computeOverlays(); renderInspector(); drawAll();
}
/* 供 Windows studio-bridge 与测试读取当前已应用规格（无需先写盘） */
window.EPRJ3Studio = {
  getSpec: () => S.spec,
  isDirty: () => !!S.specDirty,
  getResults: () => S.results,
  specGen: () => S.specGen,
  addLocks: (designators, locks) => addLocks(designators, locks),
  generateAll: () => generateAll(),
};
function addConstraint(type, desig) {
  const spec = ensureSpec();
  const nums = (spec.tests || []).map(t => parseInt(String(t.id).replace(/\D/g, ''), 10)).filter(n => !isNaN(n));
  const id = 'T' + String((nums.length ? Math.max(...nums) : 0) + 1).padStart(3, '0');
  let test;
  if (type === 'position') test = { id, name: `${desig} 位置保持不变`, assert: 'position_unchanged', target: { designator: desig }, tolerance_mm: 0.05 };
  else if (type === 'rotation') test = { id, name: `${desig} 旋转角度保持不变`, assert: 'component_unchanged', target: { designator: desig }, fields: ['angle'] };
  else if (type === 'footprint') test = { id, name: `${desig} 封装保持不变`, assert: 'footprint_unchanged', target: { designator: desig } };
  else if (type === 'no_delete') test = { id, name: `禁止删除 ${desig}`, assert: 'no_unexpected_deletions', allow_deletions: [] };
  else if (type === 'pad_net') { const pad = prompt(`保持 ${desig} 哪个焊盘的网络？`, '1'); if (!pad) return; const net = prompt('期望网络名（留空用基线）', ''); test = { id, name: `${desig}:${pad} 保持网络`, assert: 'preserve_pad_net', target: { designator: desig, pad } }; if (net) test.expected_net = net; }
  else if (type === 'value') { const val = prompt(`${desig} 期望属性值（如 10k）`, ''); if (!val) return; test = { id, name: `${desig} 标称值=${val}`, assert: 'component_value_equals', target: { designator: desig }, expected_value: val }; }
  else if (type === 'distance') { $('hw-type').value = 'pad_distance_max'; $('hw-from-desig').value = desig; $('hw-from-pad').value = '1'; $('hw-to-desig').value = desig === 'J1' ? 'R1' : 'J1'; $('hw-to-pad').value = '1'; $('hw-pad-fields').hidden = false; $('hw-net-fields').hidden = true; openModal('modal-hw', '#hw-from-desig'); return; }
  if (!test) return;
  spec.tests.push(test);
  S.selSpecIdx = spec.tests.length - 1;
  computeLocks(); renderSpecList(); invalidateResultsForSpecChange();
  toast(`约束 ${id}（${desig}）已加入规格（未保存）`);
  log(`右键锁定 ${id} ${test.assert} ${desig}`, 'ok');
}

function renderResultList() {
  const rs = S.results?.results || [];
  $('result-count').textContent = rs.length ? `${S.results.counts?.pass ?? 0}/${rs.length}` : '0';
  const mig = rs.filter(r => MIGRATION_REASONS.has(r.reason));
  const banner = mig.length ? `<div class="insp-note" style="border-left:3px solid #d29922;background:#1c1810;margin-bottom:6px">⚠ ${mig.length} 项迁移未决：旧规格/旧基线需绑定完整摘要（full_sha256）或重建基线后方可锁定采购身份，详见各测试详情。</div>` : '';
  $('result-list').innerHTML = rs.length ? banner + rs.map(r =>
    `<button type="button" class="row${S.selTest?.id === r.id ? ' active' : ''}" data-test="${esc(r.id)}">
      ${statusIcon(r.status)}<span class="desig">${esc(r.id)}</span>
      <span class="main-txt sub">${esc(r.name || r.assertion)}</span></button>`).join('')
    : '<div class="empty-note">尚未运行 — 点顶部「运行测试」</div>';
  $('result-list').querySelectorAll('[data-test]').forEach(el => {
    el.addEventListener('click', () => selectTest(el.dataset.test, true));
  });
}

/* ── 测试选择与失败定位 ── */
function selectTest(id, focus) {
  const r = (S.results?.results || []).find(x => x.id === id);
  if (!r) return;
  S.selTest = r;
  S.selSpecIdx = (S.spec?.tests || []).findIndex(t => t.id === id);
  if (S.selSpecIdx < 0) S.selSpecIdx = null;
  S.focusOverlay = null;
  const loc = r.location || {};
  // 选中对应对象
  if (loc.object_id) {
    const kind = S.scenes.after?.compItemById.has(loc.object_id) || S.scenes.before?.compItemById.has(loc.object_id) ? 'component'
      : (S.padMaps.after.has(loc.object_id) || S.padMaps.before.has(loc.object_id)) ? 'pad' : null;
    if (kind) S.selection = [{ kind, id: loc.object_id }];
  }
  // 证据叠加：位移向量 + 允许容差圈（数值全部来自后端 expected/actual/evidence）
  const ev = (r.evidence || []).find(e => e.kind === 'displacement_vector');
  if (ev && Array.isArray(ev.from) && Array.isArray(ev.to)) {
    const tol = r.expected?.max_displacement_mm;
    const ov = { rings: [], arrows: [], ghosts: [] };
    if (typeof tol === 'number') ov.rings.push({ x: ev.from[0], y: ev.from[1], r: Math.max(tol, 0.02), color: '#2dd4bf', label: `容差 ±${tol}mm` });
    if (ev.mm > 1e-9) {
      ov.arrows.push({ from: ev.from, to: ev.to, color: r.status === 'PASS' ? '#2dd4bf' : '#f0564f', label: `实际偏移 ${fx(ev.mm)}mm` });
      const f = findObj('component', loc.object_id) || null;
      const bboxBefore = S.scenes.before?.compItemById.get(loc.object_id)?.bbox;
      if (bboxBefore && r.status !== 'PASS') ov.ghosts.push({ bbox: bboxBefore, color: '#f5a623', label: '基线位置' });
      void f;
    }
    S.focusOverlay = ov;
  }
  // M4：焊盘距离测量线（pad_distance 证据，中心距 vs 上限）
  const pd = (r.evidence || []).find(e => e.kind === 'pad_distance');
  if (pd && Array.isArray(pd.from) && Array.isArray(pd.to)) {
    const lim = r.expected?.max_center_distance_mm;
    const col = r.status === 'PASS' ? '#2dd4bf' : '#f0564f';
    S.focusOverlay = {
      rings: [], ghosts: [],
      arrows: [{ from: pd.from, to: pd.to, color: col, label: `中心距 ${fx(pd.mm)}mm${typeof lim === 'number' ? ` (限 ${fx(lim)})` : ''}` }],
      marks: [{ x: pd.from[0], y: pd.from[1], color: col, label: '焊盘A' }, { x: pd.to[0], y: pd.to[1], color: col, label: '焊盘B' }],
    };
  }
  opts.selectionIds = selectionIds();
  computeOverlays();
  if (focus && typeof loc.x_mm === 'number') focusWorld(loc.x_mm, loc.y_mm, 5);
  renderResultList(); renderSpecList(); renderInspector(); updateStatusbar(); drawAll();
  log(`定位测试 ${r.id} [${r.status}] ${r.name || ''}`, r.status === 'FAIL' ? 'error' : 'info');
}

/* ── 右侧检查器 ── */
function kv(k, v, cls = '') { return `<div class="k">${esc(k)}</div><div class="v ${cls}">${v}</div>`; }

function inspObject() {
  if (S.selection.length > 1) {
    const names = S.selection.map(s => {
      const f = findObj(s.kind, s.id);
      return f?.ci?.comp.designator || (f?.pad ? padDisplayLabel(f.pad) : s.id);
    });
    return `<div class="insp-sec"><div class="insp-title"><svg class="ic"><use href="#i-box"/></svg>框选结果<span class="tag mono">${S.selection.length} 个器件</span></div>
      <div class="kv">${kv('位号', esc(names.join(', ')), 'mono')}</div>
      <div class="insp-actions"><button class="btn btn-sm" id="ia-lock-sel"><svg class="ic"><use href="#i-lock"/></svg>批量锁定位置</button></div></div>`;
  }
  const sel = S.selection[0];
  if (!sel) {
    if (S.netName) {
      const sc = S.scenes.after || S.scenes.before;
      const pads = (sc?.pads || []).filter(p => p.net_name === S.netName);
      const tracks = (sc?.tracks || []).filter(t => t.net_name === S.netName);
      const designators = [...new Set(pads.filter(p => p.component_designator).map(p => p.component_designator))];
      const standaloneCount = pads.filter(p => isStandalonePad(p)).length;
      return `<div class="insp-sec"><div class="insp-title"><svg class="ic"><use href="#i-net"/></svg>网络高亮</div>
        <div class="kv">${kv('网络', esc(S.netName), 'mono teal')}${kv('焊盘', pads.length, 'mono')}${kv('走线', tracks.length, 'mono')}
        ${kv('连接位号', esc(designators.join(', ') || '—'), 'mono')}${standaloneCount ? kv('独立焊盘', standaloneCount, 'mono') : ''}</div>
        <div class="insp-note">再次点击网络列表项或按 Esc 取消高亮。</div></div>`;
    }
    return '<div class="insp-empty">在画布或左侧列表中选择对象<br>查看属性、创建断言、定位失败测试</div>';
  }
  if (sel.kind === 'component') {
    const f = findObj('component', sel.id);
    if (!f) return '';
    const c = f.ci.comp;
    const li = layerInfo(c.layer_id);
    const relTests = (S.results?.results || []).filter(r => r.target === c.designator);
    const issues = (S.state?.diff?.verified_fix?.remaining || []).filter(x => x.location?.designator === c.designator);
    return `<div class="insp-sec"><div class="insp-title"><svg class="ic"><use href="#i-chip"/></svg>器件属性<span class="tag mono">${esc(f.side)}</span></div>
      <div class="kv">
        ${kv('位号', esc(c.designator), 'mono teal')}${kv('名称', esc(c.name))}${kv('标称值', esc(c.value), 'mono')}
        ${kv('型号', esc(c.manufacturer_part), 'mono')}${kv('供应商料号', esc(c.supplier_part), 'mono')}
        ${kv('封装', esc(c.footprint_title), 'mono')}
        ${kv('坐标', `${fmtLen(c.x_mm)}, ${fmtLen(c.y_mm)}`, 'mono')}
        ${kv('角度', `${fx(c.angle, 1)}°`, 'mono')}
        ${kv('层', `<span class="layer-chip" style="display:inline-block;background:${li.color}"></span> ${esc(li.name)}`)}
        ${kv('网络', esc(f.ci.nets.join(', ')), 'mono')}
        ${kv('焊盘数', f.ci.pads.length, 'mono')}
        ${kv('来源', `${esc(c.file)}:${c.line ?? '—'}`, 'mono')}
      </div>
      <div class="insp-note">外形为焊盘推导包围盒，非精确装配外形。</div>
      <div class="insp-actions">
        <button class="btn btn-sm" id="ia-lock-pos" title="加入 position_unchanged 断言"><svg class="ic"><use href="#i-lock"/></svg>锁定位置</button>
        <button class="btn btn-sm" id="ia-lock-fp" title="加入 footprint_unchanged 断言"><svg class="ic"><use href="#i-shield"/></svg>保持封装</button>
        <button class="btn btn-sm" id="ia-lock-del" title="加入 no_unexpected_deletions 断言"><svg class="ic"><use href="#i-box"/></svg>不得删除</button>
        <button class="btn btn-sm" id="ia-impact" title="分析修改此器件影响的网络与器件"><svg class="ic"><use href="#i-net"/></svg>影响范围</button>
        <button class="btn btn-sm" id="ia-review" title="原理图/PCB/BOM 三方属性一致性对照"><svg class="ic"><use href="#i-doc"/></svg>跨文档对照</button>
      </div>
      <div id="impact-box"></div>
      <div id="review-box"></div>
      ${relTests.length ? `<div class="insp-title" style="margin-top:10px"><svg class="ic"><use href="#i-list"/></svg>相关测试</div>` +
        relTests.map(r => `<button type="button" class="row" data-reltest="${esc(r.id)}">${statusIcon(r.status)}<span class="desig">${esc(r.id)}</span><span class="main-txt sub">${esc(r.name || '')}</span></button>`).join('') : ''}
      ${issues.length ? `<div class="insp-title" style="margin-top:10px"><svg class="ic"><use href="#i-alert"/></svg>相关问题 (${issues.length})</div>` +
        issues.map((x, i) => `<button type="button" class="issue-row" data-issue-loc="${esc(JSON.stringify(x.location || {}))}">${statusIcon(x.severity || 'warning')}<span class="i-msg">${esc(errorText(x.message, ''))}</span></button>`).join('') : ''}
    </div>`;
  }
  if (sel.kind === 'pad') {
    const f = findObj('pad', sel.id);
    if (!f) return '';
    const p = f.pad;
    const li = layerInfo(p.layer_id);
    const standalone = isStandalonePad(p);
    const size = padSizeInfo(p);
    return `<div class="insp-sec"><div class="insp-title"><svg class="ic"><use href="#i-target"/></svg>焊盘属性<span class="tag mono">${esc(f.side)}</span></div>
      <div class="kv">
        ${kv('所属器件', standalone ? '独立焊盘（无器件归属）' : esc(p.component_designator ?? '—'), 'mono teal')}${kv('编号', esc(p.num ?? '—'), 'mono')}
        ${kv('网络', esc(p.net_name ?? '—'), 'mono')}${kv('形状', esc(p.shape ?? '—'), 'mono')}${kv('几何', esc(padGeometryKind(p)), 'mono')}
        ${kv(size?.label || '尺寸', size ? `${fmtLen(size.w)} × ${fmtLen(size.h)}` : '按实际轮廓', 'mono')}
        ${kv('孔', p.hole_width_mm > 0 ? `${fmtLen(p.hole_width_mm)} × ${fmtLen(p.hole_height_mm)}` : '无孔', 'mono')}
        ${kv('中心', `${fmtLen(p.center_x_mm)}, ${fmtLen(p.center_y_mm)}`, 'mono')}
        ${kv('电镀', p.plated ? '是' : '否')}
        ${kv('层', esc(li.name))}${kv('类型', esc(p.pad_type), 'mono')}
        ${kv('来源', `${esc(p.source)} · ${esc(p.file)}:${p.line ?? '—'}`, 'mono')}
      </div>
      ${standalone ? '<div class="insp-note">该焊盘直接属于当前 PCB 板，不归属任何器件；不参与器件位置/封装断言。</div>'
        : '<div class="insp-actions"><button class="btn btn-sm" id="ia-goto-comp"><svg class="ic"><use href="#i-chip"/></svg>选中所属器件</button></div>'}
    </div>`;
  }
  if (sel.kind === 'track') {
    const sc = S.scenes.after || S.scenes.before;
    const t = (sc?.tracks || []).find(x => x.id === sel.id);
    if (!t) return '';
    return `<div class="insp-sec"><div class="insp-title"><svg class="ic"><use href="#i-net"/></svg>走线属性</div>
      <div class="kv">${kv('类型', esc(t.type), 'mono')}${kv('网络', esc(t.net_name), 'mono')}
      ${kv('层', esc(layerInfo(t.layer_id).name))}${kv('线宽', fmtLen(t.width_mm), 'mono')}
      ${t.type === 'VIA'
        ? kv('中心', `${fmtLen(t.center_x_mm)}, ${fmtLen(t.center_y_mm)}`, 'mono') + kv('外径/孔', `${fmtLen(t.via_diameter_mm)} / ${fmtLen(t.hole_diameter_mm)}`, 'mono')
        : kv('起点→终点', `(${fx(t.start_x_mm)}, ${fx(t.start_y_mm)}) → (${fx(t.end_x_mm)}, ${fx(t.end_y_mm)})`, 'mono')}
      </div></div>`;
  }
  if (sel.kind === 'outline') {
    const sc = S.scenes.before;
    const o = (sc?.outlines || []).find(x => x.id === sel.id);
    if (!o) return '';
    return `<div class="insp-sec"><div class="insp-title"><svg class="ic"><use href="#i-box"/></svg>板框</div>
      <div class="kv">${kv('尺寸', `${fmtLen(o.max_x_mm - o.min_x_mm)} × ${fmtLen(o.max_y_mm - o.min_y_mm)}`, 'mono')}
      ${kv('范围', `(${fx(o.min_x_mm)}, ${fx(o.min_y_mm)}) — (${fx(o.max_x_mm)}, ${fx(o.max_y_mm)})`, 'mono')}
      ${kv('几何', esc(o.geometry?.kind), 'mono')}${kv('碎片', o.fragment_count ?? 1, 'mono')}
      ${kv('来源', `${esc(o.file)}:${o.line ?? '—'}`, 'mono')}</div></div>`;
  }
  if (sel.kind === 'silk') {
    const sc = S.scenes.before;
    const s = (sc?.silks || []).find(x => x.id === sel.id);
    if (!s) return '';
    return `<div class="insp-sec"><div class="insp-title"><svg class="ic"><use href="#i-doc"/></svg>丝印文本</div>
      <div class="kv">${kv('文本', esc(s.text), 'mono teal')}${kv('位号', esc(s.component_designator), 'mono')}
      ${kv('位置', `${fmtLen(s.x_mm)}, ${fmtLen(s.y_mm)}`, 'mono')}${kv('层', esc(layerInfo(s.layer_id).name))}</div></div>`;
  }
  return '';
}

function inspTest() {
  const r = S.selTest;
  const t = S.selSpecIdx != null ? S.spec?.tests?.[S.selSpecIdx] : null;
  if (!r && !t) return '';
  let html = '';
  if (r) {
    const exp = r.expected, act = r.actual;
    let cmp = '';
    let metric = '';
    if (r.assertion === 'position_unchanged' && act && typeof act.displacement_mm === 'number'
        && exp && typeof exp.max_displacement_mm === 'number') {
      const disp = act.displacement_mm, tol = exp.max_displacement_mm;
      const over = disp - tol, ratio = tol > 0 ? disp / tol : null, bad = over > 1e-9;
      metric = `<div class="metric-banner ${bad ? 'bad' : 'ok'}">
        <div class="m-main"><span class="m-num">${fx(disp)}</span><span class="m-unit">mm 实际位移</span></div>
        <div class="m-sub">允许 ${fx(tol)} mm${bad
          ? ` · 超出 <b>${fx(over)} mm</b>${ratio ? ` · 达允许值 <b>${ratio.toFixed(0)} 倍</b>` : ''}`
          : ' · 在容差内'}</div></div>`;
    }
    if (r.assertion === 'position_unchanged' && exp && act) {
      const over = typeof act.displacement_mm === 'number' && typeof exp.max_displacement_mm === 'number'
        ? act.displacement_mm - exp.max_displacement_mm : null;
      cmp = `<table class="cmp-table"><tr><th>项目</th><th>预期</th><th>实际</th><th>差异</th></tr>
        <tr><td class="k">位移 (mm)</td><td>≤ ${fx(exp.max_displacement_mm)}</td><td>${fx(act.displacement_mm)}</td>
          <td class="${over > 0 ? 'delta-bad' : 'delta-ok'}">${over != null ? (over > 0 ? '+' : '') + over.toFixed(3) : '—'}</td></tr>
        <tr><td class="k">X (mm)</td><td>${fx(exp.x_mm)}</td><td>${fx(act.x_mm)}</td><td>${fx(act.dx_mm)}</td></tr>
        <tr><td class="k">Y (mm)</td><td>${fx(exp.y_mm)}</td><td>${fx(act.y_mm)}</td><td>${fx(act.dy_mm)}</td></tr></table>`;
    } else if (exp != null || act != null) {
      cmp = `<table class="cmp-table"><tr><th>预期</th><th>实际</th></tr>
        <tr><td>${esc(JSON.stringify(exp))}</td><td>${esc(JSON.stringify(act))}</td></tr></table>`;
    }
    const evi = (r.evidence || []).map(e =>
      `<div class="evi-item"><div class="e-kind">${esc(e.kind)}</div><div class="e-val">${e.kind === 'displacement_vector'
        ? `(${fx(e.from?.[0])}, ${fx(e.from?.[1])}) → (${fx(e.to?.[0])}, ${fx(e.to?.[1])}) · ${fx(e.mm)}mm`
        : esc(JSON.stringify(e))}</div></div>`).join('');
    html += `<div class="insp-sec"><div class="insp-title"><svg class="ic"><use href="#i-list"/></svg>测试详情<span class="tag">${statusIcon(r.status)}</span></div>
      ${metric}
      ${cmp}${testReasonHtml(r)}${r.suggestion ? `<div class="insp-note">建议：${esc(r.suggestion)}</div>` : ''}
      <details class="insp-details"><summary>机器字段</summary>
      <div class="kv">${kv('编号', esc(r.id), 'mono')}${kv('名称', esc(r.name))}${kv('断言', esc(r.assertion), 'mono')}
      ${kv('目标', esc(typeof r.target === 'string' ? r.target : JSON.stringify(r.target)), 'mono')}
      ${kv('原因', esc(r.reason), 'mono')}
      ${r.location?.file ? kv('位置', `${esc(r.location.file)}:${r.location.line ?? '—'}`, 'mono') : ''}</div></details>
      ${evi ? `<details class="insp-details"><summary>结构化证据</summary>${evi}</details>` : ''}
      <div class="insp-actions"><button class="btn btn-sm" id="ia-focus-test"><svg class="ic"><use href="#i-target"/></svg>定位到画布</button></div>
      <div class="insp-note">判定由后端确定性逻辑给出，前端仅展示。</div></div>`;
  }
  if (t) {
    const isPos = t.assert === 'position_unchanged';
    const isVal = t.assert === 'component_value_equals';
    html += `<div class="insp-sec"><div class="insp-title"><svg class="ic"><use href="#i-edit"/></svg>断言参数编辑<span class="tag mono">${esc(t.id)}</span></div>
      <div class="test-form">
        <label>名称<input id="tf-name" value="${esc(t.name || '')}"></label>
        <label>断言类型（只读）<input value="${esc(t.assert)}" readonly></label>
        ${t.target?.designator ? `<label>目标位号（只读）<input value="${esc(t.target.designator)}" readonly></label>` : ''}
        ${isPos ? `<label>位置容差 tolerance_mm<input id="tf-tol" type="number" step="0.01" min="0" value="${t.tolerance_mm ?? 0.05}"></label>` : ''}
        ${isVal ? `<label>期望标称值 expected_value<input id="tf-val" value="${esc(t.expected_value ?? '')}"></label>` : ''}
      </div>
      <div class="insp-actions">
        <button class="btn btn-sm btn-primary" id="ia-apply-test">应用修改</button>
        <button class="btn btn-sm btn-danger" id="ia-del-test"><svg class="ic"><use href="#i-trash"/></svg>删除断言</button>
      </div></div>`;
  }
  return html;
}

function diffExpandLabel(e, open, count) {
  return `${open ? '折叠' : '展开'} ${e.designator}${e.scopeLabel ? '（' + e.scopeLabel + '）' : ''} 的 ${count} 条关联焊盘变化`;
}
function inspDiff() {
  if (!(S.mode === 'compare' || S.mode === 'verify') || !S.state?.diff) return '';
  const sd = S.state.diff.semantic_diff || {};
  const entries = S.diffEntries;
  // 原生 button：Tab 聚焦、Enter/Space 激活；aria-pressed 与选中状态同步。
  const rowHtml = (e, i) => {
    const col = e.type === 'added' ? 'st-PASS' : e.type === 'deleted' ? 'st-FAIL' : e.unexpected ? 'st-warning' : 'st-info';
    const tag = e.type === 'added' ? '新增' : e.type === 'deleted' ? '删除' : e.unexpected ? '非预期' : '变更';
    const fields = Object.keys(e.fields).map(f => `${f}: ${fx(e.fields[f].before)}→${fx(e.fields[f].after)}`).join(' · ');
    const delta = e.disp ? ` · Δ${e.disp.toFixed(3)}mm` : '';
    const active = S.selDiff === e;
    const scopeTag = e.scopeLabel
      ? `<span class="diff-scope mono" title="作用域 ${esc(e.scopeToken || e.scopeLabel)}">${esc(e.scopeLabel)}</span>` : '';
    const aria = `${tag}差异：${e.designator}${e.scopeLabel ? '，作用域 ' + e.scopeLabel : ''}，${fields || e.category}${delta}；${e.mappingSuppressed ? '仅选择语义行，不跨板定位' : '选择并定位到画布'}`;
    return `<button type="button" class="row diff-row${active ? ' active' : ''}" data-diff="${i}" data-diff-key="${esc(e.key)}" aria-pressed="${active}" aria-label="${esc(aria)}">
      <span class="st ${col}"><svg class="ic" aria-hidden="true"><use href="#${e.type === 'added' ? 'i-plus' : e.type === 'deleted' ? 'i-trash' : 'i-edit'}"/></svg>${tag}</span>
      <span class="desig" title="${esc(diffRawId(e))}">${esc(e.designator)}</span>
      ${scopeTag}
      <span class="main-txt sub" title="${esc(fields)}">${esc(fields || e.category)}${delta}</span></button>`;
  };
  // 父子归组：连接器/器件变化 → 同作用域的关联焊盘变化归到父对象下。
  // 优先用焊盘原始 id 前缀（<component_id>:<pad>）关联父器件，再用作用域消歧；
  // 多板同 id 时只归到同一 scope 的父行，绝不跨板/跨页合并。
  const compIdxByRaw = new Map();
  const compIdxByDesig = new Map();
  entries.forEach((e, i) => {
    if (e.kind !== 'component') return;
    const raw = diffRawId(e);
    if (!compIdxByRaw.has(raw)) compIdxByRaw.set(raw, []);
    compIdxByRaw.get(raw).push(i);
    if (!compIdxByDesig.has(e.designator)) compIdxByDesig.set(e.designator, []);
    compIdxByDesig.get(e.designator).push(i);
  });
  const scopedParent = (c, p) => {
    if (c.scopeToken && p.scopeToken) return c.scopeToken === p.scopeToken;
    return !S.diffMultiScope;
  };
  const childPads = new Map(); const usedPad = new Set();
  entries.forEach((e, i) => {
    if (e.kind !== 'pad') return;
    const raw = diffRawId(e);
    const sep = raw.lastIndexOf(':');
    const parentRaw = sep > 0 ? raw.slice(0, sep) : '';
    let candidates = compIdxByRaw.get(parentRaw) || [];
    if (!candidates.length) candidates = compIdxByDesig.get(e.designator) || [];
    const matches = candidates.filter(ci => scopedParent(entries[ci], e));
    if (matches.length !== 1) return;
    const ci = matches[0];
    if (!childPads.has(ci)) childPads.set(ci, []);
    childPads.get(ci).push(i); usedPad.add(i);
  });
  let rows = '';
  entries.forEach((e, i) => {
    if (usedPad.has(i)) return;
    if (e.kind === 'component' && childPads.has(i)) {
      const kids = childPads.get(i);
      const open = S.diffOpen.has(e.key);
      const boxId = `diff-children-${i}`;
      rows += `<div class="diff-group" data-diff-group="${i}">
        <div class="diff-group-head">
          <button type="button" class="diff-expand" data-diff-toggle="${i}" aria-expanded="${open}" aria-controls="${boxId}" aria-label="${esc(diffExpandLabel(e, open, kids.length))}"><span class="diff-expand-glyph" aria-hidden="true">${open ? '▾' : '▸'}</span></button>
          ${rowHtml(e, i)}
        </div>
        <div class="grp-children" id="${boxId}"${open ? '' : ' hidden'}>${kids.map(k => rowHtml(entries[k], k)).join('')}</div>
      </div>`;
    } else {
      rows += rowHtml(e, i);
    }
  });
  const groupNote = childPads.size ? `（${childPads.size} 个父对象归组 ${[...childPads.values()].reduce((a, b) => a + b.length, 0)} 条关联变化）` : '';
  const footerNote = S.diffMultiScope
    ? '多板/多作用域差异已按 semantic_key 分行并标注作用域；画布坐标映射已停用，不绘制跨板幽灵或箭头。'
    : (entries.some(e => e.mappingSuppressed)
      ? '部分非 PCB 作用域行仅展示语义值，不映射画布坐标；其余行可用 Enter/Space 选择并定位。'
      : 'Tab 聚焦差异项，Enter/Space 选择并联动前后画布：幽灵轮廓 = 原始位置，箭头 = 位移方向。');
  return `<div class="insp-sec diff-sec"><div class="insp-title"><svg class="ic" aria-hidden="true"><use href="#i-overlay"/></svg>语义差异<span class="tag mono">${entries.length} 项</span></div>
    <div class="insp-note" style="margin-top:0">${esc(groupNote)}</div>
    ${rows || '<div class="empty-note">前后语义一致，无差异</div>'}
    <div class="kv" style="margin-top:7px">${kv('网络拓扑一致', sd.net_topology_equal ? '是' : '否', 'mono')}
    ${kv('非预期变更', (sd.unexpected_changes || []).length, 'mono')}</div>
    <div class="insp-note">${esc(footerNote)}</div></div>`;
}

const VERDICT_TXT = {
  PASS: '验证通过', PASS_WITH_REMAINING: '有进展 · 仍有剩余', FAIL: '验证失败', INCONCLUSIVE: '证据不足 · 无法判定',
};
const REASON_TXT = {
  unexpected_changes: '存在非预期语义变更', no_op: '未检测到任何修复动作', remaining_findings: '仍有剩余问题',
  target_not_satisfied: '修复目标未满足', no_progress: '问题数量无改善', scope_missing_targets: '范围内目标缺失',
  coverage_regression: '覆盖率回退', context_mismatch: '验证上下文不一致',
};
/* 设计测试 reason 的准确中文展示（含 v2 基线信任/迁移语义）。原始 reason 仍保留于机器字段。 */
const TEST_REASON_ZH = {
  baseline_full_anchor_required: '规格未独立绑定基线完整摘要（full_sha256），新增采购身份无法抗替换',
  baseline_migration_required: '旧基线证据不足，需按新版重建基线后再锁定采购身份',
  full_binding_sha256_mismatch: '外部完整锚（full_sha256）与基线完整摘要不匹配',
  baseline_integrity_blocked: '基线完整性/绑定校验失败，验收已阻断',
  device_binding_residue: '器件库绑定仍残留旧采购身份（需重链接器件库或同步绑定）',
  board_association_unknown: '板级关联不明对象未参与比较',
  procurement_identity_inconsistent: '采购身份跨文档不一致',
  procurement_identity_missing: '采购身份缺失，需补充核实',
  sch_pcb_value_inconsistent: '原理图与 PCB 标称值不一致',
  sch_pcb_value_unverified: '标称值无法核实（缺失/身份歧义）',
};
const MIGRATION_REASONS = new Set(['baseline_full_anchor_required', 'baseline_migration_required']);
function testReasonHtml(r) {
  const zh = TEST_REASON_ZH[r.reason];
  if (!zh) return '';
  const mig = MIGRATION_REASONS.has(r.reason);
  const style = mig ? ' style="border-left:3px solid #d29922;background:#1c1810"' : '';
  return `<div class="insp-note"${style}>${mig ? '⚠ 迁移未决：' : ''}${esc(zh)}<span class="mono" style="opacity:.7"> · ${esc(r.reason)}</span></div>`;
}
function inspVerdict() {
  if (S.mode !== 'verify' || !S.state?.diff?.verified_fix) return '';
  const vf = S.state.diff.verified_fix;
  const v = vf.verdict || 'INCONCLUSIVE';
  const icon = v === 'PASS' ? 'i-check' : v === 'FAIL' ? 'i-x' : v === 'PASS_WITH_REMAINING' ? 'i-alert' : 'i-help';
  const pr = vf.progress || {};
  const total = Math.max((pr.resolved || 0) + (pr.remaining || 0) + (pr.new || 0), 1);
  const pct = n => ((n || 0) / total * 100).toFixed(1) + '%';
  const list = (arr, label, st) => (arr || []).length ? `<details style="margin-top:6px"><summary class="insp-title" style="cursor:pointer;margin:0">${label} (${arr.length})</summary>` +
    arr.map(f => `<button type="button" class="issue-row" data-issue-loc="${esc(JSON.stringify(f.location || {}))}">${statusIcon(f.severity || st)}<span class="i-msg">${esc(f.message || f.rule_name || f.rule_id)}</span><span class="i-loc">${esc(f.location?.file || '')}:${esc(f.location?.line ?? '')}</span></button>`).join('') + '</details>' : '';
  return `<div class="insp-sec">
    <div class="verdict-card v-${esc(v)}">
      <div class="vd-head"><svg class="ic"><use href="#${icon}"/></svg>${esc(VERDICT_TXT[v] || v)}<span class="mono" style="margin-left:auto;font-size:11px">${esc(v)}</span></div>
      <div class="vd-sub">${esc(REASON_TXT[vf.verdict_reason] || vf.verdict_reason || '')} · 模式 ${esc(vf.mode || '—')} · 完整度 ${esc(vf.completeness || '—')}</div>
      <div class="progress-track">
        <div class="seg-ok" style="width:${pct(pr.resolved)}" title="已解决 ${pr.resolved || 0}"></div>
        <div class="seg-rem" style="width:${pct(pr.remaining)}" title="剩余 ${pr.remaining || 0}"></div>
        <div class="seg-new" style="width:${pct(pr.new)}" title="新增 ${pr.new || 0}"></div>
      </div>
      <div class="vd-sub mono">解决 ${pr.resolved ?? 0} · 剩余 ${pr.remaining ?? 0} · 新增 ${pr.new ?? 0}（前 ${pr.before_total ?? '—'} → 后 ${pr.after_total ?? '—'}）</div>
    </div>
    <div class="vd-flags">
      <div class="vd-flag"><b>no_op</b><span>${vf.no_op ? 'true — 前后语义一致，未检测到任何修复动作' : 'false — 检测到语义变更（发生了修改）'}</span></div>
      <div class="vd-flag"><b>fix_performed</b><span>${vf.fix_performed ? 'true — 判定已执行修复动作' : 'false — 判定未执行有效修复'}</span></div>
      <div class="vd-flag"><b>target_satisfied</b><span>${vf.scope_analysis?.target_satisfied ? 'true — 指定修复目标已满足' : 'false — 指定修复目标未满足或未指定目标'}</span></div>
    </div>
    ${list(vf.resolved, '已解决', 'info')}
    ${list(vf.remaining, '剩余问题', 'warning')}
    ${list(vf.new, '新增问题', 'error')}
    <div class="insp-note">四态判定来自后端 verify_fix；前端不自行推导 PASS/FAIL。</div></div>`;
}

function inspCoverage() {
  if (S.mode !== 'inspect' || !S.state?.coverage) return '';
  const cov = S.state.coverage;
  const rules = Object.entries(cov.rules || {});
  const executed = rules.filter(([, r]) => r.status === 'executed').length;
  const ps = S.before?.parse_stats || {};
  // 体检结论来自真实 findings（rc3-win2 P0-1），与「规则执行数」严格区分
  const insp = S.state?.meta?.mode === 'compare' ? S.state?.inspection_after : S.state?.inspection;
  const sm = insp?.summary || {};
  const concl = sm.passed ? 'PASS' : 'FAIL';
  const RSTAT = { executed: ['已执行', '#8b949e'], disabled: ['禁用', '#f0883e'], na: ['不适用', '#8b949e'], skipped: ['跳过', '#8b949e'] };
  const rbadge = (st) => { const m = RSTAT[st] || [st || '—', '#8b949e']; return `<span class="rv-badge" style="color:${m[1]};border-color:${m[1]}">${esc(m[0])}</span>`; };
  return `<div class="insp-sec"><div class="insp-title"><svg class="ic"><use href="#i-shield"/></svg>解析覆盖与规则</div>
    <div class="kv">
      ${kv('覆盖状态', statusIcon(cov.coverage_status === 'FULL' ? 'PASS' : cov.coverage_status === 'PARTIAL' ? 'warning' : 'FAIL') + ' ' + esc(cov.coverage_status))}
      ${kv('文档解析', `${cov.documents_parsed}/${cov.documents_discovered}`, 'mono')}
      ${kv('记录识别', `${cov.records_recognized}/${cov.records_encountered}`, 'mono')}
      ${kv('规则执行', `${executed}/${rules.length}`, 'mono')}
      ${kv('体检结论', statusIcon(concl) + `（error ${sm.error ?? 0} / warning ${sm.warning ?? 0} / info ${sm.info ?? 0}）`)}
      ${kv('解析警告', ps.parse_warnings_count ?? 0, 'mono')}
      ${kv('降级对象', ps.skipped_objects?.length ?? 0, 'mono')}
      ${kv('板关联未知', (S.before?.board_association?.unknown || []).length, 'mono')}
    </div>
    <div class="insp-note">规则明细（真实执行状态；「已执行」≠体检通过，禁用项不计为通过，结论见问题列表）：</div>
    ${rules.slice(0, 14).map(([k, r]) => `<div class="row" style="cursor:default"><span class="desig">${esc(r.rule_id || '')}</span><span class="main-txt sub">${esc(k)}</span>${rbadge(r.status)}</div>`).join('')}
  </div>`;
}

function renderInspector() {
  $('inspector').innerHTML = inspVerdict() + inspObject() + inspTest() + inspDiff() + inspCoverage();
  const bind = (id, fn) => { const el = $(id); if (el) el.addEventListener('click', fn); };
  const selComp = S.selection[0]?.kind === 'component' ? findObj('component', S.selection[0].id)?.ci.comp : null;
  if (selComp) {
    bind('ia-lock-pos', () => addLocks([selComp.designator], ['position']));
    bind('ia-lock-fp', () => addLocks([selComp.designator], ['footprint']));
    bind('ia-lock-del', () => addLocks([selComp.designator], ['no_delete']));
    bind('ia-impact', async () => {
      const box = $('impact-box'); if (!box) return;
      box.innerHTML = '<div class="insp-note">影响分析中…</div>';
      try {
        const r = await api(`/api/impact?designator=${encodeURIComponent(selComp.designator)}`);
        const im = r.impact;
        if (!im || !im.found) { box.innerHTML = '<div class="insp-note">无影响数据</div>'; return; }
        const nets = (im.nets || []).map(n => `<div class="row"><span class="desig">${esc(n.net)}</span><span class="main-txt sub">${n.pad_count}盘·${n.track_count}线·${n.via_count}孔 → ${esc(n.connected_components.join(', ') || '—')}</span></div>`).join('');
        box.innerHTML = `<div class="insp-title" style="margin-top:10px"><svg class="ic"><use href="#i-net"/></svg>修改影响范围<span class="tag mono">${im.affected_nets.length} 网 / ${im.affected_components.length} 器件</span></div>
          <div class="kv">${kv('影响器件', esc(im.affected_components.join(', ') || '—'), 'mono')}</div>${nets}
          <div class="insp-note">${esc(im.semantics)}</div>`;
        log(`影响分析 ${selComp.designator}: ${im.affected_nets.length} 网 / ${im.affected_components.length} 器件`, 'ok');
      } catch (e) { box.innerHTML = '<div class="insp-note">影响分析失败: ' + esc(errorText(e)) + '</div>'; }
    });
    bind('ia-review', async () => {
      const box = $('review-box'); if (!box) return;
      box.innerHTML = '<div class="insp-note">跨文档对照中…</div>';
      try {
        const r = await api(`/api/review?designator=${encodeURIComponent(selComp.designator)}`);
        if (!r.found) { box.innerHTML = '<div class="insp-note">无对照数据（' + esc(r.reason || '') + '）</div>'; return; }
        const ST = { consistent: ['一致', '#2dd4bf'], confirmed_inconsistent: ['已确认不一致', '#f85149'], missing: ['缺失', '#8b949e'], unverified: ['待核实', '#f0883e'], not_applicable: ['不适用', '#8b949e'] };
        const badge = s => { const m = ST[s] || [s, '#8b949e']; return `<span class="rv-badge" style="color:${m[1]};border-color:${m[1]}">${m[0]}</span>`; };
        const c = r.consistency, bom = r.bom || {};
        const row = (label, sch, pcb, bm, st, loc) => `<tr${st === 'confirmed_inconsistent' ? ' class="rv-bad" data-review-loc="' + esc(JSON.stringify(loc || {})) + '"' : ''}>
          <td>${esc(label)}</td><td class="mono">${esc(sch ?? '—')}</td><td class="mono">${esc(pcb ?? '—')}</td><td class="mono">${esc(bm ?? '—')}</td><td>${badge(st)}</td></tr>`;
        box.innerHTML = `<div class="insp-title" style="margin-top:10px"><svg class="ic"><use href="#i-doc"/></svg>跨文档对照<span class="tag mono">${esc(r.designator)}</span></div>
          <table class="rv-table"><tr><th>属性</th><th>原理图</th><th>PCB</th><th>BOM</th><th>状态</th></tr>
          ${row('阻值', r.schematic.value, r.pcb.value, bom.value, c.value.status, { file: r.pcb.file, line: r.pcb.line })}
          ${row('封装', r.schematic.footprint_uuid, r.pcb.footprint_uuid, bom.footprint_uuid, c.footprint.status)}
          ${row('供应商编号', r.schematic.supplier_part, r.pcb.supplier_part, bom.lcsc_part, c.supplier_part.status)}
          ${row('制造商型号', r.schematic.manufacturer_part, r.pcb.manufacturer_part, bom.manufacturer_part, c.manufacturer_part.status)}
          </table>
          ${r.procurement_risk ? '<div class="insp-note" style="color:#f0883e">⚠ 采购一致性待核实：属性值已变但供应商编号/制造商型号未变（需可靠物料规格来源）。</div>' : ''}
          ${r.procurement_change_risk ? '<div class="insp-note" style="color:#f0883e">⚠ 基线→当前物料变更风险：标称值相对基线改变但采购身份未同步（待核实）。</div>' : ''}
          ${r.material_spec ? (() => {
            const ms = r.material_spec;
            const col = ms.overall === 'pass' ? '#2dd4bf' : ms.overall === 'fail' ? '#f85149' : '#f0883e';
            const lab = ms.overall === 'pass' ? '权威物料一致' : ms.overall === 'fail' ? '权威物料不一致' : '物料待核实';
            return `<div class="insp-title" style="margin-top:10px"><svg class="ic"><use href="#i-shield"/></svg>权威物料规格<span class="rv-badge" style="color:${col};border-color:${col}">${lab}</span></div>
              <div class="kv">${kv('供应商↔型号对应', esc(ms.correspondence), 'mono')}${kv('物料值vs设计', esc(ms.value_match), 'mono')}
              ${kv('官方型号', esc(ms.trusted_manufacturer_part || '—'), 'mono')}${kv('官方标称值', esc(ms.trusted_value || '—'), 'mono')}
              ${kv('原因', esc(ms.reason), 'mono')}${ms.source_url ? kv('来源', `<a href="${esc(ms.source_url)}" target="_blank" rel="noopener" style="color:#58a6ff">${esc(ms.source_url)}</a>`) : ''}
              ${kv('快照哈希', esc((ms.snapshot_sha256 || '').slice(0, 16) + '…'), 'mono')}</div>`;
          })() : ''}
          <div class="insp-note">${esc(r.semantics)}</div>`;
        box.querySelectorAll('[data-review-loc]').forEach(el => el.addEventListener('click', () => {
          try { const loc = JSON.parse(el.dataset.reviewLoc); if (loc.file) log(`定位证据记录 ${loc.file}:${loc.line ?? '—'}`, 'info'); } catch { /* */ }
        }));
        log(`跨文档对照 ${selComp.designator}: 阻值${c.value.status}`, c.value.status === 'confirmed_inconsistent' ? 'error' : 'ok');
      } catch (e) { box.innerHTML = '<div class="insp-note">跨文档对照失败: ' + esc(errorText(e)) + '</div>'; }
    });
  }
  bind('ia-lock-sel', () => {
    const ds = S.selection.map(s => findObj('component', s.id)?.ci.comp.designator).filter(Boolean);
    if (ds.length) addLocks(ds, ['position']);
  });
  bind('ia-goto-comp', () => {
    const p = findObj('pad', S.selection[0]?.id)?.pad;
    if (p && p.component_id) setSelection([{ kind: 'component', id: p.component_id }], true);
  });
  bind('ia-focus-test', () => S.selTest && selectTest(S.selTest.id, true));
  bind('ia-apply-test', () => {
    const t = S.spec?.tests?.[S.selSpecIdx];
    if (!t) return;
    t.name = $('tf-name').value;
    if ($('tf-tol')) t.tolerance_mm = Math.max(0, Number($('tf-tol').value) || 0);
    if ($('tf-val')) t.expected_value = $('tf-val').value;
    renderSpecList(); invalidateResultsForSpecChange(); toast(`断言 ${t.id} 已修改（未保存，结果已失效）`);
  });
  bind('ia-del-test', () => {
    if (S.selSpecIdx == null) return;
    const t = S.spec.tests.splice(S.selSpecIdx, 1)[0];
    S.selSpecIdx = null;
    renderSpecList(); invalidateResultsForSpecChange(); toast(`已删除断言 ${t?.id}（未保存，结果已失效）`, 'warn');
  });
  document.querySelectorAll('[data-reltest]').forEach(el => el.addEventListener('click', () => selectTest(el.dataset.reltest, true)));
  document.querySelectorAll('#inspector [data-diff-toggle]').forEach(el => el.addEventListener('click', (ev) => {
    ev.stopPropagation();
    const i = Number(el.dataset.diffToggle);
    const e = S.diffEntries[i];
    const box = document.getElementById(el.getAttribute('aria-controls') || '');
    if (!e || !box) return;
    const open = !S.diffOpen.has(e.key);
    if (open) S.diffOpen.add(e.key); else S.diffOpen.delete(e.key);
    box.hidden = !open;
    el.setAttribute('aria-expanded', String(open));
    el.setAttribute('aria-label', diffExpandLabel(e, open, box.querySelectorAll('[data-diff]').length));
    const glyph = el.querySelector('.diff-expand-glyph');
    if (glyph) glyph.textContent = open ? '▾' : '▸';
    // 就地更新，不重建 DOM：键盘焦点留在展开/折叠按钮上，可继续 Tab 进入子行。
  }));
  document.querySelectorAll('#inspector [data-diff]').forEach(el => el.addEventListener('click', () => {
    const i = Number(el.dataset.diff);
    const e = S.diffEntries[i];
    if (!e) return;
    S.selDiff = e;
    const scoped = S.diffMultiScope || e.mappingSuppressed;
    if (scoped) {
      // raw object_id 在多板载荷中不唯一：不选中可能属于另一块板的对象。
      S.selection = [];
    } else if (e.kind === 'component' || e.kind === 'pad') {
      S.selection = [{ kind: e.kind, id: e.object_id }];
    }
    opts.selectionIds = selectionIds();
    computeOverlays();
    const p = scoped ? null : (e.to || e.from);
    if (p) focusWorld(p[0], p[1], 6);
    renderInspector();
    // renderInspector 重建了行 DOM：把焦点归还到同一个语义条目，保证可连续键盘操作。
    const next = document.querySelector(`#inspector [data-diff="${i}"]`);
    if (next) next.focus({ preventScroll: true });
    drawAll();
    log(`${scoped ? '差异选择（仅语义）' : '差异定位'}: ${e.designator}${e.scopeLabel ? ' · ' + e.scopeLabel : ''} ${e.type}${e.disp ? ` Δ${e.disp.toFixed(3)}mm` : ''}`);
  }));
  document.querySelectorAll('#inspector [data-issue-loc]').forEach(el => el.addEventListener('click', () => {
    try {
      const loc = JSON.parse(el.dataset.issueLoc);
      if (typeof loc.x_mm === 'number') { focusWorld(loc.x_mm, loc.y_mm, 5); drawAll(); }
    } catch { /* 无坐标 */ }
  }));
}

/* ── 底部面板 ── */
function collectIssues() {
  const items = [];
  const vf = S.state?.diff?.verified_fix;
  if (vf) {
    for (const f of vf.new || []) items.push({ cat: '修改影响', sev: f.severity || 'error', rule_id: f.rule_id, rule_name: f.rule_name, msg: `[新增] ${f.message || f.rule_name}`, loc: f.location });
    for (const f of vf.remaining || []) items.push({ cat: '体检告警', sev: f.severity || 'warning', rule_id: f.rule_id, rule_name: f.rule_name, msg: `[剩余] ${f.message || f.rule_name}`, loc: f.location });
  }
  // 单工程体检真实 findings（rc3-win2 P0-1）：与同配置 CLI run_rules 一致；
  // 双版本模式用上方 diff（新增/剩余，已标注来源），避免重复计数。
  if (S.state?.meta?.mode !== 'compare') {
    for (const f of S.state?.inspection?.findings || []) {
      items.push({ cat: f.severity === 'error' ? '体检错误' : '体检告警', sev: f.severity || 'warning',
                   rule_id: f.rule_id, rule_name: f.rule_name, msg: f.message, loc: f.location });
    }
  }
  for (const r of S.results?.results || []) {
    if (r.status === 'FAIL' || r.status === 'ERROR' || r.status === 'INCONCLUSIVE') {
      items.push({ cat: '设计测试', sev: r.status === 'INCONCLUSIVE' ? 'warning' : 'error', msg: `[${r.id}] ${r.name}: ${r.reason || r.status}`, loc: r.location, test: r.id });
    }
  }
  for (const w of S.before?.parse_warnings || []) items.push({ cat: '解析警告', sev: 'warning', msg: `${w.message || JSON.stringify(w)}`, loc: w });
  return items;
}
const ISSUE_CAT_CLASS = Object.freeze({
  '修改影响': 'cat-修改影响', '体检告警': 'cat-体检告警', '体检错误': 'cat-体检告警',
  '设计测试': 'cat-设计测试', '解析警告': 'cat-解析警告',
});
function issueCatClass(cat) {
  return Object.prototype.hasOwnProperty.call(ISSUE_CAT_CLASS, cat) ? ISSUE_CAT_CLASS[cat] : 'cat-other';
}
function issueRow(it, i) {
  const locLine = it.loc?.line ? ':' + esc(it.loc.line) : '';
  return `<button type="button" class="issue-row" data-issue="${i}">${statusIcon(it.sev)}
    <span class="i-cat ${issueCatClass(it.cat)}">${esc(it.cat)}</span>
    <span class="i-msg">${esc(it.msg)}</span>
    <span class="i-loc">${esc(it.loc?.file || '')}${locLine}${typeof it.loc?.x_mm === 'number' ? ` @(${fx(it.loc.x_mm, 2)}, ${fx(it.loc.y_mm, 2)})` : ''}</span></button>`;
}
function renderIssues() {
  const items = collectIssues();
  $('issue-count').textContent = String(items.length);
  const cats = {};
  for (const it of items) cats[it.cat] = (cats[it.cat] || 0) + 1;
  const summary = Object.entries(cats).map(([c, n]) => `<span class="cat-sum">${esc(c)} <b>${n}</b></span>`).join('');
  // 规则级聚合：同 rule_id 同类问题归组（如 380 孔环），展开看逐条对象（评审 M3.2）
  const groups = new Map();
  items.forEach((it, i) => {
    const key = it.rule_id ? (it.cat + '|' + it.rule_id) : ('single|' + i);
    if (!groups.has(key)) groups.set(key, { it, indices: [] });
    groups.get(key).indices.push(i);
  });
  let body = '';
  for (const g of groups.values()) {
    if (g.indices.length > 1 && g.it.rule_id) {
      const children = g.indices.map(i => issueRow(items[i], i)).join('');
      body += `<details class="issue-group"><summary>${statusIcon(g.it.sev)}<span class="i-cat ${issueCatClass(g.it.cat)}">${esc(g.it.cat)}</span><span class="i-msg"><b>${esc(g.it.rule_id)}</b> ${esc(g.it.rule_name || '')}<span class="grp-count">×${g.indices.length}</span></span></summary><div class="grp-children">${children}</div></details>`;
    } else {
      body += issueRow(g.it, g.indices[0]);
    }
  }
  $('issues-list').innerHTML = items.length ?
    `<div class="issues-summary">口径分类：${summary}<span class="cat-note">同类规则已归组，点击展开逐条定位</span></div>` + body
    : '<div class="empty-note">当前无问题记录（运行测试或切换对比模式后刷新）</div>';
  $('issues-list').querySelectorAll('[data-issue]').forEach(el => el.addEventListener('click', () => {
    const it = items[Number(el.dataset.issue)];
    if (it.test) { selectTest(it.test, true); return; }
    if (typeof it.loc?.x_mm === 'number') {
      (opts.overlays.marks ||= []).push({ x: it.loc.x_mm, y: it.loc.y_mm, color: '#f5a623', label: '问题位置' });
      focusWorld(it.loc.x_mm, it.loc.y_mm, 5); drawAll();
    }
  }));
}
function renderLog() {
  $('log-list').innerHTML = S.logs.map(l =>
    `<div class="log-row"><span class="log-time">${esc(l.ts)}</span><span class="log-${['info', 'ok', 'warn', 'error'].includes(l.level) ? l.level : 'info'}">${esc(l.msg)}</span></div>`).join('');
}
function renderStats() {
  const c = S.results?.counts;
  const cov = S.state?.coverage;
  const ps = S.before?.parse_stats || {};
  const as = S.results?.after_summary;
  const card = (title, num, cls = '') => `<div class="stat-card"><div class="sc-title">${title}</div><div class="sc-num ${cls}">${num}</div></div>`;
  let html = '';
  if (c) {
    html += card('总测试', c.total) + card('通过', c.pass, 'st-PASS') + card('失败', c.fail, 'st-FAIL') +
      card('未决', c.inconclusive, 'st-INCONCLUSIVE') + card('错误/跳过', `${c.error}/${c.skip}`);
  } else {
    html += card('总测试', '—');
  }
  html += card('覆盖状态', cov?.coverage_status || '—', cov?.coverage_status === 'FULL' ? 'st-PASS' : 'st-warning');
  html += card('文档解析', `${ps.documents_parsed ?? '—'}/${ps.documents_discovered ?? '—'}`);
  if (as?.by_rule) {
    html += `<div class="stat-card"><div class="sc-title">当前发现（按规则）</div><div class="stat-chips">` +
      Object.entries(as.by_rule).map(([k, n]) => `<span class="stat-chip">${esc(k)}: ${n}</span>`).join('') + '</div></div>';
  }
  $('stats-box').innerHTML = html;
}

/* ── 状态栏 / 徽标 ── */
function updateStatusbar() {
  const pct = view.fitScale ? Math.round(view.scale / view.fitScale * 100) : 100;
  $('sb-zoom').textContent = `缩放 ${pct}% · ${view.scale.toFixed(1)}px/mm`;
  const board = S.state?.meta?.boards?.find(b => b.uuid === S.boardUuid);
  $('sb-board').textContent = `板卡 ${board?.title || '—'}`;
  $('sb-layers').textContent = `图层 ${S.visibleLayers.size}/${S.allLayers.length}`;
  const ps = S.before?.parse_stats || {};
  $('sb-parse').textContent = `解析 ${ps.documents_parsed ?? '—'}/${ps.documents_discovered ?? '—'} · 警告 ${ps.parse_warnings_count ?? 0}`;
  const sel = S.selection[0];
  $('sb-sel').textContent = S.selection.length > 1 ? `已框选 ${S.selection.length} 个器件`
    : sel ? `选中 ${sel.kind} ${findObj(sel.kind, sel.id)?.ci?.comp.designator || sel.id}` : '未选中对象';
}
function updateBadges() {
  const cov = S.state?.coverage?.coverage_status;
  const cb = $('coverage-badge');
  cb.textContent = `覆盖 ${cov || '—'}`;
  cb.className = 'badge ' + (cov === 'FULL' ? 'ok' : cov === 'PARTIAL' ? 'warn' : cov === 'MINIMAL' ? 'bad' : '');
  const rb = $('run-badge');
  const st = S.results?.overall_status;
  if (st) {
    rb.innerHTML = statusIcon(st);
    rb.className = 'badge ' + (st === 'PASS' ? 'ok' : st === 'FAIL' || st === 'ERROR' ? 'bad' : 'spec');
  } else { rb.textContent = '未运行'; rb.className = 'badge'; }
}

/* ── 规格操作 ── */
function ensureSpec() {
  if (!S.spec) {
    S.spec = { schema_version: '1.0', project: S.state?.meta?.project_name || '', tests: [] };
    const bl = S.state?.baseline;
    if (bl?.semantic_sha256) S.spec.baseline = { file: 'baseline.json', sha256: bl.semantic_sha256 };
  }
  return S.spec;
}
async function addLocks(designators, locks) {
  try {
    const gen = await api('/api/spec/generate', { designators, locks });
    if (!gen?.tests) { toast('生成失败：后端未返回候选断言', 'error'); return; }
    const hadSpec = !!S.spec;   // 新建 vs 已有：已有受信任规格的外部锚不得被当前基线重写
    const spec = ensureSpec();
    // 新建规格：采纳后端对当前基线的权威绑定（v2 基线含完整锚 full_sha256，抗合法基线替换）。
    // 已有规格（载入或已创建）：绝不改动其 baseline 绑定——保外部锚、旧规格不静默升级为信任错误基线。
    if (!hadSpec && gen.baseline) spec.baseline = clone(gen.baseline);
    const has = t => spec.tests.some(x => x.assert === t.assert &&
      (x.target?.designator || '') === (t.target?.designator || ''));
    let next = 1;
    const freeId = () => { while (spec.tests.some(t => t.id === `T${String(next).padStart(3, '0')}`)) next++; return `T${String(next).padStart(3, '0')}`; };
    let added = 0;
    for (const t of gen.tests) {
      if (has(t)) continue;
      // 全局断言（no_new_findings / no_unexpected_deletions）也去重
      if (!t.target && spec.tests.some(x => x.assert === t.assert)) continue;
      spec.tests.push({ ...t, id: freeId() });
      added++;
    }
    S.specDirty = true;
    renderSpecList(); renderInspector();
    const lockName = { position: '锁定位置', footprint: '保持封装', no_delete: '不得删除' }[locks[0]] || locks.join('+');
    if (added) invalidateResultsForSpecChange();
    toast(added ? `${designators.join(', ')}：已加入 ${added} 条「${lockName}」断言（未保存）` : '断言已存在，未重复添加', added ? 'ok' : 'warn');
    log(`规格生成: ${designators.join(',')} locks=${locks.join(',')} → 新增 ${added} 条`, 'ok');
  } catch (e) { toast('生成断言失败: ' + errorText(e), 'error'); }
}
async function generateAll() {
  const sc = S.scenes.before || S.scenes.after;
  const ds = [...(sc?.compItemById.values() || [])].map(ci => ci.comp.designator);
  if (!ds.length) { toast('工程无器件', 'warn'); return; }
  await addLocks(ds, ['position', 'footprint', 'no_delete']);
}
async function validateSpec(spec, silentOk = false) {
  try {
    const r = await api('/api/spec/validate', { spec });
    if (r.ok === true) { if (!silentOk) toast('规格校验通过'); return true; }
    const errs = Array.isArray(r.errors) && r.errors.length ? r.errors : ['未知校验错误'];
    showSpecErrors(errs);
    if (!silentOk) toast('规格校验未通过: ' + errs.join('; '), 'error');
    return false;
  } catch (e) {
    const msg = '规格校验失败: ' + errorText(e);
    showSpecErrors([msg]);
    toast(msg, 'error');
    return false;
  }
}
function showSpecErrors(errors, ok = false) {
  const box = $('spec-json-errors');
  box.hidden = false;
  box.className = 'err-box' + (ok ? ' ok-box' : '');
  const list = Array.isArray(errors) ? errors : [errors];
  box.innerHTML = ok ? '✓ 校验通过' : list.map(e => `<div>✗ ${esc(errorText(e, '未知校验错误'))}</div>`).join('');
}
async function saveSpec() {
  const spec = ensureSpec();
  try {
    const r = await api('/api/spec/save', { spec });
    if (r.ok === true) {
      S.specDirty = false; renderSpecList();
      // 规格已变更：前端旧结果不得再标作当前结论（rc3-win2 P0-2，与服务端失效一致）
      S.results = null; if (S.state) S.state.results = null;
      updateBadges(); renderResultList(); renderIssues(); renderStats(); renderInspector();
      toast(`规格已保存: ${r.path}（结果已失效，请重新运行）`); log(`规格保存 → ${r.path}，旧结果已失效`, 'ok');
    } else if (r.error === 'no_spec_path') {
      toast('启动时未指定 --spec，无法保存到服务端；请用 JSON 弹窗下载', 'warn', 5200);
    } else {
      const errs = Array.isArray(r.spec_errors) && r.spec_errors.length ? r.spec_errors : [r.message || r.error || '未知保存错误'];
      toast('保存失败: ' + errs.join('; '), 'error', 5200);
      openSpecModal(); showSpecErrors(errs);
    }
  } catch (e) {
    const msg = '保存失败: ' + errorText(e);
    toast(msg, 'error', 5200);
    log(msg, 'error');
  }
}
async function runTests(spec) {
  const btn = $('btn-run');
  if (!canOperate()) {
    const msg = '尚未打开工程，请先返回首页选择工程或打开演示案例';
    toast(msg, 'warn', 5000);
    log('运行中止: ' + msg, 'warn');
    return;
  }
  btn.disabled = true;
  const gen0 = S.specGen;   // 运行期间若规格再变更，迟到结果不得恢复旧结论（rc3-win3）
  log('运行设计测试 POST /api/run …');
  try {
    const r = await api('/api/run', { spec: spec ?? S.spec ?? undefined });
    if (S.specGen !== gen0) {
      log('运行期间规格已变更，丢弃过期结果（请重新运行）', 'warn');
      toast('规格已变更，本次运行结果已丢弃，请重新运行', 'warn');
      return;
    }
    if (r.error === 'no_spec') {
      toast('暂无测试规格 — 先选中元件加断言，或点「生成」', 'warn', 5000);
      log('运行中止: 未提供测试规格', 'warn');
      return;
    }
    if (r.error === 'invalid_spec') {
      toast('规格校验失败，已打开 JSON 编辑器', 'error');
      openSpecModal(); showSpecErrors(Array.isArray(r.spec_errors) && r.spec_errors.length ? r.spec_errors : ['规格校验失败']);
      log('运行中止: 规格无效', 'error');
      return;
    }
    // HTTP 200 但载荷不是成功测试结果（例如网关错误对象）时不得写进结果/统计。
    if (r.error || !Array.isArray(r.results) || !r.counts || typeof r.counts !== 'object'
        || typeof r.overall_status !== 'string' || !r.overall_status) {
      throw apiError(r.message || r.error || '后端返回的测试结果格式无效', 200, r.error || 'invalid_result', r);
    }
    S.results = r;
    if (S.state) S.state.results = r;
    if (spec) { S.spec = clone(spec); S.specDirty = false; }
    updateBadges(); renderSpecList(); renderResultList(); renderIssues(); renderStats();
    computeOverlays(); renderInspector(); drawAll();
    const c = r.counts || {};
    log(`运行完成: ${r.overall_status} · 通过 ${c.pass ?? 0}/${c.total ?? 0} · 失败 ${c.fail ?? 0} · 未决 ${c.inconclusive ?? 0}`, r.overall_status === 'PASS' ? 'ok' : 'error');
    toast(`测试完成: ${r.overall_status}（${c.pass ?? 0}/${c.total ?? 0} 通过）`, r.overall_status === 'PASS' ? 'ok' : 'error');
    const firstFail = (r.results || []).find(x => x.status === 'FAIL' || x.status === 'ERROR');
    if (firstFail) selectTest(firstFail.id, true);
  } catch (e) {
    if (e?.status === 409 || e?.code === 'no_project') {
      showProjectUnavailable(e);
      toast('运行中止: ' + errorText(e, '尚未打开工程，请先返回首页选择工程'), 'warn', 5000);
      log('运行中止: ' + errorText(e, '尚未打开工程'), 'warn');
    } else {
      toast('运行失败: ' + errorText(e), 'error');
      log('运行异常: ' + errorText(e), 'error');
    }
  } finally { btn.disabled = !canOperate(); }
}

/* ── JSON 弹窗 ── */
function specDraft() {
  // 无副作用临时草稿（rc3-win4 P1）：仅查看/校验编辑器不得修改 S.spec，
  // 取消时保持原 null/规格/结果/徽标；用户明确「应用」才提交。
  if (S.spec) return JSON.parse(JSON.stringify(S.spec));
  const d = { schema_version: '1.0', project: S.state?.meta?.project_name || '', tests: [] };
  const bl = S.state?.baseline;
  if (bl?.semantic_sha256) d.baseline = { file: 'baseline.json', sha256: bl.semantic_sha256 };
  return d;
}
function openSpecModal() {
  $('spec-json').value = JSON.stringify(specDraft(), null, 2);
  $('spec-json-errors').hidden = true;
  openModal('modal-spec', '#spec-json');
}
function parseModalSpec() {
  try { return { spec: JSON.parse($('spec-json').value) }; }
  catch (e) { showSpecErrors(['JSON 解析失败: ' + e.message]); return null; }
}

/* ── 导出报告 ── */
async function exportReport() {
  const m = S.state?.meta || {};
  // 绑定用户当前已应用规格（无需先写盘）；服务端按该规格重算，JSON 与 HTML 同源（rc3-win3 P0-2）
  let r;
  try {
    r = await api('/api/export/html', { spec: S.spec ?? undefined });
  } catch (e) {
    if (e?.status === 409 || e?.code === 'no_project') showProjectUnavailable(e);
    log('报告导出失败: ' + errorText(e), 'error'); toast('报告导出失败: ' + errorText(e), 'error'); return;
  }
  if (!r || r.error || !r.html) { toast('报告导出失败: ' + (r?.message || r?.error || '无内容'), 'error'); return; }
  const payload = r.payload || {};
  const report = {
    schema: 'eprj3-doctor.studio-report/v1',
    generated_at: new Date().toISOString(),
    tool_version: m.tool_version, project: m.project_name, mode: m.mode,
    coverage_status: S.state?.coverage?.coverage_status,
    kind: r.kind,
    spec: payload.spec ?? S.spec,
    results: payload.result ?? null,
    inspection: payload.inspection ?? null,
    design_tests: payload.design_tests ?? null,
    semantic_diff: S.state?.diff?.semantic_diff || null,
    verified_fix: S.state?.diff?.verified_fix || null,
    parse_stats: S.before?.parse_stats || null,
  };
  const stamp = new Date().toISOString().slice(0, 19).replace(/[:T]/g, '-') + '-' + Math.random().toString(16).slice(2, 8);
  const name = `eprj3-report-${m.project_name || 'project'}-${stamp}.json`;
  download(name, JSON.stringify(report, null, 2));
  const hname = name.replace(/\.json$/, '.html');
  download(hname, r.html, 'text/html');
  log(`报告导出: ${name} / ${hname}（kind=${r.kind}，绑定当前已应用规格）`, 'ok');
  toast(S.specDirty ? '已按当前已应用规格导出（未保存；JSON 与 HTML 同源）' : '报告已导出（JSON 与 HTML 同源，含真实判定）');
}

/* ── 悬浮提示 ── */
function tooltipFor(hit) {
  const o = hit.obj;
  const row = (k, v) => `<div class="t-row"><span>${esc(k)}</span><b>${esc(v)}</b></div>`;
  if (hit.kind === 'component') {
    const c = o.comp;
    return `<div class="t-title">${esc(c.designator)}</div>` +
      row('值', c.value || '—') + row('封装', c.footprint_title || '—') +
      row('坐标', `(${fx(c.x_mm, 2)}, ${fx(c.y_mm, 2)}) mm`) + row('层', layerInfo(c.layer_id).name) +
      row('网络', o.nets.join(', ') || '—');
  }
  if (hit.kind === 'pad') {
    const size = padSizeInfo(o);
    return `<div class="t-title">${esc(padDisplayLabel(o))}</div>` +
      row('网络', o.net_name || '—') + row('形状', o.shape || '—') + row('几何', padGeometryKind(o)) +
      (size ? row(size.label, `${fx(size.w, 2)}×${fx(size.h, 2)}mm`) : row('尺寸', '按实际轮廓')) +
      (o.hole_width_mm > 0 ? row('孔', `${fx(o.hole_width_mm, 2)}mm`) : '');
  }
  if (hit.kind === 'track') {
    return `<div class="t-title">${esc(o.type)} · ${esc(o.net_name || '无网络')}</div>` +
      row('层', layerInfo(o.layer_id).name) +
      (o.type === 'VIA' ? row('外径', `${fx(o.via_diameter_mm, 2)}mm`) : row('线宽', `${fx(o.width_mm, 2)}mm`));
  }
  if (hit.kind === 'silk') return `<div class="t-title">丝印 ${esc(o.text)}</div>` + row('位号', o.component_designator || '—');
  if (hit.kind === 'outline') return `<div class="t-title">板框</div>` + row('尺寸', `${fx(o.max_x_mm - o.min_x_mm, 2)} × ${fx(o.max_y_mm - o.min_y_mm, 2)} mm`) + row('几何', o.geometry?.kind || '—');
  return '';
}

/* ── 模式切换 ── */
function setMode(mode) {
  S.mode = mode;
  if (mode === 'inspect' || mode === 'tests') S.view = 'single';
  else if (S.view === 'single') S.view = 'dual';
  document.querySelectorAll('.mode-tab').forEach(b => {
    const on = b.dataset.mode === mode;
    b.classList.toggle('active', on);
    b.setAttribute('aria-pressed', String(on));
  });
  applyLayout(true);
  renderInspector();
  log(`切换模式: ${{ inspect: '工程体检', tests: '设计测试', compare: '版本对比', verify: '修复验收' }[mode]}`);
}

function canOperate() {
  return !!(S.projectAvailable && S.state && S.before);
}
function setProjectActionsEnabled(enabled) {
  $('btn-run').disabled = !enabled;
  $('btn-export').disabled = !enabled;
}
function showProjectUnavailable(err) {
  S.projectAvailable = false;
  setProjectActionsEnabled(false);
  const noProject = err?.status === 409 || err?.code === 'no_project';
  const box = $('canvas-empty'), msg = $('canvas-empty-msg'), home = $('btn-home'), retry = $('btn-retry');
  box.hidden = false;
  home.hidden = !noProject;
  retry.hidden = false;
  retry.textContent = noProject ? '重新加载' : '重试加载';
  msg.textContent = noProject
    ? '尚未打开工程。请先返回首页选择工程，或打开内置演示案例后再进入工作台。'
    : '加载工程失败：' + errorText(err) + '。请确认本地服务正在运行，然后点击「重试加载」。';
}

/* ── 初始化 ── */
async function init() {
  try {
    const state = await api('/api/state');
    if (!state || typeof state.meta !== 'object' || !state.meta || !state.before || typeof state.before !== 'object') {
      throw apiError('工程状态响应缺少必要字段', 200, 'invalid_state', state);
    }
    S.projectAvailable = true;
    S.state = state;
    S.before = state.before;
    S.after = state.after;
    S.results = state.results || null;
    S.spec = clone(state.spec) || null;
    S.specDirty = false;
    const m = state.meta || {};
    $('brand-ver').textContent = 'v' + (m.tool_version || '?');
    $('project-name').textContent = m.project_name || '未命名工程';
    document.title = `${m.project_name || ''} — EPRJ3 Doctor Studio`;
    const boards = m.boards?.length ? m.boards : (S.before?.pcb?.documents || []).map(d => ({ uuid: d.board_uuid, title: d.title }));
    $('board-select').innerHTML = boards.map(b => `<option value="${esc(b.uuid)}">${esc(b.title || b.uuid)}</option>`).join('');
    S.boardUuid = boards[0]?.uuid || null;
    $('board-select').value = S.boardUuid || '';
    rebuildScenes();
    const hasAfter = !!S.after;
    document.querySelectorAll('.mode-tab').forEach(b => {
      if ((b.dataset.mode === 'compare' || b.dataset.mode === 'verify') && !hasAfter) {
        b.disabled = true; b.title = '单工程模式：启动时未提供 --compare';
      }
    });
    $('canvas-empty').hidden = true;
    $('btn-home').hidden = true;
    renderTree(); renderCompList(); renderNetList(); renderLayerList();
    renderSpecList(); renderResultList(); renderIssues(); renderStats(); renderLog();
    updateBadges();
    setProjectActionsEnabled(true);
    setMode(hasAfter ? 'compare' : 'inspect');
    updateStatusbar();
    const sm = S.before?.summary || {};
    log(`工程已加载: ${m.project_name} · ${sm.pcb_components ?? 0} 器件 / ${sm.pcb_pads ?? 0} 焊盘 / ${sm.pcb_tracks ?? 0} 走线 / ${sm.total_unique_nets ?? 0} 网络`, 'ok');
    log(`模式: ${m.mode === 'compare' ? '版本对比（before/after 已加载）' : '单工程'} · 覆盖 ${state.coverage?.coverage_status}`);
    if (S.results) log(`已有运行结果: ${S.results.overall_status}（${S.results.counts?.pass}/${S.results.counts?.total} 通过）`);
  } catch (e) {
    S.projectAvailable = false;
    showProjectUnavailable(e);
    log('状态加载失败: ' + errorText(e), 'error');
  }
}

function bindUI() {
  // 画布
  cvBefore = new PcbCanvas($('cv-before'), view, opts);
  cvAfter = new PcbCanvas($('cv-after'), view, opts);
  cvBefore.tipEl = $('tip-before'); cvAfter.tipEl = $('tip-after');
  for (const cv of [cvBefore, cvAfter]) {
    cv.tooltipFor = tooltipFor;
    cv.onViewChange = () => { drawAll(); updateStatusbar(); };
    cv.onCursor = w => {
      $('sb-coord').textContent = w
        ? (S.settings.unit === 'mil'
          ? `X ${(w[0] / MM_PER_MIL).toFixed(1)}  Y ${(w[1] / MM_PER_MIL).toFixed(1)} mil`
          : `X ${w[0].toFixed(3)}  Y ${w[1].toFixed(3)} mm`)
        : 'X — Y —';
    };
    cv.onSelect = (hit, extra) => {
      if (extra.boxItems) {
        setSelection(extra.boxItems.map(ci => ({ kind: 'component', id: ci.comp.id })));
        log(`框选 ${extra.boxItems.length} 个器件`);
        return;
      }
      if (!hit) { setSelection([]); return; }
      const id = hit.kind === 'component' ? hit.obj.comp.id : hit.obj.id;
      S.selDiff = null;
      setSelection([{ kind: hit.kind, id }]);
    };
  }
  // 顶部
  document.querySelectorAll('.mode-tab').forEach(b => b.addEventListener('click', () => !b.disabled && setMode(b.dataset.mode)));
  $('btn-run').addEventListener('click', () => runTests());
  $('btn-export').addEventListener('click', exportReport);
  $('btn-settings').addEventListener('click', () => openModal('modal-settings'));
  $('btn-retry').addEventListener('click', init);
  $('board-select').addEventListener('change', e => {
    S.boardUuid = e.target.value;
    S.selection = []; opts.selectionIds = selectionIds();
    rebuildScenes(); renderCompList(); renderLayerList(); applyLayout(true); renderInspector();
    log(`切换板卡: ${e.target.selectedOptions[0]?.textContent}`);
  });
  // 视图
  document.querySelectorAll('#view-btns .tb-toggle').forEach(b => b.addEventListener('click', () => {
    if (b.disabled) return;
    S.view = b.dataset.view;
    applyLayout(true); renderInspector();
  }));
  $('btn-fit').addEventListener('click', () => cvBefore.fit(activeBounds()));
  $('btn-reset-view').addEventListener('click', () => cvBefore.fit(activeBounds()));
  $('btn-zoom-in').addEventListener('click', () => cvBefore.zoomAt(1.3, cvBefore.cssW / 2, cvBefore.cssH / 2));
  $('btn-zoom-out').addEventListener('click', () => cvBefore.zoomAt(1 / 1.3, cvBefore.cssW / 2, cvBefore.cssH / 2));
  const syncPanels = () => {
    const main = $('main');
    $('btn-toggle-left').setAttribute('aria-expanded', String(!main.classList.contains('no-left')));
    $('btn-toggle-right').setAttribute('aria-expanded', String(!main.classList.contains('no-right')));
    const expanded = String(!$('bottom-panel').classList.contains('collapsed'));
    $('btn-toggle-bottom').setAttribute('aria-expanded', expanded);
    $('btn-bottom-collapse').setAttribute('aria-expanded', expanded);
  };
  $('btn-toggle-left').addEventListener('click', () => { $('main').classList.toggle('no-left'); syncPanels(); setTimeout(() => { cvBefore.resize(); cvAfter.resize(); }, 30); });
  $('btn-toggle-right').addEventListener('click', () => { $('main').classList.toggle('no-right'); syncPanels(); setTimeout(() => { cvBefore.resize(); cvAfter.resize(); }, 30); });
  const toggleBottom = () => { $('bottom-panel').classList.toggle('collapsed'); syncPanels(); setTimeout(() => { cvBefore.resize(); cvAfter.resize(); }, 30); };
  $('btn-toggle-bottom').addEventListener('click', toggleBottom);
  $('btn-bottom-collapse').addEventListener('click', toggleBottom);
  // 左侧分区折叠
  document.querySelectorAll('.lsec-head').forEach(h => h.addEventListener('click', () => {
    h.parentElement.classList.toggle('closed');
    h.setAttribute('aria-expanded', String(!h.parentElement.classList.contains('closed')));
  }));
  // 搜索
  $('comp-search').addEventListener('input', renderCompList);
  $('comp-search').addEventListener('keydown', e => {
    if (e.key !== 'Enter') return;
    const first = $('comp-list').querySelector('[data-comp]');
    if (first) { setSelection([{ kind: 'component', id: first.dataset.comp }], true); }
  });
  // 底部 tabs
  document.querySelectorAll('.btab').forEach(b => b.addEventListener('click', () => {
    document.querySelectorAll('.btab').forEach(x => {
      x.classList.toggle('active', x === b);
      x.setAttribute('aria-pressed', String(x === b));
    });
    document.querySelectorAll('.bpane').forEach(p => p.classList.toggle('active', p.id === 'bpane-' + b.dataset.btab));
    $('bottom-panel').classList.remove('collapsed');
    syncPanels();
  }));
  // 规格工具栏
  $('btn-spec-gen').addEventListener('click', generateAll);
  $('btn-spec-json').addEventListener('click', openSpecModal);
  $('btn-spec-validate').addEventListener('click', () => validateSpec(specDraft()));
  $('btn-spec-save').addEventListener('click', saveSpec);
  // M4 硬件约束创建弹窗
  const hwSyncFields = () => {
    const t = $('hw-type').value;
    $('hw-pad-fields').hidden = t !== 'pad_distance_max';
    $('hw-net-fields').hidden = t === 'pad_distance_max';
    $('hw-net-mm').value = t === 'track_width_min' ? '0.3' : '50';
  };
  $('btn-hw').addEventListener('click', () => { hwSyncFields(); openModal('modal-hw', '#hw-type'); });
  $('hw-type').addEventListener('change', hwSyncFields);
  $('hw-cancel').addEventListener('click', () => closeModal('modal-hw'));
  $('hw-add').addEventListener('click', () => {
    const spec = ensureSpec();
    const type = $('hw-type').value;
    const nums = (spec.tests || []).map(t => parseInt(String(t.id).replace(/\D/g, ''), 10)).filter(n => !isNaN(n));
    const id = 'T' + String((nums.length ? Math.max(...nums) : 0) + 1).padStart(3, '0');
    let test;
    if (type === 'pad_distance_max') {
      test = { id, name: `焊盘距离 ${$('hw-from-desig').value}:${$('hw-from-pad').value} → ${$('hw-to-desig').value}:${$('hw-to-pad').value}`,
        assert: type, from: { designator: $('hw-from-desig').value.trim(), pad: $('hw-from-pad').value.trim() },
        to: { designator: $('hw-to-desig').value.trim(), pad: $('hw-to-pad').value.trim() },
        max_mm: parseFloat($('hw-max-mm').value) };
    } else {
      const net = $('hw-net').value.trim();
      const mm = parseFloat($('hw-net-mm').value);
      test = type === 'track_width_min'
        ? { id, name: `网络 ${net} 最小线宽`, assert: type, net, min_mm: mm }
        : { id, name: `网络 ${net} 走线长度上限`, assert: type, net, max_mm: mm };
    }
    spec.tests.push(test);
    S.selSpecIdx = spec.tests.length - 1;
    renderSpecList(); invalidateResultsForSpecChange();
    closeModal('modal-hw');
    toast(`硬件约束 ${id} 已加入规格（未保存）`);
    log(`创建硬件约束 ${id} ${type}`, 'ok');
  });
  // M3 右键约束菜单
  const ctxMenu = $('ctx-menu');
  const hideCtx = () => { ctxMenu.hidden = true; };
  const showCtx = (cv, ev) => {
    ev.preventDefault();
    const rect = cv.canvas.getBoundingClientRect();
    const wx = cv.wx(ev.clientX - rect.left), wy = cv.wy(ev.clientY - rect.top);
    const hit = cv.hitTest(wx, wy);
    const comp = hit && hit.kind === 'component' ? hit.obj.comp : null;
    if (!comp) { hideCtx(); return; }
    S.ctxTarget = comp.designator;
    $('ctx-title').textContent = `约束 ${comp.designator}`;
    ctxMenu.style.left = Math.min(ev.clientX, window.innerWidth - 220) + 'px';
    ctxMenu.style.top = Math.min(ev.clientY, window.innerHeight - 280) + 'px';
    ctxMenu.hidden = false;
  };
  for (const cv of [cvBefore, cvAfter]) {
    cv.canvas.addEventListener('contextmenu', ev => showCtx(cv, ev));
  }
  document.addEventListener('click', hideCtx);
  window.addEventListener('keydown', e => { if (e.key === 'Escape') hideCtx(); });
  ctxMenu.querySelectorAll('[data-lock]').forEach(b => b.addEventListener('click', () => {
    const desig = S.ctxTarget; hideCtx();
    if (desig) addConstraint(b.dataset.lock, desig);
  }));
  // JSON 弹窗
  $('btn-json-validate').addEventListener('click', async () => {
    const p = parseModalSpec(); if (!p) return;
    try {
      const r = await api('/api/spec/validate', { spec: p.spec });
      if (r.ok === true) showSpecErrors([], true);
      else showSpecErrors(Array.isArray(r.errors) && r.errors.length ? r.errors : ['未知校验错误']);
    } catch (e) { showSpecErrors(['规格校验失败: ' + errorText(e)]); }
  });
  $('btn-json-download').addEventListener('click', () => {
    const p = parseModalSpec(); if (!p) return;
    download(`design-tests-${S.state?.meta?.project_name || 'spec'}.json`, JSON.stringify(p.spec, null, 2));
  });
  $('btn-json-apply').addEventListener('click', async () => {
    const p = parseModalSpec(); if (!p) return;
    if (!(await validateSpec(p.spec, true))) return;
    S.spec = p.spec; S.specDirty = true; S.selSpecIdx = null;
    renderSpecList(); invalidateResultsForSpecChange();
    closeModal('modal-spec');
    toast('规格已应用（未保存到服务端，旧结果已失效，请重新运行）');
  });
  $('btn-json-run').addEventListener('click', async () => {
    const p = parseModalSpec(); if (!p) return;
    closeModal('modal-spec');
    await runTests(p.spec);
  });
  document.querySelectorAll('.modal-close').forEach(b => b.addEventListener('click', () => closeModal(b.dataset.close)));
  document.querySelectorAll('.modal-mask').forEach(m => {
    m.addEventListener('click', e => { if (e.target === m) closeModal(m.id); });
    m.addEventListener('keydown', e => trapModalFocus(m, e));
  });
  // 设置
  const sBind = (id, key, isNum = false) => {
    const el = $(id);
    if (el.type === 'checkbox') el.checked = !!S.settings[key];
    else el.value = S.settings[key];
    el.addEventListener('change', () => {
      S.settings[key] = el.type === 'checkbox' ? el.checked : isNum ? Number(el.value) : el.value;
      if (key === 'labelThreshold') $('set-label-th-val').textContent = el.value + 'px';
      localStorage.setItem('eprj3-studio-settings', JSON.stringify(S.settings));
      drawAll(); renderInspector();
    });
  };
  sBind('set-grid', 'grid'); sBind('set-rulers', 'rulers'); sBind('set-labels', 'labels');
  sBind('set-silk', 'silk'); sBind('set-dim', 'dim'); sBind('set-locks', 'showLocks'); sBind('set-unit', 'unit');
  sBind('set-label-th', 'labelThreshold', true);
  $('set-label-th-val').textContent = S.settings.labelThreshold + 'px';
  // 快捷键
  window.addEventListener('keydown', e => {
    if (e.key === 'Escape') {
      const modal = topOpenModal();
      if (modal) { e.preventDefault(); closeModal(modal.id); return; }
    }
    if (topOpenModal()) return;
    const tag = (e.target.tagName || '').toLowerCase();
    if (tag === 'input' || tag === 'textarea' || tag === 'select') {
      if (e.key === 'Escape') e.target.blur();
      return;
    }
    if (e.key === 'Escape') {
      S.selection = []; S.selTest = null; S.selDiff = null; S.focusOverlay = null;
      S.netName = null; opts.netName = null; opts.selectionIds = new Set();
      computeOverlays(); renderInspector(); renderNetList(); renderCompList(); renderResultList(); drawAll(); updateStatusbar();
      return;
    }
    if (e.key === 'f' || e.key === 'F') { cvBefore.fit(activeBounds()); return; }
    if (e.key === '+' || e.key === '=') { cvBefore.zoomAt(1.25, cvBefore.cssW / 2, cvBefore.cssH / 2); return; }
    if (e.key === '-' || e.key === '_') { cvBefore.zoomAt(0.8, cvBefore.cssW / 2, cvBefore.cssH / 2); return; }
    const pan = { ArrowLeft: [-60, 0], ArrowRight: [60, 0], ArrowUp: [0, -60], ArrowDown: [0, 60] }[e.key];
    if (pan) { e.preventDefault(); cvBefore.panPx(pan[0], pan[1]); }
  });
}

bindUI();
init();

/* 测试/调试句柄（浏览器中无副作用；供自动化验证驱动交互路径） */
export { S, opts, view, setMode, selectTest, setSelection, runTests, addLocks, applyLayout, renderInspector, focusWorld, drawAll };
window.__studio = {
  S, opts, view, cvBefore: () => cvBefore, cvAfter: () => cvAfter, addConstraint, runTests,
  setSelection, computeLocks, api, statusIcon, renderIssues, errorText, openModal, closeModal, modalFocusable,
};
