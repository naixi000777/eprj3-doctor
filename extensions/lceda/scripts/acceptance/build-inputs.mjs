// 从真实 API 证据(raw/*.api.json)构造逻辑级检查输入 JSON。
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
const base = fileURLToPath(new URL('../..', import.meta.url));
const raw = `${base}/docs/evidence/acceptance/raw`;
const inp = `${base}/tests/build/acceptance-inputs`;
mkdirSync(inp, { recursive: true });
const rd = f => JSON.parse(readFileSync(`${raw}/${f}`, 'utf8').replace(/^﻿/, ''));
const V = f => rd(f).value;
const board = (name, components) => ({ name, components });
const inputs = {};

const v01 = V('01-good-board.api.json');
inputs['01-good-board'] = {
	meta: { test: '01', title: '正常PCB good-board → 0 error', method: 'CLI headless 真实 pcb_PrimitiveComponent.getAll 快照 → runChecks+materialFinding', session: 'c3e4a752-643c-46ce-b990-9ec117e08762', projectPath: 'tmp-eprj3-ext/projects/good-board/eprj3-example.eprj3' },
	ctx: v01.ctx, boards: [board(v01.ctx.board?.name || 'Board1', v01.components)], apiEvidence: v01,
	sourceRefs: ['src/doctor/checks.ts:33-98', 'src/index.ts:66-82'],
	assertions: [
		{ name: 'error==0', path: 'summary.error', op: 'eq', expected: 0 },
		{ name: 'E002==0', path: 'findings[ruleId=E002].length', op: 'eq', expected: 0 },
		{ name: 'E003==0', path: 'findings[ruleId=E003].length', op: 'eq', expected: 0 },
		{ name: 'W002==0', path: 'findings[ruleId=W002].length', op: 'eq', expected: 0 },
		{ name: 'MATERIAL_error==0', path: 'findings[ruleId=MATERIAL&&severity=error].length', op: 'eq', expected: 0 },
		{ name: 'componentCount==12', path: 'coverage.componentCount', op: 'eq', expected: 12 },
		{ name: 'info>=1(物料待核实)', path: 'summary.info', op: 'gte', expected: 1 },
	],
};

const v02 = V('02-flagship-api.api.json');
inputs['02-flagship-api'] = {
	meta: { test: '02', title: '已知问题PCB flagship-api → R1 MATERIAL error', method: 'CLI headless 真实 getAll 快照 → runChecks+materialFinding', session: '0f060cc9-ad7c-466d-b091-9272ededf194', projectPath: 'tmp-eprj3-ext/projects/flagship-api/eprj3-example.eprj3' },
	ctx: v02.ctx, boards: [board('Board1', v02.components)], apiEvidence: v02,
	sourceRefs: ['src/doctor/checks.ts:106-145', 'src/doctor/materials.ts:88-140'],
	assertions: [
		{ name: 'error==1', path: 'summary.error', op: 'eq', expected: 1 },
		{ name: 'R1_MATERIAL_error==1', path: 'findings[ruleId=MATERIAL&&severity=error&&designator=R1].length', op: 'eq', expected: 1 },
		{ name: 'R1_reason==supplier_manufacturer_mismatch', path: 'findings[ruleId=MATERIAL&&designator=R1].0.evidence.reason', op: 'eq', expected: 'supplier_manufacturer_mismatch' },
		{ name: 'E002==0', path: 'findings[ruleId=E002].length', op: 'eq', expected: 0 },
		{ name: 'W002==0', path: 'findings[ruleId=W002].length', op: 'eq', expected: 0 },
		{ name: 'componentCount==12', path: 'coverage.componentCount', op: 'eq', expected: 12 },
	],
};

