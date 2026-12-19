/** 离线 Doctor CLI JSON 报告解析器（纯函数，只读，不修改设计或伪造结论）。 */

export type ExternalReportKind = 'design_tests' | 'check';
export type ExternalItemStatus = 'PASS' | 'FAIL' | 'INCONCLUSIVE' | 'ERROR' | 'SKIP' | 'warning' | 'info';

export interface ExternalReportItem {
	id: string;
	title: string;
	status: ExternalItemStatus;
	ruleOrAssert?: string;
	designator?: string;
	netName?: string;
	xMm?: number;
	yMm?: number;
	message: string;
	detail?: string;
	suggestion?: string;
}

export interface ExternalReportView {
	kind: ExternalReportKind;
	kindLabel: string;
	overallStatus: 'PASS' | 'FAIL' | 'INCONCLUSIVE' | 'ERROR';
	summaryText: string;
	counts: { pass: number; fail: number; warn: number; info: number; total: number };
	items: ExternalReportItem[];
}

export type ExternalParseResult
	= | { ok: true; view: ExternalReportView }
		| { ok: false; error: string };

export function mmToMil(mm: number): number {
	return mm / 0.0254;
}

function finiteNum(v: unknown): number | undefined {
	return typeof v === 'number' && Number.isFinite(v) ? v : undefined;
}

function nonEmptyStr(v: unknown): string | undefined {
	if (typeof v !== 'string')
		return undefined;
	const s = v.trim();
	return s || undefined;
}

function compactValue(v: unknown): string | undefined {
	if (v === undefined || v === null)
		return undefined;
	if (typeof v === 'string')
		return v;
	if (typeof v === 'number' || typeof v === 'boolean')
		return String(v);
	try {
		const s = JSON.stringify(v);
		return s.length > 220 ? `${s.slice(0, 217)}...` : s;
	}
	catch {
		return undefined;
	}
}

function parseDesignTestsReport(obj: Record<string, unknown>): ExternalReportView {
	const rawResults = obj.results as unknown[];
	const items: ExternalReportItem[] = [];
	let pass = 0;
	let fail = 0;
	let warn = 0;
	let info = 0;

	for (const raw of rawResults) {
		if (!raw || typeof raw !== 'object')
			continue;
		const r = raw as Record<string, unknown>;
		const statusRaw = String(r.status ?? 'INCONCLUSIVE').toUpperCase();
		const status: ExternalItemStatus = (['PASS', 'FAIL', 'INCONCLUSIVE', 'ERROR', 'SKIP'].includes(statusRaw)
			? statusRaw
			: 'INCONCLUSIVE') as ExternalItemStatus;
		if (status === 'PASS')
			pass += 1;
		else if (status === 'FAIL' || status === 'ERROR')
			fail += 1;
		else if (status === 'INCONCLUSIVE')
			warn += 1;
		else
			info += 1;

		const targetObj = (r.target && typeof r.target === 'object') ? (r.target as Record<string, unknown>) : {};
		const targetStr = nonEmptyStr(r.target);
		const expectedObj = (r.expected && typeof r.expected === 'object') ? (r.expected as Record<string, unknown>) : {};
		const location = (r.location && typeof r.location === 'object') ? (r.location as Record<string, unknown>) : {};
		const actual = (r.actual && typeof r.actual === 'object') ? (r.actual as Record<string, unknown>) : {};

		const assertName = nonEmptyStr(r.assertion) ?? nonEmptyStr(r.assert);
		const nonDesignatorAsserts = new Set(['board_outline_unchanged', 'track_width_min', 'via_count_change', 'net_track_length_max', 'pad_distance_max']);
		const targetAsDesignator = (targetStr && targetStr !== '*' && !targetStr.includes(' ') && (!assertName || !nonDesignatorAsserts.has(assertName)))
			? targetStr
			: undefined;

		const designator = nonEmptyStr(targetObj.designator) ?? targetAsDesignator ?? nonEmptyStr(location.designator) ?? nonEmptyStr(actual.designator);
		const netName = nonEmptyStr(targetObj.net) ?? nonEmptyStr(location.net_name) ?? nonEmptyStr(location.net) ?? nonEmptyStr(expectedObj.net) ?? nonEmptyStr(r.net);
		const xMm = finiteNum(location.x_mm) ?? finiteNum(actual.x_mm);
		const yMm = finiteNum(location.y_mm) ?? finiteNum(actual.y_mm);

		const exp = compactValue(r.expected);
		const act = compactValue(r.actual);
		const reason = nonEmptyStr(r.reason);
		const detailParts: string[] = [];
		if (reason)
			detailParts.push(`原因: ${reason}`);
		if (exp !== undefined)
			detailParts.push(`期望: ${exp}`);
		if (act !== undefined)
			detailParts.push(`实际: ${act}`);

		const id = nonEmptyStr(r.id) ?? `T${items.length + 1}`;
		items.push({
			id,
			title: nonEmptyStr(r.name) ?? assertName ?? id,
			status,
			ruleOrAssert: assertName,
			designator,
			netName,
			xMm,
			yMm,
			message: nonEmptyStr(r.message) ?? nonEmptyStr(r.name) ?? reason ?? `${assertName ?? '断言'}：${status}`,
			detail: detailParts.length ? detailParts.join(' · ') : undefined,
			suggestion: nonEmptyStr(r.suggestion),
		});
	}

	const rawOverall = String(obj.overall_status ?? '').toUpperCase();
	const overallStatus: ExternalReportView['overallStatus'] = rawOverall === 'PASS'
		? 'PASS'
		: rawOverall === 'FAIL'
			? 'FAIL'
			: rawOverall === 'ERROR'
				? 'ERROR'
				: rawOverall === 'INCONCLUSIVE'
					? 'INCONCLUSIVE'
					: (fail > 0 ? 'FAIL' : (warn > 0 ? 'INCONCLUSIVE' : 'PASS'));

	return {
		kind: 'design_tests',
		kindLabel: '声明式验收 / 回归报告',
		overallStatus,
		summaryText: `共 ${items.length} 条 · PASS ${pass} / FAIL ${fail} / INCONCL. ${warn}`,
		counts: { pass, fail, warn, info, total: items.length },
		items,
	};
}

