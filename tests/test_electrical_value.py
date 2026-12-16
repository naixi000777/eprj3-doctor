"""RC3 统一电气数值比较器回归（评审 P0-1/P0-2，先固化失败反例再修复）。

覆盖：小容量电容精确比较、量纲冲突、工程记法等价、无单位上下文、非法/非有限值。
"""
from __future__ import annotations

import unittest
from decimal import Decimal

from eprj3_doctor.electrical_value import parse_electrical, compare_electrical


class CompareElectricalTest(unittest.TestCase):
    def _eq(self, a, b, **kw):
        return compare_electrical(a, b, **kw)["status"]

    def test_small_cap_not_equal(self):
        self.assertEqual(self._eq("470pF", "100pF"), "not_equal")
        self.assertEqual(self._eq("100pF", "10pF"), "not_equal")
        self.assertEqual(self._eq("22pF", "33pF"), "not_equal")
        self.assertEqual(self._eq("1nF", "100pF"), "not_equal")

    def test_cap_equivalence(self):
        self.assertEqual(self._eq("100nF", "0.1uF"), "equal")
        self.assertEqual(self._eq("100nF", "100000pF"), "equal")

    def test_resistance_equivalence(self):
        self.assertEqual(self._eq("4.7kΩ", "4700Ω"), "equal")
        self.assertEqual(self._eq("4700Ω", "4K7"), "equal")
        self.assertEqual(self._eq("4.7k", "4700"), "equal")

    def test_dimension_mismatch(self):
        self.assertEqual(self._eq("10kΩ", "10kF"), "dimension_mismatch")
        self.assertEqual(self._eq("10uH", "10uF"), "dimension_mismatch")
        self.assertEqual(self._eq("10kF", "10kH"), "dimension_mismatch")

    def test_same_number_different_dimension(self):
        # 10000 电阻 vs 10000 电容（显式单位）
        self.assertEqual(self._eq("10000R", "10000F"), "dimension_mismatch")

    def test_unitless_vs_explicit_inconclusive(self):
        # 无单位期望 vs 显式电容：可靠性不足 → INCONCLUSIVE（不武断 PASS）
        self.assertEqual(self._eq("10k", "10kF"), "inconclusive")

    def test_unitless_with_context(self):
        # 上下文明确电阻：10k(电阻) vs 10kF(电容) → 量纲冲突
        self.assertEqual(self._eq("10k", "10kF", context_category="resistance"), "dimension_mismatch")
        self.assertEqual(self._eq("10k", "10kΩ", context_category="resistance"), "equal")

    def test_tiny_positive_vs_zero(self):
        self.assertEqual(self._eq("0", "1pF"), "not_equal")
        self.assertEqual(self._eq("0F", "0F"), "equal")
        self.assertEqual(self._eq("1pF", "0F"), "not_equal")

    def test_invalid_unit(self):
        self.assertEqual(self._eq("10kX", "10k"), "invalid")
        self.assertEqual(self._eq("abc", "10k"), "invalid")

    def test_non_finite(self):
        self.assertEqual(self._eq("NaN", "10k"), "invalid")
        self.assertEqual(self._eq("Infinity", "10k"), "invalid")

    def test_explicit_user_tolerance(self):
        # 显式相对容差 1%：100pF vs 100.5pF 在容差内
        self.assertEqual(self._eq("100pF", "100.5pF", rel_tol=Decimal("0.01")), "equal")
        self.assertEqual(self._eq("100pF", "110pF", rel_tol=Decimal("0.01")), "not_equal")

    def test_parse_preserves_metadata(self):
        p = parse_electrical("100pF")
        self.assertEqual(p["dimension"], "capacitance")
        self.assertEqual(p["value"], Decimal("1e-10"))
        self.assertEqual(p["unit"], "F")
        self.assertTrue(p["explicit_unit"])
        self.assertEqual(p["raw"], "100pF")

    def test_uncertain_category_inconclusive(self):
        # 无单位、无上下文、数值相等但量纲未证实 → 不确定（不武断 PASS）
        r = compare_electrical("100", "100R")
        self.assertEqual(r["status"], "inconclusive")
        # 数值不同则必然不等（即使量纲不确定）
        self.assertEqual(compare_electrical("100", "100nF")["status"], "not_equal")


if __name__ == "__main__":
    unittest.main()