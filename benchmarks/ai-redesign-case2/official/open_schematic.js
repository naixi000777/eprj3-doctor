const out={};
try { out.pages=await eda.dmt_Schematic.getAllSchematicPagesInfo(); } catch(e){out.pagesErr=String(e)}
let pages=[];
try { const v=await eda.dmt_Schematic.getAllSchematicPagesInfo(); if(Array.isArray(v))pages=v; } catch(e){}
const target=pages[0] && (pages[0].uuid || pages[0].id);
out.target=target||null;
if(target){
 const res=await eda.dmt_EditorControl.openDocument(target);
 out.openResult=res;
 const tab=typeof res==='string'?res:(res&&(res.tabId||res.id||res.uuid));
 out.ready=await eda.dmt_EditorControl.waitForDocumentReady(tab||target,60000);
 out.state=await eda.dmt_EditorControl.getDocumentReadyState(tab||target);
}
try {
 const cs=await eda.sch_PrimitiveComponent.getAll('part');
 out.comps=cs.map(c=>{const o={};for(const k of Object.getOwnPropertyNames(Object.getPrototypeOf(c)))if(/^getState_/.test(k)){try{o[k]=c[k]()}catch(e){o[k]='ERR'}}return o;});
} catch(e){out.compsErr=String(e)}
return out;
