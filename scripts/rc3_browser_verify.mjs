// RC3 Studio 真实浏览器交互验证与截图（CDP 驱动 Chrome，零第三方依赖）。
// 用法: node scripts/rc3_browser_verify.mjs [--url http://127.0.0.1:8765] [--out docs/rc3/evidence] [--tag main]
import * as m from './cdp.mjs';
import fs from 'node:fs';
import path from 'node:path';

const argv = process.argv.slice(2);
function opt(name, def) { const i = argv.indexOf('--' + name); return i >= 0 ? argv[i + 1] : def; }
const URL = opt('url', 'http://127.0.0.1:8765');
const OUT = path.resolve(opt('out', 'docs/rc3/evidence'));
const TAG = opt('tag', 'main');
const PORT = parseInt(opt('port', '9444'), 10);
fs.mkdirSync(OUT, { recursive: true });

const errors = [];
const log = (...a) => console.log(`[${TAG}]`, ...a);
const shot = async (c, name) => { const f = path.join(OUT, `${TAG}-${name}.png`); await m.screenshot(c, f); log('shot', name); return f; };

const b = await m.launchBrowser({ port: PORT });
log('browser', b.version.Browser);
const t = await m.newTab(b.port, 'about:blank');
const c = await m.attach(b.port, t);
c.on('Runtime.exceptionThrown', (p) => errors.push('EXC: ' + JSON.stringify(p.exceptionDetails?.exception?.description || p.exceptionDetails?.text || p)));
c.on('Runtime.consoleAPICalled', (p) => { if (p.type === 'error') errors.push('CONSOLE: ' + (p.args || []).map(a => a.value || a.description || '').join(' ')); });

await m.setViewport(c, 1920, 1080);
await m.navigate(c, URL, 2500);

// 等待应用就绪
async function waitReady() {
  for (let i = 0; i < 40; i++) {
    const ready = await m.evaluate(c, `(() => {
      const pn = document.querySelector('#project-name');
      const cv = document.querySelector('#cv-before');
      return { name: pn ? pn.textContent : '', cw: cv ? cv.width : 0, ch: cv ? cv.height : 0 };
    })()`).catch(() => null);
    if (ready && ready.name && !ready.name.includes('加载') && ready.cw > 0) return ready;
    await m.sleep(400);
  }
  return null;
}
const ready = await waitReady();
log('ready', JSON.stringify(ready));
await m.sleep(800);
await shot(c, '01-main-1920');

// 选择 J1 元件（通过列表搜索定位）
async function selectComponent(desig) {
  return await m.evaluate(c, `(() => {
    const items = [...document.querySelectorAll('#comp-list [data-comp]')];
    const el = items.find(e => (e.querySelector('.desig')?.textContent || '').trim() === '${desig}');
    if (el) { el.click(); return 'clicked:' + el.dataset.comp; }
    return 'not-found:${desig}';
  })()`);
}
log('select J1:', await selectComponent('J1'));
await m.sleep(600);
await shot(c, '02-select-J1');

// 运行测试
await m.evaluate(c, `document.querySelector('#btn-run')?.click()`);
await m.sleep(1200);
const runState = await m.evaluate(c, `(() => {
  const rb = document.querySelector('#run-badge');
  const rc = document.querySelector('#result-count');
  return { run: rb ? rb.textContent : '', results: rc ? rc.textContent : '' };
})()`);
log('run state', JSON.stringify(runState));
await shot(c, '03-tests-run');

// 点击失败测试定位
const failClick = await m.evaluate(c, `(() => {
  const el = document.querySelector('#result-list [data-test="T001"]');
  if (el) { el.click(); return 'clicked-fail:T001'; }
  return 'no-fail-item';
})()`);
log('fail click:', failClick);
await m.sleep(800);
await shot(c, '04-fail-focus');

// 双画布对比
await m.evaluate(c, `document.querySelector('.tb-toggle[data-view="dual"]')?.click()`);
await m.sleep(800);
await shot(c, '05-dual-compare');

// 差异叠加
await m.evaluate(c, `document.querySelector('.tb-toggle[data-view="overlay"]')?.click()`);
await m.sleep(800);
await shot(c, '06-overlay-diff');

// 缩放交互（滚轮）
await m.evaluate(c, `document.querySelector('.tb-toggle[data-view="single"]')?.click()`);
await m.sleep(400);
const cvBox = await m.evaluate(c, `(() => { const r = document.querySelector('#cv-before').getBoundingClientRect(); return {x:r.x+r.width/2, y:r.y+r.height/2}; })()`);
await m.wheel(c, cvBox.x, cvBox.y, -600);
await m.sleep(500);
await shot(c, '07-zoomed');
await m.evaluate(c, `document.querySelector('#btn-fit')?.click()`);
await m.sleep(400);

// 规格 JSON 弹窗
await m.evaluate(c, `document.querySelector('#btn-spec-json')?.click()`);
await m.sleep(500);
await shot(c, '08-spec-json');
await m.evaluate(c, `document.querySelector('[data-close="modal-spec"]')?.click()`);
await m.sleep(300);

// 1440x900
await m.setViewport(c, 1440, 900);
await m.sleep(600);
await shot(c, '09-main-1440');

// 1366x768
await m.setViewport(c, 1366, 768);
await m.sleep(600);
await shot(c, '10-main-1366');

// 收集状态摘要
const summary = await m.evaluate(c, `(() => ({
  project: document.querySelector('#project-name')?.textContent,
  coverage: document.querySelector('#coverage-badge')?.textContent,
  run: document.querySelector('#run-badge')?.textContent,
  coord: document.querySelector('#sb-coord')?.textContent,
  zoom: document.querySelector('#sb-zoom')?.textContent,
  compCount: document.querySelector('#comp-count')?.textContent,
  netCount: document.querySelector('#net-count')?.textContent,
}))()`);
log('summary', JSON.stringify(summary));

fs.writeFileSync(path.join(OUT, `${TAG}-errors.json`), JSON.stringify(errors, null, 2));
log('errors', errors.length);
if (errors.length) log(errors.slice(0, 8).join('\n'));
fs.writeFileSync(path.join(OUT, `${TAG}-summary.json`), JSON.stringify({ ready, runState, summary, errors }, null, 2));

c.close(); b.proc.kill();
log('done');
process.exit(0);
