// v0.2.1 Studio 语义 Diff 多板适配 + 键盘可访问性真实 Chrome/CDP 回归（零第三方依赖）。
// 载荷：真实 fixture 经 StudioState.state_payload() 解析出的 before/after IR；
//       semantic_diff 使用按新契约（semantic_key/scope）构造的多板 changes/added/deleted/unexpected。
// 运行：node tests/studio_v021_diff.mjs
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import http from 'node:http';
import net from 'node:net';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { launchBrowser, newTab, attach, sleep } from '../scripts/cdp.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '..');
const STUDIO_STATIC = path.join(ROOT, 'src', 'eprj3_doctor', 'studio_static');
const CSP = "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'";
const MIME = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.svg': 'image/svg+xml', '.ico': 'image/x-icon', '.json': 'application/json; charset=utf-8' };
const report = [];
let passed = 0;

const clone = (o) => JSON.parse(JSON.stringify(o));
const approx = (actual, expected, msg, eps = 1e-6) => assert.ok(Math.abs(actual - expected) <= eps, `${msg}: ${actual} != ${expected}`);

// ── 真实后端解析出的两份真实 IR 载荷（不依赖 fix_contract 新实现即可独立回归前端）──
const py = [
  'import json',
  'import copy',
  'from eprj3_doctor.studio import StudioState',
  'from eprj3_doctor.fix_contract import semantic_diff',
  'out = {}',
  'out["good"] = StudioState("tests/fixtures/good-board/project").state_payload()',
  'out["multi"] = StudioState("tests/fixtures/multiboard-scope/project").state_payload()',
  'before = out["multi"]["before"]',
  'after = copy.deepcopy(before)',
  'r1 = [c for c in after["pcb"]["components"] if c.get("designator") == "R1"]',
  'r1[0]["x_mm"] += 1',
  'r1[1]["x_mm"] += 4',
  'for p in after["pcb"]["pads"]:',
  '    if p.get("component_designator") == "R1":',
  '        p["center_x_mm"] += 1 if p["pcb_uuid"] == r1[0]["pcb_uuid"] else 4',
  'key2 = f"pcb:{r1[1][\'pcb_uuid\']}:components:{r1[1][\'id\']}"',
  'out["real_multi_sd"] = semantic_diff(before, after, allowed_changes=[{"semantic_key": key2, "fields": ["x_mm"]}])',
  'g_before = out["good"]["before"]',
  'g_after = copy.deepcopy(g_before)',
  'gc = next(c for c in g_after["pcb"]["components"] if c.get("designator") == "R1")',
  'gc["x_mm"] += 2',
  'for p in g_after["pcb"]["pads"]:',
  '    if p.get("component_designator") == "R1":',
  '        p["center_x_mm"] += 2',
  'gs = next(c for c in g_after["schematics"]["components"] if c.get("designator") == "R1")',
  'gs["value"] = "X-changed"',
  'out["real_single_sd"] = semantic_diff(g_before, g_after)',
  'print(json.dumps(out, ensure_ascii=False))',
].join('\n');
const rawFixtures = execFileSync(process.env.EPRJ3_PYTHON || 'python', ['-c', py], {
  cwd: ROOT, encoding: 'utf8', maxBuffer: 128 * 1024 * 1024,
  env: { ...process.env, PYTHONPATH: path.join(ROOT, 'src') + path.delimiter + (process.env.PYTHONPATH || ''), PYTHONIOENCODING: 'utf-8', PYTHONUTF8: '1' },
});
const FIX = JSON.parse(rawFixtures);

function compareState(base, semanticDiff, afterMutator = null) {
  const st = clone(base);
  st.meta.mode = 'compare';
  st.after = clone(base.before);
  if (afterMutator) afterMutator(st.after, st.before);
  st.results = null;
  st.diff = { semantic_diff: semanticDiff, verified_fix: null };
  return st;
}

// ── 多板两行：真实双板 fixture 中 PCB1/PCB2 的 R1 原始 id 完全相同 ──
const mBefore = FIX.multi.before;
const r1Board1 = mBefore.pcb.components.find(c => c.designator === 'R1' && c.pcb === 'PCB1');
const r1Board2 = mBefore.pcb.components.find(c => c.designator === 'R1' && c.pcb === 'PCB2');
assert.ok(r1Board1 && r1Board2 && r1Board1.id === r1Board2.id, '双板 fixture 应包含同 raw id 的两颗 R1');
assert.notEqual(r1Board1.pcb_uuid, r1Board2.pcb_uuid);
const pcbScope = (c) => ({ kind: 'pcb', scope_id: c.pcb_uuid, scope_field: 'pcb_uuid', pcb_uuid: c.pcb_uuid, page_uuid: null, board_uuid: c.board_uuid ?? c.raw_board_uuid });
const scope1 = pcbScope(r1Board1);
const scope2 = pcbScope(r1Board2);
const MULTI_SCOPE_MODEL = { multi_board: true, legacy_unscoped: false, raw_object_id_compatible: false };
const scopeKey = (scope, category, raw) => `pcb:${scope.pcb_uuid}:${category}:${raw}`;
const compKey1 = scopeKey(scope1, 'components', r1Board1.id);
const compKey2 = scopeKey(scope2, 'components', r1Board2.id);
const chA = { category: 'components', object_id: r1Board1.id, semantic_key: compKey1, scope: scope1, field: 'x_mm', before: r1Board1.x_mm, after: r1Board1.x_mm + 1 };
const chB = { category: 'components', object_id: r1Board2.id, semantic_key: compKey2, scope: scope2, field: 'x_mm', before: r1Board2.x_mm, after: r1Board2.x_mm + 4 };
const payloadTwoRows = compareState(FIX.multi, {
  projection_version: 3, scope_model: MULTI_SCOPE_MODEL, changes: [chA, chB], unexpected_changes: [clone(chA)],
  added_objects: [], deleted_objects: [], net_topology_equal: true,
});

