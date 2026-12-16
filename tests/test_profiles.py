"""工艺配置档 Profile 机制测试：三档差异 / 项目配置 / 优先级 / CLI 端到端。

覆盖 lead 规格 6 项：
① 同一坏板三档结论确实不同；② relaxed 下 silk-over-pad 的 W001 消失；
③ 项目 .eprj3doctor.json 覆盖单条生效；④ 显式 --config 覆盖项目文件；
⑤ 未知 profile 报错含可用列表；⑥ CLI --profile 端到端退出码差异。
"""

from __future__ import annotations

import contextlib
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from eprj3_doctor.cli import build_parser, main as cli_main
from eprj3_doctor.project_parser import parse_eprj3_project
from eprj3_doctor.rules import run_rules
from eprj3_doctor.rules_config import (
    DEFAULT_RULES_CONFIG,
    PROFILES,
    PROJECT_CONFIG_FILENAME,
    load_rules_config,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
GOOD_BOARD = REPO_ROOT / "tests" / "fixtures" / "good-board" / "project"
SILK_OVER_PAD = REPO_ROOT / "tests" / "fixtures" / "silk-over-pad" / "project"

# 5mil = 0.127mm 的 VCC 细线（与 tests/test_rules.py bad_05 同模板）
THIN_VCC_LINE = (
    '{"type":"LINE","ticket":9998,"id":"bad_thin_vcc"}||'
    '{"partitionId":"","groupId":0,"netName":"VCC","layerId":1,'
    '"startX":300,"startY":300,"endX":500,"endY":300,"width":5,'
    '"locked":false,"zIndex":-1}|\n'
)


def _mutate_file_lines(file_path: Path, mutator) -> None:
    lines = [
        l if l.endswith("\n") else l + "\n"
        for l in file_path.read_text(encoding="utf-8").splitlines(keepends=True)
    ]
    new_lines = [l if l.endswith("\n") else l + "\n" for l in mutator(lines)]
    file_path.write_text("".join(new_lines), encoding="utf-8")


def _copy_good_board(tmp_root: Path, name: str) -> Path:
    dest = tmp_root / name
    shutil.copytree(GOOD_BOARD, dest)
    return dest


def _append_thin_vcc(board: Path) -> None:
    _mutate_file_lines(board / "pcb" / "PCB1.epcb2", lambda ls: ls + [THIN_VCC_LINE])


def _move_silk_onto_pad(board: Path) -> None:
    _mutate_file_lines(
        board / "pcb" / "PCB1.epcb2",
        lambda ls: [
            l.replace('"x":261.2182,"y":230.3888', '"x":288.889,"y":284.33')
            if '"id":"af904f310668056ee18"' in l
            else l
            for l in ls
        ],
    )


def _write_project_config(board: Path, payload: dict) -> Path:
    path = board / PROJECT_CONFIG_FILENAME
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return path


def _rule_ids(report: dict) -> set[str]:
    return {f["rule_id"] for f in report["findings"]}


def _run_cli_capture(args: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = cli_main(args)
    return rc, out.getvalue(), err.getvalue()


class ProfilePresetsTest(unittest.TestCase):
    def test_standard_profile_equals_default(self) -> None:
        self.assertEqual(load_rules_config(profile="jlcpcb-standard"), DEFAULT_RULES_CONFIG)

    def test_precision_and_relaxed_thresholds(self) -> None:
        prec = load_rules_config(profile="jlcpcb-precision")["rules"]
        self.assertEqual(prec["track_width_current"]["default_min_width_mm"], 0.10)
        self.assertEqual(prec["track_width_current"]["net_rules"][0]["min_width_mm"], 0.12)
        self.assertEqual(prec["silkscreen_clearance"]["pad_margin_mm"], 0.10)
        self.assertEqual(prec["silkscreen_clearance"]["outline_margin_mm"], 0.10)

        relax = load_rules_config(profile="prototype-relaxed")["rules"]
        self.assertFalse(relax["silkscreen_clearance"]["enabled"])
        self.assertFalse(relax["bom_and_lcsc_part"]["enabled"])
        self.assertEqual(relax["track_width_current"]["net_rules"], [])
        self.assertEqual(relax["track_width_current"]["default_min_width_mm"], 0.10)
        self.assertEqual(relax["unconnected_net_or_pin"]["pin_snap_tolerance_10mil"], 1.0)

    def test_profile_does_not_mutate_default_or_presets(self) -> None:
        cfg = load_rules_config(profile="jlcpcb-precision")
        cfg["rules"]["track_width_current"]["default_min_width_mm"] = 9.99
        self.assertEqual(DEFAULT_RULES_CONFIG["rules"]["track_width_current"]["default_min_width_mm"], 0.15)
        self.assertEqual(PROFILES["jlcpcb-precision"]["rules"]["track_width_current"]["default_min_width_mm"], 0.10)


class ThreeProfilesDifferTest(unittest.TestCase):
    """① 同一坏板（细 VCC 0.127mm + 丝印压焊盘）三档结论确实不同。"""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_dir = Path(self._tmp.name)
        self.board = _copy_good_board(self.tmp_dir, "composite_bad")
        _move_silk_onto_pad(self.board)
        _append_thin_vcc(self.board)
        self.ir = parse_eprj3_project(self.board).to_dict()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_standard_flags_e004_error_and_w001(self) -> None:
        rep = run_rules(self.ir, load_rules_config(profile="jlcpcb-standard"))
        e004 = [f for f in rep["findings"] if f["rule_id"] == "E004"]
        self.assertEqual(len(e004), 1)
        self.assertEqual(e004[0]["location"]["net_name"], "VCC")
        self.assertAlmostEqual(e004[0]["extra"]["required_min_width_mm"], 0.30, places=3)
        self.assertIn("W001", _rule_ids(rep))
        self.assertGreaterEqual(rep["summary"]["error"], 1)
        self.assertFalse(rep["summary"]["passed"])

    def test_precision_passes_e004_but_keeps_stricter_w001(self) -> None:
        rep = run_rules(self.ir, load_rules_config(profile="jlcpcb-precision"))
        # 0.127 >= 0.12（电源网）且 >= 0.10（default）-> E004 消失
        self.assertNotIn("E004", _rule_ids(rep))
        self.assertEqual(rep["summary"]["error"], 0)
        self.assertTrue(rep["summary"]["passed"])
        # 丝印余量更严，W001 仍在
        self.assertIn("W001", _rule_ids(rep))

    def test_relaxed_is_clean(self) -> None:
        rep = run_rules(self.ir, load_rules_config(profile="prototype-relaxed"))
        self.assertEqual(rep["summary"]["total_findings"], 0)
        self.assertTrue(rep["summary"]["passed"])
        self.assertNotIn("E004", _rule_ids(rep))
        self.assertNotIn("W001", _rule_ids(rep))
        self.assertNotIn("W002", _rule_ids(rep))

    def test_three_profiles_are_pairwise_distinct(self) -> None:
        std = run_rules(self.ir, load_rules_config(profile="jlcpcb-standard"))
        prec = run_rules(self.ir, load_rules_config(profile="jlcpcb-precision"))
        relax = run_rules(self.ir, load_rules_config(profile="prototype-relaxed"))
        sig = lambda r: (r["summary"]["error"], r["summary"]["warning"], tuple(sorted(_rule_ids(r))))
        self.assertNotEqual(sig(std), sig(prec))
        self.assertNotEqual(sig(prec), sig(relax))
        self.assertNotEqual(sig(std), sig(relax))


class RelaxedSilkscreenTest(unittest.TestCase):
    """② relaxed 下 silk-over-pad fixture 的 W001 消失。"""

    def test_relaxed_silences_w001_on_silk_over_pad_fixture(self) -> None:
        ir = parse_eprj3_project(SILK_OVER_PAD).to_dict()
        default_rep = run_rules(ir, load_rules_config())
        relaxed_rep = run_rules(ir, load_rules_config(profile="prototype-relaxed"))
        self.assertIn("W001", _rule_ids(default_rep))
        self.assertNotIn("W001", _rule_ids(relaxed_rep))
        self.assertEqual(relaxed_rep["summary"]["warning"], 0)
        self.assertEqual(relaxed_rep["summary"]["total_findings"], 0)


class ProjectConfigTest(unittest.TestCase):
    """③ 项目 .eprj3doctor.json 覆盖单条 / 选择 profile 生效。"""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_dir = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_project_rules_disable_single_rule(self) -> None:
        board = _copy_good_board(self.tmp_dir, "proj_disable")
        _append_thin_vcc(board)
        _write_project_config(
            board,
            {"profile": "jlcpcb-standard", "rules": {"track_width_current": {"enabled": False}}},
        )
        cfg = load_rules_config(project_dir=board)
        self.assertFalse(cfg["rules"]["track_width_current"]["enabled"])
        rep = run_rules(parse_eprj3_project(board).to_dict(), cfg)
        self.assertNotIn("E004", _rule_ids(rep))
        self.assertEqual(rep["summary"]["total_findings"], 0)

    def test_project_profile_selection_changes_result(self) -> None:
        board = _copy_good_board(self.tmp_dir, "proj_profile")
        _append_thin_vcc(board)
        ir = parse_eprj3_project(board).to_dict()

        _write_project_config(board, {"profile": "jlcpcb-standard"})
        std = run_rules(ir, load_rules_config(project_dir=board))
        self.assertIn("E004", _rule_ids(std))

        _write_project_config(board, {"profile": "jlcpcb-precision"})
        prec = run_rules(ir, load_rules_config(project_dir=board))
        self.assertNotIn("E004", _rule_ids(prec))

    def test_explicit_profile_param_overrides_project_profile(self) -> None:
        board = _copy_good_board(self.tmp_dir, "proj_conflict")
        _append_thin_vcc(board)
        _write_project_config(board, {"profile": "jlcpcb-standard"})
        # 显式 precision 优先于项目文件 standard -> 细 VCC 通过
        cfg = load_rules_config(profile="jlcpcb-precision", project_dir=board)
        self.assertEqual(cfg["rules"]["track_width_current"]["default_min_width_mm"], 0.10)
        rep = run_rules(parse_eprj3_project(board).to_dict(), cfg)
        self.assertNotIn("E004", _rule_ids(rep))

    def test_missing_project_file_is_noop(self) -> None:
        board = _copy_good_board(self.tmp_dir, "proj_none")
        self.assertEqual(load_rules_config(project_dir=board), DEFAULT_RULES_CONFIG)


class PriorityChainTest(unittest.TestCase):
    """④ 显式 --config 覆盖项目文件；完整优先级 DEFAULT < profile < 项目.rules < config。"""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_dir = Path(self._tmp.name)
        self.board = _copy_good_board(self.tmp_dir, "priority")
        _append_thin_vcc(self.board)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _config_file(self, payload: dict) -> Path:
        path = self.tmp_dir / "explicit_rules.json"
        path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        return path

    def test_numeric_priority_chain(self) -> None:
        # profile precision 把 default 降到 0.10；项目 rules 抬到 0.20；显式 config 压到 0.05
        _write_project_config(
            self.board,
            {"profile": "jlcpcb-precision", "rules": {"track_width_current": {"default_min_width_mm": 0.20}}},
        )
        cfg_file = self._config_file({"rules": {"track_width_current": {"default_min_width_mm": 0.05}}})

        only_profile = load_rules_config(profile="jlcpcb-precision")
        self.assertEqual(only_profile["rules"]["track_width_current"]["default_min_width_mm"], 0.10)

        profile_plus_project = load_rules_config(project_dir=self.board)
        self.assertEqual(profile_plus_project["rules"]["track_width_current"]["default_min_width_mm"], 0.20)

        full = load_rules_config(cfg_file, project_dir=self.board)
        self.assertEqual(full["rules"]["track_width_current"]["default_min_width_mm"], 0.05)

    def test_explicit_config_overrides_project_enabled_flag(self) -> None:
        _write_project_config(
            self.board,
            {"profile": "jlcpcb-standard", "rules": {"track_width_current": {"enabled": False}}},
        )
        cfg_file = self._config_file({"rules": {"track_width_current": {"enabled": True}}})
        cfg = load_rules_config(cfg_file, project_dir=self.board)
        self.assertTrue(cfg["rules"]["track_width_current"]["enabled"])
        rep = run_rules(parse_eprj3_project(self.board).to_dict(), cfg)
        self.assertIn("E004", _rule_ids(rep))

    def test_legacy_positional_call_still_works(self) -> None:
        cfg_file = self._config_file({"rules": {"track_width_current": {"enabled": False}}})
        cfg = load_rules_config(cfg_file)  # 旧调用：仅 positional path
        self.assertFalse(cfg["rules"]["track_width_current"]["enabled"])
        self.assertEqual(cfg["rules"]["silkscreen_clearance"]["pad_margin_mm"], 0.05)


class UnknownProfileTest(unittest.TestCase):
    """⑤ 未知 profile 报错信息含可用列表。"""

    def test_unknown_explicit_profile_lists_available(self) -> None:
        with self.assertRaises(ValueError) as ctx:
            load_rules_config(profile="no-such-profile")
        msg = str(ctx.exception)
        for name in PROFILES:
            self.assertIn(name, msg)
        self.assertIn("可用", msg)

    def test_unknown_project_profile_lists_available(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            board = _copy_good_board(Path(tmp), "bad_profile")
            _write_project_config(board, {"profile": "bogus"})
            with self.assertRaises(ValueError) as ctx:
                load_rules_config(project_dir=board)
            msg = str(ctx.exception)
            for name in PROFILES:
                self.assertIn(name, msg)


class CliProfileEndToEndTest(unittest.TestCase):
    """⑥ CLI --profile 端到端退出码差异 + 项目配置接线。"""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_dir = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_parser_exposes_profile_choices(self) -> None:
        args = build_parser().parse_args(["check", "x", "--profile", "jlcpcb-precision"])
        self.assertEqual(args.profile, "jlcpcb-precision")
        import contextlib
        import io

        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                build_parser().parse_args(["check", "x", "--profile", "nope"])

    def test_cli_profile_exit_codes_differ(self) -> None:
        board = _copy_good_board(self.tmp_dir, "cli_composite")
        _move_silk_onto_pad(board)
        _append_thin_vcc(board)
        base = ["check", str(board), "--no-color", "--format", "json"]

        rc_std, out_std, _ = _run_cli_capture(base + ["--profile", "jlcpcb-standard"])
        rc_prec, out_prec, _ = _run_cli_capture(base + ["--profile", "jlcpcb-precision"])
        rc_relax, out_relax, _ = _run_cli_capture(base + ["--profile", "prototype-relaxed"])
        self.assertEqual(rc_std, 1)
        self.assertEqual(rc_prec, 0)
        self.assertEqual(rc_relax, 0)

        rep_std = json.loads(out_std)
        rep_prec = json.loads(out_prec)
        rep_relax = json.loads(out_relax)
        self.assertIn("E004", _rule_ids(rep_std))
        self.assertNotIn("E004", _rule_ids(rep_prec))
        self.assertIn("W001", _rule_ids(rep_prec))
        self.assertEqual(rep_relax["summary"]["total_findings"], 0)

        # strict 下 precision（有 W001）与 relaxed（无告警）退出码再次分化
        rc_prec_strict, _, _ = _run_cli_capture(base + ["--profile", "jlcpcb-precision", "--strict"])
        rc_relax_strict, _, _ = _run_cli_capture(base + ["--profile", "prototype-relaxed", "--strict"])
        self.assertEqual(rc_prec_strict, 1)
        self.assertEqual(rc_relax_strict, 0)

    def test_cli_picks_up_project_profile_without_flag(self) -> None:
        board = _copy_good_board(self.tmp_dir, "cli_proj")
        _append_thin_vcc(board)
        base = ["check", str(board), "--no-color", "--format", "json"]

        _write_project_config(board, {"profile": "jlcpcb-standard"})
        rc_std, _, _ = _run_cli_capture(base)
        self.assertEqual(rc_std, 1)

        _write_project_config(board, {"profile": "jlcpcb-precision"})
        rc_prec, _, _ = _run_cli_capture(base)
        self.assertEqual(rc_prec, 0)

        # 显式 --profile 覆盖项目文件 standard
        _write_project_config(board, {"profile": "jlcpcb-standard"})
        rc_override, _, _ = _run_cli_capture(base + ["--profile", "prototype-relaxed"])
        self.assertEqual(rc_override, 0)

    def test_cli_unknown_project_profile_exits_2_with_list(self) -> None:
        board = _copy_good_board(self.tmp_dir, "cli_bad_profile")
        _write_project_config(board, {"profile": "bogus"})
        rc, _, err = _run_cli_capture(["check", str(board), "--no-color"])
        self.assertEqual(rc, 2)
        for name in PROFILES:
            self.assertIn(name, err)


if __name__ == "__main__":
    unittest.main()
