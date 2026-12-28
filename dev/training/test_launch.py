"""The lasso plan must survive a local commit of the unchanged serving files."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import launch


class TestSession(unittest.TestCase):
    def test_only_checkout_can_change_under_the_same_session(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            info = dict(session='3'*64, checkpoint='2'*64, checkout='1'*40)
            files = {k: b'code' for k in ('bridge.py','organ_return.py','plain/audio.js','training/map.mjs')}
            original = files['checkpoint.json'] = json.dumps(info).encode()
            launch.preserve(folder,files,info)
            info.update(checkout='4'*40)
            files['checkpoint.json'] = json.dumps(info).encode()
            launch.preserve(folder,files,info)
            self.assertEqual(files['checkpoint.json'],original)
            self.assertEqual(info,json.loads(original))
            files['bridge.py'] = b'other'
            with self.assertRaisesRegex(ValueError,'bridge.py'):
                launch.preserve(folder,files,info)
            files['bridge.py'] = b'code'
            info.update(checkpoint='5'*64)
            files['checkpoint.json'] = json.dumps(info).encode()
            with self.assertRaisesRegex(ValueError,'checkpoint.json'):
                launch.preserve(folder,files,info)


if __name__ == '__main__':
    unittest.main()
