from typing import List, Tuple

from spgt.base.logic import Formula, Conj, Assign, Neg, Atom, Variable, SASVariable, SASValue, Falsum, Verum
from spgt.asp.symbols import *

class GroundedEffect:
	def __init__(self, name, add: List[Tuple[SASVariable, SASValue]], delete: List[Tuple[SASVariable, SASValue]]):
		self.name = name
		self.add = add
		self.delete = delete
	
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
		
			
		if isinstance(var, SASVariable):
			for other_val in range(var.domain_size):
				if other_val != val.val and (var, SASValue(other_val)) in self.add:
					return Falsum()
		elif isinstance(var, Variable):
			if any(v == var and other != val for v, other in self.add):
				return Falsum()
		if (var, val) in self.add:
			return Verum()
		if (var, val) in self.delete:
			return Falsum()
		return assign
	
	def as_ASP(self):
		"""
		Returns a list of ASP rules for the add and delete rules of the effect.
		"""
		ls = []
		for var,val in self.add:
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
		return list(set(ls))
		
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
		
		return GroundedEffect(name, adds, deletes)
	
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