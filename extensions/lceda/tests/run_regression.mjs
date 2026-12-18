// 针对性回归（P0-1/P0-2/P1）：mock eda 注入，真实运行被测 TS 逻辑，断言并写证据。
// 运行：node tests/run_regression.mjs
import esbuild from 'esbuild';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const require = createRequire(import.meta.url);
const root = path.resolve(__dirname, '..');

await esbuild.build({
	entryPoints: [path.join(__dirname, 'regression-entry.ts')],
	outfile: path.join(__dirname, 'build', 'regression.cjs'),
	bundle: true, platform: 'node', format: 'cjs', target: 'node18', legalComments: 'none',
});
const M = require(path.join(__dirname, 'build', 'regression.cjs'));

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
		getState_X: () => c.x || 0, getState_Y: () => c.y || 0, getState_Layer: () => 1,
		getState_AddIntoBom: () => c.addIntoBom !== false, getState_Pads: () => [{}, {}],
		getState_OtherProperty: () => ({ Value: c.value || '' }),
	};
}

function makeEda(cfg) {
	let calls = 0;
	const comps = (cfg.components || []).map(makeCompObj);
	return {
		dmt_SelectControl: { getCurrentDocumentInfo: async () => cfg.docType === 3 ? { documentType: 3, uuid: cfg.currentPcb || 'pcb1', tabId: 'tab1' } : (cfg.docType ? { documentType: cfg.docType, uuid: 'x', tabId: 't' } : undefined) },
		dmt_Project: { getCurrentProjectInfo: async () => cfg.project ?? { uuid: 'proj1', friendlyName: 'P', name: 'p' } },
		dmt_Board: { getCurrentBoardInfo: async () => cfg.board ?? { name: 'Board1', pcb: { uuid: 'pcb1' }, schematic: { uuid: 'sch1' } }, getAllBoardsInfo: async () => cfg.boards ?? [{ name: 'Board1', pcb: { uuid: 'pcb1' }, schematic: { uuid: 'sch1' } }] },
		dmt_EditorControl: {
			openDocument: async (uuid) => { if (cfg.openSwitches === false) return 'tabX'; cfg.currentPcb = uuid; return 'tab-' + uuid; },
			waitForDocumentReady: async () => true, zoomTo: async () => ({}), generateIndicatorMarkers: async () => true, removeIndicatorMarkers: async () => true,
		},
		pcb_PrimitiveComponent: {
			getAll: async () => {
				calls++;
				const b = cfg.getAllBehavior;
				if (b === 'throw') throw new TypeError('Cannot read properties of null (reading map)');
				if (b === 'transient') { if (calls <= 2) throw new TypeError('busy'); return comps; }
				if (b === 'null') return null;
				if (b === 'empty') return [];
				return comps;
			},
			get: async (ids) => { const id = Array.isArray(ids) ? ids[0] : ids; const c = (cfg.getComponents || cfg.components || []).find(x => x.primitiveId === id); return c ? [makeCompObj(c)] : []; },
		},
		pcb_SelectControl: { doSelectPrimitives: async (ids) => { cfg.selected = cfg.selectDrops ? ['otherId'] : ids; return true; }, getAllSelectedPrimitives_PrimitiveId: async () => cfg.selected || [], clearSelected: async () => true },
		sys_Storage: { getExtensionUserConfig: async () => undefined, setExtensionUserConfig: async () => true },
		sys_Log: { add: () => {} },
	};
}

const R1 = { primitiveId: 'r1id', designator: 'R1', value: '10kΩ', manufacturerId: '0603WAF5101T5E', supplierId: 'C23189', footprintUuid: 'fp1', x: 100, y: 100 };
const R2 = { primitiveId: 'r2id', designator: 'R2', value: '10kΩ', manufacturerId: '0603WAF1002T5E', supplierId: 'C25804', footprintUuid: 'fp2', x: 200, y: 200 };

const results = [];
function check(name, cond, detail) { results.push({ name, pass: !!cond, detail }); }

