// 验收探针：无工程 bare editor 下各上下文 API 的真实返回（只读）。
// 用法: lceda-pro invoke --session <id> --code-file bare-editor.js
const out = { probe: 'bare-editor', ranAt: new Date().toISOString() };
const errText = e => (e && e.message) ? `${e.name || 'Error'}: ${e.message}` : String(e);
const safe = async (fn) => {
	try {
		const v = await fn();
		return { ok: true, value: v === undefined ? '(undefined)' : v === null ? '(null)' : v };
	}
	catch (e) { return { ok: false, threw: true, error: errText(e) }; }
};
out.editorVersion = eda.sys_Environment.getEditorCurrentVersion();
out.getCurrentProjectInfo = await safe(() => eda.dmt_Project.getCurrentProjectInfo());
out.getCurrentBoardInfo = await safe(() => eda.dmt_Board.getCurrentBoardInfo());
out.getCurrentDocumentInfo = await safe(() => eda.dmt_SelectControl.getCurrentDocumentInfo());
out.getAllBoardsInfo = await safe(() => eda.dmt_Board.getAllBoardsInfo());
out.pcb_PrimitiveComponent_getAll = await safe(() => eda.pcb_PrimitiveComponent.getAll());
const pv = out.getCurrentProjectInfo.value;
const noProject = pv === '(undefined)' || pv === '(null)' || !out.getCurrentProjectInfo.ok;
out.guardProject = {
	condition: '!ctx.project',
	triggered: noProject,
	dialogMessage: noProject ? '当前没有打开工程。请先打开一个工程。' : null,
	sourceRef: 'src/index.ts:88-91',
};
out.guardPcb = {
	condition: '!ctx.project || ctx.doc?.type !== 3',
	triggered: true,
	panelMessage: '请先在编辑器中打开并激活一个 PCB 文档。',
	sourceRef: 'src/panel-entry.ts:51-55',
};
return out;
