// P0-2 真实客户端跨板定位回读核验：Board2 R6→R606（与 Board1 共享图元 ID），
// 从 Board1 上下文定位 Board2 的 R606，回读实际 PCB UUID 与位号。
await eda.dmt_Project.waitForReady().catch(() => {});
let boards = await eda.dmt_Board.getAllBoardsInfo();
for (let i = 0; i < 10 && (!boards || boards.length < 2); i++) { await new Promise(r => setTimeout(r, 500)); boards = await eda.dmt_Board.getAllBoardsInfo(); }
if (!boards || boards.length < 2) return { ok: false, reason: 'need 2 boards', boards: (boards || []).length };
const b1 = boards[0].pcb.uuid, b2 = boards[1].pcb.uuid;

// 在 Board2 找 R6 并改名 R606
await eda.dmt_EditorControl.openDocument(b2);
await eda.dmt_EditorControl.waitForDocumentReady('x').catch(() => false);
let all2 = [];
for (let i = 0; i < 8; i++) { try { all2 = await eda.pcb_PrimitiveComponent.getAll(); if (all2) break; } catch { await new Promise(r => setTimeout(r, 400)); } }
const r6 = (all2 || []).find(c => c.getState_Designator() === 'R6');
if (!r6) return { ok: false, reason: 'no R6 in board2', designators: (all2 || []).map(c => c.getState_Designator()) };
const targetId = r6.getState_PrimitiveId();
const a = r6.toAsync(); a.setState_Designator('R606'); await a.done();
await eda.pcb_Document.save().catch(() => {});

// Board1 的 R6 图元 ID（验证是否共享）
await eda.dmt_EditorControl.openDocument(b1);
let all1 = [];
for (let i = 0; i < 8; i++) { try { all1 = await eda.pcb_PrimitiveComponent.getAll(); if (all1) break; } catch { await new Promise(r => setTimeout(r, 400)); } }
const b1r6 = (all1 || []).find(c => c.getState_Designator() === 'R6');
const sharedId = b1r6 ? b1r6.getState_PrimitiveId() === targetId : null;

// 模拟 locate.ts：当前 Board1，定位 Board2 R606
await eda.dmt_EditorControl.openDocument(b1);
const before = await eda.dmt_SelectControl.getCurrentDocumentInfo();
await eda.dmt_EditorControl.openDocument(b2);
await eda.dmt_EditorControl.waitForDocumentReady('x').catch(() => false);
const doc = await eda.dmt_SelectControl.getCurrentDocumentInfo();
const got = await eda.pcb_PrimitiveComponent.get([targetId]);
const comp = Array.isArray(got) ? got[0] : got;
const actualDes = comp ? String(comp.getState_Designator() ?? '') : null;
await eda.pcb_SelectControl.doSelectPrimitives([targetId]);
const selIds = await eda.pcb_SelectControl.getAllSelectedPrimitives_PrimitiveId();
return { ok: true, board1uuid: b1, board2uuid: b2, targetId, sharedId, activeBefore: before?.uuid, actualPcbUuid: doc?.uuid, actualDesignator: actualDes, selectedIds: selIds, correct: doc?.uuid === b2 && actualDes === 'R606' };