// invoke2: 打开全部原理图图页 -> 一致性屏障 -> 按类型统计器件 -> 读网表（只读）
const pages = await eda.dmt_Schematic.getAllSchematicPagesInfo();
const opened = [];
for (const p of pages) {
  const tabId = await eda.dmt_EditorControl.openDocument(p.uuid);
  if (!tabId) throw new Error('openDocument failed for page ' + p.name);
  const ready = await eda.dmt_EditorControl.waitForDocumentReady(tabId, 60000);
  if (!ready) throw new Error('waitForDocumentReady=false for page ' + p.name);
  opened.push({ name: p.name, uuid: p.uuid, tabId: tabId });
}

// 网表/画布派生数据读取前的一致性屏障
const consistent = await eda.sch_Document.waitForAllDocsConsistent({ timeoutMs: 60000 });

// 按 ESCH_PrimitiveComponentType 枚举值逐类统计（allSchematicPages=true，需先打开全部图页）
const types = ['part', 'sheet', 'netflag', 'netport', 'nonElectrical_symbol', 'short_symbol', 'offPageConnector', 'diffPairsFlag', 'block_symbol'];
const byType = {};
for (const t of types) {
  const arr = await eda.sch_PrimitiveComponent.getAll(t, true);
  byType[t] = arr.length;
}
const all = await eda.sch_PrimitiveComponent.getAll(undefined, true);
const parts = await eda.sch_PrimitiveComponent.getAll('part', true);
const designators = parts.map(c => {
  try {
    if (typeof c.getState_Designator === 'function') return c.getState_Designator();
  } catch (e) {}
  return (c && c.designator) || null;
});

// 网表：JLCEDA(JSON) 与 Protel2(文本) 两种格式
const jlcRaw = await eda.sch_Netlist.getNetlist('JLCEDA');
const protelRaw = await eda.sch_Netlist.getNetlist('Protel2');
let jlcInfo = null;
let jlcNets = [];
try {
  const jlc = JSON.parse(jlcRaw);
  const comps = jlc.components || [];
  const netSet = new Set();
  for (const c of comps) {
    for (const pin of (c.pins || [])) {
      const n = pin.net || pin.netName;
      if (typeof n === 'string' && n.trim()) netSet.add(n.trim());
    }
  }
  jlcNets = Array.from(netSet).sort();
  jlcInfo = { topKeys: Object.keys(jlc), componentCount: comps.length, sampleComponent: comps[0] || null, derivedNets: jlcNets };
} catch (e) {
  jlcInfo = { parseError: String(e), rawHead: String(jlcRaw).slice(0, 400) };
}

return {
  openedPages: opened,
  consistentBarrier: consistent,
  schComponentCounts: { total: all.length, byType: byType, partDesignators: designators },
  netlist: { jlceda: jlcInfo, protel2: protelRaw }
};
