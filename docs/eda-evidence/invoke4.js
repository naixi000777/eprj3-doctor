// invoke4: 原理图 allSchematicPages 口径复核 + JLCEDA pinInfoMap 网络 + PCB 全量计数（只读）
// A. 原理图侧复核（allSchematicPages=true）
const types = ['part', 'sheet', 'netflag', 'netport', 'nonElectrical_symbol', 'short_symbol', 'offPageConnector', 'diffPairsFlag', 'block_symbol'];
const byTypeAll = {};
for (const t of types) byTypeAll[t] = (await eda.sch_PrimitiveComponent.getAll(t, true)).length;
const allTrue = await eda.sch_PrimitiveComponent.getAll(undefined, true);
const partsTrue = await eda.sch_PrimitiveComponent.getAll('part', true);
const desigsTrue = partsTrue.map(c => { try { return c.getState_Designator(); } catch (e) { return null; } });

// JLCEDA 网表：网络在 pinInfoMap 中
const jlc = JSON.parse(await eda.sch_Netlist.getNetlist('JLCEDA'));
const entries = Object.entries(jlc.components || {});
const netSet = new Set();
let pinMapSample = null;
for (const [k, c] of entries) {
  const pm = c && c.pinInfoMap;
  if (!pm) continue;
  const vals = Array.isArray(pm) ? pm : Object.values(pm);
  if (!pinMapSample) pinMapSample = { comp: k, mapKeys: Object.keys(pm).slice(0, 5), firstVal: vals[0] };
  for (const v of vals) {
    const n = v && (v.net || v.netName);
    if (typeof n === 'string' && n.trim()) netSet.add(n.trim());
  }
}
const jlcNets = Array.from(netSet).sort();

// B. PCB：打开 -> 就绪 -> 激活 -> 计数
const pcbs = await eda.dmt_Pcb.getAllPcbsInfo();
const pcbTab = await eda.dmt_EditorControl.openDocument(pcbs[0].uuid);
if (!pcbTab) throw new Error('open PCB failed');
const pcbReady = await eda.dmt_EditorControl.waitForDocumentReady(pcbTab, 60000);
if (!pcbReady) throw new Error('PCB not ready');
await eda.dmt_EditorControl.activateDocument(pcbTab);

const comps = await eda.pcb_PrimitiveComponent.getAll();
const compInfo = comps.map(c => ({ id: c.getState_PrimitiveId(), designator: c.getState_Designator() }));
const freePads = await eda.pcb_PrimitivePad.getAll();
let compPadTotal = 0;
const perCompPads = [];
for (const c of comps) {
  const id = c.getState_PrimitiveId();
  const pads = await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(id);
  compPadTotal += pads.length;
  perCompPads.push({ designator: c.getState_Designator(), pads: pads.length });
}
const lines = await eda.pcb_PrimitiveLine.getAll();
const lineInfo = lines.map(l => {
  const o = { id: l.getState_PrimitiveId() };
  try { if (typeof l.getState_Net === 'function') o.net = l.getState_Net(); } catch (e) {}
  try { if (typeof l.getState_LayerId === 'function') o.layer = l.getState_LayerId(); } catch (e) {}
  return o;
});
const arcs = await eda.pcb_PrimitiveArc.getAll();
const vias = await eda.pcb_PrimitiveVia.getAll();
const netNames = await eda.pcb_Net.getAllNetsName();

return {
  schAllPagesScope: { total: allTrue.length, byType: byTypeAll, partDesignators: desigsTrue },
  jlcedaPinMap: { sample: pinMapSample, nets: jlcNets },
  pcb: {
    name: pcbs[0].name, uuid: pcbs[0].uuid, tabId: pcbTab, ready: pcbReady,
    componentCount: comps.length, components: compInfo,
    freePadCount: freePads.length,
    componentPadTotal: compPadTotal, perComponentPads: perCompPads,
    padTotalCombined: freePads.length + compPadTotal,
    lineCount: lines.length, lines: lineInfo,
    arcCount: arcs.length, viaCount: vias.length,
    netNames: netNames, netCount: netNames.length
  }
};
