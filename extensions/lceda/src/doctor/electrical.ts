/**
 * 电气值归一化与比较 —— 移植自 RC3 electrical_value.py 的判定语义。
 *
 * 纪律（与 RC3 一致）：
 * - 同量纲默认精确相等（无统一绝对容差）；relTol 为显式用户相对容差。
 * - 两侧均物理量纲且不同 → dimension_mismatch（FAIL 级）。
 * - 一侧无单位另一侧有单位：数值不同 → not_equal；数值相同但量纲未证实 → inconclusive（不武断 PASS）。
 * - 不根据位号首字母推断器件类型。
 * - NaN/Infinity/非法 → invalid。
 * - 量纲后缀 F/H/R 大小写敏感（与 RC3 re.search(r"F$"/"H$"/"R$") 一致）；
 *   上下文 contextCategory 取量纲名 resistance/capacitance/inductance（与 RC3 _apply_context 一致）。
 *
 * 注：当前 Python 核心用 Decimal 精确相等；此处用 JS number（双精度）。
 * 对快照内阻值（5.1k/5.6k/10k 等）与常见标称值，两者判定一致；
 * v0.3.3 起接受 henries 并忽略内部空白；双端一致性由 tests/compare.py 对照，
 * 当前公开证据见 docs/evidence-v0.3.2/consistency-current-core.md（v0.3.3 将重跑更新）。
 */

export type Dimension = 'resistance' | 'capacitance' | 'inductance' | 'dimensionless';

export interface ParsedValue {
	status: 'ok' | 'invalid';
	value: number;
	dimension: Dimension;
}

export type CompareStatus = 'equal' | 'not_equal' | 'dimension_mismatch' | 'inconclusive' | 'invalid';

const MULTIPLIERS: Record<string, number> = {
	R: 1,
	k: 1e3,
	K: 1e3,
	M: 1e6,
	G: 1e9,
	m: 1e-3,
	u: 1e-6,
	n: 1e-9,
	p: 1e-12,
	f: 1e-15,
};

const PHYSICAL_DIMS: ReadonlySet<string> = new Set(['resistance', 'capacitance', 'inductance']);

/** 解析电气值字符串。contextCategory 仅在无单位时用于解析量纲（取量纲名，与 RC3 一致）。 */
export function parseElectrical(raw: string | null | undefined, contextCategory?: string): ParsedValue {
	const invalid: ParsedValue = { status: 'invalid', value: NaN, dimension: 'dimensionless' };
	if (raw === null || raw === undefined) return invalid;
	let s = String(raw).trim();
	if (!s) return invalid;

	// 统一微符号与欧姆符号，并忽略电气表达式内部空白（与当前 Python parse_electrical 一致）。
	s = s.replace(/[µμ]/g, 'u').replace(/Ω/g, 'R').replace(/\s+/g, '');

	let dimension: Dimension = 'dimensionless';

	// 先识别词形单位并写入量纲，再剥离单位词（与当前 Python 一致；不能只删词丢掉量纲）。
	const wordUnit = s.match(/(ohms?|farads?|henries|henry)$/i);
	if (wordUnit) {
		const word = wordUnit[1].toLowerCase();
		dimension = word.startsWith('ohm') ? 'resistance' : word.startsWith('farad') ? 'capacitance' : 'inductance';
		s = s.slice(0, -wordUnit[0].length).trim();
	}
	// 后缀 F/H/R 判定量纲（大小写敏感；R$ 排除 \dR\d 嵌入式记法）
	else if (/F$/.test(s)) {
		dimension = 'capacitance';
		s = s.slice(0, -1).trim();
	}
	else if (/H$/.test(s)) {
		dimension = 'inductance';
		s = s.slice(0, -1).trim();
	}
	else if (/R$/.test(s) && !/\dR\d/.test(s)) {
		dimension = 'resistance';
		s = s.slice(0, -1).trim();
	}
	else if (s.includes('R')) {
		dimension = 'resistance';
	}
	else if (/^\d+[kKM]\d+$/.test(s)) {
		// 4K7 / 10K 记法（RC3 re.fullmatch）
		dimension = 'resistance';
	}

	// 嵌入式乘数：4K7 → 4.7k；4R7 → 4.7（RC3 re.fullmatch (\d+)([RkKMmpnu])(\d+)）
	const embedded = s.match(/^(\d+)([RkKMmpnu])(\d+)$/);
	if (embedded) {
		const num = Number(`${embedded[1]}.${embedded[3]}`);
		const factor = MULTIPLIERS[embedded[2]];
		if (!Number.isFinite(num) || !Number.isFinite(factor)) return invalid;
		return finish(num * factor, dimension, contextCategory);
	}

	// 后缀乘数：10k / 4.7u / 100（无单位）（RC3 re.fullmatch (\d*\.?\d+)([RkKMmpnu]?)）
	const suffix = s.match(/^(\d*\.?\d+)([RkKMmpnu]?)$/);
	if (suffix) {
		const num = Number(suffix[1]);
		const factor = suffix[2] ? MULTIPLIERS[suffix[2]] : 1;
		if (!Number.isFinite(num) || !Number.isFinite(factor)) return invalid;
		return finish(num * factor, dimension, contextCategory);
	}

	return invalid;
}

