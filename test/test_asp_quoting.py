import unittest
import clingo
from spgt.asp.symbols import asp_term
from spgt.base.logic import Variable, Value, SASVariable, SASValue, Assign
from spgt.base.domain import GroundedEffect
from spgt.sasloader import read_initial_state
from spgt.translator import Translator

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

    def test_sas_initial_state_uses_numeric_values(self):
        mapping = {0: SASVariable(0, 2), 1: SASVariable(1, 2)}
        initial = read_initial_state(mapping, ["1", "0"])
        self.assertEqual(initial, [(mapping[0], SASValue(1)), (mapping[1], SASValue(0))])
        self.assertTrue(all(isinstance(value, SASValue) for _, value in initial))
        translator = object.__new__(Translator)
        translator.variables = []
        translator.initial_values = initial
        translator.converted_goal = None
        # Only consume the initial-state portion of the ASP generator.
        from spgt.base.logic import Verum
        translator.converted_goal = Verum()
        translator.grounded_actions = []
        translator.grounded_effects = []
        output = "".join(translator.as_ASP())
        self.assertIn("init(0, 1).", output)
        self.assertIn("init(1, 0).", output)
        self.assertNotIn('init(0, "1").', output)

    def test_escape_symbolic_names(self):
        self.assertEqual(asp_term('a"b'), '"a\\"b"')

if __name__ == '__main__':
    unittest.main()
