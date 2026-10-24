'''
Benchexec () tool for the Small Planner for Good Times ()
'''

from benchexec.tools.template import BaseTool2
from benchexec import result, util


class Tool(BaseTool2):
	def __init__(self):
		super().__init__()
		self.mapping = {}
		self._output_dir = "./benchexec_output/spgt"
	
	def executable(self, tool_locator):
		return util.find_executable('spgt')

	def name(self):
		return 'spgt'

	def cmdline(self, executable, options, task, rlimits):
		# Unclear on the interface here.
		
		options += ["--time_limit", str(rlimits.cputime)]
		
		return [executable] + list(task.input_files) + options + ["--temp_dir", f"{self._output_dir}/{task.options['output']}"]

	def determine_result(self, run):
		status = result.RESULT_FALSE_PROP
		for line in run.output:
			if "Solved with" in line:
				status = result.RESULT_TRUE_PROP
		return status

	def get_value_from_output(self, output, identifier):
		if identifier.lower() == "policy_size":
			return self._get_policy_size(output)
		elif identifier.lower() == "planner_time":
			solve_time = self._get_solver_time(output)
			return solve_time

	def _get_solver_time(self, output):
		for _l in output:
			if "Finished in:" in _l:
				return _l.split(":")[-1].strip()
		return -1

	def _get_policy_size(self, output):
		for _l in output:
			if "Solved with" in _l:
				return _l.split(" ")[-2].strip()
		return -1
	