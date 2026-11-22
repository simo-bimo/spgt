"""Compile symbolic, grounded-PDDL PPLTL goals to SPGT formulas.

This compiler deliberately does not invoke the PDDL translator or change the
planning problem. Missing (e.g. eliminated) atoms are reported by the resolver.
Numeric SAS goal syntax remains handled by the pre-existing Formula.parse API.
"""

from __future__ import annotations

import re
from typing import Callable

from spgt.base.logic import Conj, Disj, DualSince, Falsum, Formula, Neg, Since, Verum, Yesterday
from spgt.goal_symbols import SASPropositionIndex


class GoalSyntaxError(ValueError):
    """Malformed symbolic PPLTL goal."""


# PDDL predicate and object identifiers (ground propositions only).
_IDENT = re.compile(r"[a-zA-Z_][a-zA-Z_0-9-]*")
_ARG = re.compile(r"[a-zA-Z_][a-zA-Z_0-9-]*")


class _Parser:
    def __init__(self, source: str, resolve: Callable[[str], Formula]):
        self.source = source
        self.resolve = resolve
        self.pos = 0

    def _skip(self):
        while self.pos < len(self.source) and self.source[self.pos].isspace():
            self.pos += 1

    def _peek(self, token: str) -> bool:
        self._skip()
        return self.source.startswith(token, self.pos)

    def _take(self, token: str) -> bool:
        if self._peek(token):
            self.pos += len(token)
            return True
        return False

    def _error(self, message: str):
        raise GoalSyntaxError(f"{message} at offset {self.pos} in {self.source!r}")

    def parse(self) -> Formula:
        if not self.source.strip():
            self._error("Empty goal")
        result = self._disjunction()
        self._skip()
        if self.pos != len(self.source):
            self._error("Unexpected token")
        return result

    def _disjunction(self) -> Formula:
        left = self._conjunction()
        while self._take('|'):
            left = Disj(left, self._conjunction())
        return left

    def _conjunction(self) -> Formula:
        left = self._temporal()
        while self._take('&'):
            left = Conj(left, self._temporal())
        return left

    def _temporal(self) -> Formula:
        left = self._unary()
        while True:
            if self._take('S'):
                left = Since(left, self._unary())
            elif self._take('Z'):
                left = DualSince(left, self._unary())
            else:
                break
        return left

    def _unary(self) -> Formula:
        if self._take('!'):
            return Neg(self._unary())
        if self._take('Y'):
            return Yesterday(self._unary())
        if self._take('('):
            result = self._disjunction()
            if not self._take(')'):
                self._error("Expected closing ')'")
            return result
        return self._atom()

    def _atom(self) -> Formula:
        self._skip()
        match = _IDENT.match(self.source, self.pos)
        if not match:
            self._error("Expected proposition or formula")
        name = match.group()
        self.pos = match.end()
        # Legacy compact temporal syntax uses TS(p) for T S p.
        if name == "TS":
            self.pos -= 1  # Leave S for the binary-temporal parser.
            return Verum()
        self._skip()

        if self.pos < len(self.source) and self.source[self.pos] == '(':
            self.pos += 1
            args = []
            self._skip()
            if not self._take(')'):
                while True:
                    self._skip()
                    arg = _ARG.match(self.source, self.pos)
                    if not arg:
                        self._error("Expected grounded PDDL object name")
                    args.append(arg.group())
                    self.pos = arg.end()
                    if self._take(')'):
                        break
                    if not self._take(','):
                        self._error("Expected ',' or ')' in proposition")
            return self.resolve(f"{name}({','.join(args)})")

        if name == 'T':
            return Verum()
        if name == 'F':
            return Falsum()
        return self.resolve(name)


def compile_symbolic_goal(text: str, symbols: SASPropositionIndex | Callable[[str], Formula]) -> Formula:
    """Compile readable grounded-PDDL goals to internal Formula objects.

    ``symbols`` may be the SAS proposition index or a translator's
    ``resolve_atom`` function (which also expands derived variables).
    Syntax: !, Y, S, Z, &, |, parentheses, T, F and grounded atoms.
    Precedence is unary > S/Z > & > |; use parentheses for clarity.
    """
    resolve = symbols.resolve_atom if isinstance(symbols, SASPropositionIndex) else symbols
    return _Parser(text, resolve).parse()
