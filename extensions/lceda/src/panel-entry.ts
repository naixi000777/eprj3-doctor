/**
 * iframe 结果面板入口（v0.3.0 整改）。iframe 内官方注入 eda，直接采集+检查+渲染+定位。
 * P0-1：采集状态区分 ok/empty/read_failed/not_ready，失败撤销旧结论与定位，不冒充无错误。
 * P0-2：定位绑定工程+PCB+器件身份并回读核验；不可靠跨板禁用非当前板定位并提示。
 * P1：覆盖范围按实际模式生成。
 */
import type { CheckReport, ComponentSnapshot, Finding, ReadState } from './doctor/types';
import { collectProjectContext, collectPcbComponents } from './doctor/collect';
import { runChecks, materialFinding, buildReport, RULES_RUN, RULES_MATERIAL_ONLY, RULES_NOT_RUN } from './doctor/checks';
import { evaluateMaterialSpec } from './doctor/materials';
import { locateComponent, clearLocate } from './doctor/locate';
import extensionConfig from '../extension.json' with { type: 'json' };

const VERSION = extensionConfig.version;
type Mode = 'pcb' | 'material' | 'selected' | 'project';
let mode: Mode = 'pcb';
let report: CheckReport | null = null;
let filter = 'all';
let query = '';
let fatalMsg = '';
const crossBoardBlocked = new Set<string>();

function esc(s: unknown): string {
	if (s === undefined || s === null || s === '') return '(无)';
	return String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c] as string));
}
function sevLabel(s: string): string {
	return s === 'error' ? '错误' : s === 'warning' ? '警告' : '待核实';
}
function el(id: string): HTMLElement {
	return document.getElementById(id) as HTMLElement;
}

function materialFindings(components: ComponentSnapshot[], boardName: string, identity: { projectUuid?: string; pcbUuid?: string }): Finding[] {
	const out: Finding[] = [];
	for (const c of components) {
		if (!c.supplierId) continue;
		const f = materialFinding(c, evaluateMaterialSpec(c.supplierId, c.manufacturerId, c.value), boardName, identity);
		if (f) out.push(f);
	}
	return out;
}

async function runCheck(): Promise<void> {
	try {
		await runCheckInner();
	}
	catch (e) {
		report = null;
		fatalMsg = `面板检查出错：${e instanceof Error ? e.message : String(e)}`;
		await clearLocate();
		render();
	}
}

