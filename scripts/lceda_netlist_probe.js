const out = {};
out.srcNetlist_methods = Object.keys(eda.sch_SourceNetlist || {});
out.netlist_methods = Object.keys(eda.sch_Netlist || {});
out.doc_methods = Object.keys(eda.sch_Document || {}).slice(0, 30);
// 尝试源网表区域查询（整张图纸大范围）
try {
  if (eda.sch_SourceNetlist.getNetlistInRegion) {
    const r = await eda.sch_SourceNetlist.getNetlistInRegion({ x: -10000, y: -10000, width: 100000, height: 100000 });
    out.region = { type: typeof r, keys: r && typeof r === 'object' ? Object.keys(r) : null, sample: JSON.stringify(r).slice(0, 1200) };
  }
} catch (e) { out.region_err = String(e).slice(0, 200); }
// 尝试激活文档后导出
try {
  if (eda.sch_Document.activate) await eda.sch_Document.activate();
  const n = await eda.sch_Netlist.getNetlist('Protel2');
  out.after_activate = { len: (n || '').length, sample: (n || '').slice(0, 800) };
} catch (e) { out.activate_err = String(e).slice(0, 200); }
return out;