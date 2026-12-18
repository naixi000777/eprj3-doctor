// Official getter snapshot only; never edits the project.
const state = o => {
  const r = {};
  for (const k of Object.getOwnPropertyNames(Object.getPrototypeOf(o))) {
    if (/^getState_/.test(k)) {
      try { r[k] = o[k](); } catch (e) { r[k] = "ERR:" + e.message; }
    }
  }
  return r;
};
const out = {};
for (const [name, obj] of [["pads", eda.pcb_PrimitivePad], ["lines", eda.pcb_PrimitiveLine], ["vias", eda.pcb_PrimitiveVia], ["components", eda.pcb_PrimitiveComponent], ["attributes", eda.pcb_PrimitiveAttribute]]) {
  const arr = await obj.getAll();
  out[name] = arr.map(state);
}
return out;
