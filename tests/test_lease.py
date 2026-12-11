from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'script.tiredeye'))
from resources.lib.lease import renderer_lease

class RendererLease(unittest.TestCase):
    def test_only_one_renderer_and_lock_is_released(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'lease.db'
            with renderer_lease(path) as acquired:
                self.assertTrue(acquired)
                with renderer_lease(path) as duplicate:
                    self.assertFalse(duplicate)
            with renderer_lease(path) as acquired:
                self.assertTrue(acquired)

    def test_exception_releases_lease(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'lease.db'
            with self.assertRaisesRegex(ValueError,'failed renderer'):
                with renderer_lease(path):
                    raise ValueError('failed renderer')
            with renderer_lease(path) as acquired:
                self.assertTrue(acquired)
