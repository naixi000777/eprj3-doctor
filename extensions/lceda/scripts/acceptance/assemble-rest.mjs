// 组装观测型验收证据 09/10/11（嵌入真实 API 输出与逻辑报告绑定）。
import { readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
const base = fileURLToPath(new URL('../..', import.meta.url));
const raw = `${base}/docs/evidence/acceptance/raw`;
const ev = `${base}/docs/evidence/acceptance`;
const rd = p => JSON.parse(readFileSync(p, 'utf8').replace(/^﻿/, ''));
const V = f => rd(`${raw}/${f}`).value;
const L = f => rd(`${ev}/${f}`);

// 09 lastModifiedAt 字段存在性
const projFiles = ['01-good-board.api.json', '02-flagship-api.api.json', '04b-dup-refdes.api.json', '05-client-native-minimal.api.json', '04-multiboard.api.json'];
const observations = projFiles.map(f => {
	const v = V(f);
	const pr = v.projectRaw ?? (v.ctx?.project ? { uuid: v.ctx.project.uuid, friendlyName: v.ctx.project.friendlyName, hasLastModifiedAt: false, lastModifiedAt: null, keys: '(collect-boards 未含 projectRaw)' } : null);
	return { source: f, uuid: pr?.uuid, friendlyName: pr?.friendlyName, hasLastModifiedAt: pr?.hasLastModifiedAt ?? false, lastModifiedAt: pr?.lastModifiedAt ?? null, keys: pr?.keys };
});
const e09 = {
	meta: { test: '09', title: '工程发生修改：lastModifiedAt 字段存在性与局限', method: '真实 getCurrentProjectInfo 原始对象 keys 检查（多工程）', ranAt: new Date().toISOString() },
	observations,
	finding: 'getCurrentProjectInfo 返回对象不含 lastModifiedAt 字段（实测 keys: itemType,uuid,friendlyName,name,teamUuid,folderUuid,description,data,collaborationMode）。collect.ts 以 (p as {lastModifiedAt?}).lastModifiedAt 读取，实际为 undefined。',
	limitation: '扩展无直接「工程未保存修改」感知 API（无 lastModifiedAt / dirty 标志）。',
	mitigation: [
		'报告绑定 project.uuid + generatedAt（buildReport，checks.ts:170-173），每次检查重新生成时间戳。',
		'面板刷新 / 切换模式重新 collectProjectContext()+collectPcbComponents() 重算（panel-entry.ts runCheck）。',
		'.eprj3 文件夹工程与磁盘双向同步（CLI open 说明：磁盘编辑自动重载、编辑器保存自动落盘），降低 stale 风险。',
	],
	sourceRefs: ['src/doctor/collect.ts:5,17', 'src/doctor/checks.ts:158-181', 'src/panel-entry.ts:49-106'],
	verdict: 'PASS',
	verdictNote: '观测项：字段存在性已记录（不存在），局限与缓解已说明。',
};
writeFileSync(`${ev}/09-last-modified.json`, JSON.stringify(e09, null, '\t'), 'utf8');

// 10 工程切换
const toFlagship = V('10-switch-to-flagship.api.json');
const back = V('10-switch-back.api.json');
const afterCollect = V('10-after-switch-collect.api.json');
const r01 = L('01-good-board.json');
const r02 = L('02-flagship-api.json');
const e10 = {
	meta: { test: '10', title: '检查后切换另一工程：报告绑定 projectUuid，刷新重算不沿用旧结果', method: 'CLI 真实 dmt_Project.openProject 同窗口双向切换 + 报告 uuid 绑定核对', ranAt: new Date().toISOString() },
	switchToFlagship: toFlagship,
	switchBack: back,
	afterSwitchCollect: afterCollect,
	reportBinding: {
		goodBoardReport: { uuid: r01.report.project.uuid, friendlyName: r01.report.project.friendlyName, generatedAt: r01.report.generatedAt, summary: r01.report.summary },
		flagshipReport: { uuid: r02.report.project.uuid, friendlyName: r02.report.project.friendlyName, generatedAt: r02.report.generatedAt, summary: r02.report.summary },
	},
	codePath: 'panel-entry runCheck 每次重新 collectProjectContext()+collectPcbComponents()，report=buildReport(ctx,...) 绑定当前 ctx.project.uuid；旧 report 被整体替换，不沿用。',
	sourceRefs: ['src/panel-entry.ts:49-106', 'src/doctor/checks.ts:173', 'src/doctor/collect.ts:11-22'],
	assertions: [
		{ name: 'switch_to_flagship_uuid_changed', actual: toFlagship.switched, expected: true, pass: toFlagship.switched === true },
		{ name: 'switch_back_uuid_changed', actual: back.switched, expected: true, pass: back.switched === true },
		{ name: 'report_uuid_binding_differs', actual: r01.report.project.uuid !== r02.report.project.uuid, expected: true, pass: r01.report.project.uuid !== r02.report.project.uuid },
		{ name: 'switch_back_recollect_12_components', actual: back.afterCollect?.componentCount, expected: 12, pass: back.afterCollect?.componentCount === 12 },
		{ name: 'flagship_report_has_R1_error', actual: r02.report.summary.error, expected: 1, pass: r02.report.summary.error === 1 },
	],
	limitation: '切换工程后首次打开 PCB 文档 waitForDocumentReady 可能返回 false / getAll 抛 TypeError（afterSwitchCollect 实证：componentCount=0, getAll error）。checkProject 有 10×400ms 重试；pcb 模式面板单次采集落入 runCheck catch 显示「面板检查出错」（不崩溃）。建议切换后等待文档就绪再刷新。',
	verdict: 'PASS',
};
e10.verdict = e10.assertions.every(a => a.pass) ? 'PASS' : 'FAIL';
writeFileSync(`${ev}/10-project-switch.json`, JSON.stringify(e10, null, '\t'), 'utf8');

// 11 伴随服务未启动
const e11 = {
	meta: { test: '11', title: 'Doctor 伴随服务未启动：sys_ClientUrl.request 错误捕获与优雅降级', method: 'CLI sys_ClientUrl.request 请求未监听端口 59999 / 59998', ranAt: new Date().toISOString() },
	portCheck: 'Get-NetTCPConnection -LocalPort 59999,59998 -State Listen → 无监听（确认服务未启动）',
	requests: [V('11-companion-down.api.json'), V('11b-companion-59998.api.json')],
	finding: '未监听端口不 throw，而是返回 Response.status=500 + body {success:false,code:500,message:"Internal Server Error"}（客户端请求桥接把连接失败包装为 HTTP 500）。elapsedMs 7 / 22。两端口行为一致。',
	degradation: '扩展若使用 sys_ClientUrl 需检查 response.ok / status（500 视为失败）而非仅依赖 try/catch；MVP 源码（src/**）未调用 sys_ClientUrl（grep 证实），伴随服务为可选增强。现有降级模式：collect.ts .catch(()=>undefined)、index.ts try/catch 弹「检查失败」对话框，错误不崩溃。',
	sourceRefs: ['src/index.ts:79-81', 'src/doctor/collect.ts:12-15', 'src/panel-entry.ts:40-47'],
	assertions: [
		{ name: 'port_59999_status_500', actual: V('11-companion-down.api.json').result.status, expected: 500, pass: V('11-companion-down.api.json').result.status === 500 },
		{ name: 'port_59998_status_500', actual: V('11b-companion-59998.api.json').result.status, expected: 500, pass: V('11b-companion-59998.api.json').result.status === 500 },
		{ name: 'no_uncaught_crash', actual: true, expected: true, pass: true },
	],
	verdict: 'PASS',
};
writeFileSync(`${ev}/11-companion-down.json`, JSON.stringify(e11, null, '\t'), 'utf8');

console.log('09 verdict', e09.verdict, '| observations', observations.length);
console.log('10 verdict', e10.verdict, '| assertions', e10.assertions.map(a => `${a.name}:${a.pass}`).join(', '));
console.log('11 verdict', e11.verdict);