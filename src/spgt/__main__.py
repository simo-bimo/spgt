import argparse
import os

from typing import List

from spgt.translator import Translator, TranslatorManual, TranslatorSAS
from spgt.solver import solve
from spgt.base.logic import Formula, Variable, SASVariable
from spgt.regressor import Regressor

from spgt import names

from time import time

def get_args():
	parser: argparse.ArgumentParser = argparse.ArgumentParser(
		"spgt",
		"Small Plans for Good Times (SPGT): A compact planner for temporal FOND plans in ASP."
	)
	
	parser.add_argument("domain")
	parser.add_argument("problem")
	
	parser.add_argument('--subprocess',
					action='store_true',
					help="Whether to run clingo as a CLI subprocess or through the Python API.")
	
	parser.add_argument('--clingo_path',
					 type=str,
					 default='clingo',
					 help="The location of the clingo executable.")
	
	parser.add_argument('--clingo_args',
					 type=str,
					 help="Extra arguments to give to clingo when run through the CLI.")
	
	parser.add_argument("-g", "--goal", 
					type=str, 
					help="""Used to overwrite the goal of a domain.
					Use -g ? or --goal=? to print out the available variables and symbols.
					-g TELLME and --goal=TELLME also work.
					""")
	
	parser.add_argument('-td', '--temp_dir',
					 type=str,
					 default='./output')
	
	parser.add_argument('--keep-sas', action='store_true',
					 help='Keep translated SAS at <temp_dir>/output.sas for inspection.')

	parser.add_argument('--translator', choices=('sas', 'manual'), default='sas',
					 help='Translation backend (manual is deprecated; retained for ablation studies).')

	parser.add_argument('-gr', '--graph',
					 action='store_true')
	
	parser.add_argument('--start_size',
					 type=int,
					 default=1)
	
	parser.add_argument('--reg-depth', type=str, default=None, metavar='EXPR',
			help='Regression depth as a function of controller nodes k, e.g. 2k+5+8k^2 (default: 32).')

	parser.add_argument('--no-reg-cache', action='store_true',
			help='Disable structural regression memoization (for debugging).')

	parser.add_argument('--debug-regression', action='store_true',
			help='Print per-grounding regression calls, cache and cutoff statistics.')

	parser.add_argument('--backbone', action='store_true')
	parser.add_argument('--no_symmetry_opts', action='store_true')
	
	parser.add_argument('--ppltl', action='store_true')
	parser.add_argument('--strong', action='store_true')
	parser.add_argument('--time_limit',
					 type=float,
					 default=-1)
	
	parser.set_defaults(
		graph=False,
		ppltl=False,
		strong=False,
		clingo_args=""
	)
	
	args = parser.parse_args()
	
	args.domain = os.path.abspath(args.domain)
	args.problem = os.path.abspath(args.problem)
	args.temp_dir = os.path.abspath(args.temp_dir)
	
	if not os.path.isdir(args.temp_dir):
		os.mkdir(args.temp_dir)
	
	return args

def set_goal(arg_goal: str, t: Translator) -> Formula:
	'''
	Overwrites the goal of t based on arg_goal.
	If arg_goal is the empty string, prints variables and symbols,
	then asks for command line input of new goal.
	'''
	if not arg_goal in ['?', 'TELLME']:
		t.overwrite_goal(Formula.parse(arg_goal, var_mapping=getattr(t, "var_mapping", None)))
		return
	
	# Explain the options and ask them for the goal.
	print("The available variables are:")
	for v in sorted(t.variables, key=lambda v: v.symbol):
		print(f"\t{v.symbol}:")
		if isinstance(v, Variable):
			print("\t\t" + ", ".join(sorted(v.domain)))
		else:
			print("\t\t" + ", ".join(str(x) for x in range(v.domain_size)))
		
	print("The available binary logic symbols are:")
	for bop, symb in Formula.binary_mappings.items():
		print(f"\t{symb}: {bop}")
		
	print("The available unary logic symbols are:")
	for uop, symb in Formula.unary_mappings.items():
		print(f"\t{symb}: {uop}")
	
	form_str = input("Please provide the desired goal formula: ")
	f = Formula.parse(form_str, var_mapping = t.var_mapping)
	print("The formula has been parsed as: " + str(f))
	
	t.overwrite_goal(f)
	pass
	
def parse_clingo_args(args: str) -> List[str]:
	if len(args) == 0:
		return []
	
	return args.split(' ')

def main():
	args = get_args()
	args.clingo_args = parse_clingo_args(args.clingo_args)
	
	os.makedirs(args.temp_dir, exist_ok=True)
	
	start_time = time()
	
	if args.translator == 'manual':
		if args.keep_sas:
			raise ValueError('--keep-sas requires --translator sas')
		translator: Translator = TranslatorManual(args.domain, args.problem)
	else:
		translator = TranslatorSAS(args.domain, args.problem, tempdir=args.temp_dir, keep_sas=args.keep_sas)
	if not args.goal is None:
		new_start = time()
		set_goal(args.goal, translator)
		# subtract the time spent choosing the goal.
		start_time += new_start - time()
	
	# The translator may already contain, or have been updated
	# to contain ppltl formulae, in which case we need to use the
	# correct regressor and planner.
	if translator.is_ppltl():
		args.ppltl = True
	
	instance_loc = os.path.abspath(os.path.join(args.temp_dir, "instance.lp"))
	output_loc = os.path.abspath(os.path.join(args.temp_dir, "output.lp"))

	
	translator.save_ASP(instance_loc)
	
	regressor: Regressor = translator.get_regressor()
	regressor.use_cache = not args.no_reg_cache
	
	output = solve(args, instance_loc, regressor, start_time)
	with open(output_loc, "w+") as f:
		f.writelines(s+'\n' for s in output)
	
	print(f"Finished in {(time()-start_time):.2f} seconds.")
	
if __name__ == '__main__':
	main()