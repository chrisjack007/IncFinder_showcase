"""Compare two independent prefixes with the same portable runtime contents."""
import hashlib
import io
from pathlib import Path
import tarfile
import tempfile
import unittest

from build_native import write_portable_tar


class PortableTarTests(unittest.TestCase):
    def test_payload_modes_and_links_survive_header_and_order_normalization(self):
        hashes = []
        with tempfile.TemporaryDirectory() as tmp:
            for trial, names in enumerate((("bin/z", "lib/item"), ("lib/item", "bin/z"))):
                root = Path(tmp) / str(trial)
                root.mkdir()
                raw = root / "runtime.tar"
                with tarfile.open(raw, "w") as archive:
                    for name in names:
                        info = tarfile.TarInfo(name)
                        info.uid = 1000 + trial
                        info.mtime = 123456 + trial
                        info.mode = 0o755 if name == "bin/z" else 0o644
                        info.size = len(name)
                        archive.addfile(info, io.BytesIO(name.encode()))
                    alias = tarfile.TarInfo("bin/a")
                    alias.type, alias.linkname = tarfile.LNKTYPE, "bin/z"
                    archive.addfile(alias)
                packed = root / "runtime.tar.gz"
                write_portable_tar(raw, packed)
                hashes.append(hashlib.sha256(packed.read_bytes()).hexdigest())
                with tarfile.open(packed) as archive:
                    self.assertEqual(archive.extractfile("bin/a").read(), b"bin/z")
                    self.assertEqual(archive.getmember("bin/z").mode, 0o755)
                    self.assertEqual(archive.extractfile("lib/item").read(), b"lib/item")
            self.assertEqual(hashes[0], hashes[1])
