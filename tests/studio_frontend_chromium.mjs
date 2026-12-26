// 真实 Chrome/CDP 前端回归（零第三方依赖）：FIX-08 / FIX-36 / FIX-37。
// 用仓库真实静态资源 + 同一份真实 StudioState 载荷，在本地 HTTP 桩上精确模拟异常后端响应。
// 运行：node tests/studio_frontend_chromium.mjs
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import http from 'node:http';
import net from 'node:net';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { launchBrowser, newTab, attach, sleep } from '../scripts/cdp.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '..');
const STUDIO_STATIC = path.join(ROOT, 'src', 'eprj3_doctor', 'studio_static');
const HOME_STATIC = path.join(ROOT, 'packaging', 'windows', 'launcher', 'static');
const FIXTURE = path.join(ROOT, 'tests', 'fixtures', 'good-board', 'project');
const CSP = "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'";
const XSS = '<img src=x onerror="window.__xss=1">';

const MIME = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.svg': 'image/svg+xml', '.ico': 'image/x-icon', '.json': 'application/json; charset=utf-8' };
const report = [];
let passed = 0;

function getFreePort() {
  return new Promise((resolve, reject) => {
    const s = net.createServer();
    s.on('error', reject);
    s.listen(0, '127.0.0.1', () => { const p = s.address().port; s.close(() => resolve(p)); });
  });
}
function listen(server) {
  return new Promise((resolve, reject) => {
    server.on('error', reject);
    server.listen(0, '127.0.0.1', () => resolve(server.address().port));
  });
}
function closeServer(server) { return new Promise((resolve) => server.close(() => resolve())); }
function json(res, code, obj) {
  const body = Buffer.from(JSON.stringify(obj), 'utf8');
  res.writeHead(code, { 'Content-Type': 'application/json; charset=utf-8', 'Content-Length': body.length, 'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff' });
  res.end(body);
}
function text(res, code, body, headers = {}) {
  const b = Buffer.from(body, 'utf8');
  res.writeHead(code, { 'Content-Type': 'text/plain; charset=utf-8', 'Content-Length': b.length, 'Cache-Control': 'no-store', ...headers });
  res.end(b);
}
function serveFile(res, file, extra = {}) {
  if (!fs.existsSync(file) || !fs.statSync(file).isFile()) return json(res, 404, { error: 'not_found' });
  const ext = path.extname(file).toLowerCase();
  const headers = { 'Content-Type': MIME[ext] || 'application/octet-stream', 'Content-Length': fs.statSync(file).size, 'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff', 'Referrer-Policy': 'no-referrer', ...extra };
  if (ext === '.html') headers['Content-Security-Policy'] = CSP;
  res.writeHead(200, headers);
  fs.createReadStream(file).pipe(res);
}
function readBody(req) {
  return new Promise((resolve) => { const chunks = []; req.on('data', (c) => chunks.push(c)); req.on('end', () => resolve(Buffer.concat(chunks).toString('utf8'))); });
}

// ── 用真实后端状态载荷，再注入恶意动态字段，专门验收前端的存储型 XSS 边界 ──
const py = [
  'import json,sys',
  'from eprj3_doctor.studio import StudioState',
  'print(json.dumps(StudioState(sys.argv[1]).state_payload(),ensure_ascii=False))',
].join('; ');
const rawState = execFileSync('python', ['-c', py, FIXTURE], {
  cwd: ROOT, encoding: 'utf8', maxBuffer: 64 * 1024 * 1024,
  env: { ...process.env, PYTHONPATH: path.join(ROOT, 'src') + path.delimiter + (process.env.PYTHONPATH || ''), PYTHONIOENCODING: 'utf-8' },
});
const STUDIO_STATE = JSON.parse(rawState);
STUDIO_STATE.inspection.findings.unshift({
  severity: XSS, rule_id: 'XSS_RULE', rule_name: XSS, message: XSS,
  location: { file: XSS, line: XSS },
});
STUDIO_STATE.spec = { schema_version: '1.0', tests: [
  { id: 'T001', name: 'R1 存在性', assert: 'component_exists', target: { designator: 'R1' } },
  { id: 'T002', name: 'R1 位置保持不变', assert: 'position_unchanged', target: { designator: 'R1' }, tolerance_mm: 0.05 },
] };
const RUN_OK = { overall_status: 'PASS', counts: { total: 1, pass: 1, fail: 0, inconclusive: 0, error: 0, skip: 0 }, results: [{ id: 'T001', status: 'PASS', name: 'R1 存在性', assertion: 'component_exists' }], after_summary: {} };

const studio = { mode: 'normal', runCalls: 0 };
const studioServer = http.createServer((req, res) => {
  const u = new URL(req.url, 'http://127.0.0.1');
  const p = u.pathname;
  if (p === '/api/state') {
    if (studio.mode === 'no_project') return json(res, 409, { error: 'no_project', message: '尚未打开工程，请先在首页选择工程' });
    if (studio.mode === 'state500') return json(res, 503, { error: 'unavailable', message: '服务暂时不可用' });
    if (studio.mode === 'state_bad_json') return text(res, 200, 'not-json');
    if (studio.mode === 'state_bad_shape') return json(res, 200, { ok: true });
    return json(res, 200, STUDIO_STATE);
  }
  if (p === '/api/run') {
    studio.runCalls++;
    if (studio.mode === 'run500') return json(res, 500, { error: 'boom', message: '后端故障' });
    if (studio.mode === 'run_bad_json') return text(res, 200, 'not-json');
    if (studio.mode === 'run_error_object') return json(res, 200, { error: 'invalid_result', message: '结果格式错误' });
    return json(res, 200, RUN_OK);
  }
  if (p === '/api/invalid_json') return text(res, 200, 'oops');
  if (p === '/api/export/html') {
    if (studio.mode === 'export500') return json(res, 500, { error: 'export_failed', message: '导出服务故障' });
    return json(res, 200, { html: '<html></html>', kind: 'inspection', payload: {} });
  }
  if (p === '/api/impact' || p === '/api/review') return json(res, 500, { error: 'boom', message: '检查器接口故障' });
  if (p === '/' || p === '/index.html') return serveFile(res, path.join(STUDIO_STATIC, 'index.html'));
  if (p.startsWith('/static/')) {
    const rel = p.slice('/static/'.length);
    const file = path.resolve(STUDIO_STATIC, rel);
    if (!file.startsWith(path.resolve(STUDIO_STATIC) + path.sep)) return json(res, 404, { error: 'not_found' });
    return serveFile(res, file);
  }
  return json(res, 404, { error: 'not_found' });
});

