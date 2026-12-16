import * as m from './cdp.mjs';
import path from 'node:path';
import fs from 'node:fs';
const OUT = path.resolve('docs/rc3/evidence');
const b = await m.launchBrowser({ port: 9461 });
const t = await m.newTab(b.port, 'about:blank');
const c = await m.attach(b.port, t);
const errors = [];
c.on('Runtime.exceptionThrown', p => errors.push('EXC ' + (p.exceptionDetails?.exception?.description || p.exceptionDetails?.text)));
c.on('Runtime.consoleAPICalled', p => { if (p.type === 'error') errors.push('CON ' + (p.args || []).map(a => a.value || a.description || '').join(' ')); });
const results = {};
for (const [tag, url] of [['stm32ruler', 'http://127.0.0.1:8773'], ['realpasskeyband', 'http://127.0.0.1:8774']]) {
  await m.setViewport(c, 1920, 1080);
  await m.navigate(c, url, 3000);
  let ready = null;
  for (let i = 0; i < 60; i++) {
    ready = await m.evaluate(c, `(() => { const pn = document.querySelector('#project-name'); const cv = document.querySelector('#cv-before'); let painted = false; if (cv && cv.width > 0) { try { const d = cv.getContext('2d').getImageData(0, 0, Math.min(cv.width, 300), Math.min(cv.height, 300)).data; for (let k = 0; k < d.length; k += 4) { if (d[k] > 40 || d[k+1] > 40 || d[k+2] > 40) { painted = true; break; } } } catch {} } return { name: pn?.textContent || '', painted, comps: document.querySelector('#comp-count')?.textContent, nets: document.querySelector('#net-count')?.textContent, cov: document.querySelector('#coverage-badge')?.textContent }; })()`).catch(() => null);
    if (ready && ready.name && !ready.name.includes('加载') && ready.painted) break;
    await m.sleep(300);
  }
  await m.sleep(600);
  await m.screenshot(c, path.join(OUT, `real-${tag}.png`));
  results[tag] = ready;
  console.log(tag, JSON.stringify(ready));
}
console.log('errors:', errors.length, errors.slice(0, 5));
fs.writeFileSync(path.join(OUT, 'real-project-acceptance.json'), JSON.stringify({ results, errors }, null, 2));
c.close(); b.proc.kill(); process.exit(0);