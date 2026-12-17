/** 结果面板：菜单先经共享构建源产出报告，再一次性交接给自包含 iframe 渲染；无交接时 iframe 走同一构建源。 */
import type { CheckMode, CheckReport } from './types';
import { clearReportHandoff, stashReportHandoff } from './handoff';

const PANEL_ID = 'eprj3DoctorPanel';
const MODE_KEY = 'eprj3Doctor.mode';

export type PanelMode = CheckMode;

/** 记录模式并打开面板；有报告时交接同一份报告，没有报告时清除旧交接让面板重算。 */
export async function openResultPanel(mode: PanelMode, report?: CheckReport): Promise<boolean> {
	try {
		await eda.sys_Storage.setExtensionUserConfig(MODE_KEY, mode);
	}
	catch { /* 模式传递失败时面板默认 pcb */ }
	if (report)
		await stashReportHandoff(mode, report);
	else
		await clearReportHandoff();
	const opened = await eda.sys_IFrame.openIFrame('/iframe/doctor.html', 820, 680, PANEL_ID, {
		title: 'EPRJ3 Doctor · 工程体检与验收',
		minimizeButton: true,
		maximizeButton: true,
	});
	return !!opened;
}

export { MODE_KEY, PANEL_ID };
