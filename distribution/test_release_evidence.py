"""The immutable archive retains original per-case results and refuses a mixed build."""

import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from release_evidence import package


def zipped(files):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w') as archive:
        for name, obj in files.items():
            archive.writestr(name, json.dumps(obj))
    return stream.getvalue()


class ReleaseEvidenceTests(unittest.TestCase):
    def test_failed_skipped_and_unrun_receipts_round_trip_and_mismatches_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            release = dict(tag='v0.5.0rc2-linux.3', commit='a'*40, tree='b'*40, version='0.5.0rc2.post5')
            runs = {key: dict(id=i, run_attempt=1, head_sha=release['commit'], conclusion='failure', artifacts=[])
                    for i, key in enumerate(('engineering', 'installation'), 1)}
            receipt = dict(source_sha=release['commit'], tree=release['tree'], run_id='1', run_attempt='1',
                           schema=1, cases={'one':'FAIL', 'two':'SKIP'})
            route = dict(tag=release['tag'], engine=release['version'], route='native',
                         software_install='PASS', model_inference='NOT_RUN')
            for group, name, files, owner in [
                ('engine','linux-evidence-engine-1',{'receipt.json':receipt},'engineering'),
                ('signed-install','linux-signed-install-2-1',{'release.json':release,'native.json':route},'installation')
            ]:
                data = zipped(files)
                (root / (group + '.zip')).write_bytes(data)
                runs[owner]['artifacts'].append(dict(name=name,id=13,digest='sha256:'+hashlib.sha256(data).hexdigest()))
            result = package(release, runs, root, root/'out.zip')
            self.assertEqual(result['artifacts']['assessment']['availability'], 'MISSING')
            self.assertEqual(result['artifacts']['signed-install']['routes']['native']['model_inference'], 'NOT_RUN')
            with zipfile.ZipFile(root/'out.zip') as outer:
                data = outer.read('actions/engine.zip')
                self.assertEqual(data, (root/'engine.zip').read_bytes())
                with zipfile.ZipFile(io.BytesIO(data)) as inner:
                    self.assertEqual(json.loads(inner.read('receipt.json'))['cases'], receipt['cases'])
            with self.assertRaisesRegex(ValueError, 'different source'):
                package({**release,'tree':'c'*40}, runs, root, root/'wrong-tree.zip')
            (root/'engine.zip').write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError, 'SHA-256 mismatch'):
                package(release, runs, root, root/'changed-bytes.zip')
