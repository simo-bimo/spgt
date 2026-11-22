"""Finite-domain regression and ASP emission must describe the same transition."""
import itertools
import unittest

from spgt.base.domain import GroundedEffect, TransitionAssignment, TransitionOutcome
from spgt.base.logic import Assign, Falsum, SASValue, SASVariable, Verum


class TestFiniteDomainSemantics(unittest.TestCase):
    def test_regression_matches_explicit_simultaneous_successors(self):
        variables = [SASVariable(0, 3), SASVariable(1, 2), SASVariable(2, 2)]
        for source in itertools.product(*(range(v.domain_size) for v in variables)):
            for target_x, target_y in itertools.product(range(3), range(2)):
                updates = [(variables[0], SASValue(target_x)), (variables[1], SASValue(target_y))]
                effect = GroundedEffect.from_assignments('transition', updates)
                successor = (target_x, target_y, source[2])
                for variable in variables:
                    for value in range(variable.domain_size):
                        fact = Assign(variable, SASValue(value))
                        result = effect.regress(fact)
                        expected = successor[variable.id] == value
                        if isinstance(result, (Verum, Falsum)):
                            actual = isinstance(result, Verum)
                        else:
                            self.assertIs(result, fact)
                            actual = source[variable.id] == value
                        self.assertEqual(actual, expected, (source, updates, fact.as_ASP()))

    def test_asp_facts_derive_from_canonical_outcome(self):
        x, y = SASVariable(0, 3), SASVariable(1, 2)
        effect = GroundedEffect.from_assignments('change', [(x, SASValue(2)), (y, SASValue(0))])
        facts = effect.as_ASP()
        self.assertEqual(facts, sorted(set(facts)))
        self.assertEqual(len([f for f in facts if f.startswith('add(')]), 2)
        self.assertEqual(len([f for f in facts if f.startswith('del(')]), 3)
        self.assertIn('del("change", 0, 0).', facts)
        self.assertIn('del("change", 0, 1).', facts)
        self.assertNotIn('del("change", 0, 2).', facts)

    def test_out_of_range_sas_assignment_rejected(self):
        x = SASVariable(0, 2)
        for invalid in (SASValue(-1), SASValue(2), '1'):
            with self.subTest(value=invalid), self.assertRaisesRegex(ValueError, 'Invalid SAS outcome'):
                TransitionOutcome((TransitionAssignment(x, invalid),))

    def test_legacy_delete_only_still_regresses(self):
        x = SASVariable(0, 2)
        effect = GroundedEffect('legacy', [], [(x, SASValue(1))])
        self.assertIsInstance(effect.regress(Assign(x, SASValue(1))), Falsum)
        self.assertIsInstance(effect.regress(Assign(x, SASValue(0))), Assign)
        self.assertEqual(len(effect.outcome.assignments), 0)


if __name__ == '__main__':
    unittest.main()
