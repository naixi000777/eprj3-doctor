/* EPRJ3 Doctor Studio Windows 首页逻辑：全部数据来自真实本地 API，无假数据/假进度。 */
'use strict';
const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

let HEALTH = null;
let STATE = null;

function errorText(err, fallback = '操作失败') {
  if (err == null) return fallback;
  if (typeof err === 'string') return err.trim() || fallback;
  const msg = err.message ?? err.error ?? err.reason;
  return typeof msg === 'string' && msg.trim() ? msg.trim() : fallback;
}
function apiError(message, status, code, data) {
  const err = new Error(message);
  err.name = 'ApiError'; err.status = status; err.code = code; err.data = data;
  return err;
}
async function api(method, path, body) {
  const opt = { method, headers: { 'Content-Type': 'application/json' } };
  if (body !== undefined) opt.body = JSON.stringify(body);
  let r;
  try { r = await fetch(path, opt); }
  catch (e) { throw apiError('本地服务连接失败: ' + errorText(e), 0, 'network_error', null); }
  const raw = await r.text();
  let data = null, parseFailed = false;
  if (raw.trim()) { try { data = JSON.parse(raw); } catch { parseFailed = true; } }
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

let toastTimer = null;
function toast(msg, kind = '') {
  const t = $('toast');
  t.textContent = errorText(msg, '操作完成');
  t.className = kind;
  t.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { t.hidden = true; }, 4200);
}

let errorPriority = 0;
function showError(err, priority = 1) {
  const b = $('error-banner');
  // 首页健康检查/当前工程状态是主错误；并行加载的辅助区块失败不覆盖它。
  if (!b.hidden && priority <= errorPriority) return;
  errorPriority = priority;
  const text = $('error-text') || b;
  text.textContent = `⚠ ${errorText(err, '操作失败')}`;
  b.hidden = false;
}
function clearError() {
  const b = $('error-banner');
  b.hidden = true;
  errorPriority = 0;
  const text = $('error-text');
  if (text) text.textContent = '';
}
window.__homeError = showError;

function goStudio() { location.href = '/studio'; }

/* ── 启动首页弹窗的焦点管理 ───────────────── */
const modalReturnFocus = new Map();
const FOCUSABLE = 'button:not([disabled]), a[href], area[href], input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';
function modalFocusable(mask) {
  return [...mask.querySelectorAll(FOCUSABLE)].filter((el) => !el.closest('[hidden]') && el.getAttribute('aria-hidden') !== 'true');
}
function openModal(id) {
  const mask = $(id);
  if (!mask) return;
  if (mask.hidden) {
    const active = document.activeElement;
    modalReturnFocus.set(id, active && active !== document.body ? active : null);
  }
  mask.hidden = false;
  const target = modalFocusable(mask)[0] || mask.querySelector('.modal') || mask;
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
  return [...document.querySelectorAll('.modal-mask')].find((m) => !m.hidden) || null;
}
function trapModalFocus(mask, e) {
  if (e.key !== 'Tab') return;
  const items = modalFocusable(mask);
  if (!items.length) { e.preventDefault(); (mask.querySelector('.modal') || mask).focus(); return; }
  const first = items[0], last = items[items.length - 1];
  const active = document.activeElement;
  if (e.shiftKey) {
    if (active === first || !mask.contains(active)) { e.preventDefault(); last.focus(); }
  } else if (active === last || !mask.contains(active)) {
    e.preventDefault(); first.focus();
  }
}

