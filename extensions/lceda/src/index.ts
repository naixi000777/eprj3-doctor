import type { PanelMode } from './doctor/panel';
import type { CheckOutcome, CheckReport } from './doctor/types';
/**
 * EPRJ3 Doctor · 工程体检与验收 —— 嘉立创EDA专业版原生扩展入口（v0.3.0 整改）
 *
 * 第三方开源工具（MIT），不是嘉立创官方产品。
 * 原则：只读检查，不修改工程；未知/无数据明确标注，不猜测。
 * P0-1：采集失败不得显示无错误/已覆盖；区分 ok/empty/read_failed/not_ready。
 * P0-2：问题携带工程+PCB+器件身份，定位回读核验。
 * P1：覆盖范围按实际模式生成。
 */
import extensionConfig from '../extension.json' with { type: 'json' };
import { EXTENSION_RULE_IDS, PYTHON_RULE_IDS, PYTHON_RULES_COVERED, RULES_NOT_RUN } from './doctor/checks';
import { collectPcbComponents, collectProjectContext } from './doctor/collect';
import { inspectCurrentPcb, inspectMaterials, inspectProject, inspectSelected } from './doctor/inspect';
import { clearLocate } from './doctor/locate';
import { openResultPanel } from './doctor/panel';

const VERSION = extensionConfig.version;

export function activate(status?: 'onStartupFinished', arg?: string): void {
	console.log('[EPRJ3 Doctor] activate', VERSION, status ?? 'manual', arg ?? '');
	try {
		eda.sys_Log.add(`[EPRJ3 Doctor] activated v${VERSION} (${status ?? 'manual'})`);
	}
	catch { /* 日志不可用时静默 */ }
}

function errText(e: unknown): string {
	return e instanceof Error ? e.message : String(e);
}

function toast(msg: string, type: 'info' | 'success' | 'warn' | 'error' = 'info'): void {
	try {
		eda.sys_Message.showToastMessage(msg, type as unknown as ESYS_ToastMessageType, 4);
	}
	catch { /* 忽略 */ }
}

function dialog(msg: string, title = 'EPRJ3 Doctor'): void {
	eda.sys_Dialog.showInformationMessage(msg, title, '知道了');
}

async function presentReport(report: CheckReport, mode: PanelMode): Promise<void> {
	const opened = await openResultPanel(mode, report);
	const s = report.summary;
	const rs = report.readState;
	if (s.readFailed) {
		toast('读取失败，未完整检查（INCONCLUSIVE）（已撤销旧结论）', 'error');
	}
	else if (rs.boardsFailed.length) {
		toast(`未完整检查（INCONCLUSIVE）：错误 ${s.error} · 警告 ${s.warning} · 待核实 ${s.info}（${rs.boardsFailed.length} 板失败）`, 'warn');
	}
	else if (s.conclusion === 'passed') {
		toast('检查完成：通过（当前范围未发现问题）', 'success');
	}
	else if (s.conclusion === 'failed') {
		toast(`检查完成：发现错误 · 错误 ${s.error} · 警告 ${s.warning} · 待核实 ${s.info}`, 'warn');
	}
	else {
		toast(`检查完成（INCONCLUSIVE）：错误 ${s.error} · 警告 ${s.warning} · 待核实 ${s.info}`, 'warn');
	}
	if (!opened) {
		dialog(`检查完成（面板打开失败）。\n结论 ${s.conclusion} · 错误 ${s.error} · 警告 ${s.warning} · 待核实 ${s.info}\n${rs.message ?? ''}\n\n${report.findings.slice(0, 8).map(f => `[${f.severity}] ${f.message}`).join('\n')}`, 'EPRJ3 Doctor · 检查结果');
	}
}

/** 阻止检查/采集失败统一处理：不打开报告、不给通过徽标；采集失败撤销旧定位。 */
async function handleBlocked(outcome: Extract<CheckOutcome, { kind: 'blocked' }>): Promise<void> {
	if (outcome.code === 'read_failed' || outcome.code === 'not_ready') {
		await clearLocate();
		toast(outcome.message, 'error');
	}
	dialog(outcome.message);
}

/** 检查当前 PCB：统一构建源（确定性规则 + 物料一致性）。 */
export async function checkCurrentPcb(): Promise<void> {
	try {
		const outcome = await inspectCurrentPcb();
		if (outcome.kind === 'blocked') {
			await handleBlocked(outcome);
			return;
		}
		await presentReport(outcome.report, 'pcb');
	}
	catch (e) {
		dialog(`检查失败：${errText(e)}`);
	}
}

