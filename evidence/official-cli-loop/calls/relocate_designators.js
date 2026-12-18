// Official PCB_PrimitiveAttribute.modify + PCB_Document.save workflow.
// Input args: {purpose, moves:[{designator, primitiveId, fromYMil, toYMil}]}
const a = __CLI__.args;
if (!a || !Array.isArray(a.moves) || a.moves.length === 0) throw new Error("moves required");
const pick = p => ({
  primitiveId: p.getState_PrimitiveId(),
  parentPrimitiveId: p.getState_ParentPrimitiveId(),
  key: p.getState_Key(),
  value: p.getState_Value(),
  layer: p.getState_Layer(),
  x: p.getState_X(),
  y: p.getState_Y(),
  valueVisible: p.getState_ValueVisible(),
  rotation: p.getState_Rotation(),
  fontSize: p.getState_FontSize(),
  lineWidth: p.getState_LineWidth()
});
const out = {
  startedAt: new Date().toISOString(),
  purpose: a.purpose || null,
  saveApi: "eda.pcb_Document.save()",
  modifyApi: "eda.pcb_PrimitiveAttribute.modify(primitiveId, {y})",
  moves: []
};
// Validate every target before the first write.
for (const m of a.moves) {
  const p = await eda.pcb_PrimitiveAttribute.get(m.primitiveId);
  if (!p) throw new Error("Attribute not found: " + m.primitiveId);
  const before = pick(p);
  if (before.key !== "Designator" || before.value !== m.designator || before.layer !== 3 || before.y !== m.fromYMil) {
    throw new Error("Unexpected precondition for " + m.designator + ": " + JSON.stringify(before));
  }
  out.moves.push({ designator: m.designator, primitiveId: m.primitiveId, expectedBefore: before });
}
for (let i = 0; i < a.moves.length; i++) {
  const m = a.moves[i];
  const rec = out.moves[i];
  const ret = await eda.pcb_PrimitiveAttribute.modify(m.primitiveId, { y: m.toYMil });
  rec.modifyReturnType = ret === undefined ? "undefined" : typeof ret;
  rec.modifyReturnPromiseIsObject = !!(ret && typeof ret === "object");
  const after = pick(await eda.pcb_PrimitiveAttribute.get(m.primitiveId));
  rec.expectedAfter = after;
  rec.ok = after.y === m.toYMil && after.x === rec.expectedBefore.x &&
    after.value === rec.expectedBefore.value && after.valueVisible === rec.expectedBefore.valueVisible;
  if (!rec.ok) throw new Error("Post-write verification failed for " + m.designator + ": " + JSON.stringify(after));
}
const saveReturned = await eda.pcb_Document.save();
out.saveReturned = saveReturned;
out.savedAt = new Date().toISOString();
return out;
