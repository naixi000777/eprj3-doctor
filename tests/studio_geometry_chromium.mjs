// v0.3.1 真实 Chrome/CDP 回归：POLYGON（线性/CIRCLE）与 standalone 焊盘的
// 场景计数、真实 bbox、像素轮廓、命中/选中/检查器、悬停、板作用域与零 JS 错误。
// 使用自包含合成双板载荷，不读取真实工程、不写仓库文件。
// 运行：node tests/studio_geometry_chromium.mjs
import assert from 'node:assert/strict';
import fs from 'node:fs';
import http from 'node:http';
import net from 'node:net';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { launchBrowser, newTab, attach, sleep } from '../scripts/cdp.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '..');
const STATIC = path.join(ROOT, 'src', 'eprj3_doctor', 'studio_static');
const CSP = "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'";
const MIME = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.svg': 'image/svg+xml' };

const L_POLYGON = [[10, 10], [14, 10], [14, 12], [12, 12], [12, 14], [10, 14], [10, 10]];
const SA_POLYGON = [[2, 4], [4, 4], [2, 6], [2, 4]];
const B_POLYGON = [[31, 10], [34, 10], [34, 11], [32, 11], [32, 13], [31, 13], [31, 10]];

function padA(over) {
  return {
    source: 'footprint_instance', file: 'pcb/board-a.epcb2', line: 1, pcb_uuid: 'doc-a', board_uuid: 'board-a',
    layer_id: 1, pad_type: 'NORMAL', plated: true, hole_width_mm: 0, hole_height_mm: 0,
    net_name: 'GND', ...over,
  };
}
function padB(over) {
  return {
    source: 'footprint_instance', file: 'pcb/board-b.epcb2', line: 1, pcb_uuid: 'doc-b', board_uuid: 'board-b',
    layer_id: 1, pad_type: 'NORMAL', plated: true, hole_width_mm: 0, hole_height_mm: 0,
    net_name: 'VCC', ...over,
  };
}
function comp(board, designator, x, y) {
  return {
    id: 'c1', pcb: `Board-${board.toUpperCase()}`, pcb_uuid: `doc-${board}`, board_uuid: `board-${board}`,
    file: `pcb/board-${board}.epcb2`, line: 1, designator, name: 'SYNTH_IC', value: '10k',
    manufacturer_part: '', supplier_part: '', footprint_title: 'SYNTH_FP', layer_id: 1,
    x_mm: x, y_mm: y, angle: 90,
  };
}