function parseCheckReport(obj: Record<string, unknown>): ExternalReportView {
	const rawFindings = obj.findings as unknown[];
	const summary = (obj.summary && typeof obj.summary === 'object') ? (obj.summary as Record<string, unknown>) : {};
	const items: ExternalReportItem[] = [];
	let fail = 0;
	let warn = 0;
	let info = 0;

	for (const raw of rawFindings) {
		if (!raw || typeof raw !== 'object')
			continue;
		const f = raw as Record<string, unknown>;
		const sevRaw = String(f.severity ?? 'info').toLowerCase();
		const status: ExternalItemStatus = sevRaw === 'error' ? 'FAIL' : (sevRaw === 'warning' ? 'warning' : 'info');
		if (status === 'FAIL')
			fail += 1;
		else if (status === 'warning')
			warn += 1;
		else
			info += 1;

		const loc = (f.location && typeof f.location === 'object') ? (f.location as Record<string, unknown>) : {};
		const extra = (f.extra && typeof f.extra === 'object') ? (f.extra as Record<string, unknown>) : {};
		const ruleId = nonEmptyStr(f.rule_id) ?? 'FINDING';
		const designator = nonEmptyStr(loc.designator);
		const netName = nonEmptyStr(loc.net_name);
		const xMm = finiteNum(loc.x_mm);
		const yMm = finiteNum(loc.y_mm);

		let detail: string | undefined;
		if (ruleId === 'E008' && Array.isArray(extra.components)) {
			const compSummaries = extra.components.map((c, idx) => {
				if (!c || typeof c !== 'object')
					return `#${idx + 1}`;
				const co = c as Record<string, unknown>;
				const pads = Array.isArray(co.pads)
					? co.pads.map((p) => {
							if (!p || typeof p !== 'object')
								return '?';
							const po = p as Record<string, unknown>;
							const des = nonEmptyStr(po.designator) ?? '?';
							const num = po.pad_num !== undefined && po.pad_num !== null ? String(po.pad_num) : '?';
							return `${des}:${num}`;
						})
					: [];
				return pads.length ? `分量${idx + 1}(${pads.join(', ')})` : `分量${idx + 1}(孤立铜)`;
			});
			detail = `断路 ${extra.components.length} 个连通分量：${compSummaries.join(' | ')}`;
		}
		else if (nonEmptyStr(loc.file)) {
			detail = `${loc.file}${loc.line !== undefined ? `:${loc.line}` : ''}`;
		}

		items.push({
			id: `${ruleId}-${items.length + 1}`,
			title: nonEmptyStr(f.rule_name) ?? ruleId,
			status,
			ruleOrAssert: ruleId,
			designator,
			netName,
			xMm,
			yMm,
			message: nonEmptyStr(f.message) ?? `${ruleId} finding`,
			detail,
			suggestion: nonEmptyStr(f.suggestion),
		});
	}

	const passedFlag = summary.passed === true;
	const overallStatus: ExternalReportView['overallStatus'] = (fail > 0)
		? 'FAIL'
		: (passedFlag ? 'PASS' : (warn > 0 ? 'INCONCLUSIVE' : 'PASS'));

	return {
		kind: 'check',
		kindLabel: '离线体检报告 (check)',
		overallStatus,
		summaryText: `共 ${items.length} 条 · 错误 ${fail} / 警告 ${warn} / 提示 ${info}`,
		counts: { pass: passedFlag && items.length === 0 ? 1 : 0, fail, warn, info, total: items.length },
		items,
	};
}

/** 严格解析 Python CLI 输出的 check / test / regression JSON 报告。 */
export function parseExternalDoctorReport(rawText: string): ExternalParseResult {
	let parsed: unknown;
	try {
		parsed = JSON.parse(rawText);
	}
	catch (e) {
		return { ok: false, error: `JSON 解析失败：${e instanceof Error ? e.message : String(e)}` };
	}
	if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed))
		return { ok: false, error: '报告根节点必须是 JSON 对象。' };

	const obj = parsed as Record<string, unknown>;
	if (Array.isArray(obj.results) && ('overall_status' in obj || 'counts' in obj))
		return { ok: true, view: parseDesignTestsReport(obj) };

	if (Array.isArray(obj.findings) && obj.summary && typeof obj.summary === 'object')
		return { ok: true, view: parseCheckReport(obj) };

	return { ok: false, error: '未识别的报告格式：需要包含 results + overall_status/counts（test/regression）或 findings + summary（check）。' };
}
