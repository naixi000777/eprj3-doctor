// Explicitly load and activate the PCB document in an already-open project session.
const out = { at: new Date().toISOString() };
try { out.projectsPaths = await eda.sys_FileSystem.getProjectsPaths(); } catch (e) { out.projectsPathsError = String(e); }
try { out.edaPath = await eda.sys_FileSystem.getEdaPath(); } catch (e) { out.edaPathError = String(e); }
// Headless `open` returns before the project tree and document registry have
// finished populating. Poll the official readiness barrier instead of assuming
// the results are arrays on the first invocation (a fresh run can see undefined).
let project = null;
let readyProject = false;
let pcbs = [];
let boards = [];
const diagnostics = [];
let populatedAttempt = null;
for (let attempt = 1; attempt <= 80; attempt++) {
  try { readyProject = await eda.dmt_Project.waitForReady(undefined, 3000); } catch (e) { diagnostics.push("wait:" + String(e).slice(0, 100)); }
  try { project = await eda.dmt_Project.getCurrentProjectInfo(); } catch (e) { diagnostics.push("project:" + String(e).slice(0, 100)); }
  try { const v = await eda.dmt_Pcb.getAllPcbsInfo(); if (Array.isArray(v)) pcbs = v; } catch (e) { diagnostics.push("pcbs:" + String(e).slice(0, 100)); }
  try { const v = await eda.dmt_Board.getAllBoardsInfo(); if (Array.isArray(v)) boards = v; } catch (e) { diagnostics.push("boards:" + String(e).slice(0, 100)); }
  if ((boards.length || pcbs.length) && !populatedAttempt) populatedAttempt = attempt;
  if ((boards.length || pcbs.length) && project) break;
  await new Promise(resolve => setTimeout(resolve, 500));
}
out.attempts = populatedAttempt || 80;
out.pollDiagnostics = diagnostics.slice(0, 8);
out.project = project ? { uuid: project.uuid, friendlyName: project.friendlyName, name: project.name } : null;
out.projectReady = readyProject;
out.pcbs = pcbs.map(p => ({ uuid: p.uuid, name: p.name, parentBoardName: p.parentBoardName }));
out.boards = boards.map(b => ({ name: b.name, uuid: b.uuid, pcbUuid: b.pcb && b.pcb.uuid, schematicUuid: b.schematic && b.schematic.uuid }));
out.treeBefore = await eda.dmt_EditorControl.getSplitScreenTree();
const target = (boards[0] && boards[0].pcb && boards[0].pcb.uuid) || (pcbs[0] && pcbs[0].uuid);
if (!target) throw new Error("No PCB document found in project");
out.targetPcbUuid = target;
const openResult = await eda.dmt_EditorControl.openDocument(target);
out.openResult = openResult;
const tabId = typeof openResult === "string" ? openResult : (openResult && (openResult.tabId || openResult.id || openResult.uuid));
out.tabId = tabId;
out.readyStateImmediate = tabId ? await eda.dmt_EditorControl.getDocumentReadyState(tabId) : await eda.dmt_EditorControl.getDocumentReadyState(target);
out.ready = await eda.dmt_EditorControl.waitForDocumentReady(tabId || target, 90000);
out.readyStateAfter = await eda.dmt_EditorControl.getDocumentReadyState(tabId || target);
out.treeAfter = await eda.dmt_EditorControl.getSplitScreenTree();
try {
  const cur = await eda.dmt_Pcb.getCurrentPcbInfo();
  out.currentPcb = cur ? { uuid: cur.uuid, name: cur.name } : cur;
} catch (e) { out.currentPcbError = String(e); }
return out;
