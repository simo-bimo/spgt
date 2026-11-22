"""Standalone symbolic PPLTL compiler tests (Phase 3.2)."""
import unittest

from spgt.base.logic import SASVariable
from spgt.goal_compiler import GoalSyntaxError, compile_symbolic_goal
from spgt.goal_symbols import GoalSymbolError, SASPropositionIndex


class TestSymbolicGoalCompiler(unittest.TestCase):
    def setUp(self):
        self.index = SASPropositionIndex({
            0: SASVariable(0, 2, value_labels=['Atom up()', 'NegatedAtom up()']),
            1: SASVariable(1, 3, value_labels=[
                'Atom position(p0)', 'Atom position(p1)', '<none of those>']),
            2: SASVariable(2, 2, value_labels=[
                'NegatedAtom broken-leg()', '<none of those>']),
        })

    def compile(self, text):
        return compile_symbolic_goal(text, self.index).as_ASP()

    def test_atoms_and_boolean_connectives(self):
        self.assertEqual(self.compile('up() & position(p1)'),
                         'conj(has_value(0,0),has_value(1,1))')
        self.assertEqual(self.compile('!broken-leg()'),
                         'neg(neg(has_value(2,0)))')

    def test_temporal_eventually_and_compound_goal(self):
        self.assertEqual(self.compile('((TS(up()))&(position(p1)))'),
                         'conj(since(verum,has_value(0,0)),has_value(1,1))')

    def test_nested_temporal_and_precedence(self):
        self.assertEqual(self.compile('Y(up()) | (position(p0) S position(p1))'),
                         'disj(yest(has_value(0,0)),since(has_value(1,0),has_value(1,1)))')
        self.assertEqual(self.compile('T Z F'), 'dual_since(verum,falsum)')

    def test_whitespace_and_grounded_arguments(self):
        self.assertEqual(self.compile(' position ( p1 ) '), 'has_value(1,1)')

    def test_unknown_and_eliminated_propositions_reported(self):
        with self.assertRaisesRegex(GoalSymbolError, 'absent'):
            self.compile('visited(p1)')

    def test_invalid_syntax_is_rejected(self):
        for goal in ('', 'up() &', '(up()', 'up() )', 'position(p0,p1)',
                     'position(', 'up() = 0', 'Y', 'up() && up()'):
            with self.subTest(goal=goal):
                with self.assertRaises((GoalSyntaxError, GoalSymbolError)):
                    self.compile(goal)

    def test_derived_expansion_callback(self):
        def resolve(name):
            if name == 'derived()':
                return self.index.resolve_atom('up()')
            return self.index.resolve_atom(name)
        self.assertEqual(compile_symbolic_goal('Y(derived())', resolve).as_ASP(),
                         'yest(has_value(0,0))')


if __name__ == '__main__':
    unittest.main()
