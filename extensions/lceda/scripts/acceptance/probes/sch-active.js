// 验收探针：激活原理图页，验证检查守卫提示（不崩溃），并记录此时 PCB getAll 的真实行为。
// 用法: lceda-pro invoke --session <id> --code-file sch-active.js
const out = { probe: 'sch-active', ranAt: new Date().toISOString(), steps: [] };
const step = (name, value) => { out.steps.push({ name, value }); return value; };
const errText = e => (e && e.message) ? `${e.name || 'Error'}: ${e.message}` : String(e);

const p = await eda.dmt_Project.getCurrentProjectInfo().catch(() => undefined);
const bs = await eda.dmt_Board.getAllBoardsInfo().catch(() => undefined);
out.project = p ? { uuid: p.uuid, friendlyName: p.friendlyName } : null;
const boards = (bs ?? []).map(x => ({ name: x.name, pcbUuid: x.pcb?.uuid ?? '', schUuid: x.schematic?.uuid ?? '' }));
out.boards = boards;
const schUuid = boards[0]?.schUuid;
if (!schUuid) { out.error = '工程无原理图文档'; return out; }
const tabId = await eda.dmt_EditorControl.openDocument(schUuid);
step('openDocument.sch', { schUuid, tabId: tabId ?? null });
if (tabId) step('waitForDocumentReady', await eda.dmt_EditorControl.waitForDocumentReady(tabId));
const d = await eda.dmt_SelectControl.getCurrentDocumentInfo().catch(e => { step('getCurrentDocumentInfo.error', errText(e)); return undefined; });
out.activeDoc = d ? { documentType: d.documentType, uuid: d.uuid, tabId: d.tabId } : null;

try {
	const all = await eda.pcb_PrimitiveComponent.getAll();
	out.getAllInSch = { ok: true, returnType: all === null ? 'null' : all === undefined ? 'undefined' : Array.isArray(all) ? 'array' : typeof all, length: all?.length ?? null };
}
catch (e) { out.getAllInSch = { ok: false, threw: true, error: errText(e) }; }

// 与 src/panel-entry.ts:51 / src/index.ts:36-42 逐字同条件
const triggered = !p || d?.documentType !== 3;
out.guard = {
	condition: '!ctx.project || ctx.doc?.type !== 3',
	triggered,
	panelMessage: triggered ? '请先在编辑器中打开并激活一个 PCB 文档。' : null,
	menuDialogMessage: triggered ? '请先打开并激活一个 PCB 文档，再运行检查。' : null,
	crashed: false,
};
return out;
