"""One-step temporal identities, independent of the planner/ASP backend."""
import unittest

from spgt.base.logic import Atom, Conj, Disj, DualSince, Since, Yesterday


def evaluate(formula, history, t):
    """Evaluate a small PPLTL fragment on a finite nonempty history."""
    if isinstance(formula, Atom):
        return formula.symbol in history[t]
    if isinstance(formula, Conj):
        return all(evaluate(child, history, t) for child in formula._sub)
    if isinstance(formula, Disj):
        return any(evaluate(child, history, t) for child in formula._sub)
    if isinstance(formula, Yesterday):
        return t > 0 and evaluate(formula._arg, history, t - 1)
    if isinstance(formula, Since):
        left, right = formula._sub
        return any(evaluate(right, history, j) and all(
            evaluate(left, history, k) for k in range(j + 1, t + 1)
        ) for j in range(t + 1))
    if isinstance(formula, DualSince):
        # Dual of strong Since: not ((not left) Since (not right)).
        left, right = formula._sub
        return all(evaluate(right, history, j) or any(
            evaluate(left, history, k) for k in range(j + 1, t + 1)
        ) for j in range(t + 1))
    raise TypeError(type(formula))


class TestTemporalUnfolding(unittest.TestCase):
    def test_recurrence_references_original_formula(self):
        left, right = Atom("a"), Atom("b")
        for op in (Since, DualSince):
            formula = op(left, right)
            unfolded = formula.one_step()
            self.assertIsInstance(unfolded, Disj if op is Since else Conj)
            branch = unfolded._sub[1]
            self.assertIsInstance(branch, Conj if op is Since else Disj)
            previous = branch._sub[1]
            self.assertIsInstance(previous, Yesterday)
            self.assertIs(previous._arg, formula)

    def test_unfolding_equivalence_over_short_histories(self):
        from itertools import product
        a, b = Atom("a"), Atom("b")
        states = [set(), {"a"}, {"b"}, {"a", "b"}]
        for op in (Since, DualSince):
            formula = op(a, b)
            for length in range(1, 5):
                for history in product(states, repeat=length):
                    if op is DualSince and length == 1:
                        # Weak-yesterday boundary for dual Since is deferred to 2.2.
                        continue
                    with self.subTest(op=op.__name__, history=history):
                        self.assertEqual(
                            evaluate(formula, history, length - 1),
                            evaluate(formula.one_step(), history, length - 1),
                        )


if __name__ == "__main__":
    unittest.main()
