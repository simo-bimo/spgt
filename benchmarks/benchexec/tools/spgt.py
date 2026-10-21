'''
Benchexec () tool for the Small Planner for Good Times ()
'''

from benchexec.tools import BaseTool2
from benchexec import result, util


class Tool(BaseTool2):
	def __init__(self):
		super().__init__()
		self.mapping = {}
	
	def executable(self):
		return util.find_executable('spgt')

	def name(self):
		return 'spgt'

	def cmdline(self, executable, options, tasks, rlimits):
		# Unclear on the interface here.
		return [executable]

	def _get_solver_time(self, output):
		return ''

	def _get_policy_size(self, output):
		return ''
	