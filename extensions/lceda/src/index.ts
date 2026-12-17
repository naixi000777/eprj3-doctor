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
import type { CheckReport, ComponentSnapshot, Finding, ReadState } from './doctor/types';
import { collectProjectContext, collectPcbComponents } from './doctor/collect';
import { runChecks, materialFinding, buildReport, RULES_RUN, RULES_MATERIAL_ONLY, RULES_NOT_RUN, type Identity } from './doctor/checks';
import { evaluateMaterialSpec } from './doctor/materials';
import { openResultPanel, type PanelMode } from './doctor/panel';
import { clearLocate } from './doctor/locate';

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

function requirePcb(doc: { type: number } | null): boolean {
	if (doc?.type !== 3) {
		dialog('请先打开并激活一个 PCB 文档，再运行检查。');
		return false;
	}
	return true;
}

function materialFindings(components: ComponentSnapshot[], boardName: string, identity: Identity): Finding[] {
	const out: Finding[] = [];
	for (const c of components) {
		if (!c.supplierId) continue;
		const f = materialFinding(c, evaluateMaterialSpec(c.supplierId, c.manufacturerId, c.value), boardName, identity);
		if (f) out.push(f);
	}
	return out;
}

async function presentReport(report: CheckReport, mode: PanelMode): Promise<void> {
	const opened = await openResultPanel(mode);
	const s = report.summary;
	const rs = report.readState;
	if (s.readFailed) {
		toast('读取失败，未完整检查（已撤销旧结论）', 'error');
	}
	else if (rs.boardsFailed.length) {
		toast(`未完整检查：错误 ${s.error} · 警告 ${s.warning} · 待核实 ${s.info}（${rs.boardsFailed.length} 板失败）`, 'warn');
	}
	else {
		toast(`检查完成：错误 ${s.error} · 警告 ${s.warning} · 待核实 ${s.info}`, s.error > 0 ? 'warn' : 'success');
	}
	if (!opened) {
		dialog(`检查完成（面板打开失败）。\n错误 ${s.error} · 警告 ${s.warning} · 待核实 ${s.info}\n${rs.message ?? ''}\n\n${report.findings.slice(0, 8).map(f => `[${f.severity}] ${f.message}`).join('\n')}`, 'EPRJ3 Doctor · 检查结果');
	}
}

/** 采集失败/未就绪的统一处理：撤销旧结论与定位，不冒充无错误。 */
async function handleCollectFailure(status: string, error?: string): Promise<void> {
	await clearLocate();
	const msg = status === 'not_ready'
		? 'PCB 文档未就绪，未采集。请打开并激活 PCB 后重试。'
		: `器件读取失败（${error ?? '未知'}），未完整检查。已撤销旧结论与定位，请稍后重试。`;
	toast(msg, 'error');
	dialog(msg);
}

/** 检查当前 PCB：确定性规则 + 物料一致性。 */
export async function checkCurrentPcb(): Promise<void> {
	try {
		const ctx = await collectProjectContext();
		if (!requirePcb(ctx.doc)) return;
		const res = await collectPcbComponents();
		if (res.status === 'read_failed' || res.status === 'not_ready') { await handleCollectFailure(res.status, res.error); return; }
		const components = res.components;
		const boardName = ctx.board?.name ?? '(当前板)';
		const identity: Identity = { projectUuid: ctx.project?.uuid, pcbUuid: ctx.board?.pcbUuid };
		const findings = [...runChecks(components, boardName, identity), ...materialFindings(components, boardName, identity)];
		const notes = ['只读检查，未修改工程。', '物料权威判定仅覆盖 RC3 冻结快照内器件；其余待核实。'];
		if (res.status === 'empty') notes.push('真实空板：当前 PCB 读取到 0 个器件。');
		const readState: ReadState = { status: res.status, boardsCovered: [boardName], boardsFailed: [] };
		const report = buildReport(ctx, components, findings, `当前激活 PCB（${boardName}）`, notes, VERSION, { rulesRun: RULES_RUN, readState });
		await presentReport(report, 'pcb');
	}
	catch (e) {
		dialog(`检查失败：${errText(e)}`);
	}
}

