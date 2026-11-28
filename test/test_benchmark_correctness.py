"""Commit 4.13: correctness suite definitions and result checker."""
import bz2
import importlib.util
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
BENCH = ROOT / 'benchmarks' / 'benchexec'
spec = importlib.util.spec_from_file_location('spgt_correctness_verify', BENCH / 'verify_correctness.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class CorrectnessSuiteTests(unittest.TestCase):
    def test_every_run_is_named_and_inputs_exist(self):
        root = ET.parse(BENCH / 'spgt-correctness.xml').getroot()
        self.assertEqual(root.get('tool'), 'tools.spgt')
        runs = root.findall('rundefinition')
        self.assertEqual({r.get('name') for r in runs}, set(module.EXPECTED))
        for run in runs:
            with self.subTest(name=run.get('name')):
                includes = run.findall('./tasks/include')
                self.assertEqual(len(includes), 1)
                task_file = BENCH / includes[0].text
                self.assertTrue(task_file.is_file())
                self.assertEqual(task_file.name, module.EXPECTED[run.get('name')][0])
                options = {o.get('name'): o.text for o in run.findall('option')}
                self.assertNotIn('--time_limit', options)
                self.assertEqual(options.get('--translator'), 'manual' if run.get('name') == 'manual-p03' else 'sas')
        self.assertIn('TS(TS(up())) & position(p1)', [o.text for o in root.findall('.//option')])

    def test_podman_runner_accepts_correctness_suite(self):
        script = (BENCH / 'podman' / 'run.sh').read_text()
        self.assertIn('spgt-correctness.xml', script)
        self.assertIn('--hidden-dir /tmp', script)
        self.assertIn('"$suite"', script)

    def test_checker_rejects_failure_duplicate_and_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = []
            for key, (task, nodes) in module.EXPECTED.items():
                root = ET.Element('result', benchmarkname='spgt-correctness', name=key+'.acrobatics')
                run = ET.SubElement(root, 'run', name='tasks/'+task)
                ET.SubElement(run, 'column', title='status', value='true')
                ET.SubElement(run, 'column', title='policy_size', value=str(nodes))
                path = Path(tmp) / (key + '.xml.bz2')
                path.write_bytes(bz2.compress(ET.tostring(root)))
                paths.append(path)
            self.assertEqual(module.verify(paths), [])
            self.assertTrue(any('duplicate' in e for e in module.verify(paths + paths[:1])))
            self.assertTrue(any('Missing' in e for e in module.verify(paths[:-1])))
            root = ET.fromstring(bz2.decompress(paths[0].read_bytes()))
            root.find('./run/column[@title="status"]').set('value', 'ERROR')
            paths[0].write_bytes(bz2.compress(ET.tostring(root)))
            self.assertTrue(any('expected true' in e for e in module.verify(paths)))


if __name__ == '__main__':
    unittest.main()
