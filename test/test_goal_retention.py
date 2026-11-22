"""Regression tests for symbolic goal predicates removed by SAS relevance pruning."""
import tempfile
import unittest
from pathlib import Path
from spgt.goal_symbols import GoalSymbolError
from spgt.__main__ import should_preserve_goal_atoms
from spgt.translator import TranslatorSAS

DOMAIN = '''(define (domain retention)
 (:requirements :strips)
 (:predicates (done) (flag))
 (:action finish :parameters () :precondition (and) :effect (done))
 (:action toggle :parameters () :precondition (and) :effect (flag))
)'''
PROBLEM = '''(define (problem retention1) (:domain retention)
 (:init) (:goal (done)))'''

class GoalRetentionTests(unittest.TestCase):
    def test_selection_before_translation(self):
        self.assertFalse(should_preserve_goal_atoms(None))
        self.assertFalse(should_preserve_goal_atoms('0=1'))
        self.assertFalse(should_preserve_goal_atoms('up()', 'numeric'))
        self.assertTrue(should_preserve_goal_atoms('TS(flag())'))
        self.assertTrue(should_preserve_goal_atoms('TS(0=1)', 'symbolic'))
        self.assertTrue(should_preserve_goal_atoms('?'))

    def test_preserves_dynamic_goal_atom_without_modifying_pddl(self):
        with tempfile.TemporaryDirectory() as directory:
            domain, problem = Path(directory) / 'domain.pddl', Path(directory) / 'problem.pddl'
            domain.write_text(DOMAIN)
            problem.write_text(PROBLEM)
            default = TranslatorSAS(str(domain), str(problem), tempdir=directory)
            with self.assertRaises(GoalSymbolError):
                default.resolve_atom('flag()')
            retained = TranslatorSAS(str(domain), str(problem), tempdir=directory,
                                     preserve_goal_atoms=True)
            self.assertIn('has_value(', retained.resolve_atom('flag()').as_ASP())
            self.assertEqual(domain.read_text(), DOMAIN)
            self.assertEqual(problem.read_text(), PROBLEM)