// 两板故意复用同一 raw component id（真实多板工程可见），用于验证 pad 作用域不能只靠 compById。
const STATE = {
  meta: {
    tool_version: '0.3.1-test', project_name: 'synthetic-polygon-multiboard', mode: 'single',
    boards: [{ uuid: 'board-a', title: 'Board-A' }, { uuid: 'board-b', title: 'Board-B' }],
  },
  before: {
    project: { name: 'synthetic-polygon-multiboard', files: { sch_pages: [] } },
    summary: { pcb_components: 2, pcb_pads: 10, pcb_tracks: 0, pcb_documents: 2, schematic_pages: 0, total_unique_nets: 0 },
    parse_warnings: [],
    parse_stats: { documents_discovered: 2, documents_parsed: 2, parse_warnings_count: 0, skipped_objects: [] },
    nets: [],
    pcb: {
      documents: [
        { uuid: 'doc-a', title: 'Board-A', board_uuid: 'board-a', raw_board_uuid: 'board-a', component_count: 1, pad_count: 7, track_count: 0 },
        { uuid: 'doc-b', title: 'Board-B', board_uuid: 'board-b', raw_board_uuid: 'board-b', component_count: 1, pad_count: 3, track_count: 0 },
      ],
      components: [comp('a', 'U1', 11, 11), comp('b', 'U2', 32, 11)],
      pads: [
        padA({ id: 'a-rect', component_id: 'c1', component_designator: 'U1', num: '1', shape: 'RECT', width_mm: 1.2, height_mm: 0.8, center_x_mm: 9, center_y_mm: 10 }),
        padA({ id: 'a-poly', component_id: 'c1', component_designator: 'U1', num: '2', shape: 'POLYGON', geometry_type: 'polygon', width_mm: null, height_mm: null, center_x_mm: 12, center_y_mm: 12, polygon_points_mm: L_POLYGON, bbox_mm: [10, 10, 14, 14], closed: true, raw_path: [-100, 0, 'L', 0, 0] }),
        padA({ id: 'a-circle', component_id: 'c1', component_designator: 'U1', num: '3', shape: 'POLYGON', geometry_type: 'circle', width_mm: null, height_mm: null, center_x_mm: 16, center_y_mm: 12, circle_mm: [16, 12, 1.5], bbox_mm: [14.5, 10.5, 17.5, 13.5], closed: true, raw_path: ['CIRCLE', -100, 0, 50] }),
        padA({ id: 'a-oval', component_id: 'c1', component_designator: 'U1', num: '4', shape: 'OVAL', width_mm: 2, height_mm: 1, center_x_mm: 6, center_y_mm: 10 }),
        padA({ id: 'a-ellipse', component_id: 'c1', component_designator: 'U1', num: '5', shape: 'ELLIPSE', width_mm: 1.2, height_mm: 2.4, center_x_mm: 6, center_y_mm: 13 }),
        padA({ id: 'a-sa-rect', component_id: null, component_designator: null, num: '1', source: 'standalone', layer_id: 2, net_name: 'GND', shape: 'RECT', width_mm: 1.4, height_mm: 1, center_x_mm: 4, center_y_mm: 2.5 }),
        padA({ id: 'a-sa-poly', component_id: null, component_designator: null, num: '1', source: 'standalone', layer_id: 2, net_name: 'GND', shape: 'POLYGON', geometry_type: 'polygon', width_mm: null, height_mm: null, center_x_mm: 2.4, center_y_mm: 4.4, polygon_points_mm: SA_POLYGON, bbox_mm: [2, 4, 4, 6], closed: true }),
        padB({ id: 'b-rect', component_id: 'c1', component_designator: 'U2', num: '1', shape: 'RECT', width_mm: 1, height_mm: 1, center_x_mm: 30, center_y_mm: 10 }),
        padB({ id: 'b-poly', component_id: 'c1', component_designator: 'U2', num: '2', shape: 'POLYGON', geometry_type: 'polygon', width_mm: null, height_mm: null, center_x_mm: 32.5, center_y_mm: 11.5, polygon_points_mm: B_POLYGON, bbox_mm: [31, 10, 34, 13], closed: true }),
        padB({ id: 'b-sa', component_id: null, component_designator: null, num: '1', source: 'standalone', layer_id: 2, net_name: 'VCC', shape: 'RECT', width_mm: 1, height_mm: 1, center_x_mm: 28, center_y_mm: 5 }),
      ],
      tracks: [], outlines: [], silkscreens: [],
    },
  },
  after: null,
  results: null,
  spec: null,
  coverage: { coverage_status: 'FULL', documents_parsed: 2, documents_discovered: 2, records_recognized: 0, records_encountered: 0, rules: {} },
  inspection: { findings: [], summary: { passed: true, error: 0, warning: 0, info: 0 } },
};

const getFreePort = () => new Promise((resolve, reject) => {
  const s = net.createServer();
  s.on('error', reject);
  s.listen(0, '127.0.0.1', () => { const p = s.address().port; s.close(() => resolve(p)); });
});
const closeServer = server => new Promise(resolve => server.close(() => resolve()));

function serveFile(res, file) {
  if (!fs.existsSync(file) || !fs.statSync(file).isFile()) {
    res.writeHead(404, { 'Content-Type': 'application/json' });
    return res.end('{"error":"not_found"}');
  }
  const ext = path.extname(file).toLowerCase();
  const headers = {
    'Content-Type': MIME[ext] || 'application/octet-stream', 'Content-Length': fs.statSync(file).size,
    'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff', 'Referrer-Policy': 'no-referrer',
  };
  if (ext === '.html') headers['Content-Security-Policy'] = CSP;
  res.writeHead(200, headers);
  fs.createReadStream(file).pipe(res);
}

