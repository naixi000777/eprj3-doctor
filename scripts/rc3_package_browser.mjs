import * as m from './cdp.mjs';
import path from 'node:path';
const OUT = path.resolve('docs/rc3/evidence');
const b = await m.launchBrowser({ port: 9452 });
const t = await m.newTab(b.port, 'about:blank');
const c = await m.attach(b.port, t);
const errors = [];
c.on('Runtime.exceptionThrown', p => errors.push('EXC ' + (p.exceptionDetails?.exception?.description || p.exceptionDetails?.text)));
c.on('Runtime.consoleAPICalled', p => { if (p.type === 'error') errors.push('CON ' + (p.args || []).map(a => a.value || a.description || '').join(' ')); });
await m.setViewport(c, 1600, 900);
await m.navigate(c, 'http://127.0.0.1:8799', 3000);
let ready = null;
for (let i = 0; i < 40; i++) {
  ready = await m.evaluate(c, `(() => { const pn = document.querySelector('#project-name'); const cv = document.querySelector('#cv-before'); return { name: pn?.textContent || '', cw: cv?.width || 0, ch: cv?.height || 0, comps: document.querySelector('#comp-count')?.textContent || '' }; })()`).catch(() => null);
  if (ready && ready.name && !ready.name.includes('加载') && ready.cw > 0) break;
  await m.sleep(400);
}
console.log('wheel-installed studio ready:', JSON.stringify(ready));
await m.sleep(800);
await m.screenshot(c, path.join(OUT, 'package-wheel-browser.png'));
// 验证画布非空（有绘制像素）
const canvasInfo = await m.evaluate(c, `(() => { const cv = document.querySelector('#cv-before'); const ctx = cv.getContext('2d'); const d = ctx.getImageData(0,0,cv.width,cv.height).data; let nonbg=0; for (let i=0;i<d.length;i+=4){ if (d[i]>40||d[i+1]>40||d[i+2]>40) nonbg++; } return { width: cv.width, height: cv.height, nonbgPixels: nonbg }; })()`);
console.log('canvas pixels:', JSON.stringify(canvasInfo));
console.log('errors:', errors.length, errors.slice(0, 5));
const ok = ready && ready.cw > 0 && canvasInfo.nonbgPixels > 1000 && errors.length === 0;
console.log(ok ? 'PASS: wheel 安装版浏览器真实加载 PCB' : 'FAIL');
c.close(); b.proc.kill(); process.exit(ok ? 0 : 1);