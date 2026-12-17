/** 菜单 → iframe 的一次性报告交接（同一对象，不重算）。读写失败时调用方回退到共享构建源。 */
import type { CheckMode, CheckReport } from './types';

export const REPORT_HANDOFF_KEY = 'eprj3Doctor.pendingReport';
export const REPORT_HANDOFF_SCHEMA = 'eprj3-doctor.panel-handoff/v1';

interface ReportHandoff {
	schema: typeof REPORT_HANDOFF_SCHEMA;
	mode: CheckMode;
	report: CheckReport;
}

export async function stashReportHandoff(mode: CheckMode, report: CheckReport): Promise<void> {
	const envelope: ReportHandoff = { schema: REPORT_HANDOFF_SCHEMA, mode, report };
	try {
		await eda.sys_Storage.setExtensionUserConfig(REPORT_HANDOFF_KEY, JSON.stringify(envelope));
	}
	catch { /* 交接失败：面板回退到同一共享构建源重算 */ }
}

export async function clearReportHandoff(): Promise<void> {
	try {
		if (typeof eda.sys_Storage.deleteExtensionUserConfig === 'function')
			await eda.sys_Storage.deleteExtensionUserConfig(REPORT_HANDOFF_KEY);
		else
			await eda.sys_Storage.setExtensionUserConfig(REPORT_HANDOFF_KEY, '');
	}
	catch { /* 清理失败不影响检查 */ }
}

/** 仅消费与当前模式匹配的一次性报告；无效/过期交接立即清除，绝不把旧报告当新结果。 */
export async function takeReportHandoff(mode: CheckMode): Promise<CheckReport | null> {
	let raw: unknown;
	try {
		raw = await eda.sys_Storage.getExtensionUserConfig(REPORT_HANDOFF_KEY);
	}
	catch {
		return null;
	}
	if (raw === undefined || raw === null || raw === '')
		return null;
	let valid = false;
	let result: CheckReport | null = null;
	try {
		const env = (typeof raw === 'string' ? JSON.parse(raw) : raw) as Partial<ReportHandoff> | null;
		const r = env?.report;
		valid = env?.schema === REPORT_HANDOFF_SCHEMA
			&& env?.mode === mode
			&& !!r
			&& r.schema === 'eprj3-doctor.lceda-report/v1'
			&& Array.isArray(r.findings)
			&& !!r.summary
			&& !!r.readState;
		if (valid)
			result = r as CheckReport;
	}
	catch { /* 损坏交接按不存在处理 */ }
	await clearReportHandoff();
	return result;
}
