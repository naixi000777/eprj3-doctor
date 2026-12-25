"""FIX-20/21/38 扩展契约：单一报告源、覆盖披露、Apache-2.0 内嵌、真实编译产物回归。"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import unittest
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
EXT = REPO_ROOT / "extensions" / "lceda"


def _read(rel: str) -> str:
    return (EXT / rel).read_text(encoding="utf-8")


def _ts_array(source: str, name: str) -> list[str]:
    match = re.search(rf"export const {re.escape(name)}(?:\s*:[^=]+)?\s*=\s*\[(.*?)\];", source, re.S)
    if not match:
        raise AssertionError(f"missing exported array {name}")
    return re.findall(r"'([^']+)'", match.group(1))


class ExtensionFixContractTest(unittest.TestCase):
    def test_package_gate_builds_and_lints_key_files(self) -> None:
        pkg = json.loads(_read("package.json"))
        scripts = pkg["scripts"]
        for name in ("build", "verify", "test", "test:fix", "test:browser", "test:mutation", "lint:key"):
            self.assertIn(name, scripts, f"missing package script: {name}")
        self.assertIn("scripts/prepare-licenses.mjs", scripts["build"])
        self.assertIn("npm run panel", scripts["build"])
        self.assertIn("./scripts/build-panel.mjs", scripts["panel"])
        self.assertIn("./build/packaged.ts", scripts["build"])
        self.assertIn("npm run build", scripts["verify"])
        self.assertIn("npm test", scripts["verify"])
        self.assertIn("npm run lint:key", scripts["verify"])
        self.assertEqual(
            scripts["test"],
            "npm run test:legacy && npm run test:fix && npm run test:browser && npm run test:mutation",
        )
        key_files = scripts["lint:key"].split()
        for required in (
            "src/index.ts",
            "src/panel-entry.ts",
            "src/doctor/bridge.ts",
            "src/doctor/checks.ts",
            "src/doctor/collect.ts",
            "src/doctor/inspect.ts",
            "src/doctor/handoff.ts",
            "tests/run_fix_regression.mjs",
            "tests/browser_fix_regression.mjs",
            "tests/mutation_check.mjs",
        ):
            self.assertIn(required, key_files)
        self.assertIn("playwright-core", pkg["devDependencies"])
        self.assertEqual(pkg["version"], "0.4.0")
        self.assertEqual(json.loads(_read("extension.json"))["version"], "0.4.0")
        lock = json.loads(_read("package-lock.json"))
        self.assertEqual(lock["version"], pkg["version"])
        self.assertEqual(lock["packages"][""]["version"], pkg["version"])
        self.assertEqual(lock["packages"][""]["devDependencies"], pkg["devDependencies"])
        self.assertEqual(lock["packages"]["node_modules/playwright-core"]["version"], "1.66.0")
        ci_path = REPO_ROOT / ".github" / "workflows" / "ci.yml"
        if ci_path.is_file():
            ci = ci_path.read_text(encoding="utf-8")
            self.assertIn("extension-verification:", ci)
            self.assertIn("working-directory: extensions/lceda", ci)
            self.assertIn("npm ci", ci)
            self.assertIn("npm run verify", ci)

    def test_menu_and_iframe_share_one_report_source(self) -> None:
        index = _read("src/index.ts")
        panel = _read("src/panel-entry.ts")
        inspect = _read("src/doctor/inspect.ts")
        checks = _read("src/doctor/checks.ts")
        # 入口只做去向处理/渲染，不允许再声明另一套物料/报告重算逻辑。
        self.assertNotIn("function materialFindings", index)
        self.assertNotIn("function materialFindings", panel)
        self.assertNotIn("runChecks(", panel)
        self.assertNotIn("buildReport(", panel)
        self.assertIn("from './doctor/inspect'", index)
        self.assertIn("from './doctor/inspect'", panel)
        for fn in (
            "inspectCurrentPcb",
            "inspectMaterials",
            "inspectSelected",
            "inspectProject",
            "inspectMode",
        ):
            self.assertIn(f"export async function {fn}", inspect)
        self.assertIn("export function materialFindings", checks)
        self.assertIn("procurement_identity_incomplete", checks)
        self.assertIn("!c.supplierId", checks)
        self.assertIn("!c.manufacturerId", checks)
        # 交接报告原样渲染；交接失败回退到同一 inspectMode，而非另一套算法。
        self.assertIn("openResultPanel(mode, report)", index)
        self.assertIn("stashReportHandoff(mode, report)", _read("src/doctor/panel.ts"))
        self.assertIn("takeReportHandoff(mode)", panel)
        self.assertIn("inspectMode(mode)", panel)
        # 多板每板必须经共享 collectBoardComponents（open→wait→回读 UUID→getAll）。
        self.assertIn("collectBoardComponents(b)", inspect)
        collect = _read("src/doctor/collect.ts")
        self.assertIn("await eda.dmt_EditorControl.openDocument(board.pcbUuid)", collect)
        self.assertIn("await eda.dmt_EditorControl.waitForDocumentReady(tabId, BOARD_READY_TIMEOUT_MS)", collect)
        self.assertIn("doc.uuid !== board.pcbUuid", collect)
        self.assertIn("return collectPcbComponents(board.pcbUuid)", collect)
        # 零发现只有在范围完整且 checked 时才 passed。
        self.assertIn("const passed = conclusion === 'passed'", checks)
        self.assertIn("const checked = opts?.checked ??", checks)
        self.assertIn("const complete = opts?.complete ??", checks)

    def test_coverage_disclosure_matches_python_eleven_categories(self) -> None:
        checks = _read("src/doctor/checks.ts")
        all_ids = _ts_array(checks, "PYTHON_RULE_IDS")
        covered = _ts_array(checks, "PYTHON_RULES_COVERED")
        extension_only = _ts_array(checks, "EXTENSION_RULE_IDS")
        self.assertEqual(all_ids, ["E001", "E002", "E003", "E004", "E005", "E006", "W001", "W002", "W003", "W004", "W005", "E007", "E008"])
        self.assertEqual(len(all_ids), 13)
        self.assertEqual(covered, ["E002", "W002", "E003"])
        self.assertEqual(extension_only, ["MATERIAL"])
        self.assertTrue(set(covered) <= set(all_ids))
        self.assertTrue(set(extension_only).isdisjoint(all_ids))
        not_run_block = re.search(r"export const RULES_NOT_RUN = \[(.*?)\];", checks, re.S)
        self.assertIsNotNone(not_run_block)
        not_run_ids = re.findall(r"ruleId:\s*'([^']+)'", not_run_block.group(1))
        normalized = {rid.split("-", 1)[0] for rid in not_run_ids}
        expected_missing = set(all_ids) - set(covered)
        self.assertEqual(len(not_run_ids), 10)
        self.assertEqual(normalized, expected_missing)
        self.assertTrue({"E004", "E007", "E008", "W004", "W005"} <= normalized)
        self.assertEqual(len(covered) + len(not_run_ids), 13)
        panel = _read("src/panel-entry.ts")
        for token in ("仅覆盖轻量子集", "PYTHON_RULE_IDS.length", "PYTHON_RULES_COVERED.join", "未覆盖 ${RULES_NOT_RUN.length} 项"):
            self.assertIn(token, panel)
        self.assertIn("INCONCLUSIVE", panel)
        self.assertIn("检查未完整完成或未通过", panel)
        limitations = _read("docs/KNOWN_LIMITATIONS.md")
        for rid in ("E004", "E007", "E008", "W004", "W005"):
            self.assertIn(rid, limitations)
        self.assertIn("13 个规则类别", limitations)

    def test_apache_full_text_is_embedded_in_packaged_eext(self) -> None:
        license_rel = "LICENSES/Apache-2.0.txt"
        license_path = EXT / license_rel
        notice_path = EXT / "THIRD_PARTY_NOTICES.md"
        self.assertTrue(license_path.is_file())
        self.assertTrue(notice_path.is_file())
        markers = (
            "Apache License",
            "Version 2.0, January 2004",
            "TERMS AND CONDITIONS FOR USE, REPRODUCTION, AND DISTRIBUTION",
            "END OF TERMS AND CONDITIONS",
            "Copyright [2024] JLCEDA",
        )
        license_bytes = license_path.read_bytes()
        allowed_sha256 = "4822eb00dda345a406cc96b8dc352f5d851c5fb216c0fcc14190a107b56222e4"
        self.assertEqual(len(license_bytes), 10882)
        self.assertEqual(hashlib.sha256(license_bytes).hexdigest(), allowed_sha256)
        license_text = license_bytes.decode("utf-8")
        for marker in markers:
            self.assertIn(marker, license_text)
        notice_text = notice_path.read_text(encoding="utf-8")
        for required in (
            license_rel,
            "easyeda-api-sdk",
            "1.6.32",
            "4a474e7299f604e636ec97c11627cd5b69bf64b3",
            "Modified by EPRJ3 Doctor contributors",
            "build/utils.ts",
            "build/packaged.ts",
        ):
            self.assertIn(required, notice_text)
        prepare = _read("scripts/prepare-licenses.mjs")
        self.assertIn(license_rel, prepare)
        self.assertIn(allowed_sha256, prepare)
        packaged = _read("build/packaged.ts")
        for required in ("THIRD_PARTY_NOTICES.md", license_rel):
            self.assertIn(required, packaged)
        for modified in ("build/utils.ts", "build/packaged.ts"):
            self.assertIn("Modified by EPRJ3 Doctor contributors", _read(modified))
            self.assertIn("4a474e7299f604e636ec97c11627cd5b69bf64b3", _read(modified))
        eexts = sorted((EXT / "build" / "dist").glob("eprj3-doctor_v*.eext"), key=lambda p: p.stat().st_mtime)
        if not eexts or not (EXT / "dist" / "index.js").is_file() or not (EXT / "iframe" / "doctor.html").is_file():
            self.skipTest("extension not built yet; run build in extensions/lceda")
        current_version = json.loads(_read("extension.json"))["version"]
        eext = EXT / "build" / "dist" / f"eprj3-doctor_v{current_version}.eext"
        self.assertTrue(eext.is_file(), f"expected newly built {current_version} package: {eext}")
        with zipfile.ZipFile(eext) as archive:
            names = archive.namelist()
            self.assertNotIn("licenses/Apache-2.0-easyeda-api-sdk.txt", names)
            for required in ("LICENSE", "THIRD_PARTY_NOTICES.md", license_rel):
                self.assertIn(required, names)
                self.assertTrue(archive.read(required).strip())
            embedded_bytes = archive.read(license_rel)
            self.assertEqual(len(embedded_bytes), 10882)
            self.assertEqual(hashlib.sha256(embedded_bytes).hexdigest(), allowed_sha256)
            embedded = embedded_bytes.decode("utf-8")
            for marker in markers:
                self.assertIn(marker, embedded)
            self.assertEqual(embedded.replace("\r\n", "\n"), license_text.replace("\r\n", "\n"))
        panel_html = _read("iframe/doctor.html")
        self.assertIn("<script>", panel_html)
        self.assertNotIn('<script src="panel.js"></script>', panel_html)
        self.assertIn("procurement_identity_incomplete", panel_html)
        self.assertIn("waitForDocumentReady", panel_html)
        menu_js = _read("dist/index.js")
        self.assertIn("waitForDocumentReady", menu_js)
        self.assertIn("procurement_identity_incomplete", menu_js)

    def _run_node(self, script: str, evidence_name: str, timeout: int = 120) -> dict:
        node = shutil.which("node")
        if not node:
            self.skipTest("node executable not available")
        env = dict(os.environ)
        env["EPRJ3_EVIDENCE_NAME"] = evidence_name
        for key in ("EPRJ3_MENU_ARTIFACT", "EPRJ3_PANEL_ARTIFACT"):
            env.pop(key, None)
        proc = subprocess.run(
            [node, str(EXT / "tests" / script)],
            cwd=str(EXT),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
        evidence_path = EXT / "tests" / "build" / "evidence" / evidence_name
        if proc.returncode != 0:
            self.fail(f"{script} failed rc={proc.returncode}\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
        self.assertTrue(evidence_path.is_file(), f"missing evidence {evidence_path}")
        return json.loads(evidence_path.read_text(encoding="utf-8"))

    def test_compiled_menu_regression_all_green(self) -> None:
        if not (EXT / "dist" / "index.js").is_file():
            self.skipTest("extension dist/index.js not built")
        evidence = self._run_node("run_fix_regression.mjs", "root-menu-regression.json", timeout=90)
        self.assertTrue(evidence["allPass"])
        self.assertGreaterEqual(evidence["total"], 26)
        self.assertEqual(evidence["passed"], evidence["total"])
        names = [r["name"] for r in evidence["results"]]
        self.assertTrue(any("FIX-21 checkProject 双板 80ms" in n for n in names))
        self.assertTrue(any("FIX-21 部分超时" in n for n in names))
        self.assertTrue(any("FIX-20 零选中" in n for n in names))
        self.assertTrue(any("FIX-20 缺 supplierId" in n for n in names))
        self.assertTrue(any("FIX-20 缺 manufacturerId" in n for n in names))
        self.assertTrue(any("FIX-20 完整身份正常" in n for n in names))

    def test_compiled_iframe_browser_regression_all_green(self) -> None:
        if not (EXT / "iframe" / "doctor.html").is_file():
            self.skipTest("extension iframe artifact not built")
        node = shutil.which("node")
        if not node:
            self.skipTest("node executable not available")
        # 浏览器回归的 devDependency 仅在扩展 npm ci 后存在；离线/裸检出条件跳过，不把缺模块当产品失败。
        probe = subprocess.run(
            [node, "--input-type=module", "-e", "import('playwright-core').then(() => process.exit(0)).catch(() => process.exit(1))"],
            cwd=str(EXT),
            capture_output=True,
            text=True,
            timeout=30,
        )
        if probe.returncode != 0:
            self.skipTest("playwright-core not installed; run npm ci in extensions/lceda to enable real-browser regression")
        env = dict(os.environ)
        env["EPRJ3_EVIDENCE_NAME"] = "root-browser-regression.json"
        env.pop("EPRJ3_MENU_ARTIFACT", None)
        env.pop("EPRJ3_PANEL_ARTIFACT", None)
        proc = subprocess.run(
            [node, str(EXT / "tests" / "browser_fix_regression.mjs")],
            cwd=str(EXT),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
        )
        if proc.returncode != 0 and ("ERR_MODULE_NOT_FOUND" in proc.stderr or "Cannot find package 'playwright-core'" in proc.stderr):
            self.skipTest("playwright-core unavailable in this offline environment")
        if proc.returncode == 2 and "failed to launch" in proc.stderr:
            self.skipTest(f"local Chrome/Chromium unavailable: {proc.stderr.strip()}")
        if proc.returncode != 0:
            self.fail(f"browser_fix_regression.mjs failed rc={proc.returncode}\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
        evidence = json.loads((EXT / "tests" / "build" / "evidence" / "root-browser-regression.json").read_text(encoding="utf-8"))
        self.assertTrue(evidence["allPass"])
        self.assertGreaterEqual(evidence["total"], 18)
        self.assertEqual(evidence["passed"], evidence["total"])
        names = [r["name"] for r in evidence["results"]]
        self.assertTrue(any("菜单→iframe 同报告" in n for n in names))
        self.assertTrue(any("iframe 缺供应商 R1" in n for n in names))
        self.assertTrue(any("iframe 零选中" in n for n in names))
        self.assertTrue(any("iframe 工程超时" in n for n in names))
        self.assertTrue(any("FIX-38 覆盖披露" in n for n in names))


if __name__ == "__main__":
    unittest.main()
