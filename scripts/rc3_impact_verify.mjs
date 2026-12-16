import * as m from './cdp.mjs';
import path from 'node:path';
const OUT = path.resolve('docs/rc3/evidence');
const b = await m.launchBrowser({ port: 9455 });
const t = await m.newTab(b.port, 'about:blank');
const c = await m.attach(b.port, t);
const errors = [];
c.on('Runtime.exceptionThrown', p => errors.push('EXC ' + (p.exceptionDetails?.exception?.description || p.exceptionDetails?.text)));
c.on('Runtime.consoleAPICalled', p => { if (p.type === 'error') errors.push('CON ' + (p.args || []).map(a => a.value || a.description || '').join(' ')); });
await m.setViewport(c, 1920, 1080);
await m.navigate(c, 'http://127.0.0.1:8765', 2500);
await m.sleep(1500);
// 选中 U1
await m.evaluate(c, `(() => { const el = [...document.querySelectorAll('#comp-list [data-comp]')].find(e => e.querySelector('.desig')?.textContent.trim() === 'U1'); el?.click(); })()`);
await m.sleep(600);
// 点击影响范围
await m.evaluate(c, `document.querySelector('#ia-impact')?.click()`);
await m.sleep(900);
const impact = await m.evaluate(c, `(() => { const box = document.querySelector('#impact-box'); return { html: box?.textContent?.slice(0, 200) || '', hasNets: (box?.textContent || '').includes('修改影响范围') }; })()`);
console.log('impact:', JSON.stringify(impact));
await m.screenshot(c, path.join(OUT, 'm4-impact-analysis.png'));
console.log('shot m4-impact-analysis.png; errors:', errors.length, errors.slice(0, 4));
c.close(); b.proc.kill(); process.exit(0);