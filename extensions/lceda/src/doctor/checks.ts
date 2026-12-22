import type { ProjectContext } from './collect';
/**
 * 确定性工程检查（只读）。复用 RC3 判定语义，按扩展 API 可靠能力裁剪。
 *
 * MVP 覆盖：
 * - E002（PCB 侧）位号缺失 / 重复（板级隔离）
 * - W002 立创商城 C 号缺失（尊重 Add into BOM）
 * - E003（PCB 侧）封装未绑定（退化为非空判定，显式披露口径差异）
 * - 物料采购身份一致性（旗舰，基于 RC3 冻结快照）
 *
 * 不覆盖（显式披露）：原理图悬空引脚几何、铜边间距、丝印压焊盘等 → 离线引擎 / 官方 DRC。
 * 覆盖范围按实际执行模式生成（P1）：物料/选中模式仅 MATERIAL，不宣称四项全运行。
 */
import type { CheckConclusion, CheckReport, ComponentSnapshot, Finding, MaterialVerdict, ReadState } from './types';
import { evaluateMaterialSpec, lookupByManufacturerPart, lookupPart, SNAPSHOT_SHA256 } from './materials';

const LCSC_PATTERN = /^C\d+$/;
const PLACEHOLDER = /\?$/;

export const RULES_RUN = ['E002-PCB', 'W002', 'E003-PCB', 'MATERIAL'];
export const RULES_MATERIAL_ONLY = ['MATERIAL'];
/** Python 核心当前 13 个规则类别（用于诚实披露：扩展只实现其中轻量子集；v0.3.3 已发布附件仍为其冻结时刻的 11 类快照）。 */
export const PYTHON_RULE_IDS = ['E001', 'E002', 'E003', 'E004', 'E005', 'E006', 'W001', 'W002', 'W003', 'W004', 'W005', 'E007', 'E008'];
/** 扩展实际实现的 Python 规则类别（仅部分口径，见各规则说明）。 */
export const PYTHON_RULES_COVERED = ['E002', 'W002', 'E003'];
/** 扩展自有规则（不属于 Python 13 类）。 */
export const EXTENSION_RULE_IDS = ['MATERIAL'];
export const RULES_NOT_RUN = [
	{ ruleId: 'E001-SCH', reason: '原理图悬空引脚需导线/引脚坐标几何，扩展 MVP 不覆盖（用离线引擎）' },
	{ ruleId: 'E004', reason: '走线宽度与电流不匹配需走线几何、网络与载流配置，扩展不覆盖（用离线引擎）' },
	{ ruleId: 'E005', reason: '原理图↔PCB 位号一致需两侧集合，MVP 仅 PCB 侧，扩展不覆盖（用离线引擎）' },
	{ ruleId: 'E006', reason: '铜边间距需全量走线几何，官方 DRC / 离线引擎更合适' },
	{ ruleId: 'W001', reason: '丝印压焊盘需丝印/焊盘包围盒，MVP 不覆盖' },
	{ ruleId: 'W003', reason: '板框缺失需板框层图元查询，MVP 不覆盖' },
	{ ruleId: 'W004', reason: '孔环不足需焊盘/过孔钻孔与环宽几何，仅同心圆形孔子集，扩展不覆盖（用离线引擎）' },
	{ ruleId: 'W005', reason: '测试点覆盖统计建议需焊盘/过孔网络与测试点识别，扩展不覆盖（Python 默认关闭 opt-in）' },
	{ ruleId: 'E007', reason: '未布线多焊盘网络检查需全量焊盘、走线/圆弧/过孔网络分组，扩展不覆盖（用离线引擎显式开启 net_connectivity）' },
	{ ruleId: 'E008', reason: '物理铜连通断路检查需全量焊盘/铜线/圆弧/过孔/铺铜几何建图，扩展不覆盖（用离线引擎显式开启 physical_connectivity）' },
];

/** 身份绑定（P0-2）：每条问题携带工程 UUID + PCB UUID，定位据此核对目标板。 */
export interface Identity {
	projectUuid?: string;
	pcbUuid?: string;
}

function isMissingDesignator(des: string): boolean {
	return !des || PLACEHOLDER.test(des);
}