function finish(value: number, dimension: Dimension, contextCategory?: string): ParsedValue {
	if (!Number.isFinite(value)) return { status: 'invalid', value: NaN, dimension: 'dimensionless' };
	let dim = dimension;
	// RC3 _apply_context：无单位值结合上下文档位解析量纲（context_category 为量纲名）
	if (dim === 'dimensionless' && contextCategory && PHYSICAL_DIMS.has(contextCategory)) {
		dim = contextCategory as Dimension;
	}
	return { status: 'ok', value, dimension: dim };
}

/** 比较两个电气值。relTol 为显式相对容差（可选）。 */
export function compareElectrical(
	a: string | null | undefined,
	b: string | null | undefined,
	contextCategory?: string,
	relTol?: number,
): CompareStatus {
	const pa = parseElectrical(a, contextCategory);
	const pb = parseElectrical(b, contextCategory);
	if (pa.status === 'invalid' || pb.status === 'invalid') return 'invalid';

	const aPhysical = pa.dimension !== 'dimensionless';
	const bPhysical = pb.dimension !== 'dimensionless';

	if (aPhysical && bPhysical) {
		if (pa.dimension !== pb.dimension) return 'dimension_mismatch';
		return numericCompare(pa.value, pb.value, relTol);
	}

	if (aPhysical !== bPhysical) {
		// 一侧无单位：数值不同 → not_equal；数值相同但量纲未证实 → inconclusive
		if (pa.value !== pb.value) return 'not_equal';
		return 'inconclusive';
	}

	// 两侧均无量纲
	return numericCompare(pa.value, pb.value, relTol);
}

function numericCompare(a: number, b: number, relTol?: number): CompareStatus {
	// RC3: rel_tol 显式给定时 diff <= rt*scale（scale>0），否则精确相等
	if (relTol !== undefined && relTol !== null) {
		const scale = Math.max(Math.abs(a), Math.abs(b));
		const diff = Math.abs(a - b);
		const equal = scale > 0 ? diff <= relTol * scale : diff === 0;
		return equal ? 'equal' : 'not_equal';
	}
	return a === b ? 'equal' : 'not_equal';
}

export type ConsistencyStatusLite = 'consistent' | 'confirmed_inconsistent' | 'missing';

/**
 * 身份字段比较（strip 精确，不归一不模糊）。
 * 与 RC3 component_review._simple_status 一致：仅 None/null 判 missing；空串视为有效值参与比较。
 */
export function simpleStatus(a: string | null | undefined, b: string | null | undefined): ConsistencyStatusLite {
	if (a === null || a === undefined || b === null || b === undefined) return 'missing';
	const av = String(a).trim();
	const bv = String(b).trim();
	return av === bv ? 'consistent' : 'confirmed_inconsistent';
}

/**
 * 标称值比较：电气归一；文本退化为 strip 精确比较。
 * 与 RC3 component_review._norm_status 一致：仅 None/null 判 missing；
 * compare 元数据仅在文本退化一致分支为 'string_exact'（其余分支 RC3 detail 无 compare 键）。
 */
export function normStatus(
	a: string | null | undefined,
	b: string | null | undefined,
	contextCategory?: string,
): { status: 'consistent' | 'confirmed_inconsistent' | 'missing' | 'unverified'; compare?: string } {
	if (a === null || a === undefined || b === null || b === undefined) return { status: 'missing' };
	const cmp = compareElectrical(a, b, contextCategory);
	if (cmp === 'equal') return { status: 'consistent' };
	if (cmp === 'not_equal' || cmp === 'dimension_mismatch') return { status: 'confirmed_inconsistent' };
	// invalid / inconclusive → 文本精确比较退化
	const av = String(a).trim();
	const bv = String(b).trim();
	if (av === bv) return { status: 'consistent', compare: 'string_exact' };
	return { status: 'unverified' };
}