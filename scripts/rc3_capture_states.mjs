// 采集 RC3 必需验收画面：PASS / INCONCLUSIVE / 假修复 / 大型工程 / 测试创建。
import * as m from './cdp.mjs';
import fs from 'node:fs';
import path from 'node:path';
const OUT = path.resolve('docs/rc3/evidence');
fs.mkdirSync(OUT, { recursive: true });
const log = (...a) => console.log(...a);
const b = await m.launchBrowser({ port: 9446 });
const t = await m.newTab(b.port, 'about:blank');
const c = await m.attach(b.port, t);
const allErrors = {};
let curTag = '';
c.on('Runtime.exceptionThrown', (p) => (allErrors[curTag] ||= []).push('EXC ' + (p.exceptionDetails?.exception?.description || p.exceptionDetails?.text)));
c.on('Runtime.consoleAPICalled', (p) => { if (p.type === 'error') (allErrors[curTag] ||= []).push('CON ' + (p.args || []).map(a => a.value || a.description || '').join(' ')); });

async function ready() {
  for (let i = 0; i < 50; i++) {
    const r = await m.evaluate(c, `(() => { const pn = document.querySelector('#project-name'); const cv = document.querySelector('#cv-before'); return { name: pn?.textContent || '', cw: cv?.width || 0 }; })()`).catch(() => null);
    if (r && r.name && !r.name.includes('加载') && r.cw > 0) return r;
    await m.sleep(400);
  }
  return null;
}
async function go(tag, url, w = 1920, h = 1080) {
  curTag = tag;
  await m.setViewport(c, w, h);
  await m.navigate(c, url, 2000);
  const r = await ready();
  await m.sleep(700);
  log(tag, 'ready', JSON.stringify(r));
  return r;
}
const shot = async (name) => { await m.screenshot(c, path.join(OUT, name + '.png')); log('shot', name); };
const run = async () => { await m.evaluate(c, `document.querySelector('#btn-run')?.click()`); await m.sleep(1300); };
const badge = async () => m.evaluate(c, `document.querySelector('#run-badge')?.textContent`);

// 1. PASS
await go('pass', 'http://127.0.0.1:8767');
await run();
log('pass badge', await badge());
await shot('state-pass-1920');

// 2. INCONCLUSIVE（无基线）
await go('inconclusive', 'http://127.0.0.1:8768');
await run();
log('inconclusive badge', await badge());
await shot('state-inconclusive-1920');

// 3. 假修复（删器件）
await go('fakefix', 'http://127.0.0.1:8769');
await run();
log('fakefix badge', await badge());
await shot('state-fakefix-dual');
await m.evaluate(c, `document.querySelector('#result-list [data-test="T005"]')?.click()`);
await m.sleep(800);
await shot('state-fakefix-deletion');

// 4. 大型工程（prompt-badge 2855 走线）
await go('large', 'http://127.0.0.1:8766');
await shot('state-large-board-1920');
const box = await m.evaluate(c, `(() => { const r = document.querySelector('#cv-before').getBoundingClientRect(); return { x: r.x + r.width / 2, y: r.y + r.height / 2 }; })()`);
await m.wheel(c, box.x, box.y, -900);
await m.sleep(600);
await shot('state-large-board-zoom');
const largeSummary = await m.evaluate(c, `(() => ({ comp: document.querySelector('#comp-count')?.textContent, net: document.querySelector('#net-count')?.textContent, zoom: document.querySelector('#sb-zoom')?.textContent, parse: document.querySelector('#sb-parse')?.textContent }))()`);
log('large summary', JSON.stringify(largeSummary));

// 5. 测试创建（选中 J1 → 锁定位置）
await go('create', 'http://127.0.0.1:8765');
await m.evaluate(c, `(() => { const el = [...document.querySelectorAll('#comp-list [data-comp]')].find(e => e.querySelector('.desig')?.textContent.trim() === 'J1'); el?.click(); })()`);
await m.sleep(600);
await m.evaluate(c, `document.querySelector('#ia-lock-pos')?.click()`);
await m.sleep(500);
await m.evaluate(c, `document.querySelector('#ia-lock-fp')?.click()`);
await m.sleep(500);
const specCount = await m.evaluate(c, `document.querySelector('#spec-count')?.textContent`);
log('create spec-count', specCount);
await shot('state-test-creation');

fs.writeFileSync(path.join(OUT, 'states-errors.json'), JSON.stringify(allErrors, null, 2));
log('errors', JSON.stringify(Object.fromEntries(Object.entries(allErrors).map(([k, v]) => [k, v.length]))));
c.close(); b.proc.kill();
log('done');
process.exit(0);