// ---- P0-1 采集状态 ----
globalThis.eda = makeEda({ docType: 3, getAllBehavior: 'throw', components: [R1] });
let r = await M.collectPcbComponents();
check('P0-1 连续失败→read_failed', r.status === 'read_failed' && r.components.length === 0, r);
let rep = M.buildReport({ project: { uuid: 'proj1' }, board: { name: 'Board1', pcbUuid: 'pcb1' }, doc: { type: 3, uuid: 'pcb1', tabId: 't' }, boards: [] }, [], [], 's', [], '0.3.0', { readState: { status: r.status, boardsCovered: [], boardsFailed: ['Board1'] } });
check('P0-1 失败报告 readFailed=true 且 passed=false', rep.summary.readFailed === true && rep.summary.passed === false, rep.summary);

globalThis.eda = makeEda({ docType: 3, getAllBehavior: 'transient', components: [R1, R2] });
r = await M.collectPcbComponents();
check('P0-1 短暂失败恢复→ok', r.status === 'ok' && r.components.length === 2, r.status);

globalThis.eda = makeEda({ docType: 3, getAllBehavior: 'null', components: [R1] });
r = await M.collectPcbComponents();
check('P0-1 null→read_failed', r.status === 'read_failed', r.status);

globalThis.eda = makeEda({ docType: 3, getAllBehavior: 'empty', components: [] });
r = await M.collectPcbComponents();
check('P0-1 真实空数组→empty', r.status === 'empty' && r.components.length === 0, r.status);

globalThis.eda = makeEda({ docType: 1, getAllBehavior: 'data', components: [R1] });
r = await M.collectPcbComponents();
check('P0-1 无PCB→not_ready', r.status === 'not_ready', r.status);

// 部分板失败：Board1 ok / Board2 read_failed（模拟 project 路径聚合）
globalThis.eda = makeEda({ docType: 3, getAllBehavior: 'data', components: [R1] });
const b1 = await M.collectPcbComponents();
globalThis.eda = makeEda({ docType: 3, getAllBehavior: 'throw', components: [] });
const b2 = await M.collectPcbComponents();
const covered = [], failed = [];
if (b1.status === 'ok' || b1.status === 'empty') covered.push('Board1'); else failed.push('Board1');
if (b2.status === 'ok' || b2.status === 'empty') covered.push('Board2'); else failed.push('Board2');
const partialFindings = M.runChecks(b1.components, 'Board1', { projectUuid: 'proj1', pcbUuid: 'pcb1' });
const partialRep = M.buildReport({ project: { uuid: 'proj1' }, board: null, doc: null, boards: [] }, b1.components, partialFindings, 's', [], '0.3.0', { readState: { status: 'ok', boardsCovered: covered, boardsFailed: failed, message: '未完整检查' } });
check('P0-1 部分板失败：covered=1 failed=1 保留已读板', covered.length === 1 && failed.length === 1 && partialRep.readState.boardsFailed.length === 1, { covered, failed });

// ---- P1 覆盖按模式 ----
check('P1 物料模式 rulesRun=[MATERIAL]', JSON.stringify(M.RULES_MATERIAL_ONLY) === JSON.stringify(['MATERIAL']), M.RULES_MATERIAL_ONLY);
const matRep = M.buildReport({ project: { uuid: 'p' }, board: null, doc: null, boards: [] }, [], [], 's', [], '0.3.0', { rulesRun: M.RULES_MATERIAL_ONLY });
check('P1 物料报告覆盖仅1项', matRep.coverage.rulesRun.length === 1, matRep.coverage.rulesRun);

// ---- P1 物料分 reason ----
const vMfr = M.evaluateMaterialSpec('C25804', '', '10kΩ');
const fMfr = M.materialFinding({ ...R2, manufacturerId: '' }, vMfr, 'Board1', {});
check('P1 缺制造商→manufacturer_part_missing', vMfr.reason === 'manufacturer_part_missing' && fMfr.message.includes('缺制造商型号') && !fMfr.message.includes('无权威快照'), { reason: vMfr.reason, msg: fMfr.message });
const vVal = M.evaluateMaterialSpec('C25804', '0603WAF1002T5E', '');
const fVal = M.materialFinding({ ...R2, value: '' }, vVal, 'Board1', {});
check('P1 缺设计值→value_uninterpretable', vVal.reason === 'value_uninterpretable' && fVal.message.includes('设计标称值缺失'), { reason: vVal.reason, msg: fVal.message });
const vNo = M.evaluateMaterialSpec('C99999', 'X', '10k');
const fNo = M.materialFinding({ ...R2, supplierId: 'C99999' }, vNo, 'Board1', {});
check('P1 无快照→no_trusted_source', vNo.reason === 'no_trusted_source_for_supplier' && fNo.message.includes('无权威快照记录'), { reason: vNo.reason, msg: fNo.message });

