"""Translation-backend interface smoke tests."""
import unittest
from pathlib import Path
from unittest.mock import patch
from spgt.__main__ import get_args, main
from spgt.translator import TranslatorManual, TranslatorSAS

ROOT = Path(__file__).resolve().parents[1]
DOMAIN = str(ROOT / 'benchmarks/domains/acrobatics/domain.pddl')
PROBLEM = str(ROOT / 'benchmarks/domains/acrobatics/p01.pddl')

class TestBackendSelection(unittest.TestCase):
    def test_default_backend_is_sas(self):
        with patch('sys.argv', ['spgt', DOMAIN, PROBLEM]):
            self.assertEqual(get_args().translator, 'sas')

    def test_manual_backend_is_available(self):
        with patch('sys.argv', ['spgt', DOMAIN, PROBLEM, '--translator', 'manual']):
            self.assertEqual(get_args().translator, 'manual')

    def test_invalid_backend_rejected(self):
        with patch('sys.argv', ['spgt', DOMAIN, PROBLEM, '--translator', 'unknown']):
            with self.assertRaises(SystemExit):
                get_args()

    def test_manual_translator_exposes_regressor(self):
        translator = TranslatorManual(DOMAIN, PROBLEM)
        regressor = translator.get_regressor()
        self.assertTrue(regressor.effects)
        self.assertTrue(regressor.var_mapping)
        self.assertTrue(translator.grounded_actions)

    def test_manual_rejects_keep_sas(self):
        with patch('sys.argv', ['spgt', DOMAIN, PROBLEM, '--translator', 'manual', '--keep-sas']):
            with self.assertRaisesRegex(ValueError, 'requires --translator sas'):
                main()

    def test_sas_translator_contract(self):
        translator = TranslatorSAS(DOMAIN, PROBLEM)
        self.assertTrue(translator.variables)
        self.assertTrue(translator.grounded_actions)
        self.assertTrue(translator.get_regressor().effects)
        self.assertTrue(list(translator.as_ASP()))

if __name__ == '__main__':
    unittest.main()
