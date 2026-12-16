import * as m from './cdp.mjs';
import path from 'node:path';
const OUT = path.resolve('docs/rc3/evidence');
const b = await m.launchBrowser({ port: 9451 });
const t = await m.newTab(b.port, 'about:blank');
const c = await m.attach(b.port, t);
const errors = [];
c.on('Runtime.exceptionThrown', p => errors.push('EXC ' + (p.exceptionDetails?.exception?.description || p.exceptionDetails?.text)));
c.on('Runtime.consoleAPICalled', p => { if (p.type === 'error') errors.push('CON ' + (p.args || []).map(a => a.value || a.description || '').join(' ')); });
await m.setViewport(c, 1920, 1080);
await m.navigate(c, 'http://127.0.0.1:8765', 2500);
await m.sleep(1000);
// 打开硬件约束弹窗
await m.evaluate(c, `document.querySelector('#btn-hw')?.click()`);
await m.sleep(400);
await m.screenshot(c, path.join(OUT, 'hw-01-modal.png'));
// 填写 J1:1 → R1:1，max 3mm
await m.evaluate(c, `(() => {
  const set = (id, v) => { const el = document.querySelector(id); el.value = v; };
  set('#hw-type', 'pad_distance_max');
  set('#hw-from-desig', 'J1'); set('#hw-from-pad', '1');
  set('#hw-to-desig', 'R1'); set('#hw-to-pad', '1');
  set('#hw-max-mm', '3');
})()`);
await m.evaluate(c, `document.querySelector('#hw-add')?.click()`);
await m.sleep(500);
const specCount = await m.evaluate(c, `document.querySelector('#spec-count')?.textContent`);
console.log('spec-count after add:', specCount);
// 运行测试
await m.evaluate(c, `document.querySelector('#btn-run')?.click()`);
await m.sleep(1500);
const run = await m.evaluate(c, `(() => ({ run: document.querySelector('#run-badge')?.textContent, res: document.querySelector('#result-count')?.textContent }))()`);
console.log('run:', JSON.stringify(run));
await m.screenshot(c, path.join(OUT, 'hw-02-run.png'));
// 点击新增的焊盘距离测试（最后一个）定位
const lastTest = await m.evaluate(c, `(() => {
  const items = [...document.querySelectorAll('#result-list [data-test]')];
  const last = items[items.length - 1];
  if (last) { last.click(); return last.dataset.test; } return null;
})()`);
console.log('clicked test:', lastTest);
await m.sleep(900);
await m.screenshot(c, path.join(OUT, 'hw-03-distance-focus.png'));
const detail = await m.evaluate(c, `(() => {
  const insp = document.querySelector('#inspector')?.textContent || '';
  return { hasDistance: insp.includes('中心距') || insp.includes('pad_distance'), hasMetric: !!document.querySelector('.metric-banner') };
})()`);
console.log('detail:', JSON.stringify(detail));
console.log('errors:', errors.length, errors.slice(0, 5));
c.close(); b.proc.kill(); process.exit(0);