/* ── 状态刷新 ─────────────────────────────── */
async function refreshHealth() {
  try {
    HEALTH = await api('GET', '/launch/api/health');
    $('ver-badge').textContent = 'v' + (HEALTH.version || '—');
    const modeName = { webview: '独立窗口 · WebView2', edge: '独立窗口 · Edge', browser: '浏览器模式', headless: '服务模式' }[HEALTH.mode] || HEALTH.mode || '未知模式';
    $('mode-badge').textContent = modeName;
    $('about-ver').textContent = 'v' + (HEALTH.version || '—');
    const b = HEALTH.build || {};
    $('about-meta').textContent =
      `构建标签: ${b.build_tag || 'dev'}\nRC3 基线 commit: ${b.base_commit || '—'}\nRC3 基线 src 树: ${b.base_src_tree || '—'}\n当前 HEAD: ${b.head_commit || '—'}\n工作树含未提交变更: ${b.working_tree_dirty ? '是（' + (b.dirty_files || []).length + ' 文件）' : '否'}\n实际构建输入指纹: ${b.input_fingerprint || '—'}\n构建输入文件数: ${b.input_files ?? '—'}\n构建时间: ${b.build_time || '—'}\nPython: ${b.python || '—'} · PyInstaller: ${b.pyinstaller || '—'}\n通道: ${b.channel || 'windows-x64-portable'}`;
    if (HEALTH.project && HEALTH.project.last_error) showError(HEALTH.project.last_error);
  } catch (e) {
    $('mode-badge').textContent = '连接失败';
    showError({ message: '本地服务连接失败：' + errorText(e) + '。请确认应用仍在运行，然后点击「重试连接」。' }, 2);
  }
}

async function refreshState() {
  try {
    STATE = await api('GET', '/launch/api/state');
    const meta = STATE.meta || {};
    const box = $('cur-proj');
    if (STATE.loaded) {
      const mode = meta.mode === 'compare' ? '双版本对照' : '单工程';
      let extra = '';
      if (STATE.results) {
        const c = STATE.results.counts || {};
        extra = ` · 最近运行：<b>${esc(STATE.results.overall_status || '—')}</b>（${c.pass ?? 0}/${c.total ?? 0} 通过）`;
      }
      box.innerHTML = `当前工程：<b>${esc(meta.project_name || '未命名工程')}</b>（${mode}）${extra}`;
      $('btn-run').disabled = false;
      $('btn-enter').disabled = false;
    } else {
      box.textContent = STATE.loading ? '工程加载中…' : '尚未打开工程';
      $('btn-run').disabled = true;
      $('btn-enter').disabled = true;
    }
  } catch (e) {
    STATE = null;
    $('cur-proj').textContent = '读取工程状态失败，请重试';
    $('btn-run').disabled = true;
    $('btn-enter').disabled = true;
    showError({ message: '读取当前工程状态失败：' + errorText(e) + '。请确认本地服务正常后重试。' }, 2);
  }
}

async function refreshRecents() {
  try {
    const r = await api('GET', '/launch/api/recents');
    const box = $('recents-list');
    const recents = Array.isArray(r.recents) ? r.recents : [];
    if (!recents.length) { box.innerHTML = '<div class="empty">暂无记录</div>'; return; }
    box.innerHTML = recents.map((it) =>
      `<button type="button" class="recent-item" data-path="${esc(it.path)}" title="${esc(it.path)}">
         <span class="r-name">${esc(it.name)}</span><span class="r-path mono">${esc(it.path)}</span>
       </button>`).join('');
    box.querySelectorAll('.recent-item').forEach((el) => el.addEventListener('click', () => openPath(el.dataset.path)));
  } catch (e) {
    $('recents-list').innerHTML = `<div class="empty">最近工程读取失败：${esc(errorText(e))}。请点击「重试连接」。</div>`;
    showError({ message: '读取最近工程失败：' + errorText(e) + '。请点击「重试连接」。' });
  }
}

