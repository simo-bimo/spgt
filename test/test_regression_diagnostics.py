"""Diagnostics must not change regression results or clear the structural cache."""
import unittest
from spgt.base.domain import GroundedEffect
from spgt.base.logic import Assign, SASValue, SASVariable, Since
from spgt.regressor import Regressor


class TestRegressionDiagnostics(unittest.TestCase):
    def test_counts_cache_and_temporal_calls(self):
        variable = SASVariable(0, 2)
        formula = Since(Assign(variable, SASValue(0)), Assign(variable, SASValue(1)))
        effect = GroundedEffect('noop', [], [])
        reg = Regressor({0: variable}, [], {'noop': effect}, regression_bound=10)
        reg.debug_regression = True
        reg.regress(formula, effect)
        self.assertEqual(reg.regression_stats['calls'], 1)
        self.assertEqual(reg.regression_stats['temporal'], 1)
        self.assertGreater(reg.regression_stats['cache_misses'], 0)
        reg.reset_regression_stats()
        self.assertEqual(reg.regression_stats['calls'], 0)
        self.assertTrue(reg.cache)
        reg.regress(formula, effect)
        self.assertGreater(reg.regression_stats['cache_hits'], 0)

    def test_cutoff_is_counted(self):
        variable = SASVariable(0, 2)
        formula = Since(Assign(variable, SASValue(0)), Assign(variable, SASValue(1)))
        effect = GroundedEffect('noop', [], [])
        reg = Regressor({0: variable}, [], {'noop': effect}, regression_bound=0)
        reg.debug_regression = True
        reg.regress(formula, effect)
        self.assertEqual(reg.regression_stats['cutoffs'], 1)
        self.assertEqual(reg.regression_stats['cache_misses'], 0)

if __name__ == '__main__':
    unittest.main()
