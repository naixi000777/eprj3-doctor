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
import socket
import urllib.error
import urllib.request
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlsplit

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
    api_key = (os.environ.get("EPRJ3_AI_API_KEY") or "").strip()
    eff_model = (model or os.environ.get("EPRJ3_AI_MODEL") or "").strip()
    eff_base = (api_base or os.environ.get("EPRJ3_AI_API_BASE") or DEFAULT_API_BASE).strip()
    eff_base = eff_base.rstrip("/")

    missing: list[str] = []
    if not api_key:
        missing.append("EPRJ3_AI_API_KEY（API 密钥，仅从环境变量读取）")
    if not eff_model:
        missing.append("EPRJ3_AI_MODEL 或 --ai-model（厂商与模型版本，赛事要求注明，无默认值）")
    if missing:
        raise AiReportError("AI 诊断配置缺失：" + "；".join(missing))
    return {"model": eff_model, "api_base": eff_base, "api_key": api_key}


def _validate_api_base(api_base: str) -> None:
    """URL 安全检查：非 localhost/127.0.0.1 的 http:// 一律拒绝（要求 https）。"""
    parts = urlsplit(api_base)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise AiReportError(
            f"AI 接口地址无效：{api_base!r}（应为 https://host/v1 形式的 OpenAI 兼容 base url）"
        )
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
        "temperature": 0.2,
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
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw_text = resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        body_text = ""
        detail = ""
        try:
            body_text = exc.read().decode("utf-8", errors="replace")
            err_payload = json.loads(body_text)
            detail = str((err_payload.get("error") or {}).get("message") or "")
        except (ValueError, AttributeError, OSError):
            pass
        if capture is not None and body_text:
            capture["response_body"] = body_text
        snippet = (detail or body_text or str(exc.reason) or "")[:300]
        raise AiReportError(
            f"AI 接口返回 HTTP {exc.code}：{snippet or '无响应正文'}",
            response_body=body_text or None,
        ) from exc
    except urllib.error.URLError as exc:
        if isinstance(exc.reason, socket.timeout):
            raise AiReportError(f"AI 请求超时（> {timeout:g} 秒）：{url}") from exc
        raise AiReportError(f"AI 接口网络错误：{exc.reason}（{url}）") from exc
    except socket.timeout as exc:
        raise AiReportError(f"AI 请求超时（> {timeout:g} 秒）：{url}") from exc
    except OSError as exc:
        raise AiReportError(f"AI 接口连接失败：{exc}（{url}）") from exc

    try:
        payload = json.loads(raw_text)
        content = payload["choices"][0]["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        if capture is not None:
            capture["response_body"] = raw_text
        raise AiReportError(
            f"AI 接口响应格式异常（缺少 choices[0].message.content）：{raw_text[:300]}",
            response_body=raw_text,
        ) from exc
    if not isinstance(content, str) or not content.strip():
        if capture is not None:
            capture["response_body"] = payload
        raise AiReportError("AI 接口返回了空内容", response_body=raw_text)

    if capture is not None:
        capture["response_body"] = payload
    result: dict[str, Any] = {
        "model": model,
        "api_base": api_base,
        "content": content,
        "requested_at": requested_at,
    }
    usage = payload.get("usage")
    if isinstance(usage, dict) and usage:
        result["usage"] = usage
    return result
