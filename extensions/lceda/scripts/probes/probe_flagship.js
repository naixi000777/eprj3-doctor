// 读取旗舰工程 R1/R2 采购身份字段（验证三方不一致数据真实可读）
const boards = await eda.dmt_Board.getAllBoardsInfo();
if (!boards || !boards.length) return { ok: false, reason: 'no boards' };
const tabId = await eda.dmt_EditorControl.openDocument(boards[0].pcb.uuid);
if (!tabId) return { ok: false, reason: 'open failed' };
await eda.dmt_EditorControl.waitForDocumentReady(tabId).catch(() => false);
const all = await eda.pcb_PrimitiveComponent.getAll();
const pick = (all || []).filter(c => ['R1', 'R2'].includes(c.getState_Designator())).map(c => ({
	designator: c.getState_Designator(),
	primitiveId: c.getState_PrimitiveId(),
	value: (c.getState_OtherProperty() || {}).Value,
	manufacturerId: c.getState_ManufacturerId(),
	supplierId: c.getState_SupplierId(),
	footprint: (c.getState_Footprint() || {}).name,
	x: c.getState_X(), y: c.getState_Y(),
}));
return { ok: true, board: boards[0].name, componentCount: (all || []).length, pick };