const server = http.createServer((req, res) => {
  const p = new URL(req.url, 'http://127.0.0.1').pathname;
  if (p === '/api/state') {
    const body = Buffer.from(JSON.stringify(STATE), 'utf8');
    res.writeHead(200, { 'Content-Type': 'application/json; charset=utf-8', 'Content-Length': body.length, 'Cache-Control': 'no-store' });
    return res.end(body);
  }
  if (p === '/favicon.ico') { res.writeHead(204); return res.end(); }
  if (p === '/' || p === '/index.html') return serveFile(res, path.join(STATIC, 'index.html'));
  if (p.startsWith('/static/')) {
    const file = path.resolve(STATIC, p.slice('/static/'.length));
    if (!file.startsWith(path.resolve(STATIC) + path.sep)) { res.writeHead(404); return res.end(); }
    return serveFile(res, file);
  }
  res.writeHead(404, { 'Content-Type': 'application/json' });
  res.end('{"error":"not_found"}');
});

let browser = null, cdp = null, passed = 0;
const errors = [];
async function ev(expression) {
  const r = await cdp.send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true, userGesture: true });
  if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text || 'Runtime.evaluate failed');
  return r.result.value;
}
async function waitFor(expression, timeout = 10000, label = expression) {
  const deadline = Date.now() + timeout;
  while (Date.now() < deadline) {
    try { if (await ev(expression)) return; } catch { /* page still booting */ }
    await sleep(50);
  }
  throw new Error(`等待超时: ${label}${errors.length ? '；页面错误: ' + errors.join(' | ') : ''}`);
}
async function mouseEvent(type, point) {
  await cdp.send('Input.dispatchMouseEvent', { type, x: point.x, y: point.y, button: type === 'mouseMoved' ? 'none' : 'left', clickCount: type === 'mouseMoved' ? 0 : 1 });
}
async function pagePoint(wx, wy) {
  return ev(`(() => { const cv = window.__studio.cvBefore(); const r = cv.canvas.getBoundingClientRect(); return { x: r.left + cv.sx(${wx}), y: r.top + cv.sy(${wy}) }; })()`);
}
async function clickWorld(wx, wy) {
  const pt = await pagePoint(wx, wy);
  await mouseEvent('mouseMoved', pt);
  await mouseEvent('mousePressed', pt);
  await mouseEvent('mouseReleased', pt);
}