const v03 = V('03c-sch-deep.api.json');
inputs['03-schematic-only'] = {
	meta: { test: '03', title: '纯原理图激活 → 提示需激活PCB（不崩溃）', method: 'CLI 真实激活原理图图页 P1(documentType=1) → 守卫判定', session: 'edb3d2f6-2dcf-4ad9-8798-5333da576cab', projectPath: 'tmp-eprj3-ext/projects/sch-pcb-mismatch/eprj3-example.eprj3' },
	mode: 'guard-pcb',
	ctx: { project: { uuid: v03.project.uuid, friendlyName: v03.project.friendlyName, name: '' }, board: null, doc: { type: v03.activeDoc.documentType, uuid: v03.activeDoc.uuid, tabId: v03.activeDoc.tabId }, boards: [] },
	boards: [], apiEvidence: { schDeep: v03, schActive: V('03-sch-active.api.json'), schPages: V('03b-sch-pages.api.json') },
	sourceRefs: ['src/panel-entry.ts:51-55', 'src/index.ts:36-42'],
	assertions: [
		{ name: 'guard_triggered', path: 'guard.triggered', op: 'eq', expected: true },
		{ name: 'panelMessage', path: 'guard.panelMessage', op: 'eq', expected: '请先在编辑器中打开并激活一个 PCB 文档。' },
		{ name: 'report_null', path: 'report', op: 'eq', expected: null },
	],
};

const v04 = V('04-multiboard.api.json');
inputs['04-multiboard'] = {
	meta: { test: '04', title: '多Board 跨板同名 R1 不误报重复', method: 'CLI 逐板真实 getAll（板级隔离）→ runChecks', session: 'e0677be8-b80c-417b-8ca9-e55e7541a380', projectPath: 'tmp-eprj3-ext/projects/multiboard-scope/eprj3-example.eprj3' },
	ctx: v04.ctx, boards: v04.boards.map(b => board(b.name, b.components)), apiEvidence: v04,
	sourceRefs: ['src/doctor/checks.ts:50-71', 'src/index.ts:98-121'],
	assertions: [
		{ name: 'E002==0(跨板同名不误报)', path: 'findings[ruleId=E002].length', op: 'eq', expected: 0 },
		{ name: 'error==0', path: 'summary.error', op: 'eq', expected: 0 },
		{ name: 'componentCount==24', path: 'coverage.componentCount', op: 'eq', expected: 24 },
		{ name: 'boards==2', path: 'perBoard.length', op: 'eq', expected: 2 },
	],
};

const v04c = V('04c-dup-refdes-mutated.api.json');
inputs['04b-same-board-dup'] = {
	meta: { test: '04b', title: '同板重复位号才报 E002（真实 modify R2→R1）', method: 'CLI 真实 pcb_PrimitiveComponent.modify 制造同板 R1×2 → getAll → runChecks（自恢复）', session: '7ba91d13-c495-4416-a950-710664074402', projectPath: 'tmp-eprj3-ext/projects/dup-refdes/eprj3-example.eprj3', inputMutation: 'R2(id c42686f7d377f1cc) designator→R1，测试后恢复 R2' },
	ctx: { project: { uuid: '3d26b06bec2de077c5af784437aabc9328825268bbbc06e3c343c42ebb2adf81', friendlyName: 'eprj3-example', name: '' }, board: { name: 'Board1', pcbUuid: '31fcc6617aca97ff', schUuid: 'e29c1d7709c34a2e' }, doc: { type: 3, uuid: '31fcc6617aca97ff', tabId: '' }, boards: [] },
	boards: [board('Board1', v04c.mutated)], apiEvidence: v04c,
	sourceRefs: ['src/doctor/checks.ts:50-71'],
	assertions: [
		{ name: 'E002_error==2(同板重复)', path: 'findings[ruleId=E002&&severity=error].length', op: 'eq', expected: 2 },
		{ name: 'dup_designator==R1', path: 'findings[ruleId=E002].0.designator', op: 'eq', expected: 'R1' },
		{ name: 'restoredOk', path: 'apiEvidence.restoredOk', op: 'eq', expected: true },
	],
};

