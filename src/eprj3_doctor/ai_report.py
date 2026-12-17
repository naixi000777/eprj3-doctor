"""可选 AI 诊断层：把静态体检报告交给 OpenAI 兼容大模型做根因解读与修复建议。

设计原则：
- 静态规则引擎是唯一事实来源（零幻觉内核）；AI 只对报告内容做解读，
  system prompt 明确禁止编造报告中不存在的参数 / 器件 / 网络。
- 只用 Python 标准库（urllib.request），零第三方依赖。
- AI 调用失败由 CLI 降级处理，不改变静态体检结论与退出码；
  仅「配置缺失」视为使用错误（CLI 返回 2，不产出半成品报告）。
- API key 只从环境变量 EPRJ3_AI_API_KEY 读取，绝不写入报告或归档日志。
"""

from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import urllib.error
import urllib.request
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urljoin, urlsplit

from .rules_config import DEFAULT_RULES_CONFIG

DEFAULT_API_BASE = "https://api.openai.com/v1"
MAX_FINDINGS_IN_PROMPT = 50
_LOOPBACK_HTTP_HOSTS = ("localhost", "127.0.0.1")

SYSTEM_PROMPT = (
    "你是一名资深硬件 DFM/EDA 工程师，精通嘉立创 EDA 专业版 .eprj3 工程结构、"
    "原理图/PCB 设计规则与可制造性检查。用户会提供一份由确定性静态规则引擎生成的"
    "工程体检报告（JSON 字段均可在报告中溯源）。请完成："
    "1) 根因分析：按规则归类问题，解释可能的工程成因；"
    "2) 修复清单：按优先级排序（error 优先于 warning，其次 info），逐条给出可执行的修改步骤。"
    "严禁编造报告中不存在的参数、器件、位号、网络、坐标或文件；所有引用必须来自报告原文。"
    "若报告显示无问题，请明确说明体检通过，仅给出通用 DFM 建议且不得虚构具体器件。"
    "全程使用简体中文输出。"
)


class AiReportError(RuntimeError):
    """AI 诊断请求失败（URL 不合规 / HTTP / 网络 / 超时 / 响应格式异常）。

    ``response_body`` 附带服务端原始响应正文（若拿得到），供 --ai-log 归档排查。
    """

    def __init__(self, message: str, *, response_body: str | None = None) -> None:
        super().__init__(message)
        self.response_body = response_body


def _redact_text(value: str, secret: str) -> str:
    return value.replace(secret, "[REDACTED]") if secret else value


def _redact_obj(value: Any, secret: str) -> Any:
    """服务端回显或异常文本也不把 API key 带入报告/归档。"""
    if not secret:
        return value
    if isinstance(value, str):
        return _redact_text(value, secret)
    if isinstance(value, dict):
        return {k: _redact_obj(v, secret) for k, v in value.items()}
    if isinstance(value, list):
        return [_redact_obj(v, secret) for v in value]
    return value


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """拒绝一切 HTTP 重定向并先校验 Location，绝不复用携带 Bearer 的请求。

    urllib 默认 RedirectHandler 会复制 Authorization 到新目标；即使限制为同源，
    重定向本身也不是诊断请求所需能力。默认 opener 中本处理器替换标准实现。
    """

    def redirect_request(  # type: ignore[override]
        self,
        req: urllib.request.Request,
        fp: Any,
        code: int,
        msg: str,
        headers: Any,
        newurl: str,
    ) -> None:
        location = headers.get("Location") if headers is not None else None
        if (
            not isinstance(location, str)
            or not location.strip()
            or any(ord(ch) < 32 or ord(ch) == 127 for ch in location)
        ):
            raise AiReportError(f"AI 接口返回 HTTP {code} 重定向，但 Location 缺失或非法；已拒绝跟随")
        try:
            target = urlsplit(urljoin(req.full_url, location.strip()))
            origin = urlsplit(req.full_url)
            valid_target = (
                target.scheme.lower() in ("http", "https")
                and bool(target.hostname)
                and target.username is None
                and target.password is None
            )
        except ValueError as exc:
            raise AiReportError(f"AI 接口返回 HTTP {code} 重定向，但 Location 无法解析；已拒绝跟随") from exc
        if not valid_target:
            raise AiReportError(f"AI 接口返回 HTTP {code} 非法重定向目标；已拒绝跟随")
        if origin.scheme.lower() == "https" and target.scheme.lower() == "http":
            raise AiReportError(f"AI 接口返回 HTTP {code} HTTPS→HTTP 降级重定向；已拒绝跟随")
        # 不创建新的 Request，从而不转发 Authorization / POST body 到任何新目标。
        raise AiReportError(
            f"AI 接口返回 HTTP {code} 重定向；已拒绝跟随（防止 Authorization 跨源或降级转发）"
        )


