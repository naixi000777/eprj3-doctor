// P1 浏览器端到端性能：冷启动/热启动/重复测试/缓存失效，各5次，记录中位数与最大值。
import * as m from './cdp.mjs';
import fs from 'node:fs';
import path from 'node:path';
const OUT = path.resolve('docs/rc3/evidence');
const URL = process.argv[2] || 'http://127.0.0.1:8770';
const N = 5;
const median = a => { const s = [...a].sort((x, y) => x - y); return s[Math.floor(s.length / 2)]; };
const max = a => Math.max(...a);
const stat = a => ({ median_ms: Math.round(median(a)), max_ms: Math.round(max(a)), runs: a.map(Math.round) });

const b = await m.launchBrowser({ port: 9460 });
const results = {};

async function timeToInteractive(tab, reload = false) {
  const t0 = Date.now();
  if (reload) await tab.send('Page.reload', { ignoreCache: true });
  else await tab.send('Page.navigate', { url: URL });
  for (let i = 0; i < 200; i++) {
    const r = await m.evaluate(tab, `(() => { const pn = document.querySelector('#project-name'); const cv = document.querySelector('#cv-before'); const ctx = cv && cv.getContext('2d'); let painted = false; if (cv && cv.width > 0) { try { const d = ctx.getImageData(0, 0, Math.min(cv.width, 200), Math.min(cv.height, 200)).data; for (let k = 0; k < d.length; k += 4) { if (d[k] > 40 || d[k+1] > 40 || d[k+2] > 40) { painted = true; break; } } } catch {} } return { name: pn?.textContent || '', painted }; })()`).catch(() => null);
    if (r && r.name && !r.name.includes('加载') && r.painted) return Date.now() - t0;
    await m.sleep(50);
  }
  return Date.now() - t0;
}

// 冷启动（新标签页）5次
const cold = [];
for (let i = 0; i < N; i++) {
  const t = await m.newTab(b.port, 'about:blank');
  const tab = await m.attach(b.port, t);
  await tab.send('Emulation.setDeviceMetricsOverride', { width: 1600, height: 900, deviceScaleFactor: 1, mobile: false });
  cold.push(await timeToInteractive(tab, false));
  await tab.send('Page.close').catch(() => {});
  tab.close();
}
results.cold_start_to_interactive = stat(cold);

// 热启动（同标签 reload）5次
const t = await m.newTab(b.port, URL);
const tab = await m.attach(b.port, t);
await tab.send('Emulation.setDeviceMetricsOverride', { width: 1600, height: 900, deviceScaleFactor: 1, mobile: false });
await m.sleep(2000);
const hot = [];
for (let i = 0; i < N; i++) { hot.push(await timeToInteractive(tab, true)); await m.sleep(300); }
results.hot_reload_to_interactive = stat(hot);

// 重复测试 5次（点击运行→badge 更新）
const repeat = [];
for (let i = 0; i < N; i++) {
  const t0 = Date.now();
  await m.evaluate(tab, `document.querySelector('#run-badge').textContent='__pending__'; document.querySelector('#btn-run').click()`);
  for (let k = 0; k < 200; k++) {
    const badge = await m.evaluate(tab, `document.querySelector('#run-badge')?.textContent`);
    if (badge && badge !== '__pending__' && badge !== '运行中') { repeat.push(Date.now() - t0); break; }
    await m.sleep(30);
  }
  await m.sleep(200);
}
results.repeat_test_run = stat(repeat);

// 缓存失效：修改规格（增删测试）后运行，验证重算（结果计数变化）
const beforeCount = await m.evaluate(tab, `document.querySelector('#result-count')?.textContent`);
await m.evaluate(tab, `(() => { const st = window.__studio; if (st && st.S.spec) { st.S.spec.tests.push({id:'TX'+Date.now(), assert:'component_exists', target:{designator:'R1'}}); st.S.specDirty=true; } })()`);
const t0 = Date.now();
await m.evaluate(tab, `document.querySelector('#run-badge').textContent='__pending__'; document.querySelector('#btn-run').click()`);
let invalidatedMs = null, afterCount = null;
for (let k = 0; k < 200; k++) {
  const badge = await m.evaluate(tab, `document.querySelector('#run-badge')?.textContent`);
  if (badge && badge !== '__pending__' && badge !== '运行中') { invalidatedMs = Date.now() - t0; afterCount = await m.evaluate(tab, `document.querySelector('#result-count')?.textContent`); break; }
  await m.sleep(30);
}
results.cache_invalidation = { before_count: beforeCount, after_count: afterCount, recompute_ms: Math.round(invalidatedMs), changed: beforeCount !== afterCount };

console.log(JSON.stringify(results, null, 2));
fs.writeFileSync(path.join(OUT, 'browser-perf.json'), JSON.stringify({ url: URL, ...results }, null, 2));
tab.close(); b.proc.kill(); process.exit(0);