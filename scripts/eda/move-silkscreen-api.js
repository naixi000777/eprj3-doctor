// 可复用脚本：经官方对象 API 移动丝印文本（STRING 或元件位号 ATTR），只改 x/y，保存并读回验证。
// 用法：lceda-pro invoke --session <id> --code-file move-silkscreen-api.js --args '{"objectId":"<图元ID>","x":<新X mil>,"y":<新Y mil>,"pcbUuid":"<可选>","save":true}'
// 适用：apply-fix move_silkscreen 的官方 API 后端（非改文本）。坐标单位 mil。
const a = __CLI__.args || {};
if (!a.objectId || typeof a.x !== 'number' || typeof a.y !== 'number') throw new Error('args required: {objectId, x:number, y:number}');
async function sleep(ms) { await new Promise(r => eda.sys_Timer.setTimeoutTimer('mv-' + Math.random(), ms, r)); }

// 工程树就绪
let cur = null;
for (let k = 0; k < 20; k++) { cur = await eda.dmt_Project.getCurrentProjectInfo(); if (cur) break; await sleep(600); }
if (!cur) throw new Error('no current project');
await eda.dmt_Project.waitForReady(cur.uuid, 60000);
let pcbs = await eda.dmt_Pcb.getAllPcbsInfo();
for (let k = 0; k < 20 && (!pcbs || !pcbs.length); k++) { await sleep(600); await eda.dmt_Project.waitForReady(cur.uuid, 60000); pcbs = await eda.dmt_Pcb.getAllPcbsInfo(); }
if (!pcbs || !pcbs.length) throw new Error('no pcb');
const pcbUuid = a.pcbUuid || pcbs[0].uuid;
const tab = await eda.dmt_EditorControl.openDocument(pcbUuid);
if (!tab) throw new Error('open pcb failed');
if (!(await eda.dmt_EditorControl.waitForDocumentReady(tab, 60000))) throw new Error('pcb not ready');
await eda.dmt_EditorControl.activateDocument(tab);

// 定位对象类型：先 STRING 后 ATTR
let kind = null, before = null;
const s = await eda.pcb_PrimitiveString.get(a.objectId);
if (s) { kind = 'STRING'; before = { x: s.getState_X(), y: s.getState_Y(), text: s.getState_Text(), fontSize: s.getState_FontSize(), layer: s.getState_Layer(), lineWidth: s.getState_LineWidth(), alignMode: s.getState_AlignMode(), rotation: s.getState_Rotation() }; }
else {
  const at = await eda.pcb_PrimitiveAttribute.get(a.objectId);
  if (at) { kind = 'ATTR'; before = { x: at.getState_X(), y: at.getState_Y(), key: at.getState_Key(), value: at.getState_Value(), layer: at.getState_Layer(), fontSize: at.getState_FontSize(), valueVisible: at.getState_ValueVisible() }; }
}
if (!kind) throw new Error('object not found as STRING or ATTR: ' + a.objectId);

// 只改 x/y
if (kind === 'STRING') await eda.pcb_PrimitiveString.modify(a.objectId, { x: a.x, y: a.y });
else await eda.pcb_PrimitiveAttribute.modify(a.objectId, { x: a.x, y: a.y });

// 读回验证（modify 后须重新 get）
let after;
if (kind === 'STRING') { const r = await eda.pcb_PrimitiveString.get(a.objectId); after = { x: r.getState_X(), y: r.getState_Y(), text: r.getState_Text(), fontSize: r.getState_FontSize(), layer: r.getState_Layer(), lineWidth: r.getState_LineWidth(), alignMode: r.getState_AlignMode(), rotation: r.getState_Rotation() }; }
else { const r = await eda.pcb_PrimitiveAttribute.get(a.objectId); after = { x: r.getState_X(), y: r.getState_Y(), key: r.getState_Key(), value: r.getState_Value(), layer: r.getState_Layer(), fontSize: r.getState_FontSize(), valueVisible: r.getState_ValueVisible() }; }
const strip = o => { const c = Object.assign({}, o); delete c.x; delete c.y; return JSON.stringify(c); };
const onlyXYChanged = (after.x === a.x && after.y === a.y && strip(before) === strip(after));

let saved = null;
if (a.save !== false) saved = await eda.pcb_Document.save();
return { objectId: a.objectId, kind: kind, before: before, after: after, target: { x: a.x, y: a.y }, onlyXYChanged: onlyXYChanged, saved: saved };