def utc_now_iso() -> str:
    """当前 UTC 时间的 ISO8601 字符串（秒级精度），用于归档时间戳。"""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def resolve_ai_config(
    *, model: str | None = None, api_base: str | None = None
) -> dict[str, str]:
    """合并 CLI 覆盖与环境变量，返回 {model, api_base, api_key}。

    - EPRJ3_AI_API_KEY：必填，仅从环境变量读取（不落仓库、不进日志）。
    - EPRJ3_AI_MODEL：必填，无默认值（赛事要求注明厂商与模型版本），--ai-model 可覆盖。
    - EPRJ3_AI_API_BASE：默认 https://api.openai.com/v1，--ai-api-base 可覆盖。
    缺必填项时抛 AiReportError（中文可读信息）。
    """
    provider = (os.environ.get("EPRJ3_AI_PROVIDER") or "openai").strip().lower()
    api_key = (os.environ.get("EPRJ3_AI_API_KEY") or "").strip()
    eff_model = (model or os.environ.get("EPRJ3_AI_MODEL") or "").strip()
    eff_base = (api_base or os.environ.get("EPRJ3_AI_API_BASE") or DEFAULT_API_BASE).strip()
    eff_base = eff_base.rstrip("/")

    missing: list[str] = []
    loopback = (
        (urlsplit(eff_base).hostname or "") in ("localhost", "127.0.0.1", "::1")
        and os.environ.get("EPRJ3_AI_LOCAL_NO_KEY") == "1"
    )
    if provider not in ("agy", "agy-cli") and not api_key and not loopback:
        missing.append("EPRJ3_AI_API_KEY（API 密钥，仅从环境变量读取）")
    if not eff_model:
        missing.append("EPRJ3_AI_MODEL 或 --ai-model（厂商与模型版本，赛事要求注明，无默认值）")
    if missing:
        raise AiReportError("AI 诊断配置缺失：" + "；".join(missing))
    return {"model": eff_model, "api_base": eff_base, "api_key": api_key, "provider": provider}


def _validate_api_base(api_base: str) -> None:
    """URL 安全检查：非 localhost/127.0.0.1 的 http:// 一律拒绝（要求 https）。"""
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in api_base):
        raise AiReportError("AI 接口地址无效：包含控制字符")
    parts = urlsplit(api_base)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise AiReportError(
            f"AI 接口地址无效：{api_base!r}（应为 https://host/v1 形式的 OpenAI 兼容 base url）"
        )
    if parts.username is not None or parts.password is not None:
        raise AiReportError("AI 接口地址无效：不接受内嵌用户名/密码，凭据仅通过 Authorization 头发送")
    if parts.scheme == "http" and parts.hostname.lower() not in _LOOPBACK_HTTP_HOSTS:
        raise AiReportError(
            f"AI 接口地址必须使用 https：{api_base!r}"
            "（仅 localhost / 127.0.0.1 允许 http，供本地测试）"
        )


