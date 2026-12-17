// FIX-20/21/38：直接执行真实编译产物 dist/index.js 的菜单入口，断言报告/交接/阻止检查契约。
// 运行：node tests/run_fix_regression.mjs；可用 EPRJ3_MENU_ARTIFACT 指向变异副本。
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import process from 'node:process';
import {
	BOARD2_MISSING_DES,
	BOARD_1,
	BOARD_2,
	CLEAN_R2,
	createHarness,
	HANDOFF_KEY,
	loadMenuArtifact,
	MODE_KEY,
	NODE_TEST_TIMEOUT_MS,
	R1_MFR_MISSING,
	R1_SUPPLIER_MISSING,
	readHandoff,
	ROOT,
} from './fix_harness.mjs';

const artifact = path.resolve(process.env.EPRJ3_MENU_ARTIFACT || path.join(ROOT, 'dist', 'index.js'));
const artifactBytes = fs.readFileSync(artifact);
const artifactSha256 = crypto.createHash('sha256').update(artifactBytes).digest('hex');
const results = [];

function check(name, condition, detail) {
	results.push({ name, pass: !!condition, detail });
}

async function runMenu(cfg, action) {
	const harness = createHarness(cfg);
	const api = loadMenuArtifact(harness.eda, artifact);
	await api[action]();
	return harness;
}

// 1) 真实 checkProject：双板 + 80ms 切板延迟，必须等待就绪并回读 UUID 后再 getAll。
{
	const harness = await runMenu({
		boards: [BOARD_1, BOARD_2],
		currentPcb: 'pcb1',
		boardComponents: { pcb1: [CLEAN_R2], pcb2: [BOARD2_MISSING_DES] },
		switchDelayMs: 80,
	}, 'checkProject');
	const envelope = readHandoff(harness.store);
	const report = envelope?.report;
	const callTrail = harness.calls.map(c => `${c.op}${c.uuid ? `:${c.uuid}` : ''}`);
	const expectedTrail = [
		'open:pcb1',
		'wait:pcb1',
		'getAll:pcb1',
		'open:pcb2',
		'wait:pcb2',
		'getAll:pcb2',
		'open:pcb1',
	];
	check('FIX-21 checkProject 双板 80ms：open→wait→回读→getAll 顺序', JSON.stringify(callTrail) === JSON.stringify(expectedTrail), callTrail);
	check('FIX-21 waitForDocumentReady 收到显式超时参数', harness.calls.filter(c => c.op === 'wait').every(c => typeof c.timeoutMs === 'number' && c.timeoutMs > 0), harness.calls.filter(c => c.op === 'wait'));
	check('FIX-21 双板均覆盖且组件来自各自板（1+1）', report?.readState.boardsCovered.join(',') === 'Board1,Board2'
	&& report?.readState.boardsFailed.length === 0
	&& report?.coverage.componentCount === 2
	&& report?.components.map(c => c.primitiveId).sort().join(',') === 'r2id,r3id'
	&& report?.coverage.scope.includes('2/2'),	{ covered: report?.readState.boardsCovered, failed: report?.readState.boardsFailed, components: report?.components.map(c => c.primitiveId), scope: report?.coverage.scope });
	const e002 = report?.findings.filter(f => f.ruleId === 'E002' && f.severity === 'error') ?? [];
	check('FIX-21 Board2 缺失位号 error 保留且归属 Board2/pcb2', e002.length === 1 && e002[0].board === 'Board2' && e002[0].pcbUuid === 'pcb2' && e002[0].primitiveId === 'r3id', e002);
	check('FIX-21 双板真实错误→failed 非通过', report?.summary.error === 1 && report?.summary.passed === false && report?.summary.conclusion === 'failed' && report?.summary.complete === true, report?.summary);
	check('菜单调用结果经一次性交接给 iframe', envelope?.schema === 'eprj3-doctor.panel-handoff/v1' && envelope?.mode === 'project' && harness.store.get(MODE_KEY) === 'project' && harness.iframeCalls.length === 1, { schema: envelope?.schema, mode: envelope?.mode, iframeCalls: harness.iframeCalls.length });
}

