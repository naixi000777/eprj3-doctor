// 探针 2/3：工程身份 + 器件读取 + 选择/定位/标记（在 CLI 自有会话内执行）
// 用法: lceda-pro invoke --session <id> --code-file probe2.js
// 只读设计数据；选择/缩放/指示标记均为临时视图操作，不修改工程。
const out = { steps: [] };
const step = (name, value) => { out.steps.push({ name, value }); return value; };

out.version = eda.sys_Environment.getEditorCurrentVersion();
out.isClient = eda.sys_Environment.isClient();
out.isJLCEDAProEdition = eda.sys_Environment.isJLCEDAProEdition();
out.mode = {
	online: eda.sys_Environment.isOnlineMode(),
	halfOffline: eda.sys_Environment.isHalfOfflineMode(),
	offline: eda.sys_Environment.isOfflineMode(),
};

const p = await eda.dmt_Project.getCurrentProjectInfo();
out.project = p ? { uuid: p.uuid, friendlyName: p.friendlyName, name: p.name, docs: p.data?.length, lastModifiedAt: p.lastModifiedAt } : null;

const boards = await eda.dmt_Board.getAllBoardsInfo();
out.boards = (boards ?? []).map(b => ({ name: b.name, pcb: b.pcb?.uuid, sch: b.schematic?.uuid, project: b.parentProjectUuid }));

let doc = await eda.dmt_SelectControl.getCurrentDocumentInfo();
if (!doc && boards?.length && boards[0].pcb?.uuid) {
	const tabId = await eda.dmt_EditorControl.openDocument(boards[0].pcb.uuid);
	step('openPcbTab', tabId ?? null);
	if (tabId) {
		const ready = await eda.dmt_EditorControl.waitForDocumentReady(tabId);
		step('pcbReady', ready);
	}
	doc = await eda.dmt_SelectControl.getCurrentDocumentInfo();
}
out.currentDoc = doc ?? null;

if (doc?.documentType === 3) {
	const all = await eda.pcb_PrimitiveComponent.getAll();
	out.componentCount = all?.length ?? 0;
	out.propertyNames = await eda.pcb_PrimitiveComponent.getAllPropertyNames();
	out.componentsSample = (all ?? []).slice(0, 12).map(c => ({
		primitiveId: c.getState_PrimitiveId(),
		designator: c.getState_Designator(),
		name: c.getState_Name(),
		manufacturer: c.getState_Manufacturer(),
		manufacturerId: c.getState_ManufacturerId(),
		supplier: c.getState_Supplier(),
		supplierId: c.getState_SupplierId(),
		footprint: c.getState_Footprint(),
		x: c.getState_X(),
		y: c.getState_Y(),
		layer: c.getState_Layer(),
		addIntoBom: c.getState_AddIntoBom(),
		otherProperty: c.getState_OtherProperty(),
		pads: (c.getState_Pads() ?? []).length,
	}));

	if (all?.length) {
		const target = all[0];
		const tid = target.getState_PrimitiveId();
		const tx = target.getState_X();
		const ty = target.getState_Y();

		// 探针3：选择
		const selOk = await eda.pcb_SelectControl.doSelectPrimitives([tid]);
		const selIds = await eda.pcb_SelectControl.getAllSelectedPrimitives_PrimitiveId();
		step('select', { selOk, selectedIds: selIds, containsTarget: (selIds ?? []).includes(tid) });

		// 探针3：缩放到器件
		const bounds = await eda.dmt_EditorControl.zoomTo(tx, ty, 400, doc.tabId);
		step('zoomTo', { bounds });

		// 探针3：临时指示标记（不修改工程）
		const marked = await eda.dmt_EditorControl.generateIndicatorMarkers(
			[{ type: 'circle', x: tx, y: ty, r: 80 }],
			{ r: 255, g: 80, b: 80, alpha: 1 },
			3,
			false,
			doc.tabId,
		);
		step('generateIndicatorMarkers', marked);

		// 画布截图（真实渲染证据）
		try {
			const img = await eda.dmt_EditorControl.getCurrentRenderedAreaImage(doc.tabId);
			step('renderedImage', img ? { size: img.size, type: img.type } : null);
		}
		catch (e) { step('renderedImageError', String(e)); }

		const removed = await eda.dmt_EditorControl.removeIndicatorMarkers(doc.tabId);
		step('removeIndicatorMarkers', removed);
		const cleared = await eda.pcb_SelectControl.clearSelected();
		step('clearSelected', cleared);

		// 探针3：交叉选择（按位号）
		try {
			const cross = await eda.pcb_SelectControl.doCrossProbeSelectByObject([target.getState_Designator()], undefined, undefined);
			step('crossProbeSelect', cross);
			await eda.pcb_SelectControl.clearSelected();
		}
		catch (e) { step('crossProbeSelectError', String(e)); }
	}
}
return out;