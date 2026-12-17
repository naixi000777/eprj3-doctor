/**
 * iframe 结果面板入口。报告由菜单经共享构建源一次性交接；刷新/切模式也调用同一 inspectMode。
 * 面板只渲染报告与定位，不另写物料/规则重算逻辑。
 * P0-1：采集状态区分 ok/empty/read_failed/not_ready，失败撤销旧结论与定位，不冒充无错误。
 * P0-2：定位绑定工程+PCB+器件身份并回读核验；不可靠跨板禁用非当前板定位并提示。
 * P1：覆盖范围按实际模式生成。
 */
import type { CheckMode, CheckReport, Finding } from './doctor/types';
import extensionConfig from '../extension.json' with { type: 'json' };
import { EXTENSION_RULE_IDS, PYTHON_RULE_IDS, PYTHON_RULES_COVERED, RULES_NOT_RUN } from './doctor/checks';
import { takeReportHandoff } from './doctor/handoff';
import { inspectMode } from './doctor/inspect';
import { clearLocate, locateComponent } from './doctor/locate';

const VERSION = extensionConfig.version;
let mode: CheckMode = 'pcb';
let report: CheckReport | null = null;
let filter = 'all';
let query = '';
let fatalMsg = '';
const crossBoardBlocked = new Set<string>();

function esc(s: unknown): string {
	if (s === undefined || s === null || s === '')
		return '(无)';
	return String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', '\'': '&#39;' }[c] as string));
}
function sevLabel(s: string): string {
	return s === 'error' ? '错误' : s === 'warning' ? '警告' : '待核实';
}
function el(id: string): HTMLElement {
	return document.getElementById(id) as HTMLElement;
}

async function runCheck(): Promise<void> {
	try {
		const outcome = await inspectMode(mode);
		if (outcome.kind === 'blocked') {
			report = null;
			fatalMsg = outcome.message;
			await clearLocate();
			render();
			return;
		}
		fatalMsg = '';
		report = outcome.report;
		render();
	}
	catch (e) {
		report = null;
		fatalMsg = `检查出错（INCONCLUSIVE）：${e instanceof Error ? e.message : String(e)}`;
		await clearLocate();
		render();
	}
}

function render(): void {
	el('ver').textContent = `v${VERSION}`;
	if (!report) {
		el('summary').innerHTML = '';
		el('coverage').innerHTML = '';
		el('notes').innerHTML = '';
		el('list').innerHTML = fatalMsg ? `<div class="empty err">${esc(fatalMsg)}</div>` : '<div class="empty">暂无报告。</div>';
		el('footer').innerHTML = '';
		el('locateMsg').innerHTML = '';
		return;
	}
	const s = report.summary;
	const cov = report.coverage;
	const rs = report.readState;
	const incomplete = rs.boardsFailed.length > 0;
	const badge = s.readFailed
		? '<span class="pass no">读取失败 · INCONCLUSIVE</span>'
		: s.conclusion === 'passed'
			? '<span class="pass yes">通过</span>'
			: s.conclusion === 'failed'
				? '<span class="pass no">存在错误</span>'
				: s.conclusion === 'not_run'
					? '<span class="pass warn">未检查</span>'
					: `<span class="pass warn">INCONCLUSIVE · ${incomplete || !s.complete ? '未完整检查' : '需关注'}</span>`;
	el('summary').innerHTML
		= `<div class="stat"><span class="n error">${s.error}</span><span class="l">错误</span></div>`
			+ `<div class="stat"><span class="n warn">${s.warning}</span><span class="l">警告</span></div>`
			+ `<div class="stat"><span class="n info">${s.info}</span><span class="l">待核实</span></div>`
			+ `<div class="stat"><span class="n">${cov.componentCount}</span><span class="l">器件</span></div>`
			+ `<div class="meta">工程 <b>${esc(report.project?.friendlyName)}</b> · Board <b>${esc(report.board?.name)}</b><br>范围 ${esc(cov.scope)}</div>${
				badge}`;

	const run = cov.rulesRun.map(r => `<li>${esc(r)}</li>`).join('');
	const notrun = RULES_NOT_RUN.map(r => `<li>${esc(r.ruleId)}：${esc(r.reason)}</li>`).join('');
	const pythonRun = cov.rulesRun.filter(r => (PYTHON_RULES_COVERED as string[]).includes(r.replace('-PCB', ''))).length;
	const materialRun = cov.rulesRun.includes('MATERIAL');
	el('coverage').innerHTML
		= `<summary>检查覆盖范围（本次实际运行 ${cov.rulesRun.length} 项；Python ${PYTHON_RULE_IDS.length} 条规则类别中仅覆盖轻量子集 ${PYTHON_RULES_COVERED.join('/')}：本次运行 ${pythonRun} 项 / 未覆盖 ${RULES_NOT_RUN.length} 项；扩展自有 ${EXTENSION_RULE_IDS.join('/')} ${materialRun ? '本次运行' : '本次未运行'}）</summary>`
			+ `<div class="cols"><div><b>本次已运行（${cov.rulesRun.length} 项）</b><ul>${run}</ul></div><div><b>未覆盖的 Python 规则类别（${RULES_NOT_RUN.length} 项，用离线引擎/官方 DRC）</b><ul>${notrun}</ul></div></div>`
			+ `<div class="note">扩展只覆盖轻量子集：E002-PCB / E003-PCB 为 PCB 局部口径，W002 为扩展侧 BOM 检查；MATERIAL 为扩展自有采购身份规则，不属于 Python ${PYTHON_RULE_IDS.length} 类。未覆盖清单不含以上已覆盖子集，也不代表其余规则已检查。</div>`;
	const banner = rs.message ? `<div class="note warnnote">⚠ ${esc(rs.message)}</div>` : '';
	el('notes').innerHTML = banner + report.notes.map(n => `<div class="note">· ${esc(n)}</div>`).join('');
	renderList();
	el('footer').innerHTML
		= `生成时间 ${esc(report.generatedAt)} · 物料快照哈希 2851957c…（RC3 冻结）<br>`
			+ '第三方开源工具（MIT），不是嘉立创官方产品。只读检查，不修改工程；一致 ≠ 已核实电气参数。';
}