const v05c = V('05c-missing-designator.api.json');
inputs['05-missing-designator'] = {
	meta: { test: '05', title: '未标注器件 → E002 缺失位号 error', method: 'CLI 真实 modify designator→"" 制造缺位号 → getAll → runChecks（自恢复）；并记录 client-native-minimal fixture PCB getAll=0', session: '7ba91d13-c495-4416-a950-710664074402', projectPath: 'tmp-eprj3-ext/projects/dup-refdes/eprj3-example.eprj3', inputMutation: 'R3(id 1027f2d2d08df65f) designator→""，测试后恢复 R3' },
	ctx: { project: { uuid: '3d26b06bec2de077c5af784437aabc9328825268bbbc06e3c343c42ebb2adf81', friendlyName: 'eprj3-example', name: '' }, board: { name: 'Board1', pcbUuid: '31fcc6617aca97ff', schUuid: 'e29c1d7709c34a2e' }, doc: { type: 3, uuid: '31fcc6617aca97ff', tabId: '' }, boards: [] },
	boards: [board('Board1', v05c.mutated)],
	apiEvidence: { mutation: v05c, fixturePcb: V('05-client-native-minimal.api.json'), fixturePcbRetry: V('05b-client-native-minimal-retry.api.json') },
	sourceRefs: ['src/doctor/checks.ts:36-48'],
	assertions: [
		{ name: 'E002_error==1', path: 'findings[ruleId=E002&&severity=error].length', op: 'eq', expected: 1 },
		{ name: 'msg_contains_位号缺失', path: 'findings[ruleId=E002].0.message', op: 'contains', expected: '位号缺失' },
		{ name: 'restoredOk', path: 'apiEvidence.mutation.restoredOk', op: 'eq', expected: true },
		{ name: 'fixturePcb_componentCount==0', path: 'apiEvidence.fixturePcb.componentCount', op: 'eq', expected: 0 },
	],
};

const v06 = V('06-missing-supplier.api.json');
const bomOff = v06.mutated.map(c => c.primitiveId === 'afaebda3f1ead7bc' ? { ...c, addIntoBom: false } : c);
inputs['06-missing-supplier'] = {
	meta: { test: '06', title: '物料编号缺失 → W002 warning（尊重 Add into BOM）', method: 'CLI 真实 modify supplierId→"" → getAll → runChecks（自恢复）；并对比 addIntoBom=false 不报', session: '7ba91d13-c495-4416-a950-710664074402', projectPath: 'tmp-eprj3-ext/projects/dup-refdes/eprj3-example.eprj3', inputMutation: 'R4(id afaebda3f1ead7bc) supplierId→""，测试后恢复 C2107912；bom-off 变体为逻辑级快照' },
	ctx: { project: { uuid: '3d26b06bec2de077c5af784437aabc9328825268bbbc06e3c343c42ebb2adf81', friendlyName: 'eprj3-example', name: '' }, board: { name: 'Board1', pcbUuid: '31fcc6617aca97ff', schUuid: 'e29c1d7709c34a2e' }, doc: { type: 3, uuid: '31fcc6617aca97ff', tabId: '' }, boards: [] },
	boards: [board('Board1-bom-on', v06.mutated), board('Board1-bom-off', bomOff)], apiEvidence: v06,
	sourceRefs: ['src/doctor/checks.ts:73-84'],
	assertions: [
		{ name: 'W002_warning==1(仅bom=true)', path: 'findings[ruleId=W002&&severity=warning].length', op: 'eq', expected: 1 },
		{ name: 'W002_designator==R4', path: 'findings[ruleId=W002].0.designator', op: 'eq', expected: 'R4' },
		{ name: 'restoredOk', path: 'apiEvidence.restoredOk', op: 'eq', expected: true },
	],
};