const home = { mode: 'healthy', openError: false, calls: { openDialog: 0, open: 0, run: 0, demoOpen: 0 } };
const homeServer = http.createServer(async (req, res) => {
  const u = new URL(req.url, 'http://127.0.0.1');
  const p = u.pathname;
  if (p === '/' || p === '/index.html' || p === '/home') return serveFile(res, path.join(HOME_STATIC, 'home.html'));
  if (p.startsWith('/home/static/')) {
    const rel = p.slice('/home/static/'.length);
    const file = path.resolve(HOME_STATIC, rel);
    if (!file.startsWith(path.resolve(HOME_STATIC) + path.sep)) return json(res, 404, { error: 'not_found' });
    return serveFile(res, file);
  }
  if (p === '/studio') return serveFile(res, path.join(HOME_STATIC, 'home.html')); // 仅作为首页成功跳转的落点；真实 Studio 由 Python 测试验证
  if (p.startsWith('/launch/api/')) {
    if (p === '/launch/api/open-dialog') { home.calls.openDialog++; await readBody(req); return json(res, 200, { cancelled: true }); }
    if (p === '/launch/api/open') {
      home.calls.open++; await readBody(req);
      if (home.openError) return json(res, 400, { error: 'bad_path', message: '路径不存在' });
      return json(res, 200, { ok: true, meta: { project_name: '正常工程', load_seconds: 0.012 } });
    }
    if (p === '/launch/api/demo/open') { home.calls.demoOpen++; await readBody(req); return json(res, 200, { ok: true, results: RUN_OK }); }
    if (home.mode === 'down') return json(res, 503, { error: 'service_down', message: '首页后端暂不可用' });
    if (p === '/launch/api/health') return json(res, 200, { ok: true, version: '9.9.9-test', mode: 'browser', build: { channel: 'test' }, project: {} });
    if (p === '/launch/api/state') return json(res, 200, { loaded: true, meta: { mode: 'single', project_name: '正常案例' }, results: null });
    if (p === '/launch/api/recents') return json(res, 200, { recents: [{ name: '正常案例', path: 'C:\\demo\\normal-project' }] });
    if (p === '/launch/api/env') return json(res, 200, { webview2_runtime: '120', edge_available: false, python_embedded: '3.11.9', core_third_party_deps: '无', network_required: false, ai_optional_configured: false, eda_companion: '未检测', mode: 'frozen' });
    if (p === '/launch/api/demo/list') {
      const one = (title) => ({ title, subtitle: '真实执行', story: ['副本隔离', '确定性判定'], views: { inspect: '查看', verify: '验收' }, default_view: 'inspect', prepared: true });
      return json(res, 200, { cases: { material: one('材料案例'), connector: one('连接器案例'), fakefix: one('假修复案例') } });
    }
    if (p === '/launch/api/recents/clear') return json(res, 200, { ok: true });
    return json(res, 404, { error: 'not_found', message: '接口不存在' });
  }
  return json(res, 404, { error: 'not_found' });
});