function renderList(): void {
	if (!report)
		return;
	const fs = report.findings.filter((f) => {
		if (filter !== 'all' && f.severity !== filter)
			return false;
		if (query) {
			const hay = `${f.designator ?? ''} ${f.message} ${f.ruleId}`.toLowerCase();
			if (!hay.includes(query.toLowerCase()))
				return false;
		}
		return true;
	});
	if (!fs.length) {
		const empty = report.readState.status === 'empty';
		const passed = report.summary.conclusion === 'passed';
		const text = empty
			? (passed ? '真实空板：0 个器件；检查完成，未发现问题。' : '真实空板：0 个器件；但检查未完整完成，结论见上方。')
			: passed ? '当前范围内未发现问题，检查通过。' : (report.findings.length ? '当前筛选下没有匹配的问题。' : '当前没有发现项；检查未完整完成或未通过，结论见上方。');
		el('list').innerHTML = `<div class="empty">${text}</div>`;
		return;
	}
	const groups: Record<string, { name: string; items: Finding[] }> = {};
	for (const f of fs) (groups[f.ruleId] ??= { name: f.ruleName, items: [] }).items.push(f);
	let html = '';
	for (const rid of Object.keys(groups).sort()) {
		const g = groups[rid];
		html += `<details class="group" open><summary>${esc(rid)} · ${esc(g.name)}<span class="count">${g.items.length} 条</span></summary>`;
		for (const f of g.items) {
			const blocked = f.pcbUuid ? crossBoardBlocked.has(f.pcbUuid) : false;
			const des = f.designator ? `<span class="des" data-id="${esc(f.primitiveId)}" data-x="${f.x}" data-y="${f.y}" data-pcb="${esc(f.pcbUuid)}" data-des="${esc(f.designator)}">${esc(f.designator)}</span>` : '';
			const ev = f.evidence && Object.keys(f.evidence).length ? `<pre>${esc(JSON.stringify(f.evidence, null, 2))}</pre>` : '';
			const boardTag = f.board ? `<span class="boardtag">[${esc(f.board)}]</span>` : '';
			const locBtn = f.primitiveId
				? (blocked
						? '<button class="locate" disabled title="无法可靠跨板跳转，请手动切板后重查">需切板</button>'
						: `<button class="locate" data-id="${esc(f.primitiveId)}" data-x="${f.x}" data-y="${f.y}" data-pcb="${esc(f.pcbUuid)}" data-des="${esc(f.designator)}">定位</button>`)
				: '';
			html += `<div class="finding"><div class="row"><span class="chip ${f.severity}">${sevLabel(f.severity)}</span>${des}${boardTag}<span class="msg">${esc(f.message)}</span>${locBtn}</div>`
				+ `<div class="detail">${f.suggestion ? `<div class="sug">建议：${esc(f.suggestion)}</div>` : ''}${ev}</div></div>`;
		}
		html += '</details>';
	}
	el('list').innerHTML = html;
	bindLocate();
}