/** 对单个 PCB 器件集合运行检查（板级作用域由调用方保证）。 */
export function runChecks(components: ComponentSnapshot[], boardName: string, identity?: Identity): Finding[] {
	const findings: Finding[] = [];
	const id = { board: boardName, projectUuid: identity?.projectUuid, pcbUuid: identity?.pcbUuid };

	for (const c of components) {
		if (isMissingDesignator(c.designator)) {
			findings.push({
				ruleId: 'E002',
				ruleKey: 'duplicate_or_missing_designator',
				ruleName: '位号重复 / 缺失',
				severity: 'error',
				message: `PCB 元件位号缺失或未编号: '${c.designator}'`,
				primitiveId: c.primitiveId,
				x: c.x,
				y: c.y,
				...id,
				evidence: { scope: 'pcb', component_id: c.primitiveId },
				suggestion: '为该元件分配唯一位号（工具 → 位号重标注 或手动修改）。',
			});
		}
	}

	const byDes = new Map<string, ComponentSnapshot[]>();
	for (const c of components) {
		if (isMissingDesignator(c.designator))
			continue;
		const arr = byDes.get(c.designator) ?? [];
		arr.push(c);
		byDes.set(c.designator, arr);
	}
	for (const [des, items] of byDes) {
		if (items.length > 1) {
			for (const c of items) {
				findings.push({
					ruleId: 'E002',
					ruleKey: 'duplicate_or_missing_designator',
					ruleName: '位号重复 / 缺失',
					severity: 'error',
					message: `PCB 位号 '${des}' 重复出现 ${items.length} 次`,
					designator: des,
					primitiveId: c.primitiveId,
					x: c.x,
					y: c.y,
					...id,
					evidence: { scope: 'pcb', component_id: c.primitiveId, count: items.length },
					suggestion: '同板内位号必须唯一；重标注消除重复（跨板同名不算重复）。',
				});
			}
		}
	}

	for (const c of components) {
		if (c.addIntoBom && !LCSC_PATTERN.test(c.supplierId)) {
			findings.push({
				ruleId: 'W002',
				ruleKey: 'bom_and_lcsc_part',
				ruleName: 'BOM 汇总与 LCSC C 号缺失',
				severity: 'warning',
				message: `器件 ${c.designator || '(未编号)'}（${c.name || '未知型号'}）缺少有效的立创商城 LCSC C 号（当前: '${c.supplierId}'）`,
				designator: c.designator,
				primitiveId: c.primitiveId,
				x: c.x,
				y: c.y,
				...id,
				evidence: { device_title: c.name, supplier_part: c.supplierId },
				suggestion: '补充立创商城编号（C 开头数字），便于 BOM 匹配与采购。',
			});
		}
		if (!c.footprintUuid) {
			findings.push({
				ruleId: 'E003',
				ruleKey: 'missing_footprint',
				ruleName: '封装缺失',
				severity: 'error',
				message: `PCB 元件 ${c.designator || c.primitiveId} 封装缺失（Footprint=''）`,
				designator: c.designator,
				primitiveId: c.primitiveId,
				x: c.x,
				y: c.y,
				...id,
				evidence: { scope: 'pcb', footprint_uuid: '' },
				suggestion: '为器件绑定封装。〔扩展口径：非空判定；悬空封装引用需离线引擎校验〕',
			});
		}
	}

	return findings;
}

