"""Independent finite-state checks of controller policies and outcomes."""
import os
import unittest
from pathlib import Path
from types import SimpleNamespace

from spgt.base.domain import GroundedAction, GroundedEffect
from spgt.base.logic import Assign, SASVariable, SASValue, Verum, Since
from spgt.controller_validation import ControllerValidationError, validate_controller


class ControllerValidationTests(unittest.TestCase):
    def setUp(self):
        self.var = SASVariable(0, 2)
        self.zero = SASValue(0)
        self.one = SASValue(1)
        self.effect_zero = GroundedEffect.from_assignments('zero', [(self.var, self.zero)])
        self.effect_one = GroundedEffect.from_assignments('one', [(self.var, self.one)])
        self.action = GroundedAction('flip', Assign(self.var, self.zero), [self.effect_zero, self.effect_one])
        self.problem = SimpleNamespace(
            initial_values=[(self.var, self.zero)],
            converted_goal=Verum(),
            grounded_actions=[self.action],
        )
        self.model = [
            'policy(0,"flip")',
            'next(0,"zero",1)',
            'next(0,"one",1)',
        ]

    def test_explores_both_nondeterministic_successors(self):
        self.assertEqual(validate_controller(self.problem, self.model, terminal_node=1), 3)

    def test_detects_missing_outcome_branch(self):
        with self.assertRaisesRegex(ControllerValidationError, 'Missing outcome edge'):
            validate_controller(self.problem, self.model[:-1], terminal_node=1)

    def test_detects_inapplicable_action(self):
        self.problem.initial_values = [(self.var, self.one)]
        with self.assertRaisesRegex(ControllerValidationError, 'inapplicable'):
            validate_controller(self.problem, self.model, terminal_node=1)

    def test_detects_terminal_goal_violation(self):
        self.problem.converted_goal = Assign(self.var, self.one)
        with self.assertRaisesRegex(ControllerValidationError, 'Goal false'):
            validate_controller(self.problem, self.model, terminal_node=1)

    def test_rejects_closed_nonterminal_cycle(self):
        self.action.precondition = Verum()
        model = ['policy(0,"flip")', 'next(0,"zero",0)', 'next(0,"one",0)']
        with self.assertRaisesRegex(ControllerValidationError, 'cannot reach the goal'):
            validate_controller(self.problem, model, terminal_node=1)

    def test_rejects_temporal_goal_explicitly(self):
        self.problem.converted_goal = Since(Verum(), Assign(self.var, self.one))
        with self.assertRaisesRegex(ControllerValidationError, 'history semantics'):
            validate_controller(self.problem, self.model, terminal_node=1)


@unittest.skipUnless(os.environ.get('SPGT_RUN_SLOW_TESTS') == '1', 'Enable slow p03 integration tests with SPGT_RUN_SLOW_TESTS=1')
class AcrobaticsControllerTests(unittest.TestCase):
    def test_both_translators_p03(self):
        from spgt.translator import TranslatorSAS, TranslatorManual
        from spgt.solver import _create_and_solve
        from spgt.names import ASP_PLANNER_PYREG_PATH, ASP_SYMMETRY_OPTS_PATH
        import tempfile

        root = Path(__file__).resolve().parents[1] / 'benchmarks/domains/acrobatics'
        for backend in (TranslatorSAS, TranslatorManual):
            with self.subTest(backend=backend.__name__), tempfile.TemporaryDirectory() as tmp:
                translator = backend(str(root / 'domain.pddl'), str(root / 'p03.pddl'))
                instance = str(Path(tmp) / 'instance.lp')
                translator.save_ASP(instance)
                model = _create_and_solve(
                    [ASP_PLANNER_PYREG_PATH, ASP_SYMMETRY_OPTS_PATH, instance],
                    16, regressor=translator.get_regressor(),
                )
                self.assertTrue(model)
                self.assertGreater(validate_controller(translator, model, terminal_node=15), 0)


if __name__ == '__main__':
    unittest.main()
