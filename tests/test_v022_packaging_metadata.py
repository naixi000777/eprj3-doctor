"""v0.2.2 wheel 静态元数据与稳定 PyPI 长描述门禁。

合成 wheel 仅用 tempfile + zipfile，不联网、不构建真实发行物、不依赖 PyInstaller。
负例同时覆盖 CLI ``main()`` 返回值与真实子进程退出码。
"""

from __future__ import annotations

import ast
import contextlib
import io
import os
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPTS = REPO / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import verify_pypi_metadata as vpm  # noqa: E402

try:  # Python 3.11+ 标准库；3.10 在安装验证依赖后可用 tomli。
    import tomllib as _toml
except ModuleNotFoundError:  # pragma: no cover - 由 Python 3.10 运行环境触发
    try:
        import tomli as _toml  # type: ignore[no-redef]
    except ModuleNotFoundError:  # pragma: no cover - 最小静态回退
        _toml = None  # type: ignore[assignment]


STABLE_DESCRIPTION = """# EPRJ3 Doctor

面向嘉立创 EDA 专业版 `.eprj3` 工程的离线硬件设计检查工具。

## 安装

`python -m pip install eprj3-doctor`

## 许可证

MIT License。
"""

DEFAULT_HEADERS = {
    "Metadata-Version": "2.4",
    "Name": "eprj3-doctor",
    "Version": "0.4.1",
    "Summary": "离线解析嘉立创 EDA 专业版 .eprj3 工程并输出体检报告的 CLI 工具",
    "Requires-Python": ">=3.10",
    "License": "MIT",
    "Description-Content-Type": "text/markdown; charset=UTF-8",
}


def _metadata_bytes(description: str = STABLE_DESCRIPTION, **overrides: str | None) -> bytes:
    headers = dict(DEFAULT_HEADERS)
    headers.update(overrides)
    lines = [f"{key}: {value}" for key, value in headers.items() if value is not None]
    return ("\n".join(lines) + "\n\n" + description + "\n").encode("utf-8")


def _child_env() -> dict[str, str]:
    return {**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}


class PackagingMetadataSourceTests(unittest.TestCase):
    def test_pyproject_uses_static_version_and_stable_readme(self) -> None:
        raw = (REPO / "pyproject.toml").read_text(encoding="utf-8")
        if _toml is not None:
            data = _toml.loads(raw)
            project = data["project"]
            self.assertEqual(project["name"], "eprj3-doctor")
            self.assertEqual(project["version"], "0.4.1")
            self.assertIsInstance(project["version"], str)
            self.assertEqual(project["readme"], "packaging/PYPI_README.md")
            self.assertEqual(project["requires-python"], ">=3.10")
            self.assertEqual(project["dependencies"], [])
            self.assertEqual(project["license"], {"text": "MIT"})
            dynamic = project.get("dynamic", [])
            self.assertNotIn("version", dynamic)
            self.assertNotIn("readme", dynamic)
            self.assertEqual(data["build-system"]["build-backend"], "setuptools.build_meta")
            self.assertEqual(data["tool"]["setuptools"]["packages"]["find"]["where"], ["src"])
            self.assertIn("[tool.setuptools.package-data]", raw)
        else:  # pragma: no cover - Python 3.10 且未装 tomli
            self.assertEqual(vpm._read_static_project_value(REPO / "pyproject.toml", "name"), "eprj3-doctor")
            self.assertEqual(vpm._read_static_project_value(REPO / "pyproject.toml", "version"), "0.4.1")
            self.assertRegex(raw, r'(?m)^readme = "packaging/PYPI_README\.md"$')
            self.assertNotRegex(raw, r"(?ms)^dynamic\s*=")
            self.assertIn("build-backend = \"setuptools.build_meta\"", raw)

        tree = ast.parse((REPO / "src" / "eprj3_doctor" / "__init__.py").read_text(encoding="utf-8"))
        versions = [
            ast.literal_eval(node.value)
            for node in tree.body
            if isinstance(node, ast.Assign)
            and any(isinstance(target, ast.Name) and target.id == "__version__" for target in node.targets)
        ]
        self.assertEqual(versions, ["0.4.1"])
        smoke = (REPO / "scripts" / "rc3_package_smoke.py").read_text(encoding="utf-8")
        self.assertIn('"packaging/PYPI_README.md"', smoke)
        self.assertIn("target.parent.mkdir(parents=True, exist_ok=True)", smoke)

    def test_pypi_readme_is_stable_and_covers_required_sections(self) -> None:
        readme_path = REPO / "packaging" / "PYPI_README.md"
        self.assertTrue(readme_path.is_file())
        text = readme_path.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("# EPRJ3 Doctor · 改版验收与基线回归\n"))
        for heading in ("## 主要能力", "## 安装", "## 基本用法", "## 兼容性",
                        "## 安全边界与已知限制", "## 项目链接", "## 许可证"):
            self.assertIn(heading, text)
        for phrase in ("python -m pip install eprj3-doctor", "Python 3.10",
                       "eprj3-doctor check", "eprj3-doctor test", "eprj3-doctor studio",
                       "INCONCLUSIVE", "PASS", "FAIL", "MIT License",
                       "https://github.com/naixi000777/eprj3-doctor"):
            self.assertIn(phrase, text)
        for phrase in vpm.BANNED_PHRASES:
            self.assertNotIn(phrase, text)
        for temporal_status in ("尚未", "当前阶段", "发布状态", "即将发布", "待发布"):
            self.assertNotIn(temporal_status, text)

    def test_candidate_and_windows_packaging_notes_use_v022_prerelease_wording(self) -> None:
        candidate = (REPO / "packaging" / "windows" / "docs" / "CANDIDATE.txt").read_text(encoding="utf-8")
        for phrase in ("EPRJ3 Doctor Studio 0.4.1", "未签名声明式验收预发行（unsigned prerelease）",
                       "FileVersion 0.4.1.0", "ProductVersion 0.4.1", "release-0.4.1",
                       "对应版本标识：`v0.4.1`", "随包复核范围", "未代码签名", "NotSigned",
                       "eprj3-doctor demo", "0.0005mm", "0.002mm", "E007", "E008",
                       "physical_connectivity", "opt-in"):
            self.assertIn(phrase, candidate)
        for stale in (*vpm.BANNED_PHRASES, "0.2.1", "尚未公开发布", "已公开发布",
                      "已通过独立验收"):
            self.assertNotIn(stale, candidate)
        win_readme = (REPO / "packaging" / "windows" / "README.md").read_text(encoding="utf-8")
        build_ps1 = (REPO / "packaging" / "windows" / "build.ps1").read_text(encoding="utf-8")
        for text in (win_readme, build_ps1):
            self.assertIn("0.4.1", text)
            self.assertNotIn("0.2.1", text)
        for phrase in ("release-0.4.1", "FileVersion=<core>.0", "当前 0.4.1.0",
                       "ProductVersion=<core>", "当前 0.4.1", "0.4.1 未签名"):
            self.assertIn(phrase, win_readme)
        self.assertTrue(all(ord(ch) < 128 for ch in build_ps1))


class PackagingMetadataWheelTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="eprj3-v022-meta-")
        self.tmp = Path(self._tmp.name)
        self._seq = 0

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _make_wheel(
        self,
        *,
        description: str = STABLE_DESCRIPTION,
        headers: dict[str, str | None] | None = None,
        raw_metadata: bytes | None = None,
        write_metadata: bool = True,
    ) -> Path:
        self._seq += 1
        wheel = self.tmp / f"eprj3_doctor-0.4.1-py3-none-any-{self._seq}.whl"
        metadata = raw_metadata if raw_metadata is not None else _metadata_bytes(description, **(headers or {}))
        with zipfile.ZipFile(wheel, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr(
                "eprj3_doctor-0.4.1.dist-info/WHEEL",
                "Wheel-Version: 1.0\nGenerator: synthetic\nRoot-Is-Purelib: true\nTag: py3-none-any\n",
            )
            if write_metadata:
                archive.writestr("eprj3_doctor-0.4.1.dist-info/METADATA", metadata)
            archive.writestr("eprj3_doctor/__init__.py", '__version__ = "0.4.1"\n')
        return wheel

    def _run_main(self, args: list[str]) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            rc = vpm.main(args)
        return rc, out.getvalue()

    def _run_cli(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPTS / "verify_pypi_metadata.py"), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=_child_env(),
            check=False,
        )

    def test_valid_synthetic_wheel_passes_in_process_and_cli(self) -> None:
        wheel = self._make_wheel()
        rc, output = self._run_main([str(wheel)])
        self.assertEqual(rc, 0, output)
        self.assertIn("[PASS]", output)
        self.assertIn("Name=eprj3-doctor Version=0.4.1", output)
        self.assertIn("License=MIT", output)
        self.assertRegex(output, r"Description=\d+ chars")

        proc = self._run_cli(str(wheel))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("[PASS]", proc.stdout)
        rc_dir, output_dir = self._run_main([str(self.tmp)])
        self.assertEqual(rc_dir, 0, output_dir)

    def test_each_banned_phrase_in_description_returns_nonzero(self) -> None:
        for phrase in vpm.BANNED_PHRASES:
            with self.subTest(phrase=phrase):
                wheel = self._make_wheel(description=f"稳定说明。\n\n{phrase}\n")
                rc, output = self._run_main([str(wheel)])
                self.assertEqual(rc, 1, output)
                self.assertIn(phrase, output)
                proc = self._run_cli(str(wheel))
                self.assertNotEqual(proc.returncode, 0)
                self.assertIn(phrase, proc.stdout)
                self.assertIn("禁用发布状态措辞", proc.stdout)

    def test_wrapped_banned_phrase_in_description_is_still_detected(self) -> None:
        for description in ("状态：HEAD\n仍为草案", "状态：HEAD 仍为草案", "待\u3000上传"):
            with self.subTest(description=description):
                wheel = self._make_wheel(description=description)
                rc, output = self._run_main([str(wheel)])
                self.assertEqual(rc, 1, output)

    def test_banned_phrase_in_header_returns_nonzero(self) -> None:
        wheel = self._make_wheel(headers={"Summary": "离线体检工具（待上传）"})
        rc, output = self._run_main([str(wheel)])
        self.assertEqual(rc, 1, output)
        self.assertIn("METADATA 头", output)
        self.assertEqual(self._run_cli(str(wheel)).returncode, 1)

    def test_base64_transfer_encoded_description_is_decoded_and_scanned(self) -> None:
        import base64

        encoded = base64.encodebytes("稳定说明。\n\n尚未发布\n".encode("utf-8")).decode("ascii")
        raw = _metadata_bytes(description="")
        raw = raw.replace(
            b"Description-Content-Type: text/markdown; charset=UTF-8\n",
            b"Description-Content-Type: text/markdown; charset=UTF-8\nContent-Transfer-Encoding: base64\n",
        )
        wheel = self._make_wheel(raw_metadata=raw + encoded.encode("ascii"))
        rc, output = self._run_main([str(wheel)])
        self.assertEqual(rc, 1, output)
        self.assertIn("尚未发布", output)

    def test_missing_or_empty_description_returns_nonzero(self) -> None:
        empty = self._make_wheel(description="")
        rc, output = self._run_main([str(empty)])
        self.assertEqual(rc, 1, output)
        self.assertIn("Description 正文为空", output)

        no_content_type = self._make_wheel(headers={"Description-Content-Type": None})
        rc, output = self._run_main([str(no_content_type)])
        self.assertEqual(rc, 1, output)
        self.assertIn("Description-Content-Type", output)

    def test_required_metadata_and_expected_version_are_checked(self) -> None:
        wrong_version = self._make_wheel(headers={"Version": "0.2.1"})
        rc, output = self._run_main([str(wrong_version)])
        self.assertEqual(rc, 1, output)
        self.assertIn("Version 不符", output)

        wheel = self._make_wheel()
        rc, output = self._run_main([str(wheel), "--expected-version", "0.2.1"])
        self.assertEqual(rc, 1, output)
        rc, output = self._run_main([str(wheel), "--expected-name", "other-project"])
        self.assertEqual(rc, 1, output)

        for name in ("Summary", "Requires-Python", "License", "Description-Content-Type", "Name"):
            with self.subTest(missing=name):
                broken = self._make_wheel(headers={name: None})
                rc, output = self._run_main([str(broken)])
                self.assertEqual(rc, 1, output)
                self.assertIn(name, output)

    def test_bad_archives_missing_metadata_and_bad_inputs_return_nonzero(self) -> None:
        no_metadata = self._make_wheel(write_metadata=False)
        rc, output = self._run_main([str(no_metadata)])
        self.assertEqual(rc, 1, output)
        self.assertIn("METADATA", output)

        corrupt = self.tmp / "corrupt.whl"
        corrupt.write_bytes(b"this is not a zip archive")
        rc, output = self._run_main([str(corrupt)])
        self.assertEqual(rc, 1, output)
        self.assertIn("ZIP 损坏", output)

        empty_dir = self.tmp / "empty"
        empty_dir.mkdir()
        rc, output = self._run_main([str(empty_dir)])
        self.assertEqual(rc, 1, output)
        rc, output = self._run_main([str(self.tmp / "missing.whl")])
        self.assertEqual(rc, 1, output)
        self.assertEqual(self._run_cli(str(corrupt)).returncode, 1)


if __name__ == "__main__":
    unittest.main()
