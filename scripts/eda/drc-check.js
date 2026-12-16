// 官方 DRC 交叉验证探针：触发真实检查并返回完整原始结果与规则配置。
// 用法：lceda-pro invoke --session <id> --code-file drc-check.js
// 注意：state=incomplete 或 failedItems>0 时不得把空违规列表当通过（调用方负责判定）。
async function sleep(ms) { await new Promise(r => eda.sys_Timer.setTimeoutTimer('drc-' + Math.random(), ms, r)); }
let cur = null;
for (let k = 0; k < 20; k++) { cur = await eda.dmt_Project.getCurrentProjectInfo(); if (cur) break; await sleep(600); }
if (!cur) throw new Error('no current project');
await eda.dmt_Project.waitForReady(cur.uuid, 60000);
let pcbs = await eda.dmt_Pcb.getAllPcbsInfo();
for (let k = 0; k < 20 && (!pcbs || !pcbs.length); k++) { await sleep(600); pcbs = await eda.dmt_Pcb.getAllPcbsInfo(); }
if (!pcbs || !pcbs.length) throw new Error('no pcb');
const tab = await eda.dmt_EditorControl.openDocument(pcbs[0].uuid);
if (!(await eda.dmt_EditorControl.waitForDocumentReady(tab, 60000))) throw new Error('pcb not ready');
await eda.dmt_EditorControl.activateDocument(tab);
const configurations = await eda.pcb_Drc.getAllRuleConfigurations();
const result = await eda.pcb_Drc.checkDetailed();
return { configurations: configurations, result: result };