// 验收探针：枚举工程文档树，真正激活一个原理图图页，再验证守卫与 getAll 行为。
// 用法: lceda-pro invoke --session <id> --code-file sch-pages.js
const out = { probe: 'sch-pages', ranAt: new Date().toISOString(), steps: [] };
const step = (name, value) => { out.steps.push({ name, value }); return value; };
const errText = e => (e && e.message) ? `${e.name || 'Error'}: ${e.message}` : String(e);

const p = await eda.dmt_Project.getCurrentProjectInfo();
out.project = p ? { uuid: p.uuid, friendlyName: p.friendlyName } : null;
// 工程 data 内的文档清单（图页/PCB/面板）
const docs = p?.data ?? [];
out.docs = docs.map(d => ({ keys: Object.keys(d), uuid: d.uuid, name: d.name, type: d.type ?? d.documentType ?? null }));

// 找原理图图页（type 1/2 为原理图类；3 为 PCB —— 以实际返回为准，逐个尝试非 PCB 文档）
let activated = null;
for (const d of docs) {
	const t = d.type ?? d.documentType;
	if (t === 3) continue;
	if (!d.uuid) continue;
	try {
		const tabId = await eda.dmt_EditorControl.openDocument(d.uuid);
		step(`openDocument.${d.name || d.uuid}`, { type: t ?? null, tabId: tabId ?? null });
		if (tabId) {
			await eda.dmt_EditorControl.waitForDocumentReady(tabId);
			const cur = await eda.dmt_SelectControl.getCurrentDocumentInfo();
			activated = cur ? { documentType: cur.documentType, uuid: cur.uuid, tabId: cur.tabId, name: d.name } : null;
			if (activated && activated.documentType !== 3) break;
		}
	}
	catch (e) { step(`openDocument.${d.name || d.uuid}.error`, errText(e)); }
}
out.activeDoc = activated;
try {
	const all = await eda.pcb_PrimitiveComponent.getAll();
	out.getAllWithSchActive = { ok: true, returnType: all === null ? 'null' : all === undefined ? 'undefined' : Array.isArray(all) ? 'array' : typeof all, length: all?.length ?? null };
}
catch (e) { out.getAllWithSchActive = { ok: false, threw: true, error: errText(e) }; }
const triggered = !p || activated?.documentType !== 3;
out.guard = {
	condition: '!ctx.project || ctx.doc?.type !== 3',
	triggered,
	panelMessage: triggered ? '请先在编辑器中打开并激活一个 PCB 文档。' : null,
	menuDialogMessage: triggered ? '请先打开并激活一个 PCB 文档，再运行检查。' : null,
	crashed: false,
};
return out;