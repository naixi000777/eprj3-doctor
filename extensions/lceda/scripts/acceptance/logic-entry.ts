/**
 * 验收测试逻辑级入口（node 侧，esbuild bundle 为 CJS）。
 * 直接复用 src/doctor 的 runChecks / materialFinding / evaluateMaterialSpec / buildReport，
 * 对真实 API 采集的器件快照数组运行检查，输出 findings 与断言判定。
 *
 * 用法: node acceptance-logic.cjs <input.json> <output.json>
 * input: {
 *   meta: { test, title, method, session?, projectPath?, inputMutation? },
 *   mode?: 'check' | 'guard-pcb' | 'guard-project' | 'empty-check',
 *   ctx: ProjectContext,                      // 真实 API 采集（collectProjectContext 同构）
 *   boards: [{ name, components: ComponentSnapshot[] }],
 *   apiEvidence?: unknown,                    // 原始 CLI invoke 输出等，原样透传存档
 *   assertions?: [{ name, path, op, expected }],
 *   sourceRefs?: string[],
 * }
 * op: eq | neq | gte | lte | includes | excludes
 * path: report 内点路径；支持 findings[ruleId=E002&&severity=error].length 过滤语法。
 */
import { readFileSync, writeFileSync } from 'node:fs';
import { runChecks, materialFinding, buildReport, RULES_RUN, RULES_NOT_RUN } from '../../src/doctor/checks';
import { evaluateMaterialSpec, SNAPSHOT_SHA256 } from '../../src/doctor/materials';
import type { ComponentSnapshot, Finding, MaterialVerdict } from '../../src/doctor/types';
import type { ProjectContext } from '../../src/doctor/collect';

interface BoardInput { name: string; components: ComponentSnapshot[] }
interface Assertion { name: string; path: string; op: 'eq' | 'neq' | 'gte' | 'lte' | 'includes' | 'excludes' | 'contains'; expected: unknown }
interface Input {
	meta: Record<string, unknown>;
	mode?: 'check' | 'guard-pcb' | 'guard-project' | 'empty-check';
	ctx: ProjectContext;
	boards: BoardInput[];
	apiEvidence?: unknown;
	assertions?: Assertion[];
	sourceRefs?: string[];
}

/** 与 src/index.ts materialFindings 同语义：缺 C 号归 W002，跳过物料判定。 */
function materialFindings(components: ComponentSnapshot[], boardName: string): Finding[] {
	const out: Finding[] = [];
	for (const c of components) {
		if (!c.supplierId) continue;
		const f = materialFinding(c, evaluateMaterialSpec(c.supplierId, c.manufacturerId, c.value), boardName);
		if (f) out.push(f);
	}
	return out;
}

function resolvePath(root: unknown, path: string): unknown {
	// 通用路径：a.b[cond&&cond].0.c.length ；过滤值不含 '.'。
	let cur: unknown = root;
	for (const seg of path.split('.')) {
		if (cur === null || cur === undefined) return undefined;
		const m = seg.match(/^([A-Za-z0-9_]+)\[(.+)\]$/);
		if (m) {
			const arr = (cur as Record<string, unknown>)[m[1]];
			if (!Array.isArray(arr)) return undefined;
			const conds = m[2].split('&&').map(s => s.split('='));
			cur = arr.filter(x => conds.every(([k, v]) => String((x as Record<string, unknown>)[k]) === v));
		}
		else if (/^\d+$/.test(seg)) {
			cur = (cur as unknown[])[Number(seg)];
		}
		else {
			cur = (cur as Record<string, unknown>)[seg];
		}
	}
	return cur;
}

