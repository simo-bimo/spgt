"""Regression contract for legacy symbolic Boolean assignments."""
import unittest

from spgt.base.domain import GroundedEffect
from spgt.base.logic import Assign, Falsum, Neg, Value, Variable, Verum
from spgt.regressor import Regressor


class TestManualBooleanRegression(unittest.TestCase):
    def test_false_assignment_regression(self):
        variable = Variable("broken-leg()", ["trueValue", "falseValue"])
        true_assignment = Assign(variable, Value("trueValue"))
        false_assignment = Assign(variable, Value("falseValue"))
        effect = GroundedEffect.from_formula("heal", false_assignment)
        regressor = Regressor({variable.symbol: variable}, [], {effect.name: effect})

        cases = (
            (true_assignment, Falsum),
            (false_assignment, Verum),
            (Neg(true_assignment), Verum),
        )
        for formula, expected_type in cases:
            with self.subTest(formula=formula.as_ASP()):
                result = regressor.regress(formula, effect)
                self.assertIsInstance(result, expected_type, result.as_ASP())


if __name__ == "__main__":
    unittest.main()
