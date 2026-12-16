import * as m from './cdp.mjs';
import path from 'node:path';
const OUT = path.resolve('docs/rc3/evidence');
const b = await m.launchBrowser({ port: 9453 });
const t = await m.newTab(b.port, 'about:blank');
const c = await m.attach(b.port, t);
const errors = [];
c.on('Runtime.exceptionThrown', p => errors.push('EXC ' + (p.exceptionDetails?.exception?.description || p.exceptionDetails?.text)));
c.on('Runtime.consoleAPICalled', p => { if (p.type === 'error') errors.push('CON ' + (p.args || []).map(a => a.value || a.description || '').join(' ')); });
const shot = async n => { await m.screenshot(c, path.join(OUT, n + '.png')); console.log('shot', n); };
const perf = {};

// ── 旗舰四层板（8770）：运行 FAIL + 差异归组 + 问题聚合 + 性能 ──
await m.setViewport(c, 1920, 1080);
let t0 = Date.now();
await m.navigate(c, 'http://127.0.0.1:8770', 2000);
for (let i = 0; i < 60; i++) { const r = await m.evaluate(c, `document.querySelector('#project-name')?.textContent`).catch(() => ''); if (r && !r.includes('加载')) break; await m.sleep(300); }
await m.sleep(1000);
perf.flagship_load_ms = Date.now() - t0;
// 运行测试（大板约 3s）
t0 = Date.now();
await m.evaluate(c, `document.querySelector('#btn-run')?.click()`);
await m.sleep(4500);
perf.flagship_run_ms = Date.now() - t0;
const runState = await m.evaluate(c, `(() => ({ run: document.querySelector('#run-badge')?.textContent, res: document.querySelector('#result-count')?.textContent }))()`);
console.log('flagship run:', JSON.stringify(runState), 'load_ms', perf.flagship_load_ms, 'run_ms', perf.flagship_run_ms);
await shot('m3-flagship-run-fail');
// 差异归组（点击第一个差异组展开）
await m.evaluate(c, `(() => { const g = document.querySelector('.diff-group'); if (g) g.open = true; })()`);
await m.sleep(300);
const diffInfo = await m.evaluate(c, `(() => ({ groups: document.querySelectorAll('.diff-group').length, total: document.querySelectorAll('[data-diff]').length, note: document.querySelector('.insp-note')?.textContent }))()`);
console.log('diff grouping:', JSON.stringify(diffInfo));
await shot('m3-flagship-diff-grouped');
// 问题聚合
const issueInfo = await m.evaluate(c, `(() => ({ groups: document.querySelectorAll('.issue-group').length, summary: document.querySelector('.issues-summary')?.textContent }))()`);
console.log('issue aggregation:', JSON.stringify(issueInfo));
await m.evaluate(c, `(() => { const g = document.querySelector('.issue-group'); if (g) g.open = true; })()`);
await m.sleep(300);
await shot('m3-flagship-issues-aggregated');
// 锁图标（旗舰规格有 J1 position + no_delete）
const lockInfo = await m.evaluate(c, `(() => ({ locked: document.querySelector('#spec-count')?.textContent }))()`);
console.log('flagship spec:', JSON.stringify(lockInfo));

// ── 最小复现板（8765）：右键菜单 + 约束面板 + 规格指纹 ──
await m.navigate(c, 'http://127.0.0.1:8765', 2000);
await m.sleep(1500);
// 右键 J1（画布中心偏左下 J1 位置）—— 用 hitTest 通过 evaluate 触发 contextmenu
await m.evaluate(c, `(() => {
  const cv = document.querySelector('#cv-before'); const r = cv.getBoundingClientRect();
  // J1 在 before 约 (5.588,6.096)；通过派发 contextmenu 到画布中心附近
  const ev = new MouseEvent('contextmenu', { clientX: r.left + r.width*0.28, clientY: r.top + r.height*0.62, bubbles: true, cancelable: true });
  cv.dispatchEvent(ev);
})()`);
await m.sleep(400);
const ctxVisible = await m.evaluate(c, `!document.querySelector('#ctx-menu').hidden`);
console.log('ctx menu visible:', ctxVisible);
await shot('m3-ctx-menu');
// 点击锁定位置
await m.evaluate(c, `document.querySelector('#ctx-menu [data-lock="position"]')?.click()`);
await m.sleep(500);
const specAfter = await m.evaluate(c, `(() => ({ count: document.querySelector('#spec-count')?.textContent, fp: document.querySelector('.spec-path .fp')?.textContent }))()`);
console.log('after lock:', JSON.stringify(specAfter));
await shot('m3-constraint-panel');

console.log('errors:', errors.length, errors.slice(0, 6));
const fs = await import('node:fs');
fs.writeFileSync(path.join(OUT, 'm3-perf.json'), JSON.stringify({ perf, runState, diffInfo, issueInfo, errors }, null, 2));
c.close(); b.proc.kill(); process.exit(0);