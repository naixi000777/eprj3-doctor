// invoke3: 逐页激活计数 + 已加载标签页 + JLCEDA 网表解析（只读）
// 1. 分屏树里已加载的标签页
const tree = await eda.dmt_EditorControl.getSplitScreenTree();
const rawTabs = [];
(function walk(node) {
  if (node && node.tabs) rawTabs.push(...node.tabs);
  ((node && node.children) || []).forEach(walk);
})(tree);
const firstTabKeys = rawTabs[0] ? Object.keys(rawTabs[0]) : [];
const loadedTabs = rawTabs.map(t => ({ title: t.title, id: t.id, tabId: t.tabId, documentUuid: t.documentUuid, name: t.name }));

// 2. 逐页：打开 -> 就绪 -> 激活 -> 当前页计数（不带 allSchematicPages）
const pages = await eda.dmt_Schematic.getAllSchematicPagesInfo();
const perPage = [];
for (const p of pages) {
  const tabId = await eda.dmt_EditorControl.openDocument(p.uuid);
  if (!tabId) throw new Error('openDocument failed: ' + p.name);
  const ready = await eda.dmt_EditorControl.waitForDocumentReady(tabId, 60000);
  if (!ready) throw new Error('not ready: ' + p.name);
  const activated = await eda.dmt_EditorControl.activateDocument(tabId);
  if (!activated) throw new Error('activate failed: ' + p.name);
  await eda.dmt_EditorControl.waitForDocumentReady(tabId, 60000);
  const total = (await eda.sch_PrimitiveComponent.getAll()).length;
  const parts = await eda.sch_PrimitiveComponent.getAll('part');
  const sheet = (await eda.sch_PrimitiveComponent.getAll('sheet')).length;
  const netflag = (await eda.sch_PrimitiveComponent.getAll('netflag')).length;
  const designators = parts.map(c => { try { return c.getState_Designator(); } catch (e) { return null; } });
  perPage.push({ name: p.name, total: total, part: parts.length, sheet: sheet, netflag: netflag, designators: designators });
}
const sum = perPage.reduce((a, p) => ({ total: a.total + p.total, part: a.part + p.part, sheet: a.sheet + p.sheet, netflag: a.netflag + p.netflag }), { total: 0, part: 0, sheet: 0, netflag: 0 });

// 3. 仿真页探针：若仿真文档已加载，激活并计数（验证 U1/U2 来源）
const simProbe = [];
const simTabs = rawTabs.filter(t => /Simulide|NGspice|Simulation/i.test(String(t.title || t.name || '')));
for (const t of simTabs) {
  const tabId = t.id || t.tabId;
  try {
    const ready = await eda.dmt_EditorControl.waitForDocumentReady(tabId, 30000);
    const activated = await eda.dmt_EditorControl.activateDocument(tabId);
    if (!activated) { simProbe.push({ title: t.title, activateFailed: true }); continue; }
    const total = (await eda.sch_PrimitiveComponent.getAll()).length;
    const parts = await eda.sch_PrimitiveComponent.getAll('part');
    const sheet = (await eda.sch_PrimitiveComponent.getAll('sheet')).length;
    const designators = parts.map(c => { try { return c.getState_Designator(); } catch (e) { return null; } });
    simProbe.push({ title: t.title, ready: ready, total: total, part: parts.length, sheet: sheet, designators: designators });
  } catch (e) {
    simProbe.push({ title: t.title, error: String(e) });
  }
}

// 4. JLCEDA 网表（components 为对象映射）
const jlcRaw = await eda.sch_Netlist.getNetlist('JLCEDA');
const jlc = JSON.parse(jlcRaw);
const compEntries = Object.entries(jlc.components || {});
const netSet = new Set();
for (const [, c] of compEntries) {
  const pins = c && c.pins;
  const pinList = Array.isArray(pins) ? pins : (pins && typeof pins === 'object' ? Object.values(pins) : []);
  for (const pin of pinList) {
    const n = pin && (pin.net || pin.netName);
    if (typeof n === 'string' && n.trim()) netSet.add(n.trim());
  }
}
const sample = compEntries[0] ? { key: compEntries[0][0], valueKeys: Object.keys(compEntries[0][1] || {}), pinsSample: (compEntries[0][1] || {}).pins } : null;
const jlcDesignators = compEntries.map(([, c]) => (c && c.props && (c.props.Designator || c.props.designator)) || null);

return {
  firstTabKeys: firstTabKeys,
  loadedTabs: loadedTabs,
  perPage: perPage,
  perPageSum: sum,
  simProbe: simProbe,
  jlcedaNetlist: { componentCount: compEntries.length, designators: jlcDesignators, nets: Array.from(netSet).sort(), sample: sample }
};
