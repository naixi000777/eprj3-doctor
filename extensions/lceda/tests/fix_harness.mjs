// FIX-20/21/38 回归共享夹具：只执行真实编译产物，mock 仅模拟官方 eda 扩展 API。
import fs from 'node:fs';
import path from 'node:path';
import process from 'node:process';
import { fileURLToPath } from 'node:url';
import vm from 'node:vm';

export const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
export const MODE_KEY = 'eprj3Doctor.mode';
export const HANDOFF_KEY = 'eprj3Doctor.pendingReport';
export const NODE_TEST_TIMEOUT_MS = 30000;

export const BOARD_1 = { name: 'Board1', pcb: { uuid: 'pcb1' }, schematic: { uuid: 'sch1' } };
export const BOARD_2 = { name: 'Board2', pcb: { uuid: 'pcb2' }, schematic: { uuid: 'sch2' } };

export const CLEAN_R2 = {
	primitiveId: 'r2id',
	designator: 'R2',
	name: '0603WAF1002T5E',
	value: '10kΩ',
	manufacturer: 'UNI-ROYAL',
	manufacturerId: '0603WAF1002T5E',
	supplier: 'LCSC',
	supplierId: 'C25804',
	footprintName: 'R0603',
	footprintUuid: 'fp-r2',
	x: 200,
	y: 200,
};

/** 缺 supplierId，但制造商型号存在：旧 UI 直接 continue 导致零发现假绿。 */
export const R1_SUPPLIER_MISSING = {
	...CLEAN_R2,
	primitiveId: 'r1id',
	designator: 'R1',
	manufacturerId: '0603WAF1002T5E',
	supplierId: '',
	footprintUuid: 'fp-r1',
};

/** 缺 manufacturerId，但供应商编号有效。 */
export const R1_MFR_MISSING = {
	...CLEAN_R2,
	primitiveId: 'r1id',
	designator: 'R1',
	manufacturerId: '',
	supplierId: 'C25804',
	footprintUuid: 'fp-r1',
};

/** Board2 上缺失位号的真实错误，其余身份完整，便于确认不是物料误报。 */
export const BOARD2_MISSING_DES = {
	...CLEAN_R2,
	primitiveId: 'r3id',
	designator: '',
	name: '0603WAF1002T5E',
	footprintUuid: 'fp-r3',
	x: 300,
	y: 300,
};

export function makeCompObj(c) {
	return {
		getState_PrimitiveId: () => c.primitiveId,
		getState_Designator: () => c.designator,
		getState_Name: () => c.name || '',
		getState_Manufacturer: () => c.manufacturer || '',
		getState_ManufacturerId: () => c.manufacturerId || '',
		getState_Supplier: () => c.supplier || 'LCSC',
		getState_SupplierId: () => c.supplierId || '',
		getState_Footprint: () => c.footprintUuid ? { uuid: c.footprintUuid, name: c.footprintName || '' } : null,
		getState_X: () => c.x || 0,
		getState_Y: () => c.y || 0,
		getState_Layer: () => 1,
		getState_AddIntoBom: () => c.addIntoBom !== false,
		getState_Pads: () => [{}, {}],
		getState_OtherProperty: () => ({ Value: c.value || '' }),
	};
}

const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));

/**
 * 模拟 EDA 的异步切板语义：openDocument 只登记目标并返回 tabId；
 * 真正切到目标发生在 waitForDocumentReady 完成之后（可选 80ms 延迟）。
 * 因此跳过 wait 的旧实现会读到上一块板的数据。
 */
