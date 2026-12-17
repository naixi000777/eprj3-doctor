/**
 * TS/Python 双端一致性对照 —— TypeScript 端入口。
 *
 * 只 import doctor 判定模块（electrical / materials），不涉及 extension.json。
 * 对 tests/cases.json 的同一组用例输出 JSON 判定，供 compare.py 与 Python 端逐用例对照。
 *
 * 由 esbuild bundle 为 node 可运行的 CJS：
 *   node node_modules/esbuild/bin/esbuild tests/consistency_ts.ts \
 *     --bundle --platform=node --format=cjs --outfile=tests/build/consistency_ts.cjs
 *   node tests/build/consistency_ts.cjs
 */
import cases from './cases.json';
import { compareElectrical, normStatus, simpleStatus } from '../src/doctor/electrical';
import { evaluateMaterialSpec } from '../src/doctor/materials';

interface Case {
	id: string;
	kind: 'material' | 'compare' | 'norm' | 'simple';
	supplier?: string | null;
	manufacturer?: string | null;
	design?: string | null;
	a?: string | null;
	b?: string | null;
	context?: string;
	relTol?: number;
}

function run(c: Case): Record<string, unknown> {
	const base = { id: c.id, kind: c.kind };
	if (c.kind === 'material') {
		const v = evaluateMaterialSpec(c.supplier, c.manufacturer, c.design);
		return {
			...base,
			overall: v.overall,
			reason: v.reason,
			correspondence: v.correspondence,
			valueMatch: v.valueMatch,
			compareStatus: (v as { compareStatus?: string | null }).compareStatus ?? null,
		};
	}
	if (c.kind === 'compare') {
		return { ...base, status: compareElectrical(c.a, c.b, c.context, c.relTol) };
	}
	if (c.kind === 'norm') {
		const r = normStatus(c.a, c.b, c.context);
		return { ...base, status: r.status, compare: r.compare ?? null };
	}
	// simple
	return { ...base, status: simpleStatus(c.a, c.b) };
}

const results = (cases as Case[]).map(run);
process.stdout.write(JSON.stringify({ side: 'ts', count: results.length, cases: results }, null, 2) + '\n');