/** 检查当前工程：遍历各 Board 的 PCB（板级隔离），失败板显式披露，不冒充已覆盖。 */
export async function checkProject(): Promise<void> {
	try {
		const ctx = await collectProjectContext();
		if (!ctx.project) { dialog('当前没有打开工程。请先打开一个工程。'); return; }
		const originalDoc = ctx.doc;
		const allComponents: ComponentSnapshot[] = [];
		const findings: Finding[] = [];
		const covered: string[] = [];
		const failed: string[] = [];

		const boards = ctx.boards.length ? ctx.boards : (ctx.board ? [ctx.board] : []);
		for (const b of boards) {
			if (!b.pcbUuid) { failed.push(`${b.name}(无PCB)`); continue; }
			try {
				const tabId = await eda.dmt_EditorControl.openDocument(b.pcbUuid);
				if (!tabId) { failed.push(`${b.name}(打开失败)`); continue; }
				const res = await collectPcbComponents();
				if (res.status === 'read_failed' || res.status === 'not_ready') { failed.push(`${b.name}(${res.status})`); continue; }
				const bid: Identity = { projectUuid: ctx.project.uuid, pcbUuid: b.pcbUuid };
				allComponents.push(...res.components);
				findings.push(...runChecks(res.components, b.name, bid), ...materialFindings(res.components, b.name, bid));
				covered.push(b.name);
			}
			catch { failed.push(`${b.name}(读取失败)`); }
		}

		if (originalDoc?.uuid) { try { await eda.dmt_EditorControl.openDocument(originalDoc.uuid); } catch { /* 忽略 */ } }

		if (!covered.length) { await handleCollectFailure('read_failed', failed.join(', ')); return; }

		const notes = ['只读检查，未修改工程。', `已覆盖 Board：${covered.join(', ')}`];
		if (failed.length) notes.push(`未覆盖：${failed.join(', ')}`);
		const readState: ReadState = { status: 'ok', boardsCovered: covered, boardsFailed: failed, message: failed.length ? `未完整检查：${failed.join(', ')}` : undefined };
		const report = buildReport(ctx, allComponents, findings, `工程 ${ctx.project.friendlyName}（${covered.length}/${boards.length} 板）`, notes, VERSION, { rulesRun: RULES_RUN, readState });
		await presentReport(report, 'project');
	}
	catch (e) {
		dialog(`检查失败：${errText(e)}`);
	}
}

/** 审查当前选中的器件：仅 MATERIAL（覆盖范围按模式生成）。 */
export async function reviewSelected(): Promise<void> {
	try {
		const ctx = await collectProjectContext();
		if (!requirePcb(ctx.doc)) return;
		const ids = await eda.pcb_SelectControl.getAllSelectedPrimitives_PrimitiveId().catch(() => [] as string[]);
		if (!ids || ids.length === 0) { dialog('请先在 PCB 选择一个或多个器件，再运行审查。'); return; }
		const res = await collectPcbComponents();
		if (res.status === 'read_failed' || res.status === 'not_ready') { await handleCollectFailure(res.status, res.error); return; }
		const selected = res.components.filter(c => ids.includes(c.primitiveId));
		const boardName = ctx.board?.name ?? '(当前板)';
		const identity: Identity = { projectUuid: ctx.project?.uuid, pcbUuid: ctx.board?.pcbUuid };
		const findings = materialFindings(selected, boardName, identity);
		for (const c of selected) {
			if (!c.supplierId || !c.manufacturerId) {
				findings.push({
					ruleId: 'MATERIAL', ruleKey: 'procurement_identity_consistent', ruleName: '采购身份完整性',
					severity: 'warning',
					message: `器件 ${c.designator || '(未编号)'} 采购身份不完整（供应商编号 '${c.supplierId || '(无)'}' / 制造商型号 '${c.manufacturerId || '(无)'}'）`,
					designator: c.designator, primitiveId: c.primitiveId, x: c.x, y: c.y, board: boardName, ...identity,
					evidence: { supplier_part: c.supplierId, manufacturer_part: c.manufacturerId },
					suggestion: '补充供应商编号与制造商型号后再做权威判定。',
				});
			}
		}
		const readState: ReadState = { status: res.status, boardsCovered: [boardName], boardsFailed: [] };
		const report = buildReport(ctx, selected, findings, `选中器件审查（${selected.length} 个）`, ['只读审查，未修改工程。'], VERSION, { rulesRun: RULES_MATERIAL_ONLY, readState });
		await presentReport(report, 'selected');
	}
	catch (e) {
		dialog(`审查失败：${errText(e)}`);
	}
}

/** 物料一致性检查（全部器件）：仅 MATERIAL。 */
export async function checkMaterials(): Promise<void> {
	try {
		const ctx = await collectProjectContext();
		if (!requirePcb(ctx.doc)) return;
		const res = await collectPcbComponents();
		if (res.status === 'read_failed' || res.status === 'not_ready') { await handleCollectFailure(res.status, res.error); return; }
		const components = res.components;
		const boardName = ctx.board?.name ?? '(当前板)';
		const identity: Identity = { projectUuid: ctx.project?.uuid, pcbUuid: ctx.board?.pcbUuid };
		const findings = materialFindings(components, boardName, identity);
		const notes = ['只读检查，未修改工程。', '一致 ≠ 已核实电气参数；无权威记录保持待核实。'];
		if (res.status === 'empty') notes.push('真实空板：当前 PCB 读取到 0 个器件。');
		const readState: ReadState = { status: res.status, boardsCovered: [boardName], boardsFailed: [] };
		const report = buildReport(ctx, components, findings, `物料一致性（${boardName}）`, notes, VERSION, { rulesRun: RULES_MATERIAL_ONLY, readState });
		await presentReport(report, 'material');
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
		`未覆盖规则（用离线引擎/官方DRC）：${RULES_NOT_RUN.map(r => r.ruleId).join(', ')}`,
		'物料权威快照：C23186 / C23189 / C25804（RC3 冻结，哈希 2851957c…）。',
	].join('\n');
	eda.sys_Dialog.showInformationMessage(text, '关于 EPRJ3 Doctor', '知道了');
}