"""Independent finite-state checking of propositional FOND controllers.

This checks every reachable (controller-node, world-state) pair, rather than
trusting the solver's ASP encoding. Temporal goals are deliberately unsupported:
these require a history/product-state validator, not just a state checker.
"""
from collections import deque, defaultdict

import clingo

from spgt.base.domain import _same_value
from spgt.base.logic import Assign, Conj, Disj, Neg, Verum, Falsum
from spgt.asp.symbols import asp_term


class ControllerValidationError(ValueError):
    pass


def _evaluate(formula, state):
    if isinstance(formula, Verum):
        return True
    if isinstance(formula, Falsum):
        return False
    if isinstance(formula, Assign):
        var, value = formula._sub
        return var in state and _same_value(state[var], value)
    if isinstance(formula, Neg):
        return not _evaluate(formula._arg, state)
    if isinstance(formula, Conj):
        return all(_evaluate(x, state) for x in formula._sub)
    if isinstance(formula, Disj):
        return any(_evaluate(x, state) for x in formula._sub)
    raise ControllerValidationError(f"Unsupported formula in state validator: {type(formula).__name__}")


def _parse_controller(atoms):
    policies, edges = {}, {}
    for atom in atoms:
        symbol = clingo.parse_term(atom) if isinstance(atom, str) else atom
        if symbol.type != clingo.SymbolType.Function:
            continue
        if symbol.name == 'policy' and len(symbol.arguments) == 2:
            node, action = symbol.arguments
            if node.number in policies and policies[node.number] != str(action):
                raise ControllerValidationError(f'Multiple policies at node {node}')
            policies[node.number] = str(action)
        if symbol.name == 'next' and len(symbol.arguments) == 3:
            node, effect, target = symbol.arguments
            key = (node.number, str(effect))
            if key in edges and edges[key] != target.number:
                raise ControllerValidationError(f'Multiple destinations for {key}')
            edges[key] = target.number
    return policies, edges


def validate_controller(translator, atoms, *, terminal_node=None, max_pairs=100000):
    """Verify applicability, outcome coverage, and goal at every reachable terminal.

    Returns the number of distinct reachable (node, state) pairs checked.
    Does not prove strong/strong-cyclic progress or validate temporal goals.
    """
    if translator.converted_goal.is_ppltl():
        raise ControllerValidationError('Temporal controller validation requires history semantics')
    policies, edges = _parse_controller(atoms)
    if terminal_node is None:
        terminal_node = max({0, *policies.keys(), *(target for target in edges.values())})
    actions = {asp_term(a.name): a for a in translator.grounded_actions}
    initial = dict(translator.initial_values)

    def state_key(state):
        return tuple(sorted((asp_term(var), asp_term(value)) for var, value in state.items()))

    queue = deque([(0, initial)])
    visited = set()
    predecessors = defaultdict(set)
    terminal_states = set()
    while queue:
        node, state = queue.popleft()
        key = (node, state_key(state))
        if key in visited:
            continue
        visited.add(key)
        if len(visited) > max_pairs:
            raise ControllerValidationError(f'State exploration exceeded {max_pairs} pairs')
        if node == terminal_node:
            if not _evaluate(translator.converted_goal, state):
                raise ControllerValidationError(f'Goal false at terminal node {node}: {key[1]}')
            terminal_states.add(key)
            continue
        action_name = policies.get(node)
        if action_name not in actions:
            raise ControllerValidationError(f'Missing or unknown policy at node {node}: {action_name}')
        action = actions[action_name]
        if not _evaluate(action.precondition, state):
            raise ControllerValidationError(f'Action {action.name} inapplicable at node {node}: {key[1]}')
        for outcome in action.effects:
            target = edges.get((node, asp_term(outcome.name)))
            if target is None:
                raise ControllerValidationError(f'Missing outcome edge at node {node}: {outcome.name}')
            next_state = state.copy()
            for assignment in outcome.outcome.assignments:
                next_state[assignment.variable] = assignment.value
            # Legacy delete-only effects are not complete assignments.
            for var, value in outcome.delete:
                if outcome.outcome.assigned_value(var) is None and _same_value(next_state.get(var), value):
                    raise ControllerValidationError(f'Unresolved delete-only update for {var} at node {node}')
            successor = (target, state_key(next_state))
            predecessors[successor].add(key)
            queue.append((target, next_state))
    # Strong-cyclic reachability check: from each reachable state, some path
    # must lead to goal. Cyclic branches are allowed, dead-end traps are not.
    can_reach_goal = set(terminal_states)
    reverse_queue = deque(terminal_states)
    while reverse_queue:
        for predecessor in predecessors[reverse_queue.popleft()]:
            if predecessor not in can_reach_goal:
                can_reach_goal.add(predecessor)
                reverse_queue.append(predecessor)
    if can_reach_goal != visited:
        raise ControllerValidationError(
            f'{len(visited - can_reach_goal)} reachable node/state pairs cannot reach the goal'
        )
    return len(visited)