def build_request_body(report: dict[str, Any], *, model: str) -> dict[str, Any]:
    """由体检报告确定性地构造 OpenAI /chat/completions 请求体。

    user 内容 = 工程摘要 + 体检汇总 + 问题明细（最多 50 条，超出注明截断）+ 规则目录简表。
    同一 fixture + 同一模板 → 逐字节一致的请求体，便于赛事复现归档。
    """
    proj = report.get("project") or {}
    summary = report.get("summary") or {}
    findings = report.get("findings") or []
    shown = findings[:MAX_FINDINGS_IN_PROMPT]
    truncated = len(findings) - len(shown)

    project_brief = {
        "name": proj.get("name"),
        "format": proj.get("format"),
        "files": proj.get("files") or {},
    }
    rule_catalog = [
        {
            "id": rule.get("id"),
            "name": rule.get("name"),
            "severity": rule.get("severity"),
            "enabled": rule.get("enabled", True),
        }
        for rule in DEFAULT_RULES_CONFIG["rules"].values()
    ]
    if truncated:
        findings_header = (
            f"【问题明细】（共 {len(findings)} 条，仅展示前 {len(shown)} 条，"
            f"其余 {truncated} 条已截断；未展示的问题请勿臆测）"
        )
    else:
        findings_header = f"【问题明细】（共 {len(findings)} 条，全部展示）"

    user_content = "\n".join(
        [
            "请对以下嘉立创 EDA 专业版工程体检报告做根因分析，并给出按优先级排序的修复清单。",
            "",
            "【工程摘要】",
            json.dumps(project_brief, ensure_ascii=False, indent=2),
            "",
            "【体检汇总】",
            json.dumps(summary, ensure_ascii=False, indent=2),
            "",
            findings_header,
            json.dumps(shown, ensure_ascii=False, indent=2),
            "",
            "【规则目录简表】",
            json.dumps(rule_catalog, ensure_ascii=False, indent=2),
        ]
    )
    return {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ],
        "temperature": _resolve_temperature(),
    }


def _resolve_temperature() -> float:
    """温度固定能力：EPRJ3_AI_TEMPERATURE 覆盖默认 0.2（多厂商对照矩阵用 0）。"""
    raw = os.environ.get("EPRJ3_AI_TEMPERATURE", "0.2")
    try:
        return float(raw)
    except ValueError as exc:
        raise AiReportError(f"EPRJ3_AI_TEMPERATURE 非法（应为数值）：{raw!r}") from exc