// 旗舰 R1 + 制造商反查 5.1k
const vR1 = M.evaluateMaterialSpec('C23189', '0603WAF5101T5E', '10kΩ');
const fR1 = M.materialFinding(R1, vR1, 'Board1', { projectUuid: 'proj1', pcbUuid: 'pcb1' });
const rev = M.lookupByManufacturerPart('0603WAF5101T5E');
check('P1 旗舰R1 mismatch + 制造商反查5.1k', vR1.reason === 'supplier_manufacturer_mismatch' && fR1.evidence.manufacturer_trusted_value === '5.1k' && rev.supplierPart === 'C23186', { reason: vR1.reason, mfrTrusted: fR1.evidence.manufacturer_trusted_value, rev: rev.supplierPart });
check('P0-2 finding 携带身份', fR1.projectUuid === 'proj1' && fR1.pcbUuid === 'pcb1', { p: fR1.projectUuid, b: fR1.pcbUuid });

// ---- v0.3.3 对齐当前 Python 核心：M9 空白型号 + C10 henries ----
const vM9 = M.evaluateMaterialSpec('C25804', ' 0603WAF1002T5E ', '10kΩ');
check('v0.3.3 M9 制造商型号首尾空白不误报（strip 精确匹配）', vM9.overall === 'pass' && vM9.reason === 'procurement_spec_matches_design' && vM9.correspondence === 'match', vM9);
const vM9Blank = M.evaluateMaterialSpec('C25804', '   ', '10kΩ');
check('v0.3.3 M9 全空白型号仍为 missing', vM9Blank.reason === 'manufacturer_part_missing' && vM9Blank.correspondence === 'missing', vM9Blank);
const vM9Inner = M.evaluateMaterialSpec('C25804', '0603WAF 1002T5E', '10kΩ');
check('v0.3.3 M9 内部空白不归一仍 mismatch', vM9Inner.reason === 'supplier_manufacturer_mismatch' && vM9Inner.correspondence === 'mismatch', vM9Inner);
const c10 = M.compareElectrical('10 henries', '10H');
check('v0.3.3 C10 henries 与 H 等价', c10 === 'equal', c10);
const c10Space = M.compareElectrical('10 kΩ', '10kR');
check('v0.3.3 C10 内部空白与符号归一', c10Space === 'equal', c10Space);

// ---- P0-2 定位身份核验 ----
// 跨板成功：当前 pcb1，目标 pcb2，get 返回 R606
globalThis.eda = makeEda({ docType: 3, currentPcb: 'pcb1', components: [], getComponents: [{ primitiveId: 'shared', designator: 'R606', x: 1, y: 1 }] });
let loc = await M.locateComponent({ primitiveId: 'shared', x: 1, y: 1, projectUuid: 'proj1', pcbUuid: 'pcb2', designator: 'R606' });
check('P0-2 跨板定位回读 R606/pcb2', loc.ok === true && loc.actualDesignator === 'R606' && loc.actualPcbUuid === 'pcb2', loc);
// 身份不符：get 返回 R6 但目标 R606
globalThis.eda = makeEda({ docType: 3, currentPcb: 'pcb2', components: [], getComponents: [{ primitiveId: 'shared', designator: 'R6', x: 1, y: 1 }] });
loc = await M.locateComponent({ primitiveId: 'shared', x: 1, y: 1, pcbUuid: 'pcb2', designator: 'R606' });
check('P0-2 身份不符→identity_mismatch', loc.ok === false && loc.reason === 'identity_mismatch' && loc.actualDesignator === 'R6', loc);
// 跨板不可靠：openDocument 不切换
globalThis.eda = makeEda({ docType: 3, currentPcb: 'pcb1', openSwitches: false, components: [], getComponents: [{ primitiveId: 'shared', designator: 'R606' }] });
loc = await M.locateComponent({ primitiveId: 'shared', x: 1, y: 1, pcbUuid: 'pcb2', designator: 'R606' });
check('P0-2 不可靠跨板→cross_board_unsupported', loc.ok === false && loc.reason === 'cross_board_unsupported', loc);
// 工程切换
globalThis.eda = makeEda({ docType: 3, project: { uuid: 'other' }, currentPcb: 'pcb1' });
loc = await M.locateComponent({ primitiveId: 'shared', x: 1, y: 1, projectUuid: 'proj1', pcbUuid: 'pcb1' });
check('P0-2 工程切换→project_changed', loc.ok === false && loc.reason === 'project_changed', loc);

