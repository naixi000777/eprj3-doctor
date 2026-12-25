// FIX-20/21/38 真实浏览器回归：Chromium 加载实际发布 iframe/doctor.html（内联编译产物）。
// 菜单→iframe：先在 Node 中执行真实 dist/index.js 生成交接报告，再把同一报告注入浏览器存储。
import { Buffer } from 'node:buffer';
import crypto from 'node:crypto';
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import process from 'node:process';
import { pathToFileURL } from 'node:url';
import { chromium } from 'playwright-core';
import {
	BOARD2_MISSING_DES,
	BOARD_1,
	BOARD_2,
	CLEAN_R2,
	createHarness,
	HANDOFF_KEY,
	loadMenuArtifact,
	MODE_KEY,
	R1_SUPPLIER_MISSING,
	readHandoff,
	ROOT,
} from './fix_harness.mjs';

const panelArtifact = path.resolve(process.env.EPRJ3_PANEL_ARTIFACT || path.join(ROOT, 'iframe', 'doctor.html'));
const menuArtifact = path.resolve(process.env.EPRJ3_MENU_ARTIFACT || path.join(ROOT, 'dist', 'index.js'));
const panelBytes = fs.readFileSync(panelArtifact);
const panelSha256 = crypto.createHash('sha256').update(panelBytes).digest('hex');
const results = [];

function check(name, condition, detail) {
	results.push({ name, pass: !!condition, detail });
}

function findBrowser() {
	const candidates = [
		process.env.CHROME_PATH,
		'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
		'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
		'/usr/bin/google-chrome',
		'/usr/bin/google-chrome-stable',
		'/usr/bin/chromium',
		'/usr/bin/chromium-browser',
	].filter(Boolean);
	return candidates.find(p => fs.existsSync(p));
}

async function runCompiledMenuForStorage(cfg, action) {
	const harness = createHarness(cfg);
	const api = loadMenuArtifact(harness.eda, menuArtifact);
	await api[action]();
	return harness;
}