async function main() {
  const port = await getFreePort();
  await new Promise((resolve, reject) => { server.on('error', reject); server.listen(0, '127.0.0.1', resolve); });
  const url = `http://127.0.0.1:${server.address().port}/`;
  browser = await launchBrowser({ port });
  const target = await newTab(port, 'about:blank');
  cdp = await attach(port, target);
  await cdp.send('Log.enable');
  await cdp.send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 960, deviceScaleFactor: 1, mobile: false });
  cdp.on('Runtime.exceptionThrown', ({ exceptionDetails }) => errors.push(exceptionDetails.exception?.description || exceptionDetails.text || 'exception'));
  cdp.on('Runtime.consoleAPICalled', ({ type, args }) => {
    if (type === 'error') errors.push('console.error: ' + args.map(a => a.value ?? a.description ?? '').join(' '));
  });
  cdp.on('Log.entryAdded', ({ entry }) => { if (entry.level === 'error') errors.push(`${entry.source}: ${entry.text} ${entry.url || ''}`); });
  await cdp.send('Page.navigate', { url });
  await waitFor(`!!window.__studio && window.__studio.S.projectAvailable === true && window.__studio.view.fitScale > 0 && window.__studio.cvBefore().cssW > 100`, 10000, 'Studio 初始化');
  passed++;

  // 1) 后端 state/pane 统计、两板作用域与真实几何。
  const summary = await ev(`(() => {
    const s = window.__studio, sc = s.S.scenes.before, byId = new Map(sc.pads.map(p => [p.id, p]));
    const bb = p => p && p._bbox ? [p._bbox.x0, p._bbox.y0, p._bbox.x1, p._bbox.y1] : null;
    const ci = sc.compItemById.get('c1');
    return {
      statePads: s.S.before.pcb.pads.length, docs: s.S.before.pcb.documents.map(d => [d.board_uuid, d.pad_count]),
      pane: document.getElementById('pane-before-sub').textContent,
      compCount: sc.comps.length, pads: sc.pads.map(p => p.id).sort(), tracks: sc.tracks.length,
      compPadIds: (ci?.pads || []).map(p => p.id).sort(),
      bounds: [sc.bounds.x0, sc.bounds.y0, sc.bounds.x1, sc.bounds.y1],
      compBBox: ci && ci.bbox ? [ci.bbox.x0, ci.bbox.y0, ci.bbox.x1, ci.bbox.y1] : null,
      polyBBox: bb(byId.get('a-poly')), circleBBox: bb(byId.get('a-circle')), saPolyBBox: bb(byId.get('a-sa-poly')),
      polyGeom: byId.get('a-poly')._geom, circleGeom: byId.get('a-circle')._geom, saPolyGeom: byId.get('a-sa-poly')._geom,
      polyWH: [byId.get('a-poly').width_mm, byId.get('a-poly').height_mm],
      kinds: Object.fromEntries(['a-rect', 'a-oval', 'a-ellipse'].map(id => [id, byId.get(id)._geom.kind])),
    };
  })()`);
  assert.equal(summary.statePads, 10);
  assert.deepEqual(summary.docs, [['board-a', 7], ['board-b', 3]]);
  assert.equal(summary.pane, '1 器件 · 7 焊盘 · 0 走线');
  assert.equal(summary.compCount, 1);
  assert.deepEqual(summary.pads, ['a-circle', 'a-ellipse', 'a-oval', 'a-poly', 'a-rect', 'a-sa-poly', 'a-sa-rect']);
  assert.deepEqual(summary.compPadIds, ['a-circle', 'a-ellipse', 'a-oval', 'a-poly', 'a-rect']);
  assert.equal(summary.tracks, 0);
  assert.ok(summary.bounds[0] <= 2 + 1e-9 && summary.bounds[1] <= 2 + 1e-9, 'standalone 必须参与场景 fit 边界');
  assert.ok(Math.abs(summary.compBBox[3] - 14) < 1e-9, '器件外框应纳入 POLYGON 的真实 y 范围');
  assert.ok(Math.abs(summary.compBBox[2] - 17.5) < 1e-9, '器件外框应纳入 CIRCLE POLYGON 的真实 bbox');
  assert.deepEqual(summary.polyWH, [null, null], '不得把前端 null 尺寸改写为 0');
  assert.deepEqual(summary.polyBBox, [10, 10, 14, 14]);
  assert.deepEqual(summary.circleBBox, [14.5, 10.5, 17.5, 13.5]);
  assert.deepEqual(summary.saPolyBBox, [2, 4, 4, 6]);
  assert.equal(summary.polyGeom.kind, 'polygon');
  assert.equal(summary.polyGeom.points.length, 7);
  assert.equal(summary.circleGeom.kind, 'circle');
  assert.equal(summary.circleGeom.r, 1.5);
  assert.equal(summary.saPolyGeom.kind, 'polygon');
  assert.deepEqual(summary.kinds, { 'a-rect': 'rect', 'a-oval': 'ellipse', 'a-ellipse': 'ellipse' });
  passed++;

  // 2) 真实轮廓像素（含凹口不放铜）与原有尺寸型焊盘。
  const pixels = await ev(`(() => {
    const cv = window.__studio.cvBefore(), ctx = cv.ctx, dpr = cv.dpr;
    const countRed = (x0, y0, x1, y1) => {
      const left = Math.round(Math.min(cv.sx(x0), cv.sx(x1)) * dpr), right = Math.round(Math.max(cv.sx(x0), cv.sx(x1)) * dpr);
      const top = Math.round(Math.min(cv.sy(y0), cv.sy(y1)) * dpr), bottom = Math.round(Math.max(cv.sy(y0), cv.sy(y1)) * dpr);
      const w = Math.max(1, right - left), h = Math.max(1, bottom - top);
      const d = ctx.getImageData(left, top, w, h).data;
      let red = 0;
      for (let i = 0; i < d.length; i += 4) {
        const r = d[i], g = d[i + 1], b = d[i + 2];
        if (r > 120 && r > g * 1.6 && r > b * 1.6) red++;
      }
      return { red, total: w * h };
    };
    const hit = (x, y) => { const h = cv.hitTest(x, y); return h ? { kind: h.kind, id: h.kind === 'component' ? h.obj.comp.id : h.obj.id } : null; };
    const tol = Math.max(0.08, 2.5 / window.__studio.view.scale);
    return {
      poly: countRed(10.05, 10.05, 13.95, 13.95), notch: countRed(12.3, 12.3, 13.7, 13.7),
      circle: countRed(15.8, 11.8, 16.2, 12.2),
      armH: hit(10.5, 10.5), armV: hit(10.5, 13.1), notchHit: hit(13, 13),
      edgeHit: hit(12 + tol * 0.5, 13), circleIn: hit(15.1, 12), circleCorner: hit(14.6, 10.6),
      rect: hit(9, 10), oval: hit(6, 10), ellipse: hit(6, 13),
      saRect: hit(4, 2.5), saPoly: hit(2.3, 4.3), saPolyNotch: hit(3.5, 5.5),
    };
  })()`);
  assert.ok(pixels.poly.red > 500 && pixels.poly.red / pixels.poly.total > 0.5, `POLYGON 必须按真实大面积轮廓绘制: ${JSON.stringify(pixels.poly)}`);
  assert.ok(pixels.notch.red <= 5, `凹口空白不应被填成铜: ${JSON.stringify(pixels.notch)}`);
  assert.ok(pixels.circle.red > 50, `CIRCLE POLYGON 必须按圆填充: ${JSON.stringify(pixels.circle)}`);
  assert.equal(pixels.armH?.id, 'a-poly');
  assert.equal(pixels.armV?.id, 'a-poly');
  assert.notEqual(pixels.notchHit?.id, 'a-poly', '凹口空白不能命中多边形实体');
  assert.equal(pixels.edgeHit?.id, 'a-poly', '多边形边界应支持屏幕容差命中');
  assert.equal(pixels.circleIn?.id, 'a-circle');
  assert.notEqual(pixels.circleCorner?.id, 'a-circle', 'CIRCLE bbox 角部不能误命中');
  assert.equal(pixels.rect?.id, 'a-rect');
  assert.equal(pixels.oval?.id, 'a-oval');
  assert.equal(pixels.ellipse?.id, 'a-ellipse');
  assert.equal(pixels.saRect?.id, 'a-sa-rect');
  assert.equal(pixels.saPoly?.id, 'a-sa-poly');
  assert.notEqual(pixels.saPolyNotch?.id, 'a-sa-poly');
  passed++;

  // 3) 真实鼠标点击 POLYGON：选中与检查器不出现误导尺寸/NaN/null。
  await clickWorld(10.5, 13.1);
  await waitFor(`window.__studio.S.selection.length === 1 && window.__studio.S.selection[0].id === 'a-poly'`, 5000, '点击选中 POLYGON');
  const polyInsp = await ev(`(() => ({ text: document.getElementById('inspector').innerText, hasGo: !!document.getElementById('ia-goto-comp') }))()`);
  assert.equal(polyInsp.hasGo, true);
  for (const want of ['焊盘属性', 'POLYGON', '线性多边形 · 7 顶点', '外接框', '4.000 mm × 4.000 mm']) assert.ok(polyInsp.text.includes(want), `POLYGON 检查器缺少 ${want}`);
  for (const bad of ['NaN', 'undefined', '— × —']) assert.ok(!polyInsp.text.includes(bad), `POLYGON 检查器出现 ${bad}`);
  passed++;

  // 4) 悬停 + 实际点击 standalone（同时是线性多边形）：tooltip/检查器正确标识独立焊盘。
  const hoverPt = await pagePoint(2.3, 4.3);
  await mouseEvent('mouseMoved', hoverPt);
  await waitFor(`document.getElementById('tip-before').hidden === false`, 5000, 'standalone tooltip');
  const tip = await ev(`document.getElementById('tip-before').innerText`);
  for (const want of ['独立焊盘 #1', '线性多边形 · 4 顶点', '外接框', '2.00×2.00mm']) assert.ok(tip.includes(want), `standalone tooltip 缺少 ${want}: ${tip}`);
  await clickWorld(2.3, 4.3);
  await waitFor(`window.__studio.S.selection.length === 1 && window.__studio.S.selection[0].id === 'a-sa-poly'`, 5000, '点击选中 standalone');
  const saInsp = await ev(`(() => ({ text: document.getElementById('inspector').innerText, hasGo: !!document.getElementById('ia-goto-comp') }))()`);
  assert.equal(saInsp.hasGo, false, 'standalone 不应出现“选中所属器件”按钮');
  for (const want of ['焊盘属性', '独立焊盘（无器件归属）', '线性多边形 · 4 顶点', '外接框', '2.000 mm × 2.000 mm']) assert.ok(saInsp.text.includes(want), `standalone 检查器缺少 ${want}`);
  for (const bad of ['NaN', 'undefined', '— × —']) assert.ok(!saInsp.text.includes(bad), `standalone 检查器出现 ${bad}`);
  passed++;

  // 5) 缩放/平移不影响世界坐标命中的正确性。
  const afterView = await ev(`(() => {
    const s = window.__studio, cv = s.cvBefore(), before = { scale: s.view.scale, cx: s.view.cx, cy: s.view.cy };
    cv.zoomAt(1.25, cv.cssW / 2, cv.cssH / 2); cv.panPx(37, -21);
    const h = cv.hitTest(10.5, 13.1);
    return { moved: Math.abs(s.view.scale - before.scale) > 1e-6 && Math.abs(s.view.cx - before.cx) > 1e-6 && Math.abs(s.view.cy - before.cy) > 1e-6, hit: h?.obj?.id, finite: Number.isFinite(s.view.scale) && Number.isFinite(s.view.cx) && Number.isFinite(s.view.cy) };
  })()`);
  assert.equal(afterView.moved, true);
  assert.equal(afterView.hit, 'a-poly');
  assert.equal(afterView.finite, true);
  await ev(`window.__studio.cvBefore().fit(window.__studio.S.scenes.before.bounds)`);
  passed++;

  // 6) 切换板卡：standalone 按板作用域筛选，不跨板漏入/串入；同 raw component id 不串板。
  await ev(`(() => { const el = document.getElementById('board-select'); el.value = 'board-b'; el.dispatchEvent(new Event('change', { bubbles: true })); return true; })()`);
  await waitFor(`window.__studio.S.boardUuid === 'board-b' && window.__studio.S.scenes.before.pads.length === 3`, 5000, '切换 Board-B');
  const boardB = await ev(`(() => {
    const s = window.__studio, sc = s.S.scenes.before, cv = s.cvBefore();
    const bp = sc.pads.find(p => p.id === 'b-poly');
    return {
      pane: document.getElementById('pane-before-sub').textContent, comps: sc.comps.length,
      pads: sc.pads.map(p => p.id).sort(), boardBBox: [bp._bbox.x0, bp._bbox.y0, bp._bbox.x1, bp._bbox.y1],
      saHit: cv.hitTest(28, 5)?.obj?.id || null, oldBoardHit: cv.hitTest(4, 2.5)?.obj?.id || null, selection: s.S.selection.length,
      docPadCounts: sc.docs.map(d => d.pad_count),
    };
  })()`);
  assert.equal(boardB.pane, '1 器件 · 3 焊盘 · 0 走线');
  assert.equal(boardB.comps, 1);
  assert.deepEqual(boardB.pads, ['b-poly', 'b-rect', 'b-sa']);
  assert.deepEqual(boardB.boardBBox, [31, 10, 34, 13]);
  assert.equal(boardB.saHit, 'b-sa');
  assert.notEqual(boardB.oldBoardHit, 'a-sa-rect');
  assert.equal(boardB.selection, 0);
  assert.deepEqual(boardB.docPadCounts, [3]);
  passed++;

  assert.deepEqual(errors, [], `页面不得有 JS 异常或控制台错误: ${errors.join(' | ')}`);
  console.log(`Studio geometry CDP: ${passed} passed, 0 failed`);
}

try { await main(); }
catch (e) {
  console.error(`\nStudio geometry CDP FAILED after ${passed} passed\n${e?.stack || e}`);
  if (errors.length) console.error('page errors:', errors.join(' | '));
  process.exitCode = 1;
} finally {
  try { cdp?.close(); } catch { /* ignore */ }
  try { browser?.proc.kill(); } catch { /* ignore */ }
  await sleep(400);
  try { if (browser?.userDataDir) fs.rmSync(browser.userDataDir, { recursive: true, force: true, maxRetries: 5, retryDelay: 150 }); } catch { /* best effort */ }
  await closeServer(server);
}
