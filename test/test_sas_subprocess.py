import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from subprocess import CompletedProcess

from spgt.translator import TranslatorSAS


class TestSASTranslatorProcess(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.script = Path(self.tmp.name) / 'translate.py'
        self.script.write_text('# test script\n')
        self.translator = TranslatorSAS.__new__(TranslatorSAS)
        self.translator.sas_translator_path = str(self.script)
        self.translator.domain_path = 'domain.pddl'
        self.translator.instance_path = 'problem.pddl'
        self.translator.tempdir = self.tmp.name

    def test_nonzero_exit_reports_output(self):
        with patch('spgt.translator.subprocess.run', return_value=CompletedProcess([], 4, 'translator error')):
            with self.assertRaisesRegex(RuntimeError, r'exit code 4\):\ntranslator error'):
                self.translator._translate_to_sas()

    def test_success_without_output_rejected_even_if_stale_file_exists(self):
        (Path(self.tmp.name) / 'output.sas').write_text('begin_version\n3\nend_version\n')
        with patch('spgt.translator.subprocess.run', return_value=CompletedProcess([], 0, 'done')):
            with self.assertRaisesRegex(RuntimeError, 'produced no output.sas'):
                self.translator._translate_to_sas()

    def test_success_reads_fresh_output_and_cleans_up(self):
        def fake_run(args, **kwargs):
            path = Path(next(a.split('=', 1)[1] for a in args if a.startswith('--sas-file=')))
            path.write_text('begin_version\n3\nend_version\n')
            return CompletedProcess(args, 0, '')
        with patch('spgt.translator.subprocess.run', side_effect=fake_run):
            self.assertEqual(self.translator._translate_to_sas(), ['begin_version', '3', 'end_version'])
        self.assertFalse(list(Path(self.tmp.name).glob('spgt-sas-*')))

    def test_keep_sas_retains_validated_output(self):
        self.translator.keep_sas = True
        self.translator.sas_output_path = str(Path(self.tmp.name) / 'output.sas')
        def fake_run(args, **kwargs):
            path = Path(next(a.split('=', 1)[1] for a in args if a.startswith('--sas-file=')))
            path.write_text('begin_version\n3\nend_version\n')
            return CompletedProcess(args, 0, '')
        with patch('spgt.translator.subprocess.run', side_effect=fake_run):
            self.assertEqual(self.translator._translate_to_sas(), ['begin_version', '3', 'end_version'])
        self.assertEqual(Path(self.translator.sas_output_path).read_text(), 'begin_version\n3\nend_version\n')
        self.assertFalse(list(Path(self.tmp.name).glob('spgt-sas-*')))

    def test_keep_sas_does_not_replace_existing_output_on_failure(self):
        self.translator.keep_sas = True
        self.translator.sas_output_path = str(Path(self.tmp.name) / 'output.sas')
        Path(self.translator.sas_output_path).write_text('previous')
        with patch('spgt.translator.subprocess.run', return_value=CompletedProcess([], 1, 'failed')):
            with self.assertRaises(RuntimeError):
                self.translator._translate_to_sas()
        self.assertEqual(Path(self.translator.sas_output_path).read_text(), 'previous')

    def test_invalid_header_rejected(self):
        def fake_run(args, **kwargs):
            Path(next(a.split('=', 1)[1] for a in args if a.startswith('--sas-file='))).write_text('junk\n')
            return CompletedProcess(args, 0, '')
        with patch('spgt.translator.subprocess.run', side_effect=fake_run):
            with self.assertRaisesRegex(RuntimeError, 'invalid SAS header'):
                self.translator._translate_to_sas()

    def test_missing_translator(self):
        self.translator.sas_translator_path = os.path.join(self.tmp.name, 'missing.py')
        with self.assertRaises(FileNotFoundError):
            self.translator._translate_to_sas()


if __name__ == '__main__':
    unittest.main()