function locateReasonMsg(reason: string | undefined, r: { actualPcbUuid?: string; actualDesignator?: string }): string {
	switch (reason) {
		case 'project_changed': return '工程已切换，旧结果失效。请刷新重查。';
		case 'cross_board_unsupported': return '无法可靠跳转到目标板。已禁用非当前板定位，请手动切换到目标板后重查。';
		case 'identity_mismatch': return `对象已变更（实际位号 ${r.actualDesignator ?? '?'}），请刷新重查。`;
		case 'open_board_failed': return '打开目标板失败，请手动切板后重查。';
		case 'object_not_found': return '目标板内未找到该对象，请刷新重查。';
		default: return '定位失败，请刷新重查。';
	}
}

function bindLocate(): void {
	document.querySelectorAll('[data-id]').forEach((node) => {
		node.addEventListener('click', () => {
			const id = node.getAttribute('data-id') ?? '';
			const x = Number(node.getAttribute('data-x'));
			const y = Number(node.getAttribute('data-y'));
			const pcb = node.getAttribute('data-pcb') ?? undefined;
			const des = node.getAttribute('data-des') ?? undefined;
			if (!id || !report)
				return;
			void locateComponent({
				primitiveId: id,
				x,
				y,
				projectUuid: report.project?.uuid,
				pcbUuid: pcb && pcb !== '(无)' ? pcb : undefined,
				designator: des && des !== '(无)' ? des : undefined,
				tabId: report.document?.tabId,
			}).then((r) => {
				if (!r.ok) {
					if (r.reason === 'cross_board_unsupported' && pcb)
						crossBoardBlocked.add(pcb);
					el('locateMsg').innerHTML = `<div class="note errnote">⚠ ${esc(locateReasonMsg(r.reason, r))}</div>`;
					renderList();
				}
				else {
					el('locateMsg').innerHTML = `<div class="note oknote">已定位：板 ${esc(r.actualPcbUuid)} · 位号 ${esc(r.actualDesignator)}（回读核验一致）</div>`;
				}
			});
		});
	});
}

function bind(): void {
	el('search').addEventListener('input', (e) => {
		query = (e.target as HTMLInputElement).value.trim();
		renderList();
	});
	el('filters').addEventListener('click', (e) => {
		const b = (e.target as HTMLElement).closest('button');
		if (!b)
			return;
		filter = b.getAttribute('data-f') ?? 'all';
		document.querySelectorAll('#filters button').forEach(x => x.classList.toggle('active', x === b));
		renderList();
	});
	el('modes').addEventListener('click', (e) => {
		const b = (e.target as HTMLElement).closest('button');
		if (!b)
			return;
		mode = (b.getAttribute('data-m') ?? 'pcb') as CheckMode;
		document.querySelectorAll('#modes button').forEach(x => x.classList.toggle('active', x === b));
		void runCheck();
	});
	el('clearBtn').addEventListener('click', () => {
		void clearLocate(report?.document?.tabId);
	});
	el('reloadBtn').addEventListener('click', () => {
		crossBoardBlocked.clear();
		void runCheck();
	});
	el('themeBtn').addEventListener('click', () => {
		const root = document.documentElement;
		const cur = root.getAttribute('data-theme');
		const dark = cur === 'dark' || (!cur && window.matchMedia('(prefers-color-scheme: dark)').matches);
		root.setAttribute('data-theme', dark ? 'light' : 'dark');
	});
}

bind();
(async () => {
	try {
		const m = await eda.sys_Storage.getExtensionUserConfig('eprj3Doctor.mode');
		if (m === 'pcb' || m === 'material' || m === 'selected' || m === 'project') {
			mode = m;
			document.querySelectorAll('#modes button').forEach(x => x.classList.toggle('active', x.getAttribute('data-m') === mode));
		}
	}
	catch { /* 默认 pcb */ }
	const handed = await takeReportHandoff(mode);
	if (handed) {
		report = handed;
		render();
	}
	else {
		await runCheck();
	}
})();
