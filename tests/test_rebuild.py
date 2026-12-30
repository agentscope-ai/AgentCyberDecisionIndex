import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from cyber_decision_index.build import rebuild
from cyber_decision_index.suite import PUBLIC_MANIFEST, PUBLIC_SPEC, image_bytes


class RebuildTests(unittest.TestCase):
    def test_wrong_units(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            with ZipFile(root / "bad.zip", "w") as z:
                z.writestr("manifest.json", PUBLIC_MANIFEST)
                z.writestr("units.jsonl", b"{}")
                z.writestr("../outside", b"bad")
            with self.assertRaisesRegex(ValueError, "unit file size"):
                rebuild(root, root / "bad.zip")
            self.assertFalse((root / "public").exists())
            self.assertFalse((root / "outside").exists())

    def test_corrupt_image(self):
        with self.assertRaisesRegex(ValueError, "digest"):
            image_bytes(PUBLIC_SPEC, "0" * 64)
