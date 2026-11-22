import unittest
from types import SimpleNamespace
from unittest.mock import patch

from spgt.reg_depth import regression_depth
from spgt.regressor import Regressor
from spgt.solver import solve_iteratively


class RegressionDepthTests(unittest.TestCase):
    def test_arithmetic(self):
        self.assertEqual(regression_depth('2k+5 +8k^2', 3), 83)
        self.assertEqual(regression_depth('(k+1)*2', 4), 10)
        self.assertEqual(regression_depth('12/3', 2), 4)
        self.assertEqual(regression_depth('0', 2), 0)

    def test_invalid_expressions(self):
        for expr in ('', 'k/2', 'k-10', '__import__("os")', 'k**100', 'k/0', 'k.foo'):
            with self.subTest(expr=expr), self.assertRaises(ValueError):
                regression_depth(expr, 3)

    def test_bound_changes_between_controller_sizes(self):
        regressor = Regressor({}, [], {})
        args = SimpleNamespace(start_size=1, clingo_args=[], reg_depth='2k+5')
        bounds = []

        def fake_solve(files, k, extra_args, regressor, debug_regression=False):
            bounds.append((k, regressor.regression_bound, id(regressor)))
            return ['solved'] if k == 3 else False

        with patch('spgt.solver._create_and_solve', side_effect=fake_solve):
            self.assertEqual(solve_iteratively(args, [], regressor), ['solved'])
        self.assertEqual([x[:2] for x in bounds], [(1, 7), (2, 9), (3, 11)])
        self.assertEqual(len({x[2] for x in bounds}), 1)


if __name__ == '__main__':
    unittest.main()
