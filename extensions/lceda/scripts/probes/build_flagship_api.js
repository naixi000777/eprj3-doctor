// 通过官方 API 构造旗舰物料案例（API 原生写入，字段可被扩展读取）
// R1: C23189(官方5.6k) + 0603WAF5101T5E(官方5.1k) + 设计10kΩ → 三方不一致 FAIL
// R2: C25804 + 0603WAF1002T5E + 10kΩ → 一致 PASS
// R3: C23186 + 0603WAF5101T5E + 5.1kΩ → 一致 PASS
await eda.dmt_Project.waitForReady().catch(() => {});
let boards = await eda.dmt_Board.getAllBoardsInfo();
for (let i = 0; i < 10 && (!boards || !boards.length); i++) {
	await new Promise(r => setTimeout(r, 500));
	boards = await eda.dmt_Board.getAllBoardsInfo();
}
if (!boards || !boards.length) return { ok: false, reason: 'no boards' };
const tabId = await eda.dmt_EditorControl.openDocument(boards[0].pcb.uuid);
if (!tabId) return { ok: false, reason: 'open failed' };
await eda.dmt_EditorControl.waitForDocumentReady(tabId).catch(() => false);
const all = await eda.pcb_PrimitiveComponent.getAll();
const want = {
	R1: { sup: 'C23189', mfr: '0603WAF5101T5E', val: '10kΩ' },
	R2: { sup: 'C25804', mfr: '0603WAF1002T5E', val: '10kΩ' },
	R3: { sup: 'C23186', mfr: '0603WAF5101T5E', val: '5.1kΩ' },
};
const modified = [];
const errors = [];
for (const c of all || []) {
	const des = c.getState_Designator();
	const w = want[des];
	if (!w) continue;
	try {
		const a = c.toAsync();
		a.setState_SupplierId(w.sup);
		a.setState_ManufacturerId(w.mfr);
		let valueSet = false;
		try { a.setAttribute('Value', w.val); valueSet = true; } catch (e) {
			try { a.setState_OtherProperty({ Value: w.val }); valueSet = true; } catch (e2) { errors.push(des + ':value:' + String(e2)); }
		}
		await a.done();
		modified.push({ des, valueSet });
	} catch (e) { errors.push(des + ':' + String(e)); }
}
await eda.pcb_Document.save().catch(() => {});
const all2 = await eda.pcb_PrimitiveComponent.getAll();
const pick = (all2 || []).filter(c => ['R1', 'R2', 'R3'].includes(c.getState_Designator())).map(c => ({
	des: c.getState_Designator(), sup: c.getState_SupplierId(), mfr: c.getState_ManufacturerId(), val: (c.getState_OtherProperty() || {}).Value,
}));
return { ok: true, modified, errors, pick };