export function createHarness(cfg = {}) {
	const boards = cfg.boards ?? [BOARD_1];
	let currentPcb = cfg.currentPcb ?? boards[0]?.pcb?.uuid ?? 'pcb1';
	let pendingUuid;
	const store = new Map();
	const calls = [];
	const toasts = [];
	const dialogs = [];
	const iframeCalls = [];
	const boardComponents = cfg.boardComponents ?? { [currentPcb]: cfg.components ?? [] };
	const waitFailUuids = cfg.waitFailUuids ?? [];

	const eda = {
		dmt_Project: {
			getCurrentProjectInfo: async () => ('project' in cfg ? cfg.project : { uuid: 'proj1', friendlyName: '测试工程', name: 'proj' }),
		},
		dmt_Board: {
			getCurrentBoardInfo: async () => {
				if ('board' in cfg)
					return cfg.board;
				return boards.find(b => b.pcb?.uuid === currentPcb) ?? null;
			},
			getAllBoardsInfo: async () => boards,
		},
		dmt_SelectControl: {
			getCurrentDocumentInfo: async () => {
				if (cfg.docType === 1)
					return { documentType: 1, uuid: 'sch1', tabId: 'tab-sch1' };
				if (cfg.noDoc)
					return undefined;
				return currentPcb ? { documentType: 3, uuid: currentPcb, tabId: `tab-${currentPcb}` } : undefined;
			},
		},
		dmt_EditorControl: {
			openDocument: async (uuid) => {
				calls.push({ op: 'open', uuid });
				if ((cfg.openFailUuids ?? []).includes(uuid) || cfg.openThrows)
					return undefined;
				pendingUuid = uuid;
				return `tab-${uuid}`;
			},
			waitForDocumentReady: async (tabId, timeoutMs) => {
				calls.push({ op: 'wait', uuid: pendingUuid, tabId, timeoutMs });
				if (cfg.waitForReady) {
					const ready = await cfg.waitForReady({
						uuid: pendingUuid,
						tabId,
						timeoutMs,
						commit: (u = pendingUuid) => {
							currentPcb = u;
						},
					});
					return ready;
				}
				if (waitFailUuids.includes(pendingUuid))
					return false;
				await sleep(cfg.switchDelayMs ?? 0);
				if (pendingUuid)
					currentPcb = pendingUuid;
				return true;
			},
			zoomTo: async () => ({}),
			generateIndicatorMarkers: async () => true,
			removeIndicatorMarkers: async () => true,
		},
		pcb_PrimitiveComponent: {
			getAll: async () => {
				calls.push({ op: 'getAll', uuid: currentPcb });
				if (cfg.getAllThrow)
					throw new TypeError('simulated getAll failure');
				const comps = boardComponents[currentPcb];
				if (comps === undefined)
					throw new TypeError('simulated bad board read');
				return comps.map(makeCompObj);
			},
			get: async (ids) => {
				const id = Array.isArray(ids) ? ids[0] : ids;
				const c = (boardComponents[currentPcb] ?? []).find(x => x.primitiveId === id);
				return c ? [makeCompObj(c)] : [];
			},
		},
		pcb_SelectControl: {
			getAllSelectedPrimitives_PrimitiveId: async () => cfg.selected ?? [],
			doSelectPrimitives: async () => true,
			clearSelected: async () => true,
		},
		sys_Storage: {
			getExtensionUserConfig: async key => store.get(key),
			setExtensionUserConfig: async (key, value) => {
				store.set(key, value);
				return true;
			},
			deleteExtensionUserConfig: async (key) => {
				store.delete(key);
				return true;
			},
		},
		sys_IFrame: {
			openIFrame: async (...args) => {
				iframeCalls.push(args);
				return cfg.openIFrame !== false;
			},
		},
		sys_Message: {
			showToastMessage: (message, type) => { toasts.push({ message, type }); },
		},
		sys_Dialog: {
			showInformationMessage: (message, title) => { dialogs.push({ message, title }); },
		},
		sys_Log: { add: () => {} },
	};
	return {
		eda,
		store,
		calls,
		toasts,
		dialogs,
		iframeCalls,
		getCurrentPcb: () => currentPcb,
		serializeStore: () => Object.fromEntries(store.entries()),
	};
}

export function loadMenuArtifact(eda, artifact = process.env.EPRJ3_MENU_ARTIFACT || path.join(ROOT, 'dist', 'index.js')) {
	const code = fs.readFileSync(path.resolve(artifact), 'utf8');
	const output = [];
	const quietConsole = {
		log: (...args) => output.push(args.join(' ')),
		warn: (...args) => output.push(args.join(' ')),
		error: (...args) => output.push(args.join(' ')),
	};
	const context = vm.createContext({
		eda,
		console: quietConsole,
		setTimeout,
		clearTimeout,
		queueMicrotask,
	});
	vm.runInContext(`${code}\n;globalThis.__edaExports = edaEsbuildExportName;`, context);
	const api = context.__edaExports;
	if (!api || typeof api.checkProject !== 'function')
		throw new Error(`invalid compiled menu artifact: ${artifact}`);
	return api;
}

export function readHandoff(store) {
	const raw = store.get(HANDOFF_KEY);
	if (typeof raw !== 'string' || !raw)
		return null;
	return JSON.parse(raw);
}
