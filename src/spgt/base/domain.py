from typing import List, Tuple
from dataclasses import dataclass

from spgt.base.logic import Formula, Conj, Assign, Neg, Atom, Variable, Value, SASVariable, SASValue, Falsum, Verum
from spgt.asp.symbols import *

def _same_value(left, right):
    # Legacy Value/Atom instances compare by identity; their symbols carry
    # the actual finite-domain value.
    if isinstance(left, Atom) and isinstance(right, Atom):
        return left.symbol == right.symbol
    return left == right


@dataclass(frozen=True)
class TransitionAssignment:
    """One unconditional assignment in a simultaneous transition outcome."""
    variable: Variable | SASVariable
    value: object


@dataclass(frozen=True)
class TransitionOutcome:
    """Canonical finite-domain updates; unmentioned variables are unchanged."""
    assignments: tuple[TransitionAssignment, ...]

    def __post_init__(self):
        seen = {}
        for assignment in self.assignments:
            var, value = assignment.variable, assignment.value
            if var in seen and not _same_value(seen[var], value):
                raise ValueError(f"Conflicting outcome assignments for {var}: {seen[var]} and {value}")
            if isinstance(var, SASVariable):
                if not isinstance(value, SASValue) or not 0 <= value.val < var.domain_size:
                    raise ValueError(f"Invalid SAS outcome assignment {var}={value!r}")
            seen[var] = value

    @classmethod
    def from_pairs(cls, pairs):
        # Repeated identical assignments are redundant, not contradictory.
        unique = {}
        for var, value in pairs:
            if var in unique and not _same_value(unique[var], value):
                raise ValueError(f"Conflicting outcome assignments for {var}: {unique[var]} and {value}")
            unique[var] = value
        return cls(tuple(TransitionAssignment(var, value) for var, value in unique.items()))

    def regress(self, assignment: Assign) -> Formula:
        """Weakest precondition of a single finite-domain fact.

        An outcome is simultaneous: an affected variable takes its assigned
        value; every unaffected variable retains its previous value.
        """
        variable, value = assignment._sub
        for update in self.assignments:
            if update.variable == variable:
                return Verum() if _same_value(update.value, value) else Falsum()
        return assignment

    def assigned_value(self, variable):
        for assignment in self.assignments:
            if assignment.variable == variable:
                return assignment.value
        return None


