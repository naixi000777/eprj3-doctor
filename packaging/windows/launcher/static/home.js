/* EPRJ3 Doctor Studio Windows 首页逻辑：全部数据来自真实本地 API，无假数据/假进度。 */
'use strict';
const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

let HEALTH = null;
let STATE = null;

async function api(method, path, body) {
  const opt = { method, headers: { 'Content-Type': 'application/json' } };
  if (body !== undefined) opt.body = JSON.stringify(body);
  const r = await fetch(path, opt);
  return r.json();
}

let toastTimer = null;
function toast(msg, kind = '') {
  const t = $('toast');
  t.textContent = msg;
  t.className = kind;
  t.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { t.hidden = true; }, 4200);
}

function showError(err) {
  const b = $('error-banner');
  b.textContent = `⚠ ${err.message || err.error || '操作失败'}`;
  b.hidden = false;
}
window.__homeError = showError;

function goStudio() { location.href = '/studio'; }

/* ── 状态刷新 ─────────────────────────────── */
async function refreshHealth() {
  try {
    HEALTH = await api('GET', '/launch/api/health');
    $('ver-badge').textContent = 'v' + HEALTH.version;
    const modeName = { webview: '独立窗口 · WebView2', edge: '独立窗口 · Edge', browser: '浏览器模式', headless: '服务模式' }[HEALTH.mode] || HEALTH.mode;
    $('mode-badge').textContent = modeName;
    $('about-ver').textContent = 'v' + HEALTH.version;
    const b = HEALTH.build || {};
    $('about-meta').textContent =
      `构建标签: ${b.build_tag || 'dev'}\nRC3 基线 commit: ${b.base_commit || '—'}\nRC3 基线 src 树: ${b.base_src_tree || '—'}\n当前 HEAD: ${b.head_commit || '—'}\n工作树含未提交变更: ${b.working_tree_dirty ? '是（' + (b.dirty_files || []).length + ' 文件）' : '否'}\n实际构建输入指纹: ${b.input_fingerprint || '—'}\n构建输入文件数: ${b.input_files ?? '—'}\n构建时间: ${b.build_time || '—'}\nPython: ${b.python || '—'} · PyInstaller: ${b.pyinstaller || '—'}\n通道: ${b.channel || 'windows-x64-portable'}`;
    if (HEALTH.project && HEALTH.project.last_error) showError(HEALTH.project.last_error);
  } catch (e) { /* 服务未就绪时静默重试 */ }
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
        extra = ` · 最近运行：<b>${esc(STATE.results.overall_status)}</b>（${c.pass || 0}/${c.total || 0} 通过）`;
      }
      box.innerHTML = `当前工程：<b>${esc(meta.project_name || '')}</b>（${mode}）${extra}`;
      $('btn-run').disabled = false;
      $('btn-enter').disabled = false;
    } else {
      box.textContent = STATE.loading ? '工程加载中…' : '尚未打开工程';
      $('btn-run').disabled = true;
      $('btn-enter').disabled = true;
    }
  } catch (e) { /* ignore */ }
}

async function refreshRecents() {
  try {
    const r = await api('GET', '/launch/api/recents');
    const box = $('recents-list');
    if (!r.recents || !r.recents.length) { box.innerHTML = '<div class="empty">暂无记录</div>'; return; }
    box.innerHTML = r.recents.map((it) =>
      `<div class="recent-item" data-path="${esc(it.path)}" title="${esc(it.path)}">
         <span class="r-name">${esc(it.name)}</span><span class="r-path mono">${esc(it.path)}</span>
       </div>`).join('');
    box.querySelectorAll('.recent-item').forEach((el) => el.addEventListener('click', () => openPath(el.dataset.path)));
  } catch (e) { /* ignore */ }
}

async function refreshEnv() {
  try {
    const env = await api('GET', '/launch/api/env');
    const rows = [
      ['窗口宿主', env.webview2_runtime ? `WebView2 运行时 ${env.webview2_runtime}` : (env.edge_available ? 'Edge 应用窗口可用' : '默认浏览器'), !!env.webview2_runtime || env.edge_available],
      ['Python', `内置 ${env.python_embedded}（无需安装）`, true],
      ['核心第三方依赖', env.core_third_party_deps, true],
      ['联网需求', env.network_required ? '需要' : '完全离线可用', !env.network_required],
      ['可选 AI', env.ai_optional_configured ? '已配置密钥（可选增强）' : '未配置（默认关闭，不影响基础功能）', true],
      ['EDA 客户端', env.eda_companion, true],
      ['运行模式', env.mode === 'frozen' ? '发行版 EXE' : '开发模式', env.mode === 'frozen'],
    ];
    $('env-list').innerHTML = rows.map(([k, v, ok]) =>
      `<div class="env-k">${esc(k)}</div><div class="env-v ${ok ? 'ok' : 'warn'}">${esc(v)}</div>`).join('');
  } catch (e) {
    $('env-list').innerHTML = '<div class="empty">环境检测失败</div>';
  }
}

/* ── 打开工程 ─────────────────────────────── */
async function pickPath(kind) {
  const r = await api('POST', '/launch/api/open-dialog', { kind });
  if (r.cancelled) return null;
  if (r.error) { toast(r.message || r.error, 'err'); return null; }
  return r.path;
}

