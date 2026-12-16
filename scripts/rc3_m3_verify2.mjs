import * as m from './cdp.mjs';
import path from 'node:path';
import fs from 'node:fs';
const OUT = path.resolve('docs/rc3/evidence');
const b = await m.launchBrowser({ port: 9454 });
const t = await m.newTab(b.port, 'about:blank');
const c = await m.attach(b.port, t);
const errors = [];
c.on('Runtime.exceptionThrown', p => errors.push('EXC ' + (p.exceptionDetails?.exception?.description || p.exceptionDetails?.text)));
c.on('Runtime.consoleAPICalled', p => { if (p.type === 'error') errors.push('CON ' + (p.args || []).map(a => a.value || a.description || '').join(' ')); });
const shot = async n => { await m.screenshot(c, path.join(OUT, n + '.png')); console.log('shot', n); };

// 旗舰运行 FAIL（长等待）
await m.setViewport(c, 1920, 1080);
await m.navigate(c, 'http://127.0.0.1:8770', 2500);
await m.sleep(2500);
await m.evaluate(c, `document.querySelector('#btn-run')?.click()`);
// 轮询等待运行完成
let runState = null;
for (let i = 0; i < 30; i++) {
  await m.sleep(700);
  runState = await m.evaluate(c, `(() => ({ run: document.querySelector('#run-badge')?.textContent, res: document.querySelector('#result-count')?.textContent }))()`);
  if (runState.run && runState.run !== '未运行' && runState.run !== '运行中') break;
}
console.log('flagship run final:', JSON.stringify(runState));
await shot('m3-flagship-run-fail');
// 选中 J1 失败测试看 2.000mm
await m.evaluate(c, `(() => { const el = [...document.querySelectorAll('#result-list [data-test]')].find(e => /T001/.test(e.dataset.test)); el?.click(); })()`);
await m.sleep(800);
await shot('m3-flagship-j1-2mm');

// 8765 右键菜单精确命中 J1
await m.navigate(c, 'http://127.0.0.1:8765', 2000);
await m.sleep(1800);
const ctx = await m.evaluate(c, `(() => {
  const st = window.__studio; const cv = st.cvBefore();
  const sc = st.S.scenes.before; const ci = [...sc.compItemById.values()].find(x => x.comp.designator === 'J1');
  const rect = cv.canvas.getBoundingClientRect();
  const sxp = rect.left + cv.sx(ci.comp.x_mm), syp = rect.top + cv.sy(ci.comp.y_mm);
  const ev = new MouseEvent('contextmenu', { clientX: sxp, clientY: syp, bubbles: true, cancelable: true });
  cv.canvas.dispatchEvent(ev);
  return { visible: !document.querySelector('#ctx-menu').hidden, title: document.querySelector('#ctx-title')?.textContent, sxp, syp };
})()`);
console.log('ctx menu:', JSON.stringify(ctx));
await m.sleep(300);
await shot('m3-ctx-menu');
await m.evaluate(c, `document.querySelector('#ctx-menu [data-lock="footprint"]')?.click()`);
await m.sleep(500);
// 锁图标截图（适配视图看全局锁标识）
await m.evaluate(c, `document.querySelector('#btn-fit')?.click()`);
await m.sleep(500);
const lockCount = await m.evaluate(c, `window.__studio.opts.lockedIds.size`);
console.log('locked components:', lockCount);
await shot('m3-lock-icons');
console.log('errors:', errors.length, errors.slice(0, 6));
fs.writeFileSync(path.join(OUT, 'm3-verify2.json'), JSON.stringify({ runState, ctx, lockCount, errors }, null, 2));
c.close(); b.proc.kill(); process.exit(0);