const r1 = v02.components.find(c => c.designator === 'R1');
inputs['07-material-r1'] = {
	meta: { test: '07', title: '采购身份不一致 R1 → MATERIAL fail（独立证据）', method: 'flagship-api R1 真实快照 → evaluateMaterialSpec+materialFinding', session: '0f060cc9-ad7c-466d-b091-9272ededf194', projectPath: 'tmp-eprj3-ext/projects/flagship-api/eprj3-example.eprj3' },
	ctx: v02.ctx, boards: [board('Board1', [r1])], apiEvidence: { r1Snapshot: r1, fullProject: v02.ctx.project },
	sourceRefs: ['src/doctor/materials.ts:88-140', 'src/doctor/checks.ts:106-145'],
	assertions: [
		{ name: 'MATERIAL_error==1', path: 'findings[ruleId=MATERIAL&&severity=error].length', op: 'eq', expected: 1 },
		{ name: 'reason', path: 'findings[ruleId=MATERIAL].0.evidence.reason', op: 'eq', expected: 'supplier_manufacturer_mismatch' },
		{ name: 'supplier_part==C23189', path: 'findings[ruleId=MATERIAL].0.evidence.supplier_part', op: 'eq', expected: 'C23189' },
		{ name: 'trusted_mfr==0603WAF5601T5E', path: 'findings[ruleId=MATERIAL].0.evidence.trusted_manufacturer_part', op: 'eq', expected: '0603WAF5601T5E' },
		{ name: 'design_value==10kΩ', path: 'findings[ruleId=MATERIAL].0.evidence.design_value', op: 'eq', expected: '10kΩ' },
		{ name: 'verdict_overall==fail', path: 'materialVerdicts[designator=R1].0.verdict.overall', op: 'eq', expected: 'fail' },
	],
};

inputs['08-bare-editor'] = {
	meta: { test: '08', title: '当前没有打开工程 → 优雅提示', method: 'CLI bare editor(open 无 --path) 真实 getCurrentProjectInfo=undefined → 守卫', session: 'a06259a2-49b1-4353-9364-f9a1e7a698cb', projectPath: '(bare editor)' },
	mode: 'guard-project',
	ctx: { project: null, board: null, doc: null, boards: [] }, boards: [], apiEvidence: V('08-bare.api.json'),
	sourceRefs: ['src/index.ts:88-91', 'src/doctor/collect.ts:12'],
	assertions: [
		{ name: 'guard_triggered', path: 'guard.triggered', op: 'eq', expected: true },
		{ name: 'dialogMessage', path: 'guard.dialogMessage', op: 'eq', expected: '当前没有打开工程。请先打开一个工程。' },
		{ name: 'report_null', path: 'report', op: 'eq', expected: null },
	],
};

inputs['12-empty-getall'] = {
	meta: { test: '12', title: '官方接口空值/失败 → runChecks 不崩溃', method: '逻辑级喂空数组 + CLI 无PCB会话真实 getAll(throw) 记录', session: '(logic + edb3d2f6/a06259a2)', projectPath: '(empty)' },
	mode: 'empty-check',
	ctx: { project: { uuid: 'empty-test', friendlyName: 'empty', name: '' }, board: null, doc: { type: 3, uuid: '', tabId: '' }, boards: [] },
	boards: [],
	apiEvidence: { schGetAll: V('03c-sch-deep.api.json').getAllWithSchActive, bareGetAll: V('08-bare.api.json').pcb_PrimitiveComponent_getAll },
	sourceRefs: ['src/doctor/collect.ts:68-71', 'src/doctor/checks.ts:33-98'],
	assertions: [
		{ name: 'no_crash_error==0', path: 'summary.error', op: 'eq', expected: 0 },
		{ name: 'componentCount==0', path: 'coverage.componentCount', op: 'eq', expected: 0 },
		{ name: 'findings==0', path: 'findings.length', op: 'eq', expected: 0 },
	],
};

for (const [name, data] of Object.entries(inputs)) {
	writeFileSync(`${inp}/${name}.input.json`, JSON.stringify(data, null, '\t'), 'utf8');
	console.log('wrote input', name);
}
console.log('total', Object.keys(inputs).length);