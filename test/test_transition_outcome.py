"""Contract tests for unconditional simultaneous finite-domain outcomes."""
import unittest

from spgt.base.domain import GroundedEffect, TransitionOutcome
from spgt.base.logic import Assign, Falsum, SASValue, SASVariable, Value, Variable, Verum


class TestTransitionOutcome(unittest.TestCase):
    def test_simultaneous_assignments(self):
        x, y = SASVariable(0, 3), SASVariable(1, 2)
        effect = GroundedEffect.from_assignments('move', [(x, SASValue(2)), (y, SASValue(1))])
        self.assertEqual(len(effect.outcome.assignments), 2)
        self.assertIsInstance(effect.regress(Assign(x, SASValue(2))), Verum)
        self.assertIsInstance(effect.regress(Assign(x, SASValue(0))), Falsum)
        self.assertIsInstance(effect.regress(Assign(y, SASValue(1))), Verum)

    def test_unaffected_variable_stays_symbolic(self):
        x, y = SASVariable(0, 2), SASVariable(1, 2)
        effect = GroundedEffect.from_assignments('change-x', [(x, SASValue(1))])
        formula = Assign(y, SASValue(0))
        self.assertIs(effect.regress(formula), formula)

    def test_noop_outcome(self):
        x = SASVariable(0, 2)
        effect = GroundedEffect.from_assignments('noop', [])
        formula = Assign(x, SASValue(1))
        self.assertIs(effect.regress(formula), formula)
        self.assertEqual(effect.as_ASP(), [])

    def test_reject_conflicting_assignments(self):
        x = SASVariable(0, 2)
        with self.assertRaisesRegex(ValueError, 'Conflicting outcome'):
            GroundedEffect.from_assignments('bad', [(x, SASValue(0)), (x, SASValue(1))])

    def test_duplicate_identical_assignments(self):
        x = SASVariable(0, 2)
        effect = GroundedEffect.from_assignments('ok', [(x, SASValue(1)), (x, SASValue(1))])
        self.assertEqual(len(effect.outcome.assignments), 1)

    def test_manual_symbolic_assignment(self):
        x = Variable('broken-leg()', ['trueValue', 'falseValue'])
        effect = GroundedEffect.from_assignments('heal', [(x, Value('falseValue'))])
        self.assertIsInstance(effect.regress(Assign(x, Value('trueValue'))), Falsum)
        self.assertIsInstance(effect.regress(Assign(x, Value('falseValue'))), Verum)

    def test_reject_add_delete_conflict(self):
        x = SASVariable(0, 2)
        with self.assertRaisesRegex(ValueError, 'both assigns and deletes'):
            GroundedEffect('bad', [(x, SASValue(1))], [(x, SASValue(1))])


if __name__ == '__main__':
    unittest.main()
