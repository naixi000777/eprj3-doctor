// invoke1: 环境版本 + 工程信息 + 原理图/图页/PCB 清单（只读）
const version = await eda.sys_Environment.getEditorCurrentVersion();
const isClient = await eda.sys_Environment.isClient();
const isJLC = await eda.sys_Environment.isJLCEDAProEdition();
const proj = await eda.dmt_Project.getCurrentProjectInfo();
if (!proj) throw new Error('getCurrentProjectInfo returned undefined');
const schs = await eda.dmt_Schematic.getAllSchematicsInfo();
const pages = await eda.dmt_Schematic.getAllSchematicPagesInfo();
const pcbs = await eda.dmt_Pcb.getAllPcbsInfo();
return {
  env: { version: version, isClient: isClient, isJLCEDAProEdition: isJLC },
  project: { uuid: proj.uuid, name: proj.name, friendlyName: proj.friendlyName },
  schematics: schs.map(s => ({ name: s.name, uuid: s.uuid, parentBoardName: s.parentBoardName, pages: (s.page || []).map(p => ({ name: p.name, uuid: p.uuid })) })),
  pages: pages.map(p => ({ name: p.name, uuid: p.uuid, parentSchematicUuid: p.parentSchematicUuid, parentSchematicName: p.parentSchematicName })),
  pcbs: pcbs.map(b => ({ name: b.name, uuid: b.uuid })),
  counts: { schematics: schs.length, pages: pages.length, pcbs: pcbs.length }
};
