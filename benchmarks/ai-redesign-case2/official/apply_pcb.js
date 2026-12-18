const a = __CLI__.args || {};
const report = {deleted_lines:[],deleted_vias:[],created_lines:[],created_vias:[],pads:[],moved:[],attrs:[],warnings:[]};
const stateOf = o => { const r={}; for(const k of Object.getOwnPropertyNames(Object.getPrototypeOf(o))) if(/^getState_/.test(k)){try{r[k]=o[k]()}catch(e){}} return r; };
function num(v){ if(typeof v!=='number'||!Number.isFinite(v)) throw new Error('non-finite number: '+v); return v; }
// Validate target existence and requested deletions before any write.
const delLines=[...new Set(a.delete_lines||[])];
const delVias=[...new Set(a.delete_vias||[])];
for(const id of delLines){ if(!(await eda.pcb_PrimitiveLine.get(id))) throw new Error('line not found: '+id); }
for(const id of delVias){ if(!(await eda.pcb_PrimitiveVia.get(id))) throw new Error('via not found: '+id); }
if(delLines.length) await eda.pcb_PrimitiveLine.delete(delLines);
report.deleted_lines=delLines;
if(delVias.length) await eda.pcb_PrimitiveVia.delete(delVias);
report.deleted_vias=delVias;
for(const m of (a.component_moves||[])){
  const cs=await eda.pcb_PrimitiveComponent.getAll(); const c=cs.find(x=>x.getState_Designator()===m.designator); if(!c) throw new Error('component not found: '+m.designator);
  const mod={}; for(const k of ['x','y','rotation','layer']){if(m[k]!==undefined) mod[k]=num(m[k]);}
  await eda.pcb_PrimitiveComponent.modify(c.getState_PrimitiveId(),mod); report.moved.push({designator:m.designator,...mod});
}
if(a.u1_pad_nets){
  const cs=await eda.pcb_PrimitiveComponent.getAll(); const u=cs.find(x=>x.getState_Designator()==='U1'); if(!u) throw new Error('U1 not found');
  const prefix=u.getState_PrimitiveId();
  for(const [pin,net] of Object.entries(a.u1_pad_nets)){
    if(!/^[1-6]$/.test(pin)||typeof net!=='string'||!net) throw new Error('bad U1 pad mapping');
    await eda.pcb_PrimitivePad.modify(prefix+'e'+pin,{net}); report.pads.push({pin,net});
  }
}
if(a.u1_device){
  if(typeof a.u1_device!=='string'||a.u1_device.length>64) throw new Error('bad u1_device');
  const cs=await eda.pcb_PrimitiveComponent.getAll(); const u=cs.find(x=>x.getState_Designator()==='U1'); if(!u) throw new Error('U1 not found');
  // Device is a library UUID internally; the human-readable replacement marker is
  // the component instance custom property "Value", written via official modify().
  const o=u.getState_OtherProperty();
  await eda.pcb_PrimitiveComponent.modify(u.getState_PrimitiveId(),{otherProperty:{...o,'Value':a.u1_device}});
  report.attrs.push({property:'Value',value:a.u1_device});
}
for(const l of (a.create_lines||[])){
  const net=String(l.net); const layer=Number(l.layer); const width=num(l.width); if(!['top','bottom'].includes(String(l.layer))&&![1,2].includes(layer)) {}
  if(!(Number.isInteger(layer)&&layer>=1&&layer<=32)||width<=0||width>200) throw new Error('bad line parameters');
  const r=await eda.pcb_PrimitiveLine.create(net,layer,num(l.startX),num(l.startY),num(l.endX),num(l.endY),width,false);
  const st=stateOf(r); report.created_lines.push({requested:l,primitiveId:st.getState_PrimitiveId||null});
}
for(const v of (a.create_vias||[])){
  const net=String(v.net); const x=num(v.x),y=num(v.y),hole=num(v.hole),dia=num(v.diameter); if(hole<=0||dia<=hole||dia>200) throw new Error('bad via parameters');
  const r=await eda.pcb_PrimitiveVia.create(net,x,y,hole,dia,0,'',null,false);
  const st=stateOf(r); report.created_vias.push({requested:v,primitiveId:st.getState_PrimitiveId||null});
}
report.saveReturned=await eda.pcb_Document.save();
await new Promise(r=>setTimeout(r,800));
return report;