class GroundedEffect:
	def __init__(self, name, add: List[Tuple[SASVariable, SASValue]], delete: List[Tuple[SASVariable, SASValue]]):
		self.name = name
		# Retained for legacy PDDL add/delete effects and ASP compatibility.
		self.add = add
		self.delete = delete
		self.outcome = TransitionOutcome.from_pairs(add)
		for var, value in delete:
			if any(v == var and _same_value(value, assigned) for v, assigned in self.add):
				raise ValueError(f"Effect {name!r} both assigns and deletes {var}={value}")

	@classmethod
	def from_assignments(cls, name, assignments):
		"""Construct an unconditional finite-domain outcome (preferred API)."""
		outcome = TransitionOutcome.from_pairs(assignments)
		return cls(name, [(a.variable, a.value) for a in outcome.assignments], [])
	
	def regress(self, assign: Assign|Tuple) -> Assign | Falsum | Verum:
		'''
		Regresses `assign` through this effect.
		'''
		if isinstance(assign, Tuple):
			var, val = assign
		else:
			var, val = tuple(assign._sub)
			# var = var.symbol
			# val = val.symbol
		
			
		regressed = self.outcome.regress(assign)
		if regressed is not assign:
			return regressed
		# Legacy manual-PDDL delete-only effects are preserved until 2.6.
		if any(v == var and _same_value(deleted, val) for v, deleted in self.delete):
			return Falsum()
		return assign
	
	def as_ASP(self):
		"""
		Returns a list of ASP rules for the add and delete rules of the effect.
		"""
		ls = []
		# Serialize the canonical outcome, not the compatibility add list.
		for assignment in self.outcome.assignments:
			var, val = assignment.variable, assignment.value
			s = ASP_EFFECT_ADD_SYMBOL + f"({make_safe(self.name)}, {asp_term(var)}, {asp_term(val)})."
			ls.append(s)
			# Ensure that all other values are deleted.
			if isinstance(var, SASVariable):
				for other_val in range(var.domain_size):
					if other_val != val.val:
						ls.append(ASP_EFFECT_DELETE_SYMBOL + f"({make_safe(self.name)}, {asp_term(var)}, {str(other_val)}).")
			elif isinstance(var, Variable):
				for other_val in var.domain:
					if str(other_val) != str(val):
						ls.append(ASP_EFFECT_DELETE_SYMBOL + f"({make_safe(self.name)}, {asp_term(var)}, {make_safe(str(other_val))}).")
		for var,val in self.delete:
			s = ASP_EFFECT_DELETE_SYMBOL + f"({make_safe(self.name)}, {asp_term(var)}, {asp_term(val)})."
			ls.append(s)
			if isinstance(var, SASVariable) and var.domain_size == 2:
				other_val = 1-val.val
				ls.append(ASP_EFFECT_DELETE_SYMBOL + f"({make_safe(self.name)}, {asp_term(var)}, {str(other_val)}).")
		return sorted(set(ls))
		
	@staticmethod
	def from_formula(name, f: Formula):
		'''
		Produces an effect object from a conjunction of literals.
		Disjunctions and other Binary Ops will be ignored.
		'''
		# recurse down finding all literals of the given type. Nothing
		def get_lits(form: Formula, l_type = (Assign,SASVariable,SASValue)) -> List:
			if isinstance(form, Conj):
				recursions = [get_lits(x, l_type) for x in form._sub]
				return [x for xs in recursions for x in xs]
		
			if isinstance(form, l_type):
				return [form]
			
			return []
		
		positives = get_lits(f)
		negatives = [x._arg for x in get_lits(f, Neg)]
		
		# Assigns
		adds = [tuple(f._sub) for f in positives if isinstance(f, Assign)]
		deletes = [tuple(f._sub) for f in negatives if isinstance(f, Assign)]

		# Legacy PDDL uses deletion of a Boolean predicate to mean that
		# its finite-domain variable becomes false.  This is an assignment,
		# not merely the removal of a fact.  Preserve multi-valued deletes:
		# they are meaningful only alongside an explicit replacement value.
		remaining_deletes = []
		for var, value in deletes:
			if any(v == var and _same_value(value, assigned) for v, assigned in adds):
				raise ValueError(f"Effect {name!r} both assigns and deletes {var}={value}")
			if isinstance(var, Variable) and var.is_binary():
				other = next(v for v in var.domain if v != value.symbol)
				# A positive assignment already determines the post-state;
				# any contradictory positive/delete combination is rejected.
				if not any(v == var for v, _ in adds):
					adds.append((var, Value(other)))
			else:
				remaining_deletes.append((var, value))

		return GroundedEffect(name, adds, remaining_deletes)
	
	def __repr__(self):
		add_strings = sorted([f'{k}={v}' for k,v in self.add])
		del_strings = sorted([f'{k}={v}' for k,v in self.delete])
		add_str = "adds(" + ",".join(add_strings) + ")"
		del_str = "deletes(" + ",".join(del_strings) + ")"
		s = "Effect(" + self.name
		s += ", " + add_str
		s += ", " + del_str
		return s + ")"
	
	def __str__(self):
		return self.__repr__()
	
	def __hash__(self):
		return self.__repr__().__hash__()

class GroundedAction:
	def __init__(self, name, precondition: Formula, effects: list[GroundedEffect]):
		self.name = name
		self.precondition = precondition
		self.effects = effects

	def as_ASP(self):
		'''
		Returns a list of ASP rules describing the action.
		'''
		ls = []
		ls.append(ASP_ACTION_SYMBOL + f'({make_safe(self.name)}).')
		ls.append(ASP_ACTION_PRECONDITION_SYMBOL + f'({make_safe(self.name)}, {self.precondition.as_ASP()}).')
		
		for e in self.effects:
			ls.append(ASP_ACTION_EFFECT_SYMBOL + f'({make_safe(self.name)}, {make_safe(e.name)}).')
		
		return ls

	def __repr__(self):
		effect_reps = [e.__repr__() for e in self.effects]
		return f"Action({self.name}, {self.precondition}, Effects=(" + ",".join(effect_reps) + "))."

	def __hash__(self):
		return self.__repr__().__hash__()