async function openPanel(browser, cfg, storage) {
	const context = await browser.newContext();
	const page = await context.newPage();
	const pageErrors = [];
	page.on('pageerror', e => pageErrors.push(String(e)));
	await page.addInitScript(({ config, initialStorage }) => {
		const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
		const boards = config.boards || [{ name: 'Board1', pcb: { uuid: 'pcb1' }, schematic: { uuid: 'sch1' } }];
		let currentPcb = config.currentPcb || boards[0]?.pcb?.uuid || 'pcb1';
		let pendingUuid;
		const store = new Map(Object.entries(initialStorage || {}));
		const calls = [];
		const boardComponents = config.boardComponents || { [currentPcb]: config.components || [] };
		const waitFailUuids = config.waitFailUuids || [];
		function makeCompObj(c) {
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
		window.__edaCalls = calls;
		window.__store = store;
		window.eda = {
			dmt_Project: {
				getCurrentProjectInfo: async () => ('project' in config ? config.project : { uuid: 'proj1', friendlyName: '测试工程', name: 'proj' }),
			},
			dmt_Board: {
				getCurrentBoardInfo: async () => boards.find(b => b.pcb?.uuid === currentPcb) || null,
				getAllBoardsInfo: async () => boards,
			},
			dmt_SelectControl: {
				getCurrentDocumentInfo: async () => {
					if (config.docType === 1)
						return { documentType: 1, uuid: 'sch1', tabId: 'tab-sch1' };
					return currentPcb ? { documentType: 3, uuid: currentPcb, tabId: `tab-${currentPcb}` } : undefined;
				},
			},
			dmt_EditorControl: {
				openDocument: async (uuid) => {
					calls.push({ op: 'open', uuid });
					pendingUuid = uuid;
					return `tab-${uuid}`;
				},
				waitForDocumentReady: async (tabId, timeoutMs) => {
					calls.push({ op: 'wait', uuid: pendingUuid, tabId, timeoutMs });
					if (waitFailUuids.includes(pendingUuid))
						return false;
					await sleep(config.switchDelayMs || 0);
					if (pendingUuid)
						currentPcb = pendingUuid;
					return true;
				},
				zoomTo: async (x, y, z, tabId) => {
					calls.push({ op: 'zoomTo', x, y, z, tabId });
					return {};
				},
				generateIndicatorMarkers: async (markers) => {
					calls.push({ op: 'marker', count: Array.isArray(markers) ? markers.length : 0 });
					return true;
				},
				removeIndicatorMarkers: async () => true,
			},
			pcb_PrimitiveComponent: {
				getAll: async () => {
					calls.push({ op: 'getAll', uuid: currentPcb });
					return (boardComponents[currentPcb] || []).map(makeCompObj);
				},
				get: async (ids) => {
					const id = Array.isArray(ids) ? ids[0] : ids;
					const c = (boardComponents[currentPcb] || []).find(x => x.primitiveId === id);
					return c ? [makeCompObj(c)] : [];
				},
			},
			pcb_SelectControl: {
				getAllSelectedPrimitives_PrimitiveId: async () => window.__selectedIds || config.selected || [],
				doSelectPrimitives: async (ids) => {
					calls.push({ op: 'select', ids });
					window.__selectedIds = Array.isArray(ids) ? ids : [ids];
					return true;
				},
				clearSelected: async () => {
					window.__selectedIds = [];
					return true;
				},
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
			sys_Message: { showToastMessage: () => {} },
			sys_Dialog: { showInformationMessage: () => {} },
			sys_Log: { add: () => {} },
		};
	}, { config: cfg, initialStorage: storage });
	await page.goto(pathToFileURL(panelArtifact).href, { waitUntil: 'load' });
	await page.waitForFunction(() => !!(document.querySelector('#summary .pass') || document.querySelector('#list .empty.err')), null, { timeout: 15000 });
	const state = await page.evaluate(() => ({
		ver: document.getElementById('ver')?.textContent || '',
		summaryText: document.getElementById('summary')?.textContent || '',
		badgeText: document.querySelector('#summary .pass')?.textContent || '',
		badgeClass: document.querySelector('#summary .pass')?.className || '',
		counts: Array.from(document.querySelectorAll('#summary .stat')).map(n => n.textContent || ''),
		listText: document.getElementById('list')?.textContent || '',
		notesText: document.getElementById('notes')?.textContent || '',
		footerText: document.getElementById('footer')?.textContent || '',
		coverageText: document.getElementById('coverage')?.textContent || '',
		coverageItems: Array.from(document.querySelectorAll('#coverage li')).map(n => n.textContent || ''),
		calls: window.__edaCalls,
		storeEntries: Array.from(window.__store.entries()),
	}));
	await context.close();
	return { state, pageErrors };
}

const browserPath = findBrowser();
let browser;
try {
	browser = await chromium.launch({
		headless: true,
		executablePath: browserPath,
		args: ['--no-sandbox', '--disable-gpu'],
	});
}
catch (e) {
	console.error(`[fix-browser] failed to launch local Chrome/Chromium (${browserPath || 'not found'}): ${e.message}`);
	process.exit(2);
}

try {
	// 1) 菜单→iframe 同报告：Node 真实菜单审查缺供应商 R1，浏览器 iframe 只渲染交接报告，不重算。
	{
		const cfg = { currentPcb: 'pcb1', boardComponents: { pcb1: [R1_SUPPLIER_MISSING] }, selected: ['r1id'] };
		const menuHarness = await runCompiledMenuForStorage(cfg, 'reviewSelected');
		const envelope = readHandoff(menuHarness.store);
		const report = envelope.report;
		const { state, pageErrors } = await openPanel(browser, cfg, menuHarness.serializeStore());
		check('菜单→iframe 同报告：同一 generatedAt/scope/footer', state.footerText.includes(report.generatedAt)
		&& state.summaryText.includes(report.coverage.scope)
		&& report.summary.warning >= 1, { generatedAt: report.generatedAt, footer: state.footerText, summary: state.summaryText });
		check('iframe 缺供应商 R1：warning 徽标非绿、不是“无错误”', state.badgeClass.includes('warn')
		&& state.badgeClass.includes('pass')
		&& !state.badgeClass.includes('yes')
		&& state.badgeText.includes('INCONCLUSIVE')
		&& !state.badgeText.includes('无错误')
		&& !state.badgeText.includes('通过'), { badgeClass: state.badgeClass, badgeText: state.badgeText });
		check('iframe 缺供应商 R1：计数 0/1/0 与警告列表', state.counts[0]?.startsWith('0')
		&& state.counts[1]?.startsWith('1')
		&& state.counts[2]?.startsWith('0')
		&& state.listText.includes('采购身份不完整')
		&& state.listText.includes('缺少供应商编号')
		&& state.listText.includes('警告'), { counts: state.counts, listText: state.listText });
		check('iframe 消费一次性交接：不重算、不残留 pendingReport', !state.calls.some(c => c.op === 'getAll' || c.op === 'open')
		&& !state.storeEntries.some(([k]) => k === HANDOFF_KEY)
		&& pageErrors.length === 0, { calls: state.calls, storeEntries: state.storeEntries, pageErrors });
	}

	// 2) 直接打开 iframe（无交接）且零选中：浏览器内真实 panel-entry 阻止检查，无绿色/任何通过徽标。
	{
		const cfg = { currentPcb: 'pcb1', boardComponents: { pcb1: [CLEAN_R2] }, selected: [] };
		const { state, pageErrors } = await openPanel(browser, cfg, { [MODE_KEY]: 'selected' });
		check('iframe 零选中：无报告徽标、无 summary/counts', state.badgeText === '' && state.badgeClass === '' && state.summaryText === '', { badgeText: state.badgeText, summaryText: state.summaryText });
		check('iframe 零选中：明确未检查并阻止 getAll', state.listText.includes('未检查') && state.listText.includes('选择一个或多个器件') && !state.calls.some(c => c.op === 'getAll'), { listText: state.listText, calls: state.calls });
		check('iframe 零选中：无脚本错误', pageErrors.length === 0, pageErrors);
	}

	// 3) iframe 直接走共享构建源：完整身份 R2 正常通过（非用无选择/有物料一律不通过糊弄）。
	{
		const cfg = { currentPcb: 'pcb1', boardComponents: { pcb1: [CLEAN_R2] }, selected: ['r2id'] };
		const { state, pageErrors } = await openPanel(browser, cfg, { [MODE_KEY]: 'selected' });
		check('iframe 完整身份正常：绿色通过徽标 + 0 发现', state.badgeClass.includes('yes') && state.badgeText === '通过'
		&& state.listText.includes('检查通过')
		&& state.counts[0]?.startsWith('0') && state.counts[1]?.startsWith('0') && state.counts[2]?.startsWith('0'), { badgeClass: state.badgeClass, badgeText: state.badgeText, counts: state.counts, listText: state.listText });
		check('iframe 完整身份正常：确实采集一次且无错误', state.calls.filter(c => c.op === 'getAll').length === 1 && pageErrors.length === 0, { calls: state.calls, pageErrors });
	}

	// 4) iframe 工程模式：双板 + 80ms 延迟，共享采集函数回读 UUID，Board2 error 保留。
	{
		const cfg = {
			boards: [BOARD_1, BOARD_2],
			currentPcb: 'pcb1',
			boardComponents: { pcb1: [CLEAN_R2], pcb2: [BOARD2_MISSING_DES] },
			switchDelayMs: 80,
		};
		const { state, pageErrors } = await openPanel(browser, cfg, { [MODE_KEY]: 'project' });
		const getAll = state.calls.filter(c => c.op === 'getAll').map(c => c.uuid);
		check('iframe 工程双板 80ms：按序读取 pcb1/pcb2 且各一次', JSON.stringify(getAll) === JSON.stringify(['pcb1', 'pcb2']), state.calls);
		check('iframe 工程双板：错误计数 1、红徽标、范围 2/2、Board2 缺失位号可见', state.counts[0]?.startsWith('1')
		&& state.badgeClass.includes('no') && state.badgeText.includes('存在错误')
		&& state.summaryText.includes('2/2 板')
		&& state.listText.includes('Board2') && state.listText.includes('位号缺失'), { counts: state.counts, badgeText: state.badgeText, summaryText: state.summaryText, listText: state.listText });
		check('iframe 工程双板：无脚本错误', pageErrors.length === 0, pageErrors);
	}

	// 5) iframe 工程模式：Board2 就绪超时 → 明确 INCONCLUSIVE、error/warn/info 均 0 也不能显示通过。
	{
		const cfg = {
			boards: [BOARD_1, BOARD_2],
			currentPcb: 'pcb1',
			boardComponents: { pcb1: [CLEAN_R2], pcb2: [BOARD2_MISSING_DES] },
			waitFailUuids: ['pcb2'],
		};
		const { state, pageErrors } = await openPanel(browser, cfg, { [MODE_KEY]: 'project' });
		const getAll = state.calls.filter(c => c.op === 'getAll').map(c => c.uuid);
		check('iframe 工程超时：仅读取可用的 pcb1', JSON.stringify(getAll) === JSON.stringify(['pcb1']), state.calls);
		check('iframe 工程超时：warn 徽标 INCONCLUSIVE/未完整检查，零发现仍不通过', state.badgeClass.includes('warn')
		&& !state.badgeClass.includes('yes')
		&& state.badgeText.includes('INCONCLUSIVE')
		&& state.badgeText.includes('未完整检查')
		&& state.counts[0]?.startsWith('0') && state.counts[1]?.startsWith('0') && state.counts[2]?.startsWith('0')
		&& !state.badgeText.includes('无错误') && !state.badgeText.includes('通过'), { badgeClass: state.badgeClass, badgeText: state.badgeText, counts: state.counts });
		check('iframe 工程超时：说明/列表明确未完整、非成功', state.notesText.includes('INCONCLUSIVE')
		&& state.notesText.includes('Board2') && state.notesText.includes('超时')
		&& state.summaryText.includes('1/2 板')
		&& state.listText.includes('检查未完整完成或未通过'), { notesText: state.notesText, summaryText: state.summaryText, listText: state.listText });
		check('iframe 工程超时：无脚本错误', pageErrors.length === 0, pageErrors);
	}

	// 6) 覆盖披露：仅覆盖轻量子集，明确 E004/E007/E008/W004/W005，未覆盖 10 + 轻量已实现 3 = Python 13。
	{
		const cfg = { currentPcb: 'pcb1', boardComponents: { pcb1: [CLEAN_R2] } };
		const { state, pageErrors } = await openPanel(browser, cfg, { [MODE_KEY]: 'pcb' });
		const cov = state.coverageText;
		const pythonCovered = ['E002', 'E003', 'W002'];
		const pythonMissing = ['E001-SCH', 'E004', 'E005', 'E006', 'E007', 'E008', 'W001', 'W003', 'W004', 'W005'];
		const coveredPresent = pythonCovered.every(id => cov.includes(id));
		const missingPresent = pythonMissing.every(id => cov.includes(id));
		check('FIX-38 覆盖披露：明确仅轻量子集与 13 条/已实现 3/未覆盖 10 对齐', cov.includes('Python 13 条规则类别')
		&& cov.includes('仅覆盖轻量子集')
		&& cov.includes('本次实际运行 4 项')
		&& cov.includes('本次运行 3 项')
		&& cov.includes('未覆盖 10 项')
		&& coveredPresent && missingPresent
		&& cov.includes('MATERIAL') && cov.includes('扩展自有'), { coverage: cov, coveredPresent, missingPresent });
		check('FIX-38 覆盖披露：正常当前 PCB 仍绿色通过且无脚本错误', state.badgeClass.includes('yes') && state.badgeText === '通过' && pageErrors.length === 0, { badgeClass: state.badgeClass, badgeText: state.badgeText, pageErrors });
	}

	// 7) 离线 Doctor 报告导入：声明式 regression JSON 导入与位号画布定位。
	{
		const context = await browser.newContext();
		const page = await context.newPage();
		const pageErrors = [];
		page.on('pageerror', e => pageErrors.push(String(e)));
		await page.addInitScript(() => {
			const calls = [];
			window.__extCalls = calls;
			window.__selectedIds = [];
			const j1 = {
				getState_PrimitiveId: () => 'j1id',
				getState_Designator: () => 'J1',
				getState_Name: () => 'CONN',
				getState_Manufacturer: () => 'M',
				getState_ManufacturerId: () => 'MPN1',
				getState_Supplier: () => 'LCSC',
				getState_SupplierId: () => 'C1234',
				getState_Footprint: () => ({ uuid: 'fp1', name: 'HDR' }),
				getState_X: () => 500,
				getState_Y: () => 600,
				getState_Layer: () => 1,
				getState_AddIntoBom: () => true,
				getState_Pads: () => [{}, {}],
				getState_OtherProperty: () => ({ Value: '' }),
			};
			window.eda = {
				dmt_Project: { getCurrentProjectInfo: async () => ({ uuid: 'proj1', friendlyName: '测试', name: 'p' }) },
				dmt_Board: { getCurrentBoardInfo: async () => ({ name: 'Board1', pcb: { uuid: 'pcb1' }, schematic: { uuid: 'sch1' } }), getAllBoardsInfo: async () => [] },
				dmt_SelectControl: { getCurrentDocumentInfo: async () => ({ documentType: 3, uuid: 'pcb1', tabId: 'tab-pcb1' }) },
				dmt_EditorControl: {
					openDocument: async () => 'tab-pcb1',
					waitForDocumentReady: async () => true,
					zoomTo: async (x, y) => {
						calls.push({ op: 'zoomTo', x, y });
						return {};
					},
					generateIndicatorMarkers: async (m) => {
						calls.push({ op: 'marker', count: m.length });
						return true;
					},
					removeIndicatorMarkers: async () => true,
				},
				pcb_PrimitiveComponent: { getAll: async () => [j1], get: async () => [j1] },
				pcb_SelectControl: {
					doSelectPrimitives: async (ids) => {
						calls.push({ op: 'select', ids });
						window.__selectedIds = ids;
						return true;
					},
					getAllSelectedPrimitives_PrimitiveId: async () => window.__selectedIds,
					clearSelected: async () => true,
				},
				sys_Storage: { getExtensionUserConfig: async () => undefined, setExtensionUserConfig: async () => true, deleteExtensionUserConfig: async () => true },
				sys_Message: { showToastMessage: () => {} },
				sys_Dialog: { showInformationMessage: () => {} },
				sys_Log: { add: () => {} },
			};
		});
		await page.goto(pathToFileURL(panelArtifact).href, { waitUntil: 'load' });
		await page.waitForSelector('#importFile', { state: 'attached', timeout: 10000 });

		// 7a) 导入真实 design-test-result/v1 regression JSON（字符串 target、assertion 字段、中文 name）并点击 J1 定位
		const regPayload = JSON.stringify({
			schema_version: 'eprj3-doctor.design-test-result/v1',
			overall_status: 'FAIL',
			counts: { pass: 1, fail: 2, total: 3 },
			results: [
				{ id: 'I01-J1-ANCHOR', name: '5V 输入连接器 J1 保持在基线的装配位置', assertion: 'position_unchanged', status: 'FAIL', reason: 'position_out_of_tolerance', target: 'J1', expected: { max_displacement_mm: 0.05 }, actual: { displacement_mm: 1.27, x_mm: 6.858, y_mm: 6.096 }, location: { x_mm: 6.858, y_mm: 6.096 } },
				{ id: 'I02-U1-ANCHOR', name: 'NE555 主控 U1 保持在基线的装配位置', assertion: 'position_unchanged', status: 'PASS', target: 'U1', location: { x_mm: 29.972, y_mm: 6.096 } },
				{ id: 'I03-GND-WIDTH', name: 'GND 已识别走线不得细于 0.25 mm', assertion: 'track_width_min', status: 'FAIL', reason: 'track_width_below_min', target: '*', expected: { min_width_mm: 0.25, net: 'GND' }, location: {} },
			],
		});
		await page.setInputFiles('#importFile', { name: 'reg.json', mimeType: 'application/json', buffer: Buffer.from(regPayload, 'utf-8') });
		await page.waitForSelector('#externalSection:not([hidden]) .ext-locate', { timeout: 5000 });
		const extText = await page.textContent('#externalSection');
		await page.click('#externalSection .ext-locate');
		await page.waitForSelector('#locateMsg .oknote', { timeout: 5000 });
		const callsA = await page.evaluate(() => window.__extCalls);
		const locTextA = await page.textContent('#locateMsg');
		check('外部报告导入 regression JSON：展示 FAIL/[J1]/中文name/[GND] 并成功选中缩放定位', extText.includes('FAIL')
		&& extText.includes('[J1]')
		&& extText.includes('5V 输入连接器 J1 保持在基线的装配位置')
		&& extText.includes('[GND]')
		&& callsA.some(c => c.op === 'select' && c.ids[0] === 'j1id')
		&& callsA.some(c => c.op === 'zoomTo' && c.x === 500 && c.y === 600)
		&& callsA.some(c => c.op === 'marker' && c.count === 1)
		&& locTextA.includes('已定位器件 J1'), { extText, callsA, locTextA });

		// 7b) 导入含毫米坐标的 check E008 JSON（无匹配位号走坐标缩放）
		await page.evaluate(() => {
			window.__extCalls.length = 0;
		});
		const chkPayload = JSON.stringify({
			summary: { passed: false, error: 1, warning: 0, info: 0 },
			findings: [
				{
					rule_id: 'E008',
					rule_name: '物理铜连通性',
					severity: 'error',
					message: 'MCU_ADC0 分为 2 个连通分量',
					location: { net_name: 'MCU_ADC0', x_mm: 25.4, y_mm: 12.7 },
					extra: { components: [{ pads: [{ designator: 'R1', pad_num: '2' }] }, { pads: [{ designator: 'U1', pad_num: '6' }] }] },
				},
			],
		});
		await page.setInputFiles('#importFile', { name: 'check.json', mimeType: 'application/json', buffer: Buffer.from(chkPayload, 'utf-8') });
		await page.waitForSelector('#externalSection .ext-locate', { timeout: 5000 });
		const extTextB = await page.textContent('#externalSection');
		await page.click('#externalSection .ext-locate');
		await page.waitForFunction(() => window.__extCalls.some(c => c.op === 'zoomTo'), null, { timeout: 5000 });
		const callsB = await page.evaluate(() => window.__extCalls);
		const z = callsB.find(c => c.op === 'zoomTo');
		check('外部报告导入 E008 check JSON：展示断路分量并按毫米坐标换算定位', extTextB.includes('MCU_ADC0') && extTextB.includes('分量1(R1:2)')
		&& z && Math.abs(z.x - 1000) < 0.1 && Math.abs(z.y - 500) < 0.1
		&& callsB.some(c => c.op === 'marker'), { extTextB, callsB });

		// 7c) 导入损坏 JSON 显式报错且不显示通过徽标
		await page.setInputFiles('#importFile', { name: 'bad.json', mimeType: 'application/json', buffer: Buffer.from('{bad', 'utf-8') });
		await page.waitForSelector('#externalSection .ext-err', { timeout: 5000 });
		const extErr = await page.textContent('#externalSection');
		check('外部报告导入损坏 JSON：显式报错且无通过徽标/无脚本错误', extErr.includes('JSON 解析失败') && !extErr.includes('PASS') && pageErrors.length === 0, { extErr, pageErrors });
		await context.close();
	}

	// 8) 本地直连桥端到端测试：真实 127.0.0.1 HTTP 服务 + 令牌鉴权 + 双视图切换 + refresh + 拒绝非回环
	{
		const bridgeToken = 'bridgetesttoken99';
		let bridgeRequests = 0;
		let refreshMode = false;
		const server = http.createServer((req, res) => {
			res.setHeader('Access-Control-Allow-Origin', '*');
			res.setHeader('Access-Control-Allow-Methods', 'GET, OPTIONS');
			res.setHeader('Access-Control-Allow-Headers', 'Authorization, X-EPRJ3-Bridge-Token, Content-Type');
			res.setHeader('Access-Control-Allow-Private-Network', 'true');
			if (req.method === 'OPTIONS') {
				res.writeHead(204);
				res.end();
				return;
			}
			bridgeRequests += 1;
			if (req.headers['x-eprj3-bridge-token'] !== bridgeToken) {
				res.writeHead(401, { 'Content-Type': 'application/json' });
				res.end(JSON.stringify({ error: 'unauthorized' }));
				return;
			}
			const urlObj = new URL(req.url || '/', 'http://127.0.0.1');
			const isRefresh = urlObj.searchParams.get('refresh') === '1';
			if (isRefresh)
				refreshMode = true;
			const payload = {
				schema_version: 'eprj3-doctor.ext-bridge/v1',
				tool_version: '1.1.0',
				generated_at: '2026-12-25T13:50:00Z',
				refreshed: isRefresh,
				project_name: 'bridge-demo',
				mode: 'demo',
				rules_total: 13,
				assertions_total: 18,
				verified_fix: {
					verdict: refreshMode ? 'VERIFIED' : 'FAIL',
					reason: refreshMode ? 'fixed_on_disk' : 'j1_moved',
				},
				design_test_report: {
					schema_version: 'eprj3-doctor.design-test-result/v1',
					overall_status: refreshMode ? 'PASS' : 'FAIL',
					counts: refreshMode ? { pass: 1, fail: 0, total: 1 } : { pass: 0, fail: 1, total: 1 },
					results: [
						refreshMode
							? { id: 'I01-J1-ANCHOR', name: 'J1 已恢复位置', assertion: 'position_unchanged', status: 'PASS', target: 'J1', location: { x_mm: 12.7, y_mm: 15.24 } }
							: { id: 'I01-J1-ANCHOR', name: 'J1 位移超限', assertion: 'position_unchanged', status: 'FAIL', reason: 'position_out_of_tolerance', target: 'J1', location: { x_mm: 12.7, y_mm: 15.24 } },
					],
				},
				check_report: {
					summary: { passed: false, error: 1, warning: 0, info: 0 },
					findings: [
						{
							rule_id: 'E008',
							rule_name: '物理铜连通性',
							severity: 'error',
							message: 'GND 分为 2 个连通分量',
							location: { net_name: 'GND', x_mm: 25.4, y_mm: 12.7 },
						},
					],
				},
			};
			res.writeHead(200, { 'Content-Type': 'application/json; charset=utf-8' });
			res.end(JSON.stringify(payload));
		});
		await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
		const addr = server.address();
		const bridgePort = typeof addr === 'object' && addr ? addr.port : 0;

		const context = await browser.newContext();
		const page = await context.newPage();
		const pageErrors = [];
		page.on('pageerror', e => pageErrors.push(String(e)));
		await page.addInitScript(() => {
			const calls = [];
			window.__bridgeCalls = calls;
			window.__selectedIds = [];
			const j1 = {
				getState_PrimitiveId: () => 'j1id',
				getState_Designator: () => 'J1',
				getState_Name: () => 'CONN',
				getState_Manufacturer: () => 'M',
				getState_ManufacturerId: () => 'MPN1',
				getState_Supplier: () => 'LCSC',
				getState_SupplierId: () => 'C1234',
				getState_Footprint: () => ({ uuid: 'fp1', name: 'HDR' }),
				getState_X: () => 500,
				getState_Y: () => 600,
				getState_Layer: () => 1,
				getState_AddIntoBom: () => true,
				getState_Pads: () => [{}, {}],
				getState_OtherProperty: () => ({ Value: '' }),
			};
			window.eda = {
				dmt_Project: { getCurrentProjectInfo: async () => ({ uuid: 'proj1', friendlyName: '测试', name: 'p' }) },
				dmt_Board: { getCurrentBoardInfo: async () => ({ name: 'Board1', pcb: { uuid: 'pcb1' }, schematic: { uuid: 'sch1' } }), getAllBoardsInfo: async () => [] },
				dmt_SelectControl: { getCurrentDocumentInfo: async () => ({ documentType: 3, uuid: 'pcb1', tabId: 'tab-pcb1' }) },
				dmt_EditorControl: {
					openDocument: async () => 'tab-pcb1',
					waitForDocumentReady: async () => true,
					zoomTo: async (x, y) => {
						calls.push({ op: 'zoomTo', x, y });
						return {};
					},
					generateIndicatorMarkers: async (m) => {
						calls.push({ op: 'marker', count: m.length });
						return true;
					},
					removeIndicatorMarkers: async () => true,
				},
				pcb_PrimitiveComponent: { getAll: async () => [j1], get: async () => [j1] },
				pcb_SelectControl: {
					doSelectPrimitives: async (ids) => {
						calls.push({ op: 'select', ids });
						window.__selectedIds = ids;
						return true;
					},
					getAllSelectedPrimitives_PrimitiveId: async () => window.__selectedIds,
					clearSelected: async () => true,
				},
				sys_Storage: { getExtensionUserConfig: async () => undefined, setExtensionUserConfig: async () => true, deleteExtensionUserConfig: async () => true },
				sys_Message: { showToastMessage: () => {} },
				sys_Dialog: { showInformationMessage: () => {} },
				sys_Log: { add: () => {} },
			};
		});
		try {
			await page.goto(pathToFileURL(panelArtifact).href, { waitUntil: 'load' });
			await page.waitForSelector('#bridgeToggleBtn', { timeout: 10000 });
			await page.click('#bridgeToggleBtn');
			await page.fill('#bridgeInput', `http://127.0.0.1:${bridgePort}#${bridgeToken}`);
			await page.click('#bridgeConnectBtn');
			await page.waitForSelector('#externalSection:not([hidden]) .ext-locate', { timeout: 5000 });
			const text8a = await page.textContent('#externalSection');
			await page.click('#externalSection .ext-locate');
			await page.waitForSelector('#locateMsg .oknote', { timeout: 5000 });
			await page.click('#extTabCheck');
			const text8aCheck = await page.textContent('#externalSection');
			const calls8a = await page.evaluate(() => window.__bridgeCalls);
			check('本地直连桥 8a：拉取双载荷、定位 J1 并切换 13 规则 E008 视图', text8a.includes('I01-J1-ANCHOR')
			&& text8a.includes('本地引擎直连 v1.1.0')
			&& text8aCheck.includes('E008')
			&& calls8a.some(c => c.op === 'select' && c.ids[0] === 'j1id')
			&& calls8a.some(c => c.op === 'zoomTo'), { text8a, text8aCheck, calls8a });

			// 8b) 重新同步 -> ?refresh=1 并更新视图为 PASS
			await page.click('#extSyncBtn');
			await page.waitForFunction(() => (document.getElementById('externalSection')?.textContent || '').includes('J1 已恢复位置'), null, { timeout: 5000 });
			const text8b = await page.textContent('#externalSection');
			check('本地直连桥 8b：重新同步发送 refresh=1 并更新状态为 PASS', text8b.includes('PASS') && text8b.includes('J1 已恢复位置'), { text8b });

			// 8c) 错误令牌 -> 401 中文错误且无 PASS
			await page.fill('#bridgeInput', `http://127.0.0.1:${bridgePort}#wrongtoken99`);
			await page.click('#bridgeConnectBtn');
			await page.waitForSelector('#externalSection .ext-err', { timeout: 5000 });
			const text8c = await page.textContent('#externalSection');
			check('本地直连桥 8c：错误令牌 401 显式报错且无 PASS', text8c.includes('401') && !text8c.includes('PASS'), { text8c });

			// 8d) 非回环地址在浏览器端直接拦截，服务端不收到请求
			const reqCountBefore = bridgeRequests;
			await page.fill('#bridgeInput', 'https://evil.example#token12345');
			await page.click('#bridgeConnectBtn');
			await page.waitForSelector('#externalSection .ext-err', { timeout: 5000 });
			const text8d = await page.textContent('#externalSection');
			check('本地直连桥 8d：拒绝非回环地址且无脚本错误', text8d.includes('127.0.0.1') && bridgeRequests === reqCountBefore && pageErrors.length === 0, { text8d, reqCountBefore, bridgeRequests, pageErrors });
		}
		finally {
			await context.close();
			server.close();
		}
	}
}
finally {
	await browser.close();
}

const passed = results.filter(r => r.pass).length;
const total = results.length;
const evidence = {
	schema: 'eprj3-doctor.extension-browser-regression/v1',
	artifact: path.relative(ROOT, panelArtifact).replaceAll('\\', '/'),
	artifactSha256: panelSha256,
	browser: browserPath || 'playwright-managed',
	generatedAt: new Date().toISOString(),
	total,
	passed,
	allPass: passed === total,
	results,
};
const evidenceDir = path.join(ROOT, 'tests', 'build', 'evidence');
fs.mkdirSync(evidenceDir, { recursive: true });
fs.writeFileSync(path.join(evidenceDir, process.env.EPRJ3_EVIDENCE_NAME || 'fix-browser-regression.json'), JSON.stringify(evidence, null, 2));
console.log(`[fix-browser] artifact=${evidence.artifact} sha256=${panelSha256.slice(0, 12)} browser=${path.basename(browserPath || 'chromium')} total=${total} passed=${passed}`);
for (const r of results) {
	if (!r.pass)
		console.log('FAIL:', r.name, JSON.stringify(r.detail));
}
process.exit(passed === total ? 0 : 1);
