"""BenchExec adapter for SPGT's Python-API planner.

BenchExec owns CPU/wall-time/memory limits. Do not pass SPGT's --time_limit:
it selects the distinct Clingo CLI subprocess execution path.
"""

import re

from benchexec import result
from benchexec.tools.template import BaseTool2


_SOLVED = re.compile(r"^Solved with\s+(\d+)\s+nodes?\.", re.MULTILINE)
_FINISHED = re.compile(r"^Finished in\s+([0-9]+(?:\.[0-9]+)?)\s+seconds?\.", re.MULTILINE)


class Tool(BaseTool2):
    def executable(self, tool_locator):
        return tool_locator.find_executable("spgt")

    def name(self):
        return "SPGT"

    def cmdline(self, executable, options, task, rlimits):
        if len(task.input_files) != 2:
            raise ValueError("SPGT requires exactly two PDDL input files: domain and problem")
        # Never mutate BenchExec's options list; it can be reused across runs.
        return [executable, *task.input_files, *options]

    def determine_result(self, run):
        output = "\n".join(run.output)
        return result.RESULT_TRUE_PROP if _SOLVED.search(output) else result.RESULT_UNKNOWN

    def get_value_from_output(self, output, identifier):
        text = "\n".join(output)
        if identifier == "policy_size":
            found = _SOLVED.search(text)
            return found.group(1) if found else None
        if identifier == "planner_time":
            found = _FINISHED.search(text)
            return found.group(1) if found else None
        return None