// 2) 部分板就绪超时：不得把超时板当 0 错误，明确 INCONCLUSIVE。
{
	const harness = await runMenu({
		boards: [BOARD_1, BOARD_2],
		currentPcb: 'pcb1',
		boardComponents: { pcb1: [CLEAN_R2], pcb2: [BOARD2_MISSING_DES] },
		waitFailUuids: ['pcb2'],
	}, 'checkProject');
	const report = readHandoff(harness.store)?.report;
	const getAll = harness.calls.filter(c => c.op === 'getAll');
	check('FIX-21 部分超时：仍保留 Board1/错误0/警告0/待核实0', report?.readState.boardsCovered.join(',') === 'Board1'
	&& report?.readState.boardsFailed.length === 1
	&& report.readState.boardsFailed[0].includes('Board2')
	&& report.readState.boardsFailed[0].includes('超时')
	&& report.summary.error === 0 && report.summary.warning === 0 && report.summary.info === 0,	{ readState: report?.readState, summary: report?.summary });
	check('FIX-21 部分超时：passed=false / conclusion=inconclusive / complete=false', report?.summary.passed === false && report?.summary.conclusion === 'inconclusive' && report?.summary.complete === false, report?.summary);
	check('FIX-21 超时板不调用 getAll（不冒领上一板数据）', getAll.length === 1 && getAll[0].uuid === 'pcb1', getAll);
	const toast = harness.toasts.at(-1);
	check('FIX-21 部分超时：toast 明示未完整检查/INCONCLUSIVE 且非成功', toast?.type === 'warn' && toast.message.includes('未完整检查') && toast.message.includes('INCONCLUSIVE'), toast);
}

// 3) 全部板超时：读取失败 fail-closed，不产生绿色通过。
{
	const harness = await runMenu({
		boards: [BOARD_2],
		currentPcb: 'pcb1',
		boardComponents: { pcb1: [CLEAN_R2], pcb2: [] },
		waitFailUuids: ['pcb2'],
	}, 'checkProject');
	const report = readHandoff(harness.store)?.report;
	const getAll = harness.calls.filter(c => c.op === 'getAll');
	check('FIX-21 全部超时：readFailed=true / passed=false / inconclusive / 0 板覆盖', report?.summary.readFailed === true
	&& report.summary.passed === false
	&& report.summary.conclusion === 'inconclusive'
	&& report.readState.boardsCovered.length === 0
	&& report.readState.boardsFailed.length === 1
	&& getAll.length === 0,	{ summary: report?.summary, readState: report?.readState, getAll });
	const toast = harness.toasts.at(-1);
	check('FIX-21 全部超时：toast error 含读取失败/INCONCLUSIVE', toast?.type === 'error' && toast.message.includes('INCONCLUSIVE') && toast.message.includes('读取失败'), toast);
}

// 4) 选中缺 supplierId：菜单构建 warning，报告经交接原样供 iframe 使用。
{
	const harness = await runMenu({
		currentPcb: 'pcb1',
		boardComponents: { pcb1: [R1_SUPPLIER_MISSING] },
		selected: ['r1id'],
	}, 'reviewSelected');
	const envelope = readHandoff(harness.store);
	const report = envelope?.report;
	const warning = report?.findings.find(f => f.ruleId === 'MATERIAL' && f.ruleKey === 'procurement_identity_incomplete');
	check('FIX-20 缺 supplierId：至少 warning 且含缺失字段证据', warning?.severity === 'warning'
	&& warning.evidence.missing_fields.includes('供应商编号')
	&& warning.designator === 'R1'
	&& report.findings.filter(f => f.severity === 'warning').length === report.summary.warning
	&& report.summary.warning >= 1,	{ warning, summary: report?.summary });
	check('FIX-20 缺 supplierId：零 error 也不得 passed/绿色通过', report?.summary.error === 0 && report?.summary.passed === false && report?.summary.conclusion === 'inconclusive', report?.summary);
	const toast = harness.toasts.at(-1);
	check('FIX-20 缺 supplierId：toast 非 success 且标 INCONCLUSIVE', toast?.type === 'warn' && toast.message.includes('INCONCLUSIVE'), toast);
	check('FIX-20 菜单审查选中产出 same handoff 供 iframe', envelope?.mode === 'selected' && envelope?.report === report && harness.iframeCalls.length === 1, { mode: envelope?.mode, iframeCalls: harness.iframeCalls.length });
}

// 5) 选中缺 manufacturerId：同样 warning，不能静默通过。
{
	const harness = await runMenu({
		currentPcb: 'pcb1',
		boardComponents: { pcb1: [R1_MFR_MISSING] },
		selected: ['r1id'],
	}, 'reviewSelected');
	const report = readHandoff(harness.store)?.report;
	const warning = report?.findings.find(f => f.ruleKey === 'procurement_identity_incomplete');
	check('FIX-20 缺 manufacturerId：warning + 缺失字段', warning?.severity === 'warning' && warning.evidence.missing_fields.join(',') === '制造商型号' && report.summary.warning === 1 && report.summary.passed === false, { warning, summary: report?.summary });
}