// ── 多板父子归组 + 增删保留 semantic_key：每板都改动 R1 及 R1 的同一 raw pad id ──
const padBoard1 = mBefore.pcb.pads.find(p => p.component_designator === 'R1' && p.pcb_uuid === r1Board1.pcb_uuid);
const padBoard2 = mBefore.pcb.pads.find(p => p.component_designator === 'R1' && p.pcb_uuid === r1Board2.pcb_uuid);
assert.ok(padBoard1 && padBoard2 && padBoard1.id === padBoard2.id, '双板 fixture 应包含同 raw id 的 R1 焊盘');
const padKey1 = scopeKey(scope1, 'pads', padBoard1.id);
const padKey2 = scopeKey(scope2, 'pads', padBoard2.id);
const otherBoard1 = mBefore.pcb.components.find(c => c.pcb_uuid === r1Board1.pcb_uuid && c.designator !== 'R1' && c.designator);
const otherBoard2 = mBefore.pcb.components.find(c => c.pcb_uuid === r1Board2.pcb_uuid && c.designator !== 'R1' && c.designator);
const addKey = scopeKey(scope1, 'components', otherBoard1.id) + '@added';
const delKey = scopeKey(scope2, 'components', otherBoard2.id) + '@deleted';
const groupedChanges = [
  { category: 'components', object_id: r1Board1.id, semantic_key: compKey1, scope: scope1, field: 'x_mm', before: r1Board1.x_mm, after: r1Board1.x_mm + 1 },
  { category: 'components', object_id: r1Board2.id, semantic_key: compKey2, scope: scope2, field: 'x_mm', before: r1Board2.x_mm, after: r1Board2.x_mm + 3 },
  { category: 'pads', object_id: padBoard1.id, semantic_key: padKey1, scope: scope1, field: 'center_x_mm', before: padBoard1.center_x_mm, after: padBoard1.center_x_mm + 1 },
  { category: 'pads', object_id: padBoard2.id, semantic_key: padKey2, scope: scope2, field: 'center_x_mm', before: padBoard2.center_x_mm, after: padBoard2.center_x_mm + 3 },
];
const payloadGroups = compareState(FIX.multi, {
  projection_version: 3, scope_model: MULTI_SCOPE_MODEL, changes: groupedChanges, unexpected_changes: [
    clone(groupedChanges[2]),
    { category: 'components', object_id: otherBoard1.id, semantic_key: addKey, scope: scope1, field: 'add', before: null, after: otherBoard1.designator },
    { category: 'components', object_id: otherBoard2.id, semantic_key: delKey, scope: scope2, field: 'delete', before: otherBoard2.designator, after: null },
  ],
  added_objects: [{ category: 'components', object_id: otherBoard1.id, designator: otherBoard1.designator + '（新增）', semantic_key: addKey, scope: scope1 }],
  deleted_objects: [{ category: 'components', object_id: otherBoard2.id, designator: otherBoard2.designator + '（删除）', semantic_key: delKey, scope: scope2 }],
  net_topology_equal: true,
});

// ── 正常单板：真实 good-board IR，after 中 R1 与其焊盘同步右移 2mm ──
const gBefore = FIX.good.before;
const gr1 = gBefore.pcb.components.find(c => c.designator === 'R1');
const gpad = gBefore.pcb.pads.find(p => p.component_id === gr1.id);
assert.ok(gr1 && gpad);
const shiftSingle = (after, before) => {
  const c = after.pcb.components.find(x => x.id === gr1.id);
  c.x_mm = gr1.x_mm + 2;
  for (const p of after.pcb.pads) if (p.id === gpad.id) p.center_x_mm = gpad.center_x_mm + 2;
};
const legacyChanges = [
  { category: 'components', object_id: gr1.id, field: 'x_mm', before: gr1.x_mm, after: gr1.x_mm + 2 },
  { category: 'pads', object_id: gpad.id, field: 'center_x_mm', before: gpad.center_x_mm, after: gpad.center_x_mm + 2 },
];
const payloadSingleLegacy = compareState(FIX.good, {
  projection_version: 2, changes: legacyChanges, unexpected_changes: [clone(legacyChanges[0])],
  added_objects: [], deleted_objects: [], net_topology_equal: true,
}, shiftSingle);
const goodScope = pcbScope(gr1);
const goodCompKey = scopeKey(goodScope, 'components', gr1.id);
const goodPadKey = scopeKey(goodScope, 'pads', gpad.id);
const scopedChanges = [
  { ...clone(legacyChanges[0]), semantic_key: goodCompKey, scope: goodScope },
  { ...clone(legacyChanges[1]), semantic_key: goodPadKey, scope: goodScope },
];
const payloadSingleScoped = compareState(FIX.good, {
  projection_version: 3, scope_model: { multi_board: false, legacy_unscoped: false, raw_object_id_compatible: true }, changes: scopedChanges, unexpected_changes: [clone(scopedChanges[0])],
  added_objects: [], deleted_objects: [], net_topology_equal: true,
}, shiftSingle);
// ── 不加人工语义字段：直接使用 fix_contract.semantic_diff 对真实双板 IR 的修改输出 ──
const payloadRealMulti = compareState(FIX.multi, FIX.real_multi_sd, (after) => {
  for (const c of after.pcb.components) {
    if (c.designator !== 'R1') continue;
    c.x_mm += c.pcb_uuid === r1Board1.pcb_uuid ? 1 : 4;
  }
  for (const p of after.pcb.pads) {
    if (p.component_designator !== 'R1') continue;
    p.center_x_mm += p.pcb_uuid === r1Board1.pcb_uuid ? 1 : 4;
  }
});
const payloadRealSingle = compareState(FIX.good, FIX.real_single_sd, (after) => {
  const c = after.pcb.components.find(x => x.designator === 'R1');
  c.x_mm += 2;
  for (const p of after.pcb.pads) if (p.component_designator === 'R1') p.center_x_mm += 2;
  const s = after.schematics.components.find(x => x.designator === 'R1');
  s.value = 'X-changed';
});

// ── 本地 HTTP：真实静态资源 + 按用例切换的状态载荷 ──
const studio = { payload: null };
const studioServer = http.createServer((req, res) => {
  const u = new URL(req.url, 'http://127.0.0.1');
  const p = u.pathname;
  if (p === '/api/state') {
    const body = Buffer.from(JSON.stringify(studio.payload), 'utf8');
    res.writeHead(200, { 'Content-Type': 'application/json; charset=utf-8', 'Content-Length': body.length, 'Cache-Control': 'no-store' });
    return res.end(body);
  }
  if (p === '/' || p === '/index.html') {
    const file = path.join(STUDIO_STATIC, 'index.html');
    res.writeHead(200, { 'Content-Type': MIME['.html'], 'Content-Length': fs.statSync(file).size, 'Cache-Control': 'no-store', 'Content-Security-Policy': CSP });
    return fs.createReadStream(file).pipe(res);
  }
  if (p.startsWith('/static/')) {
    const file = path.resolve(STUDIO_STATIC, p.slice('/static/'.length));
    if (!file.startsWith(path.resolve(STUDIO_STATIC) + path.sep) || !fs.existsSync(file) || !fs.statSync(file).isFile()) {
      res.writeHead(404); return res.end();
    }
    res.writeHead(200, { 'Content-Type': MIME[path.extname(file).toLowerCase()] || 'application/octet-stream', 'Content-Length': fs.statSync(file).size, 'Cache-Control': 'no-store' });
    return fs.createReadStream(file).pipe(res);
  }
  res.writeHead(404, { 'Content-Type': 'text/plain' }); res.end('not found');
});
function listen(server) {
  return new Promise((resolve, reject) => { server.on('error', reject); server.listen(0, '127.0.0.1', () => resolve(server.address().port)); });
}
function getFreePort() {
  return new Promise((resolve, reject) => {
    const s = net.createServer();
    s.on('error', reject);
    s.listen(0, '127.0.0.1', () => { const p = s.address().port; s.close(() => resolve(p)); });
  });
}

