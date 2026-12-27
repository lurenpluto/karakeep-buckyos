import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import lite


class LifecycleFailures(unittest.TestCase):
    def test_concurrent_initializer_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(lite, 'LOCAL', Path(directory)):
            with lite.locked():
                with self.assertRaisesRegex(RuntimeError, 'Another Lite'):
                    with lite.locked():
                        self.fail('second process lock admitted')

    def test_partial_stop_failure_restarts_and_does_not_publish_backup(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(lite, 'LOCAL', Path(directory)):
            with patch.object(lite, 'config', return_value={'phase': 'ready'}), \
                 patch.object(lite, 'web_id', return_value='synthetic'), \
                 patch.object(lite, 'docker', return_value=json.dumps([{'State': {'Running': True}}])), \
                 patch.object(lite, 'compose', side_effect=RuntimeError('partial stop failed')), \
                 patch.object(lite, 'up') as restart:
                with self.assertRaisesRegex(RuntimeError, 'partial stop failed'):
                    lite.backup()
                restart.assert_called_once_with('lite')
                self.assertFalse((Path(directory) / 'lite-last-backup').exists())
                self.assertFalse(list(Path(directory).rglob('manifest.json')))


if __name__ == '__main__':
    unittest.main()
