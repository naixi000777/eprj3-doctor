// 验收探针：同一编辑器窗口内真实切换工程（openProject），验证报告项目绑定需重算。
// 用法: lceda-pro invoke --session <id> --code-file switch-project.js --args '{"targetUuid":"<uuid>"}'
const args = (typeof __CLI__ !== 'undefined' && __CLI__.args) || {};
const out = { probe: 'switch-project', ranAt: new Date().toISOString(), steps: [] };
const step = (name, value) => { out.steps.push({ name, value }); return value; };
const errText = e => (e && e.message) ? `${e.name || 'Error'}: ${e.message}` : String(e);

const before = await eda.dmt_Project.getCurrentProjectInfo().catch(() => undefined);
out.before = before ? { uuid: before.uuid, friendlyName: before.friendlyName, name: before.name } : null;
if (!args.targetUuid) { out.error = '缺少 args.targetUuid'; return out; }
try {
	out.openProject = await eda.dmt_Project.openProject(args.targetUuid);
}
catch (e) { out.openProject = { threw: true, error: errText(e) }; }
try { await eda.dmt_Project.waitForReady(); } catch (e) { step('waitForReady', errText(e)); }
const after = await eda.dmt_Project.getCurrentProjectInfo().catch(() => undefined);
out.after = after ? { uuid: after.uuid, friendlyName: after.friendlyName, name: after.name } : null;
out.switched = !!before && !!after && before.uuid !== after.uuid;

// 切换后重新采集（模拟面板刷新 runCheck 重新 collect）：打开新工程首个 PCB 并读器件
try {
	const bs = await eda.dmt_Board.getAllBoardsInfo();
	const first = (bs ?? [])[0];
	if (first?.pcb?.uuid) {
		const tabId = await eda.dmt_EditorControl.openDocument(first.pcb.uuid);
		if (tabId) await eda.dmt_EditorControl.waitForDocumentReady(tabId);
		const all = await eda.pcb_PrimitiveComponent.getAll();
		out.afterCollect = {
			board: first.name, componentCount: all?.length ?? null,
			designators: (all ?? []).slice(0, 12).map(c => c.getState_Designator()),
		};
	}
}
catch (e) { out.afterCollect = { error: errText(e) }; }
return out;
