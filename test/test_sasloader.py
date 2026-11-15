import unittest

from spgt.base.logic import Assign, SASValue, SASVariable, Verum
from spgt.sasloader import (
    read_variable, formula_from_tuples, flattened_formula_from_tuples,
)


class TestSASLoader(unittest.TestCase):
    def setUp(self):
        self.var = read_variable([
            "var7", "-1", "2", "Atom at(a)", "NegatedAtom at(a)",
        ])
        self.mapping = {7: self.var}

    def test_variable_labels_are_preserved(self):
        self.assertEqual(self.var.value_labels, ("Atom at(a)", "NegatedAtom at(a)"))
        self.assertEqual(self.var.domain_size, 2)
        self.assertEqual(self.var.axiom_layer, -1)

    def test_variable_identity_is_unchanged(self):
        old = SASVariable(7, 2, -1)
        self.assertEqual(old, self.var)
        self.assertEqual(hash(old), hash(self.var))

    def test_rejects_inconsistent_label_count(self):
        with self.assertRaises(ValueError):
            read_variable(["var7", "-1", "2", "Atom at(a)"])

    def test_empty_conjunction(self):
        self.assertIsInstance(formula_from_tuples(self.mapping, []), Verum)
        self.assertIsInstance(flattened_formula_from_tuples(self.mapping, {}, []), Verum)

    def test_single_assignment_unchanged(self):
        self.assertEqual(
            formula_from_tuples(self.mapping, [(7, 1)]).as_ASP(),
            Assign(self.var, SASValue(1)).as_ASP(),
        )


if __name__ == "__main__":
    unittest.main()


class TestSASOperatorValidation(unittest.TestCase):
    def test_rejects_conditional_effect(self):
        from spgt.sasloader import read_det_action
        with self.assertRaisesRegex(ValueError, 'Unsupported conditional'):
            read_det_action(['act', '0', '1', '1 0 1 0 1', '1'])

    def test_rejects_conflicting_effects(self):
        from spgt.sasloader import read_det_action
        with self.assertRaisesRegex(ValueError, 'Conflicting effect'):
            read_det_action(['act', '0', '2', '0 0 -1 0', '0 0 -1 1', '1'])

    def test_rejects_conflicting_preconditions(self):
        from spgt.sasloader import read_det_action
        with self.assertRaisesRegex(ValueError, 'Conflicting precondition'):
            read_det_action(['act', '1', '0 0', '1', '0 0 1 1', '1'])

    def test_accepts_empty_noop(self):
        from spgt.sasloader import read_det_action
        self.assertEqual(read_det_action(['act_DETDUP_0', '0', '0', '1']), ('act', 0, [], []))

    def test_warns_on_differing_outcome_preconditions(self):
        from spgt.sasloader import read_actions
        mapping = {0: SASVariable(0, 2), 1: SASVariable(1, 2)}
        sas = ['begin_operator', 'act_DETDUP_0', '1', '0 0', '1', '0 1 -1 1', '1', 'end_operator',
               'begin_operator', 'act_DETDUP_1', '0', '1', '0 1 -1 0', '1', 'end_operator']
        with self.assertWarnsRegex(RuntimeWarning, 'different SAS preconditions'):
            actions = read_actions(sas, mapping)
        self.assertEqual(len(actions), 1)
        self.assertEqual(len(actions[0].effects), 2)
