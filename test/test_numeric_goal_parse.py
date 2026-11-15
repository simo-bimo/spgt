import unittest
from unittest.mock import Mock

from spgt.__main__ import set_goal
from spgt.base.logic import Formula, SASVariable


class NumericGoalParseTests(unittest.TestCase):
    def setUp(self):
        self.variables = {0: SASVariable(0, 2), 1: SASVariable(1, 2)}

    def test_numeric_assignment(self):
        self.assertEqual(Formula.parse('0=0', self.variables).as_ASP(), 'has_value(0,0)')

    def test_since_assignment(self):
        self.assertEqual(Formula.parse('TS(0=0)', self.variables).as_ASP(),
                         'since(verum,has_value(0,0))')

    def test_compound_goal(self):
        goal = Formula.parse('((TS(0=0))&(1=1))', self.variables)
        self.assertEqual(goal.as_ASP(),
                         'conj(since(verum,has_value(0,0)),has_value(1,1))')

    def test_cli_goal_uses_mapping(self):
        translator = Mock()
        translator.var_mapping = self.variables
        set_goal('((TS(0=0))&(1=1))', translator)
        self.assertEqual(translator.overwrite_goal.call_args.args[0].as_ASP(),
                         'conj(since(verum,has_value(0,0)),has_value(1,1))')

    def test_out_of_range_value(self):
        with self.assertRaises(ValueError):
            Formula.parse('0=2', self.variables)

    def test_manual_goal_unchanged(self):
        self.assertEqual(Formula.parse('broken-leg()').as_ASP(), '"broken-leg()"')


if __name__ == '__main__':
    unittest.main()
