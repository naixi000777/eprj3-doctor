// 验收探针：真实 API 采集工程上下文 + 当前激活 PCB 器件快照（只读）。
// 用法: lceda-pro invoke --session <id> --code-file collect-pcb.js [--args '{"boardIndex":0}']
// 字段映射与 src/doctor/collect.ts snapshotComponent 逐字对齐（value=otherProperty.Value 优先）。
const args = (typeof __CLI__ !== 'undefined' && __CLI__.args) || {};
const out = { probe: 'collect-pcb', ranAt: new Date().toISOString(), steps: [] };
const step = (name, value) => { out.steps.push({ name, value }); return value; };
const errText = e => (e && e.message) ? `${e.name || 'Error'}: ${e.message}` : String(e);

function snap(c) {
	const otherRaw = c.getState_OtherProperty() ?? {};
	const other = {};
	for (const k of Object.keys(otherRaw)) other[k] = String(otherRaw[k]);
	const value = String(otherRaw.Value ?? '').trim();
	const fp = c.getState_Footprint();
	return {
		primitiveId: c.getState_PrimitiveId(),
		designator: String(c.getState_Designator() ?? '').trim(),
		name: c.getState_Name() ?? '',
		value,
		valueSource: value ? 'instance_attr' : 'missing',
		manufacturer: c.getState_Manufacturer() ?? '',
		manufacturerId: String(c.getState_ManufacturerId() ?? '').trim(),
		supplier: c.getState_Supplier() ?? '',
		supplierId: String(c.getState_SupplierId() ?? '').trim(),
		footprintName: fp?.name ?? '',
		footprintUuid: fp?.uuid ?? '',
		x: c.getState_X(),
		y: c.getState_Y(),
		layer: c.getState_Layer(),
		addIntoBom: !!c.getState_AddIntoBom(),
		padCount: (c.getState_Pads() ?? []).length,
		otherProperty: other,
	};
}

const p = await eda.dmt_Project.getCurrentProjectInfo().catch(e => { step('getCurrentProjectInfo.error', errText(e)); return undefined; });
const b = await eda.dmt_Board.getCurrentBoardInfo().catch(e => { step('getCurrentBoardInfo.error', errText(e)); return undefined; });
let d = await eda.dmt_SelectControl.getCurrentDocumentInfo().catch(e => { step('getCurrentDocumentInfo.error', errText(e)); return undefined; });
const bs = await eda.dmt_Board.getAllBoardsInfo().catch(e => { step('getAllBoardsInfo.error', errText(e)); return undefined; });

out.editorVersion = eda.sys_Environment.getEditorCurrentVersion();
out.projectRaw = p ? {
	keys: Object.keys(p), uuid: p.uuid, friendlyName: p.friendlyName, name: p.name,
	lastModifiedAt: p.lastModifiedAt ?? null,
	hasLastModifiedAt: Object.prototype.hasOwnProperty.call(p, 'lastModifiedAt'),
} : null;
out.ctx = {
	project: p ? { uuid: p.uuid, friendlyName: p.friendlyName, name: p.name, lastModifiedAt: p.lastModifiedAt } : null,
	board: b ? { name: b.name, pcbUuid: b.pcb?.uuid ?? '', schUuid: b.schematic?.uuid ?? '' } : null,
	doc: d ? { type: d.documentType, uuid: d.uuid, tabId: d.tabId } : null,
	boards: (bs ?? []).map(x => ({ name: x.name, pcbUuid: x.pcb?.uuid ?? '', schUuid: x.schematic?.uuid ?? '' })),
};

if (args.ensurePcb !== false && (!d || d.documentType !== 3)) {
	const list = out.ctx.boards.length ? out.ctx.boards : (out.ctx.board ? [out.ctx.board] : []);
	const target = list[args.boardIndex ?? 0];
	if (target?.pcbUuid) {
		const tabId = await eda.dmt_EditorControl.openDocument(target.pcbUuid);
		step('openDocument.pcb', { board: target.name, tabId: tabId ?? null });
		if (tabId) step('waitForDocumentReady', await eda.dmt_EditorControl.waitForDocumentReady(tabId));
		d = await eda.dmt_SelectControl.getCurrentDocumentInfo().catch(() => undefined);
		out.ctx.doc = d ? { type: d.documentType, uuid: d.uuid, tabId: d.tabId } : null;
	}
}

try {
	const all = await eda.pcb_PrimitiveComponent.getAll();
	out.getAll = { ok: true, returnType: all === null ? 'null' : all === undefined ? 'undefined' : Array.isArray(all) ? 'array' : typeof all, length: all?.length ?? null };
	out.components = (all ?? []).map(snap);
}
catch (e) {
	out.getAll = { ok: false, error: errText(e) };
	out.components = [];
}
out.componentCount = out.components.length;
return out;
