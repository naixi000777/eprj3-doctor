// 验收探针：Doctor 伴随服务未启动 —— sys_ClientUrl.request 请求未监听端口，记录 throw/错误码与捕获降级。
// 用法: lceda-pro invoke --session <id> --code-file companion-down.js [--args '{"url":"http://127.0.0.1:59999/health"}']
const args = (typeof __CLI__ !== 'undefined' && __CLI__.args) || {};
const url = args.url || 'http://127.0.0.1:59999/health';
const out = { probe: 'companion-down', ranAt: new Date().toISOString(), url };
const t0 = Date.now();
try {
	const resp = await eda.sys_ClientUrl.request(url, 'GET');
	out.result = { ok: true, threw: false, status: resp?.status ?? null, statusText: resp?.statusText ?? null };
	try { out.body = await resp.text(); } catch { /* 忽略 */ }
}
catch (e) {
	out.result = {
		ok: false, threw: true,
		name: e?.name ?? null, message: e?.message ?? null, string: String(e),
		stackHead: e?.stack ? String(e.stack).split('\n').slice(0, 3).join(' | ') : null,
	};
}
out.elapsedMs = Date.now() - t0;
out.degradation = {
	catchPattern: 'try { await eda.sys_ClientUrl.request(...) } catch (e) { 记录错误并提示，不崩溃 }',
	extensionUsesClientUrl: false,
	note: 'MVP 扩展源码（src/**）未调用 sys_ClientUrl（grep 证实）；伴随服务为可选增强。本探针验证 API 层错误可被 try/catch 捕获并优雅降级。',
	sourceRefs: ['src/index.ts:79-81 (catch 降级模式)', 'src/doctor/collect.ts:12-15 (.catch(() => undefined) 降级模式)'],
};
return out;