/** 物料采购身份一致性（旗舰）。只呈现已证实字段，不过度断言三方都不同（P1）。 */
export function materialFinding(c: ComponentSnapshot, verdict: MaterialVerdict, boardName: string, identity?: Identity): Finding | null {
	if (verdict.overall === 'pass')
		return null;
	const id = { board: boardName, projectUuid: identity?.projectUuid, pcbUuid: identity?.pcbUuid };
	const des = c.designator || '(未编号)';

	if (verdict.overall === 'fail') {
		const trustedMfr = verdict.trustedManufacturerPart ?? '';
		const trustedVal = verdict.trustedValue ?? '';
		// 制造商型号反查（旗舰：0603WAF5101T5E → C23186/5.1kΩ），仅唯一匹配时呈现
		const rev = lookupByManufacturerPart(c.manufacturerId);
		let msg: string;
		let suggestion: string;
		const evidence: Record<string, unknown> = {
			design_value: c.value,
			manufacturer_part: c.manufacturerId,
			supplier_part: c.supplierId,
			trusted_manufacturer_part: trustedMfr,
			trusted_value: trustedVal,
			source_url: verdict.sourceUrl,
			queried_at: verdict.queriedAt,
			snapshot_sha256: SNAPSHOT_SHA256,
			reason: verdict.reason,
		};
		if (rev) {
			evidence.manufacturer_trusted_value = rev.part.value;
			evidence.manufacturer_trusted_supplier = rev.supplierPart;
			evidence.manufacturer_source_url = rev.part.source_url;
		}
		if (verdict.reason === 'supplier_manufacturer_mismatch') {
			const mfrClause = rev
				? `工程制造商型号 '${c.manufacturerId}' 对应 ${rev.part.value}（${rev.supplierPart}）`
				: `工程制造商型号 '${c.manufacturerId}'`;
			msg = `器件 ${des} 采购身份不一致：供应商 ${c.supplierId} 官方对应 '${trustedMfr}'（${trustedVal}）；${mfrClause}；设计值 '${c.value || '(无)'}'`;
			suggestion = `核对真实物料：${c.supplierId} 官方型号为 ${trustedMfr}（${trustedVal}）${rev ? `；制造商型号 ${c.manufacturerId} 官方为 ${rev.part.value}（${rev.supplierPart}）` : ''}。请统一设计值/制造商型号/供应商编号，或更换为正确物料。不自动替换。`;
		}
		else if (verdict.reason === 'material_value_mismatch') {
			msg = `器件 ${des} 设计值 '${c.value}' 与权威物料 ${c.supplierId}（${trustedVal}）不符`;
			suggestion = `权威物料 ${c.supplierId} 为 ${trustedVal}，与设计 ${c.value} 不符。请核实设计意图或物料选型。`;
		}
		else {
			msg = `器件 ${des} 物料量纲不一致（${verdict.reason}）`;
			suggestion = '检查标称值量纲（阻值/容值/感值）是否与物料类别一致。';
		}
		return {
			ruleId: 'MATERIAL',
			ruleKey: 'procurement_spec_matches_design',
			ruleName: '采购物料身份一致性',
			severity: 'error',
			message: msg,
			designator: c.designator,
			primitiveId: c.primitiveId,
			x: c.x,
			y: c.y,
			...id,
			evidence,
			suggestion,
		};
	}

	// inconclusive → 待核实（info）。按 reason 分别提示（P1），不一律说「无权威快照」。
	const part = lookupPart(c.supplierId);
	let reasonMsg: string;
	let suggestion: string;
	if (verdict.reason === 'manufacturer_part_missing') {
		reasonMsg = `快照已收录 ${c.supplierId}（${verdict.trustedValue ?? ''}），但工程缺制造商型号，无法核验权威规格`;
		suggestion = '补充制造商型号后复检；快照已收录该供应商编号，不猜测电气参数。';
	}
	else if (verdict.reason === 'value_uninterpretable') {
		reasonMsg = `快照已收录 ${c.supplierId}（${verdict.trustedValue ?? ''}），但设计标称值缺失或无法解析，无法比对`;
		suggestion = '补充可解析的设计标称值后复检；不猜测电气参数。';
	}
	else {
		reasonMsg = `供应商 '${c.supplierId || '(无)'}' 无权威快照记录`;
		suggestion = '快照无该编号权威记录，保持待核实；不猜测电气参数。可补充可信物料快照后复检。';
	}
	const evidence: Record<string, unknown> = { supplier_part: c.supplierId, reason: verdict.reason, snapshot_sha256: SNAPSHOT_SHA256 };
	if (part) {
		evidence.trusted_manufacturer_part = verdict.trustedManufacturerPart;
		evidence.trusted_value = verdict.trustedValue;
		evidence.source_url = verdict.sourceUrl;
	}
	return {
		ruleId: 'MATERIAL',
		ruleKey: 'procurement_spec_matches_design',
		ruleName: '采购物料身份一致性',
		severity: 'info',
		message: `器件 ${des} 物料待核实：${reasonMsg}`,
		designator: c.designator,
		primitiveId: c.primitiveId,
		x: c.x,
		y: c.y,
		...id,
		evidence,
		suggestion,
	};
}