let browser = null, cdp = null, studioUrl = '', caseNo = 0;
const pageErrors = [];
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
  await sleep(70);
  await cdp.send('Input.dispatchKeyEvent', { type: 'keyUp', ...base });
  await sleep(90);
}
async function openStudio(payload, readyExpr, label) {
  studio.payload = payload;
  const id = ++caseNo;
  await cdp.send('Page.navigate', { url: `${studioUrl}/?case=${id}` });
  await waitFor(`location.search==='?case=${id}' && !!window.__studio && window.__studio.S.projectAvailable===true`, 10000, `Studio 载荷就绪: ${label}`);
  await waitFor(readyExpr, 10000, `Diff 行渲染: ${label}`);
  await sleep(120);
  assert.deepEqual(pageErrors, [], `页面不应有未捕获异常: ${label}`);
}
async function activeInfo() {
  return ev(`(() => { const a=document.activeElement; if(!a) return null; return { tag:a.tagName, id:a.id||'', diff:a.dataset ? (a.dataset.diff ?? null) : null, toggle:a.dataset ? (a.dataset.diffToggle ?? null) : null, cls:String(a.className||'') }; })()`);
}
// 仅用真实 Tab 键：先聚焦 DOM 中目标前一个可见可聚焦控件，再按一次 Tab 命中目标。
async function tabOnceTo(selector) {
  const info = await ev(`(() => {
    const F='button:not([disabled]), a[href], area[href], input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';
    const all=[...document.querySelectorAll(F)].filter(el => !el.disabled && !el.closest('[hidden]') && el.getClientRects().length>0);
    const target=document.querySelector(${JSON.stringify(selector)});
    const idx=all.indexOf(target);
    if (idx<=0) return { ok:false, idx, total:all.length };
    const prev=all[idx-1]; prev.focus();
    return { ok:document.activeElement===prev, idx, total:all.length, prevId:prev.id||'', prevTag:prev.tagName };
  })()`);
  assert.equal(info.ok, true, `找不到目标前的可见可聚焦控件: ${selector}`);
  await press('Tab');
  return activeInfo();
}
async function axUnnamed() {
  const { nodes } = await cdp.send('Accessibility.getFullAXTree');
  const roles = new Set(['button', 'textbox', 'searchbox', 'checkbox', 'combobox', 'slider', 'link', 'tab']);
  return nodes.filter(n => !n.ignored && roles.has(n.role?.value) && !(n.name?.value || '').trim()).map(n => ({ role: n.role.value, nodeId: n.nodeId }));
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
    if (r < 4.5) bad.push({ tag: el.tagName, cls: String(el.className).slice(0, 48), text: direct.slice(0, 28), ratio: Number(r.toFixed(2)), fg: cs.color, bg: 'rgb(' + bg.r + ',' + bg.g + ',' + bg.b + ')' });
  }
  return bad;
})()`;

async function test(name, fn) {
  try { await fn(); passed++; report.push({ name, ok: true }); console.log(`ok ${passed} - ${name}`); }
  catch (e) { report.push({ name, ok: false, error: String(e && e.stack || e) }); console.error(`not ok - ${name}\n${e && e.stack || e}`); throw e; }
}

async function main() {
  const port = await listen(studioServer); studioUrl = `http://127.0.0.1:${port}`;
  browser = await launchBrowser({ port: await getFreePort() });
  cdp = await attach(browser.port, await newTab(browser.port, 'about:blank'));
  cdp.on('Runtime.exceptionThrown', (p) => pageErrors.push(p.exceptionDetails?.exception?.description || p.exceptionDetails?.text || 'unknown exception'));
  await cdp.send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false });

  await test('Studio v0.2.1：双板同 raw id/同字段按 semantic_key 分两行，非预期逐行准确，raw-id 映射停用', async () => {
    await openStudio(payloadTwoRows, `window.__studio.S.mode==='compare' && document.querySelectorAll('#inspector .diff-row').length===2`, 'multi-two-rows');
    const view = await ev(`(() => {
      const S=window.__studio.S;
      return {
        multi:S.diffMultiScope,
        entries:S.diffEntries.map(e => ({key:e.key, category:e.category, raw:e.object_id, semantic_key:e.semantic_key, scope:e.scope, scopeLabel:e.scopeLabel, unexpected:e.unexpected, designator:e.designator, kind:e.kind, fields:e.fields, disp:e.disp, suppressed:e.mappingSuppressed, hasFrom:e.from!==undefined, hasTo:e.to!==undefined, hasBboxBefore:e.bboxBefore!==undefined, hasBboxAfter:e.bboxAfter!==undefined })),
        rows:[...document.querySelectorAll('#inspector .diff-row')].map(b => ({ tag:b.tagName, type:b.getAttribute('type'), role:b.getAttribute('role'), pressed:b.getAttribute('aria-pressed'), label:b.getAttribute('aria-label'), text:b.textContent.replace(/\\s+/g,' ').trim(), key:b.dataset.diffKey, tabIndex:b.tabIndex, width:b.getBoundingClientRect().width })),
      };
    })()`);
    assert.equal(view.multi, true);
    assert.equal(view.entries.length, 2, '两条同 id 变更不能被合并为一条');
    assert.deepEqual(view.entries.map(e => e.raw), [r1Board1.id, r1Board1.id]);
    assert.deepEqual(view.entries.map(e => e.semantic_key), [compKey1, compKey2]);
    assert.deepEqual(view.entries.map(e => e.key), [`components|${compKey1}`, `components|${compKey2}`]);
    assert.deepEqual(view.entries.map(e => e.scopeLabel).map(s => s.split(' · ')[0]), ['PCB1', 'PCB2']);
    assert.deepEqual(view.entries.map(e => e.unexpected), [true, false], '非预期集合必须按 semantic_key+field 匹配，不能因 raw id 相同串到另一板');
    assert.ok(view.entries.every(e => e.designator === r1Board1.id), '多板作用域不得用另一板 raw-id 映射出位号 R1');
    assert.ok(view.entries.every(e => e.disp !== undefined && e.disp > 0), '数值位移仍可由 Diff 字段直接展示');
    assert.ok(view.entries.every(e => e.suppressed && !e.hasFrom && !e.hasTo && !e.hasBboxBefore && !e.hasBboxAfter), '多板作用域 row 不应带 raw scene bbox/坐标');
    assert.equal(view.rows.length, 2);
    assert.ok(view.rows.every(r => r.tag === 'BUTTON' && r.type === 'button' && r.role === null && r.tabIndex === 0 && r.width > 0), 'Diff 行应为真实可见的原生 button');
    assert.ok(view.rows.every(r => r.pressed === 'false' && r.label && r.label.length > 8));
    assert.ok(view.rows[0].text.includes('非预期') && view.rows[0].text.includes('PCB1') && view.rows[0].text.includes('x_mm'));
    assert.ok(view.rows[1].text.includes('变更') && !view.rows[1].text.includes('非预期'));
    assert.ok(view.rows[1].text.includes('PCB2') && view.rows[1].text.includes('x_mm'));
    assert.notEqual(view.rows[0].text, view.rows[1].text, '两行应展示各自字段值/作用域');
    assert.ok(view.rows[0].label.includes('非预期') && view.rows[0].label.includes('PCB1'));
    assert.ok(view.rows[1].label.includes('变更') && view.rows[1].label.includes('PCB2'));
    assert.ok(view.rows.every(r => r.key.includes('|pcb:')));
  });

  await test('Studio v0.2.1：多板 Diff 原生键盘链路 Tab→Enter→Tab→Space，aria-pressed 同步，不跨板选中/画箭头', async () => {
    await openStudio(payloadTwoRows, `window.__studio.S.mode==='compare' && document.querySelectorAll('#inspector .diff-row').length===2`, 'multi-keyboard');
    const v0 = await ev(`({cx:window.__studio.view.cx, cy:window.__studio.view.cy, scale:window.__studio.view.scale})`);
    let act = await tabOnceTo('#inspector [data-diff="0"]');
    assert.equal(act.diff, '0'); assert.equal(act.tag, 'BUTTON');
    await press('Enter');
    const afterEnter = await ev(`(() => {
      const S=window.__studio.S, o=window.__studio.opts.overlays, rows=[...document.querySelectorAll('#inspector .diff-row')], a=document.activeElement;
      return { selKey:S.selDiff?.key, pressed:rows.map(r=>r.getAttribute('aria-pressed')), activeDiff:a?.dataset?.diff ?? null, activeTag:a?.tagName ?? '', selection:S.selection.length, arrows:o.arrows.length, ghosts:o.ghosts.length, marks:o.marks.length, rings:o.rings.length, cx:window.__studio.view.cx, cy:window.__studio.view.cy, scale:window.__studio.view.scale };
    })()`);
    assert.equal(afterEnter.selKey, `components|${compKey1}`);
    assert.deepEqual(afterEnter.pressed, ['true', 'false']);
    assert.equal(afterEnter.activeTag, 'BUTTON'); assert.equal(afterEnter.activeDiff, '0');
    assert.equal(afterEnter.selection, 0, '多板 scoped raw id 不应写入 selection');
    assert.equal(afterEnter.arrows + afterEnter.ghosts + afterEnter.marks + afterEnter.rings, 0, '多板选中不应画任何跨板叠加');
    assert.deepEqual({ cx: afterEnter.cx, cy: afterEnter.cy, scale: afterEnter.scale }, v0, '多板语义行选择不移动共享视口');
    await press('Tab');
    act = await activeInfo();
    assert.equal(act.diff, '1', '第一次 Enter 后焦点应归还语义行，继续 Tab 到下一行');
    await press(' ');
    const afterSpace = await ev(`(() => {
      const S=window.__studio.S, o=window.__studio.opts.overlays, rows=[...document.querySelectorAll('#inspector .diff-row')], a=document.activeElement;
      return { selKey:S.selDiff?.key, pressed:rows.map(r=>r.getAttribute('aria-pressed')), activeDiff:a?.dataset?.diff ?? null, activeTag:a?.tagName ?? '', selection:S.selection.length, arrows:o.arrows.length, ghosts:o.ghosts.length, marks:o.marks.length, rings:o.rings.length, cx:window.__studio.view.cx, cy:window.__studio.view.cy, scale:window.__studio.view.scale };
    })()`);
    assert.equal(afterSpace.selKey, `components|${compKey2}`);
    assert.deepEqual(afterSpace.pressed, ['false', 'true']);
    assert.equal(afterSpace.activeTag, 'BUTTON'); assert.equal(afterSpace.activeDiff, '1');
    assert.equal(afterSpace.selection, 0);
    assert.equal(afterSpace.arrows + afterSpace.ghosts + afterSpace.marks + afterSpace.rings, 0);
    assert.deepEqual({ cx: afterSpace.cx, cy: afterSpace.cy, scale: afterSpace.scale }, v0);
    // 差异叠加视图：所有条目都没有可信坐标，仍必须 0 箭头/幽灵。
    const viewKey = await ev(`(() => { const b=document.querySelector('#view-btns .tb-toggle[data-view="overlay"]'); if(!b || b.disabled) return null; return b.tagName+':'+b.dataset.view; })()`);
    assert.equal(viewKey, 'BUTTON:overlay');
    await ev(`document.querySelector('#view-btns .tb-toggle[data-view="overlay"]').focus(); true`);
    await press('Enter');
    const overlay = await ev(`(() => { const S=window.__studio.S, o=window.__studio.opts.overlays; const cv=window.__studio.cvAfter(); return { view:S.view, arrows:o.arrows.length, ghosts:o.ghosts.length, marks:o.marks.length, rings:o.rings.length, cvArrows:cv.overlays?.arrows?.length ?? 0, cvGhosts:cv.overlays?.ghosts?.length ?? 0 }; })()`);
    assert.equal(overlay.view, 'overlay');
    assert.deepEqual({ arrows: overlay.arrows, ghosts: overlay.ghosts, marks: overlay.marks, rings: overlay.rings, cvArrows: overlay.cvArrows, cvGhosts: overlay.cvGhosts }, { arrows: 0, ghosts: 0, marks: 0, rings: 0, cvArrows: 0, cvGhosts: 0 });
  });

  await test('Studio v0.2.1：多板变更按 scope 各自归组关联焊盘；增删保留 semantic_key；Expand 键盘 Enter/Space 与 aria-expanded/pressed 同步', async () => {
    await openStudio(payloadGroups, `window.__studio.S.mode==='compare' && document.querySelectorAll('#inspector .diff-row').length===6 && document.querySelectorAll('#inspector .diff-group').length===2`, 'multi-groups');
    const initial = await ev(`(() => {
      const S=window.__studio.S;
      return {
        multi:S.diffMultiScope, open:S.diffOpen.size,
        entries:S.diffEntries.map(e => ({key:e.key,type:e.type,semantic_key:e.semantic_key,raw:e.object_id,scopeLabel:e.scopeLabel,unexpected:e.unexpected,kind:e.kind,suppressed:e.mappingSuppressed,designator:e.designator})),
        groups:[...document.querySelectorAll('#inspector .diff-group')].map(g => ({ idx:g.dataset.diffGroup, rows:[...g.querySelectorAll('[data-diff]')].map(r=>r.dataset.diff), childHidden:g.querySelector('.grp-children').hidden, expanded:g.querySelector('[data-diff-toggle]').getAttribute('aria-expanded'), controls:g.querySelector('[data-diff-toggle]').getAttribute('aria-controls'), targetExists:!!g.querySelector('#'+g.querySelector('[data-diff-toggle]').getAttribute('aria-controls')), toggleTag:g.querySelector('[data-diff-toggle]').tagName, toggleLabel:g.querySelector('[data-diff-toggle]').getAttribute('aria-label') })),
        buttons:[...document.querySelectorAll('#inspector [data-diff-toggle]')].map(b => ({ tag:b.tagName, type:b.getAttribute('type'), expanded:b.getAttribute('aria-expanded'), label:b.getAttribute('aria-label'), tabIndex:b.tabIndex })),
      };
    })()`);
    assert.equal(initial.multi, true); assert.equal(initial.open, 0);
    assert.equal(initial.entries.length, 6);
    assert.deepEqual(initial.entries.map(e => e.semantic_key), [compKey1, compKey2, padKey1, padKey2, addKey, delKey]);
    assert.deepEqual(initial.entries.map(e => e.type), ['changed', 'changed', 'changed', 'changed', 'added', 'deleted']);
    assert.deepEqual(initial.entries.map(e => e.scopeLabel.split(' · ')[0]), ['PCB1', 'PCB2', 'PCB1', 'PCB2', 'PCB1', 'PCB2']);
    assert.deepEqual(initial.entries.map(e => e.unexpected), [false, false, true, false, true, true], '非预期仅按 semantic_key+field 命中 PCB1 焊盘行与未获白名单的增删行');
    assert.equal(initial.entries[4].raw, otherBoard1.id);
    assert.equal(initial.entries[5].raw, otherBoard2.id);
    assert.ok(initial.entries[4].designator.includes('新增') && initial.entries[5].designator.includes('删除'));
    assert.ok(initial.entries.every(e => e.suppressed));
    assert.equal(initial.groups.length, 2);
    assert.deepEqual(initial.groups.map(g => g.idx), ['0', '1']);
    assert.deepEqual(initial.groups[0].rows, ['0', '2'], '第一个父行只包住 PCB1 的 R1 焊盘');
    assert.deepEqual(initial.groups[1].rows, ['1', '3'], '第二个父行只包住 PCB2 的 R1 焊盘');
    assert.ok(initial.groups.every(g => g.childHidden && g.expanded === 'false' && g.controls === `diff-children-${g.idx}` && g.targetExists && g.toggleTag === 'BUTTON'));
    assert.ok(initial.buttons.every(b => b.tag === 'BUTTON' && b.type === 'button' && b.expanded === 'false' && b.tabIndex === 0 && /^展开 /.test(b.label) && b.label.includes('1 条关联焊盘')));
    // Tab 到第一个展开按钮；Enter 展开；Space 折叠；再 Enter 展开并 Tab 进入父行→同 scope 子行。
    let act = await tabOnceTo('#inspector [data-diff-toggle="0"]');
    assert.equal(act.toggle, '0'); assert.equal(act.tag, 'BUTTON');
    await press('Enter');
    const opened = await ev(`(() => {
      const S=window.__studio.S, a=document.activeElement, gs=[...document.querySelectorAll('#inspector .diff-group')];
      return { activeToggle:a?.dataset?.diffToggle ?? null, activeTag:a?.tagName ?? '', open:[...S.diffOpen], expanded:gs.map(g=>g.querySelector('[data-diff-toggle]').getAttribute('aria-expanded')), hidden:gs.map(g=>g.querySelector('.grp-children').hidden), labels:gs.map(g=>g.querySelector('[data-diff-toggle]').getAttribute('aria-label')), glyphs:gs.map(g=>g.querySelector('.diff-expand-glyph').textContent), visibleChild:gs[0].querySelector('[data-diff="2"]').getClientRects().length>0, otherChildVisible:document.querySelector('[data-diff="3"]').getClientRects().length>0 };
    })()`);
    assert.equal(opened.activeTag, 'BUTTON'); assert.equal(opened.activeToggle, '0', 'Enter 展开后焦点留在展开按钮');
    assert.deepEqual(opened.open, [`components|${compKey1}`]);
    assert.deepEqual(opened.expanded, ['true', 'false']); assert.deepEqual(opened.hidden, [false, true]);
    assert.ok(opened.labels[0].startsWith('折叠 ') && opened.glyphs[0] === '▾');
    assert.ok(opened.labels[1].startsWith('展开 ') && opened.glyphs[1] === '▸');
    assert.equal(opened.visibleChild, true); assert.equal(opened.otherChildVisible, false, '只展开同作用域的父组，另一板组仍折叠');
    await press(' ');
    const closed = await ev(`(() => { const S=window.__studio.S, a=document.activeElement, g=document.querySelector('#inspector [data-diff-toggle="0"]'); const box=document.getElementById(g.getAttribute('aria-controls')); return { activeToggle:a?.dataset?.diffToggle ?? null, activeTag:a?.tagName ?? '', open:[...S.diffOpen], expanded:g.getAttribute('aria-expanded'), hidden:box.hidden, label:g.getAttribute('aria-label'), glyph:g.querySelector('.diff-expand-glyph').textContent, visibleChild:box.querySelector('[data-diff="2"]').getClientRects().length>0 }; })()`);
    assert.equal(closed.activeTag, 'BUTTON'); assert.equal(closed.activeToggle, '0', 'Space 折叠后焦点仍在展开按钮');
    assert.deepEqual(closed.open, []); assert.equal(closed.expanded, 'false'); assert.equal(closed.hidden, true);
    assert.ok(closed.label.startsWith('展开 ')); assert.equal(closed.glyph, '▸'); assert.equal(closed.visibleChild, false);
    await press('Enter');
    await press('Tab');
    act = await activeInfo();
    assert.equal(act.diff, '0'); assert.equal(act.tag, 'BUTTON');
    await press('Tab');
    act = await activeInfo();
    assert.equal(act.diff, '2', '展开后 Tab 应从父行进入本组可见子行'); assert.equal(act.tag, 'BUTTON');
    await press(' ');
    const childSel = await ev(`(() => {
      const S=window.__studio.S, o=window.__studio.opts.overlays, a=document.activeElement, rows=[...document.querySelectorAll('#inspector .diff-row')], g=document.querySelector('#inspector [data-diff-toggle="0"]'), box=document.getElementById(g.getAttribute('aria-controls'));
      return { selKey:S.selDiff?.key, activeDiff:a?.dataset?.diff ?? null, activeTag:a?.tagName ?? '', activeLabel:a?.getAttribute('aria-label') || '', pressed:Object.fromEntries(rows.map(r=>[r.dataset.diff,r.getAttribute('aria-pressed')])), open:[...S.diffOpen], expanded:g.getAttribute('aria-expanded'), hidden:box.hidden, selection:S.selection.length, arrows:o.arrows.length, ghosts:o.ghosts.length, marks:o.marks.length, rings:o.rings.length };
    })()`);
    assert.equal(childSel.selKey, `pads|${padKey1}`);
    assert.equal(childSel.activeTag, 'BUTTON'); assert.equal(childSel.activeDiff, '2');
    assert.ok(childSel.activeLabel.includes('非预期') && childSel.activeLabel.includes('PCB1') && childSel.activeLabel.includes('仅选择语义行'));
    assert.deepEqual(childSel.pressed, { '0': 'false', '2': 'true', '1': 'false', '3': 'false', '4': 'false', '5': 'false' });
    assert.deepEqual(childSel.open, [`components|${compKey1}`]); assert.equal(childSel.expanded, 'true'); assert.equal(childSel.hidden, false, '选中子行重渲染后展开状态保持');
    assert.equal(childSel.selection, 0);
    assert.equal(childSel.arrows + childSel.ghosts + childSel.marks + childSel.rings, 0);
  });

  await test('Studio v0.2.1：正常单板旧载荷回退兼容，仍按 raw-id 映射并可键盘展开/选中/定位且画箭头', async () => {
    await openStudio(payloadSingleLegacy, `window.__studio.S.mode==='compare' && document.querySelectorAll('#inspector .diff-row').length===2 && document.querySelectorAll('#inspector .diff-group').length===1`, 'single-legacy');
    const base = await ev(`(() => {
      const S=window.__studio.S, o=window.__studio.opts.overlays;
      return {
        multi:S.diffMultiScope,
        entries:S.diffEntries.map(e => ({key:e.key,kind:e.kind,semantic_key:e.semantic_key,designator:e.designator,unexpected:e.unexpected,suppressed:e.mappingSuppressed,hasFrom:!!e.from,hasTo:!!e.to,hasBboxBefore:!!e.bboxBefore,hasBboxAfter:!!e.bboxAfter,from:e.from,to:e.to,disp:e.disp})),
        group:[...document.querySelectorAll('#inspector .diff-group')].map(g=>({rows:[...g.querySelectorAll('[data-diff]')].map(r=>r.dataset.diff),childHidden:g.querySelector('.grp-children').hidden,expanded:g.querySelector('[data-diff-toggle]').getAttribute('aria-expanded')})),
        arrows:o.arrows.length, ghosts:o.ghosts.length,
      };
    })()`);
    assert.equal(base.multi, false, '旧单板载荷无 semantic_key/scope 应走兼容路径');
    assert.deepEqual(base.entries.map(e => e.key), [`components|${gr1.id}`, `pads|${gpad.id}`]);
    assert.ok(base.entries.every(e => e.semantic_key === null && !e.suppressed && e.hasFrom && e.hasTo && e.hasBboxBefore && e.hasBboxAfter));
    assert.deepEqual(base.entries.map(e => e.designator), ['R1', 'R1']);
    assert.deepEqual(base.entries.map(e => e.unexpected), [true, false]);
    approx(base.entries[0].disp, 2, '器件位移应由真实 before/after 坐标推导'); approx(base.entries[1].disp, 2, '焊盘位移应由真实 before/after 坐标推导');
    approx(base.entries[0].from[0], gr1.x_mm, '器件 from.x'); approx(base.entries[0].to[0], gr1.x_mm + 2, '器件 to.x');
    approx(base.entries[1].from[0], gpad.center_x_mm, '焊盘 from.x'); approx(base.entries[1].to[0], gpad.center_x_mm + 2, '焊盘 to.x');
    assert.deepEqual(base.group, [{ rows: ['0', '1'], childHidden: true, expanded: 'false' }]);
    let act = await tabOnceTo('#inspector [data-diff-toggle="0"]');
    assert.equal(act.toggle, '0');
    await press('Enter');
    await press('Tab');
    act = await activeInfo(); assert.equal(act.diff, '0'); assert.equal(act.tag, 'BUTTON');
    await press('Enter');
    const compSel = await ev(`(() => {
      const S=window.__studio.S, o=window.__studio.opts.overlays, a=document.activeElement, cv=window.__studio.cvAfter(), view=window.__studio.view;
      return {selKey:S.selDiff?.key, activeDiff:a?.dataset?.diff ?? null, activeTag:a?.tagName ?? '', pressed:[...document.querySelectorAll('#inspector .diff-row')].map(r=>r.getAttribute('aria-pressed')), selection:S.selection, arrows:o.arrows, ghosts:o.ghosts.length, cvArrows:cv.overlays?.arrows?.length ?? 0, open:[...S.diffOpen], cx:view.cx, cy:view.cy};
    })()`);
    assert.equal(compSel.selKey, `components|${gr1.id}`); assert.equal(compSel.activeTag, 'BUTTON'); assert.equal(compSel.activeDiff, '0');
    assert.deepEqual(compSel.pressed, ['true', 'false']); assert.deepEqual(compSel.selection, [{ kind: 'component', id: gr1.id }]);
    assert.equal(compSel.arrows.length, 1); assert.equal(compSel.cvArrows, 1); assert.equal(compSel.ghosts, 1, '单板器件选择应显示原位幽灵与位移箭头');
    approx(compSel.arrows[0].from[0], gr1.x_mm, '箭头起于基点'); approx(compSel.arrows[0].to[0], gr1.x_mm + 2, '箭头止于修改点');
    assert.ok(compSel.arrows[0].label.includes('2.000mm'));
    approx(compSel.cx, gr1.x_mm + 2, '选择后视口定位到修改后器件 x'); approx(compSel.cy, gr1.y_mm, '选择后视口定位到修改后器件 y');
    assert.deepEqual(compSel.open, [`components|${gr1.id}`], '选中父行重渲染后展开状态保持');
    await press('Tab');
    act = await activeInfo(); assert.equal(act.diff, '1', '父行选择后展开的焊盘子行仍可继续 Tab 进入');
    await press(' ');
    const padSel = await ev(`(() => {
      const S=window.__studio.S, o=window.__studio.opts.overlays, a=document.activeElement;
      return {selKey:S.selDiff?.key, activeDiff:a?.dataset?.diff ?? null, activeTag:a?.tagName ?? '', pressed:[...document.querySelectorAll('#inspector .diff-row')].map(r=>r.getAttribute('aria-pressed')), selection:S.selection, arrows:o.arrows, ghosts:o.ghosts.length, open:[...S.diffOpen]};
    })()`);
    assert.equal(padSel.selKey, `pads|${gpad.id}`); assert.equal(padSel.activeTag, 'BUTTON'); assert.equal(padSel.activeDiff, '1');
    assert.deepEqual(padSel.pressed, ['false', 'true']); assert.deepEqual(padSel.selection, [{ kind: 'pad', id: gpad.id }]);
    assert.equal(padSel.arrows.length, 1); assert.equal(padSel.ghosts, 1);
    approx(padSel.arrows[0].from[0], gpad.center_x_mm, '焊盘箭头起点'); approx(padSel.arrows[0].to[0], gpad.center_x_mm + 2, '焊盘箭头终点');
    assert.deepEqual(padSel.open, [`components|${gr1.id}`]);
  });

  await test('Studio v0.2.1：正常单板新契约（有唯一 semantic_key/scope）不回归，仍然映射/定位/分组', async () => {
    await openStudio(payloadSingleScoped, `window.__studio.S.mode==='compare' && document.querySelectorAll('#inspector .diff-row').length===2 && document.querySelectorAll('#inspector .diff-group').length===1`, 'single-scoped');
    const state = await ev(`(() => {
      const S=window.__studio.S, o=window.__studio.opts.overlays, rows=[...document.querySelectorAll('#inspector .diff-row')];
      return { multi:S.diffMultiScope, entries:S.diffEntries.map(e=>({key:e.key,semantic_key:e.semantic_key,scopeLabel:e.scopeLabel,raw:e.object_id,designator:e.designator,unexpected:e.unexpected,suppressed:e.mappingSuppressed,hasFrom:!!e.from,hasTo:!!e.to,hasBboxBefore:!!e.bboxBefore,hasBboxAfter:!!e.bboxAfter,disp:e.disp})), arrows:o.arrows.length, ghosts:o.ghosts.length, rows:rows.map(r=>({diff:r.dataset.diff,text:r.textContent.replace(/\\s+/g,' ').trim(),pressed:r.getAttribute('aria-pressed')})), group:{rows:[...document.querySelectorAll('#inspector .diff-group [data-diff]')].map(r=>r.dataset.diff), childHidden:document.querySelector('#inspector .diff-group .grp-children').hidden} };
    })()`);
    assert.equal(state.multi, false, '单一 PCB 作用域的单板载荷不应被误判为多板');
    assert.deepEqual(state.entries.map(e => e.semantic_key), [goodCompKey, goodPadKey]);
    assert.deepEqual(state.entries.map(e => e.key), [`components|${goodCompKey}`, `pads|${goodPadKey}`]);
    assert.ok(state.entries.every(e => e.scopeLabel.includes('PCB1') && !e.suppressed && e.hasFrom && e.hasTo && e.hasBboxBefore && e.hasBboxAfter));
    assert.deepEqual(state.entries.map(e => e.designator), ['R1', 'R1']);
    assert.deepEqual(state.entries.map(e => e.raw), [gr1.id, gpad.id]);
    assert.deepEqual(state.entries.map(e => e.unexpected), [true, false], '单板新契约的 non-expected 也应仅命中 semantic_key+field');
    approx(state.entries[0].disp, 2, '单板新契约器件 disp'); approx(state.entries[1].disp, 2, '单板新契约焊盘 disp');
    assert.deepEqual(state.group, { rows: ['0', '1'], childHidden: true });
    assert.ok(state.rows[0].text.includes('非预期') && state.rows[0].text.includes('PCB1') && state.rows[0].text.includes('R1'));
    assert.ok(state.rows[1].text.includes('变更') && state.rows[1].text.includes('PCB1') && state.rows[1].text.includes('R1'));
    let act = await tabOnceTo('#inspector [data-diff-toggle="0"]'); assert.equal(act.toggle, '0');
    await press('Enter'); await press('Tab'); act = await activeInfo(); assert.equal(act.diff, '0');
    await press(' ');
    const sel = await ev(`(() => { const S=window.__studio.S, o=window.__studio.opts.overlays, a=document.activeElement, cv=window.__studio.cvAfter(); return {selKey:S.selDiff?.key, activeDiff:a?.dataset?.diff ?? null, activeTag:a?.tagName ?? '', selection:S.selection, arrows:o.arrows.length, ghosts:o.ghosts.length, cvArrows:cv.overlays?.arrows?.length ?? 0}; })()`);
    assert.equal(sel.selKey, `components|${goodCompKey}`); assert.equal(sel.activeTag, 'BUTTON'); assert.equal(sel.activeDiff, '0');
    assert.deepEqual(sel.selection, [{ kind: 'component', id: gr1.id }]);
    assert.equal(sel.arrows, 1); assert.equal(sel.ghosts, 1); assert.equal(sel.cvArrows, 1, '单板新契约仍应正常绘制位移箭头');
  });

  await test('Studio v0.2.1：真实 fix_contract.semantic_diff 双板载荷端到端显示六行/两组，非预期逐项正确且带真实 scope 标签', async () => {
    const real = FIX.real_multi_sd;
    assert.equal(real.scope_model.multi_board, true);
    assert.equal(real.changes.length, 6);
    assert.ok(real.changes.every(ch => ch.semantic_key && ch.scope && ch.scope.kind === 'pcb'));
    await openStudio(payloadRealMulti, `window.__studio.S.mode==='compare' && document.querySelectorAll('#inspector .diff-row').length===6 && document.querySelectorAll('#inspector .diff-group').length===2`, 'real-multi-backend');
    const view = await ev(`(() => {
      const S=window.__studio.S, rows=[...document.querySelectorAll('#inspector .diff-row')];
      return {
        multi:S.diffMultiScope,
        entries:S.diffEntries.map(e => ({key:e.key,raw:e.object_id,semantic_key:e.semantic_key,scopeLabel:e.scopeLabel,unexpected:e.unexpected,kind:e.kind,suppressed:e.mappingSuppressed,hasFrom:!!e.from,hasTo:!!e.to,hasBboxBefore:!!e.bboxBefore,hasBboxAfter:!!e.bboxAfter,designator:e.designator,disp:e.disp,fields:Object.keys(e.fields)})),
        rows:rows.map(r=>({diff:r.dataset.diff,text:r.textContent.replace(/\\s+/g,' ').trim(),pressed:r.getAttribute('aria-pressed'),label:r.getAttribute('aria-label')})),
        groups:[...document.querySelectorAll('#inspector .diff-group')].map(g=>({rows:[...g.querySelectorAll('[data-diff]')].map(r=>r.dataset.diff),hidden:g.querySelector('.grp-children').hidden,expanded:g.querySelector('[data-diff-toggle]').getAttribute('aria-expanded')})),
      };
    })()`);
    assert.equal(view.multi, true);
    assert.equal(view.entries.length, 6, '两个同 raw id 器件 + 四个同 raw id 焊盘不得合并');
    assert.deepEqual(view.entries.map(e => e.semantic_key), real.changes.map(ch => ch.semantic_key));
    assert.deepEqual(view.entries.map(e => e.raw), real.changes.map(ch => String(ch.object_id)));
    assert.deepEqual(view.entries.map(e => e.kind), ['component', 'component', 'pad', 'pad', 'pad', 'pad']);
    assert.ok(view.entries.every(e => e.suppressed && !e.hasFrom && !e.hasTo && !e.hasBboxBefore && !e.hasBboxAfter), '真实多板载荷所有行均停用 raw-id 映射');
    assert.ok(view.entries.every(e => e.designator === e.raw), '真实多板载荷不把两条 R1 映射成同一块板的位号/坐标');
    assert.deepEqual(view.entries.map(e => e.scopeLabel.split(' · ')[0]), ['PCB1', 'PCB2', 'PCB1', 'PCB1', 'PCB2', 'PCB2']);
    // semantic_diff 白名单仅允许 PCB2 的 R1.x_mm：PCB1 R1 非预期、PCB2 R1 预期；所有焊盘变化均非预期。
    assert.deepEqual(view.entries.map(e => e.unexpected), [true, false, true, true, true, true]);
    assert.ok(view.entries[0].disp > 0 && view.entries[1].disp > 0, '真实字段位移仍显示，不依赖画布映射');
    assert.ok(view.entries[0].fields.includes('x_mm') && view.entries[1].fields.includes('x_mm'));
    assert.deepEqual(view.groups, [
      { rows: ['0', '2', '3'], hidden: true, expanded: 'false' },
      { rows: ['1', '4', '5'], hidden: true, expanded: 'false' },
    ], '每块板的 R1 只归组本板的两个 R1 焊盘，绝不跨板混入');
    const byDiff = new Map(view.rows.map(r => [r.diff, r]));
    assert.ok(byDiff.get('0').text.includes('非预期') && byDiff.get('0').text.includes('PCB1'));
    assert.ok(byDiff.get('1').text.includes('变更') && !byDiff.get('1').text.includes('非预期') && byDiff.get('1').text.includes('PCB2'));
    assert.ok(byDiff.get('1').text.includes('Δ4.000mm'));
    for (const d of ['2', '3', '4', '5']) assert.ok(byDiff.get(d).text.includes('非预期'), `pad row ${d} 应为非预期`);
    assert.ok(view.rows.every(r => r.pressed === 'false' && r.label && /^(非预期|变更|新增|删除)差异/.test(r.label)));
  });

  await test('Studio v0.2.1：真实 fix_contract.semantic_diff 单板混合 PCB/原理图载荷：PCB 行映射不回归，原理图行单独停用映射', async () => {
    const real = FIX.real_single_sd;
    assert.equal(real.scope_model.multi_board, false);
    assert.ok(real.changes.some(ch => ch.scope.kind === 'schematic') && real.changes.some(ch => ch.scope.kind === 'pcb'));
    await openStudio(payloadRealSingle, `window.__studio.S.mode==='compare' && document.querySelectorAll('#inspector .diff-row').length===4 && document.querySelectorAll('#inspector .diff-group').length===1`, 'real-single-backend');
    const view = await ev(`(() => {
      const S=window.__studio.S, rows=[...document.querySelectorAll('#inspector .diff-row')];
      return {
        multi:S.diffMultiScope,
        entries:S.diffEntries.map(e => ({key:e.key,raw:e.object_id,semantic_key:e.semantic_key,scopeLabel:e.scopeLabel,scopeKind:e.scope?.kind,unexpected:e.unexpected,kind:e.kind,suppressed:e.mappingSuppressed,hasFrom:!!e.from,hasTo:!!e.to,hasBboxBefore:!!e.bboxBefore,hasBboxAfter:!!e.bboxAfter,designator:e.designator,fields:Object.keys(e.fields),disp:e.disp})),
        rows:rows.map(r=>({diff:r.dataset.diff,text:r.textContent.replace(/\\s+/g,' ').trim(),pressed:r.getAttribute('aria-pressed'),label:r.getAttribute('aria-label')})),
        groups:[...document.querySelectorAll('#inspector .diff-group')].map(g=>({rows:[...g.querySelectorAll('[data-diff]')].map(r=>r.dataset.diff),hidden:g.querySelector('.grp-children').hidden,expanded:g.querySelector('[data-diff-toggle]').getAttribute('aria-expanded')})),
      };
    })()`);
    assert.equal(view.multi, false, '单板同时有 PCB/原理图作用域不应被误判为多板');
    assert.equal(view.entries.length, 4);
    assert.deepEqual(view.entries.map(e => e.scopeKind), ['pcb', 'schematic', 'pcb', 'pcb']);
    assert.ok(view.entries.every(e => e.semantic_key === real.changes.find(ch => ch.category === e.key.split('|')[0] && ch.semantic_key === e.semantic_key)?.semantic_key));
    const pcbComp = view.entries[0], schComp = view.entries[1];
    assert.equal(pcbComp.designator, 'R1'); assert.equal(pcbComp.suppressed, false); assert.ok(pcbComp.hasFrom && pcbComp.hasTo && pcbComp.hasBboxBefore && pcbComp.hasBboxAfter);
    assert.ok(pcbComp.scopeLabel.startsWith('PCB1 · '));
    assert.equal(schComp.kind, 'component'); assert.equal(schComp.suppressed, true, '原理图组件行必须单独停用 PCB raw-id 映射');
    assert.equal(schComp.designator, schComp.raw); assert.ok(!schComp.hasFrom && !schComp.hasTo && !schComp.hasBboxBefore);
    assert.ok(schComp.scopeLabel.startsWith('P1 · '), '原理图 scope 标签应显示页标题与 page_uuid，而非板 UUID');
    assert.ok(schComp.fields.includes('value') && schComp.fields.includes('effective_identity'));
    assert.ok(view.entries.slice(2).every(e => e.kind === 'pad' && e.designator === 'R1' && !e.suppressed && e.hasFrom && e.hasTo));
    assert.ok(view.entries.every(e => e.unexpected === true), '真实后端未加白名单时五条变化均应标记非预期（两个字段聚合到原理图一行）');
    assert.deepEqual(view.groups, [{ rows: ['0', '2', '3'], hidden: true, expanded: 'false' }]);
    const byDiff = new Map(view.rows.map(r => [r.diff, r]));
    assert.ok(byDiff.get('0').text.includes('非预期') && byDiff.get('0').text.includes('PCB1') && byDiff.get('0').text.includes('R1'));
    assert.ok(byDiff.get('1').text.includes('非预期') && byDiff.get('1').text.includes('P1') && byDiff.get('1').text.includes(schComp.raw));
    // 真实单板混合载荷：选择 PCB 行仍沿用原箭头/幽灵定位；选中原理图行不写入 PCB selection/叠加。
    await ev(`document.querySelector('#inspector [data-diff="0"]').focus(); true`);
    await press('Enter');
    let sel = await ev(`(() => { const S=window.__studio.S, o=window.__studio.opts.overlays, a=document.activeElement, cv=window.__studio.cvAfter(); return {key:S.selDiff?.key, selection:S.selection, arrows:o.arrows.length, ghosts:o.ghosts.length, cvArrows:cv.overlays?.arrows?.length ?? 0, activeDiff:a?.dataset?.diff ?? null}; })()`);
    assert.equal(sel.key, `components|${pcbComp.semantic_key}`); assert.deepEqual(sel.selection, [{ kind: 'component', id: gr1.id }]);
    assert.equal(sel.arrows, 1); assert.equal(sel.ghosts, 1); assert.equal(sel.cvArrows, 1); assert.equal(sel.activeDiff, '0');
    const viewBefore = await ev(`({cx:window.__studio.view.cx, cy:window.__studio.view.cy, scale:window.__studio.view.scale})`);
    await ev(`document.querySelector('#inspector [data-diff="1"]').focus(); true`);
    await press(' ');
    sel = await ev(`(() => { const S=window.__studio.S, o=window.__studio.opts.overlays, a=document.activeElement; return {key:S.selDiff?.key, selection:S.selection.length, arrows:o.arrows.length, ghosts:o.ghosts.length, activeDiff:a?.dataset?.diff ?? null, activeTag:a?.tagName ?? '', cx:window.__studio.view.cx, cy:window.__studio.view.cy, scale:window.__studio.view.scale}; })()`);
    assert.equal(sel.key, `components|${schComp.semantic_key}`); assert.equal(sel.selection, 0); assert.equal(sel.arrows, 0); assert.equal(sel.ghosts, 0);
    assert.equal(sel.activeDiff, '1'); assert.equal(sel.activeTag, 'BUTTON'); assert.deepEqual({ cx: sel.cx, cy: sel.cy, scale: sel.scale }, viewBefore);
  });

  await test('Studio v0.2.1：多板 Diff 视图 Chrome 可访问性树无未命名控件，新增文字计算对比度 ≥ 4.5（单选/展开/滚动状态）', async () => {
    await openStudio(payloadGroups, `window.__studio.S.mode==='compare' && document.querySelectorAll('#inspector .diff-row').length===6`, 'multi-a11y');
    // 展开一组并选中子行，让 aria-expanded/aria-pressed 处于 true 状态后检查名称。
    await ev(`document.querySelector('#inspector [data-diff-toggle="0"]').click(); true`);
    await ev(`document.querySelector('#inspector [data-diff="2"]').click(); true`);
    await sleep(100);
    await cdp.send('Accessibility.enable');
    const unnamed = await axUnnamed();
    assert.deepEqual(unnamed, [], '多板 Diff 界面存在无可访问名称的交互控件');
    const names = await ev(`({ rows:[...document.querySelectorAll('#inspector .diff-row')].map(b=>b.getAttribute('aria-label')), toggles:[...document.querySelectorAll('#inspector [data-diff-toggle]')].map(b=>b.getAttribute('aria-label')), pressed:[...document.querySelectorAll('#inspector .diff-row')].filter(b=>b.getAttribute('aria-pressed')==='true').length, expanded:[...document.querySelectorAll('#inspector [data-diff-toggle]')].filter(b=>b.getAttribute('aria-expanded')==='true').length })`);
    assert.ok(names.rows.every(n => n && n.length > 8)); assert.ok(names.toggles.every(n => n && /关联焊盘变化/.test(n)));
    assert.equal(names.pressed, 1); assert.equal(names.expanded, 1);
    const bad = await ev(CONTRAST_JS);
    assert.deepEqual(bad, [], '新增 Diff 文字存在对比度低于 4.5:1');
  });

  console.log(`\nChromium V021 Diff CDP: ${passed} passed, 0 failed`);
}

try { await main(); }
catch (e) { console.error(`\nChromium V021 Diff CDP FAILED after ${passed} passed`); if (!report.length || report[report.length - 1].ok !== false) console.error(e); process.exitCode = 1; }
finally {
  try { cdp?.close(); } catch { /* ignore */ }
  try { browser?.proc.kill(); } catch { /* ignore */ }
  await sleep(400);
  try { if (browser?.userDataDir) fs.rmSync(browser.userDataDir, { recursive: true, force: true, maxRetries: 5, retryDelay: 150 }); } catch { /* best effort */ }
  await new Promise(resolve => studioServer.close(resolve));
}