function main(): void {
	const [, , inFile, outFile] = process.argv;
	if (!inFile || !outFile) throw new Error('usage: node acceptance-logic.cjs <input.json> <output.json>');
	const input = JSON.parse(readFileSync(inFile, 'utf8')) as Input;
	const mode = input.mode ?? 'check';
	const out: Record<string, unknown> = {
		meta: { ...input.meta, harness: 'scripts/acceptance/logic-entry.ts (esbuild bundle of src/doctor/checks+materials+electrical)', ranAt: new Date().toISOString() },
		apiEvidence: input.apiEvidence ?? null,
		sourceRefs: input.sourceRefs ?? [],
	};

	// 守卫路径：与 src/panel-entry.ts runCheckInner / src/index.ts requirePcb|checkProject 逐字同条件
	if (mode === 'guard-pcb') {
		const triggered = !input.ctx.project || input.ctx.doc?.type !== 3;
		out.guard = {
			condition: '!ctx.project || ctx.doc?.type !== 3',
			ctxProject: input.ctx.project, ctxDocType: input.ctx.doc?.type ?? null,
			triggered,
			panelMessage: triggered ? '请先在编辑器中打开并激活一个 PCB 文档。' : null,
			menuDialogMessage: triggered ? '请先打开并激活一个 PCB 文档，再运行检查。' : null,
			sourceRefs: ['src/panel-entry.ts:51-55', 'src/index.ts:36-42'],
		};
		out.report = null;
	}
	else if (mode === 'guard-project') {
		const triggered = !input.ctx.project;
		out.guard = {
			condition: '!ctx.project',
			ctxProject: input.ctx.project,
			triggered,
			dialogMessage: triggered ? '当前没有打开工程。请先打开一个工程。' : null,
			sourceRefs: ['src/index.ts:88-91'],
		};
		out.report = null;
	}
	else {
		const boards = mode === 'empty-check' ? [{ name: '(empty)', components: [] as ComponentSnapshot[] }] : input.boards;
		const all: ComponentSnapshot[] = [];
		const findings: Finding[] = [];
		const perBoard: unknown[] = [];
		const materialVerdicts: { board: string; designator: string; supplierId: string; verdict: MaterialVerdict }[] = [];
		for (const b of boards) {
			const comps = b.components ?? [];
			const rf = runChecks(comps, b.name);
			const mf = materialFindings(comps, b.name);
			findings.push(...rf, ...mf);
			all.push(...comps);
			for (const c of comps) {
				if (!c.supplierId) continue;
				materialVerdicts.push({ board: b.name, designator: c.designator, supplierId: c.supplierId, verdict: evaluateMaterialSpec(c.supplierId, c.manufacturerId, c.value) });
			}
			perBoard.push({
				board: b.name, componentCount: comps.length,
				ruleFindings: rf.length, materialFindings: mf.length,
				byRule: rf.reduce<Record<string, number>>((acc, f) => { acc[f.ruleId] = (acc[f.ruleId] ?? 0) + 1; return acc; }, {}),
				findings: [...rf, ...mf],
			});
		}
		const scope = boards.length === 1 ? `当前激活 PCB（${boards[0].name}）` : `工程（${boards.length} 板）`;
		const report = buildReport(input.ctx, all, findings, scope, [
			'只读检查，未修改工程。',
			'物料权威判定仅覆盖 RC3 冻结快照内器件；其余待核实。',
		], '0.2.3');
		out.report = report;
		out.perBoard = perBoard;
		out.materialVerdicts = materialVerdicts;
		out.snapshotSha256 = SNAPSHOT_SHA256;
		out.rulesRun = RULES_RUN;
		out.rulesNotRun = RULES_NOT_RUN;
	}

	const root = out.report
		? { ...(out.report as Record<string, unknown>), materialVerdicts: out.materialVerdicts, perBoard: out.perBoard, guard: out.guard, snapshotSha256: out.snapshotSha256, apiEvidence: out.apiEvidence }
		: out;
	const assertions = (input.assertions ?? []).map(a => {
		const actual = resolvePath(root, a.path);
		let pass = false;
		switch (a.op) {
			case 'eq': pass = JSON.stringify(actual) === JSON.stringify(a.expected); break;
			case 'neq': pass = JSON.stringify(actual) !== JSON.stringify(a.expected); break;
			case 'gte': pass = Number(actual) >= Number(a.expected); break;
			case 'lte': pass = Number(actual) <= Number(a.expected); break;
			case 'includes': pass = Array.isArray(actual) && actual.some(x => JSON.stringify(x) === JSON.stringify(a.expected)); break;
			case 'excludes': pass = Array.isArray(actual) && !actual.some(x => JSON.stringify(x) === JSON.stringify(a.expected)); break;
			case 'contains': pass = String(actual ?? '').includes(String(a.expected)); break;
		}
		return { ...a, actual, pass };
	});
	out.assertions = assertions;
	out.verdict = assertions.length === 0 ? 'NOT_TESTED' : assertions.every(a => a.pass) ? 'PASS' : 'FAIL';
	writeFileSync(outFile, JSON.stringify(out, null, '\t'), 'utf8');
	console.log(JSON.stringify({ verdict: out.verdict, assertions: assertions.map(a => ({ name: a.name, pass: a.pass, actual: a.actual })) }));
}

main();