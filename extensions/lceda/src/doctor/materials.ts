/**
 * 可信物料快照（只读）——逐字复用 RC3 已校验快照。
 *
 * 来源：docs/rc3/evidence/material-snapshot/lcsc-resistors.json
 * schema：eprj3-doctor.material-snapshot/v1
 * 内容哈希锚定：2851957c3fca1c1a5f9ea57c3ef86dd1c2d3fa289b5490238d5e09746b51831c
 * queried_at：2026-12-16T15:23:57Z（web_search 独立复核）
 *
 * 纪律：不猜测 C 号电气参数；无权威记录 → inconclusive；不自动替换物料。
 * 首版可靠范围 = 贴片电阻（3 条）。其余返回待核实。
 */
import type { MaterialVerdict } from './types';
import { compareElectrical } from './electrical';

export const SNAPSHOT_SCHEMA = 'eprj3-doctor.material-snapshot/v1';
export const SNAPSHOT_SHA256 = '2851957c3fca1c1a5f9ea57c3ef86dd1c2d3fa289b5490238d5e09746b51831c';

export interface MaterialPart {
	manufacturer_part: string;
	manufacturer: string;
	value: string;
	tolerance: string;
	package: string;
	category: string;
	power: string;
	source_url: string;
	queried_at: string;
}

export const SOURCES = [
	{ url: 'https://www.lcsc.com/product-detail/C23186.html', queried_at: '2026-12-16T15:23:57Z', method: 'web_search 独立复核', note: '0603WAF5101T5E 5.1kΩ' },
	{ url: 'https://www.lcsc.com/product-detail/C23189.html', queried_at: '2026-12-16T15:23:57Z', method: 'web_search 独立复核', note: '0603WAF5601T5E 5.6kΩ' },
	{ url: 'https://www.lcsc.com/product-detail/C25804.html', queried_at: '2026-12-16T15:23:57Z', method: 'web_search 独立复核', note: '0603WAF1002T5E 10kΩ' },
] as const;

export const PARTS: Record<string, MaterialPart> = {
	C23186: {
		manufacturer_part: '0603WAF5101T5E',
		manufacturer: 'UNI-ROYAL',
		value: '5.1k',
		tolerance: '±1%',
		package: '0603',
		category: 'resistor',
		power: '100mW',
		source_url: 'https://www.lcsc.com/product-detail/C23186.html',
		queried_at: '2026-12-16T15:23:57Z',
	},
	C23189: {
		manufacturer_part: '0603WAF5601T5E',
		manufacturer: 'UNI-ROYAL',
		value: '5.6k',
		tolerance: '±1%',
		package: '0603',
		category: 'resistor',
		power: '100mW',
		source_url: 'https://www.lcsc.com/product-detail/C23189.html',
		queried_at: '2026-12-16T15:23:57Z',
	},
	C25804: {
		manufacturer_part: '0603WAF1002T5E',
		manufacturer: 'UNI-ROYAL',
		value: '10k',
		tolerance: '±1%',
		package: '0603',
		category: 'resistor',
		power: '100mW',
		source_url: 'https://www.lcsc.com/product-detail/C25804.html',
		queried_at: '2026-12-16T15:23:57Z',
	},
};

const CATEGORY_DIM: Record<string, string> = {
	resistor: 'resistance',
	capacitor: 'capacitance',
	inductor: 'inductance',
};

/** 精确键匹配，无模糊/猜测（与 RC3 lookup_part 一致：不 strip，原始键查表）。 */
export function lookupPart(supplierPart: string | null | undefined): MaterialPart | null {
	if (!supplierPart) return null;
	return PARTS[String(supplierPart)] ?? null;
}

/** 按完整制造商型号反查快照（P1：旗舰 R1 制造商型号 0603WAF5101T5E → C23186/5.1kΩ 可信证据）。
 *  仅当快照中唯一匹配时返回；不能唯一确定则返回 null（只呈现已证实字段）。 */
export function lookupByManufacturerPart(manufacturerPart: string | null | undefined): { supplierPart: string; part: MaterialPart } | null {
	if (!manufacturerPart) return null;
	const key = String(manufacturerPart);
	const hits = Object.entries(PARTS).filter(([, p]) => p.manufacturer_part === key);
	if (hits.length !== 1) return null;
	return { supplierPart: hits[0][0], part: hits[0][1] };
}

/**
 * 权威物料规格判定阶梯（与 RC3 evaluate_material_spec / procurement_spec_matches_design 同语义）。
 * 顺序即优先级。
 */
export function evaluateMaterialSpec(
	supplier: string | null | undefined,
	manufacturer: string | null | undefined,
	designValue: string | null | undefined,
): MaterialVerdict {
	const part = lookupPart(supplier);
	if (!part) {
		return {
			overall: 'inconclusive',
			reason: 'no_trusted_source_for_supplier',
			correspondence: 'unknown',
			valueMatch: 'unknown',
		};
	}

	// 当前 Python 核心的采购语义：首尾空白不改变存在性或型号身份；内部字符仍须精确一致。
	// 这里只做 strip（不是模糊匹配/大小写归一），同时保持空白型号为 missing。
	const mfr = String(manufacturer ?? '').trim();
	const trustedMfr = String(part.manufacturer_part ?? '').trim();
	let correspondence: MaterialVerdict['correspondence'] = 'unknown';
	if (mfr && trustedMfr) {
		correspondence = trustedMfr === mfr ? 'match' : 'mismatch';
	}
	else if (!mfr) {
		correspondence = 'missing';
	}

	// RC3: 无论 correspondence 如何，均计算电气比较与 value_match/compare_status 并随结果返回
	const dim = CATEGORY_DIM[part.category];
	const cmp = compareElectrical(part.value, designValue, dim);
	const valueMatch: MaterialVerdict['valueMatch'] =
		cmp === 'equal' ? 'match' : cmp === 'not_equal' || cmp === 'dimension_mismatch' ? 'mismatch' : 'uninterpretable';
	const trusted = {
		trustedManufacturerPart: part.manufacturer_part,
		trustedValue: part.value,
		sourceUrl: part.source_url,
		queriedAt: part.queried_at,
		compareStatus: cmp,
	};

	if (correspondence === 'mismatch') {
		return { overall: 'fail', reason: 'supplier_manufacturer_mismatch', correspondence, valueMatch, ...trusted };
	}
	if (correspondence === 'missing') {
		return { overall: 'inconclusive', reason: 'manufacturer_part_missing', correspondence, valueMatch, ...trusted };
	}
	if (valueMatch === 'mismatch') {
		const reason = cmp === 'dimension_mismatch' ? 'material_dimension_mismatch' : 'material_value_mismatch';
		return { overall: 'fail', reason, correspondence, valueMatch, ...trusted };
	}
	if (valueMatch === 'uninterpretable') {
		return { overall: 'inconclusive', reason: 'value_uninterpretable', correspondence, valueMatch, ...trusted };
	}
	return { overall: 'pass', reason: 'procurement_spec_matches_design', correspondence, valueMatch, ...trusted };
}