// 6) 零选中：阻止检查，不 getAll、不打开 iframe、不留下报告/通过徽标。
{
	const harness = await runMenu({
		currentPcb: 'pcb1',
		boardComponents: { pcb1: [CLEAN_R2] },
		selected: [],
	}, 'reviewSelected');
	const getAll = harness.calls.filter(c => c.op === 'getAll');
	check('FIX-20 零选中：阻止 getAll 与报告/iframe', getAll.length === 0 && harness.iframeCalls.length === 0 && !harness.store.has(HANDOFF_KEY) && readHandoff(harness.store) === null, { getAll, iframeCalls: harness.iframeCalls.length, handoff: readHandoff(harness.store) });
	check('FIX-20 零选中：明确提示未检查', harness.dialogs.length === 1 && harness.dialogs[0].message.includes('未检查') && harness.dialogs[0].message.includes('选择一个或多个器件'), harness.dialogs);
	check('FIX-20 零选中：无成功 toast', harness.toasts.length === 0, harness.toasts);
}

// 7) 选中非器件图元：零匹配同样阻止，不拿空数组冒充通过。
{
	const harness = await runMenu({
		currentPcb: 'pcb1',
		boardComponents: { pcb1: [CLEAN_R2] },
		selected: ['track-not-a-component'],
	}, 'reviewSelected');
	const getAll = harness.calls.filter(c => c.op === 'getAll');
	check('FIX-20 零匹配：读取后仍阻止报告/iframe', getAll.length === 1 && harness.iframeCalls.length === 0 && readHandoff(harness.store) === null, { getAll, iframeCalls: harness.iframeCalls.length });
	check('FIX-20 零匹配：提示没有可检查器件', harness.dialogs.length === 1 && harness.dialogs[0].message.includes('没有可检查'), harness.dialogs);
}

// 8) 完整身份且物料匹配：正常通过（防一刀切把正常结果全部标为不通过）。
{
	const harness = await runMenu({
		currentPcb: 'pcb1',
		boardComponents: { pcb1: [CLEAN_R2] },
		selected: ['r2id'],
	}, 'reviewSelected');
	const report = readHandoff(harness.store)?.report;
	check('FIX-20 完整身份正常：0 findings / passed=true / conclusion=passed', report?.findings.length === 0
	&& report.summary.error === 0 && report.summary.warning === 0 && report.summary.info === 0
	&& report.summary.passed === true && report.summary.conclusion === 'passed'
	&& report.summary.complete === true && report.summary.checked === true,	{ summary: report?.summary, findings: report?.findings });
	const toast = harness.toasts.at(-1);
	check('FIX-20 完整身份正常：成功 toast 明确通过', toast?.type === 'success' && toast.message.includes('通过'), toast);
}

// 9) 当前 PCB 完整正常同样通过；物料模式缺供应商仍 warning。
{
	const harness = await runMenu({
		currentPcb: 'pcb1',
		boardComponents: { pcb1: [CLEAN_R2] },
	}, 'checkCurrentPcb');
	const report = readHandoff(harness.store)?.report;
	check('FIX-20 当前 PCB 完整正常：四规则运行 + passed', report?.summary.passed === true
	&& report.summary.conclusion === 'passed'
	&& report.coverage.rulesRun.length === 4
	&& report.findings.length === 0,	{ summary: report?.summary, rulesRun: report?.coverage.rulesRun });
}
{
	const harness = await runMenu({
		currentPcb: 'pcb1',
		boardComponents: { pcb1: [CLEAN_R2, R1_SUPPLIER_MISSING] },
	}, 'checkMaterials');
	const report = readHandoff(harness.store)?.report;
	check('FIX-20 物料模式缺身份：warning + inconclusive，不因合法器件拉高通过', report?.summary.warning === 1
	&& report.summary.passed === false
	&& report.summary.conclusion === 'inconclusive'
	&& report.coverage.rulesRun.join(',') === 'MATERIAL',	{ summary: report?.summary, findings: report?.findings });
}

const passed = results.filter(r => r.pass).length;
const total = results.length;
const evidence = {
	schema: 'eprj3-doctor.extension-fix-regression/v1',
	artifact: path.relative(ROOT, artifact).replaceAll('\\', '/'),
	artifactSha256,
	generatedAt: new Date().toISOString(),
	timeoutConstantMs: NODE_TEST_TIMEOUT_MS,
	total,
	passed,
	allPass: passed === total,
	results,
};
const evidenceDir = path.join(ROOT, 'tests', 'build', 'evidence');
fs.mkdirSync(evidenceDir, { recursive: true });
const evidencePath = path.join(evidenceDir, process.env.EPRJ3_EVIDENCE_NAME || 'fix-menu-regression.json');
fs.writeFileSync(evidencePath, JSON.stringify(evidence, null, 2));
console.log(`[fix-menu] artifact=${evidence.artifact} sha256=${artifactSha256.slice(0, 12)} total=${total} passed=${passed}`);
for (const r of results) {
	if (!r.pass)
		console.log('FAIL:', r.name, JSON.stringify(r.detail));
}
process.exit(passed === total ? 0 : 1);
