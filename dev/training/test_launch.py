"""The lasso plan must survive a local commit of the unchanged serving files."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import launch


class TestSession(unittest.TestCase):
    def test_undo_session_is_only_compatible_with_original_r175(self):
        from store import compatible_session, R175_CONTROLS
        a, b, c = R175_CONTROLS
        for actual, expected in ((a, b), (b, a), (a, c), (c, b), (c, a), (a, a), ('other', 'other')):
            self.assertTrue(compatible_session(actual, expected))
        for actual, expected in ((a, 'other'), (None, a), (None, None), ('other', b)):
            self.assertFalse(compatible_session(actual, expected))

    def test_revision_changes_keep_the_collection_manifest(self):
        for revisions in (dict(checkout='4'*40), dict(site='6'*40),
                          dict(site='6'*40, checkout='4'*40)):
            with self.subTest(revisions=revisions):
                self.check_restart(revisions)

    def check_restart(self, revisions):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            info = dict(session='3'*64, checkpoint='2'*64, checkout='1'*40, site='7'*40, ui='8'*64)
            files = {k: b'code' for k in ('bridge.py','organ_return.py','plain/audio.js','training/map.mjs')}
            original = files['checkpoint.json'] = json.dumps(info).encode()
            launch.preserve(folder,files,info)
            info.update(revisions)
            files['checkpoint.json'] = json.dumps(info).encode()
            launch.preserve(folder,files,info)
            self.assertEqual(files['checkpoint.json'],original)
            self.assertEqual(info,json.loads(original))
            files['bridge.py'] = b'other'
            with self.assertRaisesRegex(ValueError,'bridge.py'):
                launch.preserve(folder,files,info)
            files['bridge.py'] = b'code'
            info.update(site='6'*40, ui='9'*64)
            files['checkpoint.json'] = json.dumps(info).encode()
            with self.assertRaisesRegex(ValueError,'checkpoint.json'):
                launch.preserve(folder,files,info)
            info.update(ui='8'*64, checkpoint='5'*64)
            files['checkpoint.json'] = json.dumps(info).encode()
            with self.assertRaisesRegex(ValueError,'checkpoint.json'):
                launch.preserve(folder,files,info)


if __name__ == '__main__':
    unittest.main()
