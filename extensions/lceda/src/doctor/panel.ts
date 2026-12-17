/** 结果面板：打开自包含 iframe 面板（面板内自带 eda，直接采集+检查+渲染+定位）。 */

const PANEL_ID = 'eprj3DoctorPanel';
const MODE_KEY = 'eprj3Doctor.mode';

export type PanelMode = 'pcb' | 'material' | 'selected' | 'project';

/** 记录模式（小数据，尽力而为）并打开面板。面板自身计算报告，不依赖大数据桥接。 */
export async function openResultPanel(mode: PanelMode): Promise<boolean> {
	try {
		await eda.sys_Storage.setExtensionUserConfig(MODE_KEY, mode);
	}
	catch { /* 模式传递失败时面板默认 pcb */ }
	const opened = await eda.sys_IFrame.openIFrame('/iframe/doctor.html', 820, 680, PANEL_ID, {
		title: 'EPRJ3 Doctor · 工程体检与验收',
		minimizeButton: true,
		maximizeButton: true,
	});
	return !!opened;
}

export { PANEL_ID, MODE_KEY };