// ---- v0.3.1 两处定位核验强化 ----
// 位号检查后被清空：t.designator='R1' 但回读 actualDesignator='' → 不得宣称一致
globalThis.eda = makeEda({ docType: 3, currentPcb: 'pcb1', components: [], getComponents: [{ primitiveId: 'r1id', designator: '', x: 1, y: 1 }] });
loc = await M.locateComponent({ primitiveId: 'r1id', x: 1, y: 1, pcbUuid: 'pcb1', designator: 'R1' });
check('v0.3.1 位号清空→identity_mismatch（不宣称一致）', loc.ok === false && loc.reason === 'identity_mismatch' && loc.actualDesignator === '', loc);
// 选择接口返回成功但选中集不含目标 → select_failed
globalThis.eda = makeEda({ docType: 3, currentPcb: 'pcb1', selectDrops: true, components: [], getComponents: [{ primitiveId: 'r1id', designator: 'R1', x: 1, y: 1 }] });
loc = await M.locateComponent({ primitiveId: 'r1id', x: 1, y: 1, pcbUuid: 'pcb1', designator: 'R1' });
check('v0.3.1 选中集不含目标→select_failed', loc.ok === false && loc.reason === 'select_failed' && !(loc.selectedIds || []).includes('r1id'), loc);
// 单板 R1 正常定位不受影响
globalThis.eda = makeEda({ docType: 3, currentPcb: 'pcb1', components: [], getComponents: [{ primitiveId: 'r1id', designator: 'R1', x: 1, y: 1 }] });
loc = await M.locateComponent({ primitiveId: 'r1id', x: 1, y: 1, pcbUuid: 'pcb1', designator: 'R1' });
check('v0.3.1 单板R1定位仍正常', loc.ok === true && loc.actualDesignator === 'R1' && (loc.selectedIds || []).includes('r1id'), loc);
// 跨板 R606 正常定位不受影响
globalThis.eda = makeEda({ docType: 3, currentPcb: 'pcb1', components: [], getComponents: [{ primitiveId: 'shared', designator: 'R606', x: 1, y: 1 }] });
loc = await M.locateComponent({ primitiveId: 'shared', x: 1, y: 1, pcbUuid: 'pcb2', designator: 'R606' });
check('v0.3.1 跨板R606定位仍正常', loc.ok === true && loc.actualDesignator === 'R606' && loc.actualPcbUuid === 'pcb2', loc);

const total = results.length, passed = results.filter(x => x.pass).length;
const out = { schema: 'eprj3-doctor.regression/v1', version: '0.3.4', note: 'includes legacy regression cases and TS/Python alignment guards; v0.3.4 repacks the v0.3.3 runtime', total, passed, allPass: passed === total, results };
const evidenceDir = path.join(root, 'tests', 'build', 'evidence');
fs.mkdirSync(evidenceDir, { recursive: true });
fs.writeFileSync(path.join(evidenceDir, 'regression-p0.json'), JSON.stringify(out, null, 2));
console.log(`[regression] total=${total} passed=${passed} allPass=${passed === total}`);
for (const x of results) if (!x.pass) console.log('FAIL:', x.name, JSON.stringify(x.detail));
process.exit(passed === total ? 0 : 1);
