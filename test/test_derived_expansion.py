"""Derived SAS variables are compiled away before any regression."""
import unittest

from spgt.base.logic import SASVariable, SASValue, Assign, Conj, Neg
from spgt.sasloader import expand_axioms, expand_derived_formula, load_sas


class TestDerivedExpansion(unittest.TestCase):
    def setUp(self):
        self.x = SASVariable(0, 2, -1)
        self.d = SASVariable(1, 2, 0)
        self.e = SASVariable(2, 2, 1)
        self.mapping = {0: self.x, 1: self.d, 2: self.e}
        self.initial = [(self.x, SASValue(0)), (self.d, SASValue(1)), (self.e, SASValue(1))]

    def _definitions(self, rules):
        return expand_axioms(self.mapping, rules, self.initial)

    def test_positive_and_default_negative_values(self):
        definitions = self._definitions([([(0, 0)], (1, 0))])
        self.assertEqual(definitions[(1, 0)].as_ASP(), 'has_value(0,0)')
        self.assertEqual(definitions[(1, 1)].as_ASP(), 'neg(has_value(0,0))')

    def test_default_zero_uses_complement_of_nondefault(self):
        initial = [(self.x, SASValue(0)), (self.d, SASValue(0)), (self.e, SASValue(1))]
        definitions = expand_axioms(self.mapping, [([(0, 1)], (1, 1))], initial)
        self.assertEqual(definitions[(1, 1)].as_ASP(), 'has_value(0,1)')
        self.assertEqual(definitions[(1, 0)].as_ASP(), 'neg(has_value(0,1))')

    def test_derived_variable_without_rules_uses_default(self):
        definitions = self._definitions([])
        self.assertEqual(definitions[(1, 1)].as_ASP(), 'verum')
        self.assertEqual(definitions[(1, 0)].as_ASP(), 'falsum')

    def test_multiple_axiom_rules_are_disjoined(self):
        definitions = self._definitions([([(0, 0)], (1, 0)), ([(0, 1)], (1, 0))])
        self.assertEqual(definitions[(1, 0)].as_ASP(), 'disj(has_value(0,0),has_value(0,1))')

    def test_nested_positive_and_negative_dependencies(self):
        definitions = self._definitions([([(0, 0)], (1, 0)), ([(1, 1)], (2, 0))])
        self.assertEqual(definitions[(2, 0)].as_ASP(), 'neg(has_value(0,0))')
        self.assertEqual(definitions[(2, 1)].as_ASP(), 'has_value(0,0)')

    def test_derived_variables_are_replaced_inside_compound_formulas(self):
        definitions = self._definitions([([(0, 0)], (1, 0))])
        source = Conj(Assign(self.d, SASValue(0)), Neg(Assign(self.d, SASValue(1))))
        self.assertEqual(expand_derived_formula(source, definitions).as_ASP(),
                         'conj(has_value(0,0),neg(neg(has_value(0,0))))')

    def test_cyclic_axioms_are_rejected(self):
        self.d.axiom_layer = 0
        self.e.axiom_layer = 0
        with self.assertRaisesRegex(ValueError, 'Cyclic'):
            self._definitions([([(2, 0)], (1, 0)), ([(1, 0)], (2, 0))])

    def test_axiom_layer_violation_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'layer violation'):
            self._definitions([([(2, 0)], (1, 0))])

    def test_default_head_assignment_is_explicitly_rejected(self):
        with self.assertRaisesRegex(ValueError, 'assigning default'):
            self._definitions([([(0, 0)], (1, 1))])

    def test_load_sas_flattens_goal_and_action_precondition(self):
        sas = [
            'begin_variable', 'var0', '-1', '2', 'Atom x', 'NegatedAtom x', 'end_variable',
            'begin_variable', 'var1', '0', '2', 'Atom d', 'NegatedAtom d', 'end_variable',
            'begin_state', '0', '1', 'end_state',
            'begin_goal', '1', '1 1', 'end_goal',
            'begin_operator', 'act', '1', '1 0', '1', '0 0 -1 1', '1', 'end_operator',
            'begin_rule', '1', '0 0', '1 1 0', 'end_rule',
        ]
        _, _, goal, actions, definitions, _ = load_sas(sas)
        self.assertEqual(goal.as_ASP(), 'neg(has_value(0,0))')
        self.assertEqual(actions[0].precondition.as_ASP(), 'has_value(0,0)')
        self.assertEqual(len(definitions), 2)


if __name__ == '__main__':
    unittest.main()
