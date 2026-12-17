// P1 性能口径修正：真实冷启动 = CLI studio 进程启动 → 首次浏览器交互成功（含服务启动+首次解析）。
// 另验证元件点击可交互；探针超时不计为成功样本。
import * as m from './cdp.mjs';
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
const OUT = path.resolve('docs/rc3/evidence');
const REPO = path.resolve('.');
const CLI = path.join(REPO, '.venv', 'Scripts', 'eprj3-doctor.exe');
const PROJECT = process.argv[2] || process.env.EPRJ3_FLAGSHIP_BOARD || '../rc3-demo-flagship/before';
const PORT = 8780;
const N = 3;
const median = a => [...a].sort((x, y) => x - y)[Math.floor(a.length / 2)];

async function measureCold() {
  const t0 = Date.now();
  const proc = spawn(CLI, ['studio', PROJECT, '--port', String(PORT), '--no-browser'], { stdio: 'ignore' });
  // 等服务就绪
  let up = false;
  for (let i = 0; i < 200; i++) {
    try { const r = await fetch(`http://127.0.0.1:${PORT}/api/health`); if (r.ok) { up = true; break; } } catch {}
    await m.sleep(50);
  }
  if (!up) { proc.kill(); return null; }
  const serverUpMs = Date.now() - t0;
  const b = await m.launchBrowser({ port: 9470 });
  const t = await m.newTab(b.port, 'about:blank');
  const c = await m.attach(b.port, t);
  await c.send('Emulation.setDeviceMetricsOverride', { width: 1600, height: 900, deviceScaleFactor: 1, mobile: false });
  await c.send('Page.navigate', { url: `http://127.0.0.1:${PORT}` });
  let interactiveMs = null, clicked = false;
  for (let i = 0; i < 400; i++) {
    const r = await m.evaluate(c, `(() => { const cv = document.querySelector('#cv-before'); let painted = false; if (cv && cv.width > 0) { try { const d = cv.getContext('2d').getImageData(0, 0, Math.min(cv.width, 200), Math.min(cv.height, 200)).data; for (let k = 0; k < d.length; k += 4) { if (d[k] > 40 || d[k+1] > 40 || d[k+2] > 40) { painted = true; break; } } } catch {} } return { name: document.querySelector('#project-name')?.textContent || '', painted }; })()`).catch(() => null);
    if (r && r.name && !r.name.includes('加载') && r.painted) {
      // 点击真实元件验证可交互
      clicked = await m.evaluate(c, `(() => { const el = document.querySelector('#comp-list [data-comp]'); if (el) { el.click(); return !!document.querySelector('#inspector')?.textContent.includes('位号'); } return false; })()`);
      if (clicked) { interactiveMs = Date.now() - t0; break; }
    }
    await m.sleep(50);
  }
  c.close(); b.proc.kill(); proc.kill();
  return interactiveMs != null ? { total_ms: interactiveMs, server_up_ms: serverUpMs, clicked } : null;
}

const samples = [];
for (let i = 0; i < N; i++) {
  const r = await measureCold();
  if (r) samples.push(r); else console.log('sample', i, 'TIMEOUT (不计为成功)');
  await m.sleep(500);
}
const totals = samples.map(s => s.total_ms);
const result = {
  caliber: "真实冷启动：CLI studio 进程启动 → 服务就绪 → 浏览器导航 → 画布绘制 → 点击真实元件可交互（含服务启动+首次解析）",
  note: "区别于 browser-perf.json 的 534ms（浏览器+服务已启动条件下新标签导航至初步绘制，不含服务启动/首次解析）",
  project: PROJECT, successful_samples: samples.length, timeouts_excluded: N - samples.length,
  total_ms_median: totals.length ? Math.round(median(totals)) : null,
  total_ms_max: totals.length ? Math.round(Math.max(...totals)) : null,
  samples,
};
console.log(JSON.stringify(result, null, 2));
fs.writeFileSync(path.join(OUT, 'perf-true-cold.json'), JSON.stringify(result, null, 2));
process.exit(0);
