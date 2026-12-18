// Task-specific official EasyEDA Pro API writer for the weather-station P2 ECO.
// Only P2 pose changes and explicit top-layer copper replacement on four GPIO nets
// are accepted. All validation that does not need editor state happens before writes.
const a = __CLI__.args || {};
const ALLOWED_NETS = new Set(["IO13", "IO14", "IO27", "IO33"]);
const report = {deleted_lines: [], deleted_vias: [], created_lines: [], created_vias: [], pads: [], moved: [], attrs: [], warnings: []};
const stateOf = o => {
  const r = {};
  for (const k of Object.getOwnPropertyNames(Object.getPrototypeOf(o))) {
    if (/^getState_/.test(k)) { try { r[k] = o[k](); } catch (e) {} }
  }
  return r;
};
function num(v) {
  if (typeof v !== "number" || !Number.isFinite(v)) throw new Error("non-finite number: " + v);
  return v;
}
function arr(v, key) {
  if (v === undefined) return [];
  if (!Array.isArray(v)) throw new Error(key + " must be an array");
  return v;
}
const delLines = [...new Set(arr(a.delete_lines, "delete_lines"))];
const delVias = [...new Set(arr(a.delete_vias, "delete_vias"))];
const moves = arr(a.component_moves, "component_moves");
const createLines = arr(a.create_lines, "create_lines");
if (delVias.length) throw new Error("this ECO does not permit deleting vias");
if (arr(a.create_vias, "create_vias").length) throw new Error("this ECO does not permit creating vias");
if (moves.length > 1) throw new Error("at most one P2 move is permitted");
for (const m of moves) {
  if (!m || m.designator !== "P2") throw new Error("only P2 may move");
  for (const k of Object.keys(m)) {
    if (!["designator", "x", "y", "rotation"].includes(k)) throw new Error("unsupported move field: " + k);
  }
}
for (const id of delLines) {
  if (typeof id !== "string") throw new Error("line id must be a string");
  const line = await eda.pcb_PrimitiveLine.get(id);
  if (!line) throw new Error("line not found: " + id);
  if (!ALLOWED_NETS.has(line.getState_Net())) throw new Error("line is outside approved nets: " + id);
}
for (const l of createLines) {
  if (!l || typeof l.net !== "string" || !ALLOWED_NETS.has(l.net)) throw new Error("create_lines.net outside approved nets");
  if (l.layer !== 1 && l.layer !== "top") throw new Error("only top-layer replacement copper is permitted");
  const w = num(l.width);
  if (!(w > 0 && w <= 200)) throw new Error("bad line width");
  for (const k of ["startX", "startY", "endX", "endY"]) num(l[k]);
}
if (delLines.length) await eda.pcb_PrimitiveLine.delete(delLines);
report.deleted_lines = delLines;
for (const m of moves) {
  const cs = await eda.pcb_PrimitiveComponent.getAll();
  const c = cs.find(x => x.getState_Designator() === "P2");
  if (!c) throw new Error("component not found: P2");
  const mod = {};
  for (const k of ["x", "y", "rotation"]) {
    if (m[k] !== undefined) mod[k] = num(m[k]);
  }
  if (!Object.keys(mod).length) throw new Error("empty P2 move");
  await eda.pcb_PrimitiveComponent.modify(c.getState_PrimitiveId(), mod);
  report.moved.push({designator: "P2", ...mod});
}
for (const l of createLines) {
  const r = await eda.pcb_PrimitiveLine.create(
    l.net, 1, num(l.startX), num(l.startY), num(l.endX), num(l.endY), num(l.width), false
  );
  const st = stateOf(r);
  report.created_lines.push({requested: l, primitiveId: st.getState_PrimitiveId || null});
}
report.saveReturned = await eda.pcb_Document.save();
await new Promise(r => setTimeout(r, 800));
return report;
