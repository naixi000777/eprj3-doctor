/** 通过官方扩展 API 只读采集当前工程 / Board / 文档 / 器件集合。 */
import type { CollectResult, ComponentSnapshot } from './types';

export interface ProjectContext {
	project: { uuid: string; friendlyName: string; name: string; lastModifiedAt?: string } | null;
	board: { name: string; pcbUuid: string; schUuid: string } | null;
	doc: { type: number; uuid: string; tabId: string } | null;
	boards: { name: string; pcbUuid: string; schUuid: string }[];
}

export const BOARD_READY_TIMEOUT_MS = 30000;

function errText(e: unknown): string {
	return e instanceof Error ? e.message : String(e);
}

export async function collectProjectContext(): Promise<ProjectContext> {
	const p = await eda.dmt_Project.getCurrentProjectInfo().catch(() => undefined);
	const b = await eda.dmt_Board.getCurrentBoardInfo().catch(() => undefined);
	const d = await eda.dmt_SelectControl.getCurrentDocumentInfo().catch(() => undefined);
	const bs = await eda.dmt_Board.getAllBoardsInfo().catch(() => undefined);
	return {
		project: p ? { uuid: p.uuid, friendlyName: p.friendlyName, name: p.name, lastModifiedAt: (p as { lastModifiedAt?: string }).lastModifiedAt } : null,
		board: b ? { name: b.name, pcbUuid: b.pcb?.uuid ?? '', schUuid: b.schematic?.uuid ?? '' } : null,
		doc: d ? { type: d.documentType, uuid: d.uuid, tabId: d.tabId } : null,
		boards: (bs ?? []).map(x => ({ name: x.name, pcbUuid: x.pcb?.uuid ?? '', schUuid: x.schematic?.uuid ?? '' })),
	};
}

/** 将 PCB 器件图元对象转为只读快照。实例 Value 优先（与 RC3 实例 ATTR > 库 META 对齐）。 */
export function snapshotComponent(c: {
	getState_PrimitiveId: () => string;
	getState_Designator: () => string | null | undefined;
	getState_Name: () => string | undefined;
	getState_Manufacturer: () => string | undefined;
	getState_ManufacturerId: () => string | undefined;
	getState_Supplier: () => string | undefined;
	getState_SupplierId: () => string | undefined;
	getState_Footprint: () => { uuid?: string; name?: string } | null | undefined;
	getState_X: () => number;
	getState_Y: () => number;
	getState_Layer: () => number;
	getState_AddIntoBom: () => boolean | undefined;
	getState_Pads: () => unknown[] | null | undefined;
	getState_OtherProperty: () => Record<string, string | number | boolean> | null | undefined;
}): ComponentSnapshot {
	const otherRaw = c.getState_OtherProperty() ?? {};
	const other: Record<string, string> = {};
	for (const k of Object.keys(otherRaw)) other[k] = String(otherRaw[k]);
	const value = String(otherRaw.Value ?? '').trim();
	const fp = c.getState_Footprint();
	return {
		primitiveId: c.getState_PrimitiveId(),
		designator: String(c.getState_Designator() ?? '').trim(),
		name: c.getState_Name() ?? '',
		value,
		valueSource: value ? 'instance_attr' : 'missing',
		manufacturer: c.getState_Manufacturer() ?? '',
		manufacturerId: String(c.getState_ManufacturerId() ?? '').trim(),
		supplier: c.getState_Supplier() ?? '',
		supplierId: String(c.getState_SupplierId() ?? '').trim(),
		footprintName: fp?.name ?? '',
		footprintUuid: fp?.uuid ?? '',
		x: c.getState_X(),
		y: c.getState_Y(),
		layer: c.getState_Layer(),
		addIntoBom: !!c.getState_AddIntoBom(),
		padCount: (c.getState_Pads() ?? []).length,
		otherProperty: other,
	};
}

/**
 * 读取当前激活 PCB 的全部器件，返回【采集状态】而非裸数组（P0-1）。
 *  - not_ready：无激活 PCB 文档（不冒充空板）。
 *  - read_failed：getAll 连续抛错或返回 null（不冒充无错误/已覆盖）。
 *  - empty：getAll 真实返回空数组（真实空板）。
 *  - ok：成功读取（含短暂失败后重试恢复）。
 *  切换工程/打开文档首帧未就绪时短重试；调用方据 status 决定展示与是否撤销旧结论。
 */
export async function collectPcbComponents(expectedPcbUuid?: string): Promise<CollectResult> {
	const doc = await eda.dmt_SelectControl.getCurrentDocumentInfo().catch(() => undefined);
	if (!doc || doc.documentType !== 3) {
		return { status: 'not_ready', components: [], error: '无激活 PCB 文档' };
	}
	if (expectedPcbUuid && doc.uuid !== expectedPcbUuid) {
		return { status: 'read_failed', components: [], error: `文档身份不符（期望 ${expectedPcbUuid}，实际 ${doc.uuid || '(无)'}）` };
	}
	let lastErr = '';
	for (let i = 0; i < 4; i++) {
		try {
			const all = await eda.pcb_PrimitiveComponent.getAll();
			if (all === null || all === undefined) {
				lastErr = 'getAll 返回 null/undefined';
				await new Promise(r => setTimeout(r, 300));
				continue;
			}
			const comps = all.map(snapshotComponent);
			return { status: comps.length ? 'ok' : 'empty', components: comps };
		}
		catch (e) {
			lastErr = errText(e);
			await new Promise(r => setTimeout(r, 300));
		}
	}
	return { status: 'read_failed', components: [], error: lastErr };
}

/**
 * 多板采集（菜单与 iframe 共用）：
 * openDocument → waitForDocumentReady → 回读当前文档 UUID === 目标 pcbUuid → getAll。
 * 任一步失败、超时或身份不符都返回明确失败，绝不把上一块板的数据当作目标板。
 */
export async function collectBoardComponents(board: { name: string; pcbUuid: string }): Promise<CollectResult> {
	if (!board.pcbUuid) {
		return { status: 'not_ready', components: [], error: '无 PCB 文档' };
	}
	let tabId: string | undefined;
	try {
		tabId = await eda.dmt_EditorControl.openDocument(board.pcbUuid);
	}
	catch (e) {
		return { status: 'read_failed', components: [], error: `打开失败：${errText(e)}` };
	}
	if (!tabId) {
		return { status: 'read_failed', components: [], error: '打开失败（未返回标签页 ID）' };
	}
	let ready = false;
	try {
		ready = await eda.dmt_EditorControl.waitForDocumentReady(tabId, BOARD_READY_TIMEOUT_MS);
	}
	catch (e) {
		return { status: 'read_failed', components: [], error: `等待就绪失败：${errText(e)}` };
	}
	if (!ready) {
		return { status: 'not_ready', components: [], error: `等待就绪超时（${BOARD_READY_TIMEOUT_MS}ms）` };
	}
	const doc = await eda.dmt_SelectControl.getCurrentDocumentInfo().catch(() => undefined);
	if (!doc || doc.documentType !== 3 || doc.uuid !== board.pcbUuid) {
		return {
			status: 'read_failed',
			components: [],
			error: `文档回读不符（期望 ${board.pcbUuid}，实际 ${doc?.uuid || '(无)'}）`,
		};
	}
	return collectPcbComponents(board.pcbUuid);
}
