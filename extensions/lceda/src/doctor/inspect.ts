import type { Identity } from './checks';
/**
 * 菜单入口（src/index.ts）与结果面板（src/panel-entry.ts）唯一的检查/报告构建源。
 * 面板只负责渲染已构建报告；禁止在 UI 侧重算物料/规则，避免入口 A 有 warning 而面板丢失的假绿。
 */
import type {
	BlockedCode,
	CheckMode,
	CheckOutcome,
	CheckReport,
	ComponentSnapshot,
	Finding,
	ReadState,
} from './types';
import extensionConfig from '../../extension.json' with { type: 'json' };
import {
	buildReport,

	materialFindings,
	RULES_MATERIAL_ONLY,
	RULES_RUN,
	runChecks,
} from './checks';
import { collectBoardComponents, collectPcbComponents, collectProjectContext } from './collect';

const VERSION = extensionConfig.version;
const READONLY_NOTE = '只读检查，未修改工程。';
const MATERIAL_SNAPSHOT_NOTE = '物料权威判定仅覆盖 RC3 冻结快照内器件；其余待核实。';

function blocked(mode: CheckMode, code: BlockedCode, message: string): CheckOutcome {
	return { kind: 'blocked', mode, code, message };
}

function reportOutcome(mode: CheckMode, report: CheckReport): CheckOutcome {
	return { kind: 'report', mode, report };
}

function collectBlocked(mode: CheckMode, status: 'read_failed' | 'not_ready', error?: string): CheckOutcome {
	if (status === 'not_ready') {
		return blocked(mode, status, '未检查（INCONCLUSIVE）：PCB 文档未就绪，未采集。请打开并激活 PCB 后重试。');
	}
	return blocked(mode, status, `未完整检查（INCONCLUSIVE）：器件读取失败（${error ?? '未知'}）。已撤销旧结论与定位，请稍后重试。`);
}

function findingsFor(components: ComponentSnapshot[], boardName: string, identity: Identity, materialOnly: boolean): Finding[] {
	const material = materialFindings(components, boardName, identity);
	return materialOnly ? material : [...runChecks(components, boardName, identity), ...material];
}

/** 检查当前激活 PCB：确定性规则 + 统一物料检查。 */
export async function inspectCurrentPcb(): Promise<CheckOutcome> {
	const ctx = await collectProjectContext();
	if (ctx.doc?.type !== 3) {
		return blocked('pcb', 'no_pcb', '未检查：请先打开并激活一个 PCB 文档，再运行检查。');
	}
	const res = await collectPcbComponents();
	if (res.status === 'read_failed' || res.status === 'not_ready') {
		return collectBlocked('pcb', res.status, res.error);
	}
	const boardName = ctx.board?.name ?? '(当前板)';
	const identity: Identity = { projectUuid: ctx.project?.uuid, pcbUuid: ctx.board?.pcbUuid };
	const findings = findingsFor(res.components, boardName, identity, false);
	const notes = [READONLY_NOTE, MATERIAL_SNAPSHOT_NOTE];
	if (res.status === 'empty')
		notes.push('真实空板：当前 PCB 读取到 0 个器件。');
	const readState: ReadState = { status: res.status, boardsCovered: [boardName], boardsFailed: [] };
	const report = buildReport(ctx, res.components, findings, `当前激活 PCB（${boardName}）`, notes, VERSION, {
		rulesRun: RULES_RUN,
		readState,
		complete: true,
		checked: true,
	});
	return reportOutcome('pcb', report);
}

/** 物料一致性（全部器件）：仅 MATERIAL，共用统一身份完整性检查。 */
export async function inspectMaterials(): Promise<CheckOutcome> {
	const ctx = await collectProjectContext();
	if (ctx.doc?.type !== 3) {
		return blocked('material', 'no_pcb', '未检查：请先打开并激活一个 PCB 文档，再运行物料检查。');
	}
	const res = await collectPcbComponents();
	if (res.status === 'read_failed' || res.status === 'not_ready') {
		return collectBlocked('material', res.status, res.error);
	}
	const boardName = ctx.board?.name ?? '(当前板)';
	const identity: Identity = { projectUuid: ctx.project?.uuid, pcbUuid: ctx.board?.pcbUuid };
	const findings = materialFindings(res.components, boardName, identity);
	const notes = [READONLY_NOTE, '一致 ≠ 已核实电气参数；无权威记录保持待核实。', MATERIAL_SNAPSHOT_NOTE];
	if (res.status === 'empty')
		notes.push('真实空板：当前 PCB 读取到 0 个器件。');
	const readState: ReadState = { status: res.status, boardsCovered: [boardName], boardsFailed: [] };
	const report = buildReport(ctx, res.components, findings, `物料一致性（${boardName}）`, notes, VERSION, {
		rulesRun: RULES_MATERIAL_ONLY,
		readState,
		complete: true,
		checked: true,
	});
	return reportOutcome('material', report);
}

