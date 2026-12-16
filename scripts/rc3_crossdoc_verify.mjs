import * as m from './cdp.mjs';
import path from 'node:path';
const OUT = path.resolve('docs/rc3/evidence');
const b = await m.launchBrowser({ port: 9456 });
const t = await m.newTab(b.port, 'about:blank');
const c = await m.attach(b.port, t);
const errors = [];
c.on('Runtime.exceptionThrown', p => errors.push('EXC ' + (p.exceptionDetails?.exception?.description || p.exceptionDetails?.text)));
c.on('Runtime.consoleAPICalled', p => { if (p.type === 'error') errors.push('CON ' + (p.args || []).map(a => a.value || a.description || '').join(' ')); });
await m.setViewport(c, 1920, 1080);
await m.navigate(c, 'http://127.0.0.1:8772', 2500);
await m.sleep(1500);
// 选中 R1
await m.evaluate(c, `(() => { const el = [...document.querySelectorAll('#comp-list [data-comp]')].find(e => e.querySelector('.desig')?.textContent.trim() === 'R1'); el?.click(); })()`);
await m.sleep(600);
// 点击跨文档对照
await m.evaluate(c, `document.querySelector('#ia-review')?.click()`);
await m.sleep(900);
const review = await m.evaluate(c, `(() => { const box = document.querySelector('#review-box'); return { text: box?.textContent?.replace(/\\s+/g,' ').slice(0, 300) || '', hasBad: !!box?.querySelector('.rv-bad') }; })()`);
console.log('review:', JSON.stringify(review));
await m.screenshot(c, path.join(OUT, 'm4-crossdoc-panel.png'));
console.log('shot m4-crossdoc-panel.png; errors:', errors.length, errors.slice(0, 4));
c.close(); b.proc.kill(); process.exit(0);