def _request_ai_analysis_agy(
    report: dict[str, Any],
    *,
    model: str,
    timeout: float = 120,
    capture: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """可选 provider：本机 Google Antigravity CLI（agy，Gemini 系）。

    与 OpenAI 通道共用同一 prompt 模板（system+user 拼接），raw IO 归档；
    agy 不存在时抛 AiReportError 由 CLI 降级。无需 API key（CLI 自带认证）。
    """
    exe = shutil.which("agy")
    if not exe:
        raise AiReportError(
            "EPRJ3_AI_PROVIDER=agy 但本机未找到 agy CLI（Google Antigravity）；"
            "请安装后重试，或改用默认 openai 兼容通道"
        )
    body = build_request_body(report, model=model or "agy-unspecified")
    prompt = body["messages"][0]["content"] + "\n\n" + body["messages"][1]["content"]
    if capture is not None:
        capture["request_body"] = {**body, "provider": "agy-cli"}
    requested_at = utc_now_iso()
    cmd = [exe, "-p", prompt, "--output-format", "json"]
    if model:
        cmd.extend(["--model", model])
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise AiReportError(f"agy CLI 超时（> {timeout:g} 秒）") from exc
    raw = (proc.stdout or "") + (("\n[stderr]\n" + proc.stderr) if proc.stderr else "")
    meta: dict[str, Any] = {}
    content = (proc.stdout or "").strip()
    try:
        payload = json.loads(proc.stdout or "")
        if isinstance(payload, dict):
            content = str(payload.get("response") or "").strip()
            meta = {
                k: payload.get(k)
                for k in ("conversation_id", "status", "duration_seconds", "num_turns", "usage")
                if payload.get(k) is not None
            }
    except ValueError:
        pass  # 旧版 CLI 纯文本输出回退
    if capture is not None:
        capture["response_body"] = {
            "provider": "agy-cli",
            "returncode": proc.returncode,
            "raw": raw,
            "adapter_meta": meta,
            "requested_model": model or "agy-unspecified",
            "returned_model": None,
            "model_identity_note": (
                "agy CLI 的 json 输出不含模型 id；身份链 = requested --model + 本机 agy models 清单 + "
                "conversation_id + CLI 版本，见 docs/ai-runs/google-adapter-identity.txt"
            ),
        }
    if proc.returncode != 0:
        raise AiReportError(f"agy CLI 退出码 {proc.returncode}：{raw[:300]}", response_body=raw)
    if meta.get("status") not in (None, "SUCCESS"):
        raise AiReportError(f"agy CLI 状态异常：{meta.get('status')}", response_body=raw)
    if not content:
        raise AiReportError("agy CLI 返回空内容", response_body=raw)
    return {
        "provider": "agy-cli",
        "model": model or "agy-unspecified",
        "api_base": "local:agy-cli",
        "content": content,
        "requested_at": requested_at,
        "adapter_meta": meta,
    }


def request_ai_analysis(
    report: dict[str, Any],
    *,
    model: str,
    api_base: str,
    api_key: str,
    timeout: float = 60,
    capture: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """POST {api_base}/chat/completions（OpenAI 协议），返回 AI 诊断结果。

    返回 {"model", "api_base", "content", "usage"(若有), "requested_at"(ISO8601 UTC)}。
    HTTP / 网络 / 超时 / 响应格式错误抛 AiReportError（中文可读信息）。
    可选 ``capture`` 字典用于 --ai-log 归档：会被写入 request_body 与
    response_body（成功为解析后的完整响应 JSON；HTTP 错误为原始响应正文）。
    """
    if timeout <= 0:
        raise AiReportError(f"AI 请求超时秒数必须为正数：{timeout!r}")
    provider = (os.environ.get("EPRJ3_AI_PROVIDER") or "openai").strip().lower()
    if provider in ("agy", "agy-cli"):
        return _request_ai_analysis_agy(report, model=model, timeout=timeout, capture=capture)
    api_base = api_base.rstrip("/")
    _validate_api_base(api_base)

    body = build_request_body(report, model=model)
    if capture is not None:
        capture["request_body"] = body
    requested_at = utc_now_iso()
    url = f"{api_base}/chat/completions"
    req = urllib.request.Request(
        url,
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers=(
            {"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"}
            if api_key
            else {"Content-Type": "application/json"}
        ),
        method="POST",
    )
    # 仅使用本项目构造、替换了 RedirectHandler 的 opener；不调用默认跟随重定向的 urlopen。
    opener = urllib.request.build_opener(_NoRedirectHandler())

    try:
        with opener.open(req, timeout=timeout) as resp:
            raw_text = resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        body_text = ""
        detail = ""
        try:
            body_text = exc.read().decode("utf-8", errors="replace")
            body_text = _redact_text(body_text, api_key)
            err_payload = json.loads(body_text)
            detail = str((err_payload.get("error") or {}).get("message") or "")
        except (ValueError, AttributeError, OSError):
            pass
        body_text = _redact_text(body_text, api_key)
        detail = _redact_text(detail, api_key)
        if capture is not None and body_text:
            capture["response_body"] = body_text
        snippet = _redact_text(detail or body_text or str(exc.reason) or "", api_key)[:300]
        raise AiReportError(
            f"AI 接口返回 HTTP {exc.code}：{snippet or '无响应正文'}",
            response_body=body_text or None,
        ) from exc
    except urllib.error.URLError as exc:
        if isinstance(exc.reason, socket.timeout):
            raise AiReportError(f"AI 请求超时（> {timeout:g} 秒）：{url}") from exc
        raise AiReportError(f"AI 接口网络错误：{_redact_text(str(exc.reason), api_key)}（{url}）") from exc
    except socket.timeout as exc:
        raise AiReportError(f"AI 请求超时（> {timeout:g} 秒）：{url}") from exc
    except OSError as exc:
        raise AiReportError(f"AI 接口连接失败：{_redact_text(str(exc), api_key)}（{url}）") from exc

    try:
        payload = json.loads(raw_text)
        content = payload["choices"][0]["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        safe_raw = _redact_text(raw_text, api_key)
        if capture is not None:
            capture["response_body"] = safe_raw
        raise AiReportError(
            f"AI 接口响应格式异常（缺少 choices[0].message.content）：{safe_raw[:300]}",
            response_body=safe_raw,
        ) from exc
    if not isinstance(content, str) or not content.strip():
        if capture is not None:
            capture["response_body"] = _redact_obj(payload, api_key)
        raise AiReportError("AI 接口返回了空内容", response_body=_redact_text(raw_text, api_key))

    if capture is not None:
        capture["response_body"] = _redact_obj(payload, api_key)
    result: dict[str, Any] = {
        "provider": "openai-compatible",
        "model": model,
        "api_base": api_base,
        "content": _redact_text(content, api_key),
        "requested_at": requested_at,
    }
    usage = payload.get("usage")
    if isinstance(usage, dict) and usage:
        result["usage"] = _redact_obj(usage, api_key)
    return result
