"""Shortest-path depth and cache-disable diagnostics."""
import unittest
from spgt.base.domain import GroundedEffect
from spgt.base.logic import Assign, SASValue, SASVariable, Since
from spgt.regressor import Regressor


class TestRegressionCacheModes(unittest.TestCase):
    def setUp(self):
        self.variable = SASVariable(0, 2)
        self.effect = GroundedEffect('noop', [], [])
        self.formula = Since(Assign(self.variable, SASValue(0)), Assign(self.variable, SASValue(1)))

    def test_shortest_depth_wins(self):
        reg = Regressor({0: self.variable}, [], {'noop': self.effect})
        reg.formula_depths[self.formula.as_ASP()] = 12
        reg.update_formula_depth(self.formula)
        self.assertEqual(reg.get_formula_depth(self.formula), 0)

    def test_new_grounding_resets_depth_but_not_cache(self):
        reg = Regressor({0: self.variable}, [], {'noop': self.effect})
        reg.regress(self.formula, self.effect)
        self.assertTrue(reg.cache)
        self.assertTrue(reg.formula_depths)
        reg.reset_formula_depths()
        self.assertFalse(reg.formula_depths)
        self.assertTrue(reg.cache)

    def test_disable_cache_recomputes(self):
        reg = Regressor({0: self.variable}, [], {'noop': self.effect}, use_cache=False)
        reg.debug_regression = True
        a = reg.regress(self.formula, self.effect)
        b = reg.regress(self.formula, self.effect)
        self.assertEqual(a.as_ASP(), b.as_ASP())
        self.assertFalse(reg.cache)
        self.assertEqual(reg.regression_stats['cache_hits'], 0)
        self.assertGreater(reg.regression_stats['cache_misses'], 0)

if __name__ == '__main__':
    unittest.main()
