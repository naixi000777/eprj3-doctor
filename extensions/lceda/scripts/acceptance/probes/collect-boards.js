// 验收探针：遍历工程全部 Board，逐板打开 PCB 并采集器件（板级隔离，只读）。
// 用法: lceda-pro invoke --session <id> --code-file collect-boards.js
const out = { probe: 'collect-boards', ranAt: new Date().toISOString(), steps: [] };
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

const p = await eda.dmt_Project.getCurrentProjectInfo().catch(() => undefined);
const b = await eda.dmt_Board.getCurrentBoardInfo().catch(() => undefined);
const d = await eda.dmt_SelectControl.getCurrentDocumentInfo().catch(() => undefined);
const bs = await eda.dmt_Board.getAllBoardsInfo().catch(() => undefined);
out.ctx = {
	project: p ? { uuid: p.uuid, friendlyName: p.friendlyName, name: p.name, lastModifiedAt: p.lastModifiedAt } : null,
	board: b ? { name: b.name, pcbUuid: b.pcb?.uuid ?? '', schUuid: b.schematic?.uuid ?? '' } : null,
	doc: d ? { type: d.documentType, uuid: d.uuid, tabId: d.tabId } : null,
	boards: (bs ?? []).map(x => ({ name: x.name, pcbUuid: x.pcb?.uuid ?? '', schUuid: x.schematic?.uuid ?? '' })),
};
const original = out.ctx.doc;
out.boards = [];
for (const bd of out.ctx.boards) {
	const entry = { name: bd.name, pcbUuid: bd.pcbUuid, schUuid: bd.schUuid };
	if (!bd.pcbUuid) { entry.skipped = '无PCB'; out.boards.push(entry); continue; }
	try {
		const tabId = await eda.dmt_EditorControl.openDocument(bd.pcbUuid);
		if (!tabId) { entry.skipped = '打开失败'; out.boards.push(entry); continue; }
		step(`waitForDocumentReady.${bd.name}`, await eda.dmt_EditorControl.waitForDocumentReady(tabId));
		let all; let lastErr; let threw = false;
		for (let i = 0; i < 10; i++) {
			try { all = await eda.pcb_PrimitiveComponent.getAll(); threw = false; break; }
			catch (e) { threw = true; lastErr = errText(e); await new Promise(r => setTimeout(r, 400)); }
		}
		if (threw) entry.getAll = { ok: false, error: lastErr };
		else entry.getAll = { ok: true, returnType: all === null ? 'null' : all === undefined ? 'undefined' : Array.isArray(all) ? 'array' : typeof all, length: all?.length ?? null };
		entry.components = (all ?? []).map(snap);
	}
	catch (e) { entry.error = errText(e); }
	out.boards.push(entry);
}
if (original?.uuid) { try { await eda.dmt_EditorControl.openDocument(original.uuid); } catch { /* 忽略 */ } }
return out;
