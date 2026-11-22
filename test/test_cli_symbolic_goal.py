"""CLI integration tests for symbolic and numeric SAS goals (Phase 3.3)."""
import io
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch

from spgt.__main__ import compile_cli_goal, get_args, set_goal
from spgt.base.logic import SASVariable
from spgt.goal_symbols import GoalSymbolError, SASPropositionIndex
from spgt.translator import TranslatorSAS


class CLIGoalTests(unittest.TestCase):
    def setUp(self):
        self.translator = Mock(spec=TranslatorSAS)
        self.translator.var_mapping = {
            0: SASVariable(0, 2, value_labels=['Atom up()', 'NegatedAtom up()']),
            1: SASVariable(1, 2, value_labels=['Atom position(p0)', 'Atom position(p1)']),
        }
        index = SASPropositionIndex(self.translator.var_mapping)
        self.translator.resolve_atom.side_effect = index.resolve_atom
        self.translator.describe_atoms.side_effect = index.describe_atoms

    def test_default_symbolic_compound_temporal_goal(self):
        set_goal('TS(up()) & position(p1)', self.translator)
        result = self.translator.overwrite_goal.call_args.args[0]
        self.assertEqual(result.as_ASP(),
                         'conj(since(verum,has_value(0,0)),has_value(1,1))')
        self.assertTrue(result.is_ppltl())

    def test_default_numeric_goal_unchanged(self):
        set_goal('((TS(0=0))&(1=1))', self.translator)
        self.assertEqual(self.translator.overwrite_goal.call_args.args[0].as_ASP(),
                         'conj(since(verum,has_value(0,0)),has_value(1,1))')

    def test_explicit_format_and_unsupported_syntax(self):
        self.assertEqual(compile_cli_goal('0=0', self.translator, 'numeric').as_ASP(),
                         'has_value(0,0)')
        self.assertEqual(compile_cli_goal('up()', self.translator, 'symbolic').as_ASP(),
                         'has_value(0,0)')
        with self.assertRaises(ValueError):
            compile_cli_goal('up()', self.translator, 'numeric')
        with self.assertRaises(ValueError):
            compile_cli_goal('0=0', self.translator, 'symbolic')

    def test_missing_symbol_fails_clearly(self):
        with self.assertRaisesRegex(GoalSymbolError, 'absent'):
            set_goal('TS(visited(p1))', self.translator)
        self.translator.overwrite_goal.assert_not_called()

    def test_interactive_symbol_listing_and_compilation(self):
        self.translator.variables = list(self.translator.var_mapping.values())
        output = io.StringIO()
        with patch('builtins.input', return_value='Y(up())'), redirect_stdout(output):
            set_goal('?', self.translator)
        self.assertIn('position(p1)', output.getvalue())
        self.assertEqual(self.translator.overwrite_goal.call_args.args[0].as_ASP(),
                         'yest(has_value(0,0))')

    def test_cli_argument_defaults_and_override(self):
        root = Path(__file__).resolve().parents[1]
        domain = str(root / 'benchmarks/domains/acrobatics/domain.pddl')
        problem = str(root / 'benchmarks/domains/acrobatics/p01.pddl')
        with patch('sys.argv', ['spgt', domain, problem]):
            self.assertEqual(get_args().goal_format, 'auto')
        with patch('sys.argv', ['spgt', domain, problem, '--goal-format', 'symbolic']):
            self.assertEqual(get_args().goal_format, 'symbolic')

    def test_manual_backend_retains_legacy_parser(self):
        manual = Mock()
        manual.var_mapping = None
        self.assertEqual(compile_cli_goal('broken-leg()', manual).as_ASP(), '"broken-leg()"')
        with self.assertRaisesRegex(ValueError, 'require --translator sas'):
            compile_cli_goal('up()', manual, 'symbolic')


if __name__ == '__main__':
    unittest.main()
