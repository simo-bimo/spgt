"""Regression depth tests, including Clingo context reuse."""
import unittest

import clingo

from spgt.base.domain import GroundedEffect
from spgt.base.logic import Assign, Conj, DualSince, Falsum, SASValue, SASVariable, Since, Yesterday
from spgt.regressor import Regressor


class TestRegressionBounds(unittest.TestCase):
    def setUp(self):
        self.variable = SASVariable(0, 2)
        self.atom = Assign(self.variable, SASValue(0))
        self.effect = GroundedEffect('noop', [], [])
        self.regressor = Regressor({0: self.variable}, [], {'noop': self.effect}, regression_bound=2)

    def test_temporal_unfolding_stops_at_bound(self):
        for op in (Since, DualSince):
            with self.subTest(op=op.__name__):
                reg = Regressor({0: self.variable}, [], {'noop': self.effect}, regression_bound=2)
                f = op(self.atom, self.atom)
                first = reg.regress(f, self.effect)
                self.assertNotIsInstance(first, Falsum)
                second = reg.regress(first, self.effect)
                self.assertNotIsInstance(second, Falsum)
                self.assertIsInstance(reg.regress(second, self.effect), Falsum)

    def test_cache_hit_cannot_bypass_bound(self):
        f = Since(self.atom, self.atom)
        result = self.regressor.regress(f, self.effect)
        self.assertEqual(self.regressor.regress(f, self.effect).as_ASP(), result.as_ASP())
        self.regressor.set_regression_bound(1)
        self.assertIsInstance(self.regressor.regress(result, self.effect), Falsum)
        self.assertIsInstance(self.regressor.regress(f, self.effect), Falsum)

    def test_unbounded_and_changed_bounds(self):
        f = Since(self.atom, self.atom)
        result = self.regressor.regress(f, self.effect)
        self.regressor.set_regression_bound(0)
        self.assertIsInstance(self.regressor.regress(result, self.effect), Falsum)
        self.regressor.set_regression_bound(-1)
        self.assertNotIsInstance(self.regressor.regress(result, self.effect), Falsum)

    def test_clingo_context_cache_survives_grounding(self):
        f = Since(self.atom, self.atom)
        program = f'answer(@reg({f.as_ASP()},"noop")).'
        for _ in range(2):
            ctl = clingo.Control()
            ctl.add('base', [], program)
            ctl.ground([('base', [])], context=self.regressor)
        self.assertTrue(self.regressor.cache)
        self.assertGreaterEqual(self.regressor.get_formula_depth(f), 1)

    def test_reject_invalid_bound(self):
        with self.assertRaises(ValueError):
            self.regressor.set_regression_bound(-2)


if __name__ == '__main__':
    unittest.main()
