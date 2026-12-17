// 验收探针：在副本上真实修改一个器件属性 → 读取变更后快照 → 自动恢复原值（自包含、可回滚）。
// 用法: lceda-pro invoke --session <id> --code-file mutate-cycle.js --args '{"id":"<primitiveId>","prop":{"designator":"R1"},"restoreProp":{"designator":"R2"}}'
// 仅在 tmp 副本上运行；结束恢复原值，restoredOk 校验。
const args = (typeof __CLI__ !== 'undefined' && __CLI__.args) || {};
const out = { probe: 'mutate-cycle', ranAt: new Date().toISOString(), id: args.id, prop: args.prop, restoreProp: args.restoreProp };
const errText = e => (e && e.message) ? `${e.name || 'Error'}: ${e.message}` : String(e);
function snap(c) {
	const otherRaw = c.getState_OtherProperty() ?? {};
	const other = {}; for (const k of Object.keys(otherRaw)) other[k] = String(otherRaw[k]);
	const value = String(otherRaw.Value ?? '').trim();
	const fp = c.getState_Footprint();
	return {
		primitiveId: c.getState_PrimitiveId(), designator: String(c.getState_Designator() ?? '').trim(),
		name: c.getState_Name() ?? '', value, valueSource: value ? 'instance_attr' : 'missing',
		manufacturer: c.getState_Manufacturer() ?? '', manufacturerId: String(c.getState_ManufacturerId() ?? '').trim(),
		supplier: c.getState_Supplier() ?? '', supplierId: String(c.getState_SupplierId() ?? '').trim(),
		footprintName: fp?.name ?? '', footprintUuid: fp?.uuid ?? '',
		x: c.getState_X(), y: c.getState_Y(), layer: c.getState_Layer(),
		addIntoBom: !!c.getState_AddIntoBom(), padCount: (c.getState_Pads() ?? []).length, otherProperty: other,
	};
}
const readAll = async () => ((await eda.pcb_PrimitiveComponent.getAll()) ?? []).map(snap);
try {
	out.before = await readAll();
	const modified = await eda.pcb_PrimitiveComponent.modify(args.id, args.prop);
	out.modifyReturn = modified ? { designator: modified.getState_Designator(), supplierId: modified.getState_SupplierId(), addIntoBom: modified.getState_AddIntoBom() } : null;
	out.mutated = await readAll();
}
catch (e) { out.error = errText(e); }
// 恢复（无论前面是否成功都尝试）
try {
	await eda.pcb_PrimitiveComponent.modify(args.id, args.restoreProp);
	out.restored = await readAll();
	const key = a => JSON.stringify((a ?? []).map(c => [c.primitiveId, c.designator, c.supplierId, c.addIntoBom]));
	out.restoredOk = key(out.before) === key(out.restored);
}
catch (e) { out.restoreError = errText(e); out.restoredOk = false; }
return out;