async function runCheckInner(): Promise<void> {
	fatalMsg = '';
	const ctx = await collectProjectContext();
	if (!ctx.project) {
		report = null; fatalMsg = '当前没有打开工程。请先打开一个工程。';
		await clearLocate(); render(); return;
	}
	if (ctx.doc?.type !== 3) {
		report = null; fatalMsg = '请先打开并激活一个 PCB 文档（文档未就绪，未采集）。';
		await clearLocate(); render(); return;
	}
	const identity = { projectUuid: ctx.project.uuid, pcbUuid: ctx.board?.pcbUuid };
	const boardName = ctx.board?.name ?? '(当前板)';
	let components: ComponentSnapshot[] = [];
	let findings: Finding[] = [];
	let scope = `当前激活 PCB（${boardName}）`;
	const notes = ['只读检查，未修改工程。', '物料权威判定仅覆盖 RC3 冻结快照内器件；其余待核实。'];
	let rulesRun = RULES_RUN;
	let readState: ReadState = { status: 'ok', boardsCovered: [boardName], boardsFailed: [] };

	if (mode === 'project') {
		const original = ctx.doc;
		const covered: string[] = [];
		const failed: string[] = [];
		const all: ComponentSnapshot[] = [];
		for (const b of ctx.boards.length ? ctx.boards : [ctx.board!]) {
			if (!b?.pcbUuid) { failed.push(`${b?.name}(无PCB)`); continue; }
			try {
				const tab = await eda.dmt_EditorControl.openDocument(b.pcbUuid);
				if (!tab) { failed.push(`${b.name}(打开失败)`); continue; }
				const res = await collectPcbComponents();
				if (res.status === 'read_failed' || res.status === 'not_ready') { failed.push(`${b.name}(${res.status})`); continue; }
				all.push(...res.components);
				const bid = { projectUuid: ctx.project!.uuid, pcbUuid: b.pcbUuid };
				findings.push(...runChecks(res.components, b.name, bid), ...materialFindings(res.components, b.name, bid));
				covered.push(b.name);
			}
			catch { failed.push(`${b.name}(读取失败)`); }
		}
		if (original?.uuid) { try { await eda.dmt_EditorControl.openDocument(original.uuid); } catch { /* ignore */ } }
		if (!covered.length) {
			report = null; fatalMsg = `所有板读取失败，未完整检查（${failed.join(', ')}）。已撤销旧结论。`;
			await clearLocate(); render(); return;
		}
		components = all;
		scope = `工程 ${ctx.project.friendlyName}（${covered.length}/${ctx.boards.length || 1} 板）`;
		readState = { status: 'ok', boardsCovered: covered, boardsFailed: failed, message: failed.length ? `未完整检查：${failed.join(', ')}` : undefined };
		notes.push(`已覆盖 Board：${covered.join(', ')}`);
		if (failed.length) notes.push(`未覆盖：${failed.join(', ')}`);
	}
	else {
		const res = await collectPcbComponents();
		if (res.status === 'read_failed') {
			report = null; fatalMsg = `器件读取失败（${res.error ?? '未知'}），未完整检查。已撤销旧结论与定位，请稍后刷新重试。`;
			await clearLocate(); render(); return;
		}
		if (res.status === 'not_ready') {
			report = null; fatalMsg = 'PCB 文档未就绪，未采集。请打开并激活 PCB 后刷新。';
			await clearLocate(); render(); return;
		}
		components = res.components;
		readState = { status: res.status, boardsCovered: [boardName], boardsFailed: [] };
		if (mode === 'selected') {
			const ids = await eda.pcb_SelectControl.getAllSelectedPrimitives_PrimitiveId().catch(() => [] as string[]);
			components = components.filter(c => (ids ?? []).includes(c.primitiveId));
			findings = materialFindings(components, boardName, identity);
			scope = `选中器件审查（${components.length} 个）`;
			rulesRun = RULES_MATERIAL_ONLY;
			if (!components.length) notes.push('当前没有选中的器件。');
		}
		else if (mode === 'material') {
			findings = materialFindings(components, boardName, identity);
			scope = `物料一致性（${boardName}）`;
			rulesRun = RULES_MATERIAL_ONLY;
		}
		else {
			findings = [...runChecks(components, boardName, identity), ...materialFindings(components, boardName, identity)];
		}
		if (res.status === 'empty') notes.push('真实空板：当前 PCB 读取到 0 个器件。');
	}

	report = buildReport(ctx, components, findings, scope, notes, VERSION, { rulesRun, readState });
	render();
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
		? '<span class="pass no">读取失败</span>'
		: incomplete
			? '<span class="pass warn">未完整检查</span>'
			: `<span class="pass ${s.passed ? 'yes' : 'no'}">${s.passed ? '无错误' : '存在错误'}</span>`;
	el('summary').innerHTML =
		`<div class="stat"><span class="n error">${s.error}</span><span class="l">错误</span></div>` +
		`<div class="stat"><span class="n warn">${s.warning}</span><span class="l">警告</span></div>` +
		`<div class="stat"><span class="n info">${s.info}</span><span class="l">待核实</span></div>` +
		`<div class="stat"><span class="n">${cov.componentCount}</span><span class="l">器件</span></div>` +
		`<div class="meta">工程 <b>${esc(report.project?.friendlyName)}</b> · Board <b>${esc(report.board?.name)}</b><br>范围 ${esc(cov.scope)}</div>` +
		badge;

	const run = cov.rulesRun.map(r => `<li>${esc(r)}</li>`).join('');
	const notrun = RULES_NOT_RUN.map(r => `<li>${esc(r.ruleId)}：${esc(r.reason)}</li>`).join('');
	el('coverage').innerHTML =
		`<summary>检查覆盖范围（${cov.rulesRun.length} 项已运行 / ${RULES_NOT_RUN.length} 项未覆盖）</summary>` +
		`<div class="cols"><div><b>已运行</b><ul>${run}</ul></div><div><b>未覆盖（离线引擎/官方DRC）</b><ul>${notrun}</ul></div></div>`;
	const banner = rs.message ? `<div class="note warnnote">⚠ ${esc(rs.message)}</div>` : '';
	el('notes').innerHTML = banner + report.notes.map(n => `<div class="note">· ${esc(n)}</div>`).join('');
	renderList();
	el('footer').innerHTML =
		`生成时间 ${esc(report.generatedAt)} · 物料快照哈希 2851957c…（RC3 冻结）<br>` +
		'第三方开源工具（MIT），不是嘉立创官方产品。只读检查，不修改工程；一致 ≠ 已核实电气参数。';
}

