// Read-only inventory of editable PCB primitives through stable canvas APIs.
const out = { at: new Date().toISOString(), model: {} };
const project = await eda.dmt_Project.getCurrentProjectInfo();
out.project = project ? { uuid: project.uuid, friendlyName: project.friendlyName, name: project.name } : null;
function methodsOf(obj) {
  const names = new Set();
  let p = obj;
  while (p && p !== Object.prototype) {
    for (const n of Object.getOwnPropertyNames(p)) {
      if (typeof n === "string" && n.startsWith("getState_")) names.add(n);
    }
    p = Object.getPrototypeOf(p);
  }
  return [...names].sort();
}
function snapshot(obj) {
  const r = {};
  const names = methodsOf(obj);
  let keys = [];
  try { keys = Object.keys(obj); } catch (_) {}
  for (const n of names) {
    try {
      let v = obj[n]();
      if (v && typeof v === "object") {
        if (Array.isArray(v)) v = { arrayLength: v.length };
        else v = { objectKeys: Object.keys(v).slice(0, 20) };
      }
      r[n.replace(/^getState_/, "")] = v;
    } catch (e) { r[n.replace(/^getState_/, "")] = { error: String(e).slice(0, 160) }; }
  }
  if (names.length === 0) {
    try { for (const k of keys) { const v = obj[k]; r[k] = (v && typeof v === "object") ? { objectKeys: Object.keys(v).slice(0, 20) } : v; } } catch (_) {}
  }
  r.__keys = keys.slice(0, 60);
  r.__getters = names;
  return r;
}
async function inspect(name, fn) {
  try {
    const arr = await fn();
    if (!Array.isArray(arr)) { out.model[name] = { value: arr === undefined ? "undefined" : typeof arr }; return; }
    const rows = [];
    for (let i = 0; i < arr.length; i++) rows.push(snapshot(arr[i]));
    out.model[name] = { count: arr.length, rows };
  } catch (e) { out.model[name] = { error: String(e && e.stack || e) }; }
}
await inspect("components", () => eda.pcb_PrimitiveComponent.getAll());
await inspect("stringsAll", () => eda.pcb_PrimitiveString.getAll());
await inspect("stringsTopSilkLayer3", () => eda.pcb_PrimitiveString.getAll(3));
await inspect("attributes", () => eda.pcb_PrimitiveAttribute.getAll());
return out;
