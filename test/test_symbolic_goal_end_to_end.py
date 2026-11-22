"""Phase 3.5: symbolic PPLTL CLI integration and proposition-resolution limits."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from spgt.__main__ import compile_cli_goal, should_preserve_goal_atoms
from spgt.goal_symbols import GoalSymbolError
from spgt.translator import TranslatorSAS


ROOT = Path(__file__).resolve().parents[1]
ACROBATICS = ROOT / 'benchmarks' / 'domains' / 'acrobatics'


class SymbolicGoalBoundaryTests(unittest.TestCase):
    def test_preservation_flag_is_selected_before_symbolic_translation(self):
        self.assertTrue(should_preserve_goal_atoms('TS(!up()) & position(p1)', 'symbolic'))
        self.assertFalse(should_preserve_goal_atoms('TS(0=0) & 1=1', 'numeric'))

    def test_static_proposition_is_reported_as_missing(self):
        with tempfile.TemporaryDirectory() as temp:
            translator = TranslatorSAS(
                str(ACROBATICS / 'domain.pddl'),
                str(ACROBATICS / 'p01.pddl'),
                tempdir=temp,
                preserve_goal_atoms=True,
            )
            # next-fwd is static: --keep-unimportant-variables cannot
            # recreate static propositions removed during translation.
            with self.assertRaisesRegex(GoalSymbolError, 'absent'):
                compile_cli_goal('next-fwd(p0,p1)', translator, 'symbolic')
            with self.assertRaisesRegex(GoalSymbolError, 'absent'):
                compile_cli_goal('TS(next-fwd(p0,p1))', translator, 'symbolic')

    def test_real_translation_nested_and_negated_goals_have_typed_sas_values(self):
        with tempfile.TemporaryDirectory() as temp:
            translator = TranslatorSAS(
                str(ACROBATICS / 'domain.pddl'),
                str(ACROBATICS / 'p01.pddl'),
                tempdir=temp,
                preserve_goal_atoms=True,
            )
            for goal in ('TS(up()) & position(p1)',
                         'TS(!up()) & position(p1)',
                         'TS(TS(up())) & position(p1)',
                         'Y(up()) & position(p1)'):
                with self.subTest(goal=goal):
                    compiled = compile_cli_goal(goal, translator, 'symbolic')
                    self.assertTrue(compiled.is_ppltl())
                    self.assertNotIn('has_value("', compiled.as_ASP())


@unittest.skipUnless(
    os.environ.get('SPGT_RUN_SLOW_TESTS') == '1',
    'Enable symbolic CLI integration tests with SPGT_RUN_SLOW_TESTS=1',
)
class SymbolicGoalEndToEndTests(unittest.TestCase):
    def test_symbolic_temporal_goals_solve_with_timeout(self):
        # Run in a subprocess so a regression-loop bug cannot hang the suite.
        # Node sizes are intentionally small, and checked independently.
        cases = (
            ('TS(up()) & position(p1)', 3),
            ('TS(!up()) & position(p1)', 2),
            ('TS(TS(up())) & position(p1)', 3),
            ('Y(up()) & position(p1)', 3),
        )
        for goal, nodes in cases:
            with self.subTest(goal=goal), tempfile.TemporaryDirectory() as temp:
                env = dict(os.environ)
                env['PYTHONPATH'] = str(ROOT / 'src')
                args = [
                    sys.executable, '-m', 'spgt',
                    str(ACROBATICS / 'domain.pddl'),
                    str(ACROBATICS / 'p01.pddl'),
                    '--goal', goal, '--goal-format', 'symbolic',
                    '--reg-depth', '2k+5', '--temp_dir', temp,
                ]
                try:
                    result = subprocess.run(
                        args, cwd=ROOT, env=env, capture_output=True,
                        text=True, timeout=20, check=False,
                    )
                except subprocess.TimeoutExpired as exc:
                    self.fail(f'Goal {goal!r} exceeded the 20-second limit: {exc}')
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn(f'Solved with {nodes} nodes.', result.stdout)
                instance = (Path(temp) / 'instance.lp').read_text()
                self.assertIn('goal(', instance)
                self.assertNotIn('has_value("', instance)
                self.assertTrue((Path(temp) / 'output.lp').exists())


if __name__ == '__main__':
    unittest.main()