function renderList(): void {
	if (!report) return;
	const fs = report.findings.filter(f => {
		if (filter !== 'all' && f.severity !== filter) return false;
		if (query) {
			const hay = `${f.designator ?? ''} ${f.message} ${f.ruleId}`.toLowerCase();
			if (!hay.includes(query.toLowerCase())) return false;
		}
		return true;
	});
	if (!fs.length) {
		const empty = report.readState.status === 'empty';
		el('list').innerHTML = `<div class="empty">${empty ? '真实空板：0 个器件，无问题。' : '没有匹配的问题。'}${report.summary.passed && !empty ? '当前范围内未发现错误。' : ''}</div>`;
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
			html += `<div class="finding"><div class="row"><span class="chip ${f.severity}">${sevLabel(f.severity)}</span>${des}${boardTag}<span class="msg">${esc(f.message)}</span>${locBtn}</div>` +
				`<div class="detail">${f.suggestion ? `<div class="sug">建议：${esc(f.suggestion)}</div>` : ''}${ev}</div></div>`;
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
	document.querySelectorAll('[data-id]').forEach(node => {
		node.addEventListener('click', () => {
			const id = node.getAttribute('data-id') ?? '';
			const x = Number(node.getAttribute('data-x'));
			const y = Number(node.getAttribute('data-y'));
			const pcb = node.getAttribute('data-pcb') ?? undefined;
			const des = node.getAttribute('data-des') ?? undefined;
			if (!id || !report) return;
			void locateComponent({
				primitiveId: id, x, y,
				projectUuid: report.project?.uuid,
				pcbUuid: pcb && pcb !== '(无)' ? pcb : undefined,
				designator: des && des !== '(无)' ? des : undefined,
				tabId: report.document?.tabId,
			}).then(r => {
				if (!r.ok) {
					if (r.reason === 'cross_board_unsupported' && pcb) crossBoardBlocked.add(pcb);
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
	el('search').addEventListener('input', e => { query = (e.target as HTMLInputElement).value.trim(); renderList(); });
	el('filters').addEventListener('click', e => {
		const b = (e.target as HTMLElement).closest('button');
		if (!b) return;
		filter = b.getAttribute('data-f') ?? 'all';
		document.querySelectorAll('#filters button').forEach(x => x.classList.toggle('active', x === b));
		renderList();
	});
	el('modes').addEventListener('click', e => {
		const b = (e.target as HTMLElement).closest('button');
		if (!b) return;
		mode = (b.getAttribute('data-m') ?? 'pcb') as Mode;
		document.querySelectorAll('#modes button').forEach(x => x.classList.toggle('active', x === b));
		void runCheck();
	});
	el('clearBtn').addEventListener('click', () => { void clearLocate(report?.document?.tabId); });
	el('reloadBtn').addEventListener('click', () => { crossBoardBlocked.clear(); void runCheck(); });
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
	await runCheck();
})();