let browser = null, cdp = null;
let studioUrl = '', homeUrl = '';
async function ev(expression) {
  const r = await cdp.send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true, userGesture: true });
  if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text || 'Runtime.evaluate failed');
  return r.result.value;
}
async function waitFor(expression, timeout = 10000, label = expression) {
  const deadline = Date.now() + timeout;
  let last = '';
  while (Date.now() < deadline) {
    try { if (await ev(expression)) return; } catch (e) { last = e.message; }
    await sleep(50);
  }
  throw new Error(`等待超时: ${label}${last ? ' (' + last + ')' : ''}`);
}
const KEY = { Tab: ['Tab', 9], Enter: ['Enter', 13], ' ': ['Space', 32], Escape: ['Escape', 27] };
async function press(key, { shift = false } = {}) {
  const [code, vk] = KEY[key];
  const base = { key, code, windowsVirtualKeyCode: vk, nativeVirtualKeyCode: vk, modifiers: shift ? 8 : 0 };
  const extra = key === 'Enter' ? { text: '\r' } : key === ' ' ? { text: ' ' } : {};
  await cdp.send('Input.dispatchKeyEvent', { type: 'keyDown', ...base, ...extra });
  await sleep(60);
  await cdp.send('Input.dispatchKeyEvent', { type: 'keyUp', ...base });
  await sleep(60);
}
let caseNo = 0;
async function openStudio(mode, readyExpr) {
  studio.mode = mode;
  const id = ++caseNo;
  await cdp.send('Page.navigate', { url: `${studioUrl}/?case=${id}` });
  await waitFor(`location.search==='?case=${id}' && !!window.__studio`, 8000, 'Studio 模块加载');
  if (readyExpr) await waitFor(readyExpr, 10000);
}
async function openHome(mode, readyExpr) {
  home.mode = mode;
  const id = ++caseNo;
  await cdp.send('Page.navigate', { url: `${homeUrl}/?case=${id}` });
  await waitFor(`location.search==='?case=${id}' && !!window.__home`, 8000, '首页脚本加载');
  if (readyExpr) await waitFor(readyExpr, 10000);
}
async function focusAndPress(selector, key = 'Enter') {
  const ok = await ev(`(() => { const el = document.querySelector(${JSON.stringify(selector)}); if (!el) return false; el.focus(); return document.activeElement === el; })()`);
  assert.equal(ok, true, `可聚焦控件不存在或 disabled: ${selector}`);
  await press(key);
}
async function axUnnamed() {
  const { nodes } = await cdp.send('Accessibility.getFullAXTree');
  const roles = new Set(['button', 'textbox', 'searchbox', 'checkbox', 'combobox', 'slider', 'link', 'tab']);
  return nodes.filter((n) => !n.ignored && roles.has(n.role?.value) && !(n.name?.value || '').trim()).map((n) => ({ role: n.role.value, nodeId: n.nodeId, desc: n.description?.value || '' }));
}
const CONTRAST_JS = `(() => {
  function parse(s) { const m = s.match(/rgba?\\(([^)]+)\\)/); if (!m) return null; const p = m[1].split(/[ ,\\/]+/).filter(Boolean).map(Number); return { r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1 }; }
  function blend(fg, bg) { const a = fg.a; return { r: fg.r * a + bg.r * (1 - a), g: fg.g * a + bg.g * (1 - a), b: fg.b * a + bg.b * (1 - a), a: 1 }; }
  function lum(c) { const v = [c.r, c.g, c.b].map(x => { const y = x / 255; return y <= 0.04045 ? y / 12.92 : Math.pow((y + 0.055) / 1.055, 2.4); }); return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]; }
  function ratio(f, b) { const x = lum(f), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); }
  function bgFor(el) { const layers = []; for (let n = el; n && n.nodeType === 1; n = n.parentElement) { const c = parse(getComputedStyle(n).backgroundColor); if (c && c.a > 0) layers.push(c); } let bg = { r: 255, g: 255, b: 255, a: 1 }; for (let i = layers.length - 1; i >= 0; i--) bg = blend(layers[i], bg); return bg; }
  function opacityFor(el) { let o = 1; for (let n = el; n && n.nodeType === 1; n = n.parentElement) { const cs = getComputedStyle(n); if (cs.display === 'none' || cs.visibility === 'hidden') return 0; o *= Number(cs.opacity || 1); } return o; }
  const bad = [];
  for (const el of document.querySelectorAll('body *')) {
    if (['SCRIPT','STYLE','NOSCRIPT','SVG','PATH','CIRCLE','RECT','LINE','POLYLINE','CANVAS','OPTION'].includes(el.tagName)) continue;
    const direct = [...el.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join('').trim();
    if (!direct || el.closest('[hidden]') || el.closest('button:disabled, input:disabled, select:disabled, textarea:disabled')) continue;
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden') continue;
    const fg = parse(cs.color); if (!fg) continue;
    const bg = bgFor(el); const opacity = opacityFor(el); if (opacity === 0) continue;
    const f = opacity < 1 ? blend({ ...fg, a: fg.a * opacity }, bg) : blend(fg, bg);
    const r = ratio(f, bg);
    if (r < 4.5) bad.push({ tag: el.tagName, id: el.id, cls: String(el.className).slice(0, 48), text: direct.slice(0, 28), ratio: Number(r.toFixed(2)), fg: cs.color, bg: 'rgb(' + bg.r + ',' + bg.g + ',' + bg.b + ')' });
  }
  return bad;
})()`;

async function test(name, fn) {
  try { await fn(); passed++; report.push({ name, ok: true }); console.log(`ok ${passed} - ${name}`); }
  catch (e) { report.push({ name, ok: false, error: String(e && e.stack || e) }); console.error(`not ok - ${name}\n${e && e.stack || e}`); throw e; }
}

async function main() {
  const studioPort = await listen(studioServer); studioUrl = `http://127.0.0.1:${studioPort}`;
  const homePort = await listen(homeServer); homeUrl = `http://127.0.0.1:${homePort}`;
  browser = await launchBrowser({ port: 0 });
  const port = browser.port;
  const target = await newTab(port, 'about:blank');
  cdp = await attach(port, target);
  await cdp.send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false });

  await test('Studio FIX-08：恶意 severity/message/location 不执行；CSP 拦截内联脚本', async () => {
    await openStudio('normal', `window.__studio.S.projectAvailable===true && document.querySelectorAll('#issues-list .st-unknown').length>0`);
    await sleep(150);
    const view = await ev(`({
      xss: window.__xss,
      imgs: document.querySelectorAll('#issues-list img').length,
      unknown: document.querySelectorAll('#issues-list .st-unknown').length,
      msgText: document.querySelector('#issues-list .i-msg')?.textContent || '',
      html: document.querySelector('#issues-list .st-unknown')?.outerHTML || ''
    })`);
    assert.equal(view.xss, undefined);
    assert.equal(view.imgs, 0);
    assert.ok(view.unknown >= 1, '未知 severity 应使用安全 fallback 展示');
    assert.ok(view.msgText.includes('<img'), '消息应以可见文本展示原始字符串');
    assert.ok(view.html.includes('&lt;img'), 'fallback 应转义动态标签');
    assert.ok(!view.html.includes('<img'), 'fallback 不得产生真实 img 标签');
    const icon = await ev(`window.__studio.statusIcon('<img src=x onerror="window.__xss=8">')`);
    assert.ok(icon.includes('&lt;img') && !icon.includes('<img') && icon.includes('st-unknown'));
    const csp = await ev(`(async () => {
      window.__csp = undefined;
      const violations = [];
      const onViolation = (e) => violations.push(e.violatedDirective || e.effectiveDirective || 'unknown');
      document.addEventListener('securitypolicyviolation', onViolation);
      const s = document.createElement('script');
      s.textContent = 'window.__csp=1';
      document.head.appendChild(s);
      await new Promise(r => setTimeout(r, 150));
      document.removeEventListener('securitypolicyviolation', onViolation);
      return { flag: window.__csp, violations };
    })()`);
    assert.equal(csp.flag, undefined, 'CSP 必须拦截被注入的内联脚本');
    assert.ok(csp.violations.length >= 1, '应收到 CSP violation 事件');
  });

  await test('Studio FIX-37：键盘选元件/网络/规格/结果，折叠与 pressed 状态同步', async () => {
    await openStudio('normal', `window.__studio.S.projectAvailable===true && document.querySelectorAll('#comp-list button[data-comp]').length>0`);
    const initial = await ev(`({
      canvasRoles: [...document.querySelectorAll('canvas')].map(c => c.getAttribute('role')),
      canvasNames: [...document.querySelectorAll('canvas')].map(c => c.getAttribute('aria-label')),
      searchName: document.getElementById('comp-search').getAttribute('aria-label'),
      mode: [...document.querySelectorAll('.mode-tab')].filter(b => b.getAttribute('aria-pressed')==='true').map(b => b.dataset.mode),
      view: [...document.querySelectorAll('.tb-toggle')].filter(b => b.getAttribute('aria-pressed')==='true').map(b => b.dataset.view),
      headsTag: [...document.querySelectorAll('.lsec-head')].map(h => h.tagName),
      headsExpanded: [...document.querySelectorAll('.lsec-head')].map(h => h.getAttribute('aria-expanded')),
      dialogs: [...document.querySelectorAll('.modal')].map(m => [m.getAttribute('role'), m.getAttribute('aria-modal'), m.getAttribute('aria-labelledby')])
    })`);
    assert.deepEqual(initial.canvasRoles, ['img', 'img']);
    assert.ok(initial.canvasNames.every((v) => v && v.length > 8));
    assert.ok(initial.searchName);
    assert.deepEqual(initial.mode, ['inspect']);
    assert.deepEqual(initial.view, ['single']);
    assert.ok(initial.headsTag.every((t) => t === 'BUTTON'));
    assert.ok(initial.headsExpanded.every((v) => v === 'true'));
    assert.equal(initial.dialogs.length, 3);
    for (const [role, modal, labelledby] of initial.dialogs) {
      assert.equal(role, 'dialog'); assert.equal(modal, 'true'); assert.ok(await ev(`!!document.getElementById(${JSON.stringify(labelledby)})`));
    }

    const comps = await ev(`(() => { const all=[...document.querySelectorAll('#comp-list button[data-comp]')]; return all.slice(0,2).map(e => e.dataset.comp); })()`);
    await focusAndPress('#comp-list button[data-comp]', 'Enter');
    assert.equal(await ev('window.__studio.S.selection[0]?.id'), comps[0]);
    await focusAndPress('#comp-list button[data-comp]:nth-child(2)', ' ');
    assert.equal(await ev('window.__studio.S.selection[0]?.id'), comps[1]);

    const net = await ev(`document.querySelector('#net-list button[data-net]').dataset.net`);
    await focusAndPress('#net-list button[data-net]', 'Enter');
    assert.equal(await ev('window.__studio.S.netName'), net);
    assert.equal(await ev(`document.querySelector('#net-list button[data-net]').getAttribute('aria-pressed')`), 'true');

    await focusAndPress('#spec-list button[data-spec]', 'Enter');
    assert.equal(await ev('window.__studio.S.selSpecIdx'), 0);
    assert.equal(await ev(`document.querySelector('#spec-list .mini-toggle').getAttribute('aria-pressed')`), 'true');
    await focusAndPress('#spec-list .mini-toggle', ' ');
    assert.equal(await ev('window.__studio.S.spec.tests[0].skip'), true);
    assert.equal(await ev(`document.querySelector('#spec-list .mini-toggle').getAttribute('aria-pressed')`), 'false');

    await focusAndPress('.lsec[data-sec="tree"] .lsec-head', 'Enter');
    assert.equal(await ev(`document.querySelector('.lsec[data-sec="tree"]').classList.contains('closed')`), true);
    assert.equal(await ev(`document.querySelector('.lsec[data-sec="tree"] .lsec-head').getAttribute('aria-expanded')`), 'false');
    await focusAndPress('.lsec[data-sec="tree"] .lsec-head', ' ');
    assert.equal(await ev(`document.querySelector('.lsec[data-sec="tree"] .lsec-head').getAttribute('aria-expanded')`), 'true');

    await focusAndPress('.mode-tab[data-mode="tests"]', 'Enter');
    assert.equal(await ev('window.__studio.S.mode'), 'tests');
    assert.equal(await ev(`document.querySelector('.mode-tab[data-mode="tests"]').getAttribute('aria-pressed')`), 'true');
    assert.equal(await ev(`document.querySelector('.mode-tab[data-mode="inspect"]').getAttribute('aria-pressed')`), 'false');

    await focusAndPress('#btn-toggle-left', 'Enter');
    assert.equal(await ev(`document.getElementById('main').classList.contains('no-left')`), true);
    assert.equal(await ev(`document.getElementById('btn-toggle-left').getAttribute('aria-expanded')`), 'false');
    const noLeftGeom = await ev(`({ centerW: Math.round(document.getElementById('center').getBoundingClientRect().width), rightW: Math.round(document.getElementById('rightbar').getBoundingClientRect().width) })`);
    assert.ok(noLeftGeom.centerW > 800 && noLeftGeom.rightW <= 340, '折叠左侧栏后主画布不得被压缩: ' + JSON.stringify(noLeftGeom));
    await focusAndPress('#btn-toggle-right', 'Enter');
    const bothHiddenGeom = await ev(`Math.round(document.getElementById('center').getBoundingClientRect().width)`);
    assert.ok(bothHiddenGeom > 1200, '同时折叠左右栏后主画布应占满视口: ' + bothHiddenGeom);
    await focusAndPress('#btn-toggle-right', ' ');
    await focusAndPress('#btn-toggle-left', ' ');
    assert.equal(await ev(`document.getElementById('btn-toggle-left').getAttribute('aria-expanded')`), 'true');
    await focusAndPress('#btn-toggle-bottom', 'Enter');
    assert.equal(await ev(`document.getElementById('bottom-panel').classList.contains('collapsed')`), true);
    assert.equal(await ev(`document.getElementById('btn-bottom-collapse').getAttribute('aria-expanded')`), 'false');
    await focusAndPress('.btab[data-btab="log"]', 'Enter');
    assert.equal(await ev(`document.querySelector('.btab[data-btab="log"]').getAttribute('aria-pressed')`), 'true');
    assert.equal(await ev(`document.getElementById('bpane-log').classList.contains('active')`), true);
    assert.equal(await ev(`document.getElementById('bottom-panel').classList.contains('collapsed')`), false);

    await focusAndPress('#btn-run', 'Enter');
    await waitFor(`window.__studio.S.results?.overall_status==='PASS' && !!document.querySelector('#result-list button[data-test]')`, 5000, '正常运行结果渲染');
    await focusAndPress('#result-list button[data-test]', 'Enter');
    assert.equal(await ev('window.__studio.S.selTest?.id'), 'T001');
    const runText = await ev(`({toast:document.getElementById('toasts').textContent, log:document.getElementById('log-list').textContent})`);
    assert.ok(!/undefined/.test(runText.toast + runText.log), '成功运行日志与 toast 不应出现 undefined');
    assert.ok(runText.toast.includes('测试完成: PASS'));
  });

  await test('Studio FIX-37：弹窗 dialog/焦点进入/Tab 陷阱/Esc 关闭并归还焦点', async () => {
    await openStudio('normal', `window.__studio.S.projectAvailable===true`);
    // 设置弹窗
    await focusAndPress('#btn-settings', 'Enter');
    assert.equal(await ev(`document.getElementById('modal-settings').hidden`), false);
    assert.equal(await ev(`document.querySelector('#modal-settings .modal').getAttribute('role')`), 'dialog');
    assert.equal(await ev(`document.querySelector('#modal-settings .modal').getAttribute('aria-modal')`), 'true');
    assert.equal(await ev(`document.querySelector('#modal-settings').contains(document.activeElement)`), true);
    const count = await ev(`(() => { const items=window.__studio.modalFocusable(document.getElementById('modal-settings')); items[0].dataset.focusProbe='first'; items[items.length-1].dataset.focusProbe='last'; return items.length; })()`);
    assert.ok(count >= 3);
    assert.equal(await ev(`document.activeElement.dataset.focusProbe`), 'first', '打开后应聚焦弹窗内第一个控件');
    await ev(`document.querySelector('#modal-settings [data-focus-probe="last"]').focus(); true`);
    await press('Tab');
    assert.equal(await ev('document.activeElement.dataset.focusProbe'), 'first', 'Tab 应从最后一个可聚焦控件回绕到第一个');
    await press('Tab', { shift: true });
    assert.equal(await ev('document.activeElement.dataset.focusProbe'), 'last', 'Shift+Tab 应从第一个回绕到最后一个');
    await press('Escape');
    assert.equal(await ev(`document.getElementById('modal-settings').hidden`), true);
    assert.equal(await ev('document.activeElement.id'), 'btn-settings');
    // 规格 JSON 弹窗：进入 textarea；在输入区内 Esc 仍可关闭并归还触发按钮
    await focusAndPress('#btn-spec-json', 'Enter');
    assert.equal(await ev(`document.getElementById('modal-spec').hidden`), false);
    assert.equal(await ev('document.activeElement.id'), 'spec-json');
    await press('Escape');
    assert.equal(await ev(`document.getElementById('modal-spec').hidden`), true);
    assert.equal(await ev('document.activeElement.id'), 'btn-spec-json');
    // 硬件约束弹窗
    await focusAndPress('#btn-hw', 'Enter');
    assert.equal(await ev(`document.getElementById('modal-hw').hidden`), false);
    assert.equal(await ev(`document.querySelector('#modal-hw').contains(document.activeElement)`), true);
    await press('Escape');
    assert.equal(await ev(`document.getElementById('modal-hw').hidden`), true);
    assert.equal(await ev('document.activeElement.id'), 'btn-hw');
  });

  await test('Studio FIX-37/对比度：Chrome 可访问性树无未命名控件；计算样式对比度 ≥ 4.5', async () => {
    await openStudio('normal', `window.__studio.S.projectAvailable===true && !!document.querySelector('#spec-list button[data-spec]')`);
    await cdp.send('Accessibility.enable');
    const unnamed = await axUnnamed();
    assert.deepEqual(unnamed, [], '存在无可访问名称的交互控件');
    const bad = await ev(CONTRAST_JS);
    assert.deepEqual(bad, [], '存在对比度低于 4.5:1 的可见文字');
  });

  await test('Studio FIX-36：api 对非 2xx/非 JSON 抛结构化 ApiError', async () => {
    await openStudio('normal', `window.__studio.S.projectAvailable===true`);
    studio.mode = 'run500';
    const e500 = await ev(`window.__studio.api('/api/run', {}).catch(e => ({name:e.name,status:e.status,code:e.code,message:e.message,data:e.data}))`);
    assert.equal(e500.name, 'ApiError'); assert.equal(e500.status, 500); assert.equal(e500.code, 'boom'); assert.equal(e500.message, '后端故障');
    assert.equal(e500.data.error, 'boom');
    const bad = await ev(`window.__studio.api('/api/invalid_json').catch(e => ({name:e.name,status:e.status,code:e.code,message:e.message}))`);
    assert.equal(bad.name, 'ApiError'); assert.equal(bad.status, 200); assert.equal(bad.code, 'invalid_response'); assert.ok(bad.message.includes('无效'));
  });

  await test('Studio FIX-36：/api/run HTTP 500 只提示失败，不把 error 当结果，不出现 undefined', async () => {
    await openStudio('normal', `window.__studio.S.projectAvailable===true`);
    studio.mode = 'run500';
    const before = studio.runCalls;
    await focusAndPress('#btn-run', 'Enter');
    await waitFor(`window.__studio.S.logs.some(l => l.msg.includes('运行异常'))`, 5000, '运行异常日志');
    await sleep(120);
    const ui = await ev(`({
      results: window.__studio.S.results,
      resultText: document.getElementById('result-list').textContent,
      toast: document.getElementById('toasts').textContent,
      logs: window.__studio.S.logs.map(l => l.msg).join(' | '),
      body: document.body.innerText,
      runDisabled: document.getElementById('btn-run').disabled
    })`);
    assert.equal(studio.runCalls, before + 1);
    assert.equal(ui.results, null);
    assert.ok(ui.resultText.includes('尚未运行'));
    assert.ok(ui.toast.includes('运行失败: 后端故障'));
    assert.ok(ui.toast.includes('运行失败'));
    assert.ok(!ui.toast.includes('undefined'));
    assert.ok(ui.logs.includes('运行异常: 后端故障'));
    assert.ok(!ui.logs.includes('运行完成'));
    assert.ok(!ui.logs.includes('undefined'));
    assert.ok(!ui.body.includes('undefined'));
    assert.equal(ui.runDisabled, false, '正常工程运行失败后仍可重试');
  });

  await test('Studio FIX-36：HTTP 200 的 error 对象不被写入 results/统计；坏 JSON 同样安全', async () => {
    await openStudio('normal', `window.__studio.S.projectAvailable===true`);
    studio.mode = 'run_error_object';
    await focusAndPress('#btn-run', 'Enter');
    await waitFor(`window.__studio.S.logs.some(l => l.msg.includes('结果格式错误'))`, 5000, '错误对象被拒绝');
    await sleep(100);
    let ui = await ev(`({results:window.__studio.S.results, toast:document.getElementById('toasts').textContent, logs:window.__studio.S.logs.map(l=>l.msg).join(' | '), body:document.body.innerText})`);
    assert.equal(ui.results, null);
    assert.ok(ui.toast.includes('运行失败: 结果格式错误'));
    assert.ok(!ui.logs.includes('运行完成'));
    assert.ok(!ui.body.includes('undefined'));
    studio.mode = 'run_bad_json';
    await focusAndPress('#btn-run', 'Enter');
    await waitFor(`window.__studio.S.logs.filter(l => l.msg.includes('运行异常')).length>=2`, 5000, '坏 JSON 被拒绝');
    ui = await ev(`({results:window.__studio.S.results, toast:document.getElementById('toasts').textContent, logs:window.__studio.S.logs.map(l=>l.msg).join(' | '), body:document.body.innerText})`);
    assert.equal(ui.results, null);
    assert.ok(ui.toast.includes('运行失败'));
    assert.ok(!ui.logs.includes('运行完成'));
    assert.ok(!ui.body.includes('undefined'));
  });

  await test('Studio FIX-36：无工程 409 禁用运行/导出并明确返回首页，不发生伪成功', async () => {
    await openStudio('no_project', `window.__studio.S.projectAvailable===false && !document.getElementById('canvas-empty').hidden`);
    await sleep(100);
    const ui = await ev(`({
      runDisabled: document.getElementById('btn-run').disabled,
      exportDisabled: document.getElementById('btn-export').disabled,
      msg: document.getElementById('canvas-empty-msg').textContent,
      homeHidden: document.getElementById('btn-home').hidden,
      homeHref: document.getElementById('btn-home').getAttribute('href'),
      homeText: document.getElementById('btn-home').textContent,
      results: window.__studio.S.results,
      body: document.body.innerText,
      logs: window.__studio.S.logs.map(l => l.msg).join(' | ')
    })`);
    assert.equal(ui.runDisabled, true); assert.equal(ui.exportDisabled, true);
    assert.ok(ui.msg.includes('尚未打开工程') && ui.msg.includes('返回首页'));
    assert.equal(ui.homeHidden, false); assert.equal(ui.homeHref, '/');
    assert.ok(ui.homeText.includes('返回首页'));
    assert.equal(ui.results, null);
    assert.ok(!ui.body.includes('undefined'));
    assert.ok(!ui.body.includes('运行完成'));
    const before = studio.runCalls;
    await ev(`document.getElementById('btn-run').click()`);
    await ev(`window.__studio.runTests()`);
    await sleep(100);
    assert.equal(studio.runCalls, before, '无工程时不应发出 /api/run');
    const after = await ev(`({toast:document.getElementById('toasts').textContent, results:window.__studio.S.results, logs:window.__studio.S.logs.map(l=>l.msg).join(' | ')})`);
    assert.equal(after.results, null);
    assert.ok(after.toast.includes('尚未打开工程'));
    assert.ok(!after.toast.includes('测试完成'));
    assert.ok(!after.logs.includes('运行完成'));
  });

  await test('Studio FIX-36：/api/state 503 显示可操作错误，重试后恢复并重新启用运行/导出', async () => {
    await openStudio('state500', `window.__studio.S.projectAvailable===false && !document.getElementById('canvas-empty').hidden`);
    await sleep(100);
    let ui = await ev(`({
      msg: document.getElementById('canvas-empty-msg').textContent,
      runDisabled: document.getElementById('btn-run').disabled,
      exportDisabled: document.getElementById('btn-export').disabled,
      retryText: document.getElementById('btn-retry').textContent,
      homeHidden: document.getElementById('btn-home').hidden,
      body: document.body.innerText
    })`);
    assert.ok(ui.msg.includes('加载工程失败') && ui.msg.includes('服务暂时不可用') && ui.msg.includes('重试加载'));
    assert.equal(ui.runDisabled, true); assert.equal(ui.exportDisabled, true); assert.equal(ui.homeHidden, true);
    assert.ok(!ui.body.includes('undefined'));
    studio.mode = 'normal';
    await focusAndPress('#btn-retry', 'Enter');
    await waitFor(`window.__studio.S.projectAvailable===true && document.getElementById('canvas-empty').hidden && !document.getElementById('btn-run').disabled && !document.getElementById('btn-export').disabled`, 5000, '重试恢复');
    ui = await ev(`({msg:document.getElementById('project-name').textContent, results:document.getElementById('result-list').textContent, toast:document.getElementById('toasts').textContent})`);
    assert.ok(!ui.msg.includes('undefined'));
    assert.ok(!ui.results.includes('undefined'));
    assert.ok(!ui.toast.includes('undefined'));
    // 导出 HTTP 失败同样不产生 undefined / 伪成功
    studio.mode = 'export500';
    await ev(`window.__studio.S.logs = []; document.getElementById('toasts').textContent = '';`);
    await focusAndPress('#btn-export', 'Enter');
    await waitFor(`window.__studio.S.logs.some(l => l.msg.includes('报告导出失败'))`, 5000, '导出异常日志');
    const ex = await ev(`({toast:document.getElementById('toasts').textContent, logs:window.__studio.S.logs.map(l=>l.msg).join(' | ')})`);
    assert.ok(ex.toast.includes('报告导出失败: 导出服务故障'));
    assert.ok(ex.logs.includes('报告导出失败: 导出服务故障'));
    assert.ok(!ex.toast.includes('undefined') && !ex.logs.includes('undefined'));
    assert.ok(!ex.logs.includes('报告导出:'));
  });

  await test('首页 FIX-36：后端故障显示可操作错误而非永久“检测中”，重试恢复正常', async () => {
    await openHome('down', `!document.getElementById('error-banner').hidden && document.getElementById('env-list').textContent.includes('环境检测失败') && document.getElementById('demo-grid').textContent.includes('加载失败') && document.getElementById('recents-list').textContent.includes('读取失败')`);
    let ui = await ev(`({
      banner: document.getElementById('error-banner').textContent,
      alert: document.getElementById('error-banner').getAttribute('role'),
      visible: !document.getElementById('error-banner').hidden,
      modeBadge: document.getElementById('mode-badge').textContent,
      curProj: document.getElementById('cur-proj').textContent,
      env: document.getElementById('env-list').textContent,
      demos: document.getElementById('demo-grid').textContent,
      recents: document.getElementById('recents-list').textContent,
      runDisabled: document.getElementById('btn-run').disabled,
      enterDisabled: document.getElementById('btn-enter').disabled,
      retryText: document.getElementById('btn-retry-refresh').textContent,
      body: document.body.innerText
    })`);
    assert.equal(ui.visible, true); assert.equal(ui.alert, 'alert');
    assert.ok(ui.banner.includes('重试连接') && ui.banner.includes('本地服务连接失败') && ui.banner.includes('请确认应用仍在运行'));
    assert.equal(ui.modeBadge, '连接失败');
    assert.ok(ui.curProj.includes('读取工程状态失败'));
    assert.ok(ui.env.includes('环境检测失败') && ui.env.includes('首页后端暂不可用'));
    assert.ok(ui.demos.includes('演示案例加载失败') && ui.recents.includes('最近工程读取失败'));
    assert.ok(!ui.env.includes('检测中…'));
    assert.equal(ui.runDisabled, true); assert.equal(ui.enterDisabled, true); assert.equal(ui.retryText, '重试连接');
    assert.ok(!ui.body.includes('undefined'));
    home.mode = 'healthy';
    await focusAndPress('#btn-retry-refresh', 'Enter');
    await waitFor(`document.getElementById('error-banner').hidden && document.getElementById('env-list').textContent.includes('Python') && !document.getElementById('btn-run').disabled && document.getElementById('demo-grid').querySelectorAll('[data-case]').length>0 && !!document.querySelector('#recents-list button.recent-item')`, 5000, '首页重试恢复');
    ui = await ev(`({bannerHidden:document.getElementById('error-banner').hidden, badge:document.getElementById('ver-badge').textContent, modeBadge:document.getElementById('mode-badge').textContent, curProj:document.getElementById('cur-proj').textContent, runDisabled:document.getElementById('btn-run').disabled, demoCards:document.querySelectorAll('#demo-grid .demo-card').length, recentsTag:document.querySelector('#recents-list .recent-item').tagName, body:document.body.innerText})`);
    assert.equal(ui.bannerHidden, true); assert.equal(ui.badge, 'v9.9.9-test'); assert.notEqual(ui.modeBadge, '连接失败');
    assert.ok(ui.curProj.includes('正常案例')); assert.equal(ui.runDisabled, false); assert.equal(ui.demoCards, 3); assert.equal(ui.recentsTag, 'BUTTON');
    assert.ok(!ui.body.includes('undefined'));
    // 正常案例入口：演示打开成功并跳转工作台（不回归）
    const beforeDemo = home.calls.demoOpen;
    await focusAndPress('#demo-grid [data-case="material"]', 'Enter');
    await waitFor(`location.pathname==='/studio' && document.getElementById('home') !== null`, 5000, '正常案例跳转到 /studio');
    assert.equal(home.calls.demoOpen, beforeDemo + 1);
  });

  await test('首页 FIX-36：首页 api 检查非 2xx 抛结构化错误；打开失败显示可操作错误且无 undefined', async () => {
    await openHome('healthy', `!document.getElementById('btn-run').disabled && !!document.querySelector('#demo-grid [data-case]')`);
    const e404 = await ev(`window.__home.api('GET','/launch/api/not-exist').catch(e => ({name:e.name,status:e.status,code:e.code,message:e.message}))`);
    assert.equal(e404.name, 'ApiError'); assert.equal(e404.status, 404); assert.equal(e404.code, 'not_found'); assert.equal(e404.message, '接口不存在');
    home.openError = true;
    await ev(`document.getElementById('open-path').value='C:\\\\not-exist-project'; true`);
    const beforeOpen = home.calls.open;
    await focusAndPress('#btn-open', 'Enter');
    await waitFor(`!document.getElementById('error-banner').hidden && document.getElementById('error-banner').textContent.includes('打开工程失败')`, 5000, '打开失败提示');
    const ui = await ev(`({banner:document.getElementById('error-text').textContent, toast:document.getElementById('toast').textContent, body:document.body.innerText})`);
    assert.equal(home.calls.open, beforeOpen + 1);
    assert.ok(ui.banner.includes('打开工程失败：路径不存在') && ui.banner.includes('请检查路径后重试'));
    assert.ok(ui.toast.includes('打开工程失败：路径不存在'));
    assert.ok(!ui.body.includes('undefined'));
    home.openError = false;
  });

  await test('首页 FIX-37：dropzone Enter/Space 可用，帮助弹窗焦点陷阱/Esc，最近工程为原生按钮', async () => {
    await openHome('healthy', `!document.getElementById('btn-run').disabled && !!document.querySelector('#recents-list button.recent-item')`);
    const dz = await ev(`(() => { const d=document.getElementById('dropzone'); return {role:d.getAttribute('role'), tabindex:d.getAttribute('tabindex'), label:d.getAttribute('aria-label'), describedby:d.getAttribute('aria-describedby'), tag:d.tagName}; })()`);
    assert.equal(dz.role, 'button'); assert.equal(dz.tabindex, '0'); assert.ok(dz.label.includes('工程文件夹')); assert.ok(dz.describedby);
    const before = home.calls.openDialog;
    await focusAndPress('#dropzone', 'Enter');
    await waitFor(`true`, 200);
    await sleep(120);
    assert.equal(home.calls.openDialog, before + 1, 'dropzone Enter 应触发选目录');
    await focusAndPress('#dropzone', ' ');
    await sleep(180);
    assert.equal(home.calls.openDialog, before + 2, 'dropzone Space 应触发选目录');
    // 帮助弹窗
    await focusAndPress('#btn-help', 'Enter');
    assert.equal(await ev(`document.getElementById('modal-help').hidden`), false);
    assert.equal(await ev(`document.querySelector('#modal-help .modal').getAttribute('role')`), 'dialog');
    assert.equal(await ev(`document.querySelector('#modal-help .modal').getAttribute('aria-modal')`), 'true');
    assert.equal(await ev(`document.querySelector('#modal-help').contains(document.activeElement)`), true);
    const focusCount = await ev(`(() => { const m=document.querySelector('#modal-help'); const selector='button:not([disabled]), a[href], area[href], input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'; const a=[...m.querySelectorAll(selector)].filter(e=>!e.closest('[hidden]')); if(a.length===1){a[0].dataset.focusProbe='only';}else{a[0].dataset.focusProbe='first'; a[a.length-1].dataset.focusProbe='last';} return a.length; })()`);
    assert.ok(focusCount >= 1);
    const probe = focusCount === 1 ? 'only' : 'first';
    assert.equal(await ev(`document.activeElement.dataset.focusProbe`), probe, '帮助弹窗打开后应聚焦首控件');
    await press('Tab', { shift: true });
    assert.equal(await ev(`document.activeElement.dataset.focusProbe`), focusCount === 1 ? 'only' : 'last', 'Shift+Tab 应停留在帮助弹窗内');
    await press('Tab');
    assert.equal(await ev(`document.activeElement.dataset.focusProbe`), probe, 'Tab 应停留在帮助弹窗内可聚焦控件');
    await press('Escape');
    assert.equal(await ev(`document.getElementById('modal-help').hidden`), true);
    assert.equal(await ev('document.activeElement.id'), 'btn-help');
    // 关于弹窗 Esc
    await focusAndPress('#btn-about', 'Enter');
    assert.equal(await ev(`document.getElementById('modal-about').hidden`), false);
    assert.equal(await ev(`document.querySelector('#modal-about').contains(document.activeElement)`), true);
    await press('Escape');
    assert.equal(await ev(`document.getElementById('modal-about').hidden`), true);
    assert.equal(await ev('document.activeElement.id'), 'btn-about');
    // 输入框可访问名
    const labels = await ev(`['open-path','cmp-before','cmp-after'].map(id=>document.getElementById(id).getAttribute('aria-label'))`);
    assert.ok(labels.every(x => x && x.length > 2));
  });

  await test('首页 FIX-37/对比度：Chrome 可访问性树无未命名控件；计算样式对比度 ≥ 4.5', async () => {
    await openHome('healthy', `!document.getElementById('btn-run').disabled && !!document.querySelector('#demo-grid .demo-card') && !!document.querySelector('.recent-item')`);
    await sleep(100);
    await cdp.send('Accessibility.enable');
    const unnamed = await axUnnamed();
    assert.deepEqual(unnamed, [], '首页存在无可访问名称的交互控件');
    const bad = await ev(CONTRAST_JS);
    assert.deepEqual(bad, [], '首页存在对比度低于 4.5:1 的可见文字');
  });

  console.log(`\nChromium CDP: ${passed} passed, 0 failed`);
}

try { await main(); }
catch (e) { console.error(`\nChromium CDP FAILED after ${passed} passed`); if (!report.length || report[report.length - 1].ok !== false) console.error(e); process.exitCode = 1; }
finally {
  try { cdp?.close(); } catch { /* ignore */ }
  try { browser?.proc.kill(); } catch { /* ignore */ }
  await sleep(400);
  try { if (browser?.userDataDir) fs.rmSync(browser.userDataDir, { recursive: true, force: true, maxRetries: 5, retryDelay: 150 }); } catch { /* temp cleanup best effort */ }
  await closeServer(studioServer);
  await closeServer(homeServer);
}