/**
 * 统一物料检查（菜单与 iframe 共用，禁止 UI 侧另写一套重算）。
 * 采购身份不完整（supplierId/manufacturerId 任一缺失）显式 warning，不静默跳过；
 * 身份完整才调用权威快照判定（不一致 error / 无权威记录 info）。
 */
export function materialFindings(components: ComponentSnapshot[], boardName: string, identity?: Identity): Finding[] {
	const out: Finding[] = [];
	for (const c of components) {
		const missingFields: string[] = [];
		if (!c.supplierId)
			missingFields.push('供应商编号');
		if (!c.manufacturerId)
			missingFields.push('制造商型号');
		if (missingFields.length) {
			const des = c.designator || '(未编号)';
			out.push({
				ruleId: 'MATERIAL',
				ruleKey: 'procurement_identity_incomplete',
				ruleName: '采购身份完整性',
				severity: 'warning',
				message: `器件 ${des} 采购身份不完整：缺少${missingFields.join('、')}（供应商编号 '${c.supplierId || '(无)'}' / 制造商型号 '${c.manufacturerId || '(无)'}'），无法核验采购物料。`,
				designator: c.designator,
				primitiveId: c.primitiveId,
				x: c.x,
				y: c.y,
				board: boardName,
				...identity,
				evidence: {
					supplier_part: c.supplierId,
					manufacturer_part: c.manufacturerId,
					missing_fields: missingFields,
				},
				suggestion: '补充供应商编号与制造商型号后再复检；身份不完整时保持待核实，不猜测物料规格。',
			});
			continue;
		}
		const f = materialFinding(c, evaluateMaterialSpec(c.supplierId, c.manufacturerId, c.value), boardName, identity);
		if (f)
			out.push(f);
	}
	return out;
}

export interface BuildReportOptions {
	rulesRun?: string[];
	readState?: ReadState;
	/** 计划范围是否全部完成；缺省按读取状态保守推导。 */
	complete?: boolean;
	/** 是否真的执行了可判定的检查；空选等阻止检查应显式 false。 */
	checked?: boolean;
}

export function buildReport(
	ctx: ProjectContext,
	components: ComponentSnapshot[],
	findings: Finding[],
	scope: string,
	notes: string[],
	toolVersion: string,
	opts?: BuildReportOptions,
): CheckReport {
	const error = findings.filter(f => f.severity === 'error').length;
	const warning = findings.filter(f => f.severity === 'warning').length;
	const info = findings.filter(f => f.severity === 'info').length;
	const readState: ReadState = opts?.readState ?? { status: 'ok', boardsCovered: ctx.board ? [ctx.board.name] : [], boardsFailed: [] };
	const readFailed = readState.status === 'read_failed' || readState.status === 'not_ready';
	const checked = opts?.checked ?? (readState.status !== 'not_ready' || readState.boardsFailed.length > 0);
	const complete = opts?.complete ?? (checked && !readFailed && readState.boardsFailed.length === 0);
	let conclusion: CheckConclusion;
	if (!checked)
		conclusion = 'not_run';
	else if (error > 0)
		conclusion = 'failed';
	else if (!complete || readFailed || warning > 0 || info > 0)
		conclusion = 'inconclusive';
	else conclusion = 'passed';
	const passed = conclusion === 'passed';
	return {
		schema: 'eprj3-doctor.lceda-report/v1',
		generatedAt: new Date().toISOString(),
		toolVersion,
		project: ctx.project ? { uuid: ctx.project.uuid, friendlyName: ctx.project.friendlyName, name: ctx.project.name } : null,
		board: ctx.board,
		document: ctx.doc,
		coverage: { scope, componentCount: components.length, rulesRun: opts?.rulesRun ?? RULES_RUN, rulesNotRun: RULES_NOT_RUN },
		components,
		findings,
		summary: { error, warning, info, passed, readFailed, conclusion, complete, checked },
		readState,
		notes,
	};
}
