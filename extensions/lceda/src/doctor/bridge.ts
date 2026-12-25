/**
 * 本地只读直连桥客户端（纯解析与受控回环请求，不修改工程）。
 * 仅允许 http://127.0.0.1:<port>#<token> 或 http://localhost:<port>#<token>。
 */
import type { ExternalReportView } from './external_report';
import { parseExternalDoctorReport } from './external_report';

export interface BridgeConnection {
	baseUrl: string;
	token: string;
}

export interface BridgeReportView {
	toolVersion: string;
	projectName: string;
	mode: string;
	generatedAt: string;
	refreshed: boolean;
	designTests?: ExternalReportView;
	check?: ExternalReportView;
	verifiedFix?: {
		verdict: string;
		summary: string;
	};
}

export type BridgeParseConnResult
	= | { ok: true; connection: BridgeConnection }
		| { ok: false; error: string };

export type BridgeParseReportResult
	= | { ok: true; view: BridgeReportView }
		| { ok: false; error: string };

export type BridgeFetchResult
	= | { ok: true; view: BridgeReportView }
		| { ok: false; error: string };

const TOKEN_RE = /^[\w.-]{8,128}$/;

/** 严格解析本地回环连接串，拒绝任何远程域名、HTTPS 或缺少令牌的输入。 */
export function parseBridgeConnection(raw: string): BridgeParseConnResult {
	const trimmed = raw.trim();
	if (!trimmed)
		return { ok: false, error: '请先粘贴本地直连桥连接串（例如 http://127.0.0.1:8765#令牌）。' };

	let url: URL;
	try {
		url = new URL(trimmed);
	}
	catch {
		return { ok: false, error: '连接串格式无效：仅允许 http://127.0.0.1:端口#令牌 或 http://localhost:端口#令牌。' };
	}

	if (url.protocol !== 'http:')
		return { ok: false, error: '安全限制：本地直连桥仅允许 http:// 协议与本机回环地址（127.0.0.1 / localhost）。' };

	const host = url.hostname.toLowerCase();
	if (host !== '127.0.0.1' && host !== 'localhost')
		return { ok: false, error: '安全限制：仅允许连接 127.0.0.1 或 localhost，已拒绝外部地址。' };

	if (url.username || url.password)
		return { ok: false, error: '连接串不允许包含用户名或密码。' };

	if (url.pathname !== '/')
		return { ok: false, error: '连接串路径必须为根路径 /。' };

	const portNum = Number(url.port);
	if (!url.port || !Number.isInteger(portNum) || portNum < 1 || portNum > 65535)
		return { ok: false, error: '连接串缺少有效的本地端口号（1–65535）。' };

	const token = url.hash.startsWith('#') ? url.hash.slice(1).trim() : '';
	if (!token || !TOKEN_RE.test(token))
		return { ok: false, error: '连接串缺少有效访问令牌（# 后需为 8–128 位字母/数字/._-）。' };

	return {
		ok: true,
		connection: {
			baseUrl: `http://${host}:${portNum}`,
			token,
		},
	};
}

/** 严格解析本地直连桥返回的 eprj3-doctor.ext-bridge/v1 JSON 载荷。 */
export function parseBridgeReportPayload(rawText: string): BridgeParseReportResult {
	let parsed: unknown;
	try {
		parsed = JSON.parse(rawText);
	}
	catch (e) {
		return { ok: false, error: `本地直连桥响应 JSON 解析失败：${e instanceof Error ? e.message : String(e)}` };
	}
	if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed))
		return { ok: false, error: '本地直连桥响应根节点必须是 JSON 对象。' };

	const obj = parsed as Record<string, unknown>;
	if (obj.schema_version !== 'eprj3-doctor.ext-bridge/v1')
		return { ok: false, error: '未识别的本地直连桥响应格式（缺少 schema_version=eprj3-doctor.ext-bridge/v1）。' };

	let designTests: ExternalReportView | undefined;
	if (obj.design_test_report && typeof obj.design_test_report === 'object') {
		const res = parseExternalDoctorReport(JSON.stringify(obj.design_test_report));
		if (!res.ok)
			return { ok: false, error: `声明式报告解析失败：${res.error}` };
		designTests = res.view;
	}

	let check: ExternalReportView | undefined;
	if (obj.check_report && typeof obj.check_report === 'object') {
		const res = parseExternalDoctorReport(JSON.stringify(obj.check_report));
		if (!res.ok)
			return { ok: false, error: `13 规则体检报告解析失败：${res.error}` };
		check = res.view;
	}

	if (!designTests && !check)
		return { ok: false, error: '本地直连桥响应中既无声明式报告也无体检报告。' };

	let verifiedFix: { verdict: string; summary: string } | undefined;
	if (obj.verified_fix && typeof obj.verified_fix === 'object') {
		const vf = obj.verified_fix as Record<string, unknown>;
		const verdict = typeof vf.verdict === 'string' && vf.verdict.trim() ? vf.verdict.trim() : 'UNKNOWN';
		const reason = typeof vf.reason === 'string' ? vf.reason.trim() : '';
		verifiedFix = {
			verdict,
			summary: reason ? `Verified Fix: ${verdict}（${reason}）` : `Verified Fix: ${verdict}`,
		};
	}

	return {
		ok: true,
		view: {
			toolVersion: typeof obj.tool_version === 'string' ? obj.tool_version : '1.1.0',
			projectName: typeof obj.project_name === 'string' && obj.project_name ? obj.project_name : '(未命名工程)',
			mode: typeof obj.mode === 'string' ? obj.mode : 'single',
			generatedAt: typeof obj.generated_at === 'string' ? obj.generated_at : '',
			refreshed: Boolean(obj.refreshed),
			designTests,
			check,
			verifiedFix,
		},
	};
}

interface EdaClientUrlLike {
	sys_ClientUrl?: {
		request?: (
			url: string,
			method: string,
			data?: unknown,
			options?: { headers?: Record<string, string> },
		) => Promise<Response>;
	};
}

/** 从本机 127.0.0.1 / localhost 直连桥拉取完整 13 规则与声明式回归报告。 */
export async function fetchBridgeReport(
	conn: BridgeConnection,
	opts?: { refresh?: boolean },
): Promise<BridgeFetchResult> {
	const url = `${conn.baseUrl}/api/ext/report${opts?.refresh ? '?refresh=1' : ''}`;
	const headers = { 'X-EPRJ3-Bridge-Token': conn.token };
	let resp: Response;
	try {
		const edaObj = (globalThis as unknown as { eda?: EdaClientUrlLike }).eda;
		if (edaObj?.sys_ClientUrl?.request)
			resp = await edaObj.sys_ClientUrl.request(url, 'GET', undefined, { headers });
		else
			resp = await fetch(url, { method: 'GET', headers });
	}
	catch (e) {
		const detail = e instanceof Error ? e.message : String(e);
		return {
			ok: false,
			error: `无法连接本地引擎（${detail}）：请确认已在终端运行 eprj3-doctor bridge，并在嘉立创 EDA 扩展管理器开启本扩展的「外部交互」权限；也可使用「导入离线报告 (JSON)」免权限离线查看。`,
		};
	}

	if (resp.status === 401 || resp.status === 403)
		return { ok: false, error: `本地直连桥鉴权失败（HTTP ${resp.status}）：请检查连接串中的访问令牌是否正确。` };

	if (!resp.ok)
		return { ok: false, error: `本地直连桥返回错误状态（HTTP ${resp.status}）。` };

	const rawText = await resp.text();
	return parseBridgeReportPayload(rawText);
}