/** 审查当前选中器件：零选中/零匹配直接阻止检查，不产出报告与通过徽标。 */
export async function inspectSelected(): Promise<CheckOutcome> {
	const ctx = await collectProjectContext();
	if (ctx.doc?.type !== 3) {
		return blocked('selected', 'no_pcb', '未检查：请先打开并激活一个 PCB 文档，再运行审查。');
	}
	let ids: string[] = [];
	try {
		ids = await eda.pcb_SelectControl.getAllSelectedPrimitives_PrimitiveId() ?? [];
	}
	catch {
		ids = [];
	}
	if (!ids.length) {
		return blocked('selected', 'no_selection', '未检查：请先在 PCB 选择一个或多个器件，再运行审查。');
	}
	const res = await collectPcbComponents();
	if (res.status === 'read_failed' || res.status === 'not_ready') {
		return collectBlocked('selected', res.status, res.error);
	}
	const selected = res.components.filter(c => ids.includes(c.primitiveId));
	if (!selected.length) {
		return blocked('selected', 'no_matching_components', '未检查：所选对象中没有可检查的 PCB 器件，请重新选择后再审查。');
	}
	const boardName = ctx.board?.name ?? '(当前板)';
	const identity: Identity = { projectUuid: ctx.project?.uuid, pcbUuid: ctx.board?.pcbUuid };
	const findings = materialFindings(selected, boardName, identity);
	const readState: ReadState = { status: res.status, boardsCovered: [boardName], boardsFailed: [] };
	const report = buildReport(ctx, selected, findings, `选中器件审查（${selected.length} 个）`, ['只读审查，未修改工程。'], VERSION, {
		rulesRun: RULES_MATERIAL_ONLY,
		readState,
		complete: true,
		checked: true,
	});
	return reportOutcome('selected', report);
}

/** 检查当前工程：每板等待就绪并回读 UUID，部分/全部失败均显式 INCONCLUSIVE，不冒充 0 错误。 */
export async function inspectProject(): Promise<CheckOutcome> {
	const ctx = await collectProjectContext();
	if (!ctx.project) {
		return blocked('project', 'no_project', '未检查：当前没有打开工程。请先打开一个工程。');
	}
	const boards = ctx.boards.length ? ctx.boards : (ctx.board ? [ctx.board] : []);
	if (!boards.length) {
		return blocked('project', 'no_boards', '未检查（INCONCLUSIVE）：当前工程没有可检查的 PCB Board。');
	}
	const originalDoc = ctx.doc;
	const allComponents: ComponentSnapshot[] = [];
	const findings: Finding[] = [];
	const covered: string[] = [];
	const failed: string[] = [];

	for (const b of boards) {
		if (!b.pcbUuid) {
			failed.push(`${b.name}(无 PCB 文档)`);
			continue;
		}
		const res = await collectBoardComponents(b);
		if (res.status === 'read_failed' || res.status === 'not_ready') {
			failed.push(`${b.name}(${res.error ?? res.status})`);
			continue;
		}
		const bid: Identity = { projectUuid: ctx.project.uuid, pcbUuid: b.pcbUuid };
		allComponents.push(...res.components);
		findings.push(...runChecks(res.components, b.name, bid), ...materialFindings(res.components, b.name, bid));
		covered.push(b.name);
	}

	if (originalDoc?.uuid) {
		try {
			await eda.dmt_EditorControl.openDocument(originalDoc.uuid);
		}
		catch { /* 返回原文档尽力而为，不影响已采集报告 */ }
	}

	const complete = covered.length === boards.length && failed.length === 0;
	const readState: ReadState = {
		status: covered.length ? 'ok' : 'read_failed',
		boardsCovered: covered,
		boardsFailed: failed,
		message: failed.length ? `未完整检查（INCONCLUSIVE）：未覆盖 ${failed.join('、')}` : undefined,
	};
	const notes = [READONLY_NOTE, MATERIAL_SNAPSHOT_NOTE];
	if (covered.length)
		notes.push(`已覆盖 Board：${covered.join(', ')}`);
	if (failed.length)
		notes.push(`未覆盖（结果不完整）：${failed.join(', ')}`);
	const report = buildReport(ctx, allComponents, findings, `工程 ${ctx.project.friendlyName}（${covered.length}/${boards.length} 板）`, notes, VERSION, {
		rulesRun: RULES_RUN,
		readState,
		complete,
		checked: true,
	});
	return reportOutcome('project', report);
}

/** 面板/菜单共用分发：面板刷新或切换模式时也走同一构建源。 */
export async function inspectMode(mode: CheckMode): Promise<CheckOutcome> {
	switch (mode) {
		case 'project': return inspectProject();
		case 'material': return inspectMaterials();
		case 'selected': return inspectSelected();
		default: return inspectCurrentPcb();
	}
}
