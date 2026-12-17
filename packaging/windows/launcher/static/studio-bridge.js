/* Windows 启动层注入 RC3 Studio 页面的轻量桥接：首页/退出入口 + 服务端报告导出。
   不修改 RC3 核心源码；仅在发行版响应中注入。 */
'use strict';
(function () {
  async function api(method, path, body) {
    const r = await fetch(path, { method, headers: { 'Content-Type': 'application/json' }, body: body ? JSON.stringify(body) : undefined });
    const raw = await r.text();
    let data = null;
    try { data = raw.trim() ? JSON.parse(raw) : null; } catch { data = null; }
    if (!r.ok) {
      const err = new Error((data && (data.message || data.error)) || `请求失败（HTTP ${r.status}）`);
      err.status = r.status;
      err.code = (data && data.error) || `http_${r.status}`;
      throw err;
    }
    if (data === null || typeof data !== 'object') throw new Error('服务返回了无效的 JSON 响应');
    return data;
  }
  function notify(msg, ok) {
    if (typeof window.toast === 'function') { window.toast(msg, ok ? 'ok' : 'error'); return; }
    console.log('[studio-bridge]', msg);
  }

  const bar = document.createElement('div');
  bar.id = 'win-launch-bar';
  bar.style.cssText = 'position:fixed;right:10px;bottom:34px;z-index:9999;display:flex;gap:6px;';
  const mkBtn = (text, title, fn) => {
    const b = document.createElement('button');
    b.textContent = text; b.title = title;
    b.style.cssText = 'background:#1c2027;color:#aab3c2;border:1px solid #363d4d;border-radius:4px;padding:4px 10px;font:12px "Segoe UI","Microsoft YaHei",sans-serif;cursor:pointer;';
    b.addEventListener('mouseenter', () => { b.style.color = '#2dd4bf'; b.style.borderColor = '#1a8f80'; });
    b.addEventListener('mouseleave', () => { b.style.color = '#aab3c2'; b.style.borderColor = '#363d4d'; });
    b.addEventListener('click', fn);
    return b;
  };
  bar.appendChild(mkBtn('⌂ 首页', '返回 Windows 首页', () => { location.href = '/'; }));
  bar.appendChild(mkBtn('⏻ 退出', '退出应用并停止本地服务', async () => {
    try { await api('POST', '/launch/api/exit', {}); } catch (e) { /* 服务可能已停止 */ }
    document.body.innerHTML = '<div style="display:flex;height:100vh;align-items:center;justify-content:center;background:#101317;color:#aab3c2;font:14px \'Segoe UI\',\'Microsoft YaHei\',sans-serif;">应用已退出，本地服务已停止。可以关闭此页面。</div>';
  }));
  document.body.appendChild(bar);

  /* 报告导出改走服务端（WebView2 无浏览器下载目录），写入本机报告目录。
     绑定用户当前已应用规格（无需先写盘）；服务端按该规格重算（rc3-win3 P0-2）。 */
  document.addEventListener('click', async (ev) => {
    const btn = ev.target && ev.target.closest ? ev.target.closest('#btn-export') : null;
    if (!btn) return;
    ev.stopImmediatePropagation();
    ev.preventDefault();
    try {
      const cur = (window.EPRJ3Studio && window.EPRJ3Studio.getSpec) ? window.EPRJ3Studio.getSpec() : null;
      const dirty = (window.EPRJ3Studio && window.EPRJ3Studio.isDirty) ? window.EPRJ3Studio.isDirty() : false;
      const r = await api('POST', '/launch/api/report/export', cur ? { spec: cur } : {});
      if (r.error) { notify('报告导出失败: ' + (r.message || r.error), false); return; }
      notify(`报告已导出：${r.filename}（${r.overall_status || '体检'}${dirty ? '·按当前已应用规格' : ''}）`, true);
      const open = mkBtn('📁 打开报告目录', r.reports_dir || '', () => api('POST', '/launch/api/report/open-dir', {}));
      open.style.cssText += 'position:fixed;right:10px;bottom:66px;z-index:9999;';
      document.body.appendChild(open);
      setTimeout(() => open.remove(), 12000);
    } catch (e) { notify('报告导出失败: ' + ((e && e.message) || '本地服务连接失败'), false); }
  }, true);

  /* 未打开工程时给出返回首页的明确指引 */
  fetch('/launch/api/state').then((r) => {
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    return r.json();
  }).then((s) => {
    if (s && s.loaded === false) {
      const tip = document.createElement('div');
      tip.setAttribute('role', 'status');
      tip.style.cssText = 'position:fixed;top:52px;left:50%;transform:translateX(-50%);z-index:9999;background:#1c2027;border:1px solid #f5a623;color:#f5a623;padding:8px 16px;border-radius:6px;font:12.5px "Segoe UI","Microsoft YaHei",sans-serif;';
      tip.append('尚未打开工程。');
      const link = document.createElement('a');
      link.href = '/';
      link.textContent = '返回首页选择工程';
      link.style.color = '#2dd4bf';
      tip.appendChild(link);
      document.body.appendChild(tip);
    }
  }).catch(() => { /* Studio 页面自身会显示可操作的加载错误 */ });
})();