async function openPath(path, extra = {}) {
  if (!path) return;
  $('error-banner').hidden = true;
  toast('正在解析工程…');
  try {
    const r = await api('POST', '/launch/api/open', { path, ...extra });
    if (r.error) { showError(r); toast(r.message || r.error, 'err'); return; }
    toast(`已打开 ${r.meta.project_name}（${r.meta.load_seconds}s）`, 'ok');
    refreshRecents();
    goStudio();
  } catch (e) { showError({ message: '打开工程失败: ' + e.message }); }
}

/* ── 演示案例 ─────────────────────────────── */
const DEMO_ORDER = ['material', 'connector', 'fakefix'];
async function refreshDemos() {
  try {
    const r = await api('GET', '/launch/api/demo/list');
    const grid = $('demo-grid');
    grid.innerHTML = DEMO_ORDER.map((key) => {
      const c = r.cases[key];
      const views = Object.entries(c.views).map(([v, label]) =>
        `<button class="btn btn-sm ${v === c.default_view ? 'btn-primary' : ''}" data-case="${key}" data-view="${v}">${esc(label)}</button>`).join('');
      return `<div class="card demo-card">
        <div class="card-head"><h3>${esc(c.title)}</h3><span class="demo-badge ${c.prepared ? 'ready' : ''}" id="badge-${key}">${c.prepared ? '已就绪' : '未生成'}</span></div>
        <div class="demo-sub">${esc(c.subtitle)}</div>
        <ul class="demo-story">${c.story.map((s) => `<li>${esc(s)}</li>`).join('')}</ul>
        <div class="demo-actions">${views}
          <button class="btn btn-sm" data-reset="${key}" title="删除演示副本并重新生成">恢复演示</button>
        </div>
        <div class="demo-result" id="result-${key}">尚未运行 · 判定来自实时执行</div>
      </div>`;
    }).join('');
    grid.querySelectorAll('[data-case]').forEach((b) => b.addEventListener('click', () => demoOpen(b.dataset.case, b.dataset.view)));
    grid.querySelectorAll('[data-reset]').forEach((b) => b.addEventListener('click', () => demoReset(b.dataset.reset)));
  } catch (e) { /* ignore */ }
}

async function demoOpen(caseKey, view) {
  $('error-banner').hidden = true;
  toast('正在准备演示副本并执行设计测试…');
  try {
    const r = await api('POST', '/launch/api/demo/open', { case: caseKey, view, autorun: true });
    if (r.error) { showError(r); toast(r.message || r.error, 'err'); return; }
    const box = $('result-' + caseKey);
    if (r.results && box) {
      const c = r.results.counts || {};
      const cls = { PASS: 'pass', FAIL: 'fail', INCONCLUSIVE: 'inc', ERROR: 'fail' }[r.results.overall_status] || 'inc';
      box.innerHTML = `最近运行：<span class="${cls}">${esc(r.results.overall_status)}</span> · ${c.pass || 0}/${c.total || 0} 通过（实时执行）`;
    }
    toast(`案例已打开：${r.results ? r.results.overall_status : '完成'}`, 'ok');
    setTimeout(goStudio, 500);
  } catch (e) { showError({ message: '演示打开失败: ' + e.message }); }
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
  } catch (e) { toast('恢复失败: ' + e.message, 'err'); }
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
      toast(`测试完成：${r.overall_status}`, r.overall_status === 'PASS' ? 'ok' : 'err');
      goStudio();
    } catch (e) { toast('运行失败: ' + e.message, 'err'); }
  });
  $('btn-enter').addEventListener('click', goStudio);

  const dz = $('dropzone');
  dz.addEventListener('click', async () => { const p = await pickPath('project'); if (p) openPath(p); });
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

  $('btn-clear-recents').addEventListener('click', async () => { await api('POST', '/launch/api/recents/clear', {}); refreshRecents(); toast('最近工程已清除', 'ok'); });
  $('btn-reports-dir').addEventListener('click', () => api('POST', '/launch/api/report/open-dir', {}));
  $('btn-copy-diag').addEventListener('click', async () => {
    try {
      const d = await api('GET', '/launch/api/diagnostics');
      const text = JSON.stringify(d, null, 2);
      await navigator.clipboard.writeText(text);
      toast('脱敏诊断信息已复制', 'ok');
    } catch (e) { toast('复制失败: ' + e.message, 'err'); }
  });

  $('btn-help').addEventListener('click', () => { $('modal-help').hidden = false; });
  $('btn-about').addEventListener('click', () => { $('modal-about').hidden = false; });
  document.querySelectorAll('.modal-close').forEach((b) => b.addEventListener('click', () => { $(b.dataset.close).hidden = true; }));
  document.querySelectorAll('.modal-mask').forEach((m) => m.addEventListener('click', (e) => { if (e.target === m) m.hidden = true; }));

  $('btn-exit').addEventListener('click', async () => {
    try { await api('POST', '/launch/api/exit', {}); } catch (e) { /* 服务可能已停止 */ }
    $('exit-overlay').hidden = false;
  });
}

async function init() {
  bind();
  await refreshHealth();
  await Promise.all([refreshState(), refreshRecents(), refreshEnv(), refreshDemos()]);
  setInterval(refreshState, 2500);
}
init();
