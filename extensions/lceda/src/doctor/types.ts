/** EPRJ3 Doctor 扩展共享类型。只读检查数据模型，与 RC3 报告语义对齐。 */

export type Severity = 'error' | 'warning' | 'info';

/** 采集状态（P0-1）：成功 / 成功但真实空板 / 读取失败 / 文档未就绪。失败不得冒充无错误。 */
export type CollectStatus = 'ok' | 'empty' | 'read_failed' | 'not_ready';

/** 报告结论（fail-closed）：只有范围完整检查且零发现时才为 passed。 */
export type CheckConclusion = 'passed' | 'failed' | 'inconclusive' | 'not_run';

export interface CollectResult {
	status: CollectStatus;
	components: ComponentSnapshot[];
	error?: string;
}

export interface ReadState {
	status: CollectStatus;
	boardsCovered: string[];
	boardsFailed: string[];
	message?: string;
}

/** 五态判定（与 RC3 component_review 一致）。 */
export type ConsistencyStatus
	= | 'consistent'
		| 'confirmed_inconsistent'
		| 'missing'
		| 'unverified'
		| 'not_applicable';

export interface ComponentSnapshot {
	primitiveId: string;
	designator: string;
	/** 器件名称（可能是 ={Value} 公式）。 */
	name: string;
	/** 有效标称值：实例 Value 优先。 */
	value: string;
	valueSource: 'instance_attr' | 'missing';
	manufacturer: string;
	manufacturerId: string;
	supplier: string;
	supplierId: string;
	footprintName: string;
	footprintUuid: string;
	x: number;
	y: number;
	layer: number;
	addIntoBom: boolean;
	padCount: number;
	otherProperty: Record<string, string>;
}

export interface Finding {
	ruleId: string;
	ruleKey: string;
	ruleName: string;
	severity: Severity;
	message: string;
	designator?: string;
	primitiveId?: string;
	x?: number;
	y?: number;
	board?: string;
	/** 身份绑定（P0-2）：定位须核对工程+PCB+器件，跨板同名图元 ID 不致错选。 */
	projectUuid?: string;
	pcbUuid?: string;
	evidence: Record<string, unknown>;
	suggestion?: string;
}

export interface MaterialVerdict {
	overall: 'pass' | 'fail' | 'inconclusive';
	reason: string;
	correspondence: 'match' | 'mismatch' | 'missing' | 'unknown';
	valueMatch: 'match' | 'mismatch' | 'uninterpretable' | 'unknown';
	/** 权威物料值与设计值的电气比较状态（与 RC3 compare_status 一致；无快照记录时缺省）。 */
	compareStatus?: 'equal' | 'not_equal' | 'dimension_mismatch' | 'inconclusive' | 'invalid';
	trustedManufacturerPart?: string;
	trustedValue?: string;
	sourceUrl?: string;
	queriedAt?: string;
}

export interface CheckReport {
	schema: 'eprj3-doctor.lceda-report/v1';
	generatedAt: string;
	toolVersion: string;
	project: { uuid: string; friendlyName: string; name: string } | null;
	board: { name: string; pcbUuid: string; schUuid: string } | null;
	document: { type: number; uuid: string; tabId: string } | null;
	coverage: {
		scope: string;
		componentCount: number;
		rulesRun: string[];
		rulesNotRun: { ruleId: string; reason: string }[];
	};
	components: ComponentSnapshot[];
	findings: Finding[];
	summary: {
		error: number;
		warning: number;
		info: number;
		/** 仅当检查范围完整且零发现时为 true；warning/info、空选、缺板、超时均为 false。 */
		passed: boolean;
		readFailed: boolean;
		conclusion: CheckConclusion;
		/** 计划范围是否全部完成采集与检查。 */
		complete: boolean;
		/** 是否确实执行了可判定的检查（空选/阻止检查为 false）。 */
		checked: boolean;
	};
	readState: ReadState;
	notes: string[];
}

/** 检查模式：菜单入口与 iframe 面板共用。 */
export type CheckMode = 'pcb' | 'material' | 'selected' | 'project';

export type BlockedCode
	= | 'no_project'
		| 'no_pcb'
		| 'no_boards'
		| 'no_selection'
		| 'no_matching_components'
		| 'read_failed'
		| 'not_ready';

/** 统一检查结果：报告或明确阻止（无报告、无通过徽标）。 */
export type CheckOutcome
	= | { kind: 'report'; mode: CheckMode; report: CheckReport }
		| { kind: 'blocked'; mode: CheckMode; code: BlockedCode; message: string };
