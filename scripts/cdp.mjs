// 最小 Chrome DevTools Protocol 客户端（Node 24 内置 WebSocket/fetch，零第三方依赖）。
// 用于 RC3 Studio 真实浏览器交互验证与截图。
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

const CHROME_CANDIDATES = [
  process.env.EPRJ3_CHROME || '',
  'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
  'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',
  'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
  'C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe',
];

export function findBrowser() {
  for (const p of CHROME_CANDIDATES) if (p && fs.existsSync(p)) return p;
  throw new Error('未找到 Chrome/Edge');
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// port=0 lets Chrome pick a free loopback port and write it to DevToolsActivePort.
// This avoids ephemeral-port races on hosted Windows runners. If one installed
// browser (e.g. Chrome) cannot start, try the other installed browser before failing.
export async function launchBrowser({ port = 0, headless = true } = {}) {
  const candidates = [...new Set(CHROME_CANDIDATES.filter((p) => p && fs.existsSync(p)))];
  if (!candidates.length) throw new Error('未找到 Chrome/Edge');
  const failures = [];
  for (const exe of candidates) {
    const userDataDir = fs.mkdtempSync(path.join(os.tmpdir(), 'rc3-cdp-'));
    const args = [
      headless ? '--headless=new' : '',
      `--remote-debugging-port=${port}`,
      '--remote-debugging-address=127.0.0.1',
      `--user-data-dir=${userDataDir}`,
      '--no-first-run', '--no-default-browser-check', '--disable-gpu',
      '--hide-scrollbars', '--disable-extensions', '--force-device-scale-factor=1',
      '--no-sandbox', '--disable-dev-shm-usage', '--disable-background-networking',
      '--disable-component-update', '--disable-sync', '--metrics-recording-only',
      '--mute-audio', '--enable-logging=stderr', '--v=0',
      'about:blank',
    ].filter(Boolean);
    const proc = spawn(exe, args, { stdio: ['ignore', 'ignore', 'pipe'], windowsHide: true });
    let stderr = '';
    let exited = false;
    let exitInfo = '';
    proc.stderr?.on('data', (chunk) => { stderr = (stderr + chunk.toString()).slice(-3000); });
    proc.once('error', (err) => { exited = true; exitInfo = `spawn error: ${err.message}`; });
    proc.once('exit', (code, signal) => { exited = true; exitInfo = `exit code=${code} signal=${signal}`; });
    let version = null;
    let actualPort = port;
    for (let i = 0; i < 80; i++) {
      if (!exited) {
        try {
          if (port === 0) {
            const activePortFile = path.join(userDataDir, 'DevToolsActivePort');
            if (fs.existsSync(activePortFile)) {
              const candidatePort = Number(fs.readFileSync(activePortFile, 'utf8').split(/\r?\n/)[0]);
              if (Number.isInteger(candidatePort) && candidatePort > 0) actualPort = candidatePort;
            }
          }
          if (actualPort > 0) {
            const r = await fetch(`http://127.0.0.1:${actualPort}/json/version`, { signal: AbortSignal.timeout(700) });
            if (r.ok) { version = await r.json(); break; }
          }
        } catch { /* browser still starting */ }
      }
      if (exited) break;
      await sleep(250);
    }
    if (version) return { proc, port: actualPort, userDataDir, version, exe };
    try { if (!exited) proc.kill(); } catch { /* ignore */ }
    const tail = stderr.replace(/\s+/g, ' ').trim().slice(-700);
    failures.push(`${path.basename(exe)} (${exitInfo || 'debug endpoint timeout'}${tail ? '; stderr: ' + tail : ''})`);
    await sleep(250);
    try { fs.rmSync(userDataDir, { recursive: true, force: true, maxRetries: 3, retryDelay: 100 }); } catch { /* best effort */ }
  }
  throw new Error(`浏览器调试端口未就绪；已尝试 ${failures.join(' | ')}`);
}

export async function newTab(port, url = 'about:blank') {
  // 新版 Chrome /json/new 需要 PUT
  let res = await fetch(`http://127.0.0.1:${port}/json/new?${encodeURIComponent(url)}`, { method: 'PUT' });
  if (!res.ok) res = await fetch(`http://127.0.0.1:${port}/json/new?${encodeURIComponent(url)}`);
  return res.json();
}

export class CDP {
  constructor(wsUrl) { this.wsUrl = wsUrl; this.id = 0; this.pending = new Map(); this.handlers = new Map(); }
  connect() {
    return new Promise((resolve, reject) => {
      this.ws = new WebSocket(this.wsUrl);
      this.ws.onopen = () => resolve(this);
      this.ws.onerror = (e) => reject(e);
      this.ws.onmessage = (ev) => {
        const msg = JSON.parse(ev.data);
        if (msg.id && this.pending.has(msg.id)) {
          const { resolve, reject } = this.pending.get(msg.id);
          this.pending.delete(msg.id);
          msg.error ? reject(new Error(JSON.stringify(msg.error))) : resolve(msg.result);
        } else if (msg.method) {
          (this.handlers.get(msg.method) || []).forEach((cb) => cb(msg.params));
        }
      };
    });
  }
  send(method, params = {}) {
    const id = ++this.id;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.ws.send(JSON.stringify({ id, method, params }));
    });
  }
  on(method, cb) { if (!this.handlers.has(method)) this.handlers.set(method, []); this.handlers.get(method).push(cb); }
  close() { try { this.ws.close(); } catch {} }
}

export async function attach(port, target) {
  const c = new CDP(target.webSocketDebuggerUrl);
  await c.connect();
  await c.send('Page.enable');
  await c.send('Runtime.enable');
  await c.send('DOM.enable');
  return c;
}

export async function navigate(c, url, waitMs = 1500) {
  await c.send('Page.navigate', { url });
  await sleep(waitMs);
}

export async function setViewport(c, width, height) {
  await c.send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false });
  await sleep(400);
}

export async function evaluate(c, expression) {
  const r = await c.send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
  if (r.exceptionDetails) throw new Error(JSON.stringify(r.exceptionDetails));
  return r.result.value;
}

export async function screenshot(c, file) {
  const { data } = await c.send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: false });
  fs.writeFileSync(file, Buffer.from(data, 'base64'));
  return file;
}

export async function click(c, x, y) {
  await c.send('Input.dispatchMouseEvent', { type: 'mousePressed', x, y, button: 'left', clickCount: 1 });
  await c.send('Input.dispatchMouseEvent', { type: 'mouseReleased', x, y, button: 'left', clickCount: 1 });
}

export async function wheel(c, x, y, deltaY) {
  await c.send('Input.dispatchMouseEvent', { type: 'mouseWheel', x, y, deltaX: 0, deltaY });
}

export { sleep };
