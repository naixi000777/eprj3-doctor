/** 问题定位（P0-2）：绑定工程+PCB+器件身份，跨板先切板并回读核验，再选择+缩放+临时标记。
 *  全部为视图操作，不修改工程设计。不可靠跨板跳转时返回 cross_board_unsupported，调用方禁用并提示。 */

export interface LocateTarget {
	primitiveId: string;
	x: number;
	y: number;
	tabId?: string;
	projectUuid?: string;
	pcbUuid?: string;
	designator?: string;
}

export interface LocateResult {
	ok: boolean;
	reason?: 'project_changed' | 'open_board_failed' | 'cross_board_unsupported' | 'identity_mismatch' | 'object_not_found' | 'select_failed';
	actualPcbUuid?: string;
	actualDesignator?: string;
	selectedIds?: string[];
}

/** 选中并定位到器件。先核对工程/目标板/器件身份，回读实际 PCB UUID 与位号。 */
export async function locateComponent(t: LocateTarget): Promise<LocateResult> {
	try {
		// 1. 工程身份核对
		if (t.projectUuid) {
			const proj = await eda.dmt_Project.getCurrentProjectInfo().catch(() => undefined);
			if (!proj || proj.uuid !== t.projectUuid) {
				return { ok: false, reason: 'project_changed', actualPcbUuid: undefined };
			}
		}

		// 2. 目标板核对：非当前板先打开并等待就绪，确认当前文档确为目标板
		let doc = await eda.dmt_SelectControl.getCurrentDocumentInfo().catch(() => undefined);
		if (t.pcbUuid && doc?.uuid !== t.pcbUuid) {
			const tab = await eda.dmt_EditorControl.openDocument(t.pcbUuid).catch(() => undefined);
			if (!tab) return { ok: false, reason: 'open_board_failed', actualPcbUuid: doc?.uuid };
			await eda.dmt_EditorControl.waitForDocumentReady(tab).catch(() => false);
			doc = await eda.dmt_SelectControl.getCurrentDocumentInfo().catch(() => undefined);
			if (doc?.uuid !== t.pcbUuid) {
				return { ok: false, reason: 'cross_board_unsupported', actualPcbUuid: doc?.uuid };
			}
		}

		// 3. 器件身份回读：在目标板内按图元 ID 取对象，核对位号（跨板同名 ID 不致错选）
		const got = await eda.pcb_PrimitiveComponent.get([t.primitiveId]).catch(() => undefined);
		const comp = Array.isArray(got) ? got[0] : got;
		if (!comp) return { ok: false, reason: 'object_not_found', actualPcbUuid: doc?.uuid };
		const actualDesignator = String(comp.getState_Designator() ?? '').trim();
		// 严格身份核验：检查后位号被清空（actualDesignator=''）也不得宣称一致（v0.3.1）
		if ((t.designator ?? '') !== actualDesignator) {
			return { ok: false, reason: 'identity_mismatch', actualPcbUuid: doc?.uuid, actualDesignator };
		}

		// 4. 选择 + 回读选中集 + 缩放 + 临时标记
		const selOk = await eda.pcb_SelectControl.doSelectPrimitives([t.primitiveId]);
		const selectedIds = await eda.pcb_SelectControl.getAllSelectedPrimitives_PrimitiveId().catch(() => [] as string[]);
		// 选择接口返回成功但选中集不含目标 → 不得显示定位成功（v0.3.1）
		if (!selOk || !selectedIds?.includes(t.primitiveId)) return { ok: false, reason: 'select_failed', actualPcbUuid: doc?.uuid, actualDesignator, selectedIds };
		await eda.dmt_EditorControl.zoomTo(t.x, t.y, 300, doc?.tabId ?? t.tabId);
		await eda.dmt_EditorControl.generateIndicatorMarkers(
			[{ type: 'circle' as unknown as EDMT_IndicatorMarkerType, x: t.x, y: t.y, r: 60 }],
			{ r: 255, g: 80, b: 80, alpha: 1 },
			3,
			false,
			doc?.tabId ?? t.tabId,
		);
		return { ok: true, actualPcbUuid: doc?.uuid, actualDesignator, selectedIds };
	}
	catch {
		return { ok: false, reason: 'select_failed' };
	}
}

/** 清除临时标记与选择。 */
export async function clearLocate(tabId?: string): Promise<void> {
	try {
		await eda.dmt_EditorControl.removeIndicatorMarkers(tabId);
		await eda.pcb_SelectControl.clearSelected();
	}
	catch {
		/* 视图清理失败不阻断 */
	}
}