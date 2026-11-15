from typing import Tuple, List, Dict

from spgt.base.logic import Formula, Variable, Neg, Assign, Conj, Disj, BinaryOp, Yesterday, Since, DualSince, Verum, Falsum
from spgt.base.domain import GroundedEffect

import clingo
from collections import Counter

# A list of conditions, and then an assignment in the head.
AxiomType = Tuple[List[Tuple[int, int]], Tuple[int, int]]

class Regressor:
	'''
	A class used to regress formulae for a particular FOND problem.
	Stores axioms internally and caches results as necessary.
	'''
	
	cache: Dict[Tuple[Formula, GroundedEffect], Formula]
	'''
	The smallest number of applications of regression which can produce a given formula.
	'''
	formula_depths: Dict[Formula, int]
	
	def __init__(self, 
			  var_mapping: Dict[int, Variable], 
			  axiom_rules: List[AxiomType], 
			  effects: Dict[str, GroundedEffect],
			  regression_bound: int = 32,
			  use_cache: bool = True
			  ):
		self.var_mapping = var_mapping
		self.axiom_rules = axiom_rules
		self.effects = effects
		self.cache = {}
		self.use_cache = use_cache
		
		self.var_axiom_mapping = {}
		self.regression_bound = regression_bound
		self.formula_depths = {}
		self.debug_regression = False
		self.regression_stats = Counter()
		
		for condition,head in self.axiom_rules:
			if not head in self.var_axiom_mapping:
				self.var_axiom_mapping[head] = [condition]
			else:
				self.var_axiom_mapping[head].append(condition)
				
	def reset_regression_stats(self):
		"""Reset per-grounding diagnostics without clearing regression caches."""
		self.regression_stats.clear()

	def regression_summary(self):
		stats = self.regression_stats
		return (f"calls={stats['calls']} temporal={stats['temporal']} "
		        f"cache_hits={stats['cache_hits']} cache_misses={stats['cache_misses']} "
		        f"cutoffs={stats['cutoffs']} max_depth={stats['max_depth']} "
		        f"cache_size={len(self.cache)}")

	def reset_formula_depths(self):
		"""Start a fresh depth search for a new controller-size grounding."""
		self.formula_depths.clear()

	def set_regression_bound(self, k: int):
		"""Set the maximum number of backward transitions (-1 disables it)."""
		if k < -1:
			raise ValueError("regression bound must be -1 or nonnegative")
		self.regression_bound = k

	def get_formula_depth(self, formula: Formula) -> int:
		return self.formula_depths.get(formula.as_ASP(), 0)

	def update_formula_depth(self, formula: Formula,
						  parent_formula: Formula = None) -> bool:
		depth = 0 if parent_formula is None else self.get_formula_depth(parent_formula) + 1
		key = formula.as_ASP()
		# Record the shortest known derivation of each temporal formula.
		def record(part):
			if not part.is_ppltl():
				return
			part_key = part.as_ASP()
			self.formula_depths[part_key] = min(self.formula_depths.get(part_key, depth), depth)
			if isinstance(part, (Conj, Disj, Since, DualSince)):
				for child in part._sub:
					record(child)
			elif isinstance(part, (Neg, Yesterday)):
				record(part._arg)
		record(formula)
		return self.regression_bound >= 0 and depth > self.regression_bound

	def regress(self, formula: Formula, effect: GroundedEffect) -> Formula:
		"""Regress one transition, with bounded, cache-safe temporal unfolding.

		The bound counts successive backward transitions, not the recursion
		used to visit children of a conjunction or an unfolded Since formula.
		"""
		depth = self.get_formula_depth(formula)
		if self.debug_regression:
			self.regression_stats["calls"] += 1
			self.regression_stats["temporal"] += int(formula.is_ppltl())
			self.regression_stats["max_depth"] = max(self.regression_stats["max_depth"], depth)
		if formula.is_ppltl() and self.regression_bound >= 0 and depth >= self.regression_bound:
			if self.debug_regression:
				self.regression_stats["cutoffs"] += 1
			return Falsum()
		result = self._regress_structure(formula, effect)
		result = Formula.simplify_constants(result)
		# A cached structural result is independent of depth. Always record
		# the depth of the *current* application, even on a cache hit.
		self.update_formula_depth(result, formula)
		return result

	def _regress_structure(self, formula: Formula, effect: GroundedEffect) -> Formula:
		key = (formula.as_ASP(), effect.name)
		if self.use_cache and key in self.cache:
			if self.debug_regression:
				self.regression_stats["cache_hits"] += 1
			return self.cache[key]
		if self.debug_regression:
			self.regression_stats["cache_misses"] += 1

		if isinstance(formula, (Verum, Falsum)):
			result = type(formula)()
		elif isinstance(formula, Assign):
			var, val = formula._sub
			if (var, val) in self.var_axiom_mapping:
				result = formula  # Axiom expansion is handled in Phase 2.4.
			else:
				result = effect.regress(formula)
		elif isinstance(formula, Neg):
			result = Formula._inverse_demorgan(self._regress_structure(formula._arg, effect))
		elif isinstance(formula, (Conj, Disj)):
			result = type(formula)(*(self._regress_structure(f, effect) for f in formula._sub))
		elif isinstance(formula, Yesterday):
			result = formula._arg
		elif isinstance(formula, (Since, DualSince)):
			# Yesterday(self) is returned unchanged by structural regression.
			# It is only unfolded again on a subsequent backward transition.
			result = self._regress_structure(formula.one_step(), effect)
		else:
			raise ValueError(f"Formula {formula} not supported")

		result = Formula.simplify_constants(result)
		if self.use_cache:
			self.cache[key] = result
		return result

	def reg(self, formula: clingo.Symbol, effect: clingo.Symbol) -> str:
		'''
		An ASP focused interface for the regress function.
		'''
		# Convert ASP strings to python objects through lookup.
		f = Formula.from_asp(formula, self.var_mapping)
		effect_name = str(effect).strip('"')
		e = self.effects[effect_name]
		
		return clingo.symbol.parse_term(self.regress(f, e).as_ASP())