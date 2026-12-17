# -*- coding: utf-8 -*-
"""工程状态持有器：加载/切换/重载 StudioState，原始工程只读。

StudioState 来自 RC3 核心（不重写解析器/规则/测试引擎）。
本层只做：路径校验、友好中文错误、并发加载串行化、最近工程记录。
"""
from __future__ import annotations

import json
import threading
import time
from pathlib import Path

from eprj3_doctor.studio import StudioState

from . import appinfo


class ProjectError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message

    def to_dict(self) -> dict:
        return {"error": self.code, "message": self.message}


class _StateProxy:
    """转发到当前 StudioState；供 RC3 studio handler 闭包使用。"""

    def __init__(self, holder: "StateHolder"):
        self._holder = holder

    def __getattr__(self, name):
        state = self._holder.current
        if state is None:
            raise ProjectError("no_project", "尚未打开工程")
        return getattr(state, name)


def _validate_project_dir(path: str | Path) -> Path:
    p = Path(path).expanduser()
    try:
        p = p.resolve()
    except OSError as exc:
        raise ProjectError("bad_path", f"路径无法解析：{exc}")
    if not p.exists():
        raise ProjectError("not_found", f"路径不存在：{p.name or str(p)}")
    if not p.is_dir():
        raise ProjectError("not_directory", "请选择 .eprj3 工程文件夹，而不是单个文件")
    if not any(p.glob("*.eprj3")):
        raise ProjectError("unsupported_format", "该文件夹不是受支持的 .eprj3 工程（缺少 .eprj3 索引文件）")
    return p


def _validate_json_file(path: str | Path, kind: str) -> Path:
    p = Path(path).expanduser().resolve()
    if not p.is_file():
        raise ProjectError("file_missing", f"{kind}文件不存在：{p.name}")
    if p.suffix.lower() != ".json":
        raise ProjectError("bad_file_type", f"{kind}需要 .json 文件")
    try:
        json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ProjectError("bad_json", f"{kind}文件无法读取或不是合法 JSON：{exc}")
    return p


class StateHolder:
    def __init__(self):
        self.current: StudioState | None = None
        self.meta: dict = {}
        self.proxy = _StateProxy(self)
        self._load_lock = threading.Lock()
        self._meta_lock = threading.Lock()
        self.loading = False
        self.last_error: dict | None = None
        self.open_count = 0

    # -- 最近工程 ----------------------------------------------------------
    def _recents_file(self) -> Path:
        return appinfo.data_dir() / "recents.json"

    def recents(self) -> list[dict]:
        try:
            data = json.loads(self._recents_file().read_text(encoding="utf-8"))
            return [r for r in data if isinstance(r, dict) and r.get("path")][:12]
        except (OSError, json.JSONDecodeError):
            return []

    def _push_recent(self, path: Path, name: str | None):
        items = [r for r in self.recents() if r.get("path") != str(path)]
        items.insert(0, {"path": str(path), "name": name or path.name,
                         "opened_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")})
        try:
            self._recents_file().write_text(json.dumps(items[:12], ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError:
            pass

    def clear_recents(self) -> dict:
        try:
            self._recents_file().unlink(missing_ok=True)
        except OSError:
            pass
        return {"ok": True}

    # -- 打开 / 重载 -------------------------------------------------------
    def open(self, path: str | Path, *, compare: str | Path | None = None,
             spec: str | Path | None = None, baseline: str | Path | None = None,
             config: str | Path | None = None, profile: str | None = None,
             source: str = "user", demo_case: str | None = None) -> dict:
        if not self._load_lock.acquire(timeout=180):
            raise ProjectError("busy", "工程加载进行中，请稍后再试")
        try:
            self.loading = True
            self.last_error = None
            p = _validate_project_dir(path)
            c = _validate_project_dir(compare) if compare else None
            spec_p = _validate_json_file(spec, "测试规格") if spec else None
            bl_p = _validate_json_file(baseline, "基线") if baseline else None
            cfg_p = _validate_json_file(config, "规则配置") if config else None
            t0 = time.monotonic()
            try:
                state = StudioState(p, compare=c, spec_path=spec_p, baseline_path=bl_p,
                                    profile=profile, config_path=cfg_p)
            except FileNotFoundError as exc:
                raise ProjectError("parse_missing", f"工程文件缺失：{exc}")
            except (ValueError, json.JSONDecodeError) as exc:
                raise ProjectError("parse_error", f"工程解析失败：{exc}")
            except Exception as exc:  # 解析器内部异常 → 友好降级，不崩溃
                raise ProjectError("parse_error", f"工程解析异常：{type(exc).__name__}: {exc}")
            elapsed = time.monotonic() - t0
            with self._meta_lock:
                self.current = state
                self.open_count += 1
                self.meta = {
                    "project_path": str(p), "compare_path": str(c) if c else None,
                    "spec_path": str(spec_p) if spec_p else None,
                    "baseline_path": str(bl_p) if bl_p else None,
                    "config_path": str(cfg_p) if cfg_p else None,
                    "profile": profile, "source": source, "demo_case": demo_case,
                    "project_name": state.before_ir.get("project", {}).get("name") or p.name,
                    "mode": "compare" if c else "single",
                    "load_seconds": round(elapsed, 3),
                    "parse_warnings": len(state.before_ir.get("parse_warnings", [])),
                    "opened_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                    "generation": self.open_count,
                }
            if source == "user":
                self._push_recent(p, self.meta["project_name"])
            return {"ok": True, "meta": dict(self.meta)}
        except ProjectError as exc:
            self.last_error = exc.to_dict()
            raise
        finally:
            self.loading = False
            self._load_lock.release()

    def reload(self) -> dict:
        with self._meta_lock:
            meta = dict(self.meta)
        if not meta.get("project_path"):
            raise ProjectError("no_project", "尚未打开工程")
        return self.open(meta["project_path"], compare=meta.get("compare_path"),
                         spec=meta.get("spec_path"), baseline=meta.get("baseline_path"),
                         config=meta.get("config_path"), profile=meta.get("profile"),
                         source=meta.get("source", "user"), demo_case=meta.get("demo_case"))

    def summary(self) -> dict:
        with self._meta_lock:
            meta = dict(self.meta)
        return {
            "loaded": self.current is not None,
            "loading": self.loading,
            "meta": meta,
            "last_error": self.last_error,
        }
