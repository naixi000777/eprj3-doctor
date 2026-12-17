// 验收探针：深入 Board.schematic 结构找原理图图页 uuid，真正激活原理图页后验证守卫。
// 用法: lceda-pro invoke --session <id> --code-file sch-deep.js
const out = { probe: 'sch-deep', ranAt: new Date().toISOString(), steps: [] };
const step = (name, value) => { out.steps.push({ name, value }); return value; };
const errText = e => (e && e.message) ? `${e.name || 'Error'}: ${e.message}` : String(e);
function shape(o, depth) {
	depth = depth || 0;
	if (o === null || o === undefined) return o === null ? '(null)' : '(undefined)';
	if (typeof o !== 'object') return typeof o === 'function' ? '(fn)' : o;
	if (depth > 5) return '[deep]';
	if (Array.isArray(o)) return o.slice(0, 8).map(x => shape(x, depth + 1));
	const r = {};
	for (const k of Object.keys(o).slice(0, 40)) r[k] = shape(o[k], depth + 1);
	return r;
}
function collectUuids(o, acc, depth) {
	depth = depth || 0; acc = acc || [];
	if (!o || typeof o !== 'object' || depth > 6) return acc;
	if (Array.isArray(o)) { for (const x of o) collectUuids(x, acc, depth + 1); return acc; }
	for (const k of Object.keys(o)) {
		if (k === 'uuid' && typeof o[k] === 'string') acc.push({ uuid: o[k], name: o.name ?? null, parentKeys: Object.keys(o).join(',') });
		else collectUuids(o[k], acc, depth + 1);
	}
	return acc;
}

const p = await eda.dmt_Project.getCurrentProjectInfo();
out.project = p ? { uuid: p.uuid, friendlyName: p.friendlyName } : null;
const bs = await eda.dmt_Board.getAllBoardsInfo();
out.board0shape = bs?.[0] ? shape(bs[0], 0) : null;
const sch = bs?.[0]?.schematic;
const candidates = collectUuids(sch, [], 0);
out.schUuidCandidates = candidates;

let activated = null;
for (const cand of candidates) {
	try {
		const tabId = await eda.dmt_EditorControl.openDocument(cand.uuid);
		step(`openDocument.${cand.name || cand.uuid}`, { tabId: tabId ?? null });
		if (!tabId) continue;
		await eda.dmt_EditorControl.waitForDocumentReady(tabId);
		const cur = await eda.dmt_SelectControl.getCurrentDocumentInfo();
		if (cur && cur.documentType !== 3) {
			activated = { documentType: cur.documentType, uuid: cur.uuid, tabId: cur.tabId, via: cand };
			break;
		}
	}
	catch (e) { step(`openDocument.${cand.name || cand.uuid}.error`, errText(e)); }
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