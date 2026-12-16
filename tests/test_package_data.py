"""P0-1 打包回归守卫：确保 studio_static 前端资源随包分发。

完整 wheel 构建/净室安装/浏览器冒烟见 scripts/rc3_package_smoke.py + rc3_package_browser.mjs。
本测试做快速静态守卫：pyproject package-data 配置 + 模块相对资源齐全。
"""
from __future__ import annotations

import unittest
from pathlib import Path

import eprj3_doctor

REPO = Path(__file__).resolve().parents[1]
STATIC = Path(eprj3_doctor.__file__).parent / "studio_static"


class PackageDataTest(unittest.TestCase):
    def test_pyproject_declares_package_data(self):
        text = (REPO / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn("[tool.setuptools.package-data]", text)
        self.assertIn("studio_static", text)
        for ext in ("*.html", "*.js", "*.css"):
            self.assertIn(ext, text)

    def test_static_resources_present_next_to_module(self):
        for name in ("index.html", "app.js", "canvas.js", "style.css"):
            self.assertTrue((STATIC / name).is_file(), f"缺少前端资源 {name}")

    def test_index_references_assets(self):
        html = (STATIC / "index.html").read_text(encoding="utf-8")
        self.assertIn("/static/app.js", html)
        self.assertIn("/static/style.css", html)

    def test_studio_static_dir_constant_matches(self):
        from eprj3_doctor import studio
        self.assertEqual(studio._STATIC_DIR.resolve(), STATIC.resolve())


if __name__ == "__main__":
    unittest.main()