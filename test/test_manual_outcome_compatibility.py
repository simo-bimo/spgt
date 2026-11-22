"""Legacy PDDL negated effects become complete Boolean assignments."""
import unittest

from spgt.base.domain import GroundedEffect
from spgt.base.logic import Assign, Conj, Neg, Value, Variable, Verum, Falsum
from spgt.translator import TranslatorManual


class TestManualOutcomeCompatibility(unittest.TestCase):
    def test_delete_true_assigns_false(self):
        var = Variable('broken-leg()', ['trueValue', 'falseValue'])
        effect = GroundedEffect.from_formula('heal', Neg(Assign(var, Value('trueValue'))))
        self.assertEqual(effect.outcome.assigned_value(var).symbol, 'falseValue')
        self.assertIsInstance(effect.regress(Assign(var, Value('falseValue'))), Verum)
        self.assertIsInstance(effect.regress(Assign(var, Value('trueValue'))), Falsum)
        self.assertIn('add("heal", "broken-leg()", "falseValue").', effect.as_ASP())

    def test_delete_false_assigns_true(self):
        var = Variable('up()', ['trueValue', 'falseValue'])
        effect = GroundedEffect.from_formula('stand', Neg(Assign(var, Value('falseValue'))))
        self.assertEqual(effect.outcome.assigned_value(var).symbol, 'trueValue')
        self.assertIsInstance(effect.regress(Assign(var, Value('trueValue'))), Verum)

    def test_contradictory_positive_and_negative_rejected(self):
        var = Variable('up()', ['trueValue', 'falseValue'])
        with self.assertRaisesRegex(ValueError, 'both assigns and deletes'):
            GroundedEffect.from_formula('bad', Conj(
                Assign(var, Value('trueValue')), Neg(Assign(var, Value('trueValue')))))

    def test_positive_and_negative_same_variable_are_one_assignment(self):
        var = Variable('up()', ['trueValue', 'falseValue'])
        effect = GroundedEffect.from_formula('down', Conj(
            Assign(var, Value('falseValue')), Neg(Assign(var, Value('trueValue')))))
        self.assertEqual(len(effect.outcome.assignments), 1)
        self.assertEqual(effect.outcome.assigned_value(var).symbol, 'falseValue')

    def test_multi_valued_delete_kept_as_legacy_companion(self):
        var = Variable('position', ['p0', 'p1', 'p2'])
        effect = GroundedEffect.from_formula('move', Conj(
            Assign(var, Value('p1')), Neg(Assign(var, Value('p0')))))
        self.assertEqual(effect.outcome.assigned_value(var).symbol, 'p1')
        self.assertIn('del("move", "position", "p0").', effect.as_ASP())

    def test_acrobatics_falling_outcome_assigns_false(self):
        path = 'benchmarks/domains/acrobatics/'
        translator = TranslatorManual(path+'domain.pddl', path+'p03.pddl')
        action = next(a for a in translator.grounded_actions if a.name == 'walk-on-beam_p0_p1')
        self.assertEqual(len(action.effects), 2)
        falling = next(e for e in action.effects if e.outcome.assigned_value(
            next(v for v in translator.variables if v.symbol == 'up()')) is not None)
        up = next(v for v in translator.variables if v.symbol == 'up()')
        self.assertEqual(falling.outcome.assigned_value(up).symbol, 'falseValue')
        self.assertIn('add("walk-on-beam_p0_p1_effect_1", "up()", "falseValue").', falling.as_ASP())


if __name__ == '__main__':
    unittest.main()
