import json

ASP_VARIABLE_VALUE_SYMBOL = 'variableValue'

ASP_ACTION_SYMBOL = 'action'
ASP_ACTION_PRECONDITION_SYMBOL = 'prec'

ASP_ACTION_EFFECT_SYMBOL = 'effect'

ASP_EFFECT_ADD_SYMBOL = 'add'
ASP_EFFECT_DELETE_SYMBOL = 'del'

ASP_TRUE_VALUE = 'trueValue'
ASP_FALSE_VALUE = 'falseValue'

ASP_GOAL_SYMBOL = 'goal'

ASP_HAS_VALUE_SYMBOL = 'has_value'
ASP_INIT_SYMBOL = 'init'

def make_safe(s: str):
	# s = s.replace('-', '_')
	# # s = s.replace(',', '_')
	# # s = s.replace('(', '_')
	# # s = s.replace(')', '_')
	return '\"' + s + '\"'
	

def asp_term(value):
	"""Encode numeric SAS identifiers or quoted legacy symbolic identifiers."""
	if isinstance(value, int):
		return str(value)
	# SASVariable and SASValue use integer identifiers; legacy Variable/Value use names.
	from spgt.base.logic import SASVariable, SASValue
	if isinstance(value, SASVariable):
		return str(value.id)
	if isinstance(value, SASValue):
		return str(value.val)
	return json.dumps(str(value), ensure_ascii=True)
