// 回归有效性自证：正常真实产物必须绿；在临时副本注入 FIX-20/21 旧 bug 后同一套测试必须红。
// 只改系统临时目录副本，不改仓库源码/已构建产物。
import { spawnSync } from 'node:child_process';
import crypto from 'node:crypto';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import process from 'node:process';
import { ROOT } from './fix_harness.mjs';

const node = process.execPath;
const menuTest = path.join(ROOT, 'tests', 'run_fix_regression.mjs');
const browserTest = path.join(ROOT, 'tests', 'browser_fix_regression.mjs');
const normalMenu = path.join(ROOT, 'dist', 'index.js');
const normalPanel = path.join(ROOT, 'iframe', 'doctor.html');
const results = [];

function check(name, condition, detail) {
	results.push({ name, pass: !!condition, detail });
}

function runTest(script, extraEnv = {}) {
	const env = { ...process.env };
	delete env.EPRJ3_MENU_ARTIFACT;
	delete env.EPRJ3_PANEL_ARTIFACT;
	delete env.EPRJ3_EVIDENCE_NAME;
	Object.assign(env, extraEnv);
	const run = spawnSync(node, [script], { cwd: ROOT, env, encoding: 'utf8', timeout: 120000 });
	return { status: run.status, signal: run.signal, stdout: run.stdout || '', stderr: run.stderr || '', error: run.error ? String(run.error) : '' };
}

function summarizeRun(run) {
	const lines = run.stdout.split(/\r?\n/).filter(Boolean);
	return {
		status: run.status,
		signal: run.signal,
		error: run.error,
		summary: lines.find(line => line.startsWith('[fix-')) ?? '',
		failedAssertions: lines.filter(line => line.startsWith('FAIL:')).map(line => line.split(' {')[0]),
		stderr: run.stderr.slice(0, 1200),
	};
}

const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'eprj3-extension-mutants-'));
try {
	const menuSource = fs.readFileSync(normalMenu, 'utf8');
	const panelSource = fs.readFileSync(normalPanel, 'utf8');

	// 基线：同一套命令/真实产物必须绿，避免把环境故障误算成“成功抓到 bug”。
	const baseMenu = runTest(menuTest, { EPRJ3_EVIDENCE_NAME: 'mutation-baseline-menu.json' });
	const baseBrowser = runTest(browserTest, { EPRJ3_EVIDENCE_NAME: 'mutation-baseline-browser.json' });
	check('基线：真实菜单产物回归绿', baseMenu.status === 0 && baseMenu.stdout.includes('[fix-menu]'), summarizeRun(baseMenu));
	check('基线：真实浏览器回归绿', baseBrowser.status === 0 && baseBrowser.stdout.includes('[fix-browser]'), summarizeRun(baseBrowser));

	// FIX-21 旧 bug：跳过 waitForDocumentReady，直接 getAll。
	const waitNeedle = 'ready = await eda.dmt_EditorControl.waitForDocumentReady(tabId, BOARD_READY_TIMEOUT_MS);';
	if (!menuSource.includes(waitNeedle))
		throw new Error('mutation target missing: waitForDocumentReady call');
	const mutantMenu = menuSource.replace(waitNeedle, 'ready = true; /* injected FIX-21 old bug: skip waitForDocumentReady */');
	const mutantMenuPath = path.join(tmpDir, 'index-fix21-oldbug.js');
	fs.writeFileSync(mutantMenuPath, mutantMenu, 'utf8');
	const menuMutantRun = runTest(menuTest, { EPRJ3_MENU_ARTIFACT: mutantMenuPath, EPRJ3_EVIDENCE_NAME: 'mutant-fix21-menu.json' });
	check('FIX-21 旧 bug 注入（跳过 wait）后菜单回归变红', menuMutantRun.status !== 0
	&& menuMutantRun.stdout.includes('FAIL: FIX-21'), { ...summarizeRun(menuMutantRun), mutation: 'skip waitForDocumentReady', artifactSha256: crypto.createHash('sha256').update(mutantMenu).digest('hex') });

	// FIX-20 旧 bug：iframe 不消费菜单交接报告，用自己的重算路径且丢失物料身份 warning。
	const handoffNeedle = 'const handed = await takeReportHandoff(mode);';
	const materialNeedle = 'function materialFindings(components, boardName, identity) {';
	if (!panelSource.includes(handoffNeedle))
		throw new Error('mutation target missing: takeReportHandoff');
	if (!panelSource.includes(materialNeedle))
		throw new Error('mutation target missing: materialFindings');
	let mutantPanel = panelSource.replace(handoffNeedle, 'const handed = null; /* injected FIX-20 old bug: ignore menu report */');
	mutantPanel = mutantPanel.replace(materialNeedle, `${materialNeedle}\n    return []; /* injected FIX-20 old bug: UI recompute drops material findings */`);
	const mutantPanelPath = path.join(tmpDir, 'doctor-fix20-oldbug.html');
	fs.writeFileSync(mutantPanelPath, mutantPanel, 'utf8');
	const browserMutantRun = runTest(browserTest, { EPRJ3_PANEL_ARTIFACT: mutantPanelPath, EPRJ3_EVIDENCE_NAME: 'mutant-fix20-browser.json' });
	check('FIX-20 旧 bug 注入（忽略交接+UI 重算丢 warning）后浏览器回归变红', browserMutantRun.status !== 0
	&& browserMutantRun.stdout.includes('FAIL: iframe 缺供应商 R1'), { ...summarizeRun(browserMutantRun), mutation: 'ignore handoff and drop UI material findings', artifactSha256: crypto.createHash('sha256').update(mutantPanel).digest('hex') });
}
finally {
	fs.rmSync(tmpDir, { recursive: true, force: true });
}

const passed = results.filter(r => r.pass).length;
const total = results.length;
const evidence = {
	schema: 'eprj3-doctor.extension-mutation-regression/v1',
	generatedAt: new Date().toISOString(),
	total,
	passed,
	allPass: passed === total,
	results,
};
const evidenceDir = path.join(ROOT, 'tests', 'build', 'evidence');
fs.mkdirSync(evidenceDir, { recursive: true });
fs.writeFileSync(path.join(evidenceDir, 'fix-mutation-regression.json'), JSON.stringify(evidence, null, 2));
console.log(`[fix-mutation] total=${total} passed=${passed} allPass=${passed === total}`);
for (const r of results) {
	if (!r.pass)
		console.log('FAIL:', r.name, JSON.stringify(r.detail));
	else console.log(`PASS: ${r.name} -> exit=${r.detail.status} ${r.detail.summary || `caught ${r.detail.failedAssertions.length} assertions`}`);
}
process.exit(passed === total ? 0 : 1);
