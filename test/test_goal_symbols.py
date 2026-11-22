"""Interface tests for Phase 3.1 grounded PDDL proposition indexing."""
import unittest

from spgt.base.logic import SASVariable
from spgt.goal_symbols import GoalSymbolError, SASPropositionIndex


class TestSASPropositionIndex(unittest.TestCase):
    def test_grounded_atoms_resolve_to_numeric_assignments(self):
        index = SASPropositionIndex({
            0: SASVariable(0, 2, value_labels=['Atom up()', 'NegatedAtom up()']),
            1: SASVariable(1, 3, value_labels=[
                'Atom position(p0)', 'Atom position(p1)', '<none of those>'
            ]),
        })
        self.assertEqual(index.resolve_atom('up()').as_ASP(), 'has_value(0,0)')
        self.assertEqual(index.resolve_atom('position(p1)').as_ASP(), 'has_value(1,1)')
        self.assertEqual(list(index.describe_atoms()), ['position(p0)', 'position(p1)', 'up()'])

    def test_negated_only_representation(self):
        index = SASPropositionIndex({0: SASVariable(0, 2, value_labels=[
            'NegatedAtom broken-leg()', '<none of those>'
        ])})
        self.assertEqual(index.resolve_atom('broken-leg()').as_ASP(), 'neg(has_value(0,0))')

    def test_missing_or_eliminated_atom_is_diagnostic(self):
        index = SASPropositionIndex({0: SASVariable(0, 2)})
        with self.assertRaisesRegex(GoalSymbolError, 'absent from the SAS'):
            index.resolve_atom('lost(p0)')

    def test_ambiguous_positive_labels_rejected(self):
        variables = {
            0: SASVariable(0, 2, value_labels=['Atom p()', '<none of those>']),
            1: SASVariable(1, 2, value_labels=['Atom p()', '<none of those>']),
        }
        index = SASPropositionIndex(variables)
        with self.assertRaisesRegex(GoalSymbolError, 'Ambiguous'):
            index.resolve_atom("p()")

    def test_positive_label_preferred_to_negative(self):
        index = SASPropositionIndex({0: SASVariable(0, 2, value_labels=[
            'NegatedAtom p()', 'Atom p()'
        ])})
        self.assertEqual(index.resolve_atom('p()').as_ASP(), 'has_value(0,1)')


if __name__ == '__main__':
    unittest.main()

class TestTranslatorSymbolInterface(unittest.TestCase):
    def test_translator_exposes_grounded_atoms(self):
        from unittest.mock import patch
        from spgt.translator import TranslatorSAS

        lines = [
            'begin_variable', 'var0', '-1', '2', 'Atom up()',
            'NegatedAtom up()', 'end_variable',
            'begin_variable', 'var1', '-1', '2',
            'Atom position(p0)', 'Atom position(p1)', 'end_variable',
            'begin_state', '1', '0', 'end_state',
            'begin_goal', '1', '1 1', 'end_goal',
        ]
        with patch.object(TranslatorSAS, '_translate_to_sas', return_value=lines):
            translator = TranslatorSAS('domain.pddl', 'problem.pddl')
        self.assertEqual(translator.resolve_atom('up()').as_ASP(), 'has_value(0,0)')
        self.assertEqual(translator.describe_atoms()['position(p1)'], 'has_value(1,1)')
        self.assertEqual(translator.converted_goal.as_ASP(), 'has_value(1,1)')

    def test_derived_atom_resolution_flattens(self):
        from unittest.mock import patch
        from spgt.translator import TranslatorSAS
        lines = [
            'begin_variable', 'var0', '-1', '2', 'Atom x', 'NegatedAtom x', 'end_variable',
            'begin_variable', 'var1', '0', '2', 'Atom derived', 'NegatedAtom derived', 'end_variable',
            'begin_state', '0', '1', 'end_state',
            'begin_goal', '1', '0 0', 'end_goal',
            'begin_rule', '1', '0 0', '1 1 0', 'end_rule',
        ]
        with patch.object(TranslatorSAS, '_translate_to_sas', return_value=lines):
            translator = TranslatorSAS('domain.pddl', 'problem.pddl')
        self.assertEqual(translator.resolve_atom('derived').as_ASP(), 'has_value(0,0)')
