# -*- coding: utf-8 -*-
"""生成发行包 THIRD_PARTY_NOTICES.txt：核心 MIT + fixture 署名 + 构建/宿主依赖许可。

用法：python make_notices.py <输出路径> [构建venv的site-packages目录]
第二参数缺省为 packaging/windows/.venv/Lib/site-packages；整合阶段构建 venv
位于 lab 时由 build.ps1 显式传入。
"""
from __future__ import annotations

import sys
from email.parser import Parser
from pathlib import Path

WIN = Path(__file__).resolve().parent
REPO = WIN.parents[1]
VENV_SP = Path(sys.argv[2]) if len(sys.argv) > 2 else WIN / ".venv" / "Lib" / "site-packages"

BUILD_DEPS = [
    ("pyinstaller", "构建打包（生成的应用可独立分发，不受 PyInstaller GPL 传染）"),
    ("pyinstaller_hooks_contrib", "PyInstaller 官方钩子集"),
    ("pywebview", "WebView2 独立窗口宿主"),
    ("pythonnet", "pywebview EdgeChromium 后端 .NET 互操作"),
    ("clr_loader", "pythonnet CLR 运行时加载"),
    ("cffi", "clr_loader 依赖"),
    ("pycparser", "cffi 依赖"),
    ("proxy_tools", "pywebview 依赖"),
    ("bottle", "pywebview 依赖（本发行版未启用其 HTTP 服务）"),
    ("altgraph", "PyInstaller 依赖"),
    ("pefile", "PyInstaller 依赖"),
    ("pywin32_ctypes", "PyInstaller 依赖"),
    ("packaging", "PyInstaller 依赖"),
    ("typing_extensions", "pythonnet 依赖"),
    ("pillow", "仅构建期图标生成；不进入运行时"),
    ("tkinterdnd2", "浏览器模式控制台拖放（内嵌 tkdnd）"),
]


def meta_license(name: str) -> tuple[str, str]:
    for d in VENV_SP.glob(f"{name}-*.dist-info"):
        meta = d / "METADATA"
        if not meta.is_file():
            continue
        msg = Parser().parsestr(meta.read_text(encoding="utf-8", errors="replace"))
        ver = msg.get("Version", "?")
        lic = msg.get("License-Expression") or msg.get("License") or ""
        if not lic:
            classifiers = [c for c in msg.get_all("Classifier", []) if c.startswith("License ::")]
            lic = "; ".join(c.split("::")[-1].strip() for c in classifiers)
        lic = " ".join(lic.split())
        if len(lic) > 200:
            lic = lic[:200] + "…（全文见包内 LICENSE）"
        return ver, lic
    return "?", "未找到"


def license_file(name: str) -> str | None:
    for pat in (f"{name}/LICENSE*", f"{name}/license*", f"{name}/COPYING*"):
        for p in VENV_SP.glob(pat):
            if p.is_file():
                return p.read_text(encoding="utf-8", errors="replace")
    for d in VENV_SP.glob(f"{name}-*.dist-info"):
        for p in d.glob("LICENSE*"):
            if p.is_file():
                return p.read_text(encoding="utf-8", errors="replace")
        lic_dir = d / "licenses"
        if lic_dir.is_dir():
            for p in lic_dir.glob("*"):
                if p.is_file():
                    return p.read_text(encoding="utf-8", errors="replace")
    return None


def main(out: Path) -> None:
    parts = []
    parts.append("EPRJ3 Doctor Studio — Windows x64 便携版 第三方声明\n")
    parts.append("=" * 64 + "\n")
    parts.append("一、核心产品\n")
    parts.append("eprj3-doctor / EPRJ3 Doctor Studio：MIT License\n")
    parts.append((REPO / "LICENSE").read_text(encoding="utf-8") + "\n")
    parts.append("二、演示样例（samples/）\n")
    parts.append((WIN / "docs" / "SAMPLES_NOTICE.md").read_text(encoding="utf-8") + "\n")
    parts.append("三、构建与窗口宿主依赖（随 _internal 分发或仅构建期使用）\n")
    for name, role in BUILD_DEPS:
        ver, lic = meta_license(name)
        parts.append(f"\n### {name} {ver} — {role}\n许可证：{lic}\n")
        lf = license_file(name)
        if lf:
            parts.append(lf.strip() + "\n")
    parts.append("\n四、运行时说明\n")
    parts.append("核心引擎（eprj3_doctor）仅使用 Python 标准库，零第三方运行时依赖。\n"
                 "WebView2 运行时由 Windows 系统提供（Win11 自带；缺失时自动回退 Edge 应用窗口/默认浏览器）。\n"
                 "tkdnd 由 tkinterdnd2 内嵌分发（许可见其包内 license）。\n")
    out.write_text("\n".join(parts), encoding="utf-8")
    print(f"[notices] {out} ({out.stat().st_size} bytes)")


if __name__ == "__main__":
    main(Path(sys.argv[1]))