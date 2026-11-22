"""Resolve grounded PDDL atoms recorded in Fast Downward SAS value labels.

This is an index of retained propositions, not a PDDL goal parser.  Missing
propositions (including facts eliminated during SAS translation) are errors.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Mapping

from spgt.base.logic import Assign, Formula, Neg, SASValue, SASVariable


class GoalSymbolError(ValueError):
    """A PDDL proposition cannot be resolved unambiguously against SAS labels."""


class SASPropositionIndex:
    """Map retained grounded PDDL atoms to SAS formulas.

    Positive ``Atom`` labels take precedence over ``NegatedAtom`` labels for
    the same proposition.  A negative-only label maps to the negation of its
    SAS value assignment.  Multiple *distinct* candidates are rejected rather
    than guessed.  SAS value labels such as ``<none of those>`` are not atoms.
    """

    def __init__(self, variables: Mapping[int, SASVariable]):
        candidates = defaultdict(lambda: {"positive": [], "negative": []})
        for variable in variables.values():
            for value_id, label in enumerate(variable.value_labels or ()):
                if label.startswith("Atom "):
                    kind, name = "positive", label[len("Atom "):]
                elif label.startswith("NegatedAtom "):
                    kind, name = "negative", label[len("NegatedAtom "):]
                else:
                    continue
                name = name.strip()
                if not name:
                    raise GoalSymbolError(f"Empty proposition label on SAS variable {variable.id}")
                candidates[name][kind].append((variable, value_id))
        self._candidates = dict(candidates)

    def resolve_atom(self, atom: str) -> Formula:
        """Resolve a *grounded* PDDL proposition, retaining its SAS value types."""
        atom = atom.strip()
        if atom not in self._candidates:
            raise GoalSymbolError(
                f"Grounded proposition {atom!r} is absent from the SAS value labels "
                "(it may be static or eliminated during translation)"
            )
        alternatives = self._candidates[atom]
        kind = "positive" if alternatives["positive"] else "negative"
        options = alternatives[kind]
        if len(options) != 1:
            raise GoalSymbolError(
                f"Ambiguous SAS representation for {atom!r}: "
                f"{[(v.id, val) for v, val in options]}"
            )
        variable, value = options[0]
        assignment = Assign(variable, SASValue(value))
        return assignment if kind == "positive" else Neg(assignment)

    def describe_atoms(self) -> dict[str, str]:
        """Return a stable human-readable listing of retained propositions."""
        return {name: self.resolve_atom(name).as_ASP() for name in sorted(self._candidates)}
