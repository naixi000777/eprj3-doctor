// v0.3.1 跨板定位真实回读（严格核验）：从 Board1 定位 Board2 R606（共享图元 ID），回读实际 PCB UUID+位号+选中集。
await eda.dmt_Project.waitForReady().catch(() => {});
let boards = await eda.dmt_Board.getAllBoardsInfo();
for (let i = 0; i < 10 && (!boards || boards.length < 2); i++) { await new Promise(r => setTimeout(r, 500)); boards = await eda.dmt_Board.getAllBoardsInfo(); }
if (!boards || boards.length < 2) return { ok: false, reason: 'need 2 boards' };
const b1 = boards[0].pcb.uuid, b2 = boards[1].pcb.uuid;
await eda.dmt_EditorControl.openDocument(b2);
let all2 = [];
for (let i = 0; i < 8; i++) { try { all2 = await eda.pcb_PrimitiveComponent.getAll(); if (all2) break; } catch { await new Promise(r => setTimeout(r, 400)); } }
const r606 = (all2 || []).find(c => c.getState_Designator() === 'R606');
if (!r606) return { ok: false, reason: 'no R606', designators: (all2 || []).map(c => c.getState_Designator()) };
const targetId = r606.getState_PrimitiveId();
// 当前切到 Board1，再定位 Board2 R606（严格核验流程）
await eda.dmt_EditorControl.openDocument(b1);
const before = await eda.dmt_SelectControl.getCurrentDocumentInfo();
await eda.dmt_EditorControl.openDocument(b2);
await eda.dmt_EditorControl.waitForDocumentReady('x').catch(() => false);
const doc = await eda.dmt_SelectControl.getCurrentDocumentInfo();
const got = await eda.pcb_PrimitiveComponent.get([targetId]);
const comp = Array.isArray(got) ? got[0] : got;
const actualDes = comp ? String(comp.getState_Designator() ?? '').trim() : null;
const identityOk = ('R606') === actualDes;
const selOk = await eda.pcb_SelectControl.doSelectPrimitives([targetId]);
const selIds = await eda.pcb_SelectControl.getAllSelectedPrimitives_PrimitiveId();
const selectOk = selOk && (selIds || []).includes(targetId);
return { ok: true, version: '0.3.1', board1uuid: b1, board2uuid: b2, targetId, activeBefore: before?.uuid, actualPcbUuid: doc?.uuid, actualDesignator: actualDes, identityOk, selectedIds: selIds, selectOk, correct: doc?.uuid === b2 && identityOk && selectOk };