async function refreshEnv() {
  try {
    const env = await api('GET', '/launch/api/env');
    const rows = [
      ['窗口宿主', env.webview2_runtime ? `WebView2 运行时 ${env.webview2_runtime}` : (env.edge_available ? 'Edge 应用窗口可用' : '默认浏览器'), !!env.webview2_runtime || env.edge_available],
      ['Python', `内置 ${env.python_embedded || '—'}（无需安装）`, true],
      ['核心第三方依赖', env.core_third_party_deps || '—', true],
      ['联网需求', env.network_required ? '需要' : '完全离线可用', !env.network_required],
      ['可选 AI', env.ai_optional_configured ? '已配置密钥（可选增强）' : '未配置（默认关闭，不影响基础功能）', true],
      ['EDA 客户端', env.eda_companion || '—', true],
      ['运行模式', env.mode === 'frozen' ? '发行版 EXE' : '开发模式', env.mode === 'frozen'],
    ];
    $('env-list').innerHTML = rows.map(([k, v, ok]) =>
      `<div class="env-k">${esc(k)}</div><div class="env-v ${ok ? 'ok' : 'warn'}">${esc(v)}</div>`).join('');
  } catch (e) {
    $('env-list').innerHTML = `<div class="empty">环境检测失败：${esc(errorText(e))}。请点击「重试连接」。</div>`;
    showError({ message: '环境检测失败：' + errorText(e) + '。请确认本地服务正常后重试。' });
  }
}

/* ── 打开工程 ─────────────────────────────── */
async function pickPath(kind) {
  try {
    const r = await api('POST', '/launch/api/open-dialog', { kind });
    if (r.cancelled) return null;
    if (r.error) { toast(r.message || r.error, 'err'); return null; }
    return r.path || null;
  } catch (e) {
    const msg = '选择失败：' + errorText(e);
    showError({ message: msg + '。请确认本地服务正常后重试。' });
    toast(msg, 'err');
    return null;
  }
}

async function openPath(path, extra = {}) {
  if (!path) { toast('请先输入或选择工程文件夹路径', 'err'); return; }
  clearError();
  toast('正在解析工程…');
  try {
    const r = await api('POST', '/launch/api/open', { path, ...extra });
    if (r.error) { showError(r); toast(r.message || r.error, 'err'); return; }
    if (!r.meta || !r.meta.project_name) { throw apiError('后端未返回已打开工程信息', 200, 'invalid_open_result', r); }
    toast(`已打开 ${r.meta.project_name}（${r.meta.load_seconds}s）`, 'ok');
    refreshRecents();
    goStudio();
  } catch (e) {
    const msg = '打开工程失败：' + errorText(e);
    showError({ message: msg + '。请检查路径后重试。' });
    toast(msg, 'err');
  }
}

/* ── 演示案例 ─────────────────────────────── */
const DEMO_ORDER = ['material', 'connector', 'fakefix'];
async function refreshDemos() {
  try {
    const r = await api('GET', '/launch/api/demo/list');
    const cases = r.cases;
    if (!cases || typeof cases !== 'object') throw apiError('演示列表响应格式无效', 200, 'invalid_demo_list', r);
    const grid = $('demo-grid');
    grid.innerHTML = DEMO_ORDER.filter((key) => cases[key]).map((key) => {
      const c = cases[key];
      const views = Object.entries(c.views || {}).map(([v, label]) =>
        `<button type="button" class="btn btn-sm ${v === c.default_view ? 'btn-primary' : ''}" data-case="${key}" data-view="${esc(v)}">${esc(label)}</button>`).join('');
      return `<div class="card demo-card">
        <div class="card-head"><h3>${esc(c.title)}</h3><span class="demo-badge ${c.prepared ? 'ready' : ''}" id="badge-${key}">${c.prepared ? '已就绪' : '未生成'}</span></div>
        <div class="demo-sub">${esc(c.subtitle)}</div>
        <ul class="demo-story">${(c.story || []).map((s) => `<li>${esc(s)}</li>`).join('')}</ul>
        <div class="demo-actions">${views}
          <button type="button" class="btn btn-sm" data-reset="${key}" title="删除演示副本并重新生成">恢复演示</button>
        </div>
        <div class="demo-result" id="result-${key}">尚未运行 · 判定来自实时执行</div>
      </div>`;
    }).join('') || '<div class="empty">暂无可用的演示案例</div>';
    grid.querySelectorAll('[data-case]').forEach((b) => b.addEventListener('click', () => demoOpen(b.dataset.case, b.dataset.view)));
    grid.querySelectorAll('[data-reset]').forEach((b) => b.addEventListener('click', () => demoReset(b.dataset.reset)));
  } catch (e) {
    $('demo-grid').innerHTML = `<div class="empty">演示案例加载失败：${esc(errorText(e))}。请点击「重试连接」。</div>`;
    showError({ message: '演示案例加载失败：' + errorText(e) + '。请确认本地服务正常后重试。' });
  }
}

