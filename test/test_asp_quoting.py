import unittest
import clingo
from spgt.asp.symbols import asp_term
from spgt.base.logic import Variable, Value, SASVariable, SASValue, Assign
from spgt.base.domain import GroundedEffect

class TestAspQuoting(unittest.TestCase):
    def test_symbolic_assignments(self):
        v = Variable('broken-leg', ['trueValue', 'falseValue'])
        self.assertEqual(Assign(v, Value('trueValue')).as_ASP(), 'has_value("broken-leg","trueValue")')

    def test_sas_identifiers_unchanged(self):
        self.assertEqual(Assign(SASVariable(2, 2), SASValue(1)).as_ASP(), 'has_value(2,1)')

    def test_effects_are_consistently_quoted(self):
        v = Variable('broken-leg', ['trueValue', 'falseValue'])
        effect = GroundedEffect('hurt', [(v, Value('trueValue'))], [(v, Value('falseValue'))])
        facts = effect.as_ASP()
        self.assertIn('add("hurt", "broken-leg", "trueValue").', facts)
        self.assertIn('del("hurt", "broken-leg", "falseValue").', facts)
        ctl = clingo.Control()
        ctl.add('base', [], '\n'.join(facts))
        ctl.ground([('base', [])])

    def test_escape_symbolic_names(self):
        self.assertEqual(asp_term('a"b'), '"a\\"b"')

if __name__ == '__main__':
    unittest.main()
