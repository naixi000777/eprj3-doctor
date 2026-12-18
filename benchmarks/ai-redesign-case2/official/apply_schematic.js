// Model supplies only identity fields. No schematic wire/symbol mutation is exposed.
const a=__CLI__.args||{};
function clean(s){if(typeof s!=='string'||!s||s.length>64||/[\u0000-\u001f]/.test(s))throw new Error('bad schematic identity');return s;}
const allowed=['name','manufacturerId','supplierId'];
const mod={};
for(const k of allowed){if(a[k]!==undefined)mod[k]=clean(a[k]);}
if(Object.keys(mod).length===0)throw new Error('at least one schematic identity field required');
const cs=await eda.sch_PrimitiveComponent.getAll('part');
const u=cs.find(c=>c.getState_Designator()==='U1'); if(!u)throw new Error('U1 not found in schematic');
const id=u.getState_PrimitiveId();
const before={name:u.getState_Name(),manufacturerId:u.getState_ManufacturerId(),supplierId:u.getState_SupplierId()};
await eda.sch_PrimitiveComponent.modify(id,mod);
const v=await eda.sch_PrimitiveComponent.get(id);
const after={name:v.getState_Name(),manufacturerId:v.getState_ManufacturerId(),supplierId:v.getState_SupplierId()};
const saveReturned=await eda.sch_Document.save();
await new Promise(r=>setTimeout(r,800));
return {before,after,saveReturned,fields:Object.keys(mod)};