async function demoOpen(caseKey, view) {
  clearError();
  toast('正在准备演示副本并执行设计测试…');
  try {
    const r = await api('POST', '/launch/api/demo/open', { case: caseKey, view, autorun: true });
    if (r.error) { showError(r); toast(r.message || r.error, 'err'); return; }
    const box = $('result-' + caseKey);
    if (r.results && box) {
      const c = r.results.counts || {};
      const cls = { PASS: 'pass', FAIL: 'fail', INCONCLUSIVE: 'inc', ERROR: 'fail' }[r.results.overall_status] || 'inc';
      box.innerHTML = `最近运行：<span class="${cls}">${esc(r.results.overall_status || '—')}</span> · ${c.pass || 0}/${c.total || 0} 通过（实时执行）`;
    }
    toast(`案例已打开：${r.results ? (r.results.overall_status || '已返回结果') : '完成'}`, 'ok');
    setTimeout(goStudio, 500);
  } catch (e) {
    const msg = '演示打开失败：' + errorText(e);
    showError({ message: msg + '。请点击「重试连接」或稍后再试。' });
    toast(msg, 'err');
  }
}

async function demoReset(caseKey) {
  try {
    const r = await api('POST', '/launch/api/demo/reset', { case: caseKey });
    if (r.error) { toast(r.message || r.error, 'err'); return; }
    toast('演示已恢复到初始状态', 'ok');
    const badge = $('badge-' + caseKey);
    if (badge) { badge.textContent = '已就绪'; badge.classList.add('ready'); }
    const box = $('result-' + caseKey);
    if (box) box.textContent = '尚未运行 · 判定来自实时执行';
  } catch (e) { toast('恢复失败：' + errorText(e), 'err'); }
}

/* ── 事件绑定 ─────────────────────────────── */
function bind() {
  $('btn-pick-project').addEventListener('click', async () => { const p = await pickPath('project'); if (p) $('open-path').value = p; });
  $('btn-open').addEventListener('click', () => openPath($('open-path').value.trim()));
  $('open-path').addEventListener('keydown', (e) => { if (e.key === 'Enter') openPath($('open-path').value.trim()); });

  $('btn-pick-before').addEventListener('click', async () => { const p = await pickPath('project'); if (p) $('cmp-before').value = p; });
  $('btn-pick-after').addEventListener('click', async () => { const p = await pickPath('compare'); if (p) $('cmp-after').value = p; });
  $('btn-compare').addEventListener('click', () => {
    const a = $('cmp-before').value.trim(), b = $('cmp-after').value.trim();
    if (!a || !b) { toast('请分别选择修改前与修改后工程', 'err'); return; }
    openPath(a, { compare: b });
  });

  $('btn-run').addEventListener('click', async () => {
    try {
      const r = await api('POST', '/launch/api/run', {});
      if (r.error) { toast(r.message || r.error, 'err'); return; }
      if (typeof r.overall_status !== 'string' || !r.overall_status) { toast('运行失败：后端未返回判定结果', 'err'); return; }
      toast(`测试完成：${r.overall_status}`, r.overall_status === 'PASS' ? 'ok' : 'err');
      goStudio();
    } catch (e) { toast('运行失败：' + errorText(e), 'err'); }
  });
  $('btn-enter').addEventListener('click', goStudio);

  const dz = $('dropzone');
  const chooseFromDropzone = async () => { const p = await pickPath('project'); if (p) await openPath(p); };
  dz.addEventListener('click', chooseFromDropzone);
  dz.addEventListener('keydown', (e) => {
    if (e.key !== 'Enter' && e.key !== ' ') return;
    e.preventDefault();
    if (!e.repeat) chooseFromDropzone();
  });
  dz.addEventListener('dragover', (e) => { e.preventDefault(); dz.classList.add('dz-over'); });
  dz.addEventListener('dragleave', () => dz.classList.remove('dz-over'));
  dz.addEventListener('drop', (e) => {
    e.preventDefault(); dz.classList.remove('dz-over');
    if (window.pywebview) return; // 独立窗口模式由原生拖放处理（含完整路径）
    toast('浏览器模式：请把文件夹拖到左侧控制台窗口或 EXE 图标，或点击此区域选择', 'err');
  });
  if (!window.pywebview) {
    $('dz-sub').textContent = '浏览器模式：拖到控制台窗口 / EXE 图标，或点击选择';
  }
  const setDropMode = () => {
    $('dz-sub').textContent = window.pywebview
      ? '独立窗口原生拖放（含完整路径），或点击选择'
      : '浏览器模式：拖到控制台窗口 / EXE 图标，或点击选择';
  };
  window.addEventListener('pywebviewready', setDropMode);
  setTimeout(setDropMode, 1200);

  $('btn-retry-refresh').addEventListener('click', refreshAll);
  $('btn-clear-recents').addEventListener('click', async () => {
    try { await api('POST', '/launch/api/recents/clear', {}); await refreshRecents(); toast('最近工程已清除', 'ok'); }
    catch (e) { toast('清除最近工程失败：' + errorText(e), 'err'); }
  });
  $('btn-reports-dir').addEventListener('click', async () => {
    try { await api('POST', '/launch/api/report/open-dir', {}); }
    catch (e) { toast('打开报告目录失败：' + errorText(e), 'err'); }
  });
  $('btn-copy-diag').addEventListener('click', async () => {
    try {
      const d = await api('GET', '/launch/api/diagnostics');
      const text = JSON.stringify(d, null, 2);
      await navigator.clipboard.writeText(text);
      toast('脱敏诊断信息已复制', 'ok');
    } catch (e) { toast('复制失败：' + errorText(e), 'err'); }
  });

  $('btn-help').addEventListener('click', () => openModal('modal-help'));
  $('btn-about').addEventListener('click', () => openModal('modal-about'));
  document.querySelectorAll('.modal-close').forEach((b) => b.addEventListener('click', () => closeModal(b.dataset.close)));
  document.querySelectorAll('.modal-mask').forEach((m) => {
    m.addEventListener('click', (e) => { if (e.target === m) closeModal(m.id); });
    m.addEventListener('keydown', (e) => trapModalFocus(m, e));
  });
  window.addEventListener('keydown', (e) => {
    if (e.key !== 'Escape') return;
    const modal = topOpenModal();
    if (modal) { e.preventDefault(); closeModal(modal.id); }
  });

  $('btn-exit').addEventListener('click', async () => {
    try { await api('POST', '/launch/api/exit', {}); } catch (e) { /* 服务可能已停止 */ }
    $('exit-overlay').hidden = false;
  });
}

async function refreshAll() {
  clearError();
  const btn = $('btn-retry-refresh');
  if (btn) { btn.disabled = true; btn.textContent = '检测中…'; }
  try {
    await refreshHealth();
    await Promise.all([refreshState(), refreshRecents(), refreshEnv(), refreshDemos()]);
  } finally {
    if (btn) { btn.disabled = false; btn.textContent = '重试连接'; }
  }
}

async function init() {
  bind();
  await refreshAll();
  setInterval(refreshState, 2500);
}
window.__home = { api, errorText };
init();
