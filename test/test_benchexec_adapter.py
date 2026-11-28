"""BenchExec adapter and benchmark definition smoke checks."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import unittest
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
BENCH = ROOT / "benchmarks" / "benchexec"
spec = importlib.util.spec_from_file_location("spgt_benchexec_adapter", BENCH / "tools" / "spgt.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class BenchExecAdapterTests(unittest.TestCase):
    def setUp(self):
        self.tool = module.Tool()

    def test_python_api_path_is_not_overridden_by_resource_limit(self):
        options = ["--translator", "sas"]
        task = SimpleNamespace(input_files=("domain.pddl", "p01.pddl"))
        limits = SimpleNamespace(cputime=180)
        cmd = self.tool.cmdline("spgt", options, task, limits)
        self.assertEqual(cmd, ["spgt", "domain.pddl", "p01.pddl", "--translator", "sas", "--temp_dir", "/tmp/spgt-benchexec"])
        self.assertEqual(options, ["--translator", "sas"])
        self.assertNotIn("--time_limit", cmd)

    def test_explicit_temp_dir_overrides_default(self):
        options = ["--temp_dir", "/tmp/custom"]
        task = SimpleNamespace(input_files=("domain.pddl", "p01.pddl"))
        cmd = self.tool.cmdline("spgt", options, task, None)
        self.assertEqual(cmd.count("--temp_dir"), 1)
        self.assertEqual(cmd[-2:], options)

    def test_failed_process_is_error(self):
        run = SimpleNamespace(output=["OSError: Read-only file system"],
                              exit_code=SimpleNamespace(value=1))
        self.assertEqual(self.tool.determine_result(run), "ERROR")

    def test_requires_domain_and_problem(self):
        with self.assertRaises(ValueError):
            self.tool.cmdline("spgt", [], SimpleNamespace(input_files=("only.pddl",)), None)

    def test_result_and_measurements(self):
        output = ["Attempting to solve with 4 nodes.", "Solved with 4 nodes.", "Finished in 0.12 seconds."]
        self.assertEqual(self.tool.determine_result(SimpleNamespace(output=output)), "true")
        self.assertEqual(self.tool.get_value_from_output(output, "policy_size"), "4")
        self.assertEqual(self.tool.get_value_from_output(output, "planner_time"), "0.12")
        self.assertEqual(self.tool.determine_result(SimpleNamespace(output=["Failed to solve."])), "unknown")
        self.assertIsNone(self.tool.get_value_from_output([], "policy_size"))

    def test_podman_tmp_is_writable_for_benchexec(self):
        script = (BENCH / "podman" / "run.sh").read_text()
        self.assertIn("--hidden-dir /tmp", script)
        self.assertIn("--read-only-dir /", script)

    def test_smoke_xml_inputs_exist(self):
        xml = ET.parse(BENCH / "spgt-smoke.xml").getroot()
        self.assertEqual(xml.attrib["tool"], "tools.spgt")
        self.assertEqual(len(xml.findall("rundefinition")), 1)
        includes = [node.text for node in xml.findall("./tasks/include")]
        self.assertEqual(len(includes), 2)
        for entry in includes:
            self.assertTrue((BENCH / entry).is_file())


if __name__ == "__main__":
    unittest.main()
