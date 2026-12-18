"""Runtime resources and shared data must resolve independently of launch cwd."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from desktop.paths import app_root, resource_root, source_root, data_root


class PathTests(unittest.TestCase):
    def test_development_uses_shared_application_data_and_source_resources(self):
        source = source_root()
        self.assertEqual(resource_root(), source)
        expected = source.parent if source.name == 'development' else source
        self.assertEqual(app_root(), expected)
        self.assertEqual(data_root(), expected/'data')
        self.assertTrue((app_root()/'samples/VO2_热滞回线_模拟.csv').is_file())

    def test_frozen_resources_and_data_have_separate_roots(self):
        with tempfile.TemporaryDirectory(dir=source_root()/'work') as folder:
            root = Path(folder)
            with patch.object(sys,'frozen',True,create=True), patch.object(sys,'executable',str(root/'LucidGraph.exe')), patch.object(sys,'_MEIPASS',str(root/'_internal'),create=True):
                self.assertEqual(app_root(),root)
                self.assertEqual(resource_root(),root/'_internal')
                self.assertEqual(data_root(),root/'data')