/** 检查当前工程：遍历各 Board 的 PCB（板级隔离），失败板显式披露，不冒充已覆盖。 */
export async function checkProject(): Promise<void> {
	try {
		const outcome = await inspectProject();
		if (outcome.kind === 'blocked') {
			await handleBlocked(outcome);
			return;
		}
		await presentReport(outcome.report, 'project');
	}
	catch (e) {
		dialog(`检查失败：${errText(e)}`);
	}
}

/** 审查当前选中的器件：仅 MATERIAL（覆盖范围按模式生成）。 */
export async function reviewSelected(): Promise<void> {
	try {
		const outcome = await inspectSelected();
		if (outcome.kind === 'blocked') {
			await handleBlocked(outcome);
			return;
		}
		await presentReport(outcome.report, 'selected');
	}
	catch (e) {
		dialog(`审查失败：${errText(e)}`);
	}
}

/** 物料一致性检查（全部器件）：仅 MATERIAL。 */
export async function checkMaterials(): Promise<void> {
	try {
		const outcome = await inspectMaterials();
		if (outcome.kind === 'blocked') {
			await handleBlocked(outcome);
			return;
		}
		await presentReport(outcome.report, 'material');
	}
	catch (e) {
		dialog(`检查失败：${errText(e)}`);
	}
}

export async function openWorkbench(): Promise<void> {
	await openResultPanel('pcb');
}

export async function clearMarkers(): Promise<void> {
	const ctx = await collectProjectContext();
	await clearLocate(ctx.doc?.tabId);
	toast('已清除临时标记与选择', 'info');
}

/** 探针：真实运行环境与工程身份。 */
export async function probeEnvironment(): Promise<void> {
	const lines: string[] = [];
	const add = async (label: string, fn: () => unknown | Promise<unknown>): Promise<void> => {
		try {
			const v = await fn();
			lines.push(`${label}：${v === undefined ? '(undefined)' : v === null ? '(null)' : typeof v === 'object' ? JSON.stringify(v) : String(v)}`);
		}
		catch (e) {
			lines.push(`${label}：调用失败（${errText(e)}）`);
		}
	};
	await add('扩展版本', () => VERSION);
	await add('编辑器版本', () => eda.sys_Environment.getEditorCurrentVersion());
	await add('客户端环境', () => eda.sys_Environment.isClient());
	await add('嘉立创EDA专业版', () => eda.sys_Environment.isJLCEDAProEdition());
	await add('在线/半离线/全离线', async () => `${eda.sys_Environment.isOnlineMode()}/${eda.sys_Environment.isHalfOfflineMode()}/${eda.sys_Environment.isOfflineMode()}`);
	const ctx = await collectProjectContext();
	await add('当前工程', () => ctx.project ? `${ctx.project.friendlyName} | uuid=${ctx.project.uuid}` : '(未打开工程)');
	await add('当前文档', () => ctx.doc ? `type=${ctx.doc.type} | uuid=${ctx.doc.uuid}` : '(无激活文档)');
	await add('当前板', () => ctx.board ? `${ctx.board.name} | pcb=${ctx.board.pcbUuid}` : '(无当前板)');
	await add('工程内板数', () => ctx.boards.length);
	if (ctx.doc?.type === 3) {
		const res = await collectPcbComponents();
		await add('采集状态', () => res.status);
		await add('PCB器件数', () => res.components.length);
		await add('PCB器件位号(前8)', () => res.components.slice(0, 8).map(c => c.designator || '(未编号)').join(', '));
	}
	eda.sys_Dialog.showInformationMessage(lines.join('\n'), 'EPRJ3 Doctor · 运行环境探针', '知道了');
}

export function about(): void {
	const text = [
		`EPRJ3 Doctor · 工程体检与验收  v${VERSION}`,
		'',
		'第三方开源工具（MIT 许可），不是嘉立创官方产品。',
		'源码：https://github.com/naixi000777/eprj3-doctor',
		'',
		'能力：读取当前工程/器件 → 确定性检查 → 中文面板 → 点击定位（身份核验）。',
		'纪律：只读，不修改工程；采集失败不冒充无错误；未知/无数据明确标注，不猜测物料参数。',
		'',
		`规则覆盖：Python ${PYTHON_RULE_IDS.length} 条规则类别中，扩展仅实现轻量子集 ${PYTHON_RULES_COVERED.join(' / ')}（PCB 局部口径）；另有扩展自有 ${EXTENSION_RULE_IDS.join(' / ')}。`,
		`未覆盖的 Python 规则类别（${RULES_NOT_RUN.length} 项，用离线引擎/官方DRC）：${RULES_NOT_RUN.map(r => r.ruleId).join(', ')}`,
		'物料权威快照：C23186 / C23189 / C25804（RC3 冻结，哈希 2851957c…）。',
	].join('\n');
	eda.sys_Dialog.showInformationMessage(text, '关于 EPRJ3 